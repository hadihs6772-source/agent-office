from decimal import Decimal

import httpx
import pytest

from office import pipeline
from office.ledger import Ledger
from office.tron import USDT_TRC20_CONTRACT, fetch_incoming_usdt, is_valid_tron_address

OWNER = "TMxZ5D1fm6R7ET6asthWXb7QoRQWXWpcnq"


def test_tron_address_validation():
    assert is_valid_tron_address(OWNER)
    assert is_valid_tron_address(USDT_TRC20_CONTRACT)
    assert not is_valid_tron_address(OWNER[:-1] + "r")  # bad checksum
    assert not is_valid_tron_address("0x" + "a" * 40)  # ethereum style
    assert not is_valid_tron_address("")


class FakeLLM:
    def __init__(self, scores):
        self.scores = list(scores)
        self.calls = []

    def json(self, role, system, prompt, schema, effort="medium"):
        self.calls.append(role)
        if role == "researcher":
            return {"ideas": [{"title": "Freelance Invoice Kit", "audience": "freelancers", "problem": "late payments",
                               "format": "template_pack", "why_people_pay": "saves time", "price_usdt": 12}]}
        if role == "manager":
            return {"index": 0, "reason": "clear demand", "outline": ["Intro", "Templates"]}
        if role == "reviewer":
            return {"score": self.scores.pop(0), "issues": [], "feedback": "tighten section 2",
                    "listing_title": "Freelance Invoice Kit", "listing_description": "Templates that work."}
        raise AssertionError(role)

    def text(self, role, system, prompt, effort="high"):
        self.calls.append(role)
        return "# Freelance Invoice Kit\n\nContent."


def test_shift_with_revision_saves_product(tmp_path):
    ledger = Ledger(":memory:")
    llm = FakeLLM([60, 85])
    pid = pipeline.run_shift(llm, ledger, tmp_path, OWNER, "freelancers", log=lambda *_: None)
    assert pid == 1
    assert llm.calls.count("writer") == 2
    row = ledger.product(pid)
    assert row["status"] == "pending_approval"
    assert row["pay_amount"] == "12.001"
    listing = (tmp_path / "products" / row["slug"] / "listing.md").read_text()
    assert OWNER in listing and "12.001 USDT" in listing


def test_shift_rejects_low_quality(tmp_path):
    ledger = Ledger(":memory:")
    assert pipeline.run_shift(FakeLLM([50, 55, 60]), ledger, tmp_path, OWNER, "x", log=lambda *_: None) is None
    assert ledger.products() == []


def test_payment_matching_only_for_approved_products():
    ledger = Ledger(":memory:")
    pid = ledger.add_product("kit", "Kit", Decimal(12), 90, "/tmp/kit")
    assert ledger.record_payment("tx1", "Tsender", Decimal("12.001"), 1) == (True, None)  # not approved yet
    ledger.set_status(pid, "approved")
    is_new, prod = ledger.record_payment("tx2", "Tsender", Decimal("12.001"), 2)
    assert is_new and prod["id"] == pid
    assert ledger.record_payment("tx2", "Tsender", Decimal("12.001"), 2) == (False, None)  # duplicate
    assert ledger.total_revenue() == Decimal("24.002")
    ledger.mark_delivered("tx2")


def test_fetch_incoming_usdt_filters_fake_tokens():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/v1/accounts/{OWNER}/transactions/trc20"
        return httpx.Response(200, json={"data": [
            {"transaction_id": "a", "from": "Tbuyer", "to": OWNER, "value": "12001000", "block_timestamp": 5,
             "token_info": {"address": USDT_TRC20_CONTRACT, "decimals": 6}},
            {"transaction_id": "fake", "from": "Tscam", "to": OWNER, "value": "999000000", "block_timestamp": 6,
             "token_info": {"address": "TFakeTokenAddress", "decimals": 6}},
        ], "meta": {}})

    pays = fetch_incoming_usdt(OWNER, client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert [(p.tx_id, p.amount) for p in pays] == [("a", Decimal("12.001"))]


def test_fetch_rejects_bad_address():
    with pytest.raises(ValueError):
        fetch_incoming_usdt("not-an-address")
