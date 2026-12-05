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
    { label: "Grounded in law", value: "Indian Bare Acts & SC rulings" },
    { label: "Verified advocates", value: "Across District, High & Supreme Courts" },
    { label: "Multilingual", value: "English, हिन्दी, ಕನ್ನಡ + more" },
  ];

  return (
    <section className="relative overflow-hidden bg-[#f4efe6] py-10 sm:py-12 lg:py-14 border-b border-[#e2d5c1]">
      {/* Background watermark */}
      <div
        className="pointer-events-none absolute bottom-[-10px] sm:bottom-0 left-0 right-0 overflow-hidden select-none z-0 flex justify-center"
        aria-hidden="true"
      >
        <span
          className="font-sans font-medium text-[110px] sm:text-[160px] md:text-[200px] lg:text-[230px] leading-[0.8] tracking-[-0.055em] text-transparent select-none"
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
          {/* Left: copy */}
          <div className="lg:col-span-7 space-y-6">
            <motion.p
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
              className="text-[11px] font-sans uppercase tracking-[0.22em] font-semibold text-[#9a6a35]"
            >
              NyaySetu · Indian legal access
            </motion.p>

            <motion.h1
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              className="font-serif text-[36px] sm:text-[46px] md:text-[52px] lg:text-[56px] leading-[1.05] tracking-[-0.035em] font-normal text-[#2a1c12] max-w-2xl"
            >
              Legal help should be clear.
              <br />
              Justice <span className="text-[#9a6a35]">should be accessible.</span>
            </motion.h1>

            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
              className="space-y-6"
            >
              <p className="text-[15px] leading-[1.7] text-[#5b4a3b] max-w-xl">
                Understand your legal position in plain language, see the laws that apply, and connect with a verified advocate — all in one place.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                <Link
                  href="/signup"
                  className="group inline-flex items-center bg-[#2a1c12] text-[#fffaf2] hover:bg-[#9a6a35] transition-colors rounded-[2px] overflow-hidden shadow-xs"
                >
                  <span className="px-5 py-3 text-[14px] font-semibold tracking-tight">
                    Create account
                  </span>
                  <span className="flex items-center justify-center w-10 py-3 border-l border-white/20 bg-[#fffaf2]/10 group-hover:bg-[#fffaf2]/20 transition-colors">
                    <ArrowRight className="h-4 w-4" />
                  </span>
                </Link>

                <Link
                  href="/login"
                  className="inline-flex items-center px-5 py-3 border-[1.5px] border-[#2a1c12] text-[#2a1c12] hover:bg-[#2a1c12] hover:text-[#fffaf2] transition-colors text-[14px] font-semibold rounded-[2px]"
                >
                  Login
                </Link>

                <Link
                  href="/practices"
                  className="inline-flex items-center px-4 py-3 border border-[#e2d5c1] bg-[#fffaf2]/80 text-[#5b4a3b] hover:border-[#9a6a35] hover:text-[#2a1c12] transition-colors text-[14px] font-medium rounded-[2px]"
                >
                  Explore legal topics
                </Link>
              </div>

              <p className="text-[12px] text-[#85725f]">
                Free to start · No legal jargon · For citizens across India
              </p>

              <div className="pt-5 border-t border-[#e2d5c1] grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-xl">
                {highlights.map((item) => (
                  <div key={item.label}>
                    <p className="text-[10.5px] font-sans uppercase tracking-[0.14em] font-semibold text-[#85725f]">
                      {item.label}
                    </p>
                    <p className="mt-1 text-[13px] font-medium text-[#2a1c12] leading-snug">
                      {item.value}
                    </p>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>

          {/* Right: Lady Justice */}
          <div className="lg:col-span-5 relative flex items-center justify-center min-h-[340px] sm:min-h-[400px] lg:min-h-[440px]">
            <div
              className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-0"
              aria-hidden="true"
            >
              <svg
                viewBox="0 0 400 400"
                className="w-[300px] h-[300px] sm:w-[380px] sm:h-[380px] lg:w-[420px] lg:h-[420px] overflow-visible"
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
                  transition={{ duration: 60, repeat: Infinity, ease: "linear" }}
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
                      NYAYSETU · AI LEGAL ADVISOR &amp; ADVOCATE NETWORK · BHARAT · ESTABLISHED 2026 ·
                    </textPath>
                  </text>
                </motion.g>
              </svg>
            </div>

            <motion.div
              initial={{ opacity: 0, y: 20, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
              className="relative z-10 w-[200px] sm:w-[260px] lg:w-[290px] xl:w-[310px] aspect-[1200/2406] drop-shadow-[0_12px_24px_rgba(42,28,18,0.12)]"
            >
              <LadyJustice3D />
            </motion.div>
          </div>
        </div>
      </Container>
    </section>
  );
}
