import { ArrowUpRight, ShieldAlert } from "lucide-react";

import { ReviewPanel } from "@/components/review-panel";
import { StatusBadge } from "@/components/status-badge";
import { formatDateTime, formatGBP, pretty, safeHttpsUrl, stepSummary, TOOL_LABEL } from "@/lib/format";
import type { Case } from "@/lib/types";

function Stat({ label, value, sub, tone }: { label: string; value: string; sub?: string | null; tone?: string }) {
  return (
    <div className="card px-5 py-4">
      <p className="text-xs font-medium text-faint">{label}</p>
      <p className={`mt-1 text-xl font-semibold tracking-tight ${tone ?? "text-ink"}`}>{value}</p>
      {sub && <p className="mt-0.5 line-clamp-2 text-[13px] text-muted">{sub}</p>}
    </div>
  );
}

function Timeline({ items }: { items: { title: string; sub?: string; lead?: string; final?: boolean }[] }) {
  return (
    <ol className="relative space-y-4 pl-6 before:absolute before:bottom-1.5 before:left-[5px] before:top-1.5 before:w-px before:bg-gradient-to-b before:from-accent/50 before:to-teal/40">
      {items.map((it, i) => (
        <li key={i} className="relative">
          <span
            aria-hidden
            className={`absolute -left-6 top-1 size-[11px] rounded-full border-2 border-accent ${it.final ? "bg-accent" : "bg-white"}`}
          />
          <p className="text-sm font-semibold text-ink">
            {it.lead && <span className="mr-1.5 font-medium text-faint">{it.lead}</span>}
            {it.title}
          </p>
          {it.sub && <p className="mt-0.5 text-[13px] leading-relaxed text-muted">{it.sub}</p>}
        </li>
      ))}
    </ol>
  );
}

export function CaseView({ data, reviewer }: { data: Case; reviewer: string | null }) {
  const { classification: c, draft: d, guardrails: g } = data;
  const trace = safeHttpsUrl(g.trace_url);
  const reviewable = data.status === "pending_review" || data.status === "escalated";
  const policy = d.citations.filter((x) => x.source_type === "policy");
  const txns = d.citations.filter((x) => x.source_type === "transaction");

  return (
    <article className="animate-rise space-y-5">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[1.75rem] font-semibold tracking-tight text-ink">Case #{data.id}</h1>
          <p className="mt-1 flex flex-wrap items-center gap-x-2 text-sm text-muted">
            <span className="font-mono text-[13px]">{data.customer_id}</span>
            <span aria-hidden>·</span>
            <span>{formatDateTime(data.created_at)}</span>
            {g.iterations != null && (
              <>
                <span aria-hidden>·</span>
                <span>{g.iterations} agent iterations</span>
              </>
            )}
            {trace && (
              <>
                <span aria-hidden>·</span>
                <a
                  href={trace}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-0.5 font-medium text-accent hover:underline"
                >
                  Open trace <ArrowUpRight className="size-3.5" />
                </a>
              </>
            )}
          </p>
        </div>
        <StatusBadge status={data.status} />
      </header>

      <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        <Stat label="Category" value={pretty(c.category)} />
        <Stat label="Urgency" value={pretty(c.urgency)} tone={c.urgency === "high" ? "text-danger" : undefined} />
        <Stat
          label="Vulnerable"
          value={c.is_vulnerable ? "Yes" : "No"}
          sub={c.vulnerability_reason ?? "No signals found"}
          tone={c.is_vulnerable ? "text-danger" : undefined}
        />
        <Stat label="Amount" value={formatGBP(c.amount_gbp)} sub={c.merchant} />
      </div>

      {g.reasons.length > 0 && (
        <section className="flex gap-3 rounded-2xl bg-danger-soft px-5 py-4 ring-1 ring-inset ring-danger-line">
          <ShieldAlert aria-hidden className="mt-0.5 size-5 shrink-0 text-danger" />
          <div>
            <h2 className="text-sm font-semibold text-danger">Escalated to a specialist</h2>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-sm text-[#7a2121]">
              {g.reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
        <section className="card p-6">
          <h2 className="eyebrow">{data.final_reply ? "Final reply" : "Draft reply"}</h2>
          <p className="mt-3 whitespace-pre-wrap text-[15.5px] leading-[1.75] text-ink">
            {data.final_reply ?? d.reply_text}
          </p>
          <h3 className="eyebrow mt-6">Sources</h3>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {policy.map((x) => (
              <span key={x.source_id} className="rounded-lg bg-accent/10 px-2 py-1 font-mono text-[11.5px] text-accent-deep ring-1 ring-inset ring-accent/20">
                {x.source_id}
              </span>
            ))}
            {txns.map((x) => (
              <span key={x.source_id} className="rounded-lg bg-teal/10 px-2 py-1 font-mono text-[11.5px] text-[#0e7480] ring-1 ring-inset ring-teal/25">
                {x.source_id}
              </span>
            ))}
            {d.citations.length === 0 && <span className="text-sm text-faint">None</span>}
          </div>
        </section>

        <div className="space-y-5">
          <section className="card p-6">
            <h2 className="eyebrow mb-4">How the agent worked</h2>
            <Timeline
              items={[
                ...data.steps.map((s) => ({
                  lead: `#${s.iteration}`,
                  title: TOOL_LABEL[s.tool] ?? s.tool,
                  sub: stepSummary(s),
                })),
                { title: "Drafted reply", sub: "Checked by guardrails", final: true },
              ]}
            />
          </section>
          <section className="card p-6">
            <h2 className="eyebrow">Complaint · redacted before AI</h2>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-muted">{data.redacted_text}</p>
          </section>
        </div>
      </div>

      {reviewable && <ReviewPanel key={data.id} caseId={data.id} draft={d.reply_text} signedInAs={reviewer} />}

      {data.audit.length > 0 && (
        <section className="card p-6">
          <h2 className="eyebrow mb-4">Audit trail</h2>
          <Timeline
            items={data.audit.map((a) => ({
              title: `${pretty(a.action)} · ${a.actor}`,
              sub: `${formatDateTime(a.at)}${a.detail ? ` · ${a.detail}` : ""}`,
            }))}
          />
        </section>
      )}
    </article>
  );
}

export function CaseSkeleton() {
  return (
    <div className="space-y-5" aria-busy aria-label="Loading case">
      <div className="skeleton h-9 w-48" />
      <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="skeleton h-[88px] rounded-[1.25rem]" />
        ))}
      </div>
      <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
        <div className="skeleton h-72 rounded-[1.25rem]" />
        <div className="skeleton h-72 rounded-[1.25rem]" />
      </div>
    </div>
  );
}
