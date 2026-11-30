from datetime import date

import pytest

from app.tools import check_chargeback_eligibility, get_transactions, transaction_exists

TODAY = date(2026, 6, 1)


def elig(txn, cat="duplicate_charge", **kw):
    return check_chargeback_eligibility(txn, cat, today=TODAY, **kw)


def test_within_limit():
    r = elig("2026-05-01")
    assert r["eligible"] and r["days_elapsed"] == 31


def test_exactly_day_120_is_in_time():
    r = elig("2026-02-01")  # 120 days before 2026-06-01
    assert r["days_elapsed"] == 120 and r["eligible"]


def test_day_121_is_out_of_time():
    r = elig("2026-01-31")
    assert r["days_elapsed"] == 121 and not r["eligible"]


def test_fraud_is_never_a_chargeback():
    r = elig("2026-05-30", "fraud")
    assert not r["eligible"] and "fraud" in r["reason"].lower()


@pytest.mark.parametrize("cat", ["other", "banana"])
def test_unknown_or_other_category_not_eligible(cat):
    assert not elig("2026-05-30", cat)["eligible"]


def test_future_date_rejected():
    r = elig("2026-07-01")
    assert not r["eligible"] and "future" in r["reason"]


def test_bad_date_format():
    assert not elig("01/05/2026")["eligible"]


def test_goods_clock_starts_at_expected_delivery():
    # Paid 150 days ago, expected 100 days after payment -> only 50 days on the clock.
    r = elig("2026-01-02", "goods_not_received", expected_delivery_date="2026-04-12")
    assert r["eligible"] and r["days_elapsed"] == 50


def test_goods_without_expected_date_uses_txn_date():
    assert not elig("2026-01-02", "goods_not_received")["eligible"]


# --- DB-backed (uses the seeded synthetic data) ---

def test_get_transactions_finds_planted_duplicate():
    rows = get_transactions("C025", merchant="fitzone")
    ids = {r["id"] for r in rows}
    assert {"T00463", "T00464"} <= ids


def test_get_transactions_only_returns_that_customer():
    assert all(transaction_exists("C025", r["id"]) for r in get_transactions("C025"))


def test_sql_injection_attempt_returns_nothing():
    assert get_transactions("C025' OR '1'='1") == []


def test_agent_cannot_narrow_lookback_below_minimum():
    """Regression: 'last week' made the model ask for days=7 and miss an 8-day-old payment."""
    from app.agent import _tool_registry

    rows = _tool_registry("C003")["get_transactions"](merchant="PAYZ*GLOBALSHOP", days=7)
    assert any(r["id"] == "T00501" for r in rows)
