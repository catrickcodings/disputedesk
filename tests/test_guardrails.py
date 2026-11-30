from app.guardrails import amounts_in, run_guardrails
from app.schemas import Citation, Classification, Complaint, DraftReply

COMPLAINT = Complaint(customer_id="C025", text="FitZone charged me £46.82 twice last month.")
OK_CLASS = Classification(category="duplicate_charge", urgency="medium", is_vulnerable=False,
                          vulnerability_reason=None, amount_gbp=46.82, merchant="FitZone")
POLICY = Citation(source_type="policy", source_id="dispute_policy.md#duplicate-charges")
TXN = Citation(source_type="transaction", source_id="T00463")


def draft(text="We can see two payments of £46.82 and will raise a chargeback.", cites=None,
          esc=False, reasons=None):
    return DraftReply(reply_text=text, citations=cites if cites is not None else [POLICY, TXN],
                      should_escalate=esc, escalation_reasons=reasons or [])


def test_clean_draft_passes():
    r = run_guardrails(COMPLAINT, OK_CLASS, draft())
    assert not r.escalate, r.reasons


def test_fake_policy_citation_escalates():
    bad = Citation(source_type="policy", source_id="dispute_policy.md#made-up-section")
    r = run_guardrails(COMPLAINT, OK_CLASS, draft(cites=[bad, TXN]))
    assert r.escalate and any("made-up-section" in x for x in r.reasons)


def test_other_customers_transaction_escalates():
    someone_else = Citation(source_type="transaction", source_id="T00465")  # belongs to C043
    r = run_guardrails(COMPLAINT, OK_CLASS, draft(cites=[POLICY, someone_else]))
    assert r.escalate


def test_wrong_amount_escalates():
    r = run_guardrails(COMPLAINT, OK_CLASS, draft(text="We will refund £99.99 to you."))
    assert r.escalate and any("99.99" in x for x in r.reasons)


def test_policy_amount_allowed_when_policy_cited():
    fees = Citation(source_type="policy", source_id="card_fees.md#late-payment-and-over-limit-fees")
    r = run_guardrails(COMPLAINT, OK_CLASS, draft(text="The late fee is £12.", cites=[fees]))
    assert not r.escalate, r.reasons


def test_no_policy_citation_escalates():
    r = run_guardrails(COMPLAINT, OK_CLASS, draft(cites=[TXN]))
    assert r.escalate


def test_fraud_always_escalates_even_if_draft_is_perfect():
    fraud = OK_CLASS.model_copy(update={"category": "fraud"})
    assert run_guardrails(COMPLAINT, fraud, draft()).escalate


def test_vulnerable_always_escalates():
    vul = OK_CLASS.model_copy(update={"is_vulnerable": True, "vulnerability_reason": "bereaved"})
    assert run_guardrails(COMPLAINT, vul, draft()).escalate


def test_amount_parser():
    assert amounts_in("£1,250.00 and £46.82 and £12") == {1250.0, 46.82, 12.0}
