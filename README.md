# Switch physical game price tracker 🎮

Tracks prices of top-rated **physical** Nintendo Switch and Switch 2 games at stores that deliver
to Saudi Arabia. Runs free on GitHub Actions.

- **Every 2 hours:** checks your priority games (`priority: true` in games.yaml) and alerts on any price drop.
- **Every 6 hours:** checks every game at every store and sends a **Telegram** message when a price
  drops by 10% or more, or hits a new lowest price.
- **Every Friday, 8 PM Riyadh time:** sends a **weekly email** with the cheapest price per game,
  the week's biggest drops and the lowest price ever seen.
- Price history is saved in `data/prices.json` in this repository.

## Stores

| Store | Notes |
|---|---|
| Amazon.sa | Prices in SAR |
| Amazon.ae | AED converted to SAR; check delivery to KSA on the product page |
| Amazon.com | USD converted to SAR (3.75); shipping and import fees are extra |
| ZGames (zgames.sa) | Prices in SAR |
| AliExpress | SAR price for delivery to KSA. Shows the cheapest variant of a listing, and some sellers sell copies, so check the listing and seller before buying |

Noon, Extra, Jarir, Geekay, Ubuy, Desertcart, Play-Asia and Newegg were tested but block automated
price checks, so they are not included.

Digital codes, DLC, consoles, bundles and accessories are filtered out. Switch 2 games only match
listings that say "Switch 2".

## Games

Edit [`games.yaml`](games.yaml) to add or remove games. Each entry has a name, platform
(`switch` or `switch2`), and optional `keywords` that must appear in a store's product title.

## Setup (once)

In the repository: **Settings → Secrets and variables → Actions → New repository secret**.

| Secret | Value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | From [@BotFather](https://t.me/BotFather): send `/newbot` |
| `TELEGRAM_CHAT_ID` | Send any message to your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id` |
| `SMTP_USER` | Gmail address that sends the email |
| `SMTP_PASSWORD` | A Gmail [app password](https://myaccount.google.com/apppasswords) (needs 2-step verification) |
| `EMAIL_TO` | Where to send the weekly email (can be the same address) |
| `SMTP_HOST` / `SMTP_PORT` | Optional. Default `smtp.gmail.com` / `465` |

Optional variable `ALERT_DROP_PCT` (Settings → Variables) changes the 10% alert threshold.

## Running by hand

**Actions → Track prices → Run workflow**, then choose `check`, `weekly` or `test-telegram`.

Locally:

```bash
pip install -r requirements.txt
python -m tracker.check --dry-run                 # print alerts, don't save
python -m tracker.check --store Amazon.sa --game Hades   # debug one store/game
python -m tracker.weekly --dry-run
```
