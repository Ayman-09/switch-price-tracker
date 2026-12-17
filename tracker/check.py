"""Check every store for every game, save prices and send Telegram alerts on drops.

Run: python -m tracker.check            (all stores)
     python -m tracker.check --dry-run  (print alerts instead of sending, don't save)
     python -m tracker.check --store Noon --game "Hades"   (debug one pair)
"""
import argparse
import html
import json
import os
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import notify, state
from .matching import matches
from .stores import all_stores

DROP_PCT = float(os.environ.get("ALERT_DROP_PCT") or "10")
MIN_PRICE = 40
PRIORITY_DROP_PCT = float(os.environ.get("PRIORITY_DROP_PCT") or "1")


def fmt(p: float) -> str:
    return f"{p:,.0f} SAR" if p == int(p) else f"{p:,.2f} SAR"


def run(dry_run=False, only_store=None, only_game=None, priority_only=False):
    games = [g for g in state.load_games() if not only_game or only_game.lower() in g["name"].lower()]
    if priority_only:
        games = [g for g in games if g.get("priority")]
    stores = [s for s in all_stores() if not only_store or only_store.lower() in s.name.lower()]
    data = state.load()
    alerts, health = [], {}

    def run_store(store):
        """Search one store for every game. Stores run in parallel; each has its own session."""
        ok = found = fails_in_row = 0
        errors, results = [], []
        for game in games:
            try:
                offers = store.search(game)
                ok += 1
                fails_in_row = 0
            except Exception as exc:  # one store failing must not stop the run
                errors.append(f"{game['name']}: {type(exc).__name__}: {exc}"[:200])
                fails_in_row += 1
                if fails_in_row >= 5:
                    errors.append("stopped after 5 failures in a row")
                    break
                continue
            # a boxed Switch game never costs under MIN_PRICE SAR; cheaper hits are cards/stickers
            good = [o for o in offers if o.in_stock and o.price_sar >= MIN_PRICE and matches(game, o.title)]
            if only_store or only_game:
                for o in offers:
                    print(("  MATCH " if o in good else "  skip  ") + f"{o.price_sar:>8} {o.title[:90]}")
            if good:
                found += 1
                results.append((game, min(good, key=lambda o: o.price_sar)))
        print(f"{store.name}: searched {ok}, found {found}, errors {len(errors)}", flush=True)
        return store, results, {"searched": ok, "found": found, "errors": errors[:5]}

    with ThreadPoolExecutor(max_workers=len(stores) or 1) as pool:
        outcomes = list(pool.map(run_store, stores))

    for store, results, h in outcomes:
        health[store.name] = h
        for game, best in results:
            gstate = data.setdefault(game["name"], {})
            entry = gstate.setdefault(store.name, {})
            prev = entry.get("price")
            low = state.lowest_ever(gstate)
            state.record(entry, best.price_sar, best.url, best.title)

            reason = None
            if low is not None and best.price_sar < low:
                reason = f"new lowest price (was {fmt(low)})"
            elif prev and best.price_sar <= prev * (1 - (PRIORITY_DROP_PCT if game.get("priority") else DROP_PCT) / 100):
                reason = f"down {100 * (prev - best.price_sar) / prev:.0f}% from {fmt(prev)}"
            elif game.get("priority") and prev is None:
                reason = "now found at this store"
            if reason:
                alerts.append(
                    f"{'⭐' if game.get('priority') else '🎮'} <b>{html.escape(game['name'])}</b>"
                    f"{' (Switch 2)' if game.get('platform') == 'switch2' else ''}\n"
                    f"💰 {fmt(best.price_sar)} at {html.escape(store.name)}: {reason}\n"
                    f"<a href=\"{html.escape(best.url)}\">Open in store</a>"
                )

    if alerts:
        text = "📉 <b>Switch price drops</b>\n\n" + "\n\n".join(alerts)
        print(text) if dry_run else notify.telegram(text)
    if not dry_run and not (only_store or only_game):  # priority-only runs still save
        state.save(data)
        (state.ROOT / "data" / "last_run.json").write_text(
            json.dumps({"time": state.now_iso(), "stores": health}, indent=1))
    return alerts, health


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--store")
    ap.add_argument("--game")
    ap.add_argument("--priority-only", action="store_true")
    a = ap.parse_args()
    try:
        run(a.dry_run, a.store, a.game, a.priority_only)
    except Exception:
        traceback.print_exc()
        raise
