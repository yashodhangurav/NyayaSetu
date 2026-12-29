import { api, getStoredToken } from "@/lib/api-client";
import { advocates as mockAdvocates, spokenLanguageLabels } from "@/data/dashboard-mock-data";
import type { VerificationBadge } from "@/services/advocate-onboarding";
import type { Advocate } from "@/types/dashboard";

export interface DirectoryAdvocate {
  id: string;
  full_name: string;
  enrolment: string;
  enrolment_year?: string;
  bar_council_name: string;
  education?: string;
  bio?: string;
  city: string;
  district?: string;
  state: string;
  office_address?: string;
  membership?: string;
  primary_practice: string;
  secondary_practice: string[];
  courts: string[];
  languages: string[];
  in_practice_years: number;
  modes: string[];
  availability: string;
  fixed_consultation_fee_inr: number | null;
  fee_max_inr?: number | null;
  cases_handled?: number | null;
  rating?: number | null;
  review_count?: number | null;
  profile_image_url?: string | null;
  is_verified?: boolean;
  badges: VerificationBadge[];
}

export interface DirectoryPage {
  items: DirectoryAdvocate[];
  total: number;
  page: number;
  page_size: number;
}

const MODE_LABELS: Record<string, string> = {
  video: "Video",
  phone: "Phone",
  "in-person": "In-person",
};

const DEMO_PORTRAITS: Record<string, string> = {
  adv_1: "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&q=80&w=400",
  adv_2: "https://images.unsplash.com/photo-1560250097-0b93528c311a?auto=format&fit=crop&q=80&w=400",
  adv_3: "https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&q=80&w=400",
  adv_4: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=400",
  adv_5: "https://images.unsplash.com/photo-1551836022-d5d88e9218df?auto=format&fit=crop&q=80&w=400",
  adv_6: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?auto=format&fit=crop&q=80&w=400",
  adv_7: "https://images.unsplash.com/photo-1594744803329-e58b31de8bf5?auto=format&fit=crop&q=80&w=400",
  adv_8: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=400",
  adv_9: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=400",
  adv_10: "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&q=80&w=400",
};

function toDirectoryAdvocate(adv: Advocate): DirectoryAdvocate {
  const [primary_practice = "Civil Litigation", ...secondary_practice] = adv.practiceAreas;
  const verifiedDate = adv.enrolmentDate || "2026-01-15";
  return {
    id: adv.id,
    full_name: adv.name,
    enrolment: adv.enrolmentNo,
    enrolment_year: adv.enrolmentDate ? adv.enrolmentDate.slice(0, 4) : undefined,
    bar_council_name: adv.stateBarCouncil,
    bio: adv.about,
    city: adv.city,
    district: adv.city,
    state: "Karnataka",
    primary_practice,
    secondary_practice,
    courts: adv.courts,
    languages: adv.languages.map((code) => spokenLanguageLabels[code] || code),
    in_practice_years: adv.experienceYears,
    modes: adv.modes.map((m) => MODE_LABELS[m] || m),
    availability: adv.nextAvailable.includes("T") ? "Mon–Sat · By appointment" : adv.nextAvailable,
    fixed_consultation_fee_inr: adv.feeMin,
    fee_max_inr: adv.feeMax,
    cases_handled: adv.casesHandled,
    rating: adv.rating,
    review_count: adv.reviewCount,
    profile_image_url: DEMO_PORTRAITS[adv.id] || null,
    is_verified: adv.verified,
    badges: [
      { label: "Documents submitted", date: verifiedDate },
      { label: "Identity checked", date: verifiedDate },
      { label: "Bar Council record checked", date: verifiedDate },
      { label: "Human review completed", date: verifiedDate },
    ],
  };
}

function getDemoDirectory(q: string, page: number, budget?: number): DirectoryPage {
  const term = q.trim().toLowerCase();
  const filtered = mockAdvocates
    .map(toDirectoryAdvocate)
    .filter((a) => {
      if (budget !== undefined && a.fixed_consultation_fee_inr !== null && a.fixed_consultation_fee_inr > budget) {
        return false;
      }
      if (!term) return true;
      const haystack = [
        a.full_name,
        a.primary_practice,
        ...a.secondary_practice,
        a.city,
        a.enrolment,
        a.bar_council_name,
        ...a.courts,
        ...a.languages,
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(term);
    });
  const page_size = 12;
  const start = (page - 1) * page_size;
  return {
    items: filtered.slice(start, start + page_size),
    total: filtered.length,
    page,
    page_size,
  };
}

const directory = "/api/v1/matching/advocates";
export async function listAdvocates(q: string, page: number, signal: AbortSignal, budget?: number): Promise<DirectoryPage> {
  const token = getStoredToken();
  if (token?.startsWith("jwt_mock_")) {
    return getDemoDirectory(q, page, budget);
  }
  const res = await api.get<DirectoryPage>(directory, { signal, cache: "no-store", params: { q, budget, page, page_size: 12 } });
  if (res.total === 0 && !q.trim() && budget === undefined) {
    return getDemoDirectory(q, page, budget);
  }
  return res;
}

export async function getAdvocateById(id: string, signal?: AbortSignal): Promise<DirectoryAdvocate> {
  if (id.startsWith("adv_")) {
    const found = mockAdvocates.find((a) => a.id === id);
    if (found) return toDirectoryAdvocate(found);
  }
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

export async function getCaseMatches(id: string, signal: AbortSignal, budget?: number, language?: string): Promise<{ matches: CaseMatch[] }> {
  const token = getStoredToken();
  if (token?.startsWith("jwt_mock_") || id.startsWith("case_")) {
    const langTerm = (language || "").trim().toLowerCase();
    const list = mockAdvocates
      .filter((a) => (budget === undefined || a.feeMin <= budget))
      .filter((a) => !langTerm || a.languages.some((l) => (spokenLanguageLabels[l] || l).toLowerCase().includes(langTerm)))
      .slice(0, 6)
      .map((a, idx) => ({
        advocate_id: a.id,
        full_name: a.name,
        match_explanation: `${a.practiceAreas.slice(0, 2).join(", ")} · ${a.courts[0]} · ${a.experienceYears} yrs experience`,
        match_score_percentage: Math.max(72, 94 - idx * 4),
      }));
    return { matches: list };
  }
  return api.get<{matches: CaseMatch[]}>("/api/v1/matching/cases/" + encodeURIComponent(id) + "/advocates", {
    signal, cache: "no-store", params: { max_budget_inr: budget, preferred_language: language || undefined }
  });
}
