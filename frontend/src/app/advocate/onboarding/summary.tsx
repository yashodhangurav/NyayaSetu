import { documentLabels, fieldGroups, steps } from "../form-model";
import type { ApplicationDocument } from "@/services/advocate-onboarding";

export function ApplicationSummary({ fields, documents, edit }: {
  fields: Record<string, string>; documents: ApplicationDocument[]; edit: (step: number) => void;
}) {
  return <div className="divide-y divide-line border-y border-line">{steps.slice(0,4).map((title, index) =>
    <section key={title} className="py-4">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="font-serif text-xl">{title}</h3>
        <button type="button" className="text-sm text-brand-dark underline" aria-label={`Edit ${title.toLowerCase()}`} onClick={() => edit(index + 1)}>Edit</button>
      </div>
      <dl className="mt-2 grid gap-x-5 gap-y-2 text-sm sm:grid-cols-2">
        {(fieldGroups[index] ?? []).map(field => <div key={field.key}><dt className="text-body">{field.label}</dt><dd className="break-words">{fields[field.key] || "Not supplied"}</dd></div>)}
        {Object.entries(documentLabels).filter(([kind]) => index === 0 ? kind === "photo" : index === 3 && kind !== "photo").map(([kind, label]) => {
          const doc = documents.find(item => item.kind === kind);
          return <div key={kind}><dt className="text-body">{label}</dt><dd className="break-all">{doc ? `${doc.sample ? "Demo sample · " : ""}${doc.name}` : "Not supplied"}</dd></div>;
        })}
      </dl>
    </section>)}</div>;
}
