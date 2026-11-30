"""FastAPI app: triage complaints, list cases, and let a human approve or reject."""

import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app import db, tracing
from app.agent import triage as run_triage
from app.config import get_settings
from app.schemas import CaseStatus, Complaint
from app.tools import get_transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield
    tracing.flush()  # send any buffered traces before the server stops


app = FastAPI(title="DisputeDesk", version="0.1.0", lifespan=lifespan)


def rate_limit_key(request: Request) -> str:
    """Who to count requests for: the API key if one is sent (one bucket per client app),
    otherwise the caller's IP address."""
    return request.headers.get("x-api-key") or get_remote_address(request)


# Every /triage call costs real money (several LLM calls), so it is rate limited.
# In-memory counts are per process; with several replicas use Redis (storage_uri=...).
limiter = Limiter(key_func=rate_limit_key)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """If APP_API_KEY is set, every protected route needs a matching X-API-Key header."""
    expected = get_settings().app_api_key
    if expected is None or not expected.get_secret_value():
        return  # local dev: no key configured (unset or empty)
    # compare_digest: constant-time comparison, so timing can't leak the key
    if not x_api_key or not secrets.compare_digest(x_api_key, expected.get_secret_value()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing API key")


class ApproveRequest(BaseModel):
    reviewer: str = Field(min_length=1, max_length=100)
    edited_reply: str | None = Field(default=None, description="Optional human-edited reply")


class RejectRequest(BaseModel):
    reviewer: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=1000)


REVIEWABLE = {CaseStatus.PENDING_REVIEW.value, CaseStatus.ESCALATED.value}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/triage", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_api_key)])
@limiter.limit(lambda: get_settings().triage_rate_limit)
def triage(request: Request, complaint: Complaint):  # `request` is required by the limiter
    # Unknown customer -> 404 before spending any money on the LLM.
    if not get_transactions(complaint.customer_id, days=3650):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown customer {complaint.customer_id}")

    t = run_triage(complaint)
    result, guard = t.agent, t.guardrails
    case_status = CaseStatus.ESCALATED if guard.escalate else CaseStatus.PENDING_REVIEW

    case_id = db.create_case(
        customer_id=complaint.customer_id,
        redacted_text=result.redacted_text,
        classification=result.classification.model_dump(mode="json"),
        draft=result.draft.model_dump(mode="json"),
        guardrails={"escalate": guard.escalate, "reasons": guard.reasons,
                    "iterations": result.iterations, "stopped_reason": result.stopped_reason,
                    "trace_url": t.trace_url},
        steps=result.steps,
        status=case_status.value,
    )
    return db.get_case(case_id)


@app.get("/cases", dependencies=[Depends(require_api_key)])
def list_cases(status_filter: CaseStatus | None = Query(default=None, alias="status")):
    return db.list_cases(status_filter.value if status_filter else None)


@app.get("/cases/{case_id}", dependencies=[Depends(require_api_key)])
def get_case(case_id: int):
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")
    return case


def _reviewable_or_error(case_id: int) -> dict:
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")
    if case["status"] not in REVIEWABLE:
        # 409 Conflict: the request is valid, but the case is already decided.
        raise HTTPException(status.HTTP_409_CONFLICT, f"Case already {case['status']}")
    return case


@app.post("/cases/{case_id}/approve", dependencies=[Depends(require_api_key)])
def approve(case_id: int, body: ApproveRequest):
    case = _reviewable_or_error(case_id)
    final = body.edited_reply or case["draft"]["reply_text"]
    detail = "approved with edits" if body.edited_reply else "approved as drafted"
    db.set_status(case_id, CaseStatus.APPROVED.value, body.reviewer, detail, final_reply=final)
    return db.get_case(case_id)


@app.post("/cases/{case_id}/reject", dependencies=[Depends(require_api_key)])
def reject(case_id: int, body: RejectRequest):
    _reviewable_or_error(case_id)
    db.set_status(case_id, CaseStatus.REJECTED.value, body.reviewer, body.reason)
    return db.get_case(case_id)
