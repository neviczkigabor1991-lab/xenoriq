"""Minimal Telegram bot launcher. Set BOT_TOKEN and MINI_APP_URL before running."""
import os, time, requests

TOKEN = os.getenv("BOT_TOKEN")
MINI_APP_URL = os.getenv("MINI_APP_URL")
if not TOKEN or not MINI_APP_URL:
    raise SystemExit("Set BOT_TOKEN and MINI_APP_URL environment variables first.")
API = f"https://api.telegram.org/bot{TOKEN}"

def call(method, payload=None):
    r = requests.post(f"{API}/{method}", json=payload or {}, timeout=40)
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(data)
    return data["result"]

offset = 0
print("XENORIQ bot is running. Press Ctrl+C to stop.")
while True:
    try:
        updates = call("getUpdates", {"offset": offset, "timeout": 30})
        for update in updates:
            offset = update["update_id"] + 1
            msg = update.get("message", {})
            chat_id = msg.get("chat", {}).get("id")
            if not chat_id:
                continue
            text = (msg.get("text") or "").strip()
            if text.startswith("/start"):
                call("sendMessage", {
                    "chat_id": chat_id,
                    "text": "Welcome to XENORIQ — Mine. Upgrade. Rise. Tap below to open your mining base.",
                    "reply_markup": {"inline_keyboard": [[{
                        "text": "🚀 Open XENORIQ",
                        "web_app": {"url": MINI_APP_URL}
                    }]]}
                })
            else:
                call("sendMessage", {"chat_id": chat_id, "text": "Send /start to open XENORIQ."})
    except KeyboardInterrupt:
        break
    except Exception as e:
        print("Bot polling error:", e)
        time.sleep(3)
