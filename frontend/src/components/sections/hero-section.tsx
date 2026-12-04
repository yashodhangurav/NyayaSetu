"use client";

import Link from "next/link";
import dynamic from "next/dynamic";
import { Container } from "@/components/layout/container";
import { ArrowRight } from "lucide-react";
import { motion } from "framer-motion";
import { LadyJusticeLoader } from "@/components/3d/lady-justice-canvas";

const LadyJustice3D = dynamic(
  () =>
    import("@/components/3d/lady-justice-canvas").then(
      (mod) => mod.LadyJusticeCanvas
    ),
  {
    ssr: false,
    loading: () => <LadyJusticeLoader />,
  }
);

export function HeroSection() {
  const highlights = [
    { label: "Grounded Law", value: "Indian Bare Acts & SC Rulings" },
    { label: "Verified Bar Roll", value: "District, High & Supreme Courts" },
    { label: "Multilingual", value: "English · हिन्दी · ಕನ್ನಡ" },
  ];

  return (
    <section className="relative overflow-hidden bg-[#f4efe6] py-8 sm:py-10 lg:py-0 lg:h-[calc(100vh-5rem)] min-h-[calc(100vh-5rem)] flex flex-col justify-center border-b border-[#e2d5c1]">
      {/* 1. Giant Background Watermark "NYAYA" */}
      <div
        className="pointer-events-none absolute bottom-[-15px] sm:bottom-0 left-0 right-0 overflow-hidden select-none z-0 flex justify-center"
        aria-hidden="true"
      >
        <span
          className="font-sans font-medium text-[130px] sm:text-[180px] md:text-[210px] lg:text-[240px] leading-[0.8] tracking-[-0.055em] text-transparent select-none"
          style={{
            backgroundImage:
              "linear-gradient(0deg, rgba(244, 239, 230, 0) 0%, rgb(233, 221, 202) 59%, rgb(227, 212, 189) 100%)",
            WebkitBackgroundClip: "text",
            backgroundClip: "text",
          }}
        >
          NYAYA
        </span>
      </div>

      <Container size="xl" className="relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          {/* Left Column: Eyebrow, Headline, Crisp Copy, Actions (Cols 1-7) */}
          <div className="lg:col-span-7 space-y-6">
            <motion.p
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
              className="text-[11px] font-sans uppercase tracking-[0.22em] font-semibold text-[#9a6a35]"
            >
              NyaySetu · Indian Legal Access
            </motion.p>

            {/* Main Headline */}
            <motion.h1
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              className="font-serif text-[34px] sm:text-[44px] md:text-[50px] lg:text-[52px] xl:text-[58px] leading-[1.04] tracking-[-0.035em] font-normal text-[#2a1c12]"
            >
              Legal Help Should Be Clear.
              <br />
              Justice <span className="text-[#9a6a35]">Should Be Accessible.</span>
            </motion.h1>

            {/* Concise Single Lede + Action Buttons */}
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
              className="space-y-6"
            >
              <p className="text-[15.5px] leading-[1.6] text-[#5b4a3b] max-w-xl">
                Preliminary guidance grounded directly in Indian statutes and Supreme Court precedents, paired with verified advocate discovery.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                {/* Compound Primary Button: Create Account */}
                <Link
                  href="/signup"
                  className="group inline-flex items-center bg-[#2a1c12] text-[#fffaf2] hover:bg-[#9a6a35] transition-colors rounded-[2px] overflow-hidden shadow-xs"
                >
                  <span className="px-5 py-3 text-[14px] font-semibold tracking-tight">
                    Create Account
                  </span>
                  <span className="flex items-center justify-center w-10 h-full py-3 border-l border-white/20 bg-[#fffaf2]/10 group-hover:bg-[#fffaf2]/20 transition-colors">
                    <ArrowRight className="h-4 w-4" />
                  </span>
                </Link>

                {/* Outline Secondary Button: Existing Login */}
                <Link
                  href="/login"
                  className="inline-flex items-center px-5 py-3 border-[1.5px] border-[#2a1c12] text-[#2a1c12] hover:bg-[#2a1c12] hover:text-[#fffaf2] transition-colors text-[14px] font-semibold rounded-[2px]"
                >
                  Login
                </Link>

                {/* Subtle Secondary Link: Explore Legal Topics */}
                <Link
                  href="/practices"
                  className="inline-flex items-center px-4 py-3 border border-[#e2d5c1] bg-[#fffaf2]/80 text-[#5b4a3b] hover:border-[#9a6a35] hover:text-[#2a1c12] transition-colors text-[14px] font-medium rounded-[2px]"
                >
                  Explore Legal Topics
                </Link>
              </div>

              {/* Minimal Editorial Capabilities Strip */}
              <div className="pt-4 border-t border-[#e2d5c1] grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-xl">
                {highlights.map((item) => (
                  <div key={item.label}>
                    <p className="text-[10.5px] font-sans uppercase tracking-[0.14em] font-semibold text-[#85725f]">
                      {item.label}
                    </p>
                    <p className="mt-0.5 text-[13px] font-medium text-[#2a1c12]">
                      {item.value}
                    </p>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>

          {/* Right Column: Lady Justice with Concentric Seal Ring (Cols 8-12) */}
          <div className="lg:col-span-5 relative flex items-center justify-center h-full min-h-[380px] sm:min-h-[440px] lg:min-h-[480px] xl:min-h-[520px]">
            {/* Concentric Rotating / Static Circular Seal Ring */}
            <div
              className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-0"
              aria-hidden="true"
            >
              <svg
                viewBox="0 0 400 400"
                className="w-[320px] h-[320px] sm:w-[400px] sm:h-[400px] lg:w-[440px] lg:h-[440px] xl:w-[480px] xl:h-[480px] overflow-visible"
              >
                <defs>
                  <path
                    id="hero-seal-path"
                    d="M200,200 m-168,0 a168,168 0 1,1 336,0 a168,168 0 1,1 -336,0"
                  />
                </defs>
                <circle
                  cx="200"
                  cy="200"
                  r="196"
                  fill="none"
                  stroke="rgb(154, 106, 53)"
                  strokeWidth="1"
                  opacity="0.38"
                />
                <motion.g
                  style={{ transformOrigin: "200px 200px" }}
                  animate={{ rotate: 360 }}
                  transition={{
                    duration: 60,
                    repeat: Infinity,
                    ease: "linear",
                  }}
                >
                  <circle
                    cx="200"
                    cy="200"
                    r="142"
                    fill="none"
                    stroke="rgb(154, 106, 53)"
                    strokeWidth="1"
                    strokeDasharray="2 6"
                    opacity="0.45"
                  />
                  <text
                    style={{
                      fontFamily: "General Sans, sans-serif",
                      fontWeight: 500,
                      fontSize: "13px",
                      letterSpacing: "0.34em",
                      fill: "rgb(124, 82, 38)",
                    }}
                    opacity="0.5"
                  >
                    <textPath href="#hero-seal-path" textLength="1040">
                      NYAYSETU · AI LEGAL ADVISOR & ADVOCATE NETWORK · BHARAT · ESTABLISHED 2026 ·
                    </textPath>
                  </text>
                </motion.g>
              </svg>
            </div>

            {/* Bronze 3D Statue */}
            <motion.div
              initial={{ opacity: 0, y: 20, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
              className="relative z-10 w-[220px] sm:w-[280px] lg:w-[310px] xl:w-[335px] aspect-[1200/2406] drop-shadow-[0_12px_24px_rgba(42,28,18,0.12)] max-h-[calc(100vh-10rem)]"
            >
              <LadyJustice3D />
            </motion.div>
          </div>
        </div>
      </Container>
    </section>
  );
}
