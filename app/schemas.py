"""Data shapes for DisputeDesk. Every object that moves through the system is defined here."""

from datetime import UTC, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Category(str, Enum):
    """What the customer is complaining about. Must match the eval set labels exactly."""

    DUPLICATE_CHARGE = "duplicate_charge"
    REFUND_NOT_RECEIVED = "refund_not_received"
    GOODS_NOT_RECEIVED = "goods_not_received"
    FRAUD = "fraud"
    BILLING_ERROR = "billing_error"
    OTHER = "other"


class Urgency(str, Enum):
    """How quickly the case needs a human to act on it.

    - low:    no money at risk right now, e.g. a question about fees or a small, old charge
    - medium: a normal dispute with money owed to the customer, e.g. a duplicate charge
    - high:   ongoing risk or harm, e.g. suspected fraud, a vulnerable customer,
              or a deadline close to expiring
    """

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Complaint(BaseModel):
    """An incoming customer complaint (raw text, before redaction)."""

    customer_id: str = Field(
        pattern=r"^C\d{3}$", description="Customer ID: 'C' followed by 3 digits, e.g. C025"
    )
    text: str = Field(
        min_length=10,
        max_length=5000,
        description="The customer's complaint message, in their own words",
    )


# ---------------------------------------------------------------------------
# Classifier output. The LLM fills this in, so every description is an
# instruction to the model. No defaults: OpenAI strict mode needs every field.
# ---------------------------------------------------------------------------
class Classification(BaseModel):
    category: Category = Field(
        description=(
            "What the customer is complaining about. duplicate_charge: charged more than once "
            "for one purchase. refund_not_received: a promised refund has not arrived. "
            "goods_not_received: paid but goods/service never arrived. fraud: the customer "
            "did not make or recognise the payment, or was scammed. billing_error: wrong "
            "amount, charged after cancelling, or a pending charge query. other: anything else "
            "(fees, general questions, complaints about complaint handling)."
        )
    )
    urgency: Urgency = Field(
        description=(
            "high: suspected fraud, a vulnerable customer, or a deadline at risk. "
            "medium: a normal dispute with money owed. low: questions, no money at risk."
        )
    )
    is_vulnerable: bool = Field(
        description=(
            "True if ANY sign the customer may be vulnerable: illness (physical or mental), "
            "bereavement, job loss or reduced income, debt or money worries, older age or low "
            "digital confidence, being a scam victim, or clear distress. Anger alone is NOT "
            "vulnerability. When in doubt, choose true."
        )
    )
    vulnerability_reason: str | None = Field(
        description="If is_vulnerable is true: a short reason quoting the signal. Otherwise null."
    )
    amount_gbp: float | None = Field(
        ge=0, description="The disputed amount in GBP as a positive number, or null if not stated."
    )
    merchant: str | None = Field(
        description="The merchant name as written by the customer, or null if not mentioned."
    )

    @model_validator(mode="after")
    def vulnerable_needs_reason(self):
        if self.is_vulnerable and not (self.vulnerability_reason or "").strip():
            raise ValueError("vulnerability_reason is required when is_vulnerable is true")
        return self


# ---------------------------------------------------------------------------
# Agent output
# ---------------------------------------------------------------------------
class Citation(BaseModel):
    source_type: Literal["policy", "transaction"] = Field(
        description="'policy' for a policy chunk, 'transaction' for a customer transaction."
    )
    source_id: str = Field(
        description="Exact id as returned by a tool, e.g. 'dispute_policy.md#duplicate-charges' "
        "or 'T00463'. Never invent ids."
    )


class DraftReply(BaseModel):
    reply_text: str = Field(
        min_length=1,
        description="The reply to the customer: plain English, outcome first, next steps and "
        "timescales. Only state facts supported by the citations.",
    )
    citations: list[Citation] = Field(
        description="Every policy chunk and transaction the reply relies on."
    )
    should_escalate: bool = Field(
        description="True if a specialist human must handle this case (fraud, vulnerable, out of "
        "time, Ombudsman mentioned, facts don't match, or unsure)."
    )
    escalation_reasons: list[str] = Field(
        description="Why the case is escalated. Empty list if should_escalate is false."
    )

    @model_validator(mode="after")
    def escalation_needs_reason(self):
        if self.should_escalate and not self.escalation_reasons:
            raise ValueError("escalation_reasons must not be empty when should_escalate is true")
        return self


# ---------------------------------------------------------------------------
# Stored case (internal, never produced by the LLM, so defaults are fine)
# ---------------------------------------------------------------------------
class CaseStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    ESCALATED = "escalated"
    APPROVED = "approved"
    REJECTED = "rejected"


class Case(BaseModel):
    id: int | None = None
    complaint: Complaint
    classification: Classification
    draft: DraftReply
    status: CaseStatus = CaseStatus.PENDING_REVIEW
    # default_factory: called for EACH new Case, so every case gets its own timestamp
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
