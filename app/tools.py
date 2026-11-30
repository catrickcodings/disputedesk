"""Tools the agent can call. Facts come from systems (SQLite) and rules from code, never the LLM."""

import sqlite3
from contextlib import closing
from datetime import date

from app.config import get_settings

CHARGEBACK_LIMIT_DAYS = 120
DISPUTABLE = {"duplicate_charge", "refund_not_received", "goods_not_received", "billing_error"}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_settings().db_path)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


def get_transactions(customer_id: str, merchant: str | None = None, days: int = 365) -> list[dict]:
    """A customer's transactions from the last `days` days, newest first.

    days defaults to 365 (not 120) so the agent can SEE old transactions and say "out of time".
    Merchant match is case-insensitive and partial ("fitzone" matches "FitZone Gym").
    Parameters are bound with '?', never string-formatted, so SQL injection is impossible.
    """
    sql = """
        SELECT id, merchant, amount_gbp, txn_date, status, type
        FROM transactions
        WHERE customer_id = ?
          AND txn_date >= date('now', ?)
    """
    params: list = [customer_id, f"-{int(days)} days"]
    if merchant:
        sql += " AND LOWER(merchant) LIKE ?"
        params.append(f"%{merchant.lower()}%")
    sql += " ORDER BY txn_date DESC, id"
    with closing(_connect()) as conn:
        return [dict(r) for r in conn.execute(sql, params)]


def transaction_exists(customer_id: str, txn_id: str) -> dict | None:
    """Used by guardrails: does this transaction id belong to this customer?"""
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT id, merchant, amount_gbp, txn_date, status, type FROM transactions "
            "WHERE id = ? AND customer_id = ?",
            (txn_id, customer_id),
        ).fetchone()
    return dict(row) if row else None


def check_chargeback_eligibility(
    transaction_date: str,
    category: str,
    expected_delivery_date: str | None = None,
    today: date | None = None,
) -> dict:
    """Deterministic chargeback rules. Same input -> same answer, every time (and testable)."""
    today = today or date.today()

    def result(eligible: bool, reason: str, days: int | None = None, deadline: date | None = None):
        return {
            "eligible": eligible,
            "reason": reason,
            "days_elapsed": days,
            "deadline": deadline.isoformat() if deadline else None,
        }

    if category == "fraud":
        return result(False, "Unauthorised payment: handled by the fraud process (refund by end "
                             "of next business day), not by chargeback. Escalate to fraud team.")
    if category not in DISPUTABLE:
        return result(False, f"Category '{category}' is not a disputable card payment.")

    try:
        txn_day = date.fromisoformat(transaction_date)
        start = date.fromisoformat(expected_delivery_date) if (
            category == "goods_not_received" and expected_delivery_date
        ) else txn_day
    except ValueError:
        return result(False, "Invalid date format; expected YYYY-MM-DD.")

    if txn_day > today:
        return result(False, "Transaction date is in the future; data looks wrong. Escalate.")

    # For non-delivery, the clock may not have started yet (expected date still ahead).
    days = max((today - start).days, 0)
    deadline = date.fromordinal(start.toordinal() + CHARGEBACK_LIMIT_DAYS)
    if days <= CHARGEBACK_LIMIT_DAYS:  # day 120 itself is still in time
        return result(True, f"Within the {CHARGEBACK_LIMIT_DAYS}-day chargeback limit.", days, deadline)
    return result(False, f"Outside the {CHARGEBACK_LIMIT_DAYS}-day chargeback limit ({days} days). "
                         "No chargeback possible; escalate (goodwill / Section 75 review).",
                  days, deadline)


# ---------------------------------------------------------------------------
# What the LLM sees. Note: get_transactions has NO customer_id parameter: the agent
# binds it to the complaint's customer, so the model cannot read other customers' data.
# ---------------------------------------------------------------------------
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_transactions",
            "description": "Get this customer's card transactions (newest first). Refunds have "
                           "negative amount_gbp and type 'refund'.",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "merchant": {"type": ["string", "null"],
                                 "description": "Merchant name filter (partial match), or null."},
                    "days": {"type": ["integer", "null"],
                             "description": "Look-back window in days, or null for 365."},
                },
                "required": ["merchant", "days"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the bank's policy documents. Returns chunks with ids to cite.",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_chargeback_eligibility",
            "description": "Deterministic chargeback rules (time limit etc). Always use this "
                           "instead of deciding eligibility yourself.",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    "transaction_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "category": {"type": "string"},
                    "expected_delivery_date": {"type": ["string", "null"],
                                               "description": "YYYY-MM-DD for goods, or null"},
                },
                "required": ["transaction_date", "category", "expected_delivery_date"],
                "additionalProperties": False,
            },
        },
    },
]
