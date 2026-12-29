"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Briefcase, Clock3, GraduationCap, Languages, MapPin, Scale, ShieldCheck, Video } from "lucide-react";
import { EvidenceBadges } from "@/components/dashboard/advocate-directory";
import { Avatar, Badge, Button, Card } from "@/components/dashboard/ui";
import { ApiError } from "@/lib/api-client";
import { getAdvocateById, reportAdvocate, type DirectoryAdvocate } from "@/services/dashboard/advocates";

function initialsFor(name: string) {
  const parts = name.replace(/^Adv\.?\s*/i, "").trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  return name.slice(0, 2).toUpperCase();
}

export function useDirectoryProfile(id: string) {
  const [result, setResult] = useState<{ id: string; data?: DirectoryAdvocate; error?: string }>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    getAdvocateById(id, controller.signal).then(
      data => { if (!controller.signal.aborted) setResult({ id, data }); },
      err => { if (!controller.signal.aborted) setResult({ id, error: err instanceof ApiError && err.status === 404 ? "This profile is unavailable." : "The profile could not be loaded." }); },
    );
    return () => controller.abort();
  }, [id, attempt]);
  return { ...(result?.id === id ? result : {}), retry: () => setAttempt(a => a + 1) };
}

export function AdvocateProfile({ id, dashboard = false }: { id: string; dashboard?: boolean }) {
  const { data: advocate, error, retry } = useDirectoryProfile(id);
  const [reason, setReason] = useState("");
  const [sending, setSending] = useState(false);
  const [reportStatus, setReportStatus] = useState("");
  const [signIn, setSignIn] = useState(false);
  const booking = "/dashboard/booking/" + encodeURIComponent(id);

  async function submitReport(event: React.FormEvent) {
    event.preventDefault();
    setSending(true);
    setSignIn(false);
    try {
      await reportAdvocate(id, reason.trim());
      setReason("");
      setReportStatus("Your report has been sent for investigation.");
    } catch (err) {
      setReportStatus(err instanceof Error ? err.message : "Report could not be sent.");
      setSignIn(err instanceof ApiError && err.status === 401);
    } finally { setSending(false); }
  }

  if (error) return <div role="alert" className="space-y-3">{error} <Button variant="secondary" onClick={retry}>Retry</Button></div>;
  if (!advocate) return <p role="status">Loading profile…</p>;

  const displayName = advocate.full_name.startsWith("Adv.") ? advocate.full_name : `Adv. ${advocate.full_name}`;
  const locationLabel = [advocate.city, advocate.district && advocate.district !== advocate.city ? advocate.district : "", advocate.state].filter(Boolean).join(", ");
  const practices = [advocate.primary_practice, ...advocate.secondary_practice].filter(Boolean);
  const feeLabel = advocate.fixed_consultation_fee_inr != null
    ? advocate.fee_max_inr && advocate.fee_max_inr > advocate.fixed_consultation_fee_inr
      ? `₹${advocate.fixed_consultation_fee_inr.toLocaleString("en-IN")}–₹${advocate.fee_max_inr.toLocaleString("en-IN")}`
      : `₹${advocate.fixed_consultation_fee_inr.toLocaleString("en-IN")}`
    : null;

  return <article className="max-w-4xl space-y-6 animate-fade">
    <Link className="inline-flex items-center gap-1.5 text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b] hover:text-[#2a1c12]" href={dashboard ? "/dashboard/advocates" : "/people"}>
      <ArrowLeft className="size-3.5" aria-hidden /> Back to advocate directory
    </Link>

    {/* Header Summary Card */}
    <Card className="border-t-[3px] border-t-[#9a6a35] p-6 sm:p-7">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex min-w-0 items-start gap-4">
          <Avatar initials={initialsFor(advocate.full_name)} size="lg" tone="brand" />
          <div className="min-w-0 space-y-1.5">
            <h1 className="font-serif text-3xl sm:text-4xl text-[#2a1c12] leading-tight">{displayName}</h1>
            <p className="font-mono text-xs text-[#5b4a3b]">{advocate.enrolment} · {advocate.bar_council_name}</p>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pt-1 text-xs text-[#5b4a3b]">
              <span className="inline-flex items-center gap-1"><MapPin className="size-3.5 text-[#9a6a35]" aria-hidden /> {locationLabel}</span>
              <span className="inline-flex items-center gap-1"><Briefcase className="size-3.5 text-[#9a6a35]" aria-hidden /> {advocate.in_practice_years} Years Experience</span>
              {advocate.cases_handled ? <span className="inline-flex items-center gap-1"><Scale className="size-3.5 text-[#9a6a35]" aria-hidden /> {advocate.cases_handled}+ Matters Handled</span> : null}
            </div>
          </div>
        </div>
        {dashboard && feeLabel && (
          <div className="shrink-0 rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/70 px-4 py-3 text-left sm:text-right">
            <p className="text-[10px] font-sans uppercase tracking-[0.12em] text-[#85725f]">Consultation Fee</p>
            <p className="mt-0.5 font-mono text-lg font-semibold text-[#2a1c12]">{feeLabel}</p>
          </div>
        )}
      </div>

      {advocate.bio && (
        <p className="mt-5 border-t border-[#e2d5c1]/70 pt-4 text-sm leading-relaxed text-[#5b4a3b]">
          {advocate.bio}
        </p>
      )}
    </Card>

    {/* Structured Two-Column Details */}
    <div className="grid gap-5 md:grid-cols-2">
      <Card className="space-y-4 p-6">
        <h2 className="font-serif text-xl text-[#2a1c12] border-b border-[#e2d5c1]/70 pb-2.5">Bar Council & Practice Admissions</h2>
        <dl className="space-y-3 text-sm">
          <div>
            <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">State Bar Council</dt>
            <dd className="mt-0.5 font-medium text-[#2a1c12]">{advocate.bar_council_name}</dd>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Enrolment Number</dt>
              <dd className="mt-0.5 font-mono text-[#2a1c12]">{advocate.enrolment}</dd>
            </div>
            {advocate.enrolment_year && (
              <div>
                <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Enrolment Year</dt>
                <dd className="mt-0.5 font-mono text-[#2a1c12]">{advocate.enrolment_year}</dd>
              </div>
            )}
          </div>
          {advocate.education && (
            <div>
              <dt className="flex items-center gap-1 text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">
                <GraduationCap className="size-3.5 text-[#9a6a35]" aria-hidden /> Education
              </dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.education}</dd>
            </div>
          )}
          <div>
            <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Practice Areas</dt>
            <dd className="mt-1.5 flex flex-wrap gap-1.5">
              {practices.map(area => <Badge key={area} tone="neutral">{area}</Badge>)}
            </dd>
          </div>
          {advocate.courts.length > 0 && (
            <div>
              <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Courts of Practice</dt>
              <dd className="mt-1 text-[#2a1c12] leading-relaxed">{advocate.courts.join(" · ")}</dd>
            </div>
          )}
          {advocate.membership && (
            <div>
              <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Local Bar Association</dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.membership}</dd>
            </div>
          )}
        </dl>
      </Card>

      <Card className="space-y-4 p-6">
        <h2 className="font-serif text-xl text-[#2a1c12] border-b border-[#e2d5c1]/70 pb-2.5">Consultation & Chamber Details</h2>
        <dl className="space-y-3 text-sm">
          {advocate.languages.length > 0 && (
            <div>
              <dt className="flex items-center gap-1 text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">
                <Languages className="size-3.5 text-[#9a6a35]" aria-hidden /> Languages Spoken
              </dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.languages.join(", ")}</dd>
            </div>
          )}
          {advocate.modes.length > 0 && (
            <div>
              <dt className="flex items-center gap-1 text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">
                <Video className="size-3.5 text-[#9a6a35]" aria-hidden /> Consultation Modes
              </dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.modes.join(", ")}</dd>
            </div>
          )}
          {advocate.availability && (
            <div>
              <dt className="flex items-center gap-1 text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">
                <Clock3 className="size-3.5 text-[#9a6a35]" aria-hidden /> Availability
              </dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.availability}</dd>
            </div>
          )}
          {advocate.office_address && (
            <div>
              <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Chamber / Office Address</dt>
              <dd className="mt-0.5 text-[#2a1c12]">{advocate.office_address}</dd>
            </div>
          )}
          <div>
            <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Jurisdiction Location</dt>
            <dd className="mt-0.5 text-[#2a1c12]">{locationLabel}</dd>
          </div>
          {dashboard && feeLabel && (
            <div>
              <dt className="text-[11px] font-sans uppercase tracking-[0.1em] text-[#85725f]">Consultation Fee</dt>
              <dd className="mt-0.5 font-mono font-medium text-[#2a1c12]">{feeLabel}</dd>
            </div>
          )}
        </dl>
      </Card>
    </div>

    {/* Evidence-Based Verification Records */}
    <Card className="space-y-3 p-6">
      <div className="flex items-center gap-2">
        <ShieldCheck className="size-4 text-[#9a6a35]" aria-hidden />
        <h2 className="font-serif text-xl text-[#2a1c12]">Verification Records</h2>
      </div>
      <EvidenceBadges badges={advocate.badges} />
      <p className="text-xs text-[#5b4a3b]">
        Each badge records an independently completed platform check and its verification date. Verification records do not imply Bar Council endorsement or guarantee legal outcomes.
      </p>
    </Card>

    <div className="flex flex-wrap items-center gap-3">
      <Link className="inline-flex items-center rounded-[2px] bg-[#2a1c12] px-5 py-2.5 text-sm font-medium text-[#fffaf2] hover:bg-[#9a6a35] transition-colors" href={booking}>
        Request consultation
      </Link>
      {dashboard && (
        <Link className="inline-flex items-center rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-5 py-2.5 text-sm font-medium text-[#2a1c12] hover:border-[#9a6a35] transition-colors" href="/dashboard/messages">
          Message chambers
        </Link>
      )}
    </div>

    <p className="text-xs text-[#5b4a3b]">
      Public information for advocate discovery. Advocates do not advertise or solicit work through this directory. Verification records describe specific platform checks and carry no guarantee of outcomes.
    </p>

    <details className="border-t border-[#e2d5c1] py-4">
      <summary className="cursor-pointer font-medium text-sm text-[#2a1c12]">Report a concern about this advocate</summary>
      <form className="mt-4 space-y-3" onSubmit={submitReport}>
        <label className="block text-sm">Describe the concern
          <textarea className="mt-1 block min-h-24 w-full rounded-[2px] border border-[#c6b69c] bg-[#fffaf2] p-2.5 text-sm" required minLength={10} maxLength={2000} value={reason} onChange={event => setReason(event.target.value)} />
        </label>
        <Button loading={sending}>Submit confidential report</Button>
        {reportStatus && <p role="status" className="text-sm text-[#5b4a3b]">{reportStatus}</p>}
        {signIn && <Link className="text-sm underline" href={"/login?from=" + encodeURIComponent("/dashboard/advocates/" + id)}>Sign in to report a concern</Link>}
      </form>
    </details>
  </article>;
}
