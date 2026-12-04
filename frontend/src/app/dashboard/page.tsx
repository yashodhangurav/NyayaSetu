"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  FileText,
  FolderLock,
  MessagesSquare,
  ScanLine,
  Scale,
  Sparkles,
  Stethoscope,
  Sun,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { getDashboardSummary } from "@/services/dashboard/dashboard";
import { daysUntil } from "@/services/dashboard/deadlines";
import type { DashboardSummary } from "@/types/dashboard";
import { dh, formatDate, relativeDay } from "@/lib/dashboard-utils";
import { useDashboardToday } from "@/lib/dashboard-time";
import { cn } from "@/lib/utils";
import { StatCard, Disclaimer, ServiceError } from "@/components/dashboard/shared";
import { Button, SkeletonCard } from "@/components/dashboard/ui";

const QUICK_ACTIONS: Array<{
  to: string;
  label: string;
  sub: string;
  icon: LucideIcon;
}> = [
  { to: "/chat", label: "Legal Assistant", sub: "Statutes & rulings", icon: Sparkles },
  { to: "/scan", label: "Scan Document", sub: "Notices & deeds", icon: ScanLine },
  { to: "/advocates", label: "Find Counsel", sub: "Verified Bar roll", icon: Scale },
  { to: "/self-help", label: "Legal Guides", sub: "Step-by-step help", icon: FileText },
  { to: "/deadlines", label: "Deadlines", sub: "Filing dates", icon: CalendarClock },
  { to: "/cases", label: "My Cases", sub: "Matter ledger", icon: FolderLock },
];

export default function HomePage() {
  const router = useRouter();
  const today = useDashboardToday();
  const todayLabel = today.toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  const { user } = useAuth();
  const [summary, setSummary] = React.useState<DashboardSummary | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState("");
  const [problem, setProblem] = React.useState("");

  const load = React.useCallback(() => {
    getDashboardSummary()
      .then((data) => {
        setSummary(data);
        setError("");
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Could not load your dashboard.")
      )
      .finally(() => {
        setLoading(false);
      });
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const start = () => {
    const question = problem.trim();
    if (!question) {
      router.push(dh("/chat"));
      return;
    }
    router.push(`${dh("/chat")}?question=${encodeURIComponent(question)}`);
  };

  const nextDeadline = summary?.deadlines?.[0];
  const nextDeadlineDays = nextDeadline ? daysUntil(nextDeadline.date, today) : null;
  const nextDeadlineLabel =
    nextDeadlineDays === null
      ? "—"
      : nextDeadlineDays < 0
        ? "Elapsed"
        : nextDeadlineDays === 0
          ? "Today"
          : `${nextDeadlineDays} Day${nextDeadlineDays === 1 ? "" : "s"}`;

  return (
    <div className="space-y-6 animate-fade">
      {/* Minimal Editorial Greeting Header */}
      <div className="pb-5 border-b border-[#e2d5c1] flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p
            suppressHydrationWarning
            className="mb-1.5 flex items-center gap-1.5 text-[11px] font-sans uppercase tracking-[0.16em] font-medium text-[#85725f]"
          >
            <Sun className="size-3.5 text-[#9a6a35]" aria-hidden="true" />
            <span suppressHydrationWarning>{todayLabel}</span>
          </p>
          <h1 className="font-serif text-[32px] sm:text-[38px] font-normal tracking-[-0.035em] text-[#2a1c12] leading-tight">
            Namaste, {user?.name?.split(" ")[0] ?? "Rahul"}
          </h1>
          <p className="mt-1 text-sm text-[#5b4a3b]">
            Ask a legal question, track deadlines, or connect with verified advocates.
          </p>
        </div>
        <Button size="sm" variant="secondary" onClick={() => router.push(dh("/intake"))}>
          New Case Intake <ArrowRight className="size-3.5 ml-1" />
        </Button>
      </div>

      {error && <ServiceError message={error} onRetry={load} className="mb-4" />}

      {/* Hero Ask Card */}
      <section className="rounded-[2px] border border-[#e2d5c1] border-t-[3px] border-t-[#9a6a35] bg-[#fffaf2] p-6 sm:p-7 shadow-[0_4px_24px_rgba(42,28,18,0.04)]">
        <div className="max-w-3xl space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="grid size-8 place-items-center rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/50 text-[#9a6a35]">
                <Sparkles className="size-4" aria-hidden="true" />
              </span>
              <div>
                <h2 className="font-serif text-[22px] font-normal tracking-tight text-[#2a1c12]">
                  Ask NyaySetu
                </h2>
                <p className="text-xs text-[#85725f]">
                  Grounded in Indian Bare Acts & Supreme Court rulings · English, हिन्दी, ಕನ್ನಡ
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/50 p-2.5 transition focus-within:border-[#9a6a35] focus-within:bg-[#fffaf2]">
            <textarea
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  start();
                }
              }}
              rows={2}
              placeholder="Describe your legal question (e.g., landlord withheld deposit, cheque bounced, land mutation)…"
              className="w-full resize-none bg-transparent px-3 py-2 text-sm leading-relaxed text-[#2a1c12] placeholder:text-[#85725f]/65 focus:outline-none"
              aria-label="Describe your problem"
            />
            <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between px-2 pt-2 border-t border-[#e2d5c1]/60">
              <div className="flex flex-wrap items-center gap-1.5">
                {["Security deposit refund", "Cheque bounce notice", "Land mutation / Khata", "RERA builder delay"].map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setProblem(s)}
                    className="cursor-pointer rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-2.5 py-1 text-[11px] font-medium text-[#5b4a3b] transition hover:border-[#9a6a35] hover:text-[#2a1c12]"
                  >
                    {s}
                  </button>
                ))}
              </div>
              <Button size="sm" variant="compound" onClick={start} className="shrink-0">
                Ask Assistant
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Summary KPI Cards */}
      <section aria-label="Account Summary Metrics">
        {loading || !summary ? (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {[0, 1, 2, 3].map((i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <StatCard
              icon={FolderLock}
              label="Active Matters"
              value={summary.activeCases}
              hint={summary.activeCases > 0 ? `${summary.activeCases} active` : undefined}
              onClick={() => router.push(dh("/cases"))}
            />
            <StatCard
              icon={CalendarClock}
              label="Next Deadline"
              value={nextDeadlineLabel}
              hint={nextDeadline?.title}
              onClick={() => router.push(dh("/deadlines"))}
            />
            <StatCard
              icon={MessagesSquare}
              label="Messages"
              value={summary.unreadMessages}
              hint={summary.unreadMessages > 0 ? `${summary.unreadMessages} unread` : undefined}
              onClick={() => router.push(dh("/messages"))}
            />
            <StatCard
              icon={Stethoscope}
              label="Pending Actions"
              value={summary.pendingActions}
              onClick={() => router.push(dh("/deadlines"))}
            />
          </div>
        )}
      </section>

      {/* Active Matter Ledger + Deadlines Split */}
      <div className="grid gap-5 lg:grid-cols-[1.55fr_1fr]">
        <section className="rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-6 shadow-[0_1px_2px_rgba(42,28,18,0.04)]">
          {loading ? (
            <div className="space-y-4">
              <div className="h-6 w-48 bg-[#ebe1d1]/50 rounded animate-pulse" />
              <div className="h-24 bg-[#ebe1d1]/30 rounded animate-pulse" />
            </div>
          ) : summary?.recentCase ? (
            <div>
              <div className="flex items-start justify-between gap-4 pb-4 border-b border-[#e2d5c1]/60">
                <div className="space-y-1">
                  <span className="text-[10.5px] font-sans uppercase tracking-[0.14em] font-medium text-[#85725f]">
                    Active Matter Ledger
                  </span>
                  <h2 className="font-serif text-[20px] sm:text-[22px] font-normal leading-snug text-[#2a1c12]">
                    {summary.recentCase.title}
                  </h2>
                </div>
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 text-[11px] font-sans uppercase tracking-[0.12em] font-medium border border-[#e2d5c1] bg-[#dceada]/60 text-[#2e7d32] rounded-[2px] shrink-0">
                  <span className="size-1.5 rounded-full bg-[#2e7d32]" aria-hidden="true" />
                  {summary.recentCase.subCategory || "Pre-Filing"}
                </span>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                {[
                  ["Category", summary.recentCase.category || "General Legal"],
                  ["Jurisdiction Forum", summary.recentCase.probableForum || "Jurisdictional Court"],
                  ["Ledger Updated", summary.recentCase.updatedAt ? formatDate(summary.recentCase.updatedAt) : "Recently"],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/30 p-3">
                    <p className="text-[10px] font-sans uppercase tracking-[0.12em] text-[#85725f] font-semibold">{label}</p>
                    <p className="mt-1 truncate text-xs font-semibold text-[#2a1c12]">{value}</p>
                  </div>
                ))}
              </div>

              <div className="mt-5 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-sans uppercase tracking-[0.08em] text-[#85725f] font-medium">Matter Progress</span>
                  <span className="font-mono font-semibold text-[#9a6a35]">
                    {Math.round((summary.recentCase.confidence || 0.2) * 100)}% Complete
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-[1px] bg-[#ebe1d1]">
                  <div
                    className="h-full bg-[#9a6a35] transition-all duration-300"
                    style={{ width: `${Math.round((summary.recentCase.confidence || 0.2) * 100)}%` }}
                  />
                </div>
                <p className="text-xs text-[#5b4a3b] leading-relaxed pt-1">
                  <span className="mr-1.5 inline-block size-1.5 rounded-full bg-[#2e7d32] align-middle" />
                  {summary.recentCase.summary || "Case proceedings enrolled in docket."}
                </p>
              </div>

              <div className="mt-6 pt-4 border-t border-[#e2d5c1]/60 flex flex-wrap gap-2.5">
                <Button size="sm" variant="primary" onClick={() => router.push(dh(`/cases/${summary.recentCase?.id}/progress`))}>
                  Inspect Matter Progress <ArrowUpRight className="size-3.5 ml-1" />
                </Button>
                <Button size="sm" variant="secondary" onClick={() => router.push(dh("/cases"))}>
                  View All Matters
                </Button>
                <Button size="sm" variant="ghost" onClick={() => router.push(dh("/advocates"))}>
                  Match Advocate
                </Button>
              </div>
            </div>
          ) : (
            <div className="py-8 text-center space-y-3">
              <span className="grid size-10 place-items-center rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/40 text-[#9a6a35] mx-auto">
                <FolderLock className="size-5" />
              </span>
              <h3 className="font-serif text-[18px] text-[#2a1c12]">No Active Matters</h3>
              <div className="pt-1 flex justify-center gap-2">
                <Button size="sm" variant="primary" onClick={() => router.push(dh("/intake"))}>
                  Start Case Intake <ArrowRight className="size-3.5 ml-1" />
                </Button>
                <Button size="sm" variant="secondary" onClick={() => router.push(dh("/chat"))}>
                  Ask Assistant
                </Button>
              </div>
            </div>
          )}
        </section>

        {/* Next Statutory Deadlines */}
        <section className="rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-6 shadow-[0_1px_2px_rgba(42,28,18,0.04)] flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-[#e2d5c1]/60">
              <h2 className="font-serif text-[19px] sm:text-[21px] font-normal text-[#2a1c12]">
                Court Deadlines
              </h2>
              <Link href={dh("/deadlines")} className="text-xs uppercase tracking-[0.08em] font-semibold text-[#9a6a35] hover:underline">
                View All
              </Link>
            </div>

            {loading ? (
              <div className="mt-4 space-y-3">
                <div className="h-10 bg-[#ebe1d1]/30 rounded animate-pulse" />
                <div className="h-10 bg-[#ebe1d1]/30 rounded animate-pulse" />
              </div>
            ) : (summary?.deadlines ?? []).length === 0 ? (
              <div className="py-8 text-center text-xs text-[#85725f]">
                <CalendarClock className="size-6 text-[#9a6a35]/60 mx-auto mb-2" />
                <p className="font-medium text-[#5b4a3b]">No upcoming deadlines</p>
              </div>
            ) : (
              <ul className="mt-4 divide-y divide-[#e2d5c1]/60">
                {(summary?.deadlines ?? []).map((d) => {
                  const days = daysUntil(d.date, today);
                  const urgent = days <= 4;
                  return (
                    <li key={d.id} className="flex gap-3 py-3 first:pt-0 last:pb-0 items-start">
                      <div
                        className={cn(
                          "grid size-10 shrink-0 place-items-center rounded-[2px] border text-center font-mono",
                          urgent
                            ? "border-[#c0392b]/30 bg-[#fdf2f0] text-[#c0392b]"
                            : "border-[#e2d5c1] bg-[#ebe1d1]/50 text-[#2a1c12]"
                        )}
                      >
                        <span className="text-[13px] leading-none font-bold">{new Date(d.date).getDate()}</span>
                        <span className="text-[8.5px] uppercase font-sans font-semibold">
                          {new Date(d.date).toLocaleDateString("en-IN", { month: "short" })}
                        </span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-semibold text-[#2a1c12] leading-snug">{d.title}</p>
                        <p className="mt-0.5 text-[11px] text-[#85725f]">
                          {relativeDay(d.date, today)} · {d.basis}
                        </p>
                      </div>
                      {!d.confirmed && (
                        <span className="mt-1 size-1.5 shrink-0 rounded-full bg-[#b54708]" title="Confirmation pending" />
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </section>
      </div>

      {/* Quick Actions Grid */}
      <section>
        <div className="mb-3.5">
          <h2 className="font-serif text-[20px] sm:text-[22px] font-normal text-[#2a1c12]">
            Quick Access
          </h2>
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {QUICK_ACTIONS.map((a) => (
            <Link
              key={a.to}
              href={dh(a.to)}
              className="group flex flex-col rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-4 transition-all duration-150 hover:border-[#9a6a35] hover:shadow-[0_4px_20px_rgba(42,28,18,0.06)]"
            >
              <span className="mb-3 grid size-8 place-items-center rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/50 text-[#9a6a35] group-hover:bg-[#2a1c12] group-hover:text-[#fffaf2] group-hover:border-[#2a1c12] transition-colors">
                <a.icon className="size-4" aria-hidden="true" />
              </span>
              <span className="text-xs font-sans uppercase tracking-[0.06em] font-semibold text-[#2a1c12] leading-snug">
                {a.label}
              </span>
              <span className="mt-1 text-[11px] text-[#85725f]">{a.sub}</span>
            </Link>
          ))}
        </div>
      </section>

      <Disclaimer text="NyaySetu provides preliminary legal information and advocate discovery, not formal legal advice." />
    </div>
  );
}
