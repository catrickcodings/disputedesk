"""Tests for app/config.py: settings load from env, validate, and keep secrets hidden.

We pass _env_file=None so tests never read your real .env file.
monkeypatch sets/unsets environment variables only for the duration of one test.
"""

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    s = Settings(_env_file=None)
    assert s.openai_api_key.get_secret_value() == "sk-test-123"


def test_defaults(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    s = Settings(_env_file=None)
    assert s.llm_model == "gpt-4o-mini"
    assert s.embedding_model == "text-embedding-3-small"
    assert s.db_path == "data/disputedesk.db"
    assert s.chroma_dir == "data/chroma"
    assert s.max_agent_iters == 5


def test_missing_api_key_fails_fast(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_api_key_is_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    s = Settings(_env_file=None)
    assert "sk-test-123" not in repr(s)
    assert "sk-test-123" not in str(s)


def test_env_var_overrides_default_and_is_converted_to_int(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    monkeypatch.setenv("MAX_AGENT_ITERS", "3")  # env vars are always strings
    s = Settings(_env_file=None)
    assert s.max_agent_iters == 3


def test_agent_iters_cannot_exceed_5(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    monkeypatch.setenv("MAX_AGENT_ITERS", "50")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
