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

from . import notify, state
from .matching import matches
from .stores import all_stores

DROP_PCT = float(os.environ.get("ALERT_DROP_PCT", "10"))


def fmt(p: float) -> str:
    return f"{p:,.0f} SAR" if p == int(p) else f"{p:,.2f} SAR"


def run(dry_run=False, only_store=None, only_game=None):
    games = [g for g in state.load_games() if not only_game or only_game.lower() in g["name"].lower()]
    stores = [s for s in all_stores() if not only_store or only_store.lower() in s.name.lower()]
    data = state.load()
    alerts, health = [], {}

    for store in stores:
        ok = found = 0
        errors = []
        for game in games:
            try:
                offers = store.search(game)
                ok += 1
            except Exception as exc:  # one store failing must not stop the run
                errors.append(f"{game['name']}: {type(exc).__name__}: {exc}"[:200])
                if len(errors) >= 3 and ok == 0:
                    errors.append("stopped after 3 failures in a row")
                    break
                continue
            good = [o for o in offers if o.in_stock and matches(game, o.title)]
            if only_store or only_game:
                for o in offers:
                    print(("  MATCH " if o in good else "  skip  ") + f"{o.price_sar:>8} {o.title[:90]}")
            if not good:
                continue
            found += 1
            best = min(good, key=lambda o: o.price_sar)
            gstate = data.setdefault(game["name"], {})
            entry = gstate.setdefault(store.name, {})
            prev = entry.get("price")
            low = state.lowest_ever(gstate)
            state.record(entry, best.price_sar, best.url, best.title)

            reason = None
            if low is not None and best.price_sar < low:
                reason = f"new lowest price (was {fmt(low)})"
            elif prev and best.price_sar <= prev * (1 - DROP_PCT / 100):
                reason = f"down {100 * (prev - best.price_sar) / prev:.0f}% from {fmt(prev)}"
            if reason:
                alerts.append(
                    f"🎮 <b>{html.escape(game['name'])}</b>"
                    f"{' (Switch 2)' if game.get('platform') == 'switch2' else ''}\n"
                    f"💰 {fmt(best.price_sar)} at {html.escape(store.name)}: {reason}\n"
                    f"<a href=\"{html.escape(best.url)}\">Open in store</a>"
                )
        health[store.name] = {"searched": ok, "found": found, "errors": errors[:5]}
        print(f"{store.name}: searched {ok}, found {found}, errors {len(errors)}")

    if alerts:
        text = "📉 <b>Switch price drops</b>\n\n" + "\n\n".join(alerts)
        print(text) if dry_run else notify.telegram(text)
    if not dry_run and not (only_store or only_game):
        state.save(data)
        (state.ROOT / "data" / "last_run.json").write_text(
            json.dumps({"time": state.now_iso(), "stores": health}, indent=1))
    return alerts, health


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--store")
    ap.add_argument("--game")
    a = ap.parse_args()
    try:
        run(a.dry_run, a.store, a.game)
    except Exception:
        traceback.print_exc()
        raise
