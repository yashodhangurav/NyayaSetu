import { api } from "@/lib/api-client";

const base = "/api/v1/advocates/onboarding";

export type ApplicationStatus = "DRAFT" | "SUBMITTED" | "UNDER_REVIEW" | "ACTION_REQUIRED" |
  "RESUBMITTED" | "APPROVED" | "REJECTED" | "SUSPENDED" | "RE_VERIFICATION_REQUIRED";
export type CheckStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED" | "ACTION_REQUIRED" |
  "INCONCLUSIVE" | "FAILED" | "NOT_APPLICABLE";

export interface VerificationCheck {
  key: string;
  label: string;
  layer: number;
  status: CheckStatus;
  mandatory: boolean;
  remark: string | null;
  reviewed_at: string | null;
}

export interface ApplicationDocument {
  id: string;
  kind: string;
  name: string;
  sample: boolean;
}

export interface VerificationBadge {
  label: string;
  date: string;
}

export interface AdvocateApplication {
  id: string;
  applicant_name: string;
  status: ApplicationStatus;
  fields: Record<string, string>;
  step: number;
  is_demo: boolean;
  demo_enabled: boolean;
  submitted_at: string | null;
  updated_at: string | null;
  progress: number;
  checks: VerificationCheck[];
  documents: ApplicationDocument[];
  badges: VerificationBadge[];
  remark: string | null;
  next_review_due: string | null;
  last_verified_at: string | null;
}

export const verificationLayers = [
  { number: 1, title: "Identity and supporting documents" },
  { number: 2, title: "Official Bar Council records" },
  { number: 3, title: "Court activity" },
  { number: 4, title: "Local professional presence" },
  { number: 5, title: "Final human review" },
] as const;

export function statusLabel(status: string) {
  const words = status.replaceAll("_", " ").toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export { destination as advocateDestination } from "@/app/advocate/form-model";

export const onboarding = {
  load: () => api.get<AdvocateApplication>(base, { cache: "no-store" }),
  save: (fields: Record<string, string>, step: number) =>
    api.patch<AdvocateApplication>(base, { fields, step }),
  demo: () => api.post<AdvocateApplication>(base + "/demo"),
  upload: (kind: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return api.upload<AdvocateApplication>(base + "/documents/" + encodeURIComponent(kind), body);
  },
  remove: (id: string) => api.delete(base + "/files/" + encodeURIComponent(id)),
  submit: (signature: string, consent: boolean, acknowledgement: boolean) =>
    api.post<AdvocateApplication>(base + "/submit", { signature, consent, acknowledgement }),
  reapply: () => api.post<AdvocateApplication>(base + "/reapply"),
};
