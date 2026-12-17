#!/usr/bin/env python3
"""
Bosim Baraka — backend.

Faqat Python standart kutubxonasi (http.server + sqlite3) ishlatiladi,
hech narsa o'rnatish shart emas:

    python server.py            -> http://localhost:8000

Muhit o'zgaruvchilari (ixtiyoriy):
    PORT=8000                   server porti
    BOSIM_DEV=1                 1 bo'lsa SMS kod javobda ham qaytadi (sinov uchun)
    ADMIN_PHONES=+998900000000  admin telefon raqamlari (vergul bilan)
    AUTO_APPROVE=0              1 bo'lsa e'lonlar moderatsiyasiz chiqadi
    ESKIZ_EMAIL / ESKIZ_PASSWORD / ESKIZ_FROM   haqiqiy SMS (eskiz.uz) uchun
    Barcha sozlamalar ro'yxati: .env.example
"""
import base64
import hashlib
import hmac
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent


def load_dotenv(path):
    """.env faylidan KEY=VALUE larni o'qiydi (mavjud muhit o'zgaruvchilarini bosmaydi)."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv(ROOT / ".env")

PUBLIC = ROOT / "public"
DATA = Path(os.environ.get("DATA_DIR") or (ROOT / "data"))
UPLOADS = DATA / "uploads"
BACKUPS = DATA / "backups"
DB_PATH = DATA / "bosim.db"

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
DEV = os.environ.get("BOSIM_DEV", "1") == "1"
AUTO_APPROVE = os.environ.get("AUTO_APPROVE", "0") == "1"
ADMIN_PHONES = {p.strip() for p in os.environ.get("ADMIN_PHONES", "+998900000000").split(",") if p.strip()}
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")          # https://bosimbaraka.uz
TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"        # nginx orqasida: X-Forwarded-For
SEED_DEMO = os.environ.get("SEED_DEMO", "1" if DEV else "0") == "1"

# To'lov tizimlari (merchant kabinetidan olinadi; o'zingiz .env ga yozasiz)
PAYME_MERCHANT_ID = os.environ.get("PAYME_MERCHANT_ID", "")
PAYME_KEY = os.environ.get("PAYME_KEY", "")
PAYME_TEST = os.environ.get("PAYME_TEST", "1") == "1"
PAYME_MXIK = os.environ.get("PAYME_MXIK", "")                  # IKPU kodi (fiskal chek uchun)
PAYME_PACKAGE_CODE = os.environ.get("PAYME_PACKAGE_CODE", "")
CLICK_SERVICE_ID = os.environ.get("CLICK_SERVICE_ID", "")
CLICK_MERCHANT_ID = os.environ.get("CLICK_MERCHANT_ID", "")
CLICK_SECRET_KEY = os.environ.get("CLICK_SECRET_KEY", "")
CLICK_MERCHANT_USER_ID = os.environ.get("CLICK_MERCHANT_USER_ID", "")

# Telegram: foydalanuvchilar kirishi (bot orqali raqamni tasdiqlash) va admin xabarnomalari
TG_LOGIN_BOT_TOKEN = os.environ.get("TG_LOGIN_BOT_TOKEN", "")
TG_LOGIN_BOT_NAME = os.environ.get("TG_LOGIN_BOT_NAME", "")     # masalan BosimBarakaBot
TG_ADMIN_BOT_TOKEN = os.environ.get("TG_ADMIN_BOT_TOKEN", "") or TG_LOGIN_BOT_TOKEN
TG_ADMIN_CHAT_ID = os.environ.get("TG_ADMIN_CHAT_ID", "")

SMS_DAILY_LIMIT = int(os.environ.get("SMS_DAILY_LIMIT", "2000"))  # SMS byudjetini himoya qilish
# Play Market / App Store tekshiruvchilari uchun: doimiy raqam va kod (SMS yuborilmaydi). Admin bo'lmasin!
REVIEW_PHONE = os.environ.get("REVIEW_PHONE", "")
REVIEW_CODE = re.sub(r"\D", "", os.environ.get("REVIEW_CODE", ""))
SUPPORT_PHONE = os.environ.get("SUPPORT_PHONE", "")
SUPPORT_TG = os.environ.get("SUPPORT_TG", "")
SUPPORT_EMAIL = os.environ.get("SUPPORT_EMAIL", "").strip() or "info@bosimbaraka.uz"

MAX_BODY = 30 * 1024 * 1024          # 30 MB
MAX_IMAGES = 6
MAX_IMAGE_BYTES = 5 * 1024 * 1024    # 5 MB
CODE_TTL = 5 * 60
SESSION_TTL = 60 * 24 * 3600
DAY = 24 * 3600

REGIONS = [
    "Toshkent shahri", "Toshkent viloyati", "Andijon", "Buxoro", "Farg'ona", "Jizzax",
    "Xorazm", "Namangan", "Navoiy", "Qashqadaryo", "Qoraqalpog'iston", "Samarqand",
    "Sirdaryo", "Surxondaryo",
]

CATEGORIES = [
    ("qoramol", "Qoramol", "🐄", 1),
    ("qoy", "Qo'y", "🐑", 2),
    ("echki", "Echki", "🐐", 3),
    ("ot", "Ot", "🐎", 4),
    ("parranda", "Parranda", "🐓", 5),
    ("boshqa", "Boshqa hayvonlar", "🐇", 6),
    ("yem", "Yem-xashak", "🌾", 7),
    ("uskuna", "Uskuna", "🚜", 8),
    ("vet", "Veterinariya dorilari", "💊", 9),
]

LISTING_STATUSES = ("unpaid", "pending", "active", "rejected", "sold", "archived", "expired")

# Admin paneldan o'zgartiriladigan sozlamalar (standart qiymatlar)
SETTINGS_DEFAULTS = {
    "paid_listings": "1",        # 1 — e'lon joylash pullik
    "free_listings": "0",        # har bir foydalanuvchiga nechta bepul e'lon
    "listing_days": "30",        # to'langan e'lon necha kun turadi
    "price_qoramol": "20000", "price_qoy": "15000", "price_echki": "10000", "price_ot": "20000",
    "price_parranda": "5000", "price_boshqa": "5000", "price_yem": "10000", "price_uskuna": "15000",
    "price_vet": "10000",
    "maintenance": "0",
}


def now():
    return int(time.time())


# --------------------------------------------------------------------------- DB

def db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY,
    phone       TEXT UNIQUE NOT NULL,
    name        TEXT NOT NULL DEFAULT '',
    region      TEXT NOT NULL DEFAULT '',
    verified    INTEGER NOT NULL DEFAULT 0,
    blocked     INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token       TEXT PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sms_codes (
    id          INTEGER PRIMARY KEY,
    phone       TEXT NOT NULL,
    code        TEXT NOT NULL,
    attempts    INTEGER NOT NULL DEFAULT 0,
    used        INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY,
    slug        TEXT UNIQUE NOT NULL,
    name        TEXT NOT NULL,
    icon        TEXT NOT NULL,
    sort        INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS listings (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    title        TEXT NOT NULL,
    breed        TEXT NOT NULL DEFAULT '',
    age          TEXT NOT NULL DEFAULT '',
    heads        INTEGER NOT NULL DEFAULT 1,
    price        INTEGER,
    region       TEXT NOT NULL,
    district     TEXT NOT NULL DEFAULT '',
    description  TEXT NOT NULL DEFAULT '',
    phone        TEXT NOT NULL,
    urgent       INTEGER NOT NULL DEFAULT 0,
    vet_doc      INTEGER NOT NULL DEFAULT 0,
    images       TEXT NOT NULL DEFAULT '[]',
    status       TEXT NOT NULL DEFAULT 'pending',
    reject_reason TEXT NOT NULL DEFAULT '',
    views        INTEGER NOT NULL DEFAULT 0,
    created_at   INTEGER NOT NULL,
    updated_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_listings_status ON listings(status, created_at);
CREATE INDEX IF NOT EXISTS idx_listings_cat ON listings(category_id);
CREATE TABLE IF NOT EXISTS requests (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    text         TEXT NOT NULL,
    region       TEXT NOT NULL DEFAULT '',
    budget       INTEGER,
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id           INTEGER PRIMARY KEY,
    listing_id   INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    sender_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    text         TEXT NOT NULL,
    is_read      INTEGER NOT NULL DEFAULT 0,
    created_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_pair ON messages(listing_id, sender_id, receiver_id);
CREATE TABLE IF NOT EXISTS blocks (
    blocker_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at   INTEGER NOT NULL,
    PRIMARY KEY (blocker_id, blocked_id)
);
CREATE TABLE IF NOT EXISTS reports (
    id           INTEGER PRIMARY KEY,
    listing_id   INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason       TEXT NOT NULL,
    resolved     INTEGER NOT NULL DEFAULT 0,
    created_at   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS favorites (
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    listing_id   INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    created_at   INTEGER NOT NULL,
    PRIMARY KEY (user_id, listing_id)
);
CREATE TABLE IF NOT EXISTS settings (
    key          TEXT PRIMARY KEY,
    value        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER REFERENCES users(id) ON DELETE SET NULL,
    listing_id   INTEGER REFERENCES listings(id) ON DELETE SET NULL,
    kind         TEXT NOT NULL DEFAULT 'listing',      -- listing | renew
    amount       INTEGER NOT NULL,                     -- so'm
    status       TEXT NOT NULL DEFAULT 'new',          -- new | paid | cancelled
    provider     TEXT NOT NULL DEFAULT '',             -- payme | click | dev | admin
    created_at   INTEGER NOT NULL,
    paid_at      INTEGER
);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status, created_at);
CREATE TABLE IF NOT EXISTS payme_tx (
    id           TEXT PRIMARY KEY,                     -- Payme tranzaksiya id
    order_id     INTEGER NOT NULL,
    amount       INTEGER NOT NULL,                     -- tiyin
    state        INTEGER NOT NULL,                     -- 1 yaratildi, 2 bajarildi, -1/-2 bekor
    reason       INTEGER,
    payme_time   INTEGER NOT NULL,
    create_time  INTEGER NOT NULL,                     -- ms
    perform_time INTEGER NOT NULL DEFAULT 0,
    cancel_time  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_payme_order ON payme_tx(order_id);
CREATE TABLE IF NOT EXISTS click_tx (
    id           INTEGER PRIMARY KEY,                  -- merchant_prepare_id
    click_trans_id TEXT NOT NULL,
    order_id     INTEGER NOT NULL,
    amount       TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'prepared',     -- prepared | completed | cancelled
    created_at   INTEGER NOT NULL,
    updated_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_click_trans ON click_tx(click_trans_id);
CREATE TABLE IF NOT EXISTS events (
    id           INTEGER PRIMARY KEY,
    ts           INTEGER NOT NULL,
    day          TEXT NOT NULL,                        -- YYYY-MM-DD (Toshkent vaqti)
    kind         TEXT NOT NULL,                        -- view | signup | listing | payment | contact | message | login
    vid          TEXT NOT NULL DEFAULT '',             -- anonim tashrifchi id (xeshlangan)
    user_id      INTEGER,
    path         TEXT NOT NULL DEFAULT '',
    ref          TEXT NOT NULL DEFAULT '',
    platform     TEXT NOT NULL DEFAULT '',             -- web | app | android | ios
    value        INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_events_day ON events(day, kind);
CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY,
    admin_id     INTEGER,
    action       TEXT NOT NULL,
    target       TEXT NOT NULL DEFAULT '',
    details      TEXT NOT NULL DEFAULT '',
    created_at   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS tg_logins (
    token        TEXT PRIMARY KEY,
    phone        TEXT,
    tg_id        INTEGER,
    status       TEXT NOT NULL DEFAULT 'new',          -- new | confirmed | used
    created_at   INTEGER NOT NULL
);
"""

# eski bazalarga yangi ustunlar (migratsiya)
MIGRATIONS = [
    ("listings", "paid", "INTEGER NOT NULL DEFAULT 0"),
    ("listings", "expires_at", "INTEGER"),
    ("listings", "contacts", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "role", "TEXT NOT NULL DEFAULT ''"),          # '' | moderator | admin
    ("users", "lang", "TEXT NOT NULL DEFAULT 'uz'"),
    ("users", "last_seen", "INTEGER"),
    ("users", "tg_id", "INTEGER"),
    ("users", "free_used", "INTEGER NOT NULL DEFAULT 0"),
    ("sms_codes", "ip", "TEXT NOT NULL DEFAULT ''"),
    ("reports", "reported_user_id", "INTEGER"),             # chatdan foydalanuvchi ustidan shikoyat
]


def init_db():
    DATA.mkdir(parents=True, exist_ok=True)
    UPLOADS.mkdir(exist_ok=True)
    BACKUPS.mkdir(exist_ok=True)
    conn = db()
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    for table, col, decl in MIGRATIONS:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
            if (table, col) == ("listings", "expires_at"):   # eski e'lonlar: 30 kun muddat, to'langan deb hisoblanadi
                conn.execute("UPDATE listings SET expires_at=?, paid=1 WHERE status='active'", (now() + 30 * DAY,))
            if (table, col) == ("listings", "paid"):
                conn.execute("UPDATE listings SET paid=1")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_listings_expires ON listings(status, expires_at)")
    for slug, name, icon, sort in CATEGORIES:
        conn.execute(
            "INSERT INTO categories(slug,name,icon,sort) VALUES(?,?,?,?) "
            "ON CONFLICT(slug) DO UPDATE SET name=excluded.name, icon=excluded.icon, sort=excluded.sort",
            (slug, name, icon, sort),
        )
    for k, v in SETTINGS_DEFAULTS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
    if SEED_DEMO and conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 0:
        seed(conn)
    conn.commit()
    conn.close()


def get_setting(conn, key):
    r = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else SETTINGS_DEFAULTS.get(key, "")


def setting_int(conn, key):
    try:
        return int(float(get_setting(conn, key) or 0))
    except ValueError:
        return int(SETTINGS_DEFAULTS.get(key, "0") or 0)


def listing_price(conn, cat_slug):
    return setting_int(conn, f"price_{cat_slug}")


def is_staff(u):
    return bool(u) and (u["phone"] in ADMIN_PHONES or (u["role"] if "role" in u.keys() else "") in ("admin", "moderator"))


def is_admin_user(u):
    return bool(u) and (u["phone"] in ADMIN_PHONES or (u["role"] if "role" in u.keys() else "") == "admin")


def tz_day(ts=None):
    """Toshkent (UTC+5) bo'yicha sana."""
    return time.strftime("%Y-%m-%d", time.gmtime((ts or time.time()) + 5 * 3600))


def track(conn, kind, user_id=None, vid="", path="", ref="", platform="", value=0):
    t = now()
    conn.execute("INSERT INTO events(ts,day,kind,vid,user_id,path,ref,platform,value) VALUES(?,?,?,?,?,?,?,?,?)",
                 (t, tz_day(t), kind, vid[:64], user_id, path[:200], ref[:200], platform[:16], int(value or 0)))


def audit(conn, admin, action, target="", details=""):
    conn.execute("INSERT INTO audit_log(admin_id,action,target,details,created_at) VALUES(?,?,?,?,?)",
                 (admin["id"] if admin else None, action, str(target), str(details)[:500], now()))


def seed(conn):
    """Bo'sh bazaga namunaviy ma'lumot qo'shadi (keyin admin paneldan o'chirsa bo'ladi)."""
    t = now()
    users = [
        ("+998900000000", "Admin", "Toshkent shahri", 1),
        ("+998901112233", "Akmal Rahimov", "Jizzax", 1),
        ("+998935556677", "Dilshod Karimov", "Qashqadaryo", 0),
        ("+998977778899", "Sardor Tursunov", "Samarqand", 1),
        ("+998941234567", "Bobur Aliyev", "Xorazm", 0),
        ("+998998887766", "Jasur Nazarov", "Farg'ona", 0),
    ]
    ids = []
    for phone, name, region, verified in users:
        cur = conn.execute(
            "INSERT INTO users(phone,name,region,verified,created_at) VALUES(?,?,?,?,?)",
            (phone, name, region, verified, t - 40 * DAY),
        )
        ids.append(cur.lastrowid)
    cat = {r["slug"]: r["id"] for r in conn.execute("SELECT id, slug FROM categories")}

    # (user_idx, cat, title, breed, age, heads, price, region, district, desc, urgent, vet, hours_ago)
    listings = [
        (1, "qoramol", "Golshtin sigir, sog'in", "Golshtin", "4 yosh", 1, 24_000_000, "Jizzax", "Zomin",
         "Kuniga 18-20 litr sut beradi. Ikkinchi tug'ishi. Vet hujjati bor.", 0, 1, 1),
        (2, "qoramol", "Buqa, bo'rdoqiga", "Jaydari", "1.5 yosh", 1, 14_500_000, "Qashqadaryo", "Qarshi",
         "Yaxshi boqilgan, sog'lom. Narxi kelishiladi.", 1, 0, 5),
        (3, "qoy", "Hisori qo'ylar", "Hisori", "8 oy", 12, 3_200_000, "Samarqand", "Urgut",
         "12 bosh, har biri 3.2 mln. Hammasi birga olinsa chegirma bor.", 0, 1, 9),
        (1, "qoy", "Jaydari qo'y, qurbonlikka", "Jaydari", "2 yosh", 1, 2_800_000, "Jizzax", "Arnasoy",
         "Semiz, sog'lom qo'y.", 1, 0, 20),
        (4, "ot", "Qorabayir ot", "Qorabayir", "5 yosh", 1, 28_000_000, "Xorazm", "Urganch",
         "Uloqqa tayyorlangan, juda chaqqon.", 0, 1, 26),
        (5, "parranda", "Tovuqlar, tuxum qo'yadigan", "Lohman Braun", "6 oy", 30, 85_000, "Farg'ona", "Marg'ilon",
         "30 ta tovuq, hammasi tuxum qo'yayapti. Narx bittasi uchun.", 0, 0, 30),
        (2, "boshqa", "Quyonlar, Flandr zoti", "Flandr", "6 oy", 4, 450_000, "Qashqadaryo", "Shahrisabz",
         "Katta zotli quyonlar, bittasi narxi.", 1, 0, 44),
        (3, "yem", "Silos, 20 tonna", "", "", 1, 900_000, "Samarqand", "Pastdarg'om",
         "Makkajo'xori silosi, tonnasi narxi. Yetkazib berish bor.", 0, 0, 52),
        (1, "yem", "Bedana somon press", "", "", 500, 22_000, "Jizzax", "Zomin",
         "Presslangan somon, bir tayi narxi.", 1, 0, 70),
        (4, "yem", "Arpa, toza", "", "", 1, None, "Xorazm", "Xiva",
         "10 tonna arpa bor. Narxi kelishiladi.", 0, 0, 80),
        (5, "vet", "Vitamin kompleks, 100 ml", "", "", 40, 65_000, "Farg'ona", "Qo'qon",
         "Qoramol va qo'y uchun vitamin. Sertifikatlangan.", 0, 1, 96),
        (2, "qoramol", "Tana, 6 oylik", "Shvits", "6 oy", 1, None, "Qashqadaryo", "G'uzor",
         "Shvits zotli tana, sog'lom.", 0, 0, 110),
        (3, "echki", "Zaanen echki", "Zaanen", "2 yosh", 2, 4_500_000, "Samarqand", "Kattaqo'rg'on",
         "Sutli echkilar, kuniga 3 litr.", 0, 0, 130),
        (1, "qoramol", "Jaydari sigir", "Jaydari", "6 yosh", 1, 20_000_000, "Jizzax", "Do'stlik",
         "Bo'g'oz, 7 oylik.", 1, 1, 150),
        (4, "uskuna", "Sut sog'ish apparati", "", "", 1, 3_400_000, "Xorazm", "Urganch",
         "Ikki sigirga mo'ljallangan, ishlatilgan lekin yaxshi holatda.", 0, 0, 170),
        (5, "qoy", "Qorako'l qo'zilar", "Qorako'l", "4 oy", 20, None, "Farg'ona", "Rishton",
         "20 bosh qo'zi. Ulgurji narxi kelishiladi.", 0, 0, 190),
        (2, "qoramol", "Buqa, naslli", "Golshtin", "3 yosh", 1, 32_000_000, "Qashqadaryo", "Qarshi",
         "Naslli buqa, hujjatlari bor.", 0, 1, 24 * 35),
        (3, "qoy", "Edilboy qo'ylar", "Edilboy", "1 yosh", 6, 3_600_000, "Samarqand", "Urgut",
         "Har biri 3.6 mln.", 0, 0, 24 * 40),
    ]
    # namunaviy rasmlar: public/assets/seed/<n>.jpg (n — e'lon tartib raqami, 1 dan)
    seed_dir = PUBLIC / "assets" / "seed"

    def seed_images(n):
        names = [f"{n}.jpg"] if (seed_dir / f"{n}.jpg").exists() else \
            sorted(p.name for p in seed_dir.glob(f"{n}[a-z].jpg")) if seed_dir.is_dir() else []
        return json.dumps([f"/assets/seed/{x}" for x in names])

    for n, (ui, cslug, title, breed, age, heads, price, region, district, desc, urgent, vet, hrs) in enumerate(listings, 1):
        ts = t - hrs * 3600
        conn.execute(
            "INSERT INTO listings(user_id,category_id,title,breed,age,heads,price,region,district,description,"
            "phone,urgent,vet_doc,images,status,views,created_at,updated_at,expires_at,paid) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
            (ids[ui], cat[cslug], title, breed, age, heads, price, region, district, desc,
             users[ui][0], urgent, vet, seed_images(n), "active", secrets.randbelow(300) + 10, ts, ts, t + 30 * DAY),
        )
    reqs = [
        (2, "qoramol", "Sog'in sigir kerak, kuniga 15 litrdan ko'p", "Qashqadaryo", 25_000_000),
        (5, "qoy", "Qurbonlikka 3 ta qo'y olaman", "Farg'ona", 9_000_000),
        (4, "ot", "Uloqchi ot qidiryapman", "Xorazm", None),
        (3, "yem", "50 tonna silos kerak", "Samarqand", None),
        (1, "echki", "Sutli echki olaman", "Jizzax", 5_000_000),
        (2, "parranda", "Broyler jo'jalar, 500 ta", "Qashqadaryo", None),
    ]
    for i, (ui, cslug, text, region, budget) in enumerate(reqs):
        conn.execute(
            "INSERT INTO requests(user_id,category_id,text,region,budget,created_at) VALUES(?,?,?,?,?,?)",
            (ids[ui], cat[cslug], text, region, budget, t - (i * 7 + 2) * 3600),
        )


# --------------------------------------------------------------------------- yordamchilar

class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def norm_phone(p):
    d = re.sub(r"\D", "", str(p or ""))
    if len(d) == 9:
        d = "998" + d
    if len(d) == 12 and d.startswith("998"):
        return "+" + d
    return None


def clean_str(v, maxlen, required=False, field="maydon"):
    s = str(v or "").strip()
    if required and not s:
        raise ApiError(400, f"«{field}» to'ldirilishi shart")
    return s[:maxlen]


def to_int(v, default=None, lo=None, hi=None):
    if v in (None, "", "null"):
        return default
    try:
        n = int(float(str(v).replace(" ", "")))
    except ValueError:
        return default
    if lo is not None and n < lo:
        n = lo
    if hi is not None and n > hi:
        n = hi
    return n


def user_dict(u):
    if not u:
        return None
    return {
        "id": u["id"], "phone": u["phone"], "name": u["name"], "region": u["region"],
        "verified": bool(u["verified"]), "is_admin": is_staff(u),
        "role": "admin" if is_admin_user(u) else (u["role"] or ""), "lang": u["lang"] or "uz",
        "created_at": u["created_at"],
    }


def listing_dict(r, full=False):
    d = {
        "id": r["id"], "title": r["title"], "category": r["cat_slug"], "category_name": r["cat_name"],
        "icon": r["cat_icon"], "breed": r["breed"], "age": r["age"], "heads": r["heads"],
        "price": r["price"], "region": r["region"], "district": r["district"],
        "urgent": bool(r["urgent"]), "vet_doc": bool(r["vet_doc"]),
        "images": json.loads(r["images"] or "[]"), "status": r["status"], "views": r["views"],
        "created_at": r["created_at"], "user_id": r["user_id"], "expires_at": r["expires_at"],
        "seller": {"id": r["user_id"], "name": r["seller_name"], "verified": bool(r["seller_verified"])},
    }
    if full:
        d["description"] = r["description"]
        d["reject_reason"] = r["reject_reason"]
    return d


LISTING_SELECT = """
SELECT l.*, c.slug AS cat_slug, c.name AS cat_name, c.icon AS cat_icon,
       u.name AS seller_name, u.verified AS seller_verified
FROM listings l
JOIN categories c ON c.id = l.category_id
JOIN users u ON u.id = l.user_id
"""


def save_image(data_url):
    m = re.match(r"^data:image/(jpeg|jpg|png|webp);base64,(.+)$", data_url or "", re.S)
    if not m:
        raise ApiError(400, "Rasm formati noto'g'ri (jpg, png yoki webp bo'lishi kerak)")
    ext = "jpg" if m.group(1) in ("jpeg", "jpg") else m.group(1)
    try:
        raw = base64.b64decode(m.group(2), validate=False)
    except Exception:
        raise ApiError(400, "Rasmni o'qib bo'lmadi")
    if len(raw) > MAX_IMAGE_BYTES:
        raise ApiError(400, "Rasm hajmi 5 MB dan oshmasligi kerak")
    sig = raw[:12]
    if not (sig.startswith(b"\xff\xd8") or sig.startswith(b"\x89PNG") or sig[8:12] == b"WEBP"):
        raise ApiError(400, "Fayl rasm emas")
    name = f"{secrets.token_hex(12)}.{ext}"
    (UPLOADS / name).write_bytes(raw)
    return f"/uploads/{name}"


def delete_images(images_json):
    for url in json.loads(images_json or "[]"):
        if url.startswith("/uploads/"):
            p = (UPLOADS / url.rsplit("/", 1)[-1])
            try:
                p.unlink()
            except OSError:
                pass


_eskiz = {"token": None}


def sms_configured():
    return bool(os.environ.get("ESKIZ_EMAIL") and os.environ.get("ESKIZ_PASSWORD"))


def _eskiz_login():
    data = urllib.parse.urlencode({"email": os.environ["ESKIZ_EMAIL"], "password": os.environ["ESKIZ_PASSWORD"]}).encode()
    with urllib.request.urlopen(urllib.request.Request("https://notify.eskiz.uz/api/auth/login", data=data), timeout=10) as r:
        _eskiz["token"] = json.load(r)["data"]["token"]


def send_sms(phone, text):
    """eskiz.uz orqali SMS yuboradi; sozlanmagan bo'lsa konsolga chiqaradi."""
    if not sms_configured():
        print(f"[SMS] {phone}: {text}", flush=True)
        return False
    for attempt in range(2):
        try:
            if not _eskiz["token"]:
                _eskiz_login()
            data = urllib.parse.urlencode({
                "mobile_phone": phone.lstrip("+"), "message": text,
                "from": os.environ.get("ESKIZ_FROM", "4546"),
            }).encode()
            req = urllib.request.Request("https://notify.eskiz.uz/api/message/sms/send", data=data,
                                         headers={"Authorization": "Bearer " + _eskiz["token"]})
            urllib.request.urlopen(req, timeout=10).close()
            return True
        except urllib.error.HTTPError as e:
            _eskiz["token"] = None          # token eskirgan bo'lishi mumkin — bir marta qayta urinamiz
            if attempt == 1 or e.code not in (401, 403):
                print(f"[SMS xato] {phone}: HTTP {e.code}", flush=True)
                return False
        except Exception as e:  # noqa: BLE001
            _eskiz["token"] = None
            print(f"[SMS xato] {phone}: {type(e).__name__}", flush=True)
            return False
    return False


# ---- Telegram

def tg_call(token, method, params=None, timeout=15):
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def notify_admin(text):
    """Egasiga Telegram xabar (fon oqimida, xato bo'lsa jim)."""
    if not (TG_ADMIN_BOT_TOKEN and TG_ADMIN_CHAT_ID):
        print(f"[ADMIN XABAR] {text}", flush=True)
        return

    def run():
        try:
            tg_call(TG_ADMIN_BOT_TOKEN, "sendMessage", {"chat_id": TG_ADMIN_CHAT_ID, "text": text[:4000],
                                                        "disable_web_page_preview": True})
        except Exception as e:  # noqa: BLE001
            print(f"[TG xato] {type(e).__name__}", flush=True)
    threading.Thread(target=run, daemon=True).start()


# ---- so'rovlar chastotasini cheklash (xotirada)

class RateLimiter:
    def __init__(self):
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def hit(self, key, limit, window):
        """True — ruxsat; False — chegaradan oshdi."""
        t = time.time()
        with self.lock:
            q = self.hits[key]
            while q and q[0] <= t - window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(t)
            if len(self.hits) > 50000:          # xotira o'smasin
                for k in list(self.hits)[:10000]:
                    if not self.hits[k]:
                        del self.hits[k]
            return True


LIMITER = RateLimiter()


def limit(key, n, window, msg="Juda ko'p so'rov. Birozdan keyin urinib ko'ring"):
    if not LIMITER.hit(key, n, window):
        raise ApiError(429, msg)


# --------------------------------------------------------------------------- API

ROUTES = []


def route(method, pattern, auth=False, admin=False):
    rx = re.compile("^" + pattern + "$")

    def deco(fn):
        ROUTES.append((method, rx, fn, auth or admin, admin))
        return fn
    return deco


# ---- meta / statistika

@route("GET", r"/api/meta")
def api_meta(ctx):
    cats = [dict(r) for r in ctx.conn.execute("SELECT slug, name, icon FROM categories ORDER BY sort")]

    def pics(folder):
        d = PUBLIC / "assets" / folder
        if not d.is_dir():
            return {}
        return {p.stem: f"/assets/{folder}/{p.name}" for p in sorted(d.iterdir())
                if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")}
    # public/assets/hero/1.jpg..3.jpg va public/assets/categories/<slug>.jpg qo'yilsa — avtomatik chiqadi
    # public/assets/sounds/baa.mp3 (yoki .ogg/.wav) qo'yilsa — sintez o'rniga haqiqiy qo'zichoq ovozi
    sound = next((f"/assets/sounds/baa{e}" for e in (".mp3", ".ogg", ".wav", ".m4a")
                  if (PUBLIC / "assets" / "sounds" / f"baa{e}").is_file()), None)
    c = ctx.conn
    prices = {r["slug"]: listing_price(c, r["slug"]) for r in cats}
    return {"regions": REGIONS, "categories": cats, "dev": DEV, "sound": sound,
            "images": {"hero": pics("hero"), "categories": pics("categories")},
            "billing": {"paid": setting_int(c, "paid_listings") == 1, "prices": prices,
                        "days": setting_int(c, "listing_days"), "free": setting_int(c, "free_listings"),
                        "providers": payment_providers()},
            "auth": {"sms": sms_configured() or DEV, "telegram": TG_LOGIN_BOT_NAME if TG_LOGIN_BOT_TOKEN else None},
            "support": {"phone": SUPPORT_PHONE, "telegram": SUPPORT_TG, "email": SUPPORT_EMAIL},
            "maintenance": get_setting(c, "maintenance") == "1"}


@route("POST", r"/api/t")
def api_track(ctx):
    """Anonim tashrif statistikasi (sahifa ko'rishlar)."""
    vid = re.sub(r"[^a-zA-Z0-9_-]", "", str(ctx.body.get("vid") or ""))[:40]
    if not vid:
        return {"ok": False}
    limit(f"t:{ctx.ip}", 120, 60)
    vid_h = hashlib.sha256((vid + "bb").encode()).hexdigest()[:24]
    platform = str(ctx.body.get("platform") or "web")[:16]
    track(ctx.conn, "view", ctx.user["id"] if ctx.user else None, vid_h,
          str(ctx.body.get("path") or "")[:200], str(ctx.body.get("ref") or "")[:200], platform)
    if ctx.user:
        ctx.conn.execute("UPDATE users SET last_seen=? WHERE id=?", (now(), ctx.user["id"]))
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/stats")
def api_stats(ctx):
    c = ctx.conn
    return {
        "listings": c.execute("SELECT COUNT(*) FROM listings WHERE status='active'").fetchone()[0],
        "categories": c.execute("SELECT COUNT(*) FROM categories").fetchone()[0],
        "requests": c.execute("SELECT COUNT(*) FROM requests WHERE status='active'").fetchone()[0],
        "users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
    }


@route("GET", r"/api/categories")
def api_categories(ctx):
    rows = ctx.conn.execute("""
        SELECT c.slug, c.name, c.icon,
               (SELECT COUNT(*) FROM listings l WHERE l.category_id=c.id AND l.status='active') AS count
        FROM categories c ORDER BY c.sort""")
    return {"items": [dict(r) for r in rows]}


@route("GET", r"/api/price-index")
def api_price_index(ctx):
    slug = ctx.q("category", "qoramol")
    cat = ctx.conn.execute("SELECT id, name FROM categories WHERE slug=?", (slug,)).fetchone()
    if not cat:
        raise ApiError(404, "Kategoriya topilmadi")
    t = now()
    base = "SELECT AVG(price), COUNT(*) FROM listings WHERE category_id=? AND price IS NOT NULL AND status IN ('active','sold')"
    cur = ctx.conn.execute(base + " AND created_at>=?", (cat["id"], t - 30 * DAY)).fetchone()
    prev = ctx.conn.execute(base + " AND created_at<? AND created_at>=?", (cat["id"], t - 30 * DAY, t - 60 * DAY)).fetchone()
    allt = ctx.conn.execute(base, (cat["id"],)).fetchone()
    avg = cur[0] or allt[0] or 0
    change = round((cur[0] - prev[0]) / prev[0] * 100, 1) if (cur[0] and prev[0]) else 0.0
    regions = ctx.conn.execute("""
        SELECT region, AVG(price) AS avg, COUNT(*) AS n FROM listings
        WHERE category_id=? AND price IS NOT NULL AND status IN ('active','sold')
        GROUP BY region ORDER BY n DESC LIMIT 6""", (cat["id"],))
    return {
        "category": slug, "category_name": cat["name"], "avg": int(round(avg / 1000) * 1000) if avg else 0,
        "change": change, "days": 30, "samples": allt[1],
        "regions": [{"region": r["region"], "avg": int(r["avg"]), "count": r["n"]} for r in regions],
    }


# ---- auth

@route("POST", r"/api/auth/send-code")
def api_send_code(ctx):
    phone = norm_phone(ctx.body.get("phone"))
    if not phone:
        raise ApiError(400, "Telefon raqam noto'g'ri. Masalan: +998 90 123 45 67")
    # SMS ulanmagan bo'lsa oddiy foydalanuvchiga "kod yubordik" deb aldamaymiz — Telegram'ga yo'naltiramiz.
    # Admin raqamlari (kod server logida) va do'kon tekshiruvchisi raqami bundan mustasno.
    is_review = bool(REVIEW_PHONE and REVIEW_CODE and phone == norm_phone(REVIEW_PHONE))
    if not (DEV or sms_configured() or is_review or phone in ADMIN_PHONES):
        raise ApiError(503, "SMS orqali kirish hozircha ishlamaydi. Iltimos, Telegram orqali kiring"
                       if TG_LOGIN_BOT_TOKEN else "SMS xizmati hali ulanmagan. Keyinroq urinib ko'ring")
    last = ctx.conn.execute("SELECT created_at FROM sms_codes WHERE phone=? ORDER BY id DESC LIMIT 1", (phone,)).fetchone()
    if last and now() - last["created_at"] < 60:
        raise ApiError(429, f"Kodni qayta so'rashdan oldin {60 - (now() - last['created_at'])} soniya kuting")
    # SMS-bombing va byudjetni himoya qilish
    per_phone = ctx.conn.execute("SELECT COUNT(*) FROM sms_codes WHERE phone=? AND created_at>?",
                                 (phone, now() - 3600)).fetchone()[0]
    if per_phone >= 5:
        raise ApiError(429, "Bu raqamga juda ko'p kod so'raldi. 1 soatdan keyin urinib ko'ring")
    per_ip = ctx.conn.execute("SELECT COUNT(*) FROM sms_codes WHERE ip=? AND created_at>?",
                              (ctx.ip, now() - 3600)).fetchone()[0]
    if per_ip >= 10:
        raise ApiError(429, "Juda ko'p urinish. 1 soatdan keyin qayta urinib ko'ring")
    today = ctx.conn.execute("SELECT COUNT(*) FROM sms_codes WHERE created_at>?", (now() - DAY,)).fetchone()[0]
    if today >= SMS_DAILY_LIMIT:
        notify_admin(f"⚠️ SMS kunlik limiti ({SMS_DAILY_LIMIT}) tugadi. Hujum bo'lishi mumkin.")
        raise ApiError(503, "SMS xizmati vaqtincha band. Telegram orqali kiring yoki keyinroq urinib ko'ring")
    code = f"{secrets.randbelow(1_000_000):06d}"
    review = bool(REVIEW_PHONE and REVIEW_CODE and phone == norm_phone(REVIEW_PHONE) and phone not in ADMIN_PHONES)
    if review:
        code = REVIEW_CODE
    ctx.conn.execute("INSERT INTO sms_codes(phone,code,created_at,ip) VALUES(?,?,?,?)", (phone, code, now(), ctx.ip))
    ctx.conn.commit()
    if review:
        return {"ok": True, "phone": phone, "sms_sent": True}
    sent = send_sms(phone, f"Bosim Baraka: tasdiqlash kodi {code}")
    res = {"ok": True, "phone": phone, "sms_sent": sent}
    # Sinov rejimida kod javobda qaytadi. Admin raqamlari uchun hech qachon —
    # sayt internetga (ngrok) chiqqanda begona odam admin bo'lib kira olmasin; kod server konsolida.
    if DEV and phone not in ADMIN_PHONES:
        res["dev_code"] = code
    elif DEV:
        print(f"[ADMIN KOD] {phone}: {code}", flush=True)
    return res


@route("POST", r"/api/auth/verify")
def api_verify(ctx):
    phone = norm_phone(ctx.body.get("phone"))
    code = re.sub(r"\D", "", str(ctx.body.get("code") or ""))
    limit(f"verify:{ctx.ip}", 30, 600)
    if not phone or not code:
        raise ApiError(400, "Telefon va kodni kiriting")
    row = ctx.conn.execute(
        "SELECT * FROM sms_codes WHERE phone=? AND used=0 ORDER BY id DESC LIMIT 1", (phone,)).fetchone()
    if not row or now() - row["created_at"] > CODE_TTL:
        raise ApiError(400, "Kod eskirgan. Yangi kod so'rang")
    if row["attempts"] >= 5:
        raise ApiError(429, "Urinishlar ko'p bo'ldi. Yangi kod so'rang")
    if not secrets.compare_digest(row["code"], code):
        ctx.conn.execute("UPDATE sms_codes SET attempts=attempts+1 WHERE id=?", (row["id"],))
        ctx.conn.commit()
        raise ApiError(400, "Kod noto'g'ri")
    ctx.conn.execute("UPDATE sms_codes SET used=1 WHERE id=?", (row["id"],))
    return login_phone(ctx, phone, clean_str(ctx.body.get("name"), 60))


def login_phone(ctx, phone, name="", tg_id=None):
    """Tasdiqlangan raqam bo'yicha foydalanuvchini topadi/yaratadi va sessiya ochadi."""
    user = ctx.conn.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
    is_new = user is None
    platform = str(ctx.body.get("platform") or "")[:16] if isinstance(ctx.body, dict) else ""
    lang = "ru" if (ctx.body.get("lang") if isinstance(ctx.body, dict) else "") == "ru" else "uz"
    if is_new:
        cur = ctx.conn.execute("INSERT INTO users(phone,name,created_at,lang,tg_id) VALUES(?,?,?,?,?)",
                               (phone, name, now(), lang, tg_id))
        user = ctx.conn.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
        track(ctx.conn, "signup", user["id"], platform=platform)
    elif tg_id and not user["tg_id"]:
        ctx.conn.execute("UPDATE users SET tg_id=? WHERE id=?", (tg_id, user["id"]))
    if user["blocked"]:
        ctx.conn.commit()
        raise ApiError(403, "Akkaunt bloklangan")
    token = secrets.token_urlsafe(32)
    ctx.conn.execute("INSERT INTO sessions(token,user_id,created_at) VALUES(?,?,?)", (token, user["id"], now()))
    ctx.conn.execute("UPDATE users SET last_seen=? WHERE id=?", (now(), user["id"]))
    track(ctx.conn, "login", user["id"], platform=platform)
    ctx.conn.commit()
    return {"token": token, "user": user_dict(user), "is_new": is_new}


# ---- Telegram bot orqali kirish (bepul, SMS'siz):
# sayt /api/auth/tg/start -> t.me/<bot>?start=<token> -> foydalanuvchi botda "Raqamni yuborish" ->
# bot kontaktni tasdiqlaydi -> sayt /api/auth/tg/check bilan sessiya oladi

@route("POST", r"/api/auth/tg/start")
def api_tg_start(ctx):
    if not (TG_LOGIN_BOT_TOKEN and TG_LOGIN_BOT_NAME):
        raise ApiError(400, "Telegram orqali kirish sozlanmagan")
    limit(f"tg:{ctx.ip}", 20, 3600)
    token = secrets.token_urlsafe(18).replace("-", "a").replace("_", "b")[:24]
    ctx.conn.execute("INSERT INTO tg_logins(token,created_at) VALUES(?,?)", (token, now()))
    ctx.conn.commit()
    return {"token": token, "url": f"https://t.me/{TG_LOGIN_BOT_NAME}?start={token}"}


@route("POST", r"/api/auth/tg/check")
def api_tg_check(ctx):
    token = re.sub(r"[^A-Za-z0-9]", "", str(ctx.body.get("token") or ""))
    row = ctx.conn.execute("SELECT * FROM tg_logins WHERE token=?", (token,)).fetchone()
    if not row or now() - row["created_at"] > 15 * 60:
        raise ApiError(400, "Havola eskirgan. Qaytadan urinib ko'ring")
    if row["status"] != "confirmed":
        return {"status": row["status"]}
    ctx.conn.execute("UPDATE tg_logins SET status='used' WHERE token=?", (token,))
    res = login_phone(ctx, row["phone"], clean_str(ctx.body.get("name"), 60), row["tg_id"])
    res["status"] = "ok"
    return res


@route("POST", r"/api/auth/logout", auth=True)
def api_logout(ctx):
    ctx.conn.execute("DELETE FROM sessions WHERE token=?", (ctx.token,))
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/me", auth=True)
def api_me(ctx):
    unread = ctx.conn.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND is_read=0",
                              (ctx.user["id"],)).fetchone()[0]
    return {"user": user_dict(ctx.user), "unread": unread}


@route("PATCH", r"/api/me", auth=True)
def api_me_update(ctx):
    name = clean_str(ctx.body.get("name", ctx.user["name"]), 60)
    region = clean_str(ctx.body.get("region", ctx.user["region"]), 40)
    if region and region not in REGIONS:
        raise ApiError(400, "Hudud noto'g'ri")
    lang = ctx.body.get("lang", ctx.user["lang"]) if ctx.body.get("lang") in ("uz", "ru") else ctx.user["lang"]
    ctx.conn.execute("UPDATE users SET name=?, region=?, lang=? WHERE id=?", (name, region, lang, ctx.user["id"]))
    ctx.conn.commit()
    return {"user": user_dict(ctx.conn.execute("SELECT * FROM users WHERE id=?", (ctx.user["id"],)).fetchone())}


@route("DELETE", r"/api/me", auth=True)
def api_me_delete(ctx):
    for r in ctx.conn.execute("SELECT images FROM listings WHERE user_id=?", (ctx.user["id"],)).fetchall():
        delete_images(r["images"])
    ctx.conn.execute("DELETE FROM users WHERE id=?", (ctx.user["id"],))
    ctx.conn.commit()
    return {"ok": True}


# ---- e'lonlar

def get_category_id(conn, slug):
    row = conn.execute("SELECT id FROM categories WHERE slug=?", (slug,)).fetchone()
    if not row:
        raise ApiError(400, "Kategoriya noto'g'ri")
    return row["id"]


@route("GET", r"/api/listings")
def api_listings(ctx):
    where, args = ["l.status='active'"], []
    if ctx.q("category"):
        where.append("c.slug=?"); args.append(ctx.q("category"))
    if ctx.q("region"):
        where.append("l.region=?"); args.append(ctx.q("region"))
    q = ctx.q("q", "").strip()
    if q:
        for word in q.split()[:5]:
            like = f"%{word}%"
            where.append("(l.title LIKE ? OR l.breed LIKE ? OR l.description LIKE ? OR l.region LIKE ? "
                         "OR l.district LIKE ? OR c.name LIKE ?)")
            args += [like] * 6
    if ctx.q("min_price"):
        where.append("l.price>=?"); args.append(to_int(ctx.q("min_price"), 0))
    if ctx.q("max_price"):
        where.append("l.price<=?"); args.append(to_int(ctx.q("max_price"), 0))
    if ctx.q("urgent") == "1":
        where.append("l.urgent=1")
    if ctx.q("user"):
        where.append("l.user_id=?"); args.append(to_int(ctx.q("user"), 0))
    order = {
        "price_asc": "l.price IS NULL, l.price ASC",
        "price_desc": "l.price IS NULL, l.price DESC",
        "popular": "l.views DESC",
    }.get(ctx.q("sort"), "l.created_at DESC")
    limit = to_int(ctx.q("limit"), 12, 1, 50)
    offset = to_int(ctx.q("offset"), 0, 0)
    w = " WHERE " + " AND ".join(where)
    total = ctx.conn.execute("SELECT COUNT(*) FROM listings l JOIN categories c ON c.id=l.category_id" + w, args).fetchone()[0]
    rows = ctx.conn.execute(LISTING_SELECT + w + f" ORDER BY {order} LIMIT ? OFFSET ?", args + [limit, offset])
    return {"items": [listing_dict(r) for r in rows], "total": total, "offset": offset, "limit": limit}


@route("GET", r"/api/listings/(\d+)")
def api_listing(ctx, lid):
    r = ctx.conn.execute(LISTING_SELECT + " WHERE l.id=?", (int(lid),)).fetchone()
    if not r:
        raise ApiError(404, "E'lon topilmadi")
    is_owner = ctx.user and ctx.user["id"] == r["user_id"]
    is_admin = ctx.user and is_staff(ctx.user)
    if r["status"] != "active" and not (is_owner or is_admin):
        raise ApiError(404, "E'lon topilmadi")
    if not is_owner:
        ctx.conn.execute("UPDATE listings SET views=views+1 WHERE id=?", (r["id"],))
        ctx.conn.commit()
    d = listing_dict(r, full=True)
    seller_count = ctx.conn.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='active'",
                                    (r["user_id"],)).fetchone()[0]
    d["seller"]["listings"] = seller_count
    d["is_owner"] = bool(is_owner)
    # telefon faqat ro'yxatdan o'tganlarga ko'rinadi
    d["phone"] = r["phone"] if ctx.user else None
    if ctx.user:
        d["favorite"] = bool(ctx.conn.execute("SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?",
                                              (ctx.user["id"], r["id"])).fetchone())
    return d


def read_listing_fields(ctx, partial=False):
    b = ctx.body
    f = {}
    if not partial or "category" in b:
        f["category_id"] = get_category_id(ctx.conn, b.get("category"))
    if not partial or "title" in b:
        f["title"] = clean_str(b.get("title"), 80, required=True, field="Sarlavha")
    for key, n in (("breed", 40), ("age", 30), ("district", 40), ("description", 2000)):
        if not partial or key in b:
            f[key] = clean_str(b.get(key), n)
    if not partial or "heads" in b:
        f["heads"] = to_int(b.get("heads"), 1, 1, 100000)
    if not partial or "price" in b:
        f["price"] = to_int(b.get("price"), None, 0, 10**12)
        if f["price"] == 0:
            f["price"] = None
    if not partial or "region" in b:
        region = clean_str(b.get("region"), 40, required=True, field="Hudud")
        if region not in REGIONS:
            raise ApiError(400, "Hudud noto'g'ri")
        f["region"] = region
    if not partial or "phone" in b:
        phone = norm_phone(b.get("phone")) or ctx.user["phone"]
        f["phone"] = phone
    for key in ("urgent", "vet_doc"):
        if not partial or key in b:
            f[key] = 1 if b.get(key) in (True, 1, "1", "true", "on") else 0
    return f


@route("POST", r"/api/listings", auth=True)
def api_listing_create(ctx):
    f = read_listing_fields(ctx)
    imgs = ctx.body.get("images") or []
    if not isinstance(imgs, list):
        raise ApiError(400, "Rasmlar ro'yxat bo'lishi kerak")
    if len(imgs) > MAX_IMAGES:
        raise ApiError(400, f"Ko'pi bilan {MAX_IMAGES} ta rasm")
    today = ctx.conn.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND created_at>?",
                             (ctx.user["id"], now() - DAY)).fetchone()[0]
    if today >= 20:
        raise ApiError(429, "Bir kunda 20 tadan ortiq e'lon joylab bo'lmaydi")
    c = ctx.conn
    cat_slug = c.execute("SELECT slug FROM categories WHERE id=?", (f["category_id"],)).fetchone()["slug"]
    price = listing_price(c, cat_slug)
    staff = is_staff(ctx.user)
    # Do'kon tekshiruvchisi (Google/Apple) xarid qila olmaydi — uning e'lonlari to'lovsiz, lekin moderatsiyadan o'tadi
    reviewer = bool(REVIEW_PHONE and REVIEW_CODE and ctx.user["phone"] == norm_phone(REVIEW_PHONE))
    needs_pay = setting_int(c, "paid_listings") == 1 and price > 0 and not staff and not reviewer
    used_free = False
    if needs_pay and (ctx.user["free_used"] or 0) < setting_int(c, "free_listings"):
        needs_pay, used_free = False, True
    urls = [save_image(x) for x in imgs]
    t = now()
    if needs_pay:
        status = "unpaid"
    else:
        status = "active" if (AUTO_APPROVE or staff) else "pending"
    expires = t + setting_int(c, "listing_days") * DAY if status == "active" else None
    cols = list(f.keys()) + ["user_id", "images", "status", "created_at", "updated_at", "paid", "expires_at"]
    vals = list(f.values()) + [ctx.user["id"], json.dumps(urls), status, t, t, 0 if needs_pay else 1, expires]
    cur = c.execute(f"INSERT INTO listings({','.join(cols)}) VALUES({','.join('?' * len(cols))})", vals)
    lid = cur.lastrowid
    if used_free:
        c.execute("UPDATE users SET free_used=free_used+1 WHERE id=?", (ctx.user["id"],))
    order = None
    if needs_pay:
        order = create_order(c, ctx.user["id"], lid, "listing", price)
    track(c, "listing", ctx.user["id"], platform=str(ctx.body.get("platform") or "")[:16])
    c.commit()
    if status == "pending":
        notify_admin(f"🆕 Yangi e'lon moderatsiyada: #{lid} «{f['title']}» ({f['region']})")
    r = c.execute(LISTING_SELECT + " WHERE l.id=?", (lid,)).fetchone()
    d = listing_dict(r, full=True)
    d["order"] = order_dict(c, order) if order else None
    return d


# ---- buyurtmalar va to'lovlar

def payment_providers():
    out = []
    if PAYME_MERCHANT_ID and PAYME_KEY:
        out.append("payme")
    if CLICK_SERVICE_ID and CLICK_MERCHANT_ID and CLICK_SECRET_KEY:
        out.append("click")
    if DEV and not out:
        out.append("dev")        # sinov: to'lovni taqlid qilish
    return out


def create_order(conn, user_id, listing_id, kind, amount):
    # shu e'lon uchun to'lanmagan buyurtma bo'lsa — o'shani qaytaramiz
    old = conn.execute("SELECT * FROM orders WHERE listing_id=? AND kind=? AND status='new' ORDER BY id DESC LIMIT 1",
                       (listing_id, kind)).fetchone()
    if old and old["amount"] == amount:
        return old
    if old:
        busy = conn.execute("SELECT 1 FROM payme_tx WHERE order_id=? AND state=1", (old["id"],)).fetchone()
        if not busy:
            conn.execute("UPDATE orders SET status='cancelled' WHERE id=?", (old["id"],))
    cur = conn.execute("INSERT INTO orders(user_id,listing_id,kind,amount,created_at) VALUES(?,?,?,?,?)",
                       (user_id, listing_id, kind, amount, now()))
    return conn.execute("SELECT * FROM orders WHERE id=?", (cur.lastrowid,)).fetchone()


def order_dict(conn, o):
    lst = conn.execute("SELECT id, title, status FROM listings WHERE id=?", (o["listing_id"],)).fetchone() \
        if o["listing_id"] else None
    d = {"id": o["id"], "kind": o["kind"], "amount": o["amount"], "status": o["status"], "provider": o["provider"],
         "created_at": o["created_at"], "paid_at": o["paid_at"],
         "listing": {"id": lst["id"], "title": lst["title"], "status": lst["status"]} if lst else None}
    if o["status"] == "new":
        d["pay"] = pay_links(o)
    return d


def pay_links(o):
    ret = (SITE_URL or "") + f"/pay/return?order={o['id']}"
    links = {}
    if PAYME_MERCHANT_ID and PAYME_KEY:
        raw = f"m={PAYME_MERCHANT_ID};ac.order_id={o['id']};a={o['amount'] * 100};c={ret};l=uz"
        base = "https://test.paycom.uz/" if PAYME_TEST else "https://checkout.paycom.uz/"
        links["payme"] = base + base64.b64encode(raw.encode()).decode()
    if CLICK_SERVICE_ID and CLICK_MERCHANT_ID and CLICK_SECRET_KEY:
        q = {"service_id": CLICK_SERVICE_ID, "merchant_id": CLICK_MERCHANT_ID, "amount": f"{o['amount']}.00",
             "transaction_param": str(o["id"]), "return_url": ret}
        if CLICK_MERCHANT_USER_ID:
            q["merchant_user_id"] = CLICK_MERCHANT_USER_ID
        links["click"] = "https://my.click.uz/services/pay?" + urllib.parse.urlencode(q)
    return links


def fulfil_order(conn, order_id, provider):
    """To'lov tasdiqlanganda chaqiriladi (bir marta)."""
    o = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not o or o["status"] == "paid":
        return
    t = now()
    conn.execute("UPDATE orders SET status='paid', provider=?, paid_at=? WHERE id=?", (provider, t, order_id))
    lst = conn.execute("SELECT * FROM listings WHERE id=?", (o["listing_id"],)).fetchone() if o["listing_id"] else None
    days = setting_int(conn, "listing_days")
    if lst:
        if o["kind"] == "renew":
            base = max(t, lst["expires_at"] or 0)
            st = "active" if lst["status"] in ("active", "expired", "archived", "sold") else lst["status"]
            conn.execute("UPDATE listings SET status=?, expires_at=?, paid=1, updated_at=? WHERE id=?",
                         (st, base + days * DAY, t, lst["id"]))
        elif lst["status"] == "unpaid":
            st = "active" if AUTO_APPROVE else "pending"
            conn.execute("UPDATE listings SET status=?, paid=1, expires_at=?, updated_at=? WHERE id=?",
                         (st, t + days * DAY if st == "active" else None, t, lst["id"]))
    track(conn, "payment", o["user_id"], value=o["amount"], platform=provider)
    notify_admin(f"💰 To'lov: {o['amount']:,} so'm ({provider}), buyurtma #{o['id']}"
                 + (f", e'lon #{lst['id']} «{lst['title']}» moderatsiyada" if lst else ""))


def unfulfil_order(conn, order_id):
    """To'lov bekor qilinganda (Payme CancelTransaction state 2 -> -2)."""
    o = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not o:
        return
    conn.execute("UPDATE orders SET status='cancelled' WHERE id=?", (order_id,))
    if o["listing_id"] and o["kind"] == "listing":
        conn.execute("UPDATE listings SET status='unpaid', paid=0 WHERE id=? AND status IN ('pending','active','rejected')",
                     (o["listing_id"],))
    notify_admin(f"↩️ To'lov bekor qilindi: buyurtma #{order_id}, {o['amount']:,} so'm")


@route("POST", r"/api/listings/(\d+)/pay", auth=True)
def api_listing_pay(ctx, lid):
    """To'lanmagan e'lon uchun buyurtma (yoki muddatini uzaytirish)."""
    r = own_listing(ctx, lid)
    cat = ctx.conn.execute("SELECT slug FROM categories WHERE id=?", (r["category_id"],)).fetchone()["slug"]
    price = listing_price(ctx.conn, cat)
    if r["status"] == "unpaid":
        kind = "listing"
    elif r["status"] in ("expired", "archived", "active", "sold") and r["paid"]:
        kind = "renew"
    else:
        raise ApiError(400, "Bu e'lon uchun to'lov kerak emas")
    if price <= 0:
        raise ApiError(400, "Bu kategoriyada e'lon bepul")
    o = create_order(ctx.conn, ctx.user["id"], r["id"], kind, price)
    ctx.conn.commit()
    return order_dict(ctx.conn, o)


@route("GET", r"/api/orders/(\d+)", auth=True)
def api_order(ctx, oid):
    o = ctx.conn.execute("SELECT * FROM orders WHERE id=?", (int(oid),)).fetchone()
    if not o or (o["user_id"] != ctx.user["id"] and not is_staff(ctx.user)):
        raise ApiError(404, "Buyurtma topilmadi")
    return order_dict(ctx.conn, o)


@route("GET", r"/api/my/orders", auth=True)
def api_my_orders(ctx):
    rows = ctx.conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 100", (ctx.user["id"],))
    return {"items": [order_dict(ctx.conn, o) for o in rows.fetchall()]}


@route("POST", r"/api/orders/(\d+)/dev-pay", auth=True)
def api_order_dev_pay(ctx, oid):
    """Faqat sinov rejimida va haqiqiy to'lov tizimi ulanmaganda: to'lovni taqlid qiladi."""
    if not DEV or (PAYME_KEY or CLICK_SECRET_KEY):
        raise ApiError(403, "Sinov to'lovi o'chirilgan")
    o = ctx.conn.execute("SELECT * FROM orders WHERE id=? AND user_id=?", (int(oid), ctx.user["id"])).fetchone()
    if not o:
        raise ApiError(404, "Buyurtma topilmadi")
    fulfil_order(ctx.conn, o["id"], "dev")
    ctx.conn.commit()
    return order_dict(ctx.conn, ctx.conn.execute("SELECT * FROM orders WHERE id=?", (o["id"],)).fetchone())


@route("POST", r"/api/listings/(\d+)/contact")
def api_listing_contact(ctx, lid):
    """Sotuvchi raqami ko'rilganda/qo'ng'iroq bosilganda (statistika uchun)."""
    limit(f"contact:{ctx.ip}", 60, 600)
    ctx.conn.execute("UPDATE listings SET contacts=contacts+1 WHERE id=?", (int(lid),))
    track(ctx.conn, "contact", ctx.user["id"] if ctx.user else None, path=f"/e/{int(lid)}")
    ctx.conn.commit()
    return {"ok": True}


def own_listing(ctx, lid):
    r = ctx.conn.execute("SELECT * FROM listings WHERE id=?", (int(lid),)).fetchone()
    if not r:
        raise ApiError(404, "E'lon topilmadi")
    if r["user_id"] != ctx.user["id"] and not is_staff(ctx.user):
        raise ApiError(403, "Bu e'lon sizniki emas")
    return r


@route("PATCH", r"/api/listings/(\d+)", auth=True)
def api_listing_update(ctx, lid):
    r = own_listing(ctx, lid)
    f = read_listing_fields(ctx, partial=True)
    # Egasi faqat "sold"/"archived"/qayta faollashtirish holatini o'zgartira oladi
    st = ctx.body.get("status")
    if st in ("sold", "archived") and r["status"] not in ("unpaid",):
        f["status"] = st
    elif st == "active" and r["status"] in ("sold", "archived", "expired"):
        if not r["expires_at"] or r["expires_at"] <= now():
            raise ApiError(402, "E'lon muddati tugagan. Qayta faollashtirish uchun to'lov qiling")
        f["status"] = "active"
    content_changed = any(k not in ("status",) for k in f)
    if content_changed and r["status"] in ("active", "rejected") and not is_staff(ctx.user) and not AUTO_APPROVE:
        f["status"] = "pending"   # tahrirlangan e'lon qayta moderatsiyaga
    if not f:
        raise ApiError(400, "O'zgartirish yo'q")
    f["updated_at"] = now()
    sets = ", ".join(f"{k}=?" for k in f)
    ctx.conn.execute(f"UPDATE listings SET {sets} WHERE id=?", list(f.values()) + [r["id"]])
    ctx.conn.commit()
    return listing_dict(ctx.conn.execute(LISTING_SELECT + " WHERE l.id=?", (r["id"],)).fetchone(), full=True)


@route("DELETE", r"/api/listings/(\d+)", auth=True)
def api_listing_delete(ctx, lid):
    r = own_listing(ctx, lid)
    delete_images(r["images"])
    ctx.conn.execute("DELETE FROM listings WHERE id=?", (r["id"],))
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/my/listings", auth=True)
def api_my_listings(ctx):
    rows = ctx.conn.execute(LISTING_SELECT + " WHERE l.user_id=? ORDER BY l.created_at DESC", (ctx.user["id"],))
    items = []
    for r in rows:
        d = listing_dict(r, full=True)
        d["phone"] = r["phone"]
        items.append(d)
    return {"items": items}


@route("POST", r"/api/listings/(\d+)/report", auth=True)
def api_report(ctx, lid):
    reason = clean_str(ctx.body.get("reason"), 300, required=True, field="Sabab")
    if not ctx.conn.execute("SELECT 1 FROM listings WHERE id=?", (int(lid),)).fetchone():
        raise ApiError(404, "E'lon topilmadi")
    ctx.conn.execute("INSERT INTO reports(listing_id,user_id,reason,created_at) VALUES(?,?,?,?)",
                     (int(lid), ctx.user["id"], reason, now()))
    ctx.conn.commit()
    return {"ok": True}


@route("POST", r"/api/listings/(\d+)/favorite", auth=True)
def api_favorite(ctx, lid):
    lid = int(lid)
    exists = ctx.conn.execute("SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?", (ctx.user["id"], lid)).fetchone()
    if exists:
        ctx.conn.execute("DELETE FROM favorites WHERE user_id=? AND listing_id=?", (ctx.user["id"], lid))
    else:
        if not ctx.conn.execute("SELECT 1 FROM listings WHERE id=?", (lid,)).fetchone():
            raise ApiError(404, "E'lon topilmadi")
        ctx.conn.execute("INSERT INTO favorites(user_id,listing_id,created_at) VALUES(?,?,?)", (ctx.user["id"], lid, now()))
    ctx.conn.commit()
    return {"favorite": not exists}


@route("GET", r"/api/my/favorites", auth=True)
def api_my_favorites(ctx):
    rows = ctx.conn.execute(LISTING_SELECT + " JOIN favorites f ON f.listing_id=l.id WHERE f.user_id=? AND l.status='active' "
                            "ORDER BY f.created_at DESC", (ctx.user["id"],))
    return {"items": [listing_dict(r) for r in rows]}


# ---- xaridor so'rovlari ("Qidiryapman")

@route("GET", r"/api/requests")
def api_requests(ctx):
    where, args = ["r.status='active'"], []
    if ctx.q("category"):
        where.append("c.slug=?"); args.append(ctx.q("category"))
    limit = to_int(ctx.q("limit"), 12, 1, 50)
    rows = ctx.conn.execute(f"""
        SELECT r.*, c.slug AS cat_slug, c.name AS cat_name, c.icon AS cat_icon, u.name AS user_name, u.phone AS user_phone
        FROM requests r JOIN categories c ON c.id=r.category_id JOIN users u ON u.id=r.user_id
        WHERE {' AND '.join(where)} ORDER BY r.created_at DESC LIMIT ?""", args + [limit])
    items = []
    for r in rows:
        items.append({
            "id": r["id"], "text": r["text"], "region": r["region"], "budget": r["budget"],
            "category": r["cat_slug"], "category_name": r["cat_name"], "icon": r["cat_icon"],
            "user_name": r["user_name"], "created_at": r["created_at"], "user_id": r["user_id"],
            "phone": r["user_phone"] if ctx.user else None,
        })
    return {"items": items}


@route("POST", r"/api/requests", auth=True)
def api_request_create(ctx):
    cat_id = get_category_id(ctx.conn, ctx.body.get("category"))
    text = clean_str(ctx.body.get("text"), 300, required=True, field="Nima qidiryapsiz")
    region = clean_str(ctx.body.get("region"), 40)
    if region and region not in REGIONS:
        raise ApiError(400, "Hudud noto'g'ri")
    budget = to_int(ctx.body.get("budget"), None, 0, 10**12) or None
    cur = ctx.conn.execute("INSERT INTO requests(user_id,category_id,text,region,budget,created_at) VALUES(?,?,?,?,?,?)",
                           (ctx.user["id"], cat_id, text, region, budget, now()))
    ctx.conn.commit()
    return {"id": cur.lastrowid, "ok": True}


@route("DELETE", r"/api/requests/(\d+)", auth=True)
def api_request_delete(ctx, rid):
    r = ctx.conn.execute("SELECT * FROM requests WHERE id=?", (int(rid),)).fetchone()
    if not r:
        raise ApiError(404, "So'rov topilmadi")
    if r["user_id"] != ctx.user["id"] and not is_staff(ctx.user):
        raise ApiError(403, "Bu so'rov sizniki emas")
    ctx.conn.execute("DELETE FROM requests WHERE id=?", (r["id"],))
    ctx.conn.commit()
    return {"ok": True}


# ---- chat

@route("GET", r"/api/conversations", auth=True)
def api_conversations(ctx):
    uid = ctx.user["id"]
    rows = ctx.conn.execute("""
        SELECT m.listing_id,
               CASE WHEN m.sender_id=? THEN m.receiver_id ELSE m.sender_id END AS other_id,
               MAX(m.id) AS last_id,
               SUM(CASE WHEN m.receiver_id=? AND m.is_read=0 THEN 1 ELSE 0 END) AS unread
        FROM messages m WHERE m.sender_id=? OR m.receiver_id=?
        GROUP BY m.listing_id, other_id ORDER BY last_id DESC LIMIT 100""", (uid, uid, uid, uid)).fetchall()
    out = []
    for r in rows:
        last = ctx.conn.execute("SELECT text, created_at, sender_id FROM messages WHERE id=?", (r["last_id"],)).fetchone()
        other = ctx.conn.execute("SELECT id, name, phone FROM users WHERE id=?", (r["other_id"],)).fetchone()
        lst = ctx.conn.execute("SELECT id, title, images FROM listings WHERE id=?", (r["listing_id"],)).fetchone()
        if not (other and lst):
            continue
        out.append({
            "listing_id": lst["id"], "listing_title": lst["title"],
            "listing_image": (json.loads(lst["images"]) or [None])[0],
            "other": {"id": other["id"], "name": other["name"] or other["phone"][-4:].rjust(9, "•")},
            "last_text": last["text"], "last_at": last["created_at"], "last_mine": last["sender_id"] == uid,
            "unread": r["unread"],
        })
    return {"items": out}


@route("GET", r"/api/messages", auth=True)
def api_messages(ctx):
    lid = to_int(ctx.q("listing_id"), 0)
    other = to_int(ctx.q("with"), 0)
    uid = ctx.user["id"]
    lst = ctx.conn.execute("SELECT id, user_id, title FROM listings WHERE id=?", (lid,)).fetchone()
    if not lst:
        raise ApiError(404, "E'lon topilmadi")
    if not other:
        other = lst["user_id"]
    after = to_int(ctx.q("after"), 0)
    rows = ctx.conn.execute("""
        SELECT id, sender_id, text, created_at FROM messages
        WHERE listing_id=? AND id>? AND ((sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?))
        ORDER BY id ASC LIMIT 500""", (lid, after, uid, other, other, uid)).fetchall()
    ctx.conn.execute("UPDATE messages SET is_read=1 WHERE listing_id=? AND sender_id=? AND receiver_id=?",
                     (lid, other, uid))
    ctx.conn.commit()
    ou = ctx.conn.execute("SELECT id, name FROM users WHERE id=?", (other,)).fetchone()
    return {
        "listing": {"id": lst["id"], "title": lst["title"]},
        "other": {"id": ou["id"], "name": ou["name"]} if ou else None,
        "blocked": block_state(ctx.conn, uid, other),
        "items": [{"id": r["id"], "mine": r["sender_id"] == uid, "text": r["text"], "created_at": r["created_at"]} for r in rows],
    }


def block_state(conn, me, other):
    rows = conn.execute("SELECT blocker_id FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)",
                        (me, other, other, me)).fetchall()
    ids = {r["blocker_id"] for r in rows}
    return {"by_me": me in ids, "by_them": other in ids}


@route("POST", r"/api/users/(\d+)/block", auth=True)
def api_block(ctx, uid):
    """Foydalanuvchini bloklash / blokdan chiqarish: bloklangan odam sizga yoza olmaydi (siz ham unga)."""
    uid = int(uid)
    if uid == ctx.user["id"]:
        raise ApiError(400, "O'zingizni bloklab bo'lmaydi")
    if not ctx.conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
        raise ApiError(404, "Foydalanuvchi topilmadi")
    if ctx.body.get("blocked", True):
        ctx.conn.execute("INSERT OR IGNORE INTO blocks(blocker_id,blocked_id,created_at) VALUES(?,?,?)",
                         (ctx.user["id"], uid, now()))
    else:
        ctx.conn.execute("DELETE FROM blocks WHERE blocker_id=? AND blocked_id=?", (ctx.user["id"], uid))
    ctx.conn.commit()
    return {"ok": True, "blocked": block_state(ctx.conn, ctx.user["id"], uid)}


@route("POST", r"/api/users/(\d+)/report", auth=True)
def api_report_user(ctx, uid):
    """Chatdagi foydalanuvchi ustidan shikoyat — admin panelning "Shikoyatlar" bo'limiga tushadi."""
    uid = int(uid)
    if uid == ctx.user["id"]:
        raise ApiError(400, "O'zingiz ustidan shikoyat qilib bo'lmaydi")
    reason = clean_str(ctx.body.get("reason"), 300, required=True, field="Sabab")
    lid = to_int(ctx.body.get("listing_id"), 0)
    talked = ctx.conn.execute("""SELECT 1 FROM messages WHERE listing_id=? AND
        ((sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)) LIMIT 1""",
                              (lid, uid, ctx.user["id"], ctx.user["id"], uid)).fetchone()
    if not talked:
        raise ApiError(400, "Faqat yozishgan foydalanuvchingiz ustidan shikoyat qilish mumkin")
    ctx.conn.execute("INSERT INTO reports(listing_id,user_id,reason,created_at,reported_user_id) VALUES(?,?,?,?,?)",
                     (lid, ctx.user["id"], reason, now(), uid))
    ctx.conn.commit()
    notify_admin(f"🚩 Chatda foydalanuvchi ustidan shikoyat: {reason}")
    return {"ok": True}


@route("POST", r"/api/messages", auth=True)
def api_message_send(ctx):
    lid = to_int(ctx.body.get("listing_id"), 0)
    text = clean_str(ctx.body.get("text"), 1000, required=True, field="Xabar")
    lst = ctx.conn.execute("SELECT id, user_id FROM listings WHERE id=?", (lid,)).fetchone()
    if not lst:
        raise ApiError(404, "E'lon topilmadi")
    to = to_int(ctx.body.get("to"), 0) or lst["user_id"]
    if to == ctx.user["id"]:
        raise ApiError(400, "O'zingizga xabar yozib bo'lmaydi")
    # sotuvchi bo'lmagan kishi faqat sotuvchiga yoza oladi
    if ctx.user["id"] != lst["user_id"] and to != lst["user_id"]:
        raise ApiError(403, "Faqat sotuvchiga yozish mumkin")
    if not ctx.conn.execute("SELECT 1 FROM users WHERE id=?", (to,)).fetchone():
        raise ApiError(404, "Foydalanuvchi topilmadi")
    b = block_state(ctx.conn, ctx.user["id"], to)
    if b["by_me"]:
        raise ApiError(403, "Siz bu foydalanuvchini bloklagansiz. Yozish uchun blokdan chiqaring")
    if b["by_them"]:
        raise ApiError(403, "Bu foydalanuvchiga xabar yuborib bo'lmaydi")
    cur = ctx.conn.execute("INSERT INTO messages(listing_id,sender_id,receiver_id,text,created_at) VALUES(?,?,?,?,?)",
                           (lid, ctx.user["id"], to, text, now()))
    ctx.conn.commit()
    return {"id": cur.lastrowid, "mine": True, "text": text, "created_at": now(), "to": to}


# ---- admin

@route("GET", r"/api/admin/stats", admin=True)
def api_admin_stats(ctx):
    c = ctx.conn
    by = {r["status"]: r["n"] for r in c.execute("SELECT status, COUNT(*) n FROM listings GROUP BY status")}
    return {
        "listings": by, "users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "reports": c.execute("SELECT COUNT(*) FROM reports WHERE resolved=0").fetchone()[0],
        "requests": c.execute("SELECT COUNT(*) FROM requests").fetchone()[0],
        "messages": c.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
    }


@route("GET", r"/api/admin/listings", admin=True)
def api_admin_listings(ctx):
    st = ctx.q("status", "pending")
    where, args = [], []
    if st in LISTING_STATUSES:
        where.append("l.status=?"); args.append(st)
    q = ctx.q("q", "").strip()
    if q:
        where.append("(l.title LIKE ? OR u.phone LIKE ? OR u.name LIKE ?)"); args += [f"%{q}%"] * 3
    w = (" WHERE " + " AND ".join(where)) if where else ""
    rows = ctx.conn.execute(LISTING_SELECT + w + " ORDER BY l.created_at DESC LIMIT 200", args)
    items = []
    for r in rows:
        d = listing_dict(r, full=True)
        d["phone"] = r["phone"]
        items.append(d)
    return {"items": items}


@route("POST", r"/api/admin/listings/(\d+)/status", admin=True)
def api_admin_set_status(ctx, lid):
    st = ctx.body.get("status")
    if st not in LISTING_STATUSES:
        raise ApiError(400, "Holat noto'g'ri")
    reason = clean_str(ctx.body.get("reason"), 300)
    r = ctx.conn.execute("SELECT * FROM listings WHERE id=?", (int(lid),)).fetchone()
    if not r:
        raise ApiError(404, "E'lon topilmadi")
    expires = r["expires_at"]
    if st == "active" and (not expires or expires <= now()):
        expires = now() + setting_int(ctx.conn, "listing_days") * DAY
    ctx.conn.execute("UPDATE listings SET status=?, reject_reason=?, updated_at=?, expires_at=? WHERE id=?",
                     (st, reason if st == "rejected" else "", now(), expires, r["id"]))
    audit(ctx.conn, ctx.user, f"listing:{st}", r["id"], reason)
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/admin/reports", admin=True)
def api_admin_reports(ctx):
    rows = ctx.conn.execute("""
        SELECT r.*, l.title, u.name AS user_name, u.phone AS user_phone,
               ru.name AS reported_name, ru.phone AS reported_phone, ru.blocked AS reported_blocked FROM reports r
        JOIN listings l ON l.id=r.listing_id JOIN users u ON u.id=r.user_id
        LEFT JOIN users ru ON ru.id=r.reported_user_id
        WHERE r.resolved=0 ORDER BY r.created_at DESC LIMIT 200""")
    return {"items": [dict(r) for r in rows]}


@route("POST", r"/api/admin/reports/(\d+)/resolve", admin=True)
def api_admin_resolve(ctx, rid):
    ctx.conn.execute("UPDATE reports SET resolved=1 WHERE id=?", (int(rid),))
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/admin/users", admin=True)
def api_admin_users(ctx):
    q = ctx.q("q", "").strip()
    args, w = [], ""
    if q:
        w = " WHERE u.phone LIKE ? OR u.name LIKE ?"; args = [f"%{q}%"] * 2
    rows = ctx.conn.execute(f"""
        SELECT u.*, (SELECT COUNT(*) FROM listings l WHERE l.user_id=u.id) AS listings
        FROM users u{w} ORDER BY u.created_at DESC LIMIT 300""", args)
    out = []
    for r in rows:
        d = user_dict(r)
        d["blocked"] = bool(r["blocked"]); d["listings"] = r["listings"]
        out.append(d)
    return {"items": out}


@route("POST", r"/api/admin/users/(\d+)", admin=True)
def api_admin_user_update(ctx, uid):
    f = {}
    if "verified" in ctx.body:
        f["verified"] = 1 if ctx.body["verified"] else 0
    if "blocked" in ctx.body:
        f["blocked"] = 1 if ctx.body["blocked"] else 0
    if "role" in ctx.body:
        if not is_admin_user(ctx.user):
            raise ApiError(403, "Rolni faqat admin o'zgartiradi")
        if ctx.body["role"] not in ("", "moderator", "admin"):
            raise ApiError(400, "Rol noto'g'ri")
        f["role"] = ctx.body["role"]
    if not f:
        raise ApiError(400, "O'zgartirish yo'q")
    if int(uid) == ctx.user["id"] and (f.get("blocked") or "role" in f):
        raise ApiError(400, "O'zingizni bloklay yoki rolingizni o'zgartira olmaysiz")
    ctx.conn.execute(f"UPDATE users SET {', '.join(k + '=?' for k in f)} WHERE id=?", list(f.values()) + [int(uid)])
    if f.get("blocked"):
        ctx.conn.execute("DELETE FROM sessions WHERE user_id=?", (int(uid),))
        ctx.conn.execute("UPDATE listings SET status='archived' WHERE user_id=? AND status IN ('active','pending')", (int(uid),))
    audit(ctx.conn, ctx.user, "user:update", uid, json.dumps(f))
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/admin/dashboard", admin=True)
def api_admin_dashboard(ctx):
    """Real statistika: kunlik tashrif, ro'yxatdan o'tish, e'lon, to'lov, daromad."""
    c = ctx.conn
    days = to_int(ctx.q("days"), 30, 7, 365)
    t = now()
    day_list = [tz_day(t - i * DAY) for i in range(days - 1, -1, -1)]
    since = day_list[0]

    def series(sql, args=()):
        m = {r[0]: r[1] for r in c.execute(sql, args)}
        return [m.get(d, 0) or 0 for d in day_list]
    visitors = series("SELECT day, COUNT(DISTINCT vid) FROM events WHERE kind='view' AND day>=? GROUP BY day", (since,))
    views = series("SELECT day, COUNT(*) FROM events WHERE kind='view' AND day>=? GROUP BY day", (since,))
    signups = series("SELECT day, COUNT(*) FROM events WHERE kind='signup' AND day>=? GROUP BY day", (since,))
    listings = series("SELECT day, COUNT(*) FROM events WHERE kind='listing' AND day>=? GROUP BY day", (since,))
    revenue = series("SELECT day, SUM(value) FROM events WHERE kind='payment' AND platform!='dev' AND day>=? GROUP BY day", (since,))
    payments = series("SELECT day, COUNT(*) FROM events WHERE kind='payment' AND platform!='dev' AND day>=? GROUP BY day", (since,))
    contacts = series("SELECT day, COUNT(*) FROM events WHERE kind='contact' AND day>=? GROUP BY day", (since,))
    one = lambda sql, a=(): c.execute(sql, a).fetchone()[0] or 0  # noqa: E731
    today = tz_day(t)
    by_status = {r["status"]: r["n"] for r in c.execute("SELECT status, COUNT(*) n FROM listings GROUP BY status")}
    top_cats = [dict(r) for r in c.execute("""
        SELECT c.name, c.icon, COUNT(l.id) AS n FROM categories c LEFT JOIN listings l
        ON l.category_id=c.id AND l.status='active' GROUP BY c.id ORDER BY n DESC""")]
    top_regions = [dict(r) for r in c.execute("""
        SELECT region, COUNT(*) AS n FROM listings WHERE status='active' GROUP BY region ORDER BY n DESC LIMIT 8""")]
    platforms = [dict(r) for r in c.execute("""
        SELECT platform, COUNT(DISTINCT vid) AS n FROM events WHERE kind='view' AND day>=? GROUP BY platform ORDER BY n DESC""",
                                           (since,))]
    return {
        "days": day_list,
        "series": {"visitors": visitors, "views": views, "signups": signups, "listings": listings,
                   "revenue": revenue, "payments": payments, "contacts": contacts},
        "totals": {
            "users": one("SELECT COUNT(*) FROM users"),
            "users_today": one("SELECT COUNT(*) FROM events WHERE kind='signup' AND day=?", (today,)),
            "dau": one("SELECT COUNT(DISTINCT vid) FROM events WHERE kind='view' AND day=?", (today,)),
            "mau": one("SELECT COUNT(DISTINCT vid) FROM events WHERE kind='view' AND ts>?", (t - 30 * DAY,)),
            "active_users_30d": one("SELECT COUNT(*) FROM users WHERE last_seen>?", (t - 30 * DAY,)),
            "revenue_total": one("SELECT SUM(amount) FROM orders WHERE status='paid' AND provider NOT IN ('dev','admin')"),
            "revenue_month": one("SELECT SUM(amount) FROM orders WHERE status='paid' AND provider NOT IN ('dev','admin') AND paid_at>?",
                                 (t - 30 * DAY,)),
            "revenue_today": one("SELECT SUM(value) FROM events WHERE kind='payment' AND platform!='dev' AND day=?", (today,)),
            "orders_paid": one("SELECT COUNT(*) FROM orders WHERE status='paid'"),
            "orders_unpaid": one("SELECT COUNT(*) FROM orders WHERE status='new'"),
            "listings": by_status,
            "reports": one("SELECT COUNT(*) FROM reports WHERE resolved=0"),
            "messages": one("SELECT COUNT(*) FROM messages"),
            "requests": one("SELECT COUNT(*) FROM requests WHERE status='active'"),
            "sms_today": one("SELECT COUNT(*) FROM sms_codes WHERE created_at>?", (t - DAY,)),
        },
        "top_categories": top_cats, "top_regions": top_regions, "platforms": platforms,
        "config": {"payments": payment_providers(), "sms": sms_configured(), "telegram_login": bool(TG_LOGIN_BOT_TOKEN),
                   "admin_alerts": bool(TG_ADMIN_BOT_TOKEN and TG_ADMIN_CHAT_ID), "dev": DEV, "site_url": SITE_URL},
    }


@route("GET", r"/api/admin/orders", admin=True)
def api_admin_orders(ctx):
    st = ctx.q("status", "")
    where, args = [], []
    if st in ("new", "paid", "cancelled"):
        where.append("o.status=?"); args.append(st)
    w = (" WHERE " + " AND ".join(where)) if where else ""
    rows = ctx.conn.execute(f"""
        SELECT o.*, u.name AS user_name, u.phone AS user_phone, l.title AS listing_title
        FROM orders o LEFT JOIN users u ON u.id=o.user_id LEFT JOIN listings l ON l.id=o.listing_id
        {w} ORDER BY o.id DESC LIMIT 300""", args)
    return {"items": [dict(r) for r in rows]}


@route("POST", r"/api/admin/orders/(\d+)/mark-paid", admin=True)
def api_admin_order_paid(ctx, oid):
    """Naqd/bank o'tkazmasi orqali to'langanini qo'lda tasdiqlash (faqat admin)."""
    if not is_admin_user(ctx.user):
        raise ApiError(403, "Faqat admin")
    o = ctx.conn.execute("SELECT * FROM orders WHERE id=?", (int(oid),)).fetchone()
    if not o or o["status"] != "new":
        raise ApiError(400, "Buyurtma to'lanmagan holatda emas")
    fulfil_order(ctx.conn, o["id"], "admin")
    audit(ctx.conn, ctx.user, "order:mark-paid", o["id"])
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/admin/settings", admin=True)
def api_admin_settings(ctx):
    rows = {r["key"]: r["value"] for r in ctx.conn.execute("SELECT key, value FROM settings")}
    return {"settings": {k: rows.get(k, v) for k, v in SETTINGS_DEFAULTS.items()}}


@route("POST", r"/api/admin/settings", admin=True)
def api_admin_settings_save(ctx):
    if not is_admin_user(ctx.user):
        raise ApiError(403, "Sozlamalarni faqat admin o'zgartiradi")
    changed = {}
    for k, v in (ctx.body.get("settings") or {}).items():
        if k not in SETTINGS_DEFAULTS:
            continue
        v = str(v).strip()
        if k.startswith("price_") or k in ("free_listings", "listing_days"):
            v = str(to_int(v, 0, 0, 100_000_000))
        elif k in ("paid_listings", "maintenance"):
            v = "1" if v in ("1", "true", "True") else "0"
        ctx.conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
        changed[k] = v
    audit(ctx.conn, ctx.user, "settings", "", json.dumps(changed, ensure_ascii=False))
    ctx.conn.commit()
    return api_admin_settings(ctx)


@route("GET", r"/api/admin/audit", admin=True)
def api_admin_audit(ctx):
    rows = ctx.conn.execute("""SELECT a.*, u.name AS admin_name, u.phone AS admin_phone FROM audit_log a
                               LEFT JOIN users u ON u.id=a.admin_id ORDER BY a.id DESC LIMIT 300""")
    return {"items": [dict(r) for r in rows]}


# --------------------------------------------------------------------------- Payme (Merchant API, JSON-RPC)

PAYME_TIMEOUT_MS = 12 * 3600 * 1000


class PaymeError(Exception):
    MSG = {
        -32504: ("Avtorizatsiya xatosi", "Ошибка авторизации", "Authorization error"),
        -32300: ("Faqat POST", "Только POST", "Only POST"),
        -32700: ("JSON xato", "Ошибка JSON", "Parse error"),
        -32600: ("So'rov noto'g'ri", "Неверный запрос", "Invalid request"),
        -32601: ("Metod topilmadi", "Метод не найден", "Method not found"),
        -31001: ("Summa noto'g'ri", "Неверная сумма", "Incorrect amount"),
        -31003: ("Tranzaksiya topilmadi", "Транзакция не найдена", "Transaction not found"),
        -31007: ("Bekor qilib bo'lmaydi", "Невозможно отменить", "Unable to cancel"),
        -31008: ("Amalni bajarib bo'lmaydi", "Невозможно выполнить операцию", "Unable to perform"),
        -31050: ("Buyurtma topilmadi", "Заказ не найден", "Order not found"),
        -31051: ("Buyurtma band (boshqa tranzaksiya)", "Заказ ожидает оплаты", "Order is busy"),
        -31052: ("Buyurtma allaqachon to'langan", "Заказ уже оплачен", "Order already paid"),
    }

    def __init__(self, code, data=None):
        super().__init__(code)
        self.code, self.data = code, data

    def body(self):
        uz, ru, en = self.MSG.get(self.code, ("Xato", "Ошибка", "Error"))
        e = {"code": self.code, "message": {"uz": uz, "ru": ru, "en": en}}
        if self.data:
            e["data"] = self.data
        return e


def payme_auth_ok(header):
    if not (PAYME_KEY and header.startswith("Basic ")):
        return False
    try:
        login, _, pw = base64.b64decode(header[6:]).decode().partition(":")
    except Exception:  # noqa: BLE001
        return False
    return login == "Paycom" and hmac.compare_digest(pw, PAYME_KEY)


def payme_order(conn, params, check_amount=True):
    acc = params.get("account") or {}
    oid = to_int(acc.get("order_id"), 0)
    o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        raise PaymeError(-31050, "order_id")
    if check_amount and to_int(params.get("amount"), -1) != o["amount"] * 100:
        raise PaymeError(-31001)
    if o["status"] == "paid":
        raise PaymeError(-31052, "order_id")
    if o["status"] == "cancelled":
        raise PaymeError(-31050, "order_id")
    return o


def payme_tx_res(tx, *fields):
    return {f: (str(tx["order_id"]) if f == "transaction" else tx[f]) for f in fields}


def payme_handle(conn, method, params):
    ms = int(time.time() * 1000)
    if method == "CheckPerformTransaction":
        o = payme_order(conn, params)
        res = {"allow": True}
        if PAYME_MXIK:
            item = {"title": "E'lon joylashtirish xizmati" if o["kind"] == "listing" else "E'lon muddatini uzaytirish",
                    "price": o["amount"] * 100, "count": 1, "code": PAYME_MXIK, "vat_percent": 0}
            if PAYME_PACKAGE_CODE:
                item["package_code"] = PAYME_PACKAGE_CODE
            res["detail"] = {"receipt_type": 0, "items": [item]}
        return res

    if method == "CreateTransaction":
        tid = str(params.get("id") or "")
        tx = conn.execute("SELECT * FROM payme_tx WHERE id=?", (tid,)).fetchone()
        if tx:
            if tx["state"] != 1:
                raise PaymeError(-31008)
            if ms - tx["create_time"] > PAYME_TIMEOUT_MS:
                conn.execute("UPDATE payme_tx SET state=-1, reason=4, cancel_time=? WHERE id=?", (ms, tid))
                conn.commit()
                raise PaymeError(-31008)
            return {"create_time": tx["create_time"], "transaction": str(tx["order_id"]), "state": 1}
        o = payme_order(conn, params)
        busy = conn.execute("SELECT 1 FROM payme_tx WHERE order_id=? AND state=1", (o["id"],)).fetchone()
        if busy:
            raise PaymeError(-31051, "order_id")
        conn.execute("INSERT INTO payme_tx(id,order_id,amount,state,payme_time,create_time) VALUES(?,?,?,1,?,?)",
                     (tid, o["id"], o["amount"] * 100, to_int(params.get("time"), ms), ms))
        conn.commit()
        return {"create_time": ms, "transaction": str(o["id"]), "state": 1}

    if method == "PerformTransaction":
        tid = str(params.get("id") or "")
        tx = conn.execute("SELECT * FROM payme_tx WHERE id=?", (tid,)).fetchone()
        if not tx:
            raise PaymeError(-31003)
        if tx["state"] == 2:
            return {"transaction": str(tx["order_id"]), "perform_time": tx["perform_time"], "state": 2}
        if tx["state"] != 1:
            raise PaymeError(-31008)
        if ms - tx["create_time"] > PAYME_TIMEOUT_MS:
            conn.execute("UPDATE payme_tx SET state=-1, reason=4, cancel_time=? WHERE id=?", (ms, tid))
            conn.commit()
            raise PaymeError(-31008)
        conn.execute("UPDATE payme_tx SET state=2, perform_time=? WHERE id=?", (ms, tid))
        fulfil_order(conn, tx["order_id"], "payme")
        conn.commit()
        return {"transaction": str(tx["order_id"]), "perform_time": ms, "state": 2}

    if method == "CancelTransaction":
        tid = str(params.get("id") or "")
        tx = conn.execute("SELECT * FROM payme_tx WHERE id=?", (tid,)).fetchone()
        if not tx:
            raise PaymeError(-31003)
        reason = to_int(params.get("reason"), None)
        if tx["state"] == 1:
            conn.execute("UPDATE payme_tx SET state=-1, reason=?, cancel_time=? WHERE id=?", (reason, ms, tid))
            conn.commit()
            return {"transaction": str(tx["order_id"]), "cancel_time": ms, "state": -1}
        if tx["state"] == 2:
            conn.execute("UPDATE payme_tx SET state=-2, reason=?, cancel_time=? WHERE id=?", (reason, ms, tid))
            unfulfil_order(conn, tx["order_id"])
            conn.commit()
            return {"transaction": str(tx["order_id"]), "cancel_time": ms, "state": -2}
        return {"transaction": str(tx["order_id"]), "cancel_time": tx["cancel_time"], "state": tx["state"]}

    if method == "CheckTransaction":
        tx = conn.execute("SELECT * FROM payme_tx WHERE id=?", (str(params.get("id") or ""),)).fetchone()
        if not tx:
            raise PaymeError(-31003)
        return {"create_time": tx["create_time"], "perform_time": tx["perform_time"], "cancel_time": tx["cancel_time"],
                "transaction": str(tx["order_id"]), "state": tx["state"], "reason": tx["reason"]}

    if method == "GetStatement":
        rows = conn.execute("SELECT * FROM payme_tx WHERE payme_time BETWEEN ? AND ? ORDER BY payme_time",
                            (to_int(params.get("from"), 0), to_int(params.get("to"), 0))).fetchall()
        return {"transactions": [{
            "id": r["id"], "time": r["payme_time"], "amount": r["amount"], "account": {"order_id": str(r["order_id"])},
            "create_time": r["create_time"], "perform_time": r["perform_time"], "cancel_time": r["cancel_time"],
            "transaction": str(r["order_id"]), "state": r["state"], "reason": r["reason"]} for r in rows]}

    if method == "SetFiscalData":
        return {"success": True}

    raise PaymeError(-32601, method)


# --------------------------------------------------------------------------- Click (SHOP API)

def click_handle(conn, p, action):
    """Click Prepare (action=0) / Complete (action=1). p — forma parametrlari (str)."""
    def res(err, note, **kw):
        d = {"click_trans_id": p.get("click_trans_id", ""), "merchant_trans_id": p.get("merchant_trans_id", ""),
             "error": err, "error_note": note}
        d.update(kw)
        return d
    need = ["click_trans_id", "service_id", "merchant_trans_id", "amount", "action", "sign_time", "sign_string"]
    if action == 1:
        need.append("merchant_prepare_id")
    if any(k not in p for k in need):
        return res(-8, "Error in request from click")
    if str(p.get("action")) != str(action):
        return res(-3, "Action not found")
    prep = p.get("merchant_prepare_id", "") if action == 1 else ""
    raw = (p["click_trans_id"] + p["service_id"] + CLICK_SECRET_KEY + p["merchant_trans_id"] + prep
           + p["amount"] + p["action"] + p["sign_time"])
    if not CLICK_SECRET_KEY or not hmac.compare_digest(hashlib.md5(raw.encode()).hexdigest(), p["sign_string"]):
        return res(-1, "SIGN CHECK FAILED!")
    if p["service_id"] != CLICK_SERVICE_ID:
        return res(-1, "SIGN CHECK FAILED!")
    o = conn.execute("SELECT * FROM orders WHERE id=?", (to_int(p["merchant_trans_id"], 0),)).fetchone()
    if not o:
        return res(-5, "User does not exist")
    try:
        amount_ok = abs(float(p["amount"]) - o["amount"]) < 0.01
    except ValueError:
        amount_ok = False
    if not amount_ok:
        return res(-2, "Incorrect parameter amount")
    t = now()
    if action == 0:
        if o["status"] == "paid":
            return res(-4, "Already paid")
        if o["status"] == "cancelled":
            return res(-9, "Transaction cancelled")
        cur = conn.execute("INSERT INTO click_tx(click_trans_id,order_id,amount,created_at,updated_at) VALUES(?,?,?,?,?)",
                           (p["click_trans_id"], o["id"], p["amount"], t, t))
        conn.commit()
        return res(0, "Success", merchant_prepare_id=cur.lastrowid)
    tx = conn.execute("SELECT * FROM click_tx WHERE id=? AND click_trans_id=?",
                      (to_int(prep, 0), p["click_trans_id"])).fetchone()
    if not tx:
        return res(-6, "Transaction does not exist")
    if tx["status"] == "completed":
        return res(-4, "Already paid", merchant_confirm_id=tx["id"])
    if tx["status"] == "cancelled":
        return res(-9, "Transaction cancelled")
    if to_int(p.get("error"), 0) < 0:       # Click tomonida to'lov amalga oshmadi
        conn.execute("UPDATE click_tx SET status='cancelled', updated_at=? WHERE id=?", (t, tx["id"]))
        conn.commit()
        return res(-9, "Transaction cancelled")
    if o["status"] == "paid":
        return res(-4, "Already paid")
    conn.execute("UPDATE click_tx SET status='completed', updated_at=? WHERE id=?", (t, tx["id"]))
    fulfil_order(conn, o["id"], "click")
    conn.commit()
    return res(0, "Success", merchant_confirm_id=tx["id"])


# --------------------------------------------------------------------------- HTTP

TEMPLATED = {"oferta.html", "privacy.html", "support.html", "delete-account.html", "index.html"}
DEFAULT_EMAIL = "info@bosimbaraka.uz"   # sahifalarda yozilgan; SUPPORT_EMAIL bilan almashtiriladi


def page_vars():
    """Yuridik sahifalardagi rekvizitlar (.env dan). To'ldirilmagani — chiziq bilan."""
    blank = "________"
    env = lambda k: os.environ.get(k, "").strip() or blank  # noqa: E731  (bo'sh qator ham "to'ldirilmagan")
    return {
        "TASHKILOT_NOMI": env("COMPANY_NAME"), "STIR": env("COMPANY_TIN"),
        "MANZIL": env("COMPANY_ADDRESS"), "BANK": env("COMPANY_BANK"),
        "HISOB_RAQAM": env("COMPANY_ACCOUNT"), "MFO": env("COMPANY_MFO"),
        "TELEFON": SUPPORT_PHONE or blank, "SUPPORT_PHONE": SUPPORT_PHONE, "SUPPORT_TG": SUPPORT_TG.lstrip("@"),
    }


def render_page(path):
    text = path.read_text(encoding="utf-8")
    for k, v in page_vars().items():
        text = text.replace("{{" + k + "}}", html.escape(v))
    if SUPPORT_EMAIL != DEFAULT_EMAIL:
        text = text.replace(DEFAULT_EMAIL, html.escape(SUPPORT_EMAIL))
    return text

class Ctx:
    def __init__(self, conn, query, body, user, token, ip=""):
        self.conn, self.query, self.body, self.user, self.token, self.ip = conn, query, body, user, token, ip

    def q(self, key, default=None):
        v = self.query.get(key)
        return v[0] if v else default


class Handler(BaseHTTPRequestHandler):
    server_version = "BosimBaraka/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if "/api/" in (self.path or ""):
            print(f"[{self.log_date_time_string()}] {self.command} {self.path.split('?')[0]} -> {args[1] if len(args) > 1 else ''}", flush=True)

    # --- javob

    def send_json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_file(self, path: Path, cache="no-cache"):
        try:
            data = path.read_bytes()
        except OSError:
            return self.send_json(404, {"error": "Topilmadi"})
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml", "application/json"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=(self)")
        super().end_headers()

    def client_ip(self):
        if TRUST_PROXY:
            xff = self.headers.get("X-Forwarded-For", "")
            if xff:
                return xff.split(",")[0].strip()[:64]
            if self.headers.get("X-Real-IP"):
                return self.headers["X-Real-IP"][:64]
        return self.client_address[0]

    def send_text(self, status, text, ctype="text/plain; charset=utf-8", cache="no-cache"):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def base_url(self):
        if SITE_URL:
            return SITE_URL
        proto = self.headers.get("X-Forwarded-Proto", "http") if TRUST_PROXY else "http"
        return f"{proto}://{self.headers.get('Host', f'localhost:{PORT}')}"

    def serve_sitemap(self):
        base = self.base_url()
        conn = db()
        try:
            rows = conn.execute("SELECT id, updated_at FROM listings WHERE status='active' ORDER BY id DESC LIMIT 45000").fetchall()
            cats = [r["slug"] for r in conn.execute("SELECT slug FROM categories")]
        finally:
            conn.close()
        urls = [f"<url><loc>{base}/</loc><changefreq>hourly</changefreq></url>"]
        urls += [f"<url><loc>{base}/?category={c}</loc></url>" for c in cats]
        urls += [f"<url><loc>{base}/e/{r['id']}</loc><lastmod>{time.strftime('%Y-%m-%d', time.gmtime(r['updated_at']))}</lastmod></url>"
                 for r in rows]
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(urls) + "</urlset>")
        self.send_text(200, xml, "application/xml; charset=utf-8")

    def serve_listing_page(self, lid):
        """Ulashilgan havola: Telegram/Google uchun sarlavha va rasm bilan, keyin sayt e'lonni ochadi."""
        conn = db()
        try:
            r = conn.execute(LISTING_SELECT + " WHERE l.id=? AND l.status='active'", (lid,)).fetchone()
        finally:
            conn.close()
        page = (PUBLIC / "index.html").read_text(encoding="utf-8")
        if r:
            base = self.base_url()
            price = f"{r['price']:,}".replace(",", " ") + " so'm" if r["price"] else "Narxi kelishiladi"
            title = html.escape(f"{r['title']} — {price} | Bosim Baraka")
            desc = html.escape(f"{r['cat_name']}, {r['region']} {r['district']}. {r['description'][:150]}")
            imgs = json.loads(r["images"] or "[]")
            img = html.escape(base + imgs[0]) if imgs else html.escape(base + "/assets/hero/1.jpg")
            meta = (f'<meta property="og:type" content="product"><meta property="og:title" content="{title}">'
                    f'<meta property="og:description" content="{desc}"><meta property="og:image" content="{img}">'
                    f'<meta property="og:url" content="{base}/e/{lid}"><meta name="description" content="{desc}">'
                    f'<meta name="twitter:card" content="summary_large_image">'
                    f'<script>window.__OPEN_LISTING={int(lid)}</script>')
            page = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", page, count=1, flags=re.S)
            page = page.replace("</head>", meta + "</head>", 1)
        self.send_text(200 if r else 404, page, "text/html; charset=utf-8")

    # --- statik fayllar

    PAGES = {"admin": "admin.html", "privacy": "privacy.html", "oferta": "oferta.html", "terms": "oferta.html",
             "delete-account": "delete-account.html", "pay/return": "pay-return.html", "support": "support.html"}

    def serve_static(self, path):
        if path == "/robots.txt":
            return self.send_text(200, f"User-agent: *\nDisallow: /api/\nDisallow: /admin\nSitemap: {self.base_url()}/sitemap.xml\n")
        if path == "/sitemap.xml":
            return self.serve_sitemap()
        m = re.match(r"^/e/(\d+)/?$", path)
        if m:
            return self.serve_listing_page(int(m.group(1)))
        if path.startswith("/uploads/"):
            base, rel = UPLOADS, path[len("/uploads/"):]
            cache = "public, max-age=31536000, immutable"
        else:
            base, rel = PUBLIC, path.lstrip("/")
            cache = "public, max-age=604800" if rel.startswith("assets/") else "no-cache"
            rel = rel.rstrip("/")
            if rel == "":
                rel = "index.html"
            elif rel in self.PAGES:
                rel = self.PAGES[rel]
        target = (base / urllib.parse.unquote(rel)).resolve()
        try:
            target.relative_to(base.resolve())
        except ValueError:
            return self.send_json(403, {"error": "Taqiqlangan"})
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            if base is PUBLIC and "." not in rel.rsplit("/", 1)[-1]:
                return self.send_text(200, render_page(PUBLIC / "index.html"), "text/html; charset=utf-8")
            return self.send_json(404, {"error": "Topilmadi"})
        if target.name in TEMPLATED and target.parent == PUBLIC:
            return self.send_text(200, render_page(target), "text/html; charset=utf-8")
        return self.send_file(target, cache)

    # --- API

    def handle_api(self, method, path, query):
        conn = db()
        try:
            body = {}
            if method in ("POST", "PATCH", "PUT", "DELETE"):
                length = int(self.headers.get("Content-Length") or 0)
                if length > MAX_BODY:
                    raise ApiError(413, "So'rov hajmi juda katta")
                if length:
                    try:
                        body = json.loads(self.rfile.read(length).decode("utf-8"))
                    except (ValueError, UnicodeDecodeError):
                        raise ApiError(400, "JSON noto'g'ri")
                    if not isinstance(body, dict):
                        raise ApiError(400, "JSON obyekt bo'lishi kerak")
            token, user = None, None
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                token = auth[7:].strip()
                row = conn.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id
                                      WHERE s.token=? AND s.created_at>?""", (token, now() - SESSION_TTL)).fetchone()
                user = row if row and not row["blocked"] else None
            ctx = Ctx(conn, query, body, user, token, self.client_ip())
            limit(f"api:{ctx.ip}", 600, 60)
            allowed = []
            for m, rx, fn, need_auth, need_admin in ROUTES:
                mt = rx.match(path)
                if not mt:
                    continue
                allowed.append(m)
                if m != method:
                    continue
                if need_auth and not user:
                    raise ApiError(401, "Avval tizimga kiring")
                if need_admin and not is_staff(user):
                    raise ApiError(403, "Faqat admin uchun")
                return self.send_json(200, fn(ctx, *mt.groups()))
            if allowed:
                raise ApiError(405, "Metod ruxsat etilmagan")
            raise ApiError(404, "API topilmadi")
        except ApiError as e:
            self.send_json(e.status, {"error": e.message})
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            self.send_json(500, {"error": "Serverda xatolik", "detail": str(e) if DEV else None})
        finally:
            conn.close()

    def read_raw(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 1024 * 1024:
            return None
        return self.rfile.read(length) if length else b""

    def handle_payme(self):
        """Payme Merchant API: har doim HTTP 200 va JSON-RPC javob."""
        raw, rid = self.read_raw(), None
        conn = db()
        try:
            try:
                req = json.loads(raw or b"{}")
                rid = req.get("id")
            except (ValueError, AttributeError):
                raise PaymeError(-32700)
            if not payme_auth_ok(self.headers.get("Authorization", "")):
                raise PaymeError(-32504)
            if not isinstance(req, dict) or not req.get("method"):
                raise PaymeError(-32600)
            result = payme_handle(conn, req["method"], req.get("params") or {})
            out = {"jsonrpc": "2.0", "id": rid, "result": result}
        except PaymeError as e:
            out = {"jsonrpc": "2.0", "id": rid, "error": e.body()}
        except Exception:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            out = {"jsonrpc": "2.0", "id": rid, "error": {"code": -32400, "message": {"uz": "Tizim xatosi", "ru": "Системная ошибка", "en": "System error"}}}
        finally:
            conn.close()
        self.send_json(200, out)

    def handle_click(self, action):
        raw = self.read_raw() or b""
        p = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True).items()}
        if not p and raw.strip().startswith(b"{"):
            try:
                p = {k: str(v) for k, v in json.loads(raw).items()}
            except ValueError:
                p = {}
        conn = db()
        try:
            out = click_handle(conn, p, action)
        except Exception:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            out = {"error": -7, "error_note": "Failed to update"}
        finally:
            conn.close()
        self.send_json(200, out)

    def dispatch(self, method):
        u = urlparse(self.path)
        if u.path.rstrip("/") == "/api/pay/payme" and method == "POST":
            return self.handle_payme()
        if u.path.rstrip("/") in ("/api/pay/click/prepare", "/api/pay/click/complete") and method == "POST":
            return self.handle_click(0 if u.path.rstrip("/").endswith("prepare") else 1)
        if u.path.startswith("/api/"):
            return self.handle_api(method, u.path.rstrip("/") or "/", parse_qs(u.query))
        if method not in ("GET", "HEAD"):
            return self.send_json(405, {"error": "Metod ruxsat etilmagan"})
        return self.serve_static(u.path)

    def do_GET(self):
        self.dispatch("GET")

    def do_HEAD(self):
        self.dispatch("HEAD")

    def do_POST(self):
        self.dispatch("POST")

    def do_PATCH(self):
        self.dispatch("PATCH")

    def do_DELETE(self):
        self.dispatch("DELETE")


# --------------------------------------------------------------------------- fon vazifalari

def backup_db(conn):
    """SQLite onlayn zaxira nusxasi: data/backups/bosim-YYYY-MM-DD.db (oxirgi 14 kun)."""
    dest = BACKUPS / f"bosim-{tz_day()}.db"
    out = sqlite3.connect(dest)
    try:
        conn.backup(out)
    finally:
        out.close()
    for old in sorted(BACKUPS.glob("bosim-*.db"))[:-14]:
        try:
            old.unlink()
        except OSError:
            pass


def daily_report(conn):
    y = tz_day(time.time() - DAY)
    one = lambda sql, a=(): conn.execute(sql, a).fetchone()[0] or 0  # noqa: E731
    text = (f"📊 Bosim Baraka — {y} hisobot\n"
            f"Tashrifchilar: {one('SELECT COUNT(DISTINCT vid) FROM events WHERE kind=? AND day=?', ('view', y))}\n"
            f"Yangi foydalanuvchilar: {one('SELECT COUNT(*) FROM events WHERE kind=? AND day=?', ('signup', y))}\n"
            f"Yangi e'lonlar: {one('SELECT COUNT(*) FROM events WHERE kind=? AND day=?', ('listing', y))}\n"
            f"To'lovlar: {one('SELECT COUNT(*) FROM events WHERE kind=? AND day=? AND platform!=?', ('payment', y, 'dev'))} ta, "
            f"{one('SELECT SUM(value) FROM events WHERE kind=? AND day=? AND platform!=?', ('payment', y, 'dev')):,} so'm\n"
            f"Moderatsiyada: {one('SELECT COUNT(*) FROM listings WHERE status=?', ('pending',))}, "
            f"shikoyatlar: {one('SELECT COUNT(*) FROM reports WHERE resolved=0')}")
    notify_admin(text)


def maintenance_loop():
    while True:
        try:
            conn = db()
            t = now()
            n = conn.execute("UPDATE listings SET status='expired' WHERE status='active' AND expires_at IS NOT NULL "
                             "AND expires_at<?", (t,)).rowcount
            if n:
                print(f"[fon] muddati tugagan e'lonlar: {n}", flush=True)
            conn.execute("DELETE FROM sms_codes WHERE created_at<?", (t - 7 * DAY,))
            conn.execute("DELETE FROM sessions WHERE created_at<?", (t - SESSION_TTL,))
            conn.execute("DELETE FROM tg_logins WHERE created_at<?", (t - DAY,))
            conn.execute("UPDATE orders SET status='cancelled' WHERE status='new' AND created_at<? AND id NOT IN "
                         "(SELECT order_id FROM payme_tx WHERE state=1)", (t - 7 * DAY,))
            conn.commit()
            day = tz_day(t)
            if get_setting(conn, "_last_backup") != day:
                backup_db(conn)
                conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('_last_backup',?)", (day,))
                conn.commit()
            hour = int(time.strftime("%H", time.gmtime(t + 5 * 3600)))
            if hour >= 9 and get_setting(conn, "_last_report") != day:
                conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('_last_report',?)", (day,))
                conn.commit()
                daily_report(conn)
            conn.close()
        except Exception:  # noqa: BLE001
            import traceback
            traceback.print_exc()
        time.sleep(300)


TG_TEXT = {
    "ask": "Bosim Baraka'ga kirish uchun pastdagi «📱 Raqamni yuborish» tugmasini bosing.\n\n"
           "Для входа в Bosim Baraka нажмите кнопку «📱 Отправить номер» ниже.",
    "ok": "✅ Raqamingiz tasdiqlandi. Saytga/ilovaga qayting — kirish avtomatik bo'ladi.\n\n"
          "✅ Номер подтверждён. Вернитесь на сайт/в приложение.",
    "foreign": "Faqat o'z raqamingizni yuboring (tugma orqali). / Отправьте свой номер кнопкой.",
    "expired": "Havola eskirgan. Saytda «Telegram orqali kirish»ni qayta bosing.\n\nСсылка устарела, начните вход заново.",
    "hello": "Assalomu alaykum! Bu Bosim Baraka chorva bozori boti. Kirish uchun saytdagi «Telegram orqali kirish» tugmasini bosing.",
}


def tg_on_message(m):
    chat = (m.get("chat") or {}).get("id")
    frm = (m.get("from") or {}).get("id")
    if not chat or not frm:
        return
    send = lambda text, kb=None: tg_call(TG_LOGIN_BOT_TOKEN, "sendMessage", dict(  # noqa: E731
        {"chat_id": chat, "text": text}, **({"reply_markup": kb} if kb else {})))
    text = m.get("text") or ""
    conn = db()
    try:
        if text.startswith("/start"):
            token = re.sub(r"[^A-Za-z0-9]", "", text[6:].strip())
            row = conn.execute("SELECT * FROM tg_logins WHERE token=? AND status='new'", (token,)).fetchone() if token else None
            if not row:
                return send(TG_TEXT["expired"] if token else TG_TEXT["hello"])
            conn.execute("UPDATE tg_logins SET tg_id=? WHERE token=?", (frm, token))
            conn.commit()
            kb = {"keyboard": [[{"text": "📱 Raqamni yuborish / Отправить номер", "request_contact": True}]],
                  "resize_keyboard": True, "one_time_keyboard": True}
            return send(TG_TEXT["ask"], kb)
        contact = m.get("contact")
        if contact:
            if contact.get("user_id") != frm:
                return send(TG_TEXT["foreign"])
            phone = norm_phone(contact.get("phone_number"))
            row = conn.execute("SELECT * FROM tg_logins WHERE tg_id=? AND status='new' AND created_at>? ORDER BY created_at DESC LIMIT 1",
                               (frm, now() - 15 * 60)).fetchone()
            if not row:
                return send(TG_TEXT["expired"], {"remove_keyboard": True})
            if not phone:
                return send("Faqat O'zbekiston raqamlari (+998) qabul qilinadi. / Принимаются только номера +998.",
                            {"remove_keyboard": True})
            conn.execute("UPDATE tg_logins SET phone=?, status='confirmed' WHERE token=?", (phone, row["token"]))
            conn.commit()
            return send(TG_TEXT["ok"], {"remove_keyboard": True})
        send(TG_TEXT["hello"])
    finally:
        conn.close()


def tg_login_loop():
    offset = 0
    try:
        tg_call(TG_LOGIN_BOT_TOKEN, "deleteWebhook")
    except Exception:  # noqa: BLE001
        pass
    while True:
        try:
            upd = tg_call(TG_LOGIN_BOT_TOKEN, "getUpdates",
                          {"offset": offset, "timeout": 50, "allowed_updates": ["message"]}, timeout=65)
            for u in upd.get("result", []):
                offset = u["update_id"] + 1
                try:
                    tg_on_message(u.get("message") or {})
                except Exception as e:  # noqa: BLE001
                    print(f"[TG bot] xato: {type(e).__name__}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[TG bot] ulanish xatosi: {type(e).__name__}", flush=True)
            time.sleep(10)


def main():
    import sys
    for stream in (sys.stdout, sys.stderr):   # Windows konsolida emoji/kirill xato bermasin
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    mimetypes.add_type("image/svg+xml", ".svg")
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("image/webp", ".webp")
    init_db()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    threading.Thread(target=maintenance_loop, daemon=True).start()
    if TG_LOGIN_BOT_TOKEN:
        threading.Thread(target=tg_login_loop, daemon=True).start()
    print(f"Bosim Baraka ishga tushdi: http://localhost:{PORT}")
    print(f"  Admin panel: http://localhost:{PORT}/admin   (admin raqam: {', '.join(sorted(ADMIN_PHONES))})")
    print(f"  Sinov rejimi (SMS kod javobda): {'yoqilgan' if DEV else 'o‘chirilgan'}")
    print(f"  To'lov: {', '.join(payment_providers()) or 'ulanmagan'} | SMS: {'eskiz' if sms_configured() else 'konsol'}"
          f" | Telegram kirish: {'bor' if TG_LOGIN_BOT_TOKEN else 'yo‘q'}", flush=True)
    if not DEV and not sms_configured() and not TG_LOGIN_BOT_TOKEN:
        print("  DIQQAT: BOSIM_DEV=0, lekin SMS ham, Telegram ham sozlanmagan — hech kim kira olmaydi!", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nTo'xtatildi.")


if __name__ == "__main__":
    main()
