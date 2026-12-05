"""Thin wrapper around the Claude API: one call = one agent turn, with cost tracking and a budget cap."""
from __future__ import annotations

import json
from typing import Any, Protocol

from .config import MODEL, PRICE_CACHE_READ, PRICE_IN, PRICE_OUT


class BudgetExceeded(RuntimeError):
    pass


class LLM(Protocol):
    def json(self, role: str, system: str, prompt: str, schema: dict, effort: str = "medium") -> dict: ...
    def text(self, role: str, system: str, prompt: str, effort: str = "high") -> str: ...


class ClaudeLLM:
    """Real Claude client. Every call is recorded in the ledger and checked against the run budget."""

    def __init__(self, ledger, max_usd: float, client=None):
        import anthropic

        self.client = client or anthropic.Anthropic()
        self.ledger = ledger
        self.max_usd = max_usd
        self.spent = 0.0

    def _call(self, role: str, system: str, prompt: str, effort: str, output_format: dict | None) -> str:
        if self.spent >= self.max_usd:
            raise BudgetExceeded(f"run budget of ${self.max_usd:.2f} reached")
        output_config: dict[str, Any] = {"effort": effort}
        if output_format:
            output_config["format"] = output_format
        with self.client.beta.messages.stream(
            model=MODEL,
            max_tokens=64000,
            thinking={"type": "adaptive"},
            output_config=output_config,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            msg = stream.get_final_message()

        u = msg.usage
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        usd = (u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT + cache_read * PRICE_CACHE_READ) / 1e6
        self.spent += usd
        self.ledger.add_cost(role, u.input_tokens, u.output_tokens, usd)

        if msg.stop_reason == "refusal":
            raise RuntimeError(f"{role}: request declined by the model")
        if msg.stop_reason == "max_tokens":
            raise RuntimeError(f"{role}: output truncated at max_tokens")
        return "".join(b.text for b in msg.content if b.type == "text")

    def json(self, role: str, system: str, prompt: str, schema: dict, effort: str = "medium") -> dict:
        raw = self._call(role, system, prompt, effort, {"type": "json_schema", "schema": schema})
        return json.loads(raw)

    def text(self, role: str, system: str, prompt: str, effort: str = "high") -> str:
        return self._call(role, system, prompt, effort, None)
