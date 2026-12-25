"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronDown, Check, Clock3, CircleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { onboarding, verificationLayers, statusLabel, type AdvocateApplication, type VerificationCheck } from "@/services/advocate-onboarding";
import { ApplicationResource, dateLabel } from "../application-resource";

function CheckRow({ check }: { check: VerificationCheck }) {
  const Icon = check.status === "COMPLETED" ? Check : ["ACTION_REQUIRED", "FAILED", "INCONCLUSIVE"].includes(check.status) ? CircleAlert : Clock3;
  return <li className="py-3 text-sm">
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <span className="font-medium">{check.label}</span>
      <span className="inline-flex items-center gap-1 text-body"><Icon aria-hidden className="size-3.5" />{statusLabel(check.status)}</span>
    </div>
    {check.remark && <p className="mt-1 text-body">{check.remark}</p>}
    {check.reviewed_at && <p className="mt-1 text-xs text-body">Reviewed {dateLabel(check.reviewed_at)}</p>}
  </li>;
}

function Tracking({ initial }: { initial: AdvocateApplication }) {
  const router = useRouter();
  const [application, setApplication] = useState(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    let active = true;
    const update = async () => {
      if (document.visibilityState !== "visible") return;
      try {
        const latest = await onboarding.load();
        if (active) { setApplication(latest); setError(""); }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Could not refresh the application.");
      }
    };
    const timer = window.setInterval(() => void update(), 60000);
    window.addEventListener("focus", update);
    return () => { active = false; window.clearInterval(timer); window.removeEventListener("focus", update); };
  }, []);

  async function action(reapply: boolean) {
    setBusy(true); setError(""); setNotice("");
    try {
      const latest = await (reapply ? onboarding.reapply() : onboarding.load());
      if (latest.status === "DRAFT") router.replace("/advocate/onboarding");
      else { setApplication(latest); setNotice("Application status refreshed."); }
    } catch (err) { setError(err instanceof Error ? err.message : "Could not complete the request."); }
    finally { setBusy(false); }
  }

  const correction = application.checks.filter(check => check.status === "ACTION_REQUIRED");
  return <article>
    <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line pb-5">
      <div><h1 className="font-serif text-4xl sm:text-5xl">Application tracking</h1>
        <p className="mt-2 text-body">{application.applicant_name}</p></div>
      <Button variant="outline" disabled={busy} onClick={() => void action(false)}>Refresh status</Button>
    </div>
    <p aria-live="polite" className="text-sm text-body">{notice}</p>
    {error && <p role="alert" className="my-3 text-danger">{error}</p>}
    <dl className="grid gap-4 border-b border-line py-5 sm:grid-cols-2 lg:grid-cols-4">
      {[
        ["Application reference", application.id], ["Overall status", statusLabel(application.status)],
        ["Submitted", dateLabel(application.submitted_at)], ["Last updated", dateLabel(application.updated_at)],
      ].map(([label, value]) => <div key={label}><dt className="text-sm text-body">{label}</dt><dd className="mt-1 break-words font-medium">{value}</dd></div>)}
    </dl>
    {application.is_demo && <p className="mt-4 border-l-2 border-brand px-3 text-sm">Demonstration record with fictional data. No genuine identity or liveness verification is claimed.</p>}
    {application.remark && <section className="mt-5 border-l-2 border-brand bg-card-bg p-4">
      <h2 className="font-serif text-xl">Reviewer remarks</h2><p className="mt-1">{application.remark}</p>
    </section>}
    {application.status === "ACTION_REQUIRED" && <section className="mt-5 space-y-2 bg-card-bg p-4">
      <h2 className="font-serif text-xl">Corrections requested</h2>
      <ul className="list-disc pl-5">{correction.map(check => <li key={check.key}>{check.label}{check.remark && ` — ${check.remark}`}</li>)}</ul>
      <Link className="inline-block text-brand-dark underline" href="/advocate/onboarding">Correct and resubmit</Link>
    </section>}
    {application.status === "REJECTED" && <Button className="mt-4" disabled={busy} variant="outline" onClick={() => void action(true)}>Start reapplication</Button>}
    {application.status === "SUSPENDED" && <p className="mt-4 text-body">Your professional workspace and new consultations are restricted during suspension.</p>}
    {application.status === "APPROVED" && <Link className="mt-4 inline-block text-brand-dark underline" href="/dashboard">Open advocate dashboard</Link>}
    <section className="mt-8">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-serif text-2xl">Initial verification</h2><span className="font-mono text-sm">{application.progress}% complete</span>
      </div>
      <progress aria-label="Initial verification progress" value={application.progress} max={100} className="mt-2 block h-2 w-full accent-brand-dark" />
      <div className="mt-5 border-l-2 border-brand pl-3 sm:pl-6">{verificationLayers.map(layer => {
        const checks = application.checks.filter(check => check.layer === layer.number);
        const applicable = checks.filter(check => check.status !== "NOT_APPLICABLE");
        const complete = applicable.filter(check => check.status === "COMPLETED").length;
        return <details key={layer.number} className="group mb-3 rounded-[2px] border border-line bg-card-bg px-4 sm:px-5">
          <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2 py-4">
            <span className="font-serif text-lg">{layer.number}. {layer.title}</span>
            <span className="flex items-center gap-2 text-xs text-body">{complete} of {applicable.length} completed <ChevronDown className="size-4 group-open:rotate-180" aria-hidden/></span>
          </summary>
          <ul className="divide-y divide-line border-t border-line">{checks.map(check => <CheckRow key={check.key} check={check}/>)}</ul>
        </details>;
      })}</div>
    </section>
    {application.badges.length > 0 && <section className="mt-7"><h2 className="font-serif text-2xl">Verification records</h2>
      <ul className="mt-2 flex flex-wrap gap-2">{application.badges.map(badge => <li key={badge.label} className="border border-line bg-card-bg px-3 py-2 text-sm">{badge.label} · {dateLabel(badge.date)}</li>)}</ul>
    </section>}
    {(application.last_verified_at || application.next_review_due) && <section className="mt-7 border-t border-line pt-4">
      <h2 className="font-serif text-2xl">Ongoing platform review</h2>
      <p className="mt-2 text-sm">Last reviewed {dateLabel(application.last_verified_at)} · Next review due {dateLabel(application.next_review_due)}</p>
    </section>}
  </article>;
}

export default function ApplicationPage() {
  return <ApplicationResource>{application => <Tracking initial={application}/>}</ApplicationResource>;
}
