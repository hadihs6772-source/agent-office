"""Settings loaded from environment variables (and an optional .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .tron import is_valid_tron_address

ROOT = Path(__file__).resolve().parent.parent

MODEL = "claude-opus-5-5"
# USD per million tokens for claude-opus-5-5 (input, output, cache read)
PRICE_IN, PRICE_OUT, PRICE_CACHE_READ = 4.00, 20.00, 0.20


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Settings:
    owner_address: str
    trongrid_api_key: str | None
    max_usd_per_run: float
    data_dir: Path
    output_dir: Path

    @classmethod
    def load(cls) -> "Settings":
        _load_dotenv(ROOT / ".env")
        addr = os.environ.get("OWNER_TRON_ADDRESS", "").strip()
        if not is_valid_tron_address(addr):
            raise SystemExit(
                "OWNER_TRON_ADDRESS is missing or invalid. Put your public TRON address in .env."
            )
        return cls(
            owner_address=addr,
            trongrid_api_key=os.environ.get("TRONGRID_API_KEY") or None,
            max_usd_per_run=float(os.environ.get("MAX_USD_PER_RUN", "3.00")),
            data_dir=ROOT / "data",
            output_dir=ROOT / "output",
        )
