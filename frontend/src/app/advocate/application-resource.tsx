"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, getStoredToken } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { advocateDestination, onboarding, type AdvocateApplication } from "@/services/advocate-onboarding";

export function ApplicationResource({ editing, children }: {
  editing?: boolean;
  children: (application: AdvocateApplication) => React.ReactNode;
}) {
  const router = useRouter();
  const [application, setApplication] = useState<AdvocateApplication | null>(null);
  const [error, setError] = useState("");
  const [request, setRequest] = useState(0);

  useEffect(() => {
    let active = true;
    async function load() {
      if (!getStoredToken()) { router.replace("/login"); return; }
      try {
        const result = await onboarding.load();
        if (!active) return;
        const route = advocateDestination(result.status);
        if (editing && route !== "/advocate/onboarding") router.replace(route);
        else if (!editing && result.status === "DRAFT") router.replace(route);
        else setApplication(result);
      } catch (err) {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError(err instanceof Error ? err.message : "Could not load your application.");
      }
    }
    void load();
    return () => { active = false; };
  }, [editing, router, request]);

  if (error) return <section className="space-y-4">
    <h1 className="font-serif text-3xl">Application unavailable</h1><p role="alert">{error}</p>
    <Button onClick={() => { setError(""); setRequest(request + 1); }}>Try again</Button>
    <Link className="ml-4 underline" href="/login">Sign in</Link>
  </section>;
  if (!application) return <p role="status" aria-busy="true">Loading your application…</p>;
  return <>{children(application)}</>;
}

export function dateLabel(value: string | null) {
  return value ? new Intl.DateTimeFormat("en-IN", {dateStyle:"medium", timeZone:"Asia/Kolkata"}).format(new Date(value)) : "Pending";
}

export const inputStyle = "mt-1.5 block min-h-11 w-full rounded-[2px] border border-line bg-card-bg px-3 py-2 text-base font-normal text-ink focus:outline-2 focus:outline-brand-dark";
