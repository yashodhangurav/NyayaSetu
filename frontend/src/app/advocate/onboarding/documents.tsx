"use client";

import { verificationFile } from "@/services/advocate-verification-files";
import { documentLabels } from "../form-model";
import type { ApplicationDocument } from "@/services/advocate-onboarding";

export function DocumentFields({ kinds, documents, disabled, onUpload, onRemove, onError }: {
  kinds: string[]; documents: ApplicationDocument[]; disabled: boolean;
  onUpload: (kind: string, file: File) => void; onRemove: (id: string) => void;
  onError: (message: string) => void;
}) {
  async function download(doc: ApplicationDocument) {
    try {
      const blob = await verificationFile(doc.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url; link.download = doc.name; link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) { onError(err instanceof Error ? err.message : "Could not download this file."); }
  }

  return <div className="divide-y divide-line">
    {kinds.map(kind => {
      const current = documents.find(doc => doc.kind === kind);
      const imageOnly = kind === "photo" || kind === "selfie";
      return <div key={kind} className="py-4">
        <label className="block text-sm font-medium" htmlFor={`file-${kind}`}>{documentLabels[kind]} {kind === "membership" && "(optional)"}</label>
        {kind === "selfie" && <p className="mt-1 text-sm text-body">A reviewer must separately witness and document liveness. A photograph alone cannot establish it.</p>}
        {current && <div className="mt-1 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm">
          <button type="button" onClick={() => void download(current)} className="break-all text-brand-dark underline">{current.sample ? "Demo sample · " : ""}{current.name}</button>
          <button type="button" disabled={disabled} onClick={() => onRemove(current.id)} className="text-body underline" aria-label={`Remove ${documentLabels[kind]}`}>Remove</button>
        </div>}
        <input type="file" disabled={disabled} id={`file-${kind}`} accept={imageOnly ? "image/png,image/jpeg" : "application/pdf,image/png,image/jpeg"}
          className="mt-2 block w-full text-sm file:mr-3 file:cursor-pointer file:rounded-[2px] file:border file:border-line file:bg-primary-bg file:px-3 file:py-2"
          aria-label={`${current ? "Replace" : "Upload"} ${documentLabels[kind]}`}
          onChange={e => { const file = e.currentTarget.files?.[0]; e.currentTarget.value = "";
            if (!file) return;
            if (file.size > 5 * 1024 * 1024) { onError("Choose a file of 5 MiB or less."); return; }
            onUpload(kind, file);
          }} />
      </div>;
    })}
  </div>;
}
