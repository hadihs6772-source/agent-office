import datetime as dt
import json

import httpx

from office import site
from office.publisher import load_posts, publish_article
from office.tron import USDT_TRC20_CONTRACT, _b58decode

OWNER = "TMxZ5D1fm6R7ET6asthWXb7QoRQWXWpcnq"


class FakeLLM:
    def __init__(self, scores):
        self.scores = list(scores)

    def json(self, role, system, prompt, schema, effort="medium"):
        if role == "editor":
            return {"title": "How to Back Up Your Phone", "summary": "A simple routine.", "outline": ["Why", "How"]}
        return {"score": self.scores.pop(0), "feedback": "fix step 2"}

    def text(self, role, system, prompt, effort="high"):
        return "## Why\n\nBecause.\n\n## How\n\n1. Step one"


def test_publish_and_build(tmp_path):
    posts = tmp_path / "posts"
    path = publish_article(FakeLLM([60, 90]), posts, dt.date(2026, 12, 5), log=lambda *_: None)
    assert path.name == "2026-12-05-how-to-back-up-your-phone.md"
    assert load_posts(posts)[0]["title"] == "How to Back Up Your Phone"
    assert publish_article(FakeLLM([10, 20]), tmp_path / "p2", log=lambda *_: None) is None

    deposits = tmp_path / "deposits.json"
    deposits.write_text(json.dumps([{"tx_id": "abc123def456", "sender": "Tx", "amount": "5", "token": "USDT", "timestamp_ms": 1}]))
    out = tmp_path / "site"
    site.build_site(posts, deposits, out, OWNER)
    index = (out / "index.html").read_text()
    assert OWNER in index and "How to Back Up Your Phone" in index and "<svg" in index
    assert "5.00" in (out / "support.html").read_text()
    assert (out / "articles" / "2026-12-05-how-to-back-up-your-phone.html").exists()


def test_refresh_deposits_merges_usdt_and_trx(tmp_path, monkeypatch):
    owner_hex = _b58decode(OWNER)[:21].hex()

    def handler(req):
        if req.url.path.endswith("/trc20"):
            return httpx.Response(200, json={"data": [{"transaction_id": "u1", "from": "Tb", "to": OWNER, "value": "2500000",
                "block_timestamp": 10, "token_info": {"address": USDT_TRC20_CONTRACT, "decimals": 6}}], "meta": {}})
        return httpx.Response(200, json={"data": [{"txID": "t1", "block_timestamp": 20, "ret": [{"contractRet": "SUCCESS"}],
            "raw_data": {"contract": [{"type": "TransferContract", "parameter": {"value": {
                "owner_address": owner_hex, "to_address": owner_hex, "amount": 7000000}}}]}}], "meta": {}})

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler)))
    f = tmp_path / "deposits.json"
    deps = site.refresh_deposits(OWNER, f)
    assert [(d["tx_id"], d["token"], d["amount"]) for d in deps] == [("t1", "TRX", "7"), ("u1", "USDT", "2.5")]
    assert len(site.refresh_deposits(OWNER, f)) == 2  # no duplicates
