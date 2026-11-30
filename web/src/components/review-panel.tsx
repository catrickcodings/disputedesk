"use client";

import { Check, Loader2, X } from "lucide-react";
import { useActionState, useState } from "react";

import { reviewAction, type FormState } from "@/app/actions";

const initial: FormState = { error: null };

/** Human-in-the-loop: approve (optionally edited) or reject with a reason. */
export function ReviewPanel({
  caseId,
  draft,
  signedInAs,
}: {
  caseId: number;
  draft: string;
  signedInAs: string | null;
}) {
  const [state, formAction, pending] = useActionState(reviewAction, initial);
  const [typedName, setTypedName] = useState("");
  const reviewer = signedInAs ?? typedName;
  const [reason, setReason] = useState("");
  const [reply, setReply] = useState(draft);
  const edited = reply.trim() !== draft.trim();

  const field =
    "w-full rounded-xl border border-line-strong bg-white px-3.5 py-2.5 text-[15px] text-ink placeholder:text-faint transition-shadow focus:border-accent focus:outline-none focus:ring-4 focus:ring-accent/15";

  return (
    <form action={formAction} className="card p-6" aria-busy={pending}>
      <input type="hidden" name="case_id" value={caseId} />
      <input type="hidden" name="original_reply" value={draft} />

      <div className="flex items-center justify-between">
        <h2 className="eyebrow">Human review</h2>
        {edited && <span className="text-xs font-medium text-accent">Edited</span>}
      </div>

      <div className="mt-4 grid gap-5 md:grid-cols-[1fr_2fr]">
        <div className="space-y-4">
          {signedInAs ? (
            <div>
              <p className="mb-1.5 text-[13px] font-medium text-muted">Reviewer</p>
              <p className="flex items-center gap-2 rounded-xl bg-canvas px-3.5 py-2.5 text-[15px] text-ink ring-1 ring-inset ring-line">
                <span aria-hidden className="size-1.5 rounded-full bg-ok" />
                Signed in as <span className="font-semibold">{signedInAs}</span>
              </p>
            </div>
          ) : (
            <div>
              <label htmlFor="reviewer" className="mb-1.5 block text-[13px] font-medium text-muted">
                Your name <span className="text-faint">(sign-in is off in local dev)</span>
              </label>
              <input
                id="reviewer"
                name="reviewer"
                value={typedName}
                onChange={(e) => setTypedName(e.target.value)}
                maxLength={100}
                autoComplete="name"
                placeholder="e.g. Kartik"
                className={field}
              />
            </div>
          )}
          <div>
            <label htmlFor="reason" className="mb-1.5 block text-[13px] font-medium text-muted">
              Reason <span className="text-faint">(needed to reject)</span>
            </label>
            <input
              id="reason"
              name="reason"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              maxLength={1000}
              placeholder="e.g. Needs the fraud team"
              className={field}
            />
          </div>
        </div>
        <div>
          <label htmlFor="reply" className="mb-1.5 block text-[13px] font-medium text-muted">
            Reply to send <span className="text-faint">(edit before approving if needed)</span>
          </label>
          <textarea
            id="reply"
            name="reply"
            rows={7}
            value={reply}
            onChange={(e) => setReply(e.target.value)}
            className={`${field} resize-y leading-relaxed`}
          />
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button
          type="submit"
          name="intent"
          value="approve"
          disabled={pending || !reviewer.trim()}
          className="inline-flex items-center gap-2 rounded-full bg-accent px-5 py-2.5 text-[15px] font-semibold text-white shadow-[0_8px_20px_-8px_rgb(59_110_245/0.8)] transition-all hover:bg-accent-deep active:scale-[0.98] disabled:cursor-not-allowed disabled:bg-[#c6cfe2] disabled:shadow-none"
        >
          {pending ? <Loader2 className="size-4 animate-spin" /> : <Check className="size-4" strokeWidth={2.5} />}
          {edited ? "Approve edited reply" : "Approve & send"}
        </button>
        <button
          type="submit"
          name="intent"
          value="reject"
          disabled={pending || !reviewer.trim() || !reason.trim()}
          className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-[15px] font-semibold text-ink ring-1 ring-line-strong transition-all hover:ring-danger-line hover:text-danger disabled:cursor-not-allowed disabled:opacity-50"
        >
          <X className="size-4" strokeWidth={2.5} />
          Reject
        </button>
        <p className="text-[13px] text-faint">Nothing reaches the customer until you approve.</p>
      </div>

      <div aria-live="polite">
        {state.error && (
          <p role="alert" className="mt-3 text-sm text-danger">
            {state.error}
          </p>
        )}
      </div>
    </form>
  );
}
