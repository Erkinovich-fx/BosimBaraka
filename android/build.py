#!/usr/bin/env python3
"""
Bosim Baraka — test APK yig'ish (Gradle'siz: aapt2 + javac + d8 + apksigner).

    python android/build.py                       # standart server: shu kompyuterning Wi-Fi/LAN IP manzili
    python android/build.py --server http://192.168.1.5:8000
    python android/build.py --server https://bosimbaraka.uz --version 0.2.0

Natija: dist/BosimBaraka-<versiya>-test.apk
Vositalar: ANDROID_HOME / JAVA_HOME, bo'lmasa C:/Users/<user>/android-tools/{sdk,jdk}
"""
import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
DIST = ROOT / "dist"
KEYDIR = HERE / "keystore"
PACKAGE = "uz.bosimbaraka.app"
EXE = ".exe" if os.name == "nt" else ""
BAT = ".bat" if os.name == "nt" else ""

TOOLS = Path.home() / "android-tools"
SDK = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or TOOLS / "sdk")
JDK = Path(os.environ.get("JAVA_HOME") or TOOLS / "jdk")


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # paket yuborilmaydi, faqat marshrut aniqlanadi
        return s.getsockname()[0]
    except OSError:
        return "192.168.1.10"
    finally:
        s.close()


def latest(dirpath: Path) -> Path:
    items = sorted((p for p in dirpath.iterdir() if p.is_dir()), key=lambda p: [int(x) if x.isdigit() else x for x in p.name.replace("-", ".").split(".")])
    if not items:
        sys.exit(f"Topilmadi: {dirpath}")
    return items[-1]


def run(cmd, **kw):
    cmd = [str(c) for c in cmd]
    print("  $", " ".join(Path(cmd[0]).name if i == 0 else c for i, c in enumerate(cmd))[:220])
    env = dict(os.environ, JAVA_HOME=str(JDK), PATH=str(JDK / "bin") + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
    if r.returncode != 0:
        print(r.stdout[-4000:], r.stderr[-4000:], sep="\n")
        sys.exit(f"Xato: {Path(cmd[0]).name} (kod {r.returncode})")
    return r


def keystore():
    KEYDIR.mkdir(exist_ok=True)
    ks, props = KEYDIR / "bosim-test.jks", KEYDIR / "keystore.properties"
    if ks.exists() and props.exists():
        pw = dict(l.split("=", 1) for l in props.read_text().splitlines() if "=" in l)["password"]
        return ks, pw
    pw = secrets.token_urlsafe(18)
    run([JDK / "bin" / f"keytool{EXE}", "-genkeypair", "-keystore", ks, "-alias", "bosim", "-keyalg", "RSA",
         "-keysize", "2048", "-validity", "10000", "-storepass", pw, "-keypass", pw,
         "-dname", "CN=Bosim Baraka Test, O=Bosim Baraka, C=UZ"])
    props.write_text(f"# Test imzo kaliti. Gitga qo'shmang.\npassword={pw}\nalias=bosim\n")
    return ks, pw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=None, help="standart server manzili (masalan http://192.168.1.5:8000)")
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--code", type=int, default=1, help="versionCode")
    a = ap.parse_args()
    server = (a.server or f"http://{lan_ip()}:8000").rstrip("/")
    version = f"{a.version}-test"

    bt = latest(SDK / "build-tools")
    plat = latest(SDK / "platforms") / "android.jar"
    print(f"SDK: {SDK}\nbuild-tools: {bt.name}, platform: {plat.parent.name}\nJDK: {JDK}\nServer: {server}\nVersiya: {version}\n")

    shutil.rmtree(BUILD, ignore_errors=True)
    for d in ("gen", "classes", "dex"):
        (BUILD / d).mkdir(parents=True)
    DIST.mkdir(exist_ok=True)

    # 1) Config.java
    cfg = BUILD / "gen" / "uz" / "bosimbaraka" / "app"
    cfg.mkdir(parents=True)
    (cfg / "Config.java").write_text(
        f'package {PACKAGE};\n\nfinal class Config {{\n'
        f'    static final String DEFAULT_SERVER = "{server}";\n'
        f'    static final String VERSION = "{version}";\n}}\n', encoding="utf-8")

    print("[1/6] Resurslar (aapt2)")
    run([bt / f"aapt2{EXE}", "compile", "--dir", HERE / "res", "-o", BUILD / "res.zip"])
    run([bt / f"aapt2{EXE}", "link", "-o", BUILD / "base.apk", "-I", plat, "--manifest", HERE / "AndroidManifest.xml",
         "-A", HERE / "assets", "--java", BUILD / "gen", "--min-sdk-version", "26", "--target-sdk-version", "34",
         "--version-code", a.code, "--version-name", version, BUILD / "res.zip"])

    print("[2/6] Java kompilyatsiya")
    sources = [str(p) for p in (HERE / "src").rglob("*.java")] + [str(p) for p in (BUILD / "gen").rglob("*.java")]
    run([JDK / "bin" / f"javac{EXE}", "-source", "8", "-target", "8", "-Xlint:-options", "-encoding", "UTF-8",
         "-bootclasspath", os.pathsep.join([str(plat), str(bt / "core-lambda-stubs.jar")]),
         "-d", BUILD / "classes", *sources])

    print("[3/6] DEX (d8)")
    classes = [str(p) for p in (BUILD / "classes").rglob("*.class")]
    run([bt / f"d8{BAT}", "--release", "--min-api", "26", "--lib", plat, "--output", BUILD / "dex", *classes])

    print("[4/6] APK yig'ish")
    unaligned = BUILD / "unaligned.apk"
    shutil.copy(BUILD / "base.apk", unaligned)
    with zipfile.ZipFile(unaligned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(BUILD / "dex" / "classes.dex", "classes.dex")
    aligned = BUILD / "aligned.apk"
    run([bt / f"zipalign{EXE}", "-p", "-f", "4", unaligned, aligned])

    print("[5/6] Imzolash")
    ks, pw = keystore()
    out = DIST / f"BosimBaraka-{version}.apk"
    run([bt / f"apksigner{BAT}", "sign", "--ks", ks, "--ks-key-alias", "bosim", "--ks-pass", f"pass:{pw}",
         "--key-pass", f"pass:{pw}", "--out", out, aligned])

    print("[6/6] Tekshirish")
    run([bt / f"apksigner{BAT}", "verify", "--min-sdk-version", "26", out])
    idsig = out.with_suffix(".apk.idsig")
    if idsig.exists():
        idsig.unlink()
    print(f"\nTAYYOR: {out}  ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
