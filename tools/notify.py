"""Bosim Baraka: Telegram orqali egasiga xabar yuborish.

Token faqat fayldan yoki muhit o'zgaruvchisidan o'qiladi (kodga yozilmaydi):
  %USERPROFILE%\\.bosimbaraka\\secrets.env  ->  TELEGRAM_BOT_TOKEN=...
                                              TELEGRAM_CHAT_ID=...   (ixtiyoriy)

Ishlatish:
  python tools/notify.py send "matn"        # bir marta yuborish
  python tools/notify.py set waiting "matn" # holat: waiting | done | working
  python tools/notify.py watch               # fon jarayoni: waiting/done holatida har 5 daqiqada eslatadi
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / "ops" / "status.json"
SECRETS = Path(os.path.expanduser("~")) / ".bosimbaraka" / "secrets.env"
DEFAULT_CHAT = "7063294541"
REPEAT_SEC = 5 * 60
MAX_REPEAT_HOURS = 24


def load_secrets():
    vals = {}
    if SECRETS.exists():
        for line in SECRETS.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or vals.get("TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("TELEGRAM_CHAT_ID") or vals.get("TELEGRAM_CHAT_ID", "") or DEFAULT_CHAT
    if token in ("", "YANGI_TOKEN"):
        token = ""
    return token, chat


def send(text):
    token, chat = load_secrets()
    if not token:
        print("[notify] token yo'q (secrets.env)", flush=True)
        return False
    data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=20) as r:
            ok = json.loads(r.read()).get("ok", False)
            print(f"[notify] yuborildi: {ok}", flush=True)
            return ok
    except Exception as e:  # tokenni logga chiqarmaslik uchun faqat turi
        print(f"[notify] xato: {type(e).__name__} {getattr(e, 'code', '')}", flush=True)
        return False


def read_status():
    try:
        return json.loads(STATUS.read_text(encoding="utf-8"))
    except Exception:
        return {"state": "working", "message": "", "changed": 0}


def set_status(state, message):
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps({"state": state, "message": message, "changed": time.time()}, ensure_ascii=False, indent=1), encoding="utf-8")


def watch():
    last_key, last_sent, sent_ok_once = None, 0.0, False
    icons = {"waiting": "⏳ Sizning javobingiz kerak", "done": "✅ Tayyor", "working": "🛠 Ish jarayoni"}
    while True:
        st = read_status()
        key = (st.get("state"), st.get("message"), st.get("changed"))
        now = time.time()
        fresh = key != last_key
        repeat = st.get("state") in ("waiting", "done") and now - last_sent >= REPEAT_SEC \
            and now - float(st.get("changed") or now) < MAX_REPEAT_HOURS * 3600
        if st.get("message") and (fresh or repeat):
            head = icons.get(st.get("state"), "ℹ️")
            text = f"Bosim Baraka — {head}\n\n{st['message']}"
            if st.get("state") == "waiting":
                text += "\n\nJavobni Claude ilovasidagi suhbatga yozing (Telegram'ga emas)."
            if send(text):
                last_key, last_sent, sent_ok_once = key, now, True
        time.sleep(30 if sent_ok_once else 60)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "watch"
    if cmd == "send":
        sys.exit(0 if send(" ".join(sys.argv[2:])) else 1)
    elif cmd == "set":
        set_status(sys.argv[2], " ".join(sys.argv[3:]))
    elif cmd == "check":
        print("token bor" if load_secrets()[0] else "token yo'q")
    else:
        watch()
