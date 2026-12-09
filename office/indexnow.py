"""Tell search engines (Bing, Yandex, Seznam, Naver, Yep...) about new pages via the IndexNow protocol.

Google does not use IndexNow; it finds the site through sitemap.xml (and Search Console, if the owner adds it).
"""
from __future__ import annotations

from urllib.parse import urlparse

import httpx

from .site import INDEXNOW_KEY, SITE_URL

ENDPOINT = "https://api.indexnow.org/indexnow"


def submit(urls: list[str], client: httpx.Client | None = None) -> int:
    if not urls:
        return 0
    body = {
        "host": urlparse(SITE_URL).netloc,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{SITE_URL}{INDEXNOW_KEY}.txt",
        "urlList": urls[:10000],
    }
    own = client is None
    client = client or httpx.Client(timeout=30)
    try:
        resp = client.post(ENDPOINT, json=body, headers={"Content-Type": "application/json; charset=utf-8"})
        return resp.status_code
    finally:
        if own:
            client.close()
