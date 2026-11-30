// Shapes returned by the FastAPI backend (app/main.py, app/db.py).

export type CaseStatus = "pending_review" | "escalated" | "approved" | "rejected";

export type Category =
  | "duplicate_charge"
  | "refund_not_received"
  | "goods_not_received"
  | "fraud"
  | "billing_error"
  | "other";

export interface Classification {
  category: Category;
  urgency: "low" | "medium" | "high";
  is_vulnerable: boolean;
  vulnerability_reason: string | null;
  amount_gbp: number | null;
  merchant: string | null;
}

export interface Citation {
  source_type: "policy" | "transaction";
  source_id: string;
}

export interface DraftReply {
  reply_text: string;
  citations: Citation[];
  should_escalate: boolean;
  escalation_reasons: string[];
}

export interface Guardrails {
  escalate: boolean;
  reasons: string[];
  iterations?: number;
  stopped_reason?: string;
  trace_url?: string | null;
}

export interface AgentStep {
  iteration: number;
  tool: string;
  args: Record<string, unknown> | null;
  result: unknown;
}

export interface AuditEntry {
  actor: string;
  action: string;
  detail: string | null;
  at: string;
}

export interface Case {
  id: number;
  customer_id: string;
  redacted_text: string;
  classification: Classification;
  draft: DraftReply;
  guardrails: Guardrails;
  steps: AgentStep[];
  status: CaseStatus;
  final_reply: string | null;
  created_at: string;
  updated_at: string;
  audit: AuditEntry[];
}

export interface CaseSummary {
  id: number;
  customer_id: string;
  status: CaseStatus;
  category: Category;
  urgency: Classification["urgency"];
  is_vulnerable: boolean;
  created_at: string;
}
