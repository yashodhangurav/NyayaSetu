"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, RefreshCw, Search } from "lucide-react";
import { PageHeader } from "@/components/dashboard/shared";
import { Button, Card, Field, Input, Select } from "@/components/dashboard/ui";
import { useAuth } from "@/lib/auth-context";
import { formatDate } from "@/lib/dashboard-utils";
import { statusLabel, type ApplicationStatus } from "@/services/advocate-onboarding";
import { review, reviewError, type QueueFilter, type QueueItem } from "@/services/dashboard/advocate-verification";

const statuses: ApplicationStatus[] = ["SUBMITTED", "UNDER_REVIEW", "ACTION_REQUIRED", "RESUBMITTED", "APPROVED", "REJECTED", "SUSPENDED", "RE_VERIFICATION_REQUIRED", "DRAFT"];

function Queue() {
  const [filters, setFilters] = useState<QueueFilter>({ q: "", status: "", due: false });
  const [items, setItems] = useState<QueueItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const request = new AbortController();
    review.queue(filters, request.signal).then(result => {
      if (request.signal.aborted) return;
      setItems(result.items);
      setTotal(result.total);
    }).catch(err => { if (!request.signal.aborted) setError(reviewError(err)); });
    return () => request.abort();
  }, [filters, refresh]);

  function filter(next: QueueFilter) {
    setItems(null);
    setError("");
    setFilters(next);
  }
  return <>
    <PageHeader title="Advocate verification" subtitle="Review applications and annual platform re-verifications." />
    <Card className="space-y-5">
      <form onSubmit={event => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        filter({ q: String(data.get("q") || "").trim(), status: data.get("status") as QueueFilter["status"], due: data.has("due") });
      }} className="grid items-end gap-4 sm:grid-cols-2 lg:grid-cols-[2fr_1.2fr_auto]">
        <Field htmlFor="app-search" label="Search applications">
          <Input id="app-search" name="q" type="search" maxLength={128} placeholder="Name or application reference" />
        </Field>
        <Field htmlFor="app-status" label="Application status">
          <Select id="app-status" name="status"><option value="">All statuses</option>
            {statuses.map(s => <option key={s} value={s}>{statusLabel(s)}</option>)}</Select>
        </Field>
        <Button type="submit"><Search size={16} aria-hidden />Search</Button>
        <label className="flex items-center gap-2 text-sm sm:col-span-2"><input name="due" type="checkbox" />Annual reviews due</label>
      </form>
      {error ? <p role="alert" className="text-sm text-[#91392c]">{error}</p> : items === null ? <p role="status">Loading applications…</p> : <>
        <p className="border-t border-[#e2d5c1] pt-4 text-sm" role="status">{items.length ? `${total} application${total === 1 ? "" : "s"}` : "No applications match these filters."}</p>
        <ul className="divide-y divide-[#e2d5c1]">{items.map(item =>
          <li key={item.id}><Link href={"/dashboard/verification/" + encodeURIComponent(item.id)} className="group flex flex-wrap items-center justify-between gap-3 py-4">
            <div className="min-w-0"><h2 className="font-serif text-xl group-hover:underline">{item.applicant_name}</h2>
              <p className="break-all font-mono text-xs text-[#5b4a3b]">{item.id}</p></div>
            <div className="flex items-center gap-3 text-sm"><span>{statusLabel(item.status)}
              {item.next_review_due && <small className="block">Review due {formatDate(item.next_review_due)}</small>}</span><ArrowRight size={16} aria-hidden /></div>
          </Link></li>)}</ul>
      </>}
      <Button type="button" size="sm" variant="outline" onClick={() => {
        setItems(null); setError(""); setRefresh(n => n + 1);
      }}><RefreshCw size={14} aria-hidden />Refresh queue</Button>
    </Card>
  </>;
}

export default function VerificationQueuePage() {
  const { user } = useAuth();
  if (!user) return <p role="status">Checking dashboard access…</p>;
  return user.role === "admin" ? <Queue key={user.id} /> : <p role="alert">Administrator access is required to review applications.</p>;
}
