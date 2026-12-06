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
"""
import base64
import json
import mimetypes
import os
import re
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
DATA = ROOT / "data"
UPLOADS = DATA / "uploads"
DB_PATH = DATA / "bosim.db"

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
DEV = os.environ.get("BOSIM_DEV", "1") == "1"
AUTO_APPROVE = os.environ.get("AUTO_APPROVE", "0") == "1"
ADMIN_PHONES = {p.strip() for p in os.environ.get("ADMIN_PHONES", "+998900000000").split(",") if p.strip()}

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

LISTING_STATUSES = ("pending", "active", "rejected", "sold", "archived")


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
"""


def init_db():
    DATA.mkdir(exist_ok=True)
    UPLOADS.mkdir(exist_ok=True)
    conn = db()
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    for slug, name, icon, sort in CATEGORIES:
        conn.execute(
            "INSERT INTO categories(slug,name,icon,sort) VALUES(?,?,?,?) "
            "ON CONFLICT(slug) DO UPDATE SET name=excluded.name, icon=excluded.icon, sort=excluded.sort",
            (slug, name, icon, sort),
        )
    if conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 0:
        seed(conn)
    conn.commit()
    conn.close()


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
            "phone,urgent,vet_doc,images,status,views,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ids[ui], cat[cslug], title, breed, age, heads, price, region, district, desc,
             users[ui][0], urgent, vet, seed_images(n), "active", secrets.randbelow(300) + 10, ts, ts),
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
        "verified": bool(u["verified"]), "is_admin": u["phone"] in ADMIN_PHONES,
        "created_at": u["created_at"],
    }


def listing_dict(r, full=False):
    d = {
        "id": r["id"], "title": r["title"], "category": r["cat_slug"], "category_name": r["cat_name"],
        "icon": r["cat_icon"], "breed": r["breed"], "age": r["age"], "heads": r["heads"],
        "price": r["price"], "region": r["region"], "district": r["district"],
        "urgent": bool(r["urgent"]), "vet_doc": bool(r["vet_doc"]),
        "images": json.loads(r["images"] or "[]"), "status": r["status"], "views": r["views"],
        "created_at": r["created_at"], "user_id": r["user_id"],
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


def send_sms(phone, text):
    """eskiz.uz orqali SMS yuboradi; sozlanmagan bo'lsa konsolga chiqaradi."""
    email, pw = os.environ.get("ESKIZ_EMAIL"), os.environ.get("ESKIZ_PASSWORD")
    if not (email and pw):
        print(f"[SMS] {phone}: {text}", flush=True)
        return False
    try:
        if not _eskiz["token"]:
            data = urllib.parse.urlencode({"email": email, "password": pw}).encode()
            with urllib.request.urlopen(urllib.request.Request(
                    "https://notify.eskiz.uz/api/auth/login", data=data), timeout=10) as r:
                _eskiz["token"] = json.load(r)["data"]["token"]
        data = urllib.parse.urlencode({
            "mobile_phone": phone.lstrip("+"), "message": text,
            "from": os.environ.get("ESKIZ_FROM", "4546"),
        }).encode()
        req = urllib.request.Request("https://notify.eskiz.uz/api/message/sms/send", data=data,
                                     headers={"Authorization": "Bearer " + _eskiz["token"]})
        urllib.request.urlopen(req, timeout=10).close()
        return True
    except Exception as e:  # noqa: BLE001
        _eskiz["token"] = None
        print(f"[SMS xato] {phone}: {e}", flush=True)
        return False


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
    return {"regions": REGIONS, "categories": cats, "dev": DEV, "sound": sound,
            "images": {"hero": pics("hero"), "categories": pics("categories")}}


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
    last = ctx.conn.execute("SELECT created_at FROM sms_codes WHERE phone=? ORDER BY id DESC LIMIT 1", (phone,)).fetchone()
    if last and now() - last["created_at"] < 60:
        raise ApiError(429, f"Kodni qayta so'rashdan oldin {60 - (now() - last['created_at'])} soniya kuting")
    code = f"{secrets.randbelow(1_000_000):06d}"
    ctx.conn.execute("INSERT INTO sms_codes(phone,code,created_at) VALUES(?,?,?)", (phone, code, now()))
    ctx.conn.commit()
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
    user = ctx.conn.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
    is_new = user is None
    if is_new:
        name = clean_str(ctx.body.get("name"), 60)
        cur = ctx.conn.execute("INSERT INTO users(phone,name,created_at) VALUES(?,?,?)", (phone, name, now()))
        user = ctx.conn.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
    if user["blocked"]:
        ctx.conn.commit()
        raise ApiError(403, "Akkaunt bloklangan")
    token = secrets.token_urlsafe(32)
    ctx.conn.execute("INSERT INTO sessions(token,user_id,created_at) VALUES(?,?,?)", (token, user["id"], now()))
    ctx.conn.commit()
    return {"token": token, "user": user_dict(user), "is_new": is_new}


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
    ctx.conn.execute("UPDATE users SET name=?, region=? WHERE id=?", (name, region, ctx.user["id"]))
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
    is_admin = ctx.user and ctx.user["phone"] in ADMIN_PHONES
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
    urls = [save_image(x) for x in imgs]
    status = "active" if (AUTO_APPROVE or ctx.user["phone"] in ADMIN_PHONES) else "pending"
    t = now()
    cols = list(f.keys()) + ["user_id", "images", "status", "created_at", "updated_at"]
    vals = list(f.values()) + [ctx.user["id"], json.dumps(urls), status, t, t]
    cur = ctx.conn.execute(
        f"INSERT INTO listings({','.join(cols)}) VALUES({','.join('?' * len(cols))})", vals)
    ctx.conn.commit()
    r = ctx.conn.execute(LISTING_SELECT + " WHERE l.id=?", (cur.lastrowid,)).fetchone()
    return listing_dict(r, full=True)


def own_listing(ctx, lid):
    r = ctx.conn.execute("SELECT * FROM listings WHERE id=?", (int(lid),)).fetchone()
    if not r:
        raise ApiError(404, "E'lon topilmadi")
    if r["user_id"] != ctx.user["id"] and ctx.user["phone"] not in ADMIN_PHONES:
        raise ApiError(403, "Bu e'lon sizniki emas")
    return r


@route("PATCH", r"/api/listings/(\d+)", auth=True)
def api_listing_update(ctx, lid):
    r = own_listing(ctx, lid)
    f = read_listing_fields(ctx, partial=True)
    # Egasi faqat "sold"/"archived"/qayta faollashtirish holatini o'zgartira oladi
    st = ctx.body.get("status")
    if st in ("sold", "archived"):
        f["status"] = st
    elif st == "active" and r["status"] in ("sold", "archived"):
        f["status"] = "active"
    content_changed = any(k not in ("status",) for k in f)
    if content_changed and r["status"] in ("active", "rejected") and ctx.user["phone"] not in ADMIN_PHONES and not AUTO_APPROVE:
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
    if r["user_id"] != ctx.user["id"] and ctx.user["phone"] not in ADMIN_PHONES:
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
        "items": [{"id": r["id"], "mine": r["sender_id"] == uid, "text": r["text"], "created_at": r["created_at"]} for r in rows],
    }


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
    cur = ctx.conn.execute("UPDATE listings SET status=?, reject_reason=?, updated_at=? WHERE id=?",
                           (st, reason if st == "rejected" else "", now(), int(lid)))
    if not cur.rowcount:
        raise ApiError(404, "E'lon topilmadi")
    ctx.conn.commit()
    return {"ok": True}


@route("GET", r"/api/admin/reports", admin=True)
def api_admin_reports(ctx):
    rows = ctx.conn.execute("""
        SELECT r.*, l.title, u.name AS user_name, u.phone AS user_phone FROM reports r
        JOIN listings l ON l.id=r.listing_id JOIN users u ON u.id=r.user_id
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
    if not f:
        raise ApiError(400, "O'zgartirish yo'q")
    ctx.conn.execute(f"UPDATE users SET {', '.join(k + '=?' for k in f)} WHERE id=?", list(f.values()) + [int(uid)])
    if f.get("blocked"):
        ctx.conn.execute("DELETE FROM sessions WHERE user_id=?", (int(uid),))
        ctx.conn.execute("UPDATE listings SET status='archived' WHERE user_id=? AND status IN ('active','pending')", (int(uid),))
    ctx.conn.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- HTTP

class Ctx:
    def __init__(self, conn, query, body, user, token):
        self.conn, self.query, self.body, self.user, self.token = conn, query, body, user, token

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
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    # --- statik fayllar

    def serve_static(self, path):
        if path.startswith("/uploads/"):
            base, rel = UPLOADS, path[len("/uploads/"):]
            cache = "public, max-age=31536000, immutable"
        else:
            base, rel = PUBLIC, path.lstrip("/")
            cache = "no-cache"
            if rel in ("", "admin"):
                rel = "index.html" if rel == "" else "admin.html"
        target = (base / urllib.parse.unquote(rel)).resolve()
        try:
            target.relative_to(base.resolve())
        except ValueError:
            return self.send_json(403, {"error": "Taqiqlangan"})
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            if base is PUBLIC and "." not in rel.rsplit("/", 1)[-1]:
                return self.send_file(PUBLIC / "index.html")
            return self.send_json(404, {"error": "Topilmadi"})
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
            ctx = Ctx(conn, query, body, user, token)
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
                if need_admin and user["phone"] not in ADMIN_PHONES:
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

    def dispatch(self, method):
        u = urlparse(self.path)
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


def main():
    mimetypes.add_type("image/svg+xml", ".svg")
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("image/webp", ".webp")
    init_db()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    print(f"Bosim Baraka ishga tushdi: http://localhost:{PORT}")
    print(f"  Admin panel: http://localhost:{PORT}/admin   (admin raqam: {', '.join(sorted(ADMIN_PHONES))})")
    print(f"  Sinov rejimi (SMS kod javobda): {'yoqilgan' if DEV else 'o‘chirilgan'}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nTo'xtatildi.")


if __name__ == "__main__":
    main()
