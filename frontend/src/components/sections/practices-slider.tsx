"use client";

import * as React from "react";
import Image from "next/image";
import Link from "next/link";
import { Container } from "@/components/layout/container";
import { practices } from "@/data/practices";
import { ArrowLeft, ArrowRight } from "lucide-react";

export function PracticesSlider() {
  const [currentIndex, setCurrentIndex] = React.useState(0);
  const scrollRef = React.useRef<HTMLDivElement>(null);

  const scrollToIndex = (index: number) => {
    if (scrollRef.current) {
      const card = scrollRef.current.children[index] as HTMLElement;
      if (card) {
        scrollRef.current.scrollTo({
          left: card.offsetLeft - 24,
          behavior: "smooth",
        });
      }
    }
    setCurrentIndex(index);
  };

  const handlePrev = () => scrollToIndex(Math.max(0, currentIndex - 1));
  const handleNext = () => scrollToIndex(Math.min(practices.length - 1, currentIndex + 1));

  const handleScroll = () => {
    if (scrollRef.current) {
      const scrollLeft = scrollRef.current.scrollLeft;
      const cardWidth = scrollRef.current.firstElementChild
        ? (scrollRef.current.firstElementChild as HTMLElement).offsetWidth + 24
        : 440;
      const newIdx = Math.round(scrollLeft / cardWidth);
      if (newIdx !== currentIndex && newIdx >= 0 && newIdx < practices.length) {
        setCurrentIndex(newIdx);
      }
    }
  };

  return (
    <section className="border-b border-[#e2d5c1] bg-[#f4efe6] py-14 lg:py-16 overflow-hidden">
      <Container size="xl">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between mb-8">
          <div className="max-w-2xl">
            <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#9a6a35]">
              Areas of law
            </p>
            <h2 className="mt-2 font-serif text-[30px] sm:text-[38px] leading-[1.1] tracking-[-0.03em] font-normal text-[#2a1c12]">
              Find help for your <span className="text-[#9a6a35]">legal matter.</span>
            </h2>
            <p className="mt-3 text-[14px] text-[#5b4a3b] leading-relaxed max-w-xl">
              Browse common issues and connect with a Bar Council–verified advocate. Consultation fees shown upfront.
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={handlePrev}
              disabled={currentIndex === 0}
              className="p-2.5 border border-[#e2d5c1] bg-[#fffaf2] text-[#2a1c12] disabled:opacity-35 hover:bg-[#ebe1d1] transition-colors cursor-pointer disabled:cursor-not-allowed rounded-[2px]"
              aria-label="Previous"
            >
              <ArrowLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={handleNext}
              disabled={currentIndex >= practices.length - 1}
              className="p-2.5 border border-[#e2d5c1] bg-[#fffaf2] text-[#2a1c12] disabled:opacity-35 hover:bg-[#ebe1d1] transition-colors cursor-pointer disabled:cursor-not-allowed rounded-[2px]"
              aria-label="Next"
            >
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="overflow-visible">
          <div
            ref={scrollRef}
            onScroll={handleScroll}
            className="flex gap-5 overflow-x-auto snap-x snap-mandatory scroll-smooth hide-scrollbar pb-4"
          >
            {practices.map((practice) => (
              <Link
                key={practice.id}
                href={`/practices#${practice.slug}`}
                className="group relative w-[82vw] sm:w-[320px] lg:w-[340px] aspect-[4/5] shrink-0 snap-start rounded-[2px] overflow-hidden border border-[#e2d5c1] flex flex-col justify-between p-5 shadow-[0_6px_24px_rgba(42,28,18,0.06)] hover:border-[#9a6a35] transition-all"
              >
                <div className="absolute inset-0 z-0">
                  <Image
                    src={practice.image || "https://images.unsplash.com/photo-1453733197781-79dfb8c54146?auto=format&fit=crop&q=80&w=800"}
                    alt={practice.title}
                    fill
                    sizes="(max-width: 640px) 82vw, 340px"
                    className="object-cover object-center transition-transform duration-700 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#140b06] via-[#140b06]/75 via-45% to-[#140b06]/15" />
                </div>

                <div className="relative z-10 flex items-center justify-between">
                  <span className="px-2 py-0.5 bg-[#fffaf2]/95 border border-[#e2d5c1] text-[11px] font-mono font-medium text-[#2a1c12] rounded-[1px]">
                    {practice.num}
                  </span>
                  <span className="px-2.5 py-0.5 bg-[#fffaf2]/95 border border-[#e2d5c1] text-[11px] font-mono font-medium text-[#2a1c12] rounded-[1px]">
                    {practice.startingFee}
                  </span>
                </div>

                <div className="relative z-10 space-y-2">
                  <h3 className="font-serif text-[24px] sm:text-[26px] font-normal leading-[1.15] text-[#fffaf2] group-hover:text-[#d1a46a] transition-colors">
                    {practice.title}
                  </h3>
                  <p className="text-[13px] leading-[1.55] text-[#f3ece1]/90 line-clamp-2">
                    {practice.tagline}
                  </p>
                  <div className="pt-2 flex items-center justify-between text-[11px] text-[#d1a46a]">
                    <span className="font-medium">View details</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between gap-4">
          <div className="flex space-x-2">
            {practices.map((_, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => scrollToIndex(idx)}
                className={`h-1.5 transition-all cursor-pointer rounded-full ${
                  idx === currentIndex ? "w-6 bg-[#2a1c12]" : "w-1.5 bg-[#d6c8b3] hover:bg-[#85725f]"
                }`}
                aria-label={`Go to slide ${idx + 1}`}
              />
            ))}
          </div>
          <Link
            href="/practices"
            className="text-[13px] font-semibold text-[#9a6a35] hover:text-[#2a1c12] transition-colors inline-flex items-center gap-1.5"
          >
            View all areas <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </Container>
    </section>
  );
}
