"""Shared pieces for store adapters."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests

USD_TO_SAR = 3.75  # the riyal is pegged to the dollar
AED_TO_SAR = 1.021

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}


@dataclass
class Offer:
    store: str
    title: str
    price_sar: float
    url: str
    in_stock: bool = True


class Store:
    """A store knows how to search for a game and return candidate offers."""

    name = "store"
    delay = 2.0  # seconds between requests, to be polite

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._last = 0.0

    def get(self, url: str, **kw) -> requests.Response:
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()
        resp = self.session.get(url, timeout=30, **kw)
        resp.raise_for_status()
        return resp

    def query_for(self, game: dict) -> str:
        if game.get("query"):
            return game["query"]
        suffix = "Nintendo Switch 2" if game.get("platform") == "switch2" else "Nintendo Switch"
        name = re.sub(r"nintendo switch 2 edition", "", game["name"], flags=re.I)
        return f"{name.strip()} {suffix}"

    def q(self, game: dict) -> str:
        return quote_plus(self.query_for(game))

    def search(self, game: dict) -> list[Offer]:
        raise NotImplementedError


def parse_price(text) -> float | None:
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return float(text)
    text = str(text).replace(",", "").replace("\u066b", ".")
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group()) if m else None


def json_ld_products(html: str) -> list[dict]:
    """Return every schema.org Product found in JSON-LD blocks of a page."""
    out = []
    for block in re.findall(
        r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, flags=re.S | re.I
    ):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                types = item.get("@type")
                types = types if isinstance(types, list) else [types]
                if "Product" in types:
                    out.append(item)
                for key in ("@graph", "itemListElement", "item"):
                    if key in item:
                        stack.append(item[key])
    return out
