"""Price history kept in data/prices.json (committed back to the repo after each run).

Layout:
{
  "<game name>": {
    "<store>": {"price": 199.0, "url": "...", "title": "...", "seen": "2026-12-16T21:00:00Z",
                "history": [["2026-12-16", 199.0], ...]}   # one entry per day (lowest that day)
  }
}
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "prices.json"
HISTORY_DAYS = 400


def load_games() -> list[dict]:
    return yaml.safe_load((ROOT / "games.yaml").read_text())["games"]


def load() -> dict:
    return json.loads(DATA.read_text()) if DATA.exists() else {}


def save(state: dict) -> None:
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(state, indent=1, ensure_ascii=False, sort_keys=True))


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record(entry: dict, price: float, url: str, title: str) -> None:
    today = now_iso()[:10]
    entry.update(price=price, url=url, title=title, seen=now_iso())
    hist = entry.setdefault("history", [])
    if hist and hist[-1][0] == today:
        hist[-1][1] = min(hist[-1][1], price)
    else:
        hist.append([today, price])
    del hist[:-HISTORY_DAYS]


def lowest_ever(game_state: dict) -> float | None:
    prices = [p for s in game_state.values() for _, p in s.get("history", [])]
    return min(prices) if prices else None


def best_current(game_state: dict, max_age_hours: float = 36):
    """Cheapest offer seen recently across stores: (store, entry) or (None, None)."""
    cutoff = datetime.now(timezone.utc).timestamp() - max_age_hours * 3600
    best = (None, None)
    for store, e in game_state.items():
        if "price" not in e:
            continue
        seen = datetime.strptime(e["seen"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        if seen.timestamp() < cutoff:
            continue
        if best[1] is None or e["price"] < best[1]["price"]:
            best = (store, e)
    return best
