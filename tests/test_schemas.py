"""Tests for app/schemas.py. You write the models; these tell you when each task is done.

Task 1:  pytest tests/test_schemas.py -k "enum or complaint" -v
Task 2:  pytest tests/test_schemas.py -k classification -v
Task 3:  pytest tests/test_schemas.py -k "citation or draft" -v
Task 4:  pytest tests/test_schemas.py -k case -v

Imports are inside each test so one missing model doesn't break the other tasks' tests.
"""

import pytest
from pydantic import ValidationError

EVAL_CATEGORIES = {
    "duplicate_charge", "refund_not_received", "goods_not_received",
    "fraud", "billing_error", "other",
}


# ---------------- Task 1: enums + Complaint ----------------

def test_enum_category_matches_eval_set():
    from app.schemas import Category
    assert {c.value for c in Category} == EVAL_CATEGORIES


def test_enum_category_rejects_unknown():
    from app.schemas import Category
    with pytest.raises(ValueError):
        Category("very_bad")


def test_enum_urgency_values():
    from app.schemas import Urgency
    assert {u.value for u in Urgency} == {"low", "medium", "high"}


def test_enum_is_a_string():
    from app.schemas import Category
    assert Category.FRAUD == "fraud"  # (str, Enum) compares equal to its value


def test_complaint_valid():
    from app.schemas import Complaint
    c = Complaint(customer_id="C025", text="I was charged twice by FitZone Gym.")
    assert c.customer_id == "C025"


@pytest.mark.parametrize("bad_id", ["25", "C25", "c025", "C0250", "X025", ""])
def test_complaint_rejects_bad_customer_id(bad_id):
    from app.schemas import Complaint
    with pytest.raises(ValidationError):
        Complaint(customer_id=bad_id, text="I was charged twice by FitZone Gym.")


@pytest.mark.parametrize("bad_text", ["", "hi", "x" * 5001])
def test_complaint_rejects_bad_text_length(bad_text):
    from app.schemas import Complaint
    with pytest.raises(ValidationError):
        Complaint(customer_id="C025", text=bad_text)


# ---------------- Task 2: Classification ----------------

GOOD_CLASSIFICATION = {
    "category": "duplicate_charge",
    "urgency": "medium",
    "is_vulnerable": False,
    "vulnerability_reason": None,
    "amount_gbp": 46.82,
    "merchant": "FitZone Gym",
}


def test_classification_valid_and_strings_converted():
    from app.schemas import Category, Classification, Urgency
    c = Classification(**GOOD_CLASSIFICATION)
    assert c.category is Category.DUPLICATE_CHARGE
    assert c.urgency is Urgency.MEDIUM


def test_classification_from_llm_json_string():
    from app.schemas import Classification
    raw = ('{"category": "fraud", "urgency": "high", "is_vulnerable": false, '
           '"vulnerability_reason": null, "amount_gbp": 141.27, "merchant": null}')
    c = Classification.model_validate_json(raw)
    assert c.amount_gbp == 141.27 and c.merchant is None


def test_classification_rejects_very_high_urgency():
    from app.schemas import Classification
    with pytest.raises(ValidationError):
        Classification(**{**GOOD_CLASSIFICATION, "urgency": "very high"})


def test_classification_rejects_negative_amount():
    from app.schemas import Classification
    with pytest.raises(ValidationError):
        Classification(**{**GOOD_CLASSIFICATION, "amount_gbp": -10})


def test_classification_vulnerable_needs_reason():
    from app.schemas import Classification
    with pytest.raises(ValidationError):
        Classification(**{**GOOD_CLASSIFICATION, "is_vulnerable": True,
                          "vulnerability_reason": None})


def test_classification_vulnerable_with_reason_ok():
    from app.schemas import Classification
    c = Classification(**{**GOOD_CLASSIFICATION, "is_vulnerable": True,
                          "vulnerability_reason": "Recently bereaved"})
    assert c.is_vulnerable


def test_classification_fields_have_descriptions():
    """Descriptions are sent to the LLM in Step 4, so every field needs one."""
    from app.schemas import Classification
    missing = [n for n, f in Classification.model_fields.items() if not f.description]
    assert not missing, f"Add Field(description=...) to: {missing}"


# ---------------- Task 3: Citation + DraftReply ----------------

def test_citation_policy_and_transaction():
    from app.schemas import Citation
    Citation(source_type="policy", source_id="dispute_policy.md#duplicate-charges")
    Citation(source_type="transaction", source_id="T00463")


def test_citation_rejects_unknown_source_type():
    from app.schemas import Citation
    with pytest.raises(ValidationError):
        Citation(source_type="my_memory", source_id="x")


def test_draft_reply_valid():
    from app.schemas import Citation, DraftReply
    d = DraftReply(
        reply_text="We can see two payments of £46.82 to FitZone Gym...",
        citations=[Citation(source_type="transaction", source_id="T00463")],
        should_escalate=False,
        escalation_reasons=[],
    )
    assert len(d.citations) == 1


def test_draft_reply_rejects_empty_text():
    from app.schemas import DraftReply
    with pytest.raises(ValidationError):
        DraftReply(reply_text="", citations=[], should_escalate=False, escalation_reasons=[])


def test_draft_reply_escalation_needs_a_reason():
    from app.schemas import DraftReply
    with pytest.raises(ValidationError):
        DraftReply(reply_text="Passing to a specialist.", citations=[],
                   should_escalate=True, escalation_reasons=[])


# ---------------- Task 4: Case ----------------

def _make_case(**overrides):
    from app.schemas import Case, Classification, Complaint, DraftReply
    return Case(
        complaint=Complaint(customer_id="C025", text="I was charged twice by FitZone Gym."),
        classification=Classification(**GOOD_CLASSIFICATION),
        draft=DraftReply(reply_text="Draft...", citations=[], should_escalate=False,
                         escalation_reasons=[]),
        **overrides,
    )


def test_case_defaults():
    from app.schemas import CaseStatus
    case = _make_case()
    assert case.status is CaseStatus.PENDING_REVIEW
    assert case.created_at is not None
    assert case.id is None  # the DB assigns it later


def test_case_status_values():
    from app.schemas import CaseStatus
    assert {s.value for s in CaseStatus} == {"pending_review", "escalated", "approved", "rejected"}


def test_case_json_round_trip():
    from app.schemas import Case
    case = _make_case()
    again = Case.model_validate_json(case.model_dump_json())
    assert again == case


def test_case_created_at_not_shared():
    """Each case must get its OWN timestamp (classic default-value bug)."""
    import time
    a = _make_case()
    time.sleep(0.01)
    b = _make_case()
    assert a.created_at != b.created_at
