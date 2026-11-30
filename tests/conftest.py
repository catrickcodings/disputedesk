import shutil
import sqlite3
from pathlib import Path

import pytest

from app.schemas import Citation, Classification, DraftReply


@pytest.fixture(autouse=True)
def no_tracing(monkeypatch):
    """Tests never send traces, even if your .env has Langfuse keys."""
    from app import llm, tracing

    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "")
    tracing.langfuse_client.cache_clear()
    llm.get_client.cache_clear()
    yield
    tracing.langfuse_client.cache_clear()
    llm.get_client.cache_clear()


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """A private copy of the synthetic DB, so API tests never touch the real one."""
    db = tmp_path / "test.db"
    shutil.copy(Path("data/disputedesk.db"), db)
    with sqlite3.connect(db) as conn:  # start with no cases, whatever the real DB contains
        conn.executescript("DROP TABLE IF EXISTS audit_log; DROP TABLE IF EXISTS cases;")
    monkeypatch.setenv("DB_PATH", str(db))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-used")
    monkeypatch.setenv("APP_API_KEY", "")  # overrides .env: auth off in tests
    return db


@pytest.fixture
def fake_agent(monkeypatch):
    """Replace the real agent (which calls OpenAI) with a canned answer. No network, no cost."""
    from app import agent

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

    # triage() looks up run_agent at call time, so patching the module attribute works;
    # redaction and the REAL guardrails still run.
    monkeypatch.setattr(agent, "run_agent", _fake)
    return _fake
