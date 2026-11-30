"use client";

import { ArrowUp, ChevronDown, Copy, HeartHandshake, Loader2, ShieldAlert, Undo2 } from "lucide-react";
import { type ReactNode, useActionState, useEffect, useRef, useState } from "react";

import { triageAction, type FormState } from "@/app/actions";

const CUSTOMERS = Array.from({ length: 50 }, (_, i) => `C${String(i + 1).padStart(3, "0")}`);

const SAMPLES = [
  {
    label: "Charged twice by my gym",
    Icon: Copy,
    customer: "C025",
    text: "Hi, I've been charged twice for my FitZone Gym membership, £46.82 taken two times on the same day about 5 weeks ago. Please refund the extra one.",
  },
  {
    label: "My refund never arrived",
    Icon: Undo2,
    customer: "C002",
    text: "VoltMobile promised me a refund of £35.10 weeks ago when I cancelled my add-on and I've heard nothing since. This is poor.",
  },
  {
    label: "A customer going through a hard time",
    Icon: HeartHandshake,
    customer: "C033",
    text: "SkyWay Airlines charged me £448.29 twice for one flight last week. I'm in the middle of chemotherapy at the moment and money is very tight. Please help.",
  },
  {
    label: "A payment I don't recognise",
    Icon: ShieldAlert,
    customer: "C003",
    text: "Someone has used my card 4111 1111 1111 1111 to pay £374.46 to PAYZ*GLOBALSHOP last week. I still have the card. Call me on 07700 900003.",
  },
] as const;

// What the agent is doing, shown while the request runs (the real steps, in order).
const STAGES = [
  "Removing card numbers and contact details",
  "Understanding the complaint",
  "Checking the customer's transactions",
  "Reading the dispute policy",
  "Applying the chargeback rules",
  "Drafting a reply and checking every source",
];

const initial: FormState = { error: null };

export function Composer({ toggle }: { toggle?: ReactNode }) {
  const [state, formAction, pending] = useActionState(triageAction, initial);
  const [text, setText] = useState("");
  const [customer, setCustomer] = useState("C025");
  const [stage, setStage] = useState(0);
  const formRef = useRef<HTMLFormElement>(null);
  const areaRef = useRef<HTMLTextAreaElement>(null);

  // Grow the textarea with its content (up to a limit), like a chat box.
  useEffect(() => {
    const el = areaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 260)}px`;
  }, [text]);

  // Step through the stages while the agent works.
  useEffect(() => {
    if (!pending) return;
    const t = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 2600);
    return () => {
      clearInterval(t);
      setStage(0);
    };
  }, [pending]);

  const canSend = text.trim().length >= 10 && !pending;

  return (
    <div className="mx-auto w-full max-w-3xl">
      <form ref={formRef} action={formAction} aria-busy={pending}>
        <div
          className={`flex items-end gap-2 rounded-[2rem] border border-white/70 bg-white py-2 pl-6 pr-2 shadow-pill transition-shadow focus-within:shadow-[0_1px_2px_rgb(27_31_39/0.06),0_18px_48px_-12px_rgb(59_110_245/0.4)] ${pending ? "opacity-80" : ""}`}
        >
          <label htmlFor="complaint" className="sr-only">
            Customer complaint
          </label>
          <textarea
            ref={areaRef}
            id="complaint"
            name="text"
            rows={1}
            value={text}
            maxLength={5000}
            disabled={pending}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && canSend) {
                e.preventDefault();
                formRef.current?.requestSubmit();
              }
            }}
            placeholder="Paste the customer's complaint…"
            className="max-h-[260px] min-h-[52px] flex-1 resize-none bg-transparent py-3.5 text-[17px] leading-relaxed text-ink placeholder:text-faint focus:outline-none focus-visible:outline-none"
          />

          <div className="mb-1 flex items-center gap-1.5">
            <label htmlFor="customer" className="sr-only">
              Customer
            </label>
            <div className="relative">
              <span aria-hidden className="pointer-events-none absolute left-3 top-1/2 size-1.5 -translate-y-1/2 rounded-full bg-accent" />
              <select
                id="customer"
                name="customer_id"
                value={customer}
                disabled={pending}
                onChange={(e) => setCustomer(e.target.value)}
                className="h-10 cursor-pointer appearance-none rounded-full bg-transparent pl-7 pr-8 text-[15px] font-medium text-ink transition-colors hover:bg-canvas focus-visible:bg-canvas"
              >
                {CUSTOMERS.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <ChevronDown aria-hidden className="pointer-events-none absolute right-2.5 top-1/2 size-4 -translate-y-1/2 text-muted" />
            </div>

            <button
              type="submit"
              disabled={!canSend}
              aria-label="Run triage"
              title="Run triage (⌘/Ctrl + Enter)"
              className="grid size-11 place-items-center rounded-full bg-accent text-white shadow-[0_8px_20px_-8px_rgb(59_110_245/0.8)] transition-all hover:bg-accent-deep active:scale-95 disabled:cursor-not-allowed disabled:bg-[#c6cfe2] disabled:shadow-none"
            >
              {pending ? <Loader2 className="size-5 animate-spin" /> : <ArrowUp className="size-5" strokeWidth={2.25} />}
            </button>
          </div>
        </div>
      </form>

      {/* Live region: progress while the agent works, or the error. Silent otherwise. */}
      <div className="px-6 text-center text-sm" aria-live="polite">
        {pending ? (
          <p key={stage} className="mt-4 inline-flex animate-rise items-center gap-2 text-muted">
            <span className="size-1.5 animate-pulse rounded-full bg-accent" />
            {STAGES[stage]}…
          </p>
        ) : state.error ? (
          <p role="alert" className="mt-4 text-danger">
            {state.error}
          </p>
        ) : null}
      </div>

      {toggle && !pending && <div className="mt-4">{toggle}</div>}

      {!pending && (
        <ul className="mx-auto mt-6 max-w-xl space-y-1" aria-label="Example complaints">
          {SAMPLES.map(({ label, Icon, customer: c, text: t }, i) => (
            <li key={label} className="animate-rise" style={{ animationDelay: `${i * 60}ms` }}>
              <button
                type="button"
                onClick={() => {
                  setText(t);
                  setCustomer(c);
                  areaRef.current?.focus();
                }}
                className="flex w-full items-center gap-3.5 rounded-2xl px-4 py-3 text-left text-[16px] text-ink transition-colors hover:bg-white/70"
              >
                <Icon aria-hidden className="size-5 shrink-0 text-muted" strokeWidth={1.75} />
                {label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
