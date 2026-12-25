import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Advocate application",
  robots: { index: false, follow: false },
};

export default function AdvocateLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-[70vh] bg-primary-bg px-4 py-8 text-ink sm:px-8 sm:py-12">
      <div className="mx-auto max-w-5xl">{children}</div>
    </div>
  );
}
