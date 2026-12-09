"""Free LLM backend: GitHub Models, called from GitHub Actions with the built-in GITHUB_TOKEN.

The workflow needs `permissions: models: read`. No API key, no billing. The free tier is
rate-limited (a handful of requests per day is fine; this office makes ~6 per article).
"""
from __future__ import annotations

import json
import os
import re
import time

import httpx

ENDPOINT = "https://models.github.ai/inference/chat/completions"
DEFAULT_MODEL = "openai/gpt-4.1"
FALLBACK_MODEL = "openai/gpt-4.1-mini"


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"model did not return JSON: {text[:200]!r}")
    return json.loads(text[start : end + 1])


class GitHubModelsLLM:
    def __init__(self, token: str | None = None, model: str | None = None, client: httpx.Client | None = None):
        self.token = token or os.environ.get("GITHUB_TOKEN", "")
        if not self.token:
            raise SystemExit("GITHUB_TOKEN is not set (it is provided automatically inside GitHub Actions).")
        self.models = [model or os.environ.get("GH_MODEL") or DEFAULT_MODEL, FALLBACK_MODEL]
        self.client = client or httpx.Client(timeout=180)
        self.calls = 0
        self.spent = 0.0  # free tier

    def _chat(self, role: str, system: str, prompt: str, max_tokens: int) -> str:
        last_err: Exception | None = None
        for model in dict.fromkeys(self.models):  # primary, then fallback
            url = ENDPOINT
            for attempt in range(4):
                resp = self.client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {self.token}",
                        "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "max_tokens": max_tokens,
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    },
                )
                self.calls += 1
                if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                    # Re-POST to the new location (a plain redirect follow would turn the POST into a GET).
                    url = str(resp.url.join(resp.headers["location"]))
                    print(f"  GitHub Models endpoint redirected to {url}")
                    continue
                if resp.status_code == 429:
                    wait = int(resp.headers.get("retry-after", "30"))
                    if wait > 120:  # daily quota used up on this model: try the fallback model
                        last_err = RuntimeError(f"{model}: rate limit (retry after {wait}s)")
                        break
                    time.sleep(wait)
                    continue
                if resp.status_code >= 500:
                    time.sleep(5 * (attempt + 1))
                    last_err = RuntimeError(f"{model}: HTTP {resp.status_code}")
                    continue
                if resp.status_code >= 400:
                    last_err = RuntimeError(f"{model}: HTTP {resp.status_code}: {resp.text[:300]}")
                    break
                try:
                    choice = resp.json()["choices"][0]
                except (ValueError, KeyError, IndexError):
                    last_err = RuntimeError(
                        f"{model}: unexpected HTTP {resp.status_code} "
                        f"({resp.headers.get('content-type')}): {resp.text[:300]!r}"
                    )
                    break
                return choice["message"]["content"] or ""
        raise RuntimeError(f"{role}: GitHub Models request failed: {last_err}")

    def json(self, role: str, system: str, prompt: str, schema: dict, effort: str = "medium") -> dict:
        instruction = (
            "\n\nReply with ONLY a JSON object (no prose, no code fence) that matches this JSON Schema:\n"
            + json.dumps(schema)
        )
        raw = self._chat(role, system, prompt + instruction, max_tokens=2000)
        try:
            return _extract_json(raw)
        except (ValueError, json.JSONDecodeError):
            raw = self._chat(role, system, prompt + instruction + "\nYour last reply was not valid JSON. Try again.", 2000)
            return _extract_json(raw)

    def text(self, role: str, system: str, prompt: str, effort: str = "high") -> str:
        return self._chat(role, system, prompt, max_tokens=4000)
