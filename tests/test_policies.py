"""Checks that policy docs are well-shaped for RAG (Step 5 chunks them by '## ' heading).

Task 3: pytest tests/test_policies.py -v
"""

import re
from pathlib import Path

import pytest

POLICY_DIR = Path("data/policies")
DISPUTE_POLICY = POLICY_DIR / "dispute_policy.md"
MIN_WORDS, MAX_WORDS = 40, 400


def sections(markdown: str) -> dict[str, str]:
    """Split on '## ' headings -> {heading: body}. (You'll write the real chunker in Step 5.)"""
    parts = re.split(r"^## +(.+)$", markdown, flags=re.MULTILINE)
    # parts = [before_first_h2, heading1, body1, heading2, body2, ...]
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}


def policy_files():
    return sorted(POLICY_DIR.glob("*.md"))


# ---------- the dispute policy (YOU write this one) ----------

def test_dispute_policy_exists():
    assert DISPUTE_POLICY.exists(), f"Create {DISPUTE_POLICY}"


def test_dispute_policy_has_enough_sections():
    secs = sections(DISPUTE_POLICY.read_text())
    assert len(secs) >= 7, f"Only {len(secs)} '## ' sections, need >= 7: {list(secs)}"


def test_dispute_policy_covers_each_case_type():
    text = DISPUTE_POLICY.read_text().lower()
    must_mention = {
        "duplicate": "duplicate charges",
        "refund": "refunds not received",
        "deliver": "goods not delivered / not received",
        "fraud": "fraud / unauthorised payments",
        "pending": "pending transactions",
        "120": "the 120-day chargeback limit",
        "escalat": "when to escalate",
        "vulnerab": "vulnerable customers",
    }
    missing = [why for word, why in must_mention.items() if word not in text]
    assert not missing, f"Policy doesn't cover: {missing}"


# ---------- rules for EVERY policy file (also the ones Claude writes) ----------

@pytest.mark.parametrize("path", policy_files(), ids=lambda p: p.name)
def test_starts_with_h1_title(path):
    first = path.read_text().lstrip().splitlines()[0]
    assert first.startswith("# "), f"{path.name}: first line must be a '# Title'"


@pytest.mark.parametrize("path", policy_files(), ids=lambda p: p.name)
def test_section_sizes_good_for_chunking(path):
    for heading, body in sections(path.read_text()).items():
        n = len(body.split())
        assert MIN_WORDS <= n <= MAX_WORDS, (
            f"{path.name} § '{heading}' has {n} words (want {MIN_WORDS}-{MAX_WORDS})"
        )


@pytest.mark.parametrize("path", policy_files(), ids=lambda p: p.name)
def test_headings_unique_and_no_placeholders(path):
    text = path.read_text()
    heads = list(sections(text))
    assert len(heads) == len(set(heads)), f"{path.name}: duplicate '## ' headings"
    assert "TODO" not in text and "TBD" not in text, f"{path.name}: still has TODO/TBD"
