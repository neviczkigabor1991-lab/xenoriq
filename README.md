# XENORIQ — Telegram mining game MVP

This is a runnable starter MVP, not a finished money-payout platform.

## Included
- Telegram Mini App frontend (English)
- Telegram `initData` signature validation when `BOT_TOKEN` is configured
- SQLite player accounts
- Passive mining, capped at 8 offline hours
- Collect gold and upgrade mining rate
- Minimal Telegram `/start` bot

## Run locally (demo mode)
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
DEV_MODE=true uvicorn app:app --reload
```

Open http://127.0.0.1:8000. Demo mode creates a demo player. Do not use demo mode in production.

## Connect Telegram
1. Create a bot with **@BotFather** and copy its token.
2. Deploy this app behind HTTPS on a public domain.
3. Copy `.env.example` to `.env` and set `BOT_TOKEN`, `MINI_APP_URL`, and `DEV_MODE=false`.
4. Run the bot process with the same `BOT_TOKEN` and `MINI_APP_URL`.
5. In @BotFather, configure the Mini App / web app domain for your HTTPS domain.
6. Start the bot and send `/start`.

Example:
```bash
export BOT_TOKEN="123:abc"
export MINI_APP_URL="https://your-domain.example"
export DEV_MODE=false
uvicorn app:app --host 0.0.0.0 --port 8000
```
In a second process:
```bash
export BOT_TOKEN="123:abc"
export MINI_APP_URL="https://your-domain.example"
python bot.py
```

## Important before public launch
- Replace SQLite with PostgreSQL for production and add migrations/backups.
- Add rate limiting, monitoring, abuse/fraud controls, privacy policy, terms, support and admin tools.
- Review Telegram policies and applicable Hungarian/EU consumer, tax, privacy and financial rules.
- The current `gold` is an in-game score only. It has **no cash value** and cannot be withdrawn.
- Do not advertise guaranteed earnings. Any real-money reward pool needs a transparent, independently funded budget and legal review.
- Never store a bot token in frontend code or commit `.env`.
