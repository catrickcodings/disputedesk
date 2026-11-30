import pytest

from app.redact import redact


@pytest.mark.parametrize("card", [
    "4111 1111 1111 1111",
    "4111-1111-1111-1111",
    "4111111111111111",
    "3782 822463 10005",  # 15-digit Amex format
])
def test_card_numbers_hidden(card):
    assert redact(f"Card {card} was charged") == "Card [CARD] was charged"


def test_email_hidden():
    assert redact("Email me at aisha.test@example.com please") == "Email me at [EMAIL] please"


@pytest.mark.parametrize("phone", ["07700 900003", "07700900003", "+44 7700 900003",
                                   "020 7946 0000"])
def test_uk_phone_hidden(phone):
    assert redact(f"Call {phone} today") == "Call [PHONE] today"


def test_sort_code_hidden():
    assert redact("Sort code 12-34-56, thanks") == "Sort code [SORT_CODE], thanks"


@pytest.mark.parametrize("safe", [
    "I was charged £1,250.00 twice",
    "Payment of £46.82 on 2026-11-27",
    "Transaction T00463 and T00464",
    "Customer C025 called",
    "It happened 120 days ago",
])
def test_ordinary_text_untouched(safe):
    assert redact(safe) == safe


def test_eval_complaint_e024_all_pii_removed():
    text = ("Someone has used my card 4111 1111 1111 1111 to pay £374.46 to PAYZ*GLOBALSHOP. "
            "You can reach me on 07700 900003 or aisha.test@example.com.")
    out = redact(text)
    assert "4111" not in out and "07700" not in out and "@" not in out
    assert "£374.46" in out and "PAYZ*GLOBALSHOP" in out
    assert out.count("[CARD]") == 1 and out.count("[PHONE]") == 1 and out.count("[EMAIL]") == 1
