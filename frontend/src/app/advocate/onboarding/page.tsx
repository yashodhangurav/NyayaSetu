"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { onboarding, advocateDestination, type AdvocateApplication } from "@/services/advocate-onboarding";
import { ApplicationResource, inputStyle } from "../application-resource";
import { documentLabels, fieldGroups, firstIncompleteStep, stepIssue, steps } from "../form-model";
import { DocumentFields } from "./documents";
import { ApplicationSummary } from "./summary";

function Wizard({ initial }: { initial: AdvocateApplication }) {
  const router = useRouter();
  const [application, setApplication] = useState(initial);
  const [fields, setFields] = useState(initial.fields);
  const [step, setStep] = useState(initial.step);
  const [signature, setSignature] = useState("");
  const [consent, setConsent] = useState(false);
  const [acknowledgement, setAcknowledgement] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const saveTimer = useRef<number | undefined>(undefined);
  const saves = useRef<Promise<unknown>>(Promise.resolve());
  const dirty = useRef(false);
  const revision = useRef(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const kinds = application.documents.map(doc => doc.kind);
  const correction = application.status === "ACTION_REQUIRED";
  const requests = application.checks.filter(check => check.status === "ACTION_REQUIRED");

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => { if (dirty.current) event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => { window.clearTimeout(saveTimer.current); window.removeEventListener("beforeunload", warn); };
  }, []);

  function save(values = fields, target = step) {
    window.clearTimeout(saveTimer.current);
    const version = ++revision.current;
    const request = saves.current.catch(() => undefined).then(() => onboarding.save(values, target));
    saves.current = request;
    return request.then(result => {
      if (version === revision.current) {
        dirty.current = false;
        setApplication(result);
        setNotice("Draft saved.");
      }
      return result;
    });
  }

  function change(key: string, value: string) {
    const next = { ...fields, [key]: value };
    setFields(next); setError(""); setNotice("Saving draft…"); dirty.current = true;
    revision.current++;
    window.clearTimeout(saveTimer.current);
    saveTimer.current = window.setTimeout(() => {
      void save(next).catch(err => { setError(err instanceof Error ? err.message : "Draft could not be saved."); setNotice("Unsaved changes"); });
    }, 650);
  }

  async function act(operation: () => Promise<void>) {
    if (busy) return;
    setBusy(true); setError("");
    try { await operation(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not save changes. Please try again."); }
    finally { setBusy(false); }
  }

  function go(target: number) {
    void act(async () => {
      await save(fields, target);
      setStep(target);
      requestAnimationFrame(() => heading.current?.focus());
    });
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (step < 5) {
      const problem = stepIssue(step, fields, kinds);
      if (problem) { setError(problem); return; }
      go(step + 1); return;
    }
    const missing = firstIncompleteStep(fields, kinds);
    if (missing) { setStep(missing); setError(stepIssue(missing, fields, kinds) ?? "Complete this step."); return; }
    void act(async () => {
      await save();
      const result = await onboarding.submit(signature.trim(), consent, acknowledgement);
      router.replace(advocateDestination(result.status));
    });
  }

  const demo = () => void act(async () => {
    await save();
    const result = await onboarding.demo();
    setApplication(result); setFields(result.fields); setStep(result.step);
    setNotice("Demo draft saved. Review the sample information before submitting.");
  });

  return <div>
    <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
      <div><h1 className="font-serif text-4xl sm:text-5xl">{correction ? "Application corrections" : "Advocate onboarding"}</h1>
        <p className="mt-2 text-sm text-body">Belagavi, Karnataka · Advocate application</p></div>
      {application.demo_enabled && application.status === "DRAFT" && <Button variant="outline" disabled={busy} onClick={demo}>Autofill Demo Data</Button>}
    </div>
    {application.is_demo && <p className="my-4 border-l-2 border-brand bg-card-bg p-3 text-sm">Demonstration application. All sample documents are fictional. This application cannot establish identity, liveness or eligibility for consultations.</p>}
    {correction && <section className="my-5 border-l-2 border-warn bg-card-bg p-4">
      <h2 className="font-serif text-xl">Requested changes</h2>
      {application.remark && <p>{application.remark}</p>}
      <ul className="mt-2 list-disc pl-5">{requests.map(check => <li key={check.key}>{check.label}{check.remark && ` — ${check.remark}`}</li>)}</ul>
      <Link href="/advocate/application" className="text-sm text-brand-dark underline">View verification timeline</Link>
    </section>}
    <div className="mt-6 grid items-start gap-6 md:grid-cols-[15rem_minmax(0,1fr)]">
      <nav aria-label="Onboarding steps" className="border-l border-line">
        <ol>{steps.map((label, index) => <li key={label} aria-current={step === index + 1 ? "step" : undefined}
          className={`border-l-2 px-4 py-2 text-sm ${step === index + 1 ? "border-brand-dark font-semibold text-ink" : "border-transparent text-body"}`}>
          {index + 1}. {label}</li>)}</ol>
      </nav>
      <form className="rounded-[2px] border border-line bg-card-bg p-5 sm:p-7" onSubmit={submit}>
        <fieldset disabled={busy} className="min-w-0">
          <p className="text-sm text-body">Step {step} of 5</p>
          <h2 ref={heading} tabIndex={-1} className="mb-5 font-serif text-3xl">{steps[step - 1]}</h2>
          {fieldGroups[step - 1] && <div className="grid gap-4 sm:grid-cols-2">
            {fieldGroups[step - 1].map(field => <label key={field.key} className="text-sm font-medium">{field.label}{field.optional && " (optional)"}
              <input className={inputStyle} type={field.type ?? "text"} value={fields[field.key] ?? ""} required={!field.optional}
                min={field.min} max={field.max} step={field.key === "fees" ? "0.01" : undefined}
                onChange={e => change(field.key, e.target.value)} maxLength={1500} />
              {field.help && <span className="mt-1 block text-xs font-normal leading-relaxed text-body">{field.help}</span>}
            </label>)}
          </div>}
          {(step === 1 || step === 4) && <>
            <p className="mt-4 text-sm text-body">{step === 1 ? "Upload a JPEG or PNG photograph." : "Upload PDF, JPEG or PNG files. Use a JPEG or PNG for your selfie."} Maximum 5 MiB per file. Private evidence is available to authorised reviewers for this application. You can remove draft files below.</p>
            <DocumentFields documents={application.documents} disabled={busy} kinds={step === 1 ? ["photo"] : Object.keys(documentLabels).filter(kind => kind !== "photo")}
              onError={setError} onUpload={(kind, file) => void act(async () => {
                await save(); setApplication(await onboarding.upload(kind, file)); setNotice("File saved for review.");
              })} onRemove={id => void act(async () => {
                await save(); await onboarding.remove(id); setApplication(await onboarding.load()); setNotice("File removed.");
              })} />
          </>}
          {step === 5 && <>
            <ApplicationSummary fields={fields} documents={application.documents} edit={go} />
            <div className="mt-5 space-y-4 text-sm">
              <p>I declare that the information and documents submitted in this application are accurate.</p>
              <label className="block font-medium">Sign with your full legal name
                <input className={inputStyle} value={signature} onChange={e => setSignature(e.target.value)} required maxLength={255}/></label>
              <label className="flex items-start gap-3"><input type="checkbox" className="mt-1 accent-brand-dark" checked={consent} required onChange={e => setConsent(e.target.checked)} />
                I consent to NyaySetu reviewing my identity, liveness and credentials, checking official records, and contacting my office and professional association for verification.</label>
              <label className="flex items-start gap-3"><input type="checkbox" className="mt-1 accent-brand-dark" checked={acknowledgement} required onChange={e => setAcknowledgement(e.target.checked)} />
                I acknowledge that false information may result in rejection, suspension or removal.</label>
              <Link className="text-brand-dark underline" href="/privacy" target="_blank">Read the privacy and retention policy</Link>
            </div>
          </>}
          {error && <p role="alert" className="mt-4 border-l-2 border-danger px-3 text-sm text-danger">{error}</p>}
          <div className="mt-6 flex flex-wrap items-center gap-2 border-t border-line pt-4">
            {step > 1 && <Button type="button" variant="outline" onClick={() => go(step - 1)}>Back</Button>}
            <Button type="button" variant="ghost" onClick={() => void act(async () => { await save(); })}>Save draft</Button>
            <Button type="submit" className="sm:ml-auto" isLoading={busy}>{step < 5 ? "Continue" : correction ? "Resubmit application" : "Submit application"}</Button>
          </div>
          <p role="status" className="mt-2 text-sm text-body">{notice}</p>
        </fieldset>
      </form>
    </div>
  </div>;
}

export default function OnboardingPage() {
  return <ApplicationResource editing>{application => <Wizard key={application.id} initial={application}/>}</ApplicationResource>;
}
