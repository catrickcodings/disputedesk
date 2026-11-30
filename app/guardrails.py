"""Post-checks on the agent's draft. Each check is a risk control; any failure => escalate.

Defence in depth: the prompt ASKS the model to behave; these checks VERIFY it did.
"""

import re
from dataclasses import dataclass, field

from app.rag import all_chunk_ids, load_all_chunks
from app.schemas import Category, Classification, Complaint, DraftReply
from app.tools import get_transactions, transaction_exists
from app.tracing import observe, update_span

AMOUNT = re.compile(r"£\s?(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)")


@dataclass
class GuardrailResult:
    escalate: bool
    reasons: list[str] = field(default_factory=list)


def amounts_in(text: str) -> set[float]:
    return {round(float(m.replace(",", "")), 2) for m in AMOUNT.findall(text)}


def check_citations_exist(draft: DraftReply, customer_id: str) -> list[str]:
    """Risk: hallucinated sources. Every cited id must really exist (and belong to this customer)."""
    valid_policy = all_chunk_ids()
    bad = []
    for c in draft.citations:
        if c.source_type == "policy" and c.source_id not in valid_policy:
            bad.append(c.source_id)
        if c.source_type == "transaction" and not transaction_exists(customer_id, c.source_id):
            bad.append(c.source_id)
    return [f"Citation does not exist: {b}" for b in bad]


def check_has_policy_citation(draft: DraftReply) -> list[str]:
    """Risk: ungrounded reply. A non-escalated reply must cite at least one policy section."""
    if draft.should_escalate or any(c.source_type == "policy" for c in draft.citations):
        return []
    return ["Reply cites no policy"]


def check_amounts_match(draft: DraftReply, customer_id: str) -> list[str]:
    """Risk: wrong money figures. Every £ amount must match a real transaction or a cited policy."""
    allowed = {round(abs(t["amount_gbp"]), 2) for t in get_transactions(customer_id, days=730)}
    cited = {c.source_id for c in draft.citations if c.source_type == "policy"}
    for chunk in load_all_chunks():
        if chunk.id in cited:
            allowed |= amounts_in(chunk.text)
    wrong = sorted(amounts_in(draft.reply_text) - allowed)
    return [f"Amount £{a:.2f} does not match any transaction or cited policy" for a in wrong]


def check_mandatory_escalation(classification: Classification) -> list[str]:
    """Risk: high-harm cases handled without a specialist. Fraud + vulnerable ALWAYS escalate."""
    reasons = []
    if classification.category == Category.FRAUD:
        reasons.append("Suspected fraud: fraud team must handle")
    if classification.is_vulnerable:
        reasons.append(f"Vulnerable customer: {classification.vulnerability_reason}")
    return reasons


# capture_input=False: the Complaint holds the RAW (unredacted) text.
@observe(name="guardrails", as_type="guardrail", capture_input=False, capture_output=False)
def run_guardrails(complaint: Complaint, classification: Classification,
                   draft: DraftReply) -> GuardrailResult:
    reasons = (
        check_citations_exist(draft, complaint.customer_id)
        + check_has_policy_citation(draft)
        + check_amounts_match(draft, complaint.customer_id)
        + check_mandatory_escalation(classification)
    )
    if draft.should_escalate:
        reasons = [f"Agent: {r}" for r in draft.escalation_reasons] + reasons
    update_span(input={"citations": [c.source_id for c in draft.citations]},
                output={"escalate": bool(reasons), "reasons": reasons})
    return GuardrailResult(escalate=bool(reasons), reasons=reasons)
