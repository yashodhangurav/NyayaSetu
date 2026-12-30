"use client";

import React from "react";
import Link from "next/link";
import {
  CalendarClock,
  ChevronDown,
  FileImage,
  Globe,
  HelpCircle,
  IndianRupee,
  MapPin,
  Scale,
  Sparkles,
  Users,
} from "lucide-react";
import type { ProblemUnderstandingResult } from "@/services/dashboard/chat-assistant";
import { Badge } from "@/components/dashboard/ui";
import { AssistantAnswerCard } from "./AssistantAnswerCard";

interface ProblemUnderstandingCardProps {
  result: ProblemUnderstandingResult;
  onSaveToCases: (title: string, summary: string) => void;
  onFollowUpClick: (prompt: string) => void;
  onShowToast: (message: string) => void;
}

export function ProblemUnderstandingCard({
  result,
  onSaveToCases,
  onFollowUpClick,
  onShowToast,
}: ProblemUnderstandingCardProps) {
  const urgencyTone: Record<ProblemUnderstandingResult["urgency"], "danger" | "warn" | "mint"> = {
    immediate: "danger",
    "time-bound": "warn",
    routine: "mint",
  };

  const urgencyLabel: Record<ProblemUnderstandingResult["urgency"], string> = {
    immediate: "Urgent",
    "time-bound": "Time-sensitive",
    routine: "Routine",
  };

  const { keyEntities } = result;
  const hasEntities =
    keyEntities.parties.length > 0 ||
    keyEntities.dates.length > 0 ||
    keyEntities.amounts.length > 0 ||
    keyEntities.sections_mentioned.length > 0 ||
    Boolean(keyEntities.location);

  return (
    <div className="space-y-4 animate-in-up">
      <div className="min-w-0 rounded-[2px] border border-[#d9cebd] border-t-[3px] border-t-[#966931] bg-[#fffaf2] px-4 py-5 text-[#2a1c12] sm:px-7 sm:py-6 [overflow-wrap:anywhere]">
        {/* Header Metadata Badges */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#e2d5c1]/80 pb-3.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/50 px-2.5 py-1 text-[11px] font-mono text-[#5b4a3b]">
              <Sparkles className="size-3 text-[#9a6a35]" aria-hidden="true" />
              {result.modelUsed}
            </span>
            <span className="inline-flex items-center gap-1 rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6] px-2.5 py-1 text-[11px] font-mono text-[#5b4a3b]">
              <Globe className="size-3 text-[#9a6a35]" aria-hidden="true" />
              {result.detectedLanguageName}
              {result.targetLanguage !== result.detectedLanguage
                ? ` → ${result.targetLanguageName}`
                : ""}
            </span>
            {result.imagesProcessed > 0 && (
              <span className="inline-flex items-center gap-1 rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6] px-2.5 py-1 text-[11px] font-mono text-[#5b4a3b]">
                <FileImage className="size-3 text-[#9a6a35]" aria-hidden="true" />
                {result.imagesProcessed} image{result.imagesProcessed > 1 ? "s" : ""}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Badge tone="neutral">{result.legalDomain}</Badge>
            <Badge tone={urgencyTone[result.urgency]}>{urgencyLabel[result.urgency]}</Badge>
          </div>
        </div>

        {/* Document / Scene Classification & Plain-Language Understanding */}
        <div className="mt-4 space-y-2.5">
          <p className="text-[11px] font-mono uppercase tracking-[0.12em] text-[#85725f]">
            {result.documentOrSceneType}
          </p>
          <p className="max-w-[68ch] whitespace-pre-line font-sans text-base leading-7 text-[#2a1c12]">
            {result.understanding}
          </p>
        </div>

        {/* Extracted Key Facts / Entities */}
        {hasEntities && (
          <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            {keyEntities.parties.length > 0 && (
              <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/25 p-3 space-y-1">
                <div className="flex items-center gap-1.5 text-[10.5px] font-sans uppercase tracking-[0.1em] font-semibold text-[#85725f]">
                  <Users className="size-3 text-[#9a6a35]" aria-hidden="true" />
                  Parties / Names
                </div>
                <p className="text-[#2a1c12] leading-relaxed font-medium">
                  {keyEntities.parties.join(" · ")}
                </p>
              </div>
            )}

            {keyEntities.dates.length > 0 && (
              <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/25 p-3 space-y-1">
                <div className="flex items-center gap-1.5 text-[10.5px] font-sans uppercase tracking-[0.1em] font-semibold text-[#b54708]">
                  <CalendarClock className="size-3 text-[#b54708]" aria-hidden="true" />
                  Dates / Deadlines
                </div>
                <p className="text-[#2a1c12] leading-relaxed font-mono font-medium">
                  {keyEntities.dates.join(" · ")}
                </p>
              </div>
            )}

            {keyEntities.amounts.length > 0 && (
              <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/25 p-3 space-y-1">
                <div className="flex items-center gap-1.5 text-[10.5px] font-sans uppercase tracking-[0.1em] font-semibold text-[#85725f]">
                  <IndianRupee className="size-3 text-[#9a6a35]" aria-hidden="true" />
                  Amounts Identified
                </div>
                <p className="text-[#2a1c12] leading-relaxed font-mono font-medium">
                  {keyEntities.amounts.join(" · ")}
                </p>
              </div>
            )}

            {(keyEntities.sections_mentioned.length > 0 || keyEntities.location) && (
              <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/25 p-3 space-y-1">
                <div className="flex items-center gap-1.5 text-[10.5px] font-sans uppercase tracking-[0.1em] font-semibold text-[#85725f]">
                  {keyEntities.sections_mentioned.length > 0 ? (
                    <Scale className="size-3 text-[#9a6a35]" aria-hidden="true" />
                  ) : (
                    <MapPin className="size-3 text-[#9a6a35]" aria-hidden="true" />
                  )}
                  Provisions & Location
                </div>
                <p className="text-[#2a1c12] leading-relaxed font-medium">
                  {[
                    ...keyEntities.sections_mentioned,
                    keyEntities.location ? `Location: ${keyEntities.location}` : null,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              </div>
            )}
          </div>
        )}

        {/* Collapsible Visible Text / Visual Reading */}
        {result.extractedText && (
          <details className="group mt-4 border-t border-[#ded4c5]">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-3 font-sans text-xs font-semibold uppercase tracking-[0.08em] text-[#5b4a3b] hover:text-[#2a1c12] [&::-webkit-details-marker]:hidden">
              <span>Visible text & visual details extracted from image</span>
              <ChevronDown
                className="size-4 shrink-0 text-[#816541] transition-transform group-open:rotate-180"
                aria-hidden="true"
              />
            </summary>
            <div className="pb-3">
              <div className="max-h-48 overflow-y-auto rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6] p-3 font-mono text-[11.5px] leading-relaxed whitespace-pre-wrap text-[#2a1c12]">
                {result.extractedText}
              </div>
            </div>
          </details>
        )}

        {/* Clarifying Questions */}
        {result.clarifyingQuestions.length > 0 && (
          <div className="mt-4 border-t border-[#ded4c5] pt-4">
            <p className="flex items-center gap-1.5 text-[11px] font-sans uppercase tracking-[0.1em] font-semibold text-[#85725f]">
              <HelpCircle className="size-3.5 text-[#9a6a35]" aria-hidden="true" />
              Clarify details to refine guidance
            </p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {result.clarifyingQuestions.map((question, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => onFollowUpClick(question)}
                  className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6] px-3 py-1.5 text-left text-xs text-[#2a1c12] transition-colors hover:border-[#9a6a35] hover:bg-[#ebe1d1]/60 cursor-pointer"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#e2d5c1]/70 pt-3 text-[11px] text-[#85725f]">
          <span>{result.disclaimer}</span>
          <Link
            href="/dashboard/advocates"
            className="font-semibold text-[#9a6a35] hover:underline whitespace-nowrap"
          >
            Consult an advocate →
          </Link>
        </div>
      </div>

      {/* Grounded Indian Statutory Citations & Next Steps if RAG matched */}
      {result.ragAnswer &&
        (result.ragAnswer.citations.length > 0 || result.ragAnswer.nextSteps.length > 0) && (
          <AssistantAnswerCard
            answer={result.ragAnswer}
            onSaveToCases={onSaveToCases}
            onFollowUpClick={onFollowUpClick}
            onShowToast={onShowToast}
          />
        )}
    </div>
  );
}
