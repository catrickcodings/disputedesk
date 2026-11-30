import type { AgentStep, CaseStatus } from "./types";

export const STATUS_LABEL: Record<CaseStatus, string> = {
  pending_review: "Pending review",
  escalated: "Escalated",
  approved: "Approved",
  rejected: "Rejected",
};

export const STATUSES = Object.keys(STATUS_LABEL) as CaseStatus[];

export function isStatus(v: unknown): v is CaseStatus {
  return typeof v === "string" && (STATUSES as string[]).includes(v);
}

export function pretty(s: string): string {
  const t = s.replaceAll("_", " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export function formatGBP(n: number | null): string {
  return n === null ? "—" : new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" }).format(n);
}

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  }).format(d) + " UTC";
}

/** Only render links we trust the shape of (no javascript: or data: URLs). */
export function safeHttpsUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    return new URL(url).protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

export const TOOL_LABEL: Record<string, string> = {
  get_transactions: "Looked up transactions",
  search_policy: "Searched policy",
  check_chargeback_eligibility: "Checked chargeback rules",
};

/** One readable line per agent tool call, instead of raw JSON. */
export function stepSummary(step: AgentStep): string {
  const args = (step.args ?? {}) as Record<string, unknown>;
  const res = step.result as unknown;
  if (res && typeof res === "object" && !Array.isArray(res) && "error" in res) {
    return `Error: ${String((res as { error: unknown }).error)}`;
  }
  if (step.tool === "get_transactions") {
    const n = Array.isArray(res) ? res.length : 0;
    const m = typeof args.merchant === "string" ? ` for “${args.merchant}”` : "";
    return `${n} transaction${n === 1 ? "" : "s"} found${m}`;
  }
  if (step.tool === "search_policy") {
    const ids = Array.isArray(res) ? res.map((r) => (r as { id: string }).id).slice(0, 3) : [];
    return `“${String(args.query ?? "")}” → ${ids.join(", ")}`;
  }
  if (step.tool === "check_chargeback_eligibility" && res && typeof res === "object") {
    const r = res as { eligible?: boolean; days_elapsed?: number | null; reason?: string };
    const days = r.days_elapsed != null ? ` · day ${r.days_elapsed}` : "";
    return `${r.eligible ? "Eligible" : "Not eligible"}${days} · ${r.reason ?? ""}`;
  }
  return "";
}
