import os, json, sqlite3, time, hmac, hashlib
from urllib.parse import parse_qsl
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = os.getenv("DATABASE_PATH", str(BASE / "xenoriq.db"))
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DEV_MODE = os.getenv("DEV_MODE", "true").lower() == "true"
MAX_OFFLINE_SECONDS = 8 * 60 * 60
BASE_RATE = 10.0  # gold per hour
UPGRADE_BASE_COST = 100.0

app = FastAPI(title="XENORIQ API", version="0.1.0")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS players (
            telegram_id TEXT PRIMARY KEY,
            username TEXT NOT NULL DEFAULT 'Miner',
            gold REAL NOT NULL DEFAULT 0,
            level INTEGER NOT NULL DEFAULT 1,
            rate REAL NOT NULL DEFAULT 10,
            last_claim REAL NOT NULL,
            created_at REAL NOT NULL
        )""")
init_db()

def validate_init_data(init_data: str):
    if not BOT_TOKEN:
        if DEV_MODE:
            return {"id": 1000001, "first_name": "Demo Miner", "username": "demo_miner"}
        raise HTTPException(503, "BOT_TOKEN is not configured")
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Missing Telegram signature")
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(values.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise HTTPException(401, "Invalid Telegram signature")
    auth_date = int(values.get("auth_date", "0"))
    if abs(time.time() - auth_date) > 86400:
        raise HTTPException(401, "Telegram login data expired")
    try:
        user = json.loads(values["user"])
    except Exception:
        raise HTTPException(401, "Invalid Telegram user data")
    return user

def get_player(user):
    uid = str(user["id"])
    username = (user.get("username") or user.get("first_name") or "Miner")[:64]
    now = time.time()
    with db() as c:
        c.execute("""INSERT OR IGNORE INTO players
        (telegram_id, username, last_claim, created_at) VALUES (?, ?, ?, ?)""",
        (uid, username, now, now))
        c.execute("UPDATE players SET username=? WHERE telegram_id=?", (username, uid))
        row = c.execute("SELECT * FROM players WHERE telegram_id=?", (uid,)).fetchone()
    return dict(row)

def accrued(player):
    elapsed = max(0, min(time.time() - player["last_claim"], MAX_OFFLINE_SECONDS))
    return elapsed * player["rate"] / 3600

def public_player(player):
    pending = accrued(player)
    return {
        "username": player["username"], "gold": round(player["gold"], 2),
        "level": player["level"], "rate": round(player["rate"], 2),
        "pending": round(pending, 2),
        "upgrade_cost": round(UPGRADE_BASE_COST * (1.65 ** (player["level"] - 1)), 2),
        "offline_cap_hours": MAX_OFFLINE_SECONDS // 3600
    }

def current_player(authorization):
    init_data = authorization or ""
    user = validate_init_data(init_data)
    return get_player(user)

@app.get("/api/me")
def me(authorization: str | None = Header(default=None)):
    return public_player(current_player(authorization))

@app.post("/api/claim")
def claim(authorization: str | None = Header(default=None)):
    p = current_player(authorization)
    now = time.time()
    amount = accrued(p)
    with db() as c:
        c.execute("""UPDATE players SET gold=gold+?, last_claim=?
                     WHERE telegram_id=?""", (amount, now, p["telegram_id"]))
        row = c.execute("SELECT * FROM players WHERE telegram_id=?", (p["telegram_id"],)).fetchone()
    return {"message": "Mining collected", **public_player(dict(row))}

@app.post("/api/upgrade")
def upgrade(authorization: str | None = Header(default=None)):
    p = current_player(authorization)
    cost = UPGRADE_BASE_COST * (1.65 ** (p["level"] - 1))
    available = p["gold"] + accrued(p)
    if available < cost:
        raise HTTPException(400, "Not enough gold. Collect your mining first.")
    # Settle pending mining, then deduct upgrade cost.
    now = time.time()
    with db() as c:
        c.execute("""UPDATE players SET gold=gold+?-?, last_claim=?, level=level+1, rate=rate*1.35
                     WHERE telegram_id=?""", (accrued(p), cost, now, p["telegram_id"]))
        row = c.execute("SELECT * FROM players WHERE telegram_id=?", (p["telegram_id"],)).fetchone()
    return {"message": "Mining rig upgraded", **public_player(dict(row))}

@app.get("/health")
def health():
    return {"status": "ok", "app": "XENORIQ"}

app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")
