"""Weekly email: best current price per game, the week's biggest drops, store health.

Run: python -m tracker.weekly [--dry-run]
"""
import argparse
import html
import json
from datetime import datetime, timedelta, timezone

from . import notify, state


def price_on_or_before(game_state: dict, day: str):
    """Cheapest price across stores on the latest recorded day <= `day`."""
    best = None
    for e in game_state.values():
        older = [p for d, p in e.get("history", []) if d <= day]
        if older and (best is None or older[-1] < best):
            best = older[-1]
    return best


def is_intl(store: str) -> bool:
    """Stores whose price excludes shipping to Saudi Arabia."""
    return "shipping extra" in store or "AliExpress" in store


def build():
    games = state.load_games()
    data = state.load()
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
    rows = []
    for g in games:
        gs = data.get(g["name"], {})
        local = {k: v for k, v in gs.items() if not is_intl(k)}
        intl = {k: v for k, v in gs.items() if is_intl(k)}
        store, e = state.best_current(local, max_age_hours=7 * 24)
        istore, ie = state.best_current(intl, max_age_hours=7 * 24)
        if not e and not ie:
            rows.append(dict(game=g, store=None))
            continue
        if not e:  # only found abroad
            store, e, istore, ie = istore, ie, None, None
        gs = local if not is_intl(store) else intl
        before = price_on_or_before(gs, week_ago)
        low = state.lowest_ever(gs)
        change = (e["price"] - before) if before else None
        rows.append(dict(game=g, store=store, e=e, before=before, low=low, change=change,
                         istore=istore, ie=ie))

    priced = [r for r in rows if r["store"]]
    drops = sorted([r for r in priced if r["change"] and r["change"] < 0], key=lambda r: r["change"])
    missing = [r["game"]["name"] for r in rows if not r["store"]]
    return priced, drops, missing


def render(priced, drops, missing):
    def money(p):
        return f"{p:,.0f}"

    def plat(g):
        return "Switch 2" if g.get("platform") == "switch2" else "Switch"

    text = ["Weekly Switch physical game prices (SAR)", ""]
    h = ["<h2>Weekly Switch physical game prices</h2>",
         "<p>Cheapest boxed copy found this week, prices in SAR.</p>"]

    data = state.load()
    prio = [g for g in state.load_games() if g.get("priority")]
    if prio:
        text.append("Your priority games:")
        h.append("<h3>⭐ Your priority games</h3><ul>")
        for g in prio:
            gs = data.get(g["name"], {})
            offers = sorted((e["price"], s, e["url"]) for s, e in gs.items() if "price" in e)
            low = state.lowest_ever(gs)
            if not offers:
                text.append(f"- {g['name']} ({plat(g)}): not found in any store yet")
                h.append(f"<li><b>{html.escape(g['name'])}</b> ({plat(g)}): not found in any store yet</li>")
                continue
            parts = ", ".join(f"{s} {money(p)}" for p, s, _ in offers)
            text.append(f"- {g['name']} ({plat(g)}): {parts} (lowest ever {money(low)})")
            links = ", ".join(f"<a href='{html.escape(u)}'>{html.escape(s)}</a> <b>{money(p)}</b>" for p, s, u in offers)
            h.append(f"<li><b>{html.escape(g['name'])}</b> ({plat(g)}): {links} "
                     f"<small>(lowest ever {money(low)})</small></li>")
        h.append("</ul>")
        text.append("")

    if drops:
        text.append("Biggest drops this week:")
        h.append("<h3>📉 Biggest drops this week</h3><ul>")
        for r in drops[:10]:
            g, e = r["game"], r["e"]
            text.append(f"- {g['name']}: {money(r['before'])} -> {money(e['price'])} at {r['store']} {e['url']}")
            h.append(f"<li><b>{html.escape(g['name'])}</b> ({plat(g)}): "
                     f"<s>{money(r['before'])}</s> → <b>{money(e['price'])}</b> at "
                     f"<a href='{html.escape(e['url'])}'>{html.escape(r['store'])}</a></li>")
        h.append("</ul>")
    else:
        text.append("No price drops this week.")
        h.append("<p>No price drops this week.</p>")

    h.append("<h3>All tracked games</h3><table cellpadding='6' style='border-collapse:collapse;font-family:sans-serif;font-size:14px'>"
             "<tr style='background:#e60012;color:#fff'><th align='left'>Game</th><th>Score</th>"
             "<th>Best price</th><th>Store</th><th>Lowest ever</th><th>7-day change</th>"
             "<th>Abroad<br><small>Amazon.com / AliExpress</small></th></tr>")
    text += ["", "All tracked games:"]
    for i, r in enumerate(sorted(priced, key=lambda r: -r["game"].get("score", 0))):
        g, e = r["game"], r["e"]
        ch = r["change"]
        ch_txt = "" if not ch else (f"▼ {money(-ch)}" if ch < 0 else f"▲ {money(ch)}")
        color = "#1a7f37" if ch and ch < 0 else ("#cf222e" if ch and ch > 0 else "#555")
        bg = "#f6f8fa" if i % 2 else "#fff"
        h.append(f"<tr style='background:{bg}'><td>{html.escape(g['name'])} <small>({plat(g)})</small></td>"
                 f"<td align='center'>{g.get('score', '')}</td>"
                 f"<td align='right'><b>{money(e['price'])}</b></td>"
                 f"<td><a href='{html.escape(e['url'])}'>{html.escape(r['store'])}</a></td>"
                 f"<td align='right'>{money(r['low'])}</td>"
                 f"<td align='right' style='color:{color}'>{ch_txt}</td>"
                 + (f"<td align='right'><a href='{html.escape(r['ie']['url'])}'>{money(r['ie']['price'])}</a></td>"
                    if r.get("ie") else "<td></td>") + "</tr>")
        abroad = f" | {r['istore']} {money(r['ie']['price'])}" if r.get("ie") else ""
        text.append(f"- {g['name']} ({plat(g)}): {money(e['price'])} at {r['store']} (lowest {money(r['low'])}) {ch_txt}{abroad}")
    h.append("</table>")

    if missing:
        h.append("<p style='color:#777'>No boxed copy found this week: " + html.escape(", ".join(missing)) + "</p>")
        text += ["", "No boxed copy found: " + ", ".join(missing)]

    try:
        run = json.loads((state.ROOT / "data" / "last_run.json").read_text())
        broken = [n for n, s in run["stores"].items() if s["searched"] == 0]
        if broken:
            h.append("<p style='color:#cf222e'>⚠️ These stores could not be checked on the last run: "
                     + html.escape(", ".join(broken)) + "</p>")
            text.append("Stores not reachable on last run: " + ", ".join(broken))
    except (OSError, ValueError, KeyError):
        pass
    return "\n".join(text), "\n".join(h)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    priced, drops, missing = build()
    text, body = render(priced, drops, missing)
    subject = f"🎮 Switch prices this week: {len(drops)} drop{'s' if len(drops) != 1 else ''}"
    if a.dry_run:
        print(subject, "\n", text)
    else:
        notify.email(subject, f"<html><body>{body}</body></html>", text)
