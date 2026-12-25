import { useState } from "react";
import { Button, Card, Field, Input, Select, Textarea } from "@/components/dashboard/ui";
import { statusLabel } from "@/services/advocate-onboarding";
import { review, type ActionName, type ReviewApplication } from "@/services/dashboard/advocate-verification";
import { EvidenceChoice, formValue, type SaveReview } from "./review-controls";

const actionLabels: Record<ActionName, string> = {
  assign: "Assign reviewer", flag: "Flag for senior review", senior_review: "Record senior spot-check",
  approve: "Approve application", reject: "Reject application", request_correction: "Request correction",
  suspend: "Suspend profile", investigate: "Investigate complaint", resolve: "Resolve complaint",
  reinstate: "Reinstate profile", reverify: "Open re-verification", purge: "Delete retained evidence",
};

function availableActions(file: ReviewApplication) {
  const actions: ActionName[] = ["assign"];
  if (["SUBMITTED", "RESUBMITTED", "UNDER_REVIEW", "RE_VERIFICATION_REQUIRED"].includes(file.status)) {
    actions.push("flag", "senior_review", "request_correction", "approve", "reject");
  }
  if (file.status === "APPROVED") actions.push("reverify");
  if (file.status === "SUSPENDED") actions.push("reinstate");
  if (file.complaints.some(c => c.status !== "RESOLVED")) {
    actions.push("investigate", "resolve");
    if (["APPROVED", "RE_VERIFICATION_REQUIRED"].includes(file.status)) actions.push("suspend");
  }
  if (["REJECTED", "DRAFT"].includes(file.status)) actions.push("purge");
  return actions;
}

export function CaseActions({ file, save, busy }: { file: ReviewApplication; save: SaveReview; busy: boolean }) {
  const [action, setAction] = useState<ActionName | "">("");
  const [sequence, setSequence] = useState(0);
  const complaints = file.complaints.filter(c => action === "reinstate" || c.status !== "RESOLVED");
  const complaintAction = ["suspend", "investigate", "resolve", "reinstate"].includes(action);
  const actions = availableActions(file);
  const chosen = action && actions.includes(action) ? action : "";
  return <Card className="space-y-4">
    <h2 className="font-serif text-2xl">Case management</h2>
    <p className="text-sm">Assigned reviewer <span className="break-all font-mono">{file.assigned_to || "Unassigned"}</span>
      {file.flagged && <strong className="ml-3 text-[#91392c]">Senior review required</strong>}</p>
    {file.complaints.length > 0 && <section aria-label="Complaints" className="space-y-2"><h3 className="font-medium">Complaints</h3>
      {file.complaints.map(c => <details key={c.id} className="border-l-2 border-[#d1a46a] pl-3 text-sm">
        <summary className="cursor-pointer">{statusLabel(c.status)} · <span className="break-all font-mono">{c.id}</span></summary>
        <p className="py-2 whitespace-pre-wrap">{c.reason}</p>{c.resolution && <p className="pb-2">Resolution · {c.resolution}</p>}
      </details>)}</section>}
    <Field htmlFor="review-action" label="Review action"><Select id="review-action" value={chosen} onChange={e => setAction(e.target.value as ActionName)}>
      <option value="">Choose an action</option>{actions.map(a => <option key={a} value={a}>{actionLabels[a]}</option>)}</Select></Field>
    {chosen && <form key={chosen + sequence} className="grid gap-4 sm:grid-cols-2" onSubmit={async event => {
      event.preventDefault();
      const data = new FormData(event.currentTarget);
      if (await save(() => review.action(file.id, {
        action: chosen, reason: formValue(data, "reason") || "", remark: formValue(data, "remark"),
        reviewer_id: formValue(data, "reviewer_id"), complaint_id: formValue(data, "complaint_id"), evidence_id: formValue(data, "evidence_id"),
      }), actionLabels[chosen] + " — recorded.")) { setAction(""); setSequence(n => n + 1); }
    }}>
      {chosen === "assign" && <Field label="Administrator account ID" htmlFor="reviewer-id"><Input id="reviewer-id" required name="reviewer_id" maxLength={36} /></Field>}
      {complaintAction && <Field label="Complaint" htmlFor="complaint-id"><Select id="complaint-id" name="complaint_id" required={chosen !== "reinstate"}>
        <option value="">Choose complaint</option>{complaints.map(c => <option key={c.id} value={c.id}>{statusLabel(c.status)} · {c.id}</option>)}</Select></Field>}
      <EvidenceChoice documents={file.documents} />
      <Field label="Internal reason" htmlFor="action-reason"><Textarea id="action-reason" name="reason" required maxLength={2000} /></Field>
      <Field label="Applicant-visible explanation" htmlFor="action-remark"><Textarea id="action-remark" name="remark" maxLength={1500}
        required={["approve", "reject", "request_correction", "suspend", "reinstate"].includes(chosen)} /></Field>
      {chosen === "purge" && <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" required />I confirm permanent deletion according to the retention policy.</label>}
      <Button type="submit" disabled={busy} className="justify-self-start">{actionLabels[chosen]}</Button>
    </form>}
  </Card>;
}
