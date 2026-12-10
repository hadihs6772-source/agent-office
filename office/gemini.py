"""Free LLM backend: Google Gemini API (free tier key from Google AI Studio, stored as GEMINI_API_KEY).

The model is picked automatically from the models the key can use (a current "flash" model),
unless GEMINI_MODEL is set, so model renames do not break the office.
"""
from __future__ import annotations

import json
import os
import re
import time

import httpx

BASE = "https://generativelanguage.googleapis.com/v1beta"


def pick_model(names: list[str]) -> str:
    """Prefer the newest stable 'flash' text model; avoid preview/experimental/lite/tts/image variants."""
    def ok(n: str) -> bool:
        n = n.lower()
        return "flash" in n and not any(x in n for x in ("lite", "tts", "image", "live", "audio", "embedding", "thinking"))

    def version(n: str) -> tuple:
        m = re.search(r"gemini-(\d+)(?:\.(\d+))?", n)
        return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)

    cands = [n for n in names if ok(n)] or [n for n in names if "gemini" in n.lower()]
    if not cands:
        raise RuntimeError(f"no usable Gemini model among: {names[:20]}")
    stable = [n for n in cands if not any(x in n.lower() for x in ("preview", "exp"))]
    pool = stable or cands
    return max(pool, key=lambda n: (version(n), "latest" not in n, -len(n)))


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"model did not return JSON: {text[:200]!r}")
    return json.loads(text[start : end + 1])


class GeminiLLM:
    def __init__(self, api_key: str | None = None, model: str | None = None, client: httpx.Client | None = None):
        self.key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.key:
            raise SystemExit("GEMINI_API_KEY is not set.")
        self.client = client or httpx.Client(timeout=300)
        self.available: list[str] = []
        self.model = model or os.environ.get("GEMINI_MODEL") or self._auto_model()
        self.calls = 0
        self.spent = 0.0  # free tier

    def _auto_model(self) -> str:
        names: list[str] = []
        params: dict = {"pageSize": 1000}
        while True:
            r = self.client.get(f"{BASE}/models", params=params, headers={"x-goog-api-key": self.key})
            if r.status_code >= 400:
                raise RuntimeError(f"Gemini: cannot list models (HTTP {r.status_code}): {r.text[:300]}")
            body = r.json()
            for m in body.get("models", []):
                if "generateContent" in m.get("supportedGenerationMethods", []):
                    names.append(m["name"].removeprefix("models/"))
            if not body.get("nextPageToken"):
                break
            params = {"pageSize": 1000, "pageToken": body["nextPageToken"]}
        self.available = names
        return pick_model(names)

    def _fallback_model(self) -> str | None:
        """Next model to try when the current one keeps failing: other stable flash models first, then lite ones."""
        tried = getattr(self, "_tried", set()) | {self.model}
        self._tried = tried
        rest = [n for n in self.available if n not in tried]
        flash = [n for n in rest if "flash" in n.lower() and not any(
            x in n.lower() for x in ("tts", "image", "live", "audio", "embedding"))]
        normal = [n for n in flash if "lite" not in n.lower()]
        for pool in (normal, flash):
            try:
                return pick_model(pool) if pool else None
            except RuntimeError:
                continue
        return None

    def _generate(self, role: str, system: str, prompt: str, json_mode: bool) -> str:
        body: dict = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 16384, "temperature": 0.7},
        }
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        err = ""
        fails_on_model = 0
        for attempt in range(12):  # free tier gets "high demand" spikes: be patient (up to ~15 min)
            if fails_on_model >= 3:  # this model failed 3 times in a row: try the next one
                alt = self._fallback_model()
                if alt:
                    print(f"  Gemini: switching from {self.model} to {alt} ({err[:60]})")
                    self.model = alt
                fails_on_model = 0
            try:
                r = self.client.post(
                    f"{BASE}/models/{self.model}:generateContent",
                    headers={"x-goog-api-key": self.key, "Content-Type": "application/json"},
                    json=body,
                    timeout=httpx.Timeout(240, connect=20),
                )
            except (httpx.TimeoutException, httpx.TransportError) as e:
                err = type(e).__name__
                fails_on_model += 1
                print(f"  Gemini {role}: {err}, retrying...")
                time.sleep(min(20 * (attempt + 1), 90))
                continue
            self.calls += 1
            if r.status_code in (429, 500, 502, 503, 504):
                err = f"HTTP {r.status_code}: {r.text[:200]}"
                fails_on_model += 1
                print(f"  Gemini {role}: HTTP {r.status_code}, retrying...")
                time.sleep(min(20 * (attempt + 1), 90))  # free tier: a few requests per minute
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"{role}: Gemini HTTP {r.status_code}: {r.text[:300]}")
            data = r.json()
            cands = data.get("candidates") or []
            if not cands:
                raise RuntimeError(f"{role}: Gemini returned no answer: {str(data.get('promptFeedback'))[:200]}")
            text = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []) if not p.get("thought"))
            if cands[0].get("finishReason") not in (None, "STOP"):
                raise RuntimeError(f"{role}: Gemini stopped early ({cands[0].get('finishReason')})")
            return text
        raise RuntimeError(f"{role}: Gemini kept failing: {err}")

    def json(self, role: str, system: str, prompt: str, schema: dict, effort: str = "medium") -> dict:
        instruction = "\n\nReply with ONLY a JSON object matching this JSON Schema:\n" + json.dumps(schema)
        raw = self._generate(role, system, prompt + instruction, json_mode=True)
        try:
            return _extract_json(raw)
        except (ValueError, json.JSONDecodeError):
            return _extract_json(self._generate(role, system, prompt + instruction + "\nReturn valid JSON only.", True))

    def text(self, role: str, system: str, prompt: str, effort: str = "high") -> str:
        return self._generate(role, system, prompt, json_mode=False)
