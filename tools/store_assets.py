"""Do'kon (Play Market / App Store) va PWA uchun rasmlarni yaratadi — headless Edge/Chrome orqali.

    python tools/store_assets.py                 # ikonka va banner
    python tools/store_assets.py --shots URL     # + ilova skrinshotlari (server ishlab turishi kerak)

Natija: store/ (do'kon materiallari) va public/assets/icon-*.png (PWA).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "store"
LOGO = (ROOT / "public" / "assets" / "logo.svg").read_text(encoding="utf-8")
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/chromium", "/usr/bin/google-chrome",
]


def browser():
    for b in BROWSERS:
        if os.path.exists(b):
            return b
    sys.exit("Edge yoki Chrome topilmadi")


def shot(html_or_url, out, w, h, scale=1):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpd = tempfile.mkdtemp(prefix="bb-shot-")
    if html_or_url.startswith("http"):
        url = html_or_url
    else:
        f = Path(tmpd) / "p.html"
        f.write_text(html_or_url, encoding="utf-8")
        url = f.as_uri()
    args = [browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
            f"--force-device-scale-factor={scale}", f"--user-data-dir={tmpd}/ud", "--virtual-time-budget=6000",
            f"--screenshot={out}", url]
    subprocess.run(args, check=True, capture_output=True, timeout=120)
    shutil.rmtree(tmpd, ignore_errors=True)
    print("  ", out.relative_to(ROOT), f"{w * scale}x{h * scale}")


PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@500;700;800&display=swap" rel="stylesheet">
<style>html,body{{margin:0;width:{w}px;height:{h}px;overflow:hidden;font-family:Onest,'Segoe UI',sans-serif}}{css}</style>
</head><body>{body}</body></html>"""


def icon(size, bg=True, pad=0.16):
    inner = int(size * (1 - 2 * pad))
    css = (f"body{{background:{'#15452B' if bg else 'transparent'};display:grid;place-items:center}}"
           f"svg{{width:{inner}px;height:{inner}px}}")
    return PAGE.format(w=size, h=size, css=css, body=LOGO)


def feature():
    css = """body{background:linear-gradient(120deg,#15452B 0%,#1E5A39 60%,#2C6E4A 100%);color:#fff;position:relative}
    .l{position:absolute;left:70px;top:50%;transform:translateY(-50%);display:flex;gap:34px;align-items:center}
    svg{width:190px;height:190px;filter:drop-shadow(0 14px 30px rgba(0,0,0,.25))}
    h1{font-size:76px;margin:0;font-weight:800;letter-spacing:-1px}h1 b{color:#FFC629}
    p{font-size:30px;margin:10px 0 0;opacity:.92;font-weight:500}
    .dots{position:absolute;right:-60px;top:-60px;width:360px;height:360px;border-radius:50%;background:#FFC629;opacity:.12}
    .dots2{position:absolute;right:120px;bottom:-140px;width:280px;height:280px;border-radius:50%;background:#FFC629;opacity:.08}"""
    body = f'<div class="dots"></div><div class="dots2"></div><div class="l">{LOGO}<div><h1>Bosim <b>Baraka</b></h1><p>Chorva bozori bir bosishda</p><p style="font-size:24px;opacity:.75">Qoramol · Qo\'y · Echki · Ot · Yem-xashak</p></div></div>'
    return PAGE.format(w=1024, h=500, css=css, body=body)


def framed_shot(app_png, caption, sub, out, w=1080, h=1920):
    """Skrinshotni sarlavha bilan do'kon uslubida bezatadi."""
    import base64
    data = base64.b64encode(app_png.read_bytes()).decode()
    css = f"""body{{background:linear-gradient(170deg,#15452B,#2C6E4A);color:#fff;text-align:center}}
    h1{{font-size:68px;margin:110px 60px 0;font-weight:800;line-height:1.1}}h1 b{{color:#FFC629}}
    p{{font-size:38px;margin:22px 70px 0;opacity:.9}}
    .ph{{margin:70px auto 0;width:760px;height:1400px;border-radius:64px;overflow:hidden;border:14px solid #0d2d1c;
       box-shadow:0 40px 80px rgba(0,0,0,.35);background:#F4F3EA}}
    .ph img{{width:100%;display:block}}"""
    body = f'<h1>{caption}</h1><p>{sub}</p><div class="ph"><img src="data:image/png;base64,{data}"></div>'
    shot(PAGE.format(w=w, h=h, css=css, body=body), out, w, h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", help="Ishlayotgan server manzili, masalan http://localhost:8000")
    a = ap.parse_args()
    print("Ikonkalar va banner:")
    shot(icon(512), STORE / "android" / "icon-512.png", 512, 512)
    shot(icon(1024, pad=0.14), STORE / "ios" / "icon-1024.png", 1024, 1024)
    shot(feature(), STORE / "android" / "feature-graphic-1024x500.png", 1024, 500)
    shot(icon(192), ROOT / "public" / "assets" / "icon-192.png", 192, 192)
    shot(icon(512, pad=0.2), ROOT / "public" / "assets" / "icon-512.png", 512, 512)
    if a.shots:
        print("Skrinshotlar:")
        base = a.shots.rstrip("/")
        raw = STORE / "raw"
        pages = [
            ("/app/#/", "Chorva bozori <b>cho'ntagingizda</b>", "Butun O'zbekiston bo'yicha minglab e'lonlar"),
            ("/app/#/listing/1", "Rasm, narx va <b>sotuvchi</b>", "Qo'ng'iroq qiling yoki chatda yozing"),
            ("/app/#/requests", "Xaridorlar <b>sizni qidiryapti</b>", "So'rov qoldiring — sotuvchilar o'zi bog'lanadi"),
            ("/app/#/profile", "Oson kirish — <b>SMS yoki Telegram</b>", "Parol kerak emas, bir daqiqada"),
        ]
        for i, (path, cap, sub) in enumerate(pages, 1):
            png = raw / f"app-{i}.png"
            shot(base + path, png, 500, 921, scale=2)
            framed_shot(png, cap, sub, STORE / "android" / f"screenshot-{i}.png")
            framed_shot(png, cap, sub, STORE / "ios" / f"screenshot-6.7-{i}.png", 1290, 2796)
    print("Tayyor.")


if __name__ == "__main__":
    main()
