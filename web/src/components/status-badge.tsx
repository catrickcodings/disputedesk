import { STATUS_LABEL } from "@/lib/format";
import type { CaseStatus } from "@/lib/types";

const STYLE: Record<CaseStatus, string> = {
  escalated: "text-danger bg-danger-soft ring-danger-line",
  pending_review: "text-warn bg-warn-soft ring-warn-line",
  approved: "text-ok bg-ok-soft ring-ok-line",
  rejected: "text-muted bg-canvas ring-line-strong",
};

export function StatusBadge({ status }: { status: CaseStatus }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-1 text-[12.5px] font-semibold ring-1 ring-inset ${STYLE[status]}`}
    >
      <span aria-hidden className="size-1.5 rounded-full bg-current" />
      {STATUS_LABEL[status]}
    </span>
  );
}
