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
            assert "how to back up iphone to computer" in prompt  # real queries reach the editor
            return {"target_keyword": "how to back up your phone", "search_intent": "save photos safely",
                    "title": "How to Back Up Your Phone", "seo_title": "How to Back Up Your Phone (Step by Step)",
                    "slug": "back-up-your-phone", "summary": "A simple routine.", "outline": ["Why", "How"],
                    "faq": ["How often?"]}
        if role == "marketer":
            return {"meta_description": "Back up your phone in 10 minutes.", "keywords": ["backup", "phone"],
                    "share_text": "A simple phone backup routine.", "hashtags": ["#backup"]}
        return {"score": self.scores.pop(0), "feedback": "fix step 2"}

    def text(self, role, system, prompt, effort="high"):
        return "## Why\n\nBecause.\n\n## How\n\n1. Step one"


def test_publish_and_build(tmp_path, monkeypatch):
    import office.publisher as pub

    monkeypatch.setattr(pub, "autocomplete", lambda category, log=print: ["how to back up iphone to computer"])
    posts = tmp_path / "posts"
    path = publish_article(FakeLLM([60, 90]), posts, dt.date(2026, 12, 5), log=lambda *_: None)
    assert path.name == "2026-12-05-back-up-your-phone.md"
    assert load_posts(posts)[0]["title"] == "How to Back Up Your Phone"
    assert publish_article(FakeLLM([10, 20]), tmp_path / "p2", log=lambda *_: None) is None

    deposits = tmp_path / "deposits.json"
    deposits.write_text(json.dumps([{"tx_id": "abc123def456", "sender": "Tx", "amount": "5", "token": "USDT", "timestamp_ms": 1}]))
    out = tmp_path / "site"
    site.build_site(posts, deposits, out, OWNER)
    index = (out / "index.html").read_text()
    assert OWNER in index and "How to Back Up Your Phone" in index and "<svg" in index
    assert "5.00" in (out / "support.html").read_text()
    art = (out / "articles" / "2026-12-05-back-up-your-phone.html").read_text()
    assert "Back up your phone in 10 minutes." in art and "twitter.com/intent/tweet" in art and '"@type": "Article"' in art
    assert "<title>How to Back Up Your Phone (Step by Step)</title>" in art
    assert '"BreadcrumbList"' in art and 'og/2026-12-05-back-up-your-phone.png' in art
    assert (out / "og" / "2026-12-05-back-up-your-phone.png").stat().st_size > 1000
    sitemap = (out / "sitemap.xml").read_text()
    assert "back-up-your-phone.html" in sitemap and "categories/" in sitemap and "about.html" in sitemap
    for f in ("about.html", "404.html", "favicon.png", "favicon.svg", "og/default.png"):
        assert (out / f).exists(), f
    cat = next((out / "categories").glob("*.html")).read_text()
    assert "How to Back Up Your Phone" in cat
    assert "Sitemap:" in (out / "robots.txt").read_text() and "<rss" in (out / "feed.xml").read_text()
    assert (out / f"{site.INDEXNOW_KEY}.txt").read_text() == site.INDEXNOW_KEY


def test_refresh_deposits_merges_usdt_and_trx(tmp_path, monkeypatch):
    owner_hex = _b58decode(OWNER)[:21].hex()

    def handler(req):
        if req.url.path.endswith("/trc20"):
            return httpx.Response(200, json={"data": [{"transaction_id": "u1", "from": "Tb", "to": OWNER, "value": "2500000",
                "block_timestamp": 1796774400010, "token_info": {"address": USDT_TRC20_CONTRACT, "decimals": 6}}], "meta": {}})
        return httpx.Response(200, json={"data": [{"txID": "t1", "block_timestamp": 1796774400020, "ret": [{"contractRet": "SUCCESS"}],
            "raw_data": {"contract": [{"type": "TransferContract", "parameter": {"value": {
                "owner_address": owner_hex, "to_address": owner_hex, "amount": 7000000}}}]}}], "meta": {}})

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler)))
    f = tmp_path / "deposits.json"
    deps = site.refresh_deposits(OWNER, f)
    assert [(d["tx_id"], d["token"], d["amount"]) for d in deps] == [("t1", "TRX", "7"), ("u1", "USDT", "2.5")]
    assert len(site.refresh_deposits(OWNER, f)) == 2  # no duplicates
    f.write_text(json.dumps([{"tx_id": "old", "sender": "T", "amount": "100", "token": "USDT", "timestamp_ms": 1},
                             {"tx_id": "dust", "sender": "T", "amount": "0.000002", "token": "TRX",
                              "timestamp_ms": 1796774400999}]))
    assert {d["tx_id"] for d in site.refresh_deposits(OWNER, f)} == {"t1", "u1"}  # pre-launch and dust dropped


def test_github_models_backend_and_indexnow():
    from office import indexnow
    from office.ghmodels import GitHubModelsLLM

    sent = []

    def handler(req):
        sent.append(req)
        if req.url.path == "/inference/chat/completions":
            return httpx.Response(200, text="OK\r\n", headers={"content-type": "text/plain"})
        if req.url.path == "/inference/v1/chat/completions":
            return httpx.Response(307, headers={"location": "/v2/chat"})
        if req.url.host == "models.github.ai":
            assert req.method == "POST" and req.url.path == "/v2/chat"
            body = json.loads(req.content)
            content = '```json\n{"score": 88, "feedback": "ok"}\n```' if "JSON" in body["messages"][1]["content"] else "Hello"
            return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})
        return httpx.Response(202)

    c = httpx.Client(transport=httpx.MockTransport(handler))
    llm = GitHubModelsLLM(token="t", client=c)
    assert llm.text("writer", "s", "p") == "Hello"
    assert llm.json("reviewer", "s", "p", {"type": "object"}) == {"score": 88, "feedback": "ok"}
    assert sent[0].headers["authorization"] == "Bearer t"
    assert indexnow.submit([site.SITE_URL], client=c) == 202
    assert json.loads(sent[-1].content)["host"] == "hadihs6772-source.github.io"


def test_gemini_backend_picks_model_and_parses():
    from office.gemini import GeminiLLM, pick_model

    assert pick_model(["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.0-flash-preview",
                       "gemini-2.5-pro"]) == "gemini-2.5-flash"
    calls = []

    def handler(req):
        calls.append(req)
        assert req.headers["x-goog-api-key"] == "k"
        if req.method == "GET":
            return httpx.Response(200, json={"models": [
                {"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]}]})
        assert req.url.path == "/v1beta/models/gemini-2.5-flash:generateContent"
        body = json.loads(req.content)
        text = '{"score": 91, "feedback": "good"}' if "responseMimeType" in body["generationConfig"] else "Article"
        return httpx.Response(200, json={"candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"text": "thinking...", "thought": True}, {"text": text}]}}]})

    llm = GeminiLLM(api_key="k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert llm.model == "gemini-2.5-flash"
    assert llm.text("writer", "s", "p") == "Article"
    assert llm.json("reviewer", "s", "p", {"type": "object"}) == {"score": 91, "feedback": "good"}


def test_autocomplete_collects_long_tail_queries():
    from office.seo import autocomplete

    def handler(req):
        q = req.url.params.get("q") or req.url.params.get("query")
        if q.endswith("for beginners"):
            return httpx.Response(503)  # a failing lookup must not break research
        return httpx.Response(200, json=[q, [q + " on iphone", q, "short"]])

    c = httpx.Client(transport=httpx.MockTransport(handler))
    out = autocomplete("everyday software and computer tips", client=c, log=lambda *_: None)
    assert "how to back up on iphone" in out and "short" not in out
    assert len(out) == len(set(out))


def test_gemini_retries_after_timeout(monkeypatch):
    import office.gemini as gem

    monkeypatch.setattr(gem.time, "sleep", lambda s: None)
    n = {"post": 0}

    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json={"models": [
                {"name": "models/gemini-9-flash", "supportedGenerationMethods": ["generateContent"]},
                {"name": "models/gemini-8-flash", "supportedGenerationMethods": ["generateContent"]}]})
        n["post"] += 1
        if "gemini-9-flash" in req.url.path:
            raise httpx.ReadTimeout("slow", request=req)
        return httpx.Response(200, json={"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "ok"}]}}]})

    llm = gem.GeminiLLM(api_key="k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert llm.model == "gemini-9-flash"
    assert llm.text("writer", "s", "p") == "ok"
    assert llm.model == "gemini-8-flash"  # switched after repeated timeouts


def test_publish_once_per_day(tmp_path, monkeypatch):
    import office.publisher as pub

    monkeypatch.setattr(pub, "autocomplete", lambda category, log=print: ["how to back up iphone to computer"])
    posts = tmp_path / "posts"
    assert publish_article(FakeLLM([90]), posts, dt.date(2026, 12, 5), log=lambda *_: None)
    assert publish_article(FakeLLM([90]), posts, dt.date(2026, 12, 5), log=lambda *_: None) is None


def test_karinca_form_is_copied_to_parca(tmp_path):
    from office.site import _karinca_form

    src = tmp_path / "form.html"
    src.write_text("<!DOCTYPE html><title>Karınca</title>", encoding="utf-8")
    (tmp_path / "site").mkdir()
    _karinca_form(tmp_path / "site", src)
    assert (tmp_path / "site" / "parca" / "index.html").read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
