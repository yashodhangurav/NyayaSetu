import Link from "next/link";
import { ArrowRight, ShieldCheck, Languages, Scale, IndianRupee } from "lucide-react";
import { Container } from "@/components/layout/container";
import { HeroSection } from "@/components/sections/hero-section";
import { PracticesSlider } from "@/components/sections/practices-slider";
import { FaqSection } from "@/components/sections/faq-section";

export const metadata = {
  title: "NyaySetu — AI Legal Advisor & Advocate Matching | India",
  description:
    "Clear Indian statutory guidance, structured case roadmaps, and verified advocate discovery.",
};

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Explain your situation",
    body: "Share your issue in plain English, Hindi, or Kannada — no legal jargon needed.",
  },
  {
    step: "02",
    title: "Get grounded guidance",
    body: "See applicable Bare Acts, key rulings, required documents, and timelines.",
  },
  {
    step: "03",
    title: "Connect with counsel",
    body: "Match with Bar Council–verified advocates by practice, court, and language.",
  },
];

const TRUST_STATS = [
  { value: "2,800+", label: "Verified advocates" },
  { value: "28", label: "Courts & tribunals covered" },
  { value: "6", label: "Indian languages supported" },
  { value: "₹999", label: "Consultations from" },
];

const TRUST_POINTS = [
  {
    icon: Scale,
    title: "Grounded in Indian law",
    body: "Guidance mapped to Bare Acts and Supreme Court precedents — not generic AI answers.",
  },
  {
    icon: ShieldCheck,
    title: "Bar Council–compliant",
    body: "A client-driven directory. No solicitation, no paid rankings — advocates verified on merit.",
  },
  {
    icon: Languages,
    title: "Built for Bharat",
    body: "Use NyaySetu in English, Hindi, Kannada, Marathi, Tamil, or Telugu.",
  },
  {
    icon: IndianRupee,
    title: "Transparent pricing",
    body: "Consultation fees shown upfront in INR, so you know the cost before you commit.",
  },
];

export default function HomePage() {
  return (
    <div className="flex flex-col bg-[#f4efe6] text-[#2a1c12]">
      <HeroSection />

      {/* How it works */}
      <section aria-label="How NyaySetu works" className="border-b border-[#e2d5c1] bg-[#fffaf2] py-14 lg:py-16">
        <Container size="xl">
          <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#9a6a35]">
                How it works
              </p>
              <h2 className="mt-2 font-serif text-[30px] sm:text-[36px] leading-[1.1] tracking-[-0.03em] font-normal text-[#2a1c12]">
                From question to clear next steps.
              </h2>
            </div>
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#9a6a35] hover:text-[#2a1c12] transition-colors shrink-0"
            >
              Start free assessment <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {WORKFLOW_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/50 p-5"
              >
                <span className="font-mono text-[11px] font-semibold tracking-widest text-[#9a6a35]">
                  {item.step}
                </span>
                <h3 className="mt-2 font-serif text-[20px] font-normal text-[#2a1c12]">
                  {item.title}
                </h3>
                <p className="mt-1.5 text-[13px] leading-relaxed text-[#5b4a3b]">
                  {item.body}
                </p>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* Credibility stats */}
      <section aria-label="Platform at a glance" className="border-b border-[#e2d5c1] bg-[#f4efe6]">
        <Container size="xl">
          <div className="grid grid-cols-2 lg:grid-cols-4 divide-y divide-x-0 sm:divide-y-0 sm:divide-x divide-[#e2d5c1]">
            {TRUST_STATS.map((stat) => (
              <div key={stat.label} className="px-4 sm:px-6 py-8 text-center">
                <div className="font-serif text-[34px] sm:text-[40px] leading-none font-normal text-[#2a1c12]">
                  {stat.value}
                </div>
                <div className="mt-2 text-[12px] font-sans font-medium tracking-wide text-[#705c49]">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* Practices */}
      <PracticesSlider />

      {/* Why NyaySetu / trust */}
      <section aria-label="Why NyaySetu" className="border-b border-[#e2d5c1] bg-[#fffaf2] py-14 lg:py-16">
        <Container size="xl">
          <div className="max-w-2xl mb-8">
            <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#9a6a35]">
              Why NyaySetu
            </p>
            <h2 className="mt-2 font-serif text-[30px] sm:text-[36px] leading-[1.1] tracking-[-0.03em] font-normal text-[#2a1c12]">
              Built for clarity, trust, and access.
            </h2>
            <p className="mt-3 text-[14px] leading-relaxed text-[#5b4a3b] max-w-xl">
              Legal help in India can feel opaque. NyaySetu gives citizens a clear starting point — before they step into a courtroom or a consultation.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {TRUST_POINTS.map((point) => {
              const Icon = point.icon;
              return (
                <div key={point.title} className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/40 p-5">
                  <Icon className="h-5 w-5 text-[#9a6a35]" strokeWidth={1.5} />
                  <h3 className="mt-3 font-sans text-[14px] font-semibold text-[#2a1c12]">
                    {point.title}
                  </h3>
                  <p className="mt-1.5 text-[13px] leading-relaxed text-[#5b4a3b]">
                    {point.body}
                  </p>
                </div>
              );
            })}
          </div>

          <p className="mt-8 text-[12px] leading-relaxed text-[#85725f] max-w-3xl border-t border-[#e2d5c1] pt-5">
            <span className="font-semibold text-[#5b4a3b]">Note:</span> NyaySetu provides AI-assisted preliminary legal information, not legal advice or representation. In line with Bar Council of India rules, advocates on the platform do not solicit work or advertise.
          </p>
        </Container>
      </section>

      <FaqSection />

      {/* Closing CTA */}
      <section className="bg-[#24180f] text-[#f3ece1] py-14 lg:py-16 border-t border-[#3f2c1f]">
        <Container size="xl">
          <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-8">
            <div className="max-w-xl">
              <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#d1a46a]">
                Get started
              </p>
              <h2 className="mt-2 font-serif text-[30px] sm:text-[38px] leading-[1.1] font-normal text-[#fffaf2]">
                Know your rights before you act.
              </h2>
              <p className="mt-3 text-[14px] leading-relaxed text-[#b8a695] max-w-md">
                Free preliminary assessment. Verified advocates. Clear next steps.
              </p>
            </div>
            <div className="flex flex-wrap gap-3 shrink-0">
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-[2px] bg-[#9a6a35] px-6 py-3 text-sm font-semibold text-[#fffaf2] hover:bg-[#b58146] transition-colors"
              >
                Talk to Legal Assistant <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/people"
                className="inline-flex items-center rounded-[2px] border border-[#d1a46a]/50 px-6 py-3 text-sm font-semibold text-[#f3ece1] hover:border-[#f3ece1] transition-colors"
              >
                Find an advocate
              </Link>
            </div>
          </div>
        </Container>
      </section>
    </div>
  );
}
