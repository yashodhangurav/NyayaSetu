import { ApiError, getStoredToken } from "@/lib/api-client";

/** Fetch private bytes through the authenticated proxy. Never put a token in a file URL. */
export async function verificationFile(id: string, signal?: AbortSignal): Promise<Blob> {
  const token = getStoredToken();
  if (!token) throw new Error("Sign in to open private documents.");
  const response = await fetch("/api/v1/advocates/onboarding/files/" + encodeURIComponent(id), {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(data?.error?.message || "The private document could not be opened.", response.status, data);
  }
  return response.blob();
}
