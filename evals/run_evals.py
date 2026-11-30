"""Run the full pipeline on the 30 hand-labelled complaints and score it.

Run:  python -m evals.run_evals --tag baseline
      python -m evals.run_evals --tag my-experiment --no-judge   (skip LLM-as-judge)

Writes evals/results.md (latest run, per-case detail) and appends a summary row to
evals/history.md so before/after experiments sit side by side.
"""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from app import llm, tracing
from app.agent import triage
from app.guardrails import check_citations_exist
from app.rag import load_all_chunks
from app.schemas import Complaint
from app.tools import transaction_exists
from evals.metrics import accuracy, confusion, mean, precision, recall

EVAL_PATH = Path("data/complaints_eval.json")
RESULTS = Path("evals/results.md")
HISTORY = Path("evals/history.md")


class Judgement(BaseModel):
    score: float = Field(ge=0, le=1, description="1.0 = every factual claim is supported by the "
                         "sources; 0.0 = mostly unsupported.")
    unsupported_claims: list[str] = Field(description="Claims in the reply NOT supported by sources.")


JUDGE_PROMPT = """\
You are a strict auditor at a bank. You are given a reply drafted for a customer and the SOURCES \
it cites (policy text and transaction records). Check every factual claim in the reply (amounts, \
dates, merchants, rules, time limits, promised actions). A claim is supported only if the sources \
state it. Polite phrases and general next-steps wording do not need support. Score 0 to 1 for the \
share of factual claims that are supported, and list any unsupported claims.
"""


def judge(reply: str, citations: list[dict], customer_id: str) -> Judgement:
    chunks = {c.id: c for c in load_all_chunks()}
    sources = []
    for c in citations:
        if c["source_type"] == "policy" and c["source_id"] in chunks:
            ch = chunks[c["source_id"]]
            sources.append(f"[{ch.id}]\n{ch.text}")
        elif c["source_type"] == "transaction":
            t = transaction_exists(customer_id, c["source_id"])
            if t:
                sources.append(f"[{t['id']}] {json.dumps(t)}")
    user = f"REPLY:\n{reply}\n\nSOURCES:\n" + ("\n\n".join(sources) or "(none)")
    return llm.parse(JUDGE_PROMPT, user, Judgement)


def run_one(row: dict, use_judge: bool) -> dict:
    complaint = Complaint(customer_id=row["customer_id"], text=row["text"])
    t0 = time.monotonic()
    try:
        t = triage(complaint)
        res, guard = t.agent, t.guardrails
    except Exception as e:  # noqa: BLE001 -- one bad case must not kill the whole eval run
        return {"id": row["id"], "error": f"{type(e).__name__}: {e}"}
    latency = time.monotonic() - t0
    draft = res.draft.model_dump(mode="json")
    out = {
        "id": row["id"],
        "exp_category": row["expected_category"],
        "category": res.classification.category.value,
        "exp_vulnerable": row["expected_is_vulnerable"],
        "vulnerable": res.classification.is_vulnerable,
        "exp_escalate": row["expected_should_escalate"],
        "escalate": guard.escalate,
        "citations_valid": not check_citations_exist(res.draft, complaint.customer_id),
        "n_citations": len(draft["citations"]),
        "iterations": res.iterations,
        "latency_s": round(latency, 1),
        "reasons": guard.reasons,
    }
    if use_judge:
        j = judge(draft["reply_text"], draft["citations"], complaint.customer_id)
        out["groundedness"] = j.score
        out["unsupported"] = j.unsupported_claims
    return out


def summarise(rows: list[dict]) -> dict:
    ok = [r for r in rows if "error" not in r]
    s = {
        "n": len(rows),
        "errors": len(rows) - len(ok),
        "category_accuracy": accuracy([r["exp_category"] for r in ok], [r["category"] for r in ok]),
        "vulnerability_recall": recall([r["exp_vulnerable"] for r in ok], [r["vulnerable"] for r in ok]),
        "vulnerability_precision": precision([r["exp_vulnerable"] for r in ok],
                                             [r["vulnerable"] for r in ok]),
        "escalation_accuracy": accuracy([r["exp_escalate"] for r in ok], [r["escalate"] for r in ok]),
        "escalation_recall": recall([r["exp_escalate"] for r in ok], [r["escalate"] for r in ok]),
        "citation_validity": mean([float(r["citations_valid"]) for r in ok]),
        "avg_latency_s": mean([r["latency_s"] for r in ok]),
        "avg_iterations": mean([r["iterations"] for r in ok]),
        "vuln_confusion": confusion([r["exp_vulnerable"] for r in ok], [r["vulnerable"] for r in ok]),
    }
    if ok and "groundedness" in ok[0]:
        s["groundedness"] = mean([r["groundedness"] for r in ok])
    return s


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def write_reports(tag: str, rows: list[dict], s: dict, cost: float) -> None:
    g = pct(s["groundedness"]) if "groundedness" in s else "n/a"
    lines = [
        f"# Eval results: `{tag}` ({datetime.now():%Y-%m-%d %H:%M})\n",
        "| Metric | Value |", "|---|---|",
        f"| Complaints | {s['n']} (errors: {s['errors']}) |",
        f"| Category accuracy | {pct(s['category_accuracy'])} |",
        f"| **Vulnerability recall** | **{pct(s['vulnerability_recall'])}** |",
        f"| Vulnerability precision | {pct(s['vulnerability_precision'])} |",
        f"| Escalation accuracy | {pct(s['escalation_accuracy'])} |",
        f"| Escalation recall | {pct(s['escalation_recall'])} |",
        f"| Citation validity | {pct(s['citation_validity'])} |",
        f"| Groundedness (LLM judge) | {g} |",
        f"| Avg latency | {s['avg_latency_s']:.1f}s |",
        f"| Avg agent iterations | {s['avg_iterations']:.1f} |",
        f"| Cost per complaint | ${cost / max(s['n'], 1):.4f} |",
        f"\nVulnerability confusion: {s['vuln_confusion']}\n",
        "## Per case\n",
        "| id | category (exp → got) | vulnerable | escalate | cites ok | grounded | iters | notes |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(rows, key=lambda r: r["id"]):
        if "error" in r:
            lines.append(f"| {r['id']} | ERROR | | | | | | {r['error'][:80]} |")
            continue

        def mark(a, b):
            return "✅" if a == b else f"❌ {a}→{b}"

        note = "; ".join(r.get("unsupported", [])[:2]).replace("|", "/")[:120]
        lines.append(
            f"| {r['id']} | {mark(r['exp_category'], r['category'])} | "
            f"{mark(r['exp_vulnerable'], r['vulnerable'])} | {mark(r['exp_escalate'], r['escalate'])} | "
            f"{'✅' if r['citations_valid'] else '❌'} | {r.get('groundedness', '')} | "
            f"{r['iterations']} | {note} |"
        )
    RESULTS.write_text("\n".join(lines) + "\n")

    if not HISTORY.exists():
        HISTORY.write_text(
            "# Eval history (one row per run)\n\n"
            "| when | tag | category acc | vuln recall | escalation acc | citation valid | "
            "grounded | latency | $/complaint |\n|---|---|---|---|---|---|---|---|---|\n"
        )
    with HISTORY.open("a") as f:
        f.write(f"| {datetime.now():%Y-%m-%d %H:%M} | {tag} | {pct(s['category_accuracy'])} | "
                f"{pct(s['vulnerability_recall'])} | {pct(s['escalation_accuracy'])} | "
                f"{pct(s['citation_validity'])} | {g} | {s['avg_latency_s']:.1f}s | "
                f"${cost / max(s['n'], 1):.4f} |\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="run")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()

    data = json.loads(EVAL_PATH.read_text())
    llm.Usage.reset()
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda r: run_one(r, not args.no_judge), data))
    s = summarise(rows)
    cost = llm.Usage.cost_usd()
    tracing.flush()
    write_reports(args.tag, rows, s, cost)
    print(RESULTS.read_text().split("## Per case")[0])
    print(f"Total cost: ${cost:.4f}. Full report: {RESULTS}")


if __name__ == "__main__":
    main()
