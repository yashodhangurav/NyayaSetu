"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { EvidenceBadges } from "@/components/dashboard/advocate-directory";
import { Button, Card } from "@/components/dashboard/ui";
import { ApiError } from "@/lib/api-client";
import { getAdvocateById, reportAdvocate, type DirectoryAdvocate } from "@/services/dashboard/advocates";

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
  const booking = "/dashboard/booking/" + id;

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

  if (error) return <div role="alert">{error} <Button variant="secondary" onClick={retry}>Retry</Button></div>;
  if (!advocate) return <p role="status">Loading profile…</p>;
  const rows = [
    ["State Bar Council", advocate.bar_council_name], ["Enrolment number", advocate.enrolment],
    ["Practice areas", [advocate.primary_practice, ...advocate.secondary_practice].filter(Boolean).join(", ")],
    ["Courts of practice", advocate.courts.join(", ")], ["Languages", advocate.languages.join(", ")],
    ["Experience", advocate.in_practice_years + " years"], ["Consultation modes", advocate.modes.join(", ")],
    ["Availability", advocate.availability],
  ];
  if (dashboard && advocate.fixed_consultation_fee_inr != null) rows.push(["Consultation fee", "₹" + advocate.fixed_consultation_fee_inr.toLocaleString("en-IN")]);
  return <article className="max-w-4xl space-y-6">
    <Link className="text-sm underline" href={dashboard ? "/dashboard/advocates" : "/people"}>Back to advocate directory</Link>
    <header><h1 className="font-serif text-4xl">{advocate.full_name}</h1><p className="mt-2 text-[#5b4a3b]">{advocate.city} · {advocate.state}</p></header>
    <Card className="space-y-4 p-6">
      <h2 className="font-serif text-2xl">Professional profile</h2>
      <dl className="grid gap-4 sm:grid-cols-2">{rows.filter(([, value]) => value).map(([label, value]) =>
        <div key={label}><dt className="text-xs text-[#5b4a3b]">{label}</dt><dd className="mt-1">{value}</dd></div>)}</dl>
    </Card>
    <section className="space-y-3"><h2 className="font-serif text-2xl">Verification records</h2><EvidenceBadges badges={advocate.badges} /></section>
    <Link className="inline-block bg-[#2a1c12] px-4 py-2 text-[#fffaf2]" href={booking}>Request consultation</Link>
    <p className="text-xs text-[#5b4a3b]">Public information for advocate discovery. Advocates do not advertise or solicit work through this directory. Verification records describe specific platform checks and carry no guarantee of outcomes.</p>
    <details className="border-t border-[#e2d5c1] py-4"><summary className="cursor-pointer font-medium">Report a concern about this advocate</summary>
      <form className="mt-4 space-y-3" onSubmit={submitReport}>
        <label className="block text-sm">Describe the concern
          <textarea className="mt-1 block min-h-24 w-full border border-[#c6b69c] bg-[#fffaf2] p-2" required minLength={10} maxLength={2000} value={reason} onChange={event => setReason(event.target.value)} />
        </label>
        <Button loading={sending}>Submit confidential report</Button>
        <p role="status">{reportStatus}</p>
        {signIn && <Link className="underline" href={"/login?from=" + encodeURIComponent("/dashboard/advocates/" + id)}>Sign in to report a concern</Link>}
      </form>
    </details>
  </article>;
}
