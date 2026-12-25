import { api } from "@/lib/api-client";
import type { VerificationBadge } from "@/services/advocate-onboarding";

export interface DirectoryAdvocate {
  id: string;
  full_name: string;
  enrolment: string;
  bar_council_name: string;
  city: string;
  state: string;
  primary_practice: string;
  secondary_practice: string[];
  courts: string[];
  languages: string[];
  in_practice_years: number;
  modes: string[];
  availability: string;
  fixed_consultation_fee_inr: number | null;
  badges: VerificationBadge[];
}

export interface DirectoryPage {
  items: DirectoryAdvocate[];
  total: number;
  page: number;
  page_size: number;
}

const directory = "/api/v1/matching/advocates";
export function listAdvocates(q: string, page: number, signal: AbortSignal, budget?: number) {
  return api.get<DirectoryPage>(directory, { signal, cache: "no-store", params: { q, budget, page, page_size: 12 } });
}

export function getAdvocateById(id: string, signal?: AbortSignal) {
  return api.get<DirectoryAdvocate>(directory + "/" + encodeURIComponent(id), { signal, cache: "no-store" });
}

export function reportAdvocate(id: string, reason: string) {
  return api.post("/api/v1/advocates/" + encodeURIComponent(id) + "/complaints", { reason });
}

export interface CaseMatch {
  advocate_id: string;
  full_name: string;
  match_explanation: string;
  match_score_percentage: number;
}

export function getCaseMatches(id: string, signal: AbortSignal, budget?: number, language?: string) {
  return api.get<{matches: CaseMatch[]}>("/api/v1/matching/cases/" + encodeURIComponent(id) + "/advocates", {
    signal, cache: "no-store", params: { max_budget_inr: budget, preferred_language: language || undefined }
  });
}
