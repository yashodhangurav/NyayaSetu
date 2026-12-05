"use client";

import * as React from "react";
import { Container } from "@/components/layout/container";
import { faqs } from "@/data/faqs";

export function FaqSection() {
  const [openIndex, setOpenIndex] = React.useState<number | null>(0);

  const toggle = (idx: number) => {
    setOpenIndex((prev) => (prev === idx ? null : idx));
  };

  const displayFaqs = faqs.slice(0, 4);

  return (
    <section className="border-b border-[#e2d5c1] bg-[#f4efe6] py-14 lg:py-16">
      <Container size="xl">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-start">
          <div className="lg:col-span-4 space-y-3">
            <p className="text-[11px] font-sans uppercase tracking-[0.2em] font-semibold text-[#9a6a35]">
              Common questions
            </p>
            <h2 className="font-serif text-[30px] sm:text-[38px] leading-[1.1] tracking-[-0.03em] font-normal text-[#2a1c12]">
              Questions,
              <br />
              <span className="text-[#a89682]">answered.</span>
            </h2>
            <p className="text-[13px] text-[#5b4a3b] leading-relaxed max-w-xs pt-1">
              Need help? Call <span className="font-medium text-[#2a1c12]">1800-NYAY-SETU</span> (1800-692-9273).
            </p>
          </div>

          <div className="lg:col-span-8 divide-y divide-[#e2d5c1] border-y border-[#e2d5c1]">
            {displayFaqs.map((faq, idx) => {
              const isOpen = openIndex === idx;
              return (
                <div key={faq.id} className="py-4 sm:py-5">
                  <button
                    type="button"
                    onClick={() => toggle(idx)}
                    className="w-full flex items-start justify-between gap-4 text-left group cursor-pointer"
                    aria-expanded={isOpen}
                  >
                    <span className="font-sans font-medium text-[15px] sm:text-[16px] leading-snug text-[#2a1c12] group-hover:text-[#9a6a35] transition-colors">
                      {faq.question}
                    </span>
                    <span className="flex items-center justify-center w-6 h-6 rounded-full border border-[#e2d5c1] text-[#705c49] group-hover:border-[#9a6a35] group-hover:text-[#9a6a35] transition-colors shrink-0 text-sm leading-none mt-0.5">
                      {isOpen ? "−" : "+"}
                    </span>
                  </button>

                  {isOpen && (
                    <div className="pt-3 pr-10 text-[13px] sm:text-[14px] leading-[1.7] text-[#5b4a3b]">
                      {faq.answer}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </Container>
    </section>
  );
}
