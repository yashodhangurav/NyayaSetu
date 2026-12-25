"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api-client";
import { Button, Card, Input, Select } from "@/components/dashboard/ui";
import { getCaseMatches, listAdvocates, type CaseMatch, type DirectoryPage } from "@/services/dashboard/advocates";
import type { VerificationBadge } from "@/services/advocate-onboarding";

export function EvidenceBadges({ badges }: { badges: VerificationBadge[] }) {
  if (!badges.length) return null;
  return <ul aria-label="Verification records" className="flex flex-wrap gap-2">
    {badges.map(badge => <li key={badge.label} className="rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-2 py-1 text-xs">
      {badge.label} <time dateTime={badge.date} className="text-[#5b4a3b]">{new Date(badge.date).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata" })}</time>
    </li>)}
  </ul>;
}

export function AdvocateDirectory({ dashboard = false }: { dashboard?: boolean }) {
  const [cases, setCases] = useState<{id: string; title: string}[]>([]);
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
    if (!dashboard) return;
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
      {result?.items.map(a => <Card key={a.id} className="space-y-3 p-5">
        <h2 className="font-serif text-2xl"><Link className="underline decoration-[#d1a46a] underline-offset-4" href={dossier(a.id)}>{a.full_name}</Link></h2>
        <p>{[a.primary_practice, a.city].filter(Boolean).join(" · ")}</p>
        <p className="text-sm text-[#5b4a3b]">{a.languages.join(", ")}{a.courts.length ? " · " + a.courts.join(", ") : ""}</p>
        <EvidenceBadges badges={a.badges} />
      </Card>)}
      {current?.matches?.map(a => <Card key={a.advocate_id} className="space-y-2 p-5">
        <h2 className="font-serif text-2xl"><Link href={dossier(a.advocate_id)} className="underline">{a.full_name}</Link></h2>
        <p>{a.match_explanation}</p><p className="text-sm">Case compatibility · {a.match_score_percentage}%</p>
      </Card>)}
    </div>
    {result && result.total > result.page_size && <nav aria-label="Directory pages" className="flex items-center gap-3">
      <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
      <span>Page {page} of {Math.ceil(result.total / result.page_size)}</span>
      <Button variant="secondary" disabled={page * result.page_size >= result.total} onClick={() => setPage(page + 1)}>Next</Button>
    </nav>}
  </section>;
}
