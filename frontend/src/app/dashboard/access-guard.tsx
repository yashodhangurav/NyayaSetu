"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, api, getStoredToken } from "@/lib/api-client";
import { advocateDestination, onboarding } from "@/services/advocate-onboarding";
import { Button } from "@/components/ui/button";

export function DashboardAccessGuard({ pathname, children }: { pathname: string; children: React.ReactNode }) {
  const router = useRouter();
  const [allowed, setAllowed] = useState(false);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    let version = 0;
    async function check() {
      const sequence = ++version;
      const current = () => active && version === sequence;
      const login = () => router.replace("/login?from=" + encodeURIComponent(pathname));
      const token = getStoredToken();
      if (!token) { login(); return; }
      try {
        // The existing offline citizen experience has no privileged routes.
        const role = token.startsWith("jwt_mock_citizen_") ? "CITIZEN"
          : (await api.get<{ role: string }>("/api/v1/users/me", {token, cache: "no-store"})).role;
        if (!current()) return;
        if (role === "ADVOCATE") {
          const result = await onboarding.load();
          if (!current()) return;
          if (result.status !== "APPROVED") {
            setAllowed(false); router.replace(advocateDestination(result.status)); return;
          }
        }
        if (pathname.startsWith("/dashboard/verification") && role !== "ADMIN") {
          setAllowed(false); router.replace("/dashboard"); return;
        }
        setAllowed(true); setError("");
      } catch (err) {
        if (!current()) return;
        setAllowed(false);
        if (err instanceof ApiError && err.status === 401) login();
        else setError(err instanceof Error ? err.message : "Could not check dashboard access.");
      }
    }
    void check();
    window.addEventListener("focus", check);
    return () => { active = false; window.removeEventListener("focus", check); };
  }, [pathname, router, attempt]);

  if (error) return <div className="mx-auto max-w-xl p-6">
    <h1 className="font-serif text-2xl">Dashboard unavailable</h1><p role="alert" className="my-4">{error}</p>
    <Button onClick={() => { setAttempt(attempt + 1); setError(""); }}>Retry</Button>
    <Link href="/login" className="ml-4 underline">Sign in</Link>
  </div>;
  return allowed ? <>{children}</> : <p role="status" className="p-6">Checking dashboard access…</p>;
}
