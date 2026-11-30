"""The agent loop: redact -> classify -> (LLM decides tools -> run tools)* -> DraftReply.

Hand-written on purpose (no framework) so every step is visible and testable.
"""

import json
import time
from dataclasses import dataclass, field
from datetime import date

from app import llm, tracing
from app.classifier import classify
from app.config import get_settings
from app.guardrails import GuardrailResult, run_guardrails
from app.rag import search_policy
from app.redact import redact
from app.schemas import Classification, Complaint, DraftReply
from app.tools import TOOL_SCHEMAS, check_chargeback_eligibility, get_transactions
from app.tracing import observe

TIME_BUDGET_SECONDS = 60
MIN_LOOKBACK_DAYS = 90

SYSTEM_PROMPT = """\
You are a complaints handler assistant at a UK bank. You draft a reply to a customer's card \
payment complaint. A human handler will review your draft before anything is sent.

Process:
1. Call get_transactions to find the payment(s) the customer is talking about. Facts about \
payments come ONLY from this tool, never from the customer's text or your assumptions.
2. Call search_policy (one or more times) to find the policy sections that apply.
3. For a dispute (not fraud, not 'other'), call check_chargeback_eligibility with the date of \
the relevant transaction. Never decide eligibility yourself.
4. Then return the final DraftReply.

Reply rules:
- Plain, kind English. Outcome first, then reasons, then next steps and timescales.
- Only state facts supported by a tool result. Every amount you mention must exactly match a \
transaction amount or a policy figure.
- Cite every policy chunk id and transaction id you relied on, exactly as the tools returned them.
- If a matching refund (negative amount, same merchant) is already on the account, tell the \
customer the date and amount. Never offer to refund twice.
- If the transaction cannot be found, say so and escalate.
- Fraud / unauthorised payments: do not decide an outcome; explain the card will be blocked and \
the fraud team will contact them; escalate.
- Escalate (should_escalate=true, with reasons) for: fraud, any vulnerability, outside the \
chargeback time limit, Ombudsman mentioned, facts that don't match, or if you are unsure.
- Never promise a refund that a tool did not confirm is possible.
- [CARD], [EMAIL], [PHONE] are redacted personal data. Never ask for full card numbers.
"""


@dataclass
class AgentResult:
    redacted_text: str
    classification: Classification
    draft: DraftReply
    steps: list[dict] = field(default_factory=list)
    iterations: int = 0
    stopped_reason: str = "answered"


def _tool_registry(customer_id: str) -> dict:
    """Map tool name -> python function. customer_id is bound here, not chosen by the LLM.
    Each tool is wrapped so it shows up as its own span in the Langfuse trace."""

    @observe(name="get_transactions", as_type="tool")
    def _get_transactions(merchant=None, days=None):
        # Customers' dates are fuzzy ("last week" may be 8+ days ago). Never let the model
        # narrow the window below MIN_LOOKBACK_DAYS, or it can miss the very payment in question.
        return get_transactions(customer_id, merchant, max(days or 365, MIN_LOOKBACK_DAYS))

    @observe(name="search_policy", as_type="retriever")
    def _search_policy(query):
        return search_policy(query, k=4)

    @observe(name="check_chargeback_eligibility", as_type="tool")
    def _eligibility(transaction_date, category, expected_delivery_date=None):
        return check_chargeback_eligibility(transaction_date, category, expected_delivery_date)

    return {
        "get_transactions": _get_transactions,
        "search_policy": _search_policy,
        "check_chargeback_eligibility": _eligibility,
    }


def _escalation(reason: str) -> DraftReply:
    return DraftReply(
        reply_text="Thank you for getting in touch. Your complaint has been passed to a specialist "
                   "who will review it and contact you.",
        citations=[],
        should_escalate=True,
        escalation_reasons=[reason],
    )


def _print_step(i: int, name: str, args: dict, result) -> None:
    """Debug helper: watch the agent 'think' in the terminal."""
    preview = json.dumps(result, default=str)
    print(f"  [iter {i}] {name}({args}) -> {preview[:160]}{'...' if len(preview) > 160 else ''}")


# capture_input=False: the Complaint contains raw PII; we log the redacted text in triage().
@observe(name="agent", as_type="agent", capture_input=False, capture_output=False)
def run_agent(complaint: Complaint, verbose: bool = False) -> AgentResult:
    max_iters = get_settings().max_agent_iters
    started = time.monotonic()

    # 1. Redact first: no PII ever reaches the LLM. Then classify.
    redacted = redact(complaint.text)
    classification = classify(redacted)
    tools = _tool_registry(complaint.customer_id)

    # 2. Conversation so far.
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": (
            f"Today's date: {date.today().isoformat()}\n"
            f"Customer complaint (redacted):\n{redacted}\n\n"
            f"Classifier output:\n{classification.model_dump_json(indent=2)}"
        )},
    ]
    steps: list[dict] = []

    # 3. The loop: the LLM either asks for tools or gives the final answer.
    for i in range(1, max_iters + 1):
        if time.monotonic() - started > TIME_BUDGET_SECONDS:
            return AgentResult(redacted, classification, _escalation("Agent time budget exceeded"),
                               steps, i - 1, "timeout")

        msg = llm.chat(messages, tools=TOOL_SCHEMAS, schema=DraftReply)

        if not msg.tool_calls:  # final answer
            if msg.parsed is None:
                return AgentResult(redacted, classification,
                                   _escalation("Model gave no valid draft"), steps, i, "no_parse")
            if verbose:
                print(f"  [iter {i}] FINAL ANSWER")
            return AgentResult(redacted, classification, msg.parsed, steps, i, "answered")

        # Record the assistant's tool request, then run each tool and append its result.
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ],
        })
        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
                fn = tools[name]  # KeyError if the model invents a tool
                result = fn(**args)
            except Exception as e:  # noqa: BLE001 -- any tool error goes back to the model
                args = locals().get("args", {})
                result = {"error": f"{type(e).__name__}: {e}"}
            steps.append({"iteration": i, "tool": name, "args": args, "result": result})
            if verbose:
                _print_step(i, name, args, result)
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, default=str)})

    # 4. Ran out of iterations without an answer: never guess, escalate.
    return AgentResult(redacted, classification,
                       _escalation(f"No answer within {max_iters} agent iterations"),
                       steps, max_iters, "max_iterations")


@dataclass
class TriageResult:
    agent: AgentResult
    guardrails: GuardrailResult
    trace_url: str | None = None


@observe(name="triage", capture_input=False, capture_output=False)
def triage(complaint: Complaint, verbose: bool = False) -> TriageResult:
    """The full pipeline as ONE trace: redact -> classify -> agent loop -> guardrails."""
    redacted = redact(complaint.text)
    with tracing.trace_attributes(trace_name="triage", tags=["disputedesk"],
                                  metadata={"customer_id": complaint.customer_id}):
        tracing.update_span(input={"customer_id": complaint.customer_id, "complaint": redacted})
        result = run_agent(complaint, verbose=verbose)
        guard = run_guardrails(complaint, result.classification, result.draft)
        tracing.update_span(output={
            "category": result.classification.category.value,
            "is_vulnerable": result.classification.is_vulnerable,
            "escalate": guard.escalate,
            "reasons": guard.reasons,
            "iterations": result.iterations,
            "reply": result.draft.reply_text,
        })
        tracing.score_trace("escalated", float(guard.escalate))
        return TriageResult(result, guard, tracing.current_trace_url())
