import { api, ApiError } from "@/lib/api-client";
import type { AdvocateApplication, ApplicationStatus, CheckStatus, VerificationCheck } from "@/services/advocate-onboarding";

const base = "/api/v1/admin/applications";
const applicationPath = (id: string) => base + "/" + encodeURIComponent(id);

export type QueueItem = Pick<AdvocateApplication, "id" | "applicant_name" | "status" | "next_review_due">;
export interface QueueFilter { q: string; status: ApplicationStatus | ""; due: boolean }
export interface ReviewCheck extends VerificationCheck {
  evidence_id: string | null;
  source_url: string | null;
  observed_on: string | null;
  notes: string | null;
  reviewer_id: string | null;
  court?: string;
  case_reference?: string;
  appearance?: string;
}
export interface Complaint {
  id: string;
  reason: string;
  status: string;
  resolution?: string;
}
export interface AuditEntry {
  action: string;
  actor_id: string | null;
  created_at: string;
  payload_snapshot: Record<string, unknown> | null;
}
export interface ReviewApplication extends AdvocateApplication {
  assigned_to: string | null;
  flagged: boolean;
  checks: ReviewCheck[];
  complaints: Complaint[];
  audit: AuditEntry[];
}
export interface ReviewResult {
  status: CheckStatus;
  reason: string;
  remark?: string;
  evidence_id?: string;
  source_url?: string;
  observed_on?: string;
  court?: string;
  case_reference?: string;
  appearance?: string;
}
export type ActionName = "assign" | "flag" | "senior_review" | "approve" | "reject" | "request_correction"
  | "suspend" | "investigate" | "resolve" | "reinstate" | "reverify" | "purge";
export interface ReviewAction {
  action: ActionName;
  reason: string;
  remark?: string;
  reviewer_id?: string;
  complaint_id?: string;
  evidence_id?: string;
}

export function reviewError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 429) return "Too many requests. Wait a moment and try again.";
    const data = error.data as { request_id?: string; error?: { details?: Record<string, unknown> } } | null;
    const details = data?.error?.details;
    const detail = details && Object.entries(details).map(([key, value]) =>
      key.replaceAll("_", " ") + " · " + (Array.isArray(value) ? value.join(", ") : String(value))
    ).join(" / ");
    return [error.message, detail, data?.request_id && `Request ${data.request_id}`].filter(Boolean).join(" — ");
  }
  return error instanceof Error ? error.message : "The request could not be completed.";
}

export const review = {
  queue: (filters: QueueFilter, signal: AbortSignal) =>
    api.get<{ items: QueueItem[]; total: number }>(base, {
      params: { q: filters.q || undefined, status: filters.status || undefined, due: filters.due || undefined },
      cache: "no-store", signal,
    }),
  detail: (id: string, signal?: AbortSignal) =>
    api.get<ReviewApplication>(applicationPath(id), { cache: "no-store", signal }),
  check: (id: string, key: string, result: ReviewResult) =>
    api.put(applicationPath(id) + "/checks/" + encodeURIComponent(key), result),
  action: (id: string, payload: ReviewAction) =>
    api.post(applicationPath(id) + "/actions", payload),
  evidence: (id: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return api.upload(applicationPath(id) + "/evidence", body);
  },
};
