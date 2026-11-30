import shutil
from pathlib import Path

import pytest

from app.schemas import Citation, Classification, DraftReply


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """A private copy of the synthetic DB, so API tests never touch the real one."""
    db = tmp_path / "test.db"
    shutil.copy(Path("data/disputedesk.db"), db)
    monkeypatch.setenv("DB_PATH", str(db))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-used")
    monkeypatch.setenv("APP_API_KEY", "")  # overrides .env: auth off in tests
    return db


@pytest.fixture
def fake_agent(monkeypatch):
    """Replace the real agent (which calls OpenAI) with a canned answer. No network, no cost."""
    from app import agent, main

    def _fake(complaint, verbose=False):
        return agent.AgentResult(
            redacted_text=complaint.text,
            classification=Classification(
                category="duplicate_charge", urgency="medium", is_vulnerable=False,
                vulnerability_reason=None, amount_gbp=46.82, merchant="FitZone"),
            draft=DraftReply(
                reply_text="We can see two payments of £46.82 and will raise a chargeback.",
                citations=[Citation(source_type="policy",
                                    source_id="dispute_policy.md#duplicate-charges"),
                           Citation(source_type="transaction", source_id="T00463")],
                should_escalate=False, escalation_reasons=[]),
            steps=[{"iteration": 1, "tool": "get_transactions", "args": {}, "result": []}],
            iterations=2,
        )

    monkeypatch.setattr(main, "run_agent", _fake)
    return _fake
