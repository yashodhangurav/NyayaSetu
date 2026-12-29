"use client";

import Link from "next/link";
import Image from "next/image";
import { useEffect, useState } from "react";
import { ArrowRight, BadgeCheck, Briefcase, Clock3, Languages, MapPin, Scale, Star, Video } from "lucide-react";
import { api, getStoredToken } from "@/lib/api-client";
import { cases as mockCases } from "@/data/dashboard-mock-data";
import { Avatar, Badge, Button, Card, Input, Select } from "@/components/dashboard/ui";
import { getCaseMatches, listAdvocates, type CaseMatch, type DirectoryPage } from "@/services/dashboard/advocates";
import type { VerificationBadge } from "@/services/advocate-onboarding";

function initialsFor(name: string) {
  const parts = name.replace(/^Adv\.?\s*/i, "").trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  return name.slice(0, 2).toUpperCase();
}

export function EvidenceBadges({ badges }: { badges: VerificationBadge[] }) {
  if (!badges.length) return null;
  return <ul aria-label="Verification records" className="flex flex-wrap gap-1.5">
    {badges.map(badge => <li key={badge.label} className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/70 px-2 py-0.5 text-[11px] text-[#2a1c12]">
      {badge.label} · <time dateTime={badge.date} className="text-[#5b4a3b]">{new Date(badge.date).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata" })}</time>
    </li>)}
  </ul>;
}

export function AdvocateDirectory({ dashboard = false }: { dashboard?: boolean }) {
  const [cases, setCases] = useState<{id: string; title: string}[]>(() =>
    dashboard && typeof window !== "undefined" && getStoredToken()?.startsWith("jwt_mock_")
      ? mockCases.map(c => ({ id: c.id, title: c.title }))
      : []
  );
  const [caseError, setCaseError] = useState("");
  const [caseId, setCaseId] = useState("");
  const [search, setSearch] = useState("");
  const [budget, setBudget] = useState("");
  const [language, setLanguage] = useState("");
  const [page, setPage] = useState(1);
  const [attempt, setAttempt] = useState(0);
  const [view, setView] = useState<{ directory?: DirectoryPage; matches?: CaseMatch[]; error?: string; key: string }>();
  const key = JSON.stringify([search, budget, language, caseId, page, attempt]);

  useEffect(() => {
    if (!dashboard || getStoredToken()?.startsWith("jwt_mock_")) return;
    const controller = new AbortController();
    api.get<{items: {id: string; title: string}[]}>("/api/v1/cases", { signal: controller.signal }).then(
      data => setCases(data.items),
      () => { if (!controller.signal.aborted) setCaseError("Your cases could not be loaded."); }
    );
    return () => controller.abort();
  }, [dashboard]);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const ceiling = budget === "" ? undefined : Number(budget);
        if (caseId) {
          const data = await getCaseMatches(caseId, controller.signal, ceiling, language);
          if (!controller.signal.aborted) setView({ matches: data.matches, key });
        } else {
          const data = await listAdvocates(search, page, controller.signal, ceiling);
          if (!controller.signal.aborted) setView({ directory: data, key });
        }
      } catch (err) {
        if (!controller.signal.aborted) setView({ error: err instanceof Error ? err.message : "Directory unavailable.", key });
      }
    }, 150);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [key, search, budget, language, caseId, page]);

  const current = view?.key === key ? view : undefined;
  const result = current?.directory;
  const dossier = (id: string) => dashboard ? "/dashboard/advocates/" + id : "/people/" + id;
  return <section className="space-y-6">
    <header className="space-y-2">
      <h1 className="font-serif text-4xl text-[#2a1c12]">Advocate directory</h1>
      <p className="text-sm text-[#5b4a3b]">Browse by practice, court and language. Each profile lists its dated verification records.</p>
      <p className="text-xs text-[#5b4a3b]">Public information for advocate discovery. Advocates do not advertise or solicit work through this directory. No paid placements.</p>
    </header>
    <div className="flex flex-wrap items-end gap-3 border-y border-[#e2d5c1] py-4">
      {dashboard && cases.length > 0 && <label className="space-y-1 text-sm">Match to a case
        <Select value={caseId} onChange={e => { setCaseId(e.target.value); setPage(1); }}>
          <option value="">Browse directory</option>
          {cases.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
        </Select>
      </label>}
      {caseError && <p role="status" className="text-sm">{caseError}</p>}
      {!caseId && <label className="min-w-52 flex-1 space-y-1 text-sm">Name, practice, city or enrolment number
        <Input type="search" maxLength={120} value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} />
      </label>}
      {dashboard && <label className="space-y-1 text-sm">Maximum consultation fee (₹)
        <Input type="number" min="0" value={budget} onChange={e => { setBudget(e.target.value); setPage(1); }} />
      </label>}
      {caseId && <label className="space-y-1 text-sm">Preferred language
        <Input value={language} onChange={e => setLanguage(e.target.value)} placeholder="e.g. Kannada" />
      </label>}
    </div>
    {!current && <p role="status">Loading advocates…</p>}
    {current?.error && <div role="alert">{current.error} <Button variant="secondary" onClick={() => setAttempt(attempt + 1)}>Retry</Button></div>}
    {(result?.total === 0 || current?.matches?.length === 0) && <p role="status">No eligible advocates match these criteria.</p>}
    <div className="grid gap-4 md:grid-cols-2">
      {result?.items.map(a => {
        const displayName = a.full_name.startsWith("Adv.") ? a.full_name : `Adv. ${a.full_name}`;
        const practices = [a.primary_practice, ...a.secondary_practice].filter(Boolean).slice(0, 3);
        return <Card key={a.id} className="flex h-full flex-col justify-between gap-4 p-5 sm:p-6 hover:border-[#cfbe9e] transition-colors">
          <div className="space-y-3.5">
            <div className="flex items-start justify-between gap-3 border-b border-[#e2d5c1]/70 pb-3.5">
              <div className="flex min-w-0 items-start gap-3">
                {a.profile_image_url ? (
                  <Image
                    src={a.profile_image_url}
                    alt={displayName}
                    width={48}
                    height={48}
                    unoptimized
                    className="size-12 shrink-0 rounded-[2px] border border-[#e2d5c1] object-cover"
                  />
                ) : (
                  <Avatar initials={initialsFor(a.full_name)} size="lg" tone="brand" />
                )}
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <h2 className="font-serif text-xl text-[#2a1c12] leading-snug">
                      <Link className="underline decoration-[#d1a46a] underline-offset-4 hover:text-[#9a6a35]" href={dossier(a.id)}>
                        {displayName}
                      </Link>
                    </h2>
                    {(a.is_verified || a.badges.length > 0) && (
                      <span
                        title="Platform verified"
                        className="inline-flex items-center gap-1 rounded-[2px] border border-[#e2d5c1] bg-[#dceada]/70 px-1.5 py-0.5 text-[10px] font-sans uppercase tracking-[0.08em] font-semibold text-[#2e7d32]"
                      >
                        <BadgeCheck className="size-3" aria-hidden /> Verified
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-[#5b4a3b] font-mono">{a.enrolment} · {a.bar_council_name}</p>
                </div>
              </div>
              {a.fixed_consultation_fee_inr != null && (
                <div className="shrink-0 text-right border-l border-[#e2d5c1] pl-3">
                  <p className="font-mono text-sm font-semibold text-[#2a1c12]">₹{a.fixed_consultation_fee_inr.toLocaleString("en-IN")}</p>
                  <p className="text-[10px] uppercase tracking-[0.1em] text-[#85725f]">Consultation</p>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-[#5b4a3b]">
              <span className="inline-flex items-center gap-1">
                <Briefcase className="size-3.5 text-[#9a6a35]" aria-hidden /> {a.in_practice_years} Years Exp
              </span>
              <span className="inline-flex items-center gap-1">
                <MapPin className="size-3.5 text-[#9a6a35]" aria-hidden /> {[a.city, a.state].filter(Boolean).join(", ")}
              </span>
              {a.rating != null && (
                <span className="inline-flex items-center gap-1 font-medium text-[#2a1c12]">
                  <Star className="size-3.5 fill-[#d1a46a] text-[#d1a46a]" aria-hidden /> {a.rating.toFixed(1)}
                  {a.review_count ? <span className="text-[#85725f] font-normal">({a.review_count})</span> : null}
                </span>
              )}
              {a.modes.length > 0 && (
                <span className="inline-flex items-center gap-1">
                  <Video className="size-3.5 text-[#9a6a35]" aria-hidden /> {a.modes.join(", ")}
                </span>
              )}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {practices.map(area => <Badge key={area} tone="neutral">{area}</Badge>)}
            </div>

            {a.courts.length > 0 && (
              <p className="flex items-start gap-1.5 text-xs text-[#5b4a3b]">
                <Scale className="mt-0.5 size-3.5 shrink-0 text-[#9a6a35]" aria-hidden />
                <span>{a.courts.join(", ")}</span>
              </p>
            )}

            {a.languages.length > 0 && (
              <p className="flex items-center gap-1.5 text-xs text-[#85725f]">
                <Languages className="size-3.5 shrink-0 text-[#9a6a35]" aria-hidden />
                <span>{a.languages.join(", ")}</span>
              </p>
            )}

            {a.availability && (
              <p className="flex items-center gap-1.5 text-xs text-[#5b4a3b]">
                <Clock3 className="size-3.5 shrink-0 text-[#9a6a35]" aria-hidden />
                <span>{a.availability}</span>
              </p>
            )}

            <EvidenceBadges badges={a.badges} />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#e2d5c1]/70 pt-3">
            <Link href={dossier(a.id)} className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-[0.1em] text-[#9a6a35] hover:text-[#2a1c12]">
              View Profile <ArrowRight className="size-3.5" aria-hidden />
            </Link>
            {dashboard && (
              <Link href={"/dashboard/booking/" + encodeURIComponent(a.id)} className="inline-flex items-center rounded-[2px] bg-[#2a1c12] px-3 py-1.5 text-xs font-medium text-[#fffaf2] hover:bg-[#9a6a35] transition-colors">
                Request Consultation
              </Link>
            )}
          </div>
        </Card>;
      })}
      {current?.matches?.map(a => <Card key={a.advocate_id} className="space-y-3 p-5">
        <div className="flex items-start justify-between gap-3">
          <h2 className="font-serif text-2xl"><Link href={dossier(a.advocate_id)} className="underline decoration-[#d1a46a] underline-offset-4">{a.full_name}</Link></h2>
          <Badge tone="brand">{a.match_score_percentage}% Match</Badge>
        </div>
        <p className="text-sm text-[#5b4a3b]">{a.match_explanation}</p>
        <div className="flex items-center justify-between pt-2 border-t border-[#e2d5c1]/70">
          <Link href={dossier(a.advocate_id)} className="text-xs font-semibold uppercase tracking-[0.1em] text-[#9a6a35] hover:text-[#2a1c12]">View Profile</Link>
          {dashboard && <Link href={"/dashboard/booking/" + encodeURIComponent(a.advocate_id)} className="rounded-[2px] bg-[#2a1c12] px-3 py-1.5 text-xs font-medium text-[#fffaf2]">Request Consultation</Link>}
        </div>
      </Card>)}
    </div>
    {result && result.total > result.page_size && <nav aria-label="Directory pages" className="flex items-center gap-3">
      <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
      <span>Page {page} of {Math.ceil(result.total / result.page_size)}</span>
      <Button variant="secondary" disabled={page * result.page_size >= result.total} onClick={() => setPage(page + 1)}>Next</Button>
    </nav>}
  </section>;
}
