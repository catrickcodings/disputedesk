"""Langfuse tracing that switches itself off when keys are missing (tests, CI, other devs).

Usage:
    @observe(name="classify", as_type="chain")
    def classify(...): ...

Only REDACTED text is ever sent: functions that receive raw complaints use capture_input=False
and log the redacted version explicitly with update_span().
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache, wraps

from app.config import get_settings


@lru_cache
def langfuse_client():
    """The Langfuse client, or None if tracing isn't configured."""
    s = get_settings()
    secret = s.langfuse_secret_key.get_secret_value() if s.langfuse_secret_key else ""
    if not (s.langfuse_public_key and secret):
        return None
    from langfuse import Langfuse

    return Langfuse(public_key=s.langfuse_public_key, secret_key=secret, base_url=s.langfuse_host)


def enabled() -> bool:
    return langfuse_client() is not None


def observe(name: str | None = None, as_type: str | None = None,
            capture_input: bool = True, capture_output: bool = True):
    """Like langfuse.observe, but decides at CALL time, so importing never needs settings."""

    def deco(fn):
        traced = None

        @wraps(fn)
        def wrapper(*args, **kwargs):
            nonlocal traced
            if not enabled():
                return fn(*args, **kwargs)
            if traced is None:
                from langfuse import observe as lf_observe

                traced = lf_observe(name=name or fn.__name__, as_type=as_type,
                                    capture_input=capture_input,
                                    capture_output=capture_output)(fn)
            return traced(*args, **kwargs)

        return wrapper

    return deco


def update_span(**kwargs) -> None:
    if enabled():
        langfuse_client().update_current_span(**kwargs)


@contextmanager
def trace_attributes(**kwargs) -> Iterator[None]:
    """Attach trace-level info (name, tags, metadata) to everything inside the block."""
    if not enabled():
        yield
        return
    from langfuse import propagate_attributes

    with propagate_attributes(**kwargs):
        yield


def current_trace_url() -> str | None:
    if not enabled():
        return None
    client = langfuse_client()
    trace_id = client.get_current_trace_id()
    return client.get_trace_url(trace_id=trace_id) if trace_id else None


def score_trace(name: str, value: float, comment: str | None = None) -> None:
    if enabled():
        langfuse_client().score_current_trace(name=name, value=value, comment=comment)


def flush() -> None:
    """Short-lived scripts must flush, or the last traces never leave the process."""
    if enabled():
        langfuse_client().flush()


def openai_class():
    """Langfuse's drop-in OpenAI client records every LLM call (tokens, cost, latency)."""
    if enabled():
        from langfuse.openai import OpenAI
    else:
        from openai import OpenAI
    return OpenAI
