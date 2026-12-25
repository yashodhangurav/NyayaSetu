import Link from "next/link";

export function AdvocateMatchInline({ onClose }: { onClose: () => void; onRequestConsultation?: (name: string) => void }) {
  return <section className="mt-4 space-y-3 border border-[#e2d5c1] bg-[#fffaf2] p-4">
    <h3 className="font-serif text-xl">Find an advocate for your case</h3>
    <p className="text-sm">Choose a case to match by practice, court and language.</p>
    <div className="flex gap-4">
      <Link href="/dashboard/advocates" className="underline">Open advocate matching</Link>
      <button type="button" onClick={onClose} className="underline">Close</button>
    </div>
  </section>;
}
