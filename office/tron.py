"""TRON helpers: address validation and read-only lookup of incoming USDT (TRC-20) payments.

This module never holds or asks for a private key. Money goes straight from the
buyer to the owner's wallet; we only *read* the public blockchain to see it arrived.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal

import httpx

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
USDT_TRC20_CONTRACT = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"  # official Tether USDT on TRON
USDT_DECIMALS = 6
TRONGRID = "https://api.trongrid.io"


def _b58decode(s: str) -> bytes:
    n = 0
    for ch in s:
        idx = _B58.find(ch)
        if idx < 0:
            raise ValueError(f"invalid base58 character: {ch!r}")
        n = n * 58 + idx
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + raw


def is_valid_tron_address(addr: str) -> bool:
    """True if `addr` is a well-formed TRON mainnet address (base58check, 0x41 prefix)."""
    if not isinstance(addr, str) or len(addr) != 34 or not addr.startswith("T"):
        return False
    try:
        raw = _b58decode(addr)
    except ValueError:
        return False
    if len(raw) != 25 or raw[0] != 0x41:
        return False
    payload, checksum = raw[:21], raw[21:]
    return hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] == checksum


@dataclass(frozen=True)
class IncomingPayment:
    tx_id: str
    sender: str
    amount: Decimal  # in USDT
    timestamp_ms: int


def fetch_incoming_usdt(
    address: str,
    api_key: str | None = None,
    min_timestamp_ms: int = 0,
    client: httpx.Client | None = None,
) -> list[IncomingPayment]:
    """Return confirmed incoming USDT-TRC20 transfers to `address` (read-only TronGrid query)."""
    if not is_valid_tron_address(address):
        raise ValueError(f"not a valid TRON address: {address}")
    headers = {"TRON-PRO-API-KEY": api_key} if api_key else {}
    params: dict = {
        "only_to": "true",
        "only_confirmed": "true",
        "contract_address": USDT_TRC20_CONTRACT,
        "limit": 200,
        "min_timestamp": min_timestamp_ms,
    }
    url = f"{TRONGRID}/v1/accounts/{address}/transactions/trc20"
    own = client is None
    client = client or httpx.Client(timeout=20)
    out: list[IncomingPayment] = []
    try:
        while url:
            resp = client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            body = resp.json()
            for tx in body.get("data", []):
                token = tx.get("token_info", {})
                if token.get("address") != USDT_TRC20_CONTRACT or tx.get("to") != address:
                    continue  # ignore look-alike tokens
                decimals = int(token.get("decimals", USDT_DECIMALS))
                out.append(
                    IncomingPayment(
                        tx_id=tx["transaction_id"],
                        sender=tx.get("from", ""),
                        amount=Decimal(tx["value"]) / (Decimal(10) ** decimals),
                        timestamp_ms=int(tx.get("block_timestamp", 0)),
                    )
                )
            url = body.get("meta", {}).get("links", {}).get("next")
            params = {}  # the "next" link already carries the query
    finally:
        if own:
            client.close()
    return out
