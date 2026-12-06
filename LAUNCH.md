# Bosim Baraka — ishga tushirish rejasi

Kod tomoni tayyor. Quyidagilar faqat **siz** qila oladigan ishlar: hisob ochish, to'lov qilish, shartnoma imzolash, parol/kalit kiritish.
Tartib muhim: uzoq kutiladiganlarini (⏳) birinchi boshlang — ular parallel ketadi.

## 0. Bugun boshlang (uzoq kutiladi) ⏳

| # | Nima | Qayerda | Qancha vaqt | Narx |
|---|---|---|---|---|
| 1 | **YaTT yoki MChJ** ochish (Payme/Click shartnomasi va soliq uchun shart) | my.gov.uz → "Tadbirkorlik subyektini ro'yxatdan o'tkazish" | 30 daqiqa – 1 kun | bepul / bojxona to'lovi |
| 2 | **Bank hisob raqami** (yuridik/YaTT) | istalgan bank (Kapitalbank, Hamkorbank, Uzum Bank...) | 1 kun | — |
| 3 | **Payme Business** ariza | business.payme.uz → "Ulanish" | 2–5 ish kuni | komissiya ~1–2% |
| 4 | **Click** ariza | click.uz → "Biznes uchun" | 2–5 ish kuni | komissiya ~1–2% |
| 5 | **Eskiz.uz** (SMS) ro'yxat + "Bosim Baraka: tasdiqlash kodi" shablonini tasdiqlatish | my.eskiz.uz | 1 kun | ~70–100 so'm/SMS |
| 6 | **Google Play Console** akkaunt | play.google.com/console | shaxsni tasdiqlash 1–3 kun | $25 (bir marta) |
| 7 | **Apple Developer Program** | developer.apple.com/programs | 1–3 kun (ba'zan uzoqroq) | $99/yil |

> Google'da **shaxsiy** akkaunt bo'lsa, ommaga chiqarishdan oldin **12 ta tester bilan 14 kun yopiq test** majburiy. **Tashkilot** akkaunti (MChJ + D-U-N-S raqami) bu talabdan ozod, lekin D-U-N-S olish 1–4 hafta. Tavsiya: shaxsiy akkaunt bilan hoziroq yopiq testni boshlang — 12 ta tanish chorvadorni tester qiling.

## 1. Domen va server (1–2 soat)

1. **Domen:** `bosimbaraka.uz` hozircha ro'yxatdan o'tmagan (DNS tekshiruvi: NXDOMAIN). Ro'yxatdan o'tkazing: ahost.uz, webname.uz yoki boshqa .uz registratori (~50–100 ming so'm/yil).
2. **Server (VPS):** Ubuntu 24.04, kamida 2 GB RAM. **O'zbekistonda** joylashgan bo'lishi kerak — "Shaxsga doir ma'lumotlar to'g'risida"gi Qonun 27¹-modda (fuqarolar ma'lumotlari O'zbekistonda saqlanadi). Variantlar: UZINFOCOM (uz), ahost.uz VPS, Billur.com, Sarkor. (~150–400 ming so'm/oy)
3. Domen DNS'ida **A yozuvi**: `bosimbaraka.uz` → server IP (va `www` ham).
4. Serverga SSH bilan kirib:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/Erkinovich-fx/BosimBaraka/main/deploy/install.sh -o install.sh
   sudo bash install.sh bosimbaraka.uz info@bosimbaraka.uz
   ```
   Skript: Python, nginx, HTTPS sertifikat, avtomatik ishga tushish, firewall, kunlik zaxira nusxa.
5. Sozlamalarni to'ldiring: `sudo nano /etc/bosimbaraka.env` (har bir qator izohlangan) → `sudo systemctl restart bosimbaraka`.
   - `ADMIN_PHONES` — **o'z raqamingiz**
   - `BOSIM_DEV=0` (aks holda SMS kod ekranda ko'rinadi!)
   - `COMPANY_*` — YaTT/MChJ rekvizitlari (oferta sahifasida chiqadi)
6. Yangilash (keyinchalik): `sudo bash /opt/bosimbaraka/deploy/update.sh`

> **GitHub repozitoriy ochiq (public) bo'lsa**, kod hammaga ko'rinadi — kalitlar u yerda yo'q, lekin xohlasangiz Settings → Danger zone → "Make private" qiling. Unda install.sh uchun serverda `git clone` qilishda GitHub token kerak bo'ladi.

## 2. Kirish (OTP) — ikki usul

**A. Telegram orqali (bepul, tez — tavsiya):**
1. @BotFather → `/newbot` → nom: *Bosim Baraka*, username: masalan `BosimBarakaBot`.
2. `/etc/bosimbaraka.env`: `TG_LOGIN_BOT_TOKEN=...`, `TG_LOGIN_BOT_NAME=BosimBarakaBot`.
3. Admin xabarnomalari (yangi e'lon, to'lov, kunlik hisobot): `TG_ADMIN_CHAT_ID=` — o'z chat ID'ingiz (@userinfobot'dan).

**B. SMS (eskiz.uz):** `ESKIZ_EMAIL`, `ESKIZ_PASSWORD`, `ESKIZ_FROM`. Shablon tasdiqlanmaguncha SMS ketmaydi.

## 3. To'lovlar

**Payme** (merchant.payme.uz → kassa → sozlamalar):
- Endpoint URL: `https://bosimbaraka.uz/api/pay/payme`
- `.env`: `PAYME_MERCHANT_ID`, `PAYME_KEY` (avval **test kaliti** va `PAYME_TEST=1`)
- Payme sandbox'da (test.paycom.uz) barcha testlarni o'tkazing — kod ularga mos yozilgan va avtomatik testlar bilan tekshirilgan (`python tests/test_api.py`).
- Keyin haqiqiy kalit va `PAYME_TEST=0`.
- Fiskal chek: `PAYME_MXIK` (IKPU kodi, tasnif.soliq.uz'dan "e'lon joylashtirish xizmati" uchun) va `PAYME_PACKAGE_CODE`.

**Click** (merchant.click.uz → servis):
- Prepare URL: `https://bosimbaraka.uz/api/pay/click/prepare`
- Complete URL: `https://bosimbaraka.uz/api/pay/click/complete`
- `.env`: `CLICK_SERVICE_ID`, `CLICK_MERCHANT_ID`, `CLICK_SECRET_KEY`, `CLICK_MERCHANT_USER_ID`

Narxlarni admin paneldan o'zgartirasiz: **Admin → Sozlamalar** (har kategoriya, bepul e'lonlar soni, muddat).

## 4. Play Market

1. Play Console → "Create app" → nom: *Bosim Baraka — chorva bozori*, til: o'zbek, Free.
2. **Play App Signing** yoqilgan qoladi (standart). Yuklash fayli: `dist/BosimBaraka-1.0.0.aab`
   (qayta yig'ish: `python android/build.py --release --server https://bosimbaraka.uz --version 1.0.1 --code 11`)
3. ⚠️ **Upload kaliti:** `android/keystore/bosim-upload.jks` + `upload.properties` (paroli). Bu fayllar GitHub'da **yo'q** — ularni USB/bulutga zaxiralang. Yo'qolsa, Google support orqali tiklash mumkin, lekin bir necha kun ketadi.
4. Do'kon sahifasi: matnlar va javoblar — `store/LISTING.md`; rasmlar — `store/android/`.
5. **App access:** tekshiruvchilar uchun `.env` da `REVIEW_PHONE=+998...` va `REVIEW_CODE=123456` qo'ying (oddiy raqam, admin emas) va shuni Play Console'ga yozing.
6. Testing → **Closed testing** → 12+ tester e-maili → 14 kun → keyin Production'ga ariza.

## 5. App Store (Mac kerak emas)

> **$99 to'lashdan oldin sinash:** iPhone'ga bepul Apple ID bilan o'rnatish (7 kun ishlaydi) — [ios/SIDELOAD.md](ios/SIDELOAD.md).

1. App Store Connect → "My Apps" → "+" → Bundle ID `uz.bosimbaraka.app`, nom *Bosim Baraka*.
2. App Store Connect → Users and Access → Integrations → **App Store Connect API** → yangi kalit (App Manager) → `.p8` faylni yuklab oling.
3. GitHub → repo → Settings → Secrets → Actions: `APPLE_TEAM_ID`, `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` (`.p8` faylning base64'i; Windows'da: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("AuthKey_XXX.p8"))`).
4. GitHub → Actions → **iOS TestFlight** → Run workflow. ~15 daqiqada build TestFlight'da paydo bo'ladi.
5. Skrinshotlar: `store/ios/` (6.7"), matnlar: `store/LISTING.md`. Review Notes'ga `REVIEW_PHONE`/`REVIEW_CODE` ni yozing.

> **Xavf (Guideline 4.2):** Apple "faqat sayt ochadigan" ilovalarni rad etishi mumkin. Ilovada kamera/galereya, ulashish, tortib yangilash, offline ekran bor — bu ko'pincha yetadi. Rad etilsa, keyingi qadam: push-bildirishnomalar (yangi xabar, e'lon tasdiqlandi) qo'shish.

## 6. Do'kon to'lov siyosati (xavf)

Google va Apple pullik e'lon joylashni "ilova ichidagi raqamli xizmat" deb hisoblab, o'z to'lov tizimini (Google Play Billing / Apple IAP, 15–30% komissiya) talab qilishi mumkin. Rad etilsa, variantlar:
1. Ilovalarda e'lon joylashni bepul qilish, pullik — faqat saytda (admin sozlamasi bilan qilinadi — menga ayting).
2. Google Play Billing / Apple IAP ni qo'shish (1–2 kunlik ish).

## 7. Esdan chiqishi mumkin bo'lgan narsalar

- [ ] **Soliq:** YaTT/MChJ daromadi bo'yicha soliq rejimi; Payme/Click fiskal cheklari (IKPU kodi).
- [ ] **Oferta va maxfiylik** — rekvizitlarni `.env` ga yozing; iloji bo'lsa yurist ko'rib chiqsin.
- [ ] **Shaxsiy ma'lumotlar bazasi reyestri** — pd.gov.uz'da operator sifatida ro'yxatdan o'tish (shaxsiy ma'lumot qayta ishlovchilar uchun talab).
- [ ] **Veterinariya:** e'lon qoidalarida kasal hayvonlar taqiqlangan; "Vet hujjati bor" belgisi bor.
- [ ] **Support:** `SUPPORT_PHONE`, `SUPPORT_TG` — Yordam sahifasida chiqadi.
- [ ] **Google Search Console** va **Yandex Webmaster** — `https://bosimbaraka.uz/sitemap.xml` ni qo'shing.
- [ ] **Zaxira nusxa:** server kuniga bir marta `/var/lib/bosimbaraka/backups` ga yozadi; haftada bir marta o'z kompyuteringizga ham ko'chiring.
- [ ] **Demo e'lonlar:** ishlab chiqarishda `SEED_DEMO=0` — bo'sh bazadan boshlanadi.
- [ ] **ngrok tokeni** chatda ko'ringan edi — ngrok dashboard'da reset qiling. **Telegram bot tokeni** ham — @BotFather'da `/revoke`.

## Tekshiruv

```bash
python tests/test_api.py     # 30+ test: kirish, pullik e'lon, Payme, Click, admin, sitemap
```
