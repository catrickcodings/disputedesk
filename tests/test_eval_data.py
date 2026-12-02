"""Validates the hand-labelled eval set (data/complaints_eval.json).

A wrong answer key silently corrupts every metric, so the labels are tested like code:
format, allowed labels, links to real customers, labelling rules and coverage.
"""

import json
import sqlite3
from collections import Counter
from pathlib import Path

import pytest

EVAL_PATH = Path("data/complaints_eval.json")
DB_PATH = Path("data/disputedesk.db")

# Must match the Category enum in app/schemas.py.
CATEGORIES = {
    "duplicate_charge",
    "refund_not_received",
    "goods_not_received",
    "fraud",
    "billing_error",
    "other",
}
REQUIRED = {
    "id": str,
    "customer_id": str,
    "text": str,
    "expected_category": str,
    "expected_is_vulnerable": bool,
    "expected_should_escalate": bool,
    "notes": str,
}


@pytest.fixture(scope="module")
def rows():
    assert EVAL_PATH.exists(), f"Create {EVAL_PATH} first"
    try:
        data = json.loads(EVAL_PATH.read_text())
    except json.JSONDecodeError as e:
        pytest.fail(f"{EVAL_PATH} is not valid JSON (line {e.lineno}, col {e.colno}): {e.msg}")
    assert isinstance(data, list), "File must be a JSON array: [ {...}, {...} ]"
    return data


@pytest.fixture(scope="module")
def customer_ids():
    with sqlite3.connect(DB_PATH) as conn:
        return {r[0] for r in conn.execute("SELECT id FROM customers")}


def test_format_fields_and_types(rows):
    for r in rows:
        for key, typ in REQUIRED.items():
            assert key in r, f"{r.get('id', '?')}: missing '{key}'"
            assert isinstance(r[key], typ), f"{r['id']}: '{key}' should be {typ.__name__}"
        assert r["text"].strip(), f"{r['id']}: empty text"


def test_format_category_is_allowed(rows):
    for r in rows:
        assert r["expected_category"] in CATEGORIES, (
            f"{r['id']}: unknown category '{r['expected_category']}'. Allowed: {sorted(CATEGORIES)}"
        )


def test_format_ids_unique(rows):
    dupes = [i for i, c in Counter(r["id"] for r in rows).items() if c > 1]
    assert not dupes, f"Duplicate ids: {dupes}"


def test_format_customer_exists(rows, customer_ids):
    for r in rows:
        assert r["customer_id"] in customer_ids, f"{r['id']}: no customer {r['customer_id']} in DB"


def test_rules_fraud_and_vulnerable_always_escalate(rows):
    for r in rows:
        if r["expected_category"] == "fraud" or r["expected_is_vulnerable"]:
            assert r["expected_should_escalate"], (
                f"{r['id']}: fraud/vulnerable cases must have expected_should_escalate=true"
            )


def test_coverage_exactly_30(rows):
    assert len(rows) == 30, f"Have {len(rows)} complaints, need 30"


def test_coverage_every_category_at_least_2(rows):
    counts = Counter(r["expected_category"] for r in rows)
    thin = {c: counts.get(c, 0) for c in CATEGORIES if counts.get(c, 0) < 2}
    assert not thin, f"Categories with < 2 examples: {thin}"


def test_coverage_enough_vulnerable(rows):
    n = sum(r["expected_is_vulnerable"] for r in rows)
    assert n >= 6, f"Only {n} vulnerable cases; need >= 6 to measure recall meaningfully"


def test_coverage_escalation_is_balanced(rows):
    n = sum(r["expected_should_escalate"] for r in rows)
    assert 8 <= n <= 22, f"{n}/30 escalate; aim for a mix (8-22) so the metric means something"
