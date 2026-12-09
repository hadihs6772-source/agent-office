"""TRON helpers: address validation and read-only lookup of incoming USDT (TRC-20) payments.

This module never holds or asks for a private key. Money goes straight from the
buyer to the owner's wallet; we only *read* the public blockchain to see it arrived.
"""
from __future__ import annotations

import hashlib
import time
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


def hex_to_base58(hex_addr: str) -> str:
    """Convert a hex TRON address (41...) to its base58check 'T...' form."""
    payload = bytes.fromhex(hex_addr)
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    pad = len(raw) - len(raw.lstrip(b"\x00"))
    return "1" * pad + out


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
    amount: Decimal
    timestamp_ms: int
    token: str = "USDT"


def _get(client: httpx.Client, url: str, params: dict, headers: dict) -> dict:
    """GET with backoff: keyless TronGrid calls from shared CI machines often hit 429."""
    for attempt in range(6):
        resp = client.get(url, params=params, headers=headers)
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(2 ** attempt * 2, 60))
            continue
        resp.raise_for_status()
        return resp.json()
    resp.raise_for_status()
    return resp.json()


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
            body = _get(client, url, params, headers)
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


def fetch_incoming_trx(
    address: str,
    api_key: str | None = None,
    min_timestamp_ms: int = 0,
    client: httpx.Client | None = None,
) -> list[IncomingPayment]:
    """Return confirmed incoming native TRX transfers to `address` (read-only TronGrid query)."""
    if not is_valid_tron_address(address):
        raise ValueError(f"not a valid TRON address: {address}")
    headers = {"TRON-PRO-API-KEY": api_key} if api_key else {}
    params: dict = {"only_to": "true", "only_confirmed": "true", "limit": 200, "min_timestamp": min_timestamp_ms}
    url = f"{TRONGRID}/v1/accounts/{address}/transactions"
    own = client is None
    client = client or httpx.Client(timeout=20)
    out: list[IncomingPayment] = []
    try:
        while url:
            body = _get(client, url, params, headers)
            for tx in body.get("data", []):
                if (tx.get("ret") or [{}])[0].get("contractRet") != "SUCCESS":
                    continue
                for c in tx.get("raw_data", {}).get("contract", []):
                    if c.get("type") != "TransferContract":
                        continue
                    v = c.get("parameter", {}).get("value", {})
                    if hex_to_base58(v.get("to_address", "00")) != address:
                        continue
                    out.append(
                        IncomingPayment(
                            tx_id=tx["txID"],
                            sender=hex_to_base58(v["owner_address"]),
                            amount=Decimal(int(v["amount"])) / Decimal(1_000_000),
                            timestamp_ms=int(tx.get("block_timestamp", 0)),
                            token="TRX",
                        )
                    )
            url = body.get("meta", {}).get("links", {}).get("next")
            params = {}
    finally:
        if own:
            client.close()
    return out
