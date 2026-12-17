"""Bosim Baraka: avtomatik testlar (alohida vaqtinchalik baza va portda).

    python tests/test_api.py

Tekshiradi: kirish (OTP), pullik e'lon oqimi, Payme Merchant API, Click SHOP API,
admin statistika, sitemap, ulashish sahifasi.
"""
import base64
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYME_KEY = "test-payme-key"
CLICK_SECRET = "test-click-secret"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"
FAILS = []


def req(method, path, body=None, token=None, headers=None, raw=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            txt = resp.read().decode()
            return resp.status, (json.loads(txt) if txt.startswith(("{", "[")) else txt)
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        return e.code, (json.loads(txt) if txt.startswith("{") else txt)


def check(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("" if cond else f"  -> {info}"))
    if not cond:
        FAILS.append(name)


def login(phone):
    st, r = req("POST", "/api/auth/send-code", {"phone": phone})
    assert st == 200, r
    st, r = req("POST", "/api/auth/verify", {"phone": phone, "code": r["dev_code"], "name": "Test"})
    assert st == 200, r
    return r["token"]


def payme(method, params, key=PAYME_KEY):
    auth = "Basic " + base64.b64encode(f"Paycom:{key}".encode()).decode()
    return req("POST", "/api/pay/payme", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
               headers={"Authorization": auth})[1]


def click(action, order_id, amount, click_trans_id, prepare_id="", error="0"):
    sign_time = time.strftime("%Y-%m-%d %H:%M:%S")
    p = {"click_trans_id": click_trans_id, "service_id": "111", "click_paydoc_id": "1",
         "merchant_trans_id": str(order_id), "amount": amount, "action": str(action), "error": error,
         "error_note": "", "sign_time": sign_time}
    if action == 1:
        p["merchant_prepare_id"] = str(prepare_id)
    raw = (p["click_trans_id"] + p["service_id"] + CLICK_SECRET + p["merchant_trans_id"]
           + (p.get("merchant_prepare_id", "")) + p["amount"] + p["action"] + p["sign_time"])
    p["sign_string"] = hashlib.md5(raw.encode()).hexdigest()
    body = "&".join(f"{k}={urllib.request.quote(v)}" for k, v in p.items()).encode()
    path = "/api/pay/click/prepare" if action == 0 else "/api/pay/click/complete"
    return req("POST", path, raw=body, headers={"Content-Type": "application/x-www-form-urlencoded"})[1]


def main():
    tmp = tempfile.mkdtemp(prefix="bb-test-")
    os.environ["_BB_TMP"] = tmp
    env = dict(os.environ, PORT=str(PORT), DATA_DIR=tmp, BOSIM_DEV="1", SEED_DEMO="1",
               PAYME_MERCHANT_ID="test-merchant", PAYME_KEY=PAYME_KEY,
               CLICK_SERVICE_ID="111", CLICK_MERCHANT_ID="222", CLICK_SECRET_KEY=CLICK_SECRET,
               TG_LOGIN_BOT_TOKEN="", TG_ADMIN_BOT_TOKEN="", ADMIN_PHONES="+998900000000",
               REVIEW_PHONE="+998905550011", REVIEW_CODE="135790")
    log = open(Path(tmp) / "server.log", "w+", encoding="utf-8", errors="replace")
    proc = subprocess.Popen([sys.executable, str(ROOT / "server.py")], env=env, cwd=str(ROOT),
                            stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/api/stats", timeout=1)
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        run()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        log.seek(0)
        out = log.read()
        if FAILS:
            print("\n--- server log (oxiri) ---\n" + out[-3000:])
    print(f"\n{'HAMMASI OK' if not FAILS else str(len(FAILS)) + ' ta xato'}")
    sys.exit(1 if FAILS else 0)


def run():
    print("Meta / auth")
    st, meta = req("GET", "/api/meta")
    check("meta billing", st == 200 and meta["billing"]["paid"] and set(meta["billing"]["providers"]) == {"payme", "click"}, meta.get("billing"))
    tok = login("+998911234567")
    st, r = req("POST", "/api/auth/send-code", {"phone": "+998911234567"})
    check("OTP 60s cheklov", st == 429, (st, r))
    st, r = req("POST", "/api/auth/verify", {"phone": "+998911234567", "code": "000000"})
    check("noto'g'ri kod rad etiladi", st == 400, (st, r))

    print("Do'kon tekshiruvchisi")
    st, r = req("POST", "/api/auth/send-code", {"phone": "+998905550011"})
    check("tekshiruvchiga kod javobda berilmaydi", st == 200 and "dev_code" not in r, r)
    st, r = req("POST", "/api/auth/verify", {"phone": "+998905550011", "code": "135790", "name": "Reviewer"})
    check("tekshiruvchi doimiy kod bilan kiradi", st == 200 and r.get("token"), r)
    st, rl = req("POST", "/api/listings", {"category": "qoy", "title": "Review qo'y", "region": "Jizzax", "price": 1000000}, r.get("token"))
    check("tekshiruvchi e'loni to'lovsiz moderatsiyaga", st == 200 and rl["status"] == "pending" and not rl.get("order"), rl)

    print("Chat: bloklash va shikoyat")
    seller_tok, lid = r.get("token"), rl["id"]
    st, me_seller = req("GET", "/api/me", token=seller_tok)
    seller_id = me_seller["user"]["id"]
    st, me_buyer = req("GET", "/api/me", token=tok)
    buyer_id = me_buyer["user"]["id"]
    st, _ = req("POST", "/api/messages", {"listing_id": lid, "text": "Salom, sotiladimi?"}, tok)
    check("xaridor sotuvchiga yozadi", st == 200, _)
    st, r2 = req("POST", f"/api/users/{buyer_id}/report", {"listing_id": 999999, "reason": "Spam"}, seller_tok)
    check("yozishmagan odam ustidan shikoyat rad etiladi", st == 400, r2)
    st, r2 = req("POST", f"/api/users/{buyer_id}/report", {"listing_id": lid, "reason": "Spam yoki reklama"}, seller_tok)
    check("chatdan foydalanuvchi ustidan shikoyat", st == 200, r2)
    st, r2 = req("POST", f"/api/users/{buyer_id}/block", {"blocked": True}, seller_tok)
    check("sotuvchi xaridorni bloklaydi", st == 200 and r2["blocked"]["by_me"], r2)
    st, r2 = req("POST", "/api/messages", {"listing_id": lid, "text": "yana"}, tok)
    check("bloklangan xaridor yoza olmaydi", st == 403, (st, r2))
    st, r2 = req("POST", "/api/messages", {"listing_id": lid, "to": buyer_id, "text": "javob"}, seller_tok)
    check("bloklagan tomon ham yoza olmaydi", st == 403, (st, r2))
    st, r2 = req("GET", f"/api/messages?listing_id={lid}&with={seller_id}", token=tok)
    check("xaridor bloklanganini ko'radi", st == 200 and r2["blocked"] == {"by_me": False, "by_them": True}, r2.get("blocked"))
    st, r2 = req("POST", f"/api/users/{seller_id}/block", {"blocked": True}, seller_tok)
    check("o'zini bloklab bo'lmaydi", st == 400, r2)
    st, r2 = req("POST", f"/api/users/{buyer_id}/block", {"blocked": False}, seller_tok)
    st, r3 = req("POST", "/api/messages", {"listing_id": lid, "text": "endi-chi?"}, tok)
    check("blokdan chiqarilgach yozish mumkin", st == 200 and not r2["blocked"]["by_me"], (r2, r3))
    import sqlite3
    dbc = sqlite3.connect(Path(os.environ["_BB_TMP"]) / "bosim.db")
    n = dbc.execute("SELECT COUNT(*) FROM reports WHERE reported_user_id=?", (buyer_id,)).fetchone()[0]
    dbc.close()
    check("shikoyat bazaga foydalanuvchi bilan yozildi", n == 1, n)

    print("Pullik e'lon")
    st, lst = req("POST", "/api/listings", {"category": "qoy", "title": "Test qo'y", "region": "Jizzax", "price": 3000000}, tok)
    check("e'lon unpaid holatda", st == 200 and lst["status"] == "unpaid" and lst["order"]["amount"] == 15000, lst)
    oid = lst["order"]["id"]
    check("to'lov havolalari", "payme" in lst["order"]["pay"] and "click" in lst["order"]["pay"], lst["order"])
    st, r = req("GET", "/api/listings?limit=50")
    check("to'lanmagan e'lon ro'yxatda yo'q", all(x["id"] != lst["id"] for x in r["items"]))

    print("Payme")
    r = payme("CheckPerformTransaction", {"amount": 15000 * 100, "account": {"order_id": str(oid)}}, key="wrong")
    check("Payme noto'g'ri kalit -32504", r.get("error", {}).get("code") == -32504, r)
    r = payme("CheckPerformTransaction", {"amount": 100, "account": {"order_id": str(oid)}})
    check("Payme noto'g'ri summa -31001", r.get("error", {}).get("code") == -31001, r)
    r = payme("CheckPerformTransaction", {"amount": 15000 * 100, "account": {"order_id": "99999"}})
    check("Payme buyurtma yo'q -31050", r.get("error", {}).get("code") == -31050, r)
    r = payme("CheckPerformTransaction", {"amount": 15000 * 100, "account": {"order_id": str(oid)}})
    check("Payme CheckPerform allow", r.get("result", {}).get("allow") is True, r)
    t0 = int(time.time() * 1000)
    r = payme("CreateTransaction", {"id": "tx-1", "time": t0, "amount": 15000 * 100, "account": {"order_id": str(oid)}})
    check("Payme CreateTransaction state=1", r.get("result", {}).get("state") == 1, r)
    r2 = payme("CreateTransaction", {"id": "tx-1", "time": t0, "amount": 15000 * 100, "account": {"order_id": str(oid)}})
    check("Payme Create idempotent", r2.get("result", {}).get("create_time") == r["result"]["create_time"], r2)
    r = payme("CreateTransaction", {"id": "tx-2", "time": t0, "amount": 15000 * 100, "account": {"order_id": str(oid)}})
    check("Payme band buyurtma -31051", r.get("error", {}).get("code") == -31051, r)
    r = payme("PerformTransaction", {"id": "tx-1"})
    check("Payme Perform state=2", r.get("result", {}).get("state") == 2, r)
    r = payme("PerformTransaction", {"id": "tx-1"})
    check("Payme Perform idempotent", r.get("result", {}).get("state") == 2, r)
    r = payme("CheckTransaction", {"id": "tx-1"})
    check("Payme CheckTransaction", r.get("result", {}).get("state") == 2, r)
    st, l2 = req("GET", f"/api/listings/{lst['id']}", token=tok)
    check("to'lovdan keyin e'lon moderatsiyada", l2["status"] == "pending", l2.get("status"))
    r = payme("GetStatement", {"from": t0 - 1000, "to": t0 + 60000})
    check("Payme GetStatement", len(r.get("result", {}).get("transactions", [])) == 1, r)
    r = payme("CancelTransaction", {"id": "tx-1", "reason": 5})
    check("Payme Cancel after perform -2", r.get("result", {}).get("state") == -2, r)
    st, l3 = req("GET", f"/api/listings/{lst['id']}", token=tok)
    check("bekor qilingan to'lov -> unpaid", l3["status"] == "unpaid", l3.get("status"))
    r = payme("Foo", {})
    check("Payme metod yo'q -32601", r.get("error", {}).get("code") == -32601, r)

    print("Click")
    st, o2 = req("POST", f"/api/listings/{lst['id']}/pay", {}, tok)
    check("yangi buyurtma", st == 200 and o2["status"] == "new", o2)
    r = click(0, o2["id"], "15000.00", "c-1")
    check("Click prepare", r.get("error") == 0 and r.get("merchant_prepare_id"), r)
    bad = click(0, o2["id"], "100.00", "c-x")
    check("Click noto'g'ri summa -2", bad.get("error") == -2, bad)
    r2 = click(1, o2["id"], "15000.00", "c-1", r["merchant_prepare_id"])
    check("Click complete", r2.get("error") == 0, r2)
    r3 = click(1, o2["id"], "15000.00", "c-1", r["merchant_prepare_id"])
    check("Click takroriy complete -4", r3.get("error") == -4, r3)
    st, l4 = req("GET", f"/api/listings/{lst['id']}", token=tok)
    check("Click to'lovidan keyin pending", l4["status"] == "pending", l4.get("status"))

    print("Admin")
    atok = login_admin()
    st, r = req("POST", f"/api/admin/listings/{lst['id']}/status", {"status": "active"}, atok)
    check("admin tasdiqladi", st == 200, r)
    st, l5 = req("GET", f"/api/listings/{lst['id']}")
    check("faol e'lon, muddati bor", l5["status"] == "active" and l5["expires_at"] > time.time() + 29 * 86400, l5)
    req("POST", "/api/t", {"vid": "visitor-1", "path": "/", "platform": "web"})
    st, d = req("GET", "/api/admin/dashboard?days=7", token=atok)
    check("dashboard", st == 200 and d["totals"]["revenue_total"] == 15000 and sum(d["series"]["visitors"]) >= 1, d.get("totals"))
    st, r = req("GET", "/api/admin/dashboard", token=tok)
    check("oddiy foydalanuvchi admin emas", st == 403, st)
    st, s = req("POST", "/api/admin/settings", {"settings": {"price_qoy": "12000"}}, atok)
    check("narx sozlamasi", st == 200 and s["settings"]["price_qoy"] == "12000", s)
    st, r = req("GET", "/api/admin/orders", token=atok)
    check("buyurtmalar ro'yxati", st == 200 and len(r["items"]) >= 2, r)

    print("Sahifalar")
    st, x = req("GET", "/sitemap.xml")
    check("sitemap", st == 200 and f"/e/{lst['id']}" in x, str(x)[:200])
    st, x = req("GET", f"/e/{lst['id']}")
    check("ulashish sahifasi og:title", st == 200 and "og:title" in x and "Test qo" in x, str(x)[:200])
    st, x = req("GET", "/robots.txt")
    check("robots.txt", st == 200 and "Sitemap" in x)


def login_admin():
    phone = "+998900000000"
    st, r = req("POST", "/api/auth/send-code", {"phone": phone})
    assert "dev_code" not in r
    # admin kodi faqat server logida: test uchun bazadan o'qiymiz
    import sqlite3
    db = sqlite3.connect(Path(os.environ.get("_BB_TMP", "")) / "bosim.db") if os.environ.get("_BB_TMP") else None
    if db is None:
        raise SystemExit("_BB_TMP yo'q")
    code = db.execute("SELECT code FROM sms_codes WHERE phone=? ORDER BY id DESC LIMIT 1", (phone,)).fetchone()[0]
    st, r = req("POST", "/api/auth/verify", {"phone": phone, "code": code})
    return r["token"]


if __name__ == "__main__":
    main()
