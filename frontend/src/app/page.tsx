import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Container } from "@/components/layout/container";
import { HeroSection } from "@/components/sections/hero-section";
import { PracticesSlider } from "@/components/sections/practices-slider";
import { FaqSection } from "@/components/sections/faq-section";

export const metadata = {
  title: "NyaySetu (न्यायसेतु) · AI Legal Advisor & Advocate Matching · India",
  description:
    "Clear Indian statutory guidance, structured case roadmaps, and verified advocate discovery.",
};

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Explain Your Situation",
    body: "Ask in plain English, Hindi, or Kannada—no legal jargon required.",
  },
  {
    step: "02",
    title: "Get Grounded Provisions",
    body: "Receive applicable Indian Bare Acts, Supreme Court rulings, documents needed, and timelines.",
  },
  {
    step: "03",
    title: "Connect With Counsel",
    body: "Match with Bar Council-verified advocates by jurisdiction, practice area, and language.",
  },
];

export default function HomePage() {
  return (
    <div className="flex flex-col bg-[#f4efe6] text-[#2a1c12]">
      {/* 1. Hero Section */}
      <HeroSection />

      {/* 2. Minimal 3-Step Workflow Strip */}
      <section aria-label="How NyaySetu works" className="border-b border-[#e2d5c1] bg-[#fffaf2] py-16 lg:py-20">
        <Container size="xl">
          <div className="mb-10 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#9a6a35]">
                How It Works
              </p>
              <h2 className="mt-1 font-serif text-[30px] sm:text-[38px] leading-[1.1] tracking-[-0.03em] font-normal text-[#2a1c12]">
                From question to clear next steps.
              </h2>
            </div>
            <Link
              href="/login"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#9a6a35] hover:text-[#2a1c12] transition-colors"
            >
              Start free assessment <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {WORKFLOW_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/50 p-6 space-y-3"
              >
                <span className="font-mono text-xs font-semibold tracking-widest text-[#9a6a35]">
                  {item.step}
                </span>
                <h3 className="font-serif text-[22px] font-normal text-[#2a1c12]">
                  {item.title}
                </h3>
                <p className="text-sm leading-relaxed text-[#5b4a3b]">
                  {item.body}
                </p>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* 3. Practices Carousel */}
      <PracticesSlider />

      {/* 4. Frequently Asked Questions */}
      <FaqSection />

      {/* 5. Minimal Closing CTA */}
      <section className="bg-[#24180f] text-[#f3ece1] py-16 lg:py-20 border-t border-[#3f2c1f]">
        <Container size="xl">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-6">
            <div className="space-y-2 max-w-xl">
              <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#d1a46a]">
                Get Started
              </p>
              <h2 className="font-serif text-[30px] sm:text-[38px] leading-[1.1] font-normal text-[#fffaf2]">
                Know your rights before you act.
              </h2>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-[2px] bg-[#9a6a35] px-6 py-3 text-sm font-semibold text-[#fffaf2] hover:bg-[#b58146] transition-colors"
              >
                Open Legal Assistant <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/people"
                className="inline-flex items-center rounded-[2px] border border-[#d1a46a]/50 px-6 py-3 text-sm font-semibold text-[#f3ece1] hover:border-[#f3ece1] transition-colors"
              >
                Browse Advocates
              </Link>
            </div>
          </div>
        </Container>
      </section>
    </div>
  );
}
