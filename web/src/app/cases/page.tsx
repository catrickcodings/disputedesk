import { ChevronRight, Inbox } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { ModeToggle } from "@/components/mode-toggle";
import { StatusBadge } from "@/components/status-badge";
import { api } from "@/lib/api";
import { STATUS_LABEL, STATUSES, formatDateTime, isStatus, pretty } from "@/lib/format";
import type { CaseStatus } from "@/lib/types";

export const metadata: Metadata = { title: "Review queue" };

export default function QueuePage({ searchParams }: PageProps<"/cases">) {
  return (
    <section className="pt-[6vh]">
      <div className="text-center">
        <h1 className="text-[2.3rem] font-normal tracking-[-0.025em] text-ink">Review queue</h1>
        <p className="mt-2 text-[15px] text-muted">
          Every case waits here until a person approves or rejects it.
        </p>
        <div className="mt-6">
          <ModeToggle />
        </div>
      </div>
      <Suspense fallback={<QueueSkeleton />}>
        <Queue searchParams={searchParams} />
      </Suspense>
    </section>
  );
}

const TONE: Record<CaseStatus, string> = {
  escalated: "text-danger",
  pending_review: "text-warn",
  approved: "text-ok",
  rejected: "text-muted",
};

async function Queue({ searchParams }: { searchParams: PageProps<"/cases">["searchParams"] }) {
  const raw = (await searchParams).status;
  const filter = isStatus(raw) ? raw : undefined;
  const all = await api.listCases();
  const cases = filter ? all.filter((c) => c.status === filter) : all;
  const count = (s: CaseStatus) => all.filter((c) => c.status === s).length;

  return (
    <div className="mt-10 animate-rise space-y-5">
      {/* Counts double as filters. */}
      <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-5">
        <FilterCard href="/cases" label="All cases" value={all.length} active={!filter} />
        {STATUSES.map((s) => (
          <FilterCard
            key={s}
            href={`/cases?status=${s}`}
            label={STATUS_LABEL[s]}
            value={count(s)}
            active={filter === s}
            tone={TONE[s]}
          />
        ))}
      </div>

      <div className="card overflow-hidden">
        {cases.length === 0 ? (
          <div className="flex flex-col items-center gap-3 px-6 py-16 text-center">
            <Inbox className="size-8 text-faint" strokeWidth={1.5} />
            <p className="text-[15px] text-muted">
              {filter ? `No ${STATUS_LABEL[filter].toLowerCase()} cases.` : "No cases yet."}
            </p>
            <Link href="/" className="text-sm font-medium text-accent hover:underline">
              Triage a complaint
            </Link>
          </div>
        ) : (
          <table className="w-full text-left text-[14.5px]">
            <caption className="sr-only">Cases</caption>
            <thead>
              <tr className="border-b border-line text-[11px] font-semibold uppercase tracking-[0.08em] text-faint">
                <th scope="col" className="px-6 py-3.5 font-semibold">Case</th>
                <th scope="col" className="px-3 py-3.5 font-semibold">Customer</th>
                <th scope="col" className="px-3 py-3.5 font-semibold">Category</th>
                <th scope="col" className="hidden px-3 py-3.5 font-semibold md:table-cell">Urgency</th>
                <th scope="col" className="hidden px-3 py-3.5 font-semibold md:table-cell">Created</th>
                <th scope="col" className="px-3 py-3.5 font-semibold">Status</th>
                <th scope="col" className="w-10"><span className="sr-only">Open</span></th>
              </tr>
            </thead>
            <tbody>
              {cases.map((c) => (
                <tr key={c.id} className="group relative border-b border-line transition-colors last:border-0 hover:bg-white/80">
                  <td className="px-6 py-4 font-mono text-[13px] text-ink">
                    {/* The whole row is clickable via this stretched link. */}
                    <Link href={`/cases/${c.id}`} className="after:absolute after:inset-0">
                      #{c.id}
                    </Link>
                  </td>
                  <td className="px-3 py-4 font-mono text-[13px] text-muted">{c.customer_id}</td>
                  <td className="px-3 py-4 text-ink">
                    {pretty(c.category)}
                    {c.is_vulnerable && (
                      <span className="ml-2 rounded-md bg-danger-soft px-1.5 py-0.5 text-[11px] font-semibold text-danger">
                        Vulnerable
                      </span>
                    )}
                  </td>
                  <td className="hidden px-3 py-4 text-muted md:table-cell">{pretty(c.urgency)}</td>
                  <td className="hidden px-3 py-4 text-muted md:table-cell">{formatDateTime(c.created_at)}</td>
                  <td className="px-3 py-4"><StatusBadge status={c.status} /></td>
                  <td className="pr-5 text-faint">
                    <ChevronRight className="size-4 transition-transform group-hover:translate-x-0.5" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function FilterCard({ href, label, value, active, tone }: {
  href: string; label: string; value: number; active: boolean; tone?: string;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={`card block px-5 py-4 transition-all hover:-translate-y-0.5 ${active ? "ring-2 ring-accent/40" : ""}`}
    >
      <p className="text-xs font-medium text-faint">{label}</p>
      <p className={`mt-1 text-2xl font-semibold tracking-tight ${tone ?? "text-ink"}`}>{value}</p>
    </Link>
  );
}

function QueueSkeleton() {
  return (
    <div className="mt-10 space-y-5" aria-busy aria-label="Loading cases">
      <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="skeleton h-[84px] rounded-[1.25rem]" />
        ))}
      </div>
      <div className="skeleton h-80 rounded-[1.25rem]" />
    </div>
  );
}
