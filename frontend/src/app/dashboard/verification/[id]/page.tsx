"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { PageHeader } from "@/components/dashboard/shared";
import { Button, Card } from "@/components/dashboard/ui";
import { useAuth } from "@/lib/auth-context";
import { formatDate, formatDateTime } from "@/lib/dashboard-utils";
import { statusLabel } from "@/services/advocate-onboarding";
import { review, reviewError, type ReviewApplication } from "@/services/dashboard/advocate-verification";
import { CaseActions } from "../case-actions";
import { EvidencePanel } from "../evidence-panel";
import { ReviewControls, Status, type SaveReview } from "../review-controls";

function Dossier({ id }: { id: string }) {
  const [file, setFile] = useState<ReviewApplication | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const writing = useRef(false);
  useEffect(() => {
    const request = new AbortController();
    review.detail(id, request.signal).then(result => {
      if (!request.signal.aborted) setFile(result);
    }).catch(err => { if (!request.signal.aborted) setError(reviewError(err)); });
    return () => request.abort();
  }, [id, refresh]);

  const save: SaveReview = async (operation, success) => {
    if (writing.current) return false;
    writing.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await operation();
      setNotice(success);
      try {
        setFile(await review.detail(id));
      } catch (err) {
        setFile(null);
        setError("The action was recorded. Reload the file to continue. " + reviewError(err));
      }
      return true;
    } catch (err) {
      setError(reviewError(err));
      return false;
    } finally {
      writing.current = false;
      setBusy(false);
    }
  };

  return <>
    <PageHeader title={file?.applicant_name || "Application review"} backTo="/dashboard/verification" />
    {error && <p role="alert" className="mb-4 border-l-2 border-[#91392c] bg-[#fffaf2] p-3 text-sm text-[#91392c]">{error}</p>}
    {notice && <p role="status" className="mb-4 border-l-2 border-[#9a6a35] bg-[#fffaf2] p-3 text-sm">{notice}</p>}
    {!file ? error ? <Button onClick={() => { setError(""); setRefresh(n => n + 1); }}>Reload application</Button> : <p role="status">Loading application…</p> :
      <fieldset disabled={busy} className="min-w-0 space-y-6 border-0 p-0">
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2"><span className="break-all font-mono text-sm">{file.id}</span>
            <div className="flex gap-2">{file.is_demo && <strong className="text-sm">Demo application</strong>}<Status value={file.status} /></div></div>
          <dl className="grid gap-4 text-sm sm:grid-cols-3">
            <div><dt className="text-[#5b4a3b]">Submitted</dt><dd>{file.submitted_at ? formatDate(file.submitted_at) : "Awaiting submission"}</dd></div>
            <div><dt className="text-[#5b4a3b]">Last verified</dt><dd>{file.last_verified_at ? formatDate(file.last_verified_at) : "Awaiting approval"}</dd></div>
            <div><dt className="text-[#5b4a3b]">Next platform review</dt><dd>{file.next_review_due ? formatDate(file.next_review_due) : "Unscheduled"}</dd></div>
          </dl>
          <details className="border-t border-[#e2d5c1] pt-3"><summary className="cursor-pointer font-medium">Application details</summary>
            <dl className="mt-3 grid gap-4 text-sm sm:grid-cols-2">{Object.entries(file.fields).map(([key, value]) => <div key={key}>
              <dt className="text-[#5b4a3b]">{statusLabel(key)}</dt><dd className="break-words whitespace-pre-wrap">{value || "—"}</dd></div>)}</dl>
          </details>
        </Card>
        <EvidencePanel file={file} save={save} busy={busy} />
        <div><h2 className="mb-3 font-serif text-2xl">Verification checklist</h2>
          <ReviewControls file={file} save={save} busy={busy} /></div>
        <CaseActions file={file} save={save} busy={busy} />
        <Card><details><summary className="cursor-pointer font-serif text-2xl">Decision history</summary>
          {file.audit.length ? <ol className="mt-3 divide-y divide-[#e2d5c1]">{file.audit.map((entry, index) =>
            <li key={entry.created_at + entry.action + index} className="py-3 text-sm"><h3 className="font-medium">{statusLabel(entry.action)}</h3>
              <p className="break-words text-xs text-[#5b4a3b]">{formatDateTime(entry.created_at)} · {entry.actor_id || "System"}</p>
              <dl className="mt-2 grid gap-1">{Object.entries(entry.payload_snapshot || {}).filter(([,value]) => value != null && value !== "").map(([key, value]) =>
                <div key={key}><dt className="inline text-[#5b4a3b]">{statusLabel(key)} · </dt>
                  <dd className="inline break-words">{typeof value === "object" ? JSON.stringify(value) : String(value)}</dd></div>)}</dl>
            </li>)}</ol> : <p className="py-3 text-sm">No review actions recorded.</p>}
        </details></Card>
      </fieldset>}
  </>;
}

export default function VerificationReviewPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  if (!user) return <p role="status">Checking dashboard access…</p>;
  return user.role === "admin" ? <Dossier key={user.id + id} id={id} /> : <p role="alert">Administrator access is required to review applications.</p>;
}
