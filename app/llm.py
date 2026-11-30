"""Thin wrapper around the OpenAI client: one place for model choice, temperature and usage tracking."""

import threading
from functools import lru_cache
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

from app import tracing
from app.config import get_settings

T = TypeVar("T", bound=BaseModel)

# gpt-4o-mini prices (USD per 1M tokens). Used for cost reporting in evals.
PRICE_IN, PRICE_OUT = 0.15, 0.60


class Usage:
    """Running token count, so evals can report cost per complaint."""

    prompt_tokens = 0
    completion_tokens = 0
    _lock = threading.Lock()  # evals run complaints in parallel threads

    @classmethod
    def add(cls, usage) -> None:
        if usage:
            with cls._lock:
                cls.prompt_tokens += usage.prompt_tokens
                cls.completion_tokens += usage.completion_tokens

    @classmethod
    def reset(cls) -> None:
        cls.prompt_tokens = cls.completion_tokens = 0

    @classmethod
    def cost_usd(cls) -> float:
        return (cls.prompt_tokens * PRICE_IN + cls.completion_tokens * PRICE_OUT) / 1_000_000


@lru_cache
def get_client() -> OpenAI:
    s = get_settings()
    client_cls = tracing.openai_class()  # Langfuse-wrapped when tracing is on
    return client_cls(api_key=s.openai_api_key.get_secret_value(), timeout=30, max_retries=2)


def parse(system: str, user: str, schema: type[T]) -> T:
    """Call the LLM with structured output: the reply is validated into `schema` or raises."""
    resp = get_client().chat.completions.parse(
        model=get_settings().llm_model,
        temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format=schema,
    )
    Usage.add(resp.usage)
    msg = resp.choices[0].message
    if msg.refusal or msg.parsed is None:
        raise RuntimeError(f"LLM refused or returned nothing: {msg.refusal}")
    return msg.parsed


def chat(messages: list[dict], tools: list[dict] | None = None, schema: type[T] | None = None):
    """One agent step. Returns the assistant message (may contain tool_calls or parsed output)."""
    kwargs = {"model": get_settings().llm_model, "temperature": 0, "messages": messages}
    if tools:
        kwargs["tools"] = tools
    if schema:
        kwargs["response_format"] = schema
        resp = get_client().chat.completions.parse(**kwargs)
    else:
        resp = get_client().chat.completions.create(**kwargs)
    Usage.add(resp.usage)
    return resp.choices[0].message
