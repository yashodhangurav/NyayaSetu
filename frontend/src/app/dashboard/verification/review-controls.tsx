import { Badge, Button, Field, Input, Select, Textarea } from "@/components/dashboard/ui";
import { formatDate } from "@/lib/dashboard-utils";
import { statusLabel, verificationLayers, type ApplicationDocument, type CheckStatus } from "@/services/advocate-onboarding";
import { review, type ReviewApplication, type ReviewCheck } from "@/services/dashboard/advocate-verification";
import { useState } from "react";

export type SaveReview = (operation: () => Promise<unknown>, success: string) => Promise<boolean>;

export function formValue(data: FormData, key: string) {
  return String(data.get(key) || "").trim() || undefined;
}

export function EvidenceChoice({ documents, value, required }: { documents: ApplicationDocument[]; value?: string | null; required?: boolean }) {
  return <label className="grid gap-1.5 text-sm">Supporting document
    <Select name="evidence_id" defaultValue={value || ""} required={required}><option value="">Choose evidence</option>
      {documents.map(d => <option key={d.id} value={d.id}>{d.name} · {statusLabel(d.kind)}{d.sample ? " (sample)" : ""}</option>)}</Select>
  </label>;
}

const checkStatuses: CheckStatus[] = ["PENDING", "IN_PROGRESS", "COMPLETED", "ACTION_REQUIRED", "INCONCLUSIVE", "FAILED", "NOT_APPLICABLE"];
export function Status({ value }: { value: string }) {
  const tone = ["FAILED", "REJECTED", "SUSPENDED"].includes(value) ? "danger" :
    ["COMPLETED", "APPROVED"].includes(value) ? "mint" :
    ["INCONCLUSIVE", "ACTION_REQUIRED", "RE_VERIFICATION_REQUIRED"].includes(value) ? "warn" : "neutral";
  return <Badge tone={tone}>{statusLabel(value)}</Badge>;
}

function CheckEditor({ check, file, save, busy }: { check: ReviewCheck; file: ReviewApplication; save: SaveReview; busy: boolean }) {
  const [status, setStatus] = useState(check.status);
  const id = check.key + "-";
  const official = check.layer === 2 || check.layer === 3;
  const completed = status === "COMPLETED";
  return <form className="grid gap-4 border-t border-[#e2d5c1] py-4 sm:grid-cols-2" onSubmit={event => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void save(() => review.check(file.id, check.key, {
      status, reason: formValue(data, "reason") || "", remark: formValue(data, "remark"),
      evidence_id: formValue(data, "evidence_id"), source_url: formValue(data, "source_url"),
      observed_on: formValue(data, "observed_on"), court: formValue(data, "court"),
      case_reference: formValue(data, "case_reference"), appearance: formValue(data, "appearance"),
    }), "Review finding recorded.");
  }}>
    <Field htmlFor={id + "status"} label="Finding"><Select id={id + "status"} value={status} onChange={e => setStatus(e.target.value as CheckStatus)}>
      {checkStatuses.map(s => <option key={s} value={s}>{statusLabel(s)}</option>)}
    </Select></Field>
    <EvidenceChoice documents={file.documents} value={check.evidence_id} required={status === "NOT_APPLICABLE" || (official && completed)} />
    <Field htmlFor={id + "observed"} label={check.layer === 4 ? "Call or observation date" : "Verification date"}>
      <Input id={id + "observed"} name="observed_on" type="date" defaultValue={check.observed_on || ""} required={completed} />
    </Field>
    <Field htmlFor={id + "source"} label="Source URL"><Input id={id + "source"} type="url" name="source_url" placeholder="https://"
      defaultValue={check.source_url || ""} required={official && completed} maxLength={512} /></Field>
    {check.layer === 3 && <>
      <Field htmlFor={id + "court"} label="Court name"><Input id={id + "court"} name="court" defaultValue={check.court || ""} maxLength={180} /></Field>
      <Field htmlFor={id + "case"} label="Case reference"><Input id={id + "case"} name="case_reference" defaultValue={check.case_reference || ""} maxLength={180} /></Field>
      <Field htmlFor={id + "appearance"} label="Available appearance details" className="sm:col-span-2">
        <Input id={id + "appearance"} name="appearance" defaultValue={check.appearance || ""} maxLength={500} /></Field>
    </>}
    <Field htmlFor={id + "notes"} label="Internal finding and reason"><Textarea id={id + "notes"} required name="reason" maxLength={2000} defaultValue={check.notes || ""} /></Field>
    <Field htmlFor={id + "remark"} label="Applicant-visible remarks">
      <Textarea id={id + "remark"} name="remark" maxLength={1500} required={status === "ACTION_REQUIRED"} defaultValue={check.remark || ""}
        placeholder={status === "ACTION_REQUIRED" ? "Identify the document and the correction needed." : undefined} />
    </Field>
    <Button type="submit" className="justify-self-start" disabled={busy}>Record finding</Button>
  </form>;
}

export function ReviewControls({ file, save, busy }: { file: ReviewApplication; save: SaveReview; busy: boolean }) {
  const editable = ["SUBMITTED", "RESUBMITTED", "UNDER_REVIEW", "RE_VERIFICATION_REQUIRED"].includes(file.status);
  return <section aria-label="Five-layer verification" className="divide-y divide-[#e2d5c1] border-y border-[#e2d5c1]">
    {verificationLayers.map(layer => {
      const checks = file.checks.filter(c => c.layer === layer.number);
      const applicable = checks.filter(c => c.status !== "NOT_APPLICABLE");
      return <details key={layer.number} className="bg-[#fffaf2]">
        <summary className="cursor-pointer p-4 font-serif text-xl sm:px-6">{layer.title}
          <span className="ml-3 whitespace-nowrap font-sans text-xs text-[#5b4a3b]">{applicable.filter(c => c.status === "COMPLETED").length} of {applicable.length} complete</span></summary>
        <div className="mx-4 mb-4 space-y-3 border-l-2 border-[#d1a46a] pl-4 sm:mx-6">
          {layer.number === 2 && <p className="text-sm"><a className="underline" href="https://ksbc.org.in/advocates.php" target="_blank" rel="noreferrer">Search the Karnataka State Bar Council roll</a></p>}
          {layer.number === 3 && <p className="text-sm"><a className="underline" href="https://belagavi.dcourts.gov.in/" target="_blank" rel="noreferrer">Belagavi District Court</a> · <a className="underline" href="https://services.ecourts.gov.in/ecourtindia_v6/casestatus/" target="_blank" rel="noreferrer">eCourts case status</a></p>}
          {checks.map(check => <details key={check.key} className="border-b border-[#e2d5c1]">
            <summary className="cursor-pointer py-3 text-sm font-medium">{check.label} <Status value={check.status} /></summary>
            <p className="pb-2 text-xs text-[#5b4a3b]">{check.mandatory ? "Mandatory check" : "Conditional check"}
              {check.reviewed_at && <> · Recorded {formatDate(check.reviewed_at)}</>}{check.reviewer_id && <> · Reviewer <span className="break-all font-mono">{check.reviewer_id}</span></>}</p>
            {editable ? <CheckEditor key={[check.key,check.reviewed_at,check.status].join("-")} check={check} file={file} save={save} busy={busy} />
              : <dl className="grid gap-2 pb-4 text-sm">{Object.entries({ "Internal finding": check.notes, "Applicant-visible remarks": check.remark, "Source URL": check.source_url, "Verification date": check.observed_on, "Evidence": file.documents.find(d => d.id === check.evidence_id)?.name, "Court": check.court, "Case reference": check.case_reference, "Appearance": check.appearance }).filter(([,v]) => v).map(([label,value]) => <div key={label}><dt className="text-xs text-[#5b4a3b]">{label}</dt><dd className="break-words">{value}</dd></div>)}</dl>}
          </details>)}
        </div>
      </details>;
    })}
  </section>;
}
