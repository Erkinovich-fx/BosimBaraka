#!/usr/bin/env python3
"""
Bosim Baraka — Android ilovani yig'ish (Gradle'siz: aapt2 + javac + d8 + apksigner + bundletool).

Test APK (telefonga to'g'ridan-to'g'ri o'rnatish uchun):
    python android/build.py --server https://xxxx.ngrok-free.dev --version 0.3.0 --code 4

Play Market uchun release (AAB + APK):
    python android/build.py --release --server https://bosimbaraka.uz --version 1.0.0 --code 10

Natija: dist/BosimBaraka-<versiya>[-test].apk  va  (release'da) dist/BosimBaraka-<versiya>.aab
Vositalar: ANDROID_HOME / JAVA_HOME, bo'lmasa C:/Users/<user>/android-tools/{sdk,jdk,bundletool}

Kalitlar (android/keystore/, GitHub'ga YUKLANMAYDI):
  bosim-test.jks     — test APK uchun
  bosim-upload.jks   — Play Market "upload key". YO'QOTMANG va zaxiralab qo'ying!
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
MIN_SDK, TARGET_SDK = 26, 36

TOOLS = Path.home() / "android-tools"
SDK = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or TOOLS / "sdk")
JDK = Path(os.environ.get("JAVA_HOME") or TOOLS / "jdk")
BUNDLETOOL = Path(os.environ.get("BUNDLETOOL") or TOOLS / "bundletool" / "bundletool.jar")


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


def run(cmd, secret=None, **kw):
    cmd = [str(c) for c in cmd]
    shown = " ".join(Path(cmd[0]).name if i == 0 else c for i, c in enumerate(cmd))
    if secret:
        shown = shown.replace(secret, "***")
    print("  $", shown[:220])
    env = dict(os.environ, JAVA_HOME=str(JDK), PATH=str(JDK / "bin") + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
    if r.returncode != 0:
        out = (r.stdout[-4000:] + "\n" + r.stderr[-4000:])
        print(out.replace(secret, "***") if secret else out)
        sys.exit(f"Xato: {Path(cmd[0]).name} (kod {r.returncode})")
    return r


def keystore(kind):
    """kind: test | upload. Parol keystore.properties'da (faqat shu kompyuterda)."""
    KEYDIR.mkdir(exist_ok=True)
    ks, props = KEYDIR / f"bosim-{kind}.jks", KEYDIR / f"{kind}.properties"
    if kind == "test" and not props.exists() and (KEYDIR / "keystore.properties").exists():
        props = KEYDIR / "keystore.properties"     # eski nom
    if ks.exists() and props.exists():
        pw = dict(l.split("=", 1) for l in props.read_text().splitlines() if "=" in l)["password"]
        return ks, pw
    if ks.exists():
        sys.exit(f"{ks} bor, lekin paroli ({props.name}) yo'q")
    pw = secrets.token_urlsafe(24)
    cn = "Bosim Baraka Test" if kind == "test" else "Bosim Baraka"
    run([JDK / "bin" / f"keytool{EXE}", "-genkeypair", "-keystore", ks, "-storetype", "JKS", "-alias", "bosim", "-keyalg", "RSA",
         "-keysize", "4096" if kind == "upload" else "2048", "-validity", "10000", "-storepass", pw, "-keypass", pw,
         "-dname", f"CN={cn}, O=Bosim Baraka, L=Tashkent, C=UZ"], secret=pw)
    props.write_text(f"# {kind} imzo kaliti paroli. GitHub'ga qo'shmang, xavfsiz joyda zaxiralang.\npassword={pw}\nalias=bosim\n")
    print(f"  Yangi kalit: {ks.name} (paroli {props.name} faylida)")
    return ks, pw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=None, help="server manzili (release: https://bosimbaraka.uz)")
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--code", type=int, default=1, help="versionCode (har yangi yuklashda oshiring)")
    ap.add_argument("--release", action="store_true", help="Play Market uchun: AAB, upload kaliti, sozlash sahifasisiz")
    a = ap.parse_args()
    if a.release and not a.server:
        sys.exit("--release uchun --server https://bosimbaraka.uz kabi doimiy manzil kerak")
    server = (a.server or f"http://{lan_ip()}:8000").rstrip("/")
    if a.release and not server.startswith("https://"):
        sys.exit("Release ilova faqat https:// server bilan ishlaydi")
    version = a.version if a.release else f"{a.version}-test"

    bt = latest(SDK / "build-tools")
    plat_dir = SDK / "platforms" / f"android-{TARGET_SDK}"
    plat = (plat_dir if plat_dir.is_dir() else latest(SDK / "platforms")) / "android.jar"
    print(f"SDK: {SDK}\nbuild-tools: {bt.name}, platform: {plat.parent.name}\nJDK: {JDK}\nServer: {server}\n"
          f"Versiya: {version} ({a.code}) {'RELEASE' if a.release else 'test'}\n")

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
        f'    static final String VERSION = "{version}";\n'
        f'    static final boolean RELEASE = {"true" if a.release else "false"};\n}}\n', encoding="utf-8")

    # Release: faqat https (sinov versiyasi lokal http serverga ham ulanadi)
    manifest = HERE / "AndroidManifest.xml"
    if a.release:
        text = manifest.read_text(encoding="utf-8")
        assert 'android:usesCleartextTraffic="true"' in text
        manifest = BUILD / "AndroidManifest.xml"
        manifest.write_text(text.replace('android:usesCleartextTraffic="true"', 'android:usesCleartextTraffic="false"'),
                            encoding="utf-8")

    print("[1/7] Resurslar (aapt2)")
    run([bt / f"aapt2{EXE}", "compile", "--dir", HERE / "res", "-o", BUILD / "res.zip"])
    link = [bt / f"aapt2{EXE}", "link", "-I", plat, "--manifest", manifest,
            "-A", HERE / "assets", "--min-sdk-version", MIN_SDK, "--target-sdk-version", TARGET_SDK,
            "--version-code", a.code, "--version-name", version]
    run(link + ["-o", BUILD / "base.apk", "--java", BUILD / "gen", BUILD / "res.zip"])
    if a.release:
        run(link + ["--proto-format", "-o", BUILD / "proto.apk", BUILD / "res.zip"])

    print("[2/7] Java kompilyatsiya")
    sources = [str(p) for p in (HERE / "src").rglob("*.java")] + [str(p) for p in (BUILD / "gen").rglob("*.java")]
    run([JDK / "bin" / f"javac{EXE}", "-source", "8", "-target", "8", "-Xlint:-options", "-encoding", "UTF-8",
         "-bootclasspath", os.pathsep.join([str(plat), str(bt / "core-lambda-stubs.jar")]),
         "-d", BUILD / "classes", *sources])

    print("[3/7] DEX (d8)")
    classes = [str(p) for p in (BUILD / "classes").rglob("*.class")]
    run([bt / f"d8{BAT}", "--release", "--min-api", MIN_SDK, "--lib", plat, "--output", BUILD / "dex", *classes])

    print("[4/7] APK yig'ish")
    unaligned = BUILD / "unaligned.apk"
    shutil.copy(BUILD / "base.apk", unaligned)
    with zipfile.ZipFile(unaligned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(BUILD / "dex" / "classes.dex", "classes.dex")
    aligned = BUILD / "aligned.apk"
    run([bt / f"zipalign{EXE}", "-p", "-f", "4", unaligned, aligned])

    print("[5/7] APK imzolash")
    ks, pw = keystore("upload" if a.release else "test")
    out = DIST / f"BosimBaraka-{version}.apk"
    run([bt / f"apksigner{BAT}", "sign", "--ks", ks, "--ks-key-alias", "bosim", "--ks-pass", f"pass:{pw}",
         "--key-pass", f"pass:{pw}", "--out", out, aligned], secret=pw)
    run([bt / f"apksigner{BAT}", "verify", "--min-sdk-version", MIN_SDK, out])
    idsig = out.with_suffix(".apk.idsig")
    if idsig.exists():
        idsig.unlink()
    print(f"  APK: {out.name} ({out.stat().st_size // 1024} KB)")

    if a.release:
        print("[6/7] AAB (bundletool)")
        if not BUNDLETOOL.exists():
            sys.exit(f"bundletool topilmadi: {BUNDLETOOL}")
        mod = BUILD / "base-module.zip"
        with zipfile.ZipFile(BUILD / "proto.apk") as src, zipfile.ZipFile(mod, "w", zipfile.ZIP_DEFLATED) as z:
            for item in src.infolist():
                n = item.filename
                if n == "AndroidManifest.xml":
                    dest = "manifest/AndroidManifest.xml"
                elif n == "resources.pb" or n.startswith(("res/", "assets/")):
                    dest = n
                else:
                    dest = "root/" + n
                z.writestr(dest, src.read(n))
            z.write(BUILD / "dex" / "classes.dex", "dex/classes.dex")
        aab = DIST / f"BosimBaraka-{version}.aab"
        if aab.exists():
            aab.unlink()
        run([JDK / "bin" / f"java{EXE}", "-jar", BUNDLETOOL, "build-bundle", f"--modules={mod}", f"--output={aab}"])

        print("[7/7] AAB imzolash (upload key)")
        run([JDK / "bin" / f"jarsigner{EXE}", "-keystore", ks, "-storepass", pw, "-keypass", pw,
             "-sigalg", "SHA256withRSA", "-digestalg", "SHA-256", aab, "bosim"], secret=pw)
        run([JDK / "bin" / f"jarsigner{EXE}", "-verify", aab])
        # tekshiruv: AAB'dan qurilmaga mos APK'lar yasab ko'ramiz
        apks = BUILD / "check.apks"
        run([JDK / "bin" / f"java{EXE}", "-jar", BUNDLETOOL, "build-apks", f"--bundle={aab}", f"--output={apks}",
             f"--ks={ks}", f"--ks-pass=pass:{pw}", "--ks-key-alias=bosim", f"--key-pass=pass:{pw}"], secret=pw)
        print(f"  AAB: {aab.name} ({aab.stat().st_size // 1024} KB) — Play Console'ga shu faylni yuklang")
        # SHA-256 (Play Console / App Links uchun)
        r = run([JDK / "bin" / f"keytool{EXE}", "-list", "-v", "-keystore", ks, "-storepass", pw, "-alias", "bosim"], secret=pw)
        sha = next((l.split(":", 1)[1].strip() for l in r.stdout.splitlines() if "SHA256:" in l), "")
        print(f"  Upload key SHA-256: {sha}")

    print(f"\nTAYYOR: {out}")


if __name__ == "__main__":
    main()
