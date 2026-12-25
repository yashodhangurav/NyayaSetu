import { useEffect, useState } from "react";
import Image from "next/image";
import { Button, Card, Modal } from "@/components/dashboard/ui";
import { statusLabel, type ApplicationDocument } from "@/services/advocate-onboarding";
import { verificationFile } from "@/services/advocate-verification-files";
import { review, reviewError, type ReviewApplication } from "@/services/dashboard/advocate-verification";
import type { SaveReview } from "./review-controls";

function DocumentViewer({ doc, close }: { doc: ApplicationDocument; close: () => void }) {
  const [content, setContent] = useState<{ url: string; type: string } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const request = new AbortController();
    let url: string | undefined;
    verificationFile(doc.id, request.signal).then(blob => {
      if (request.signal.aborted) return;
      url = URL.createObjectURL(blob);
      setContent({ url, type: blob.type.split(";")[0] });
    }).catch(err => { if (!request.signal.aborted) setError(reviewError(err)); });
    return () => { request.abort(); if (url) URL.revokeObjectURL(url); };
  }, [doc.id]);
  return <Modal open onClose={close} title={doc.name} description={doc.sample ? "Fictional sample document" : statusLabel(doc.kind)} size="lg">
    {error ? <p role="alert">{error}</p> : !content ? <p role="status">Opening private document…</p> : <>
      {["image/jpeg", "image/png", "image/webp"].includes(content.type)
        ? <Image unoptimized src={content.url} alt={statusLabel(doc.kind)} width={900} height={900} className="max-h-[58vh] w-full object-contain" />
        : ["application/pdf", "text/plain"].includes(content.type)
          ? <iframe sandbox="" src={content.url} title={doc.name} className="h-[52vh] w-full border border-[#e2d5c1]" />
          : <p>Download the file to inspect its contents.</p>}
      <a href={content.url} download={doc.name} className="mt-3 inline-block text-sm underline">Download private copy</a>
    </>}
  </Modal>;
}

export function EvidencePanel({ file, save, busy }: { file: ReviewApplication; save: SaveReview; busy: boolean }) {
  const [viewer, setViewer] = useState<ApplicationDocument | null>(null);
  return <Card className="space-y-4"><h2 className="font-serif text-2xl">Documents and evidence</h2>
    {file.documents.length ? <ul className="divide-y divide-[#e2d5c1]">{file.documents.map(doc => <li key={doc.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
      <div className="min-w-0"><span className="break-all text-sm">{doc.name}</span><small className="block text-[#5b4a3b]">{statusLabel(doc.kind)}{doc.sample ? " · Fictional sample" : ""}</small></div>
      <Button type="button" size="sm" variant="outline" aria-label={`View ${doc.name}`} onClick={() => setViewer(doc)}>View</Button>
    </li>)}</ul> : <p className="text-sm">No supporting files have been added.</p>}
    <form className="flex flex-wrap items-end gap-3" onSubmit={async event => {
      event.preventDefault();
      const form = event.currentTarget;
      const upload = new FormData(form).get("file");
      if (upload instanceof File && upload.size && await save(() => review.evidence(file.id, upload), "Evidence added.")) form.reset();
    }}>
      <label className="grid flex-1 gap-2 text-sm">Add dated supporting evidence
        <input type="file" name="file" required accept="application/pdf,image/jpeg,image/png" className="max-w-full border border-[#e2d5c1] p-2" />
      </label><Button type="submit" disabled={busy}>Upload evidence</Button>
    </form>
    {viewer && <DocumentViewer key={viewer.id} doc={viewer} close={() => setViewer(null)} />}
  </Card>;
}
