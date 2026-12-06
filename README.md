# Bosim Baraka

Chorva bozori: e'lonlar, xaridor so'rovlari, ichki chat, narx indeksi va admin moderatsiya.

**Ishga tushirish rejasi (domen, server, to'lovlar, Play Market, App Store): [LAUNCH.md](LAUNCH.md)**

Imkoniyatlar: pullik e'lon joylash (Payme, Click), SMS (eskiz.uz) yoki Telegram orqali kirish, o'zbek/rus tillari,
real statistika va grafikli admin panel (rollar, sozlamalar, to'lovlar, jurnal), sitemap va ulashish havolalari (`/e/<id>`),
kunlik zaxira, Android (AAB, targetSdk 36) va iOS (GitHub Actions → TestFlight).

- **Backend:** Python 3 (faqat standart kutubxona: `http.server` + `sqlite3`), hech narsa o'rnatish shart emas
- **Frontend:** oddiy HTML/CSS/JS (`public/`)
- **Baza:** `data/bosim.db` (SQLite, birinchi ishga tushishda namunaviy ma'lumot bilan yaratiladi)

## Ishga tushirish

```powershell
python server.py
```

- Sayt: http://localhost:8000
- Admin panel: http://localhost:8000/admin (standart admin raqami: `+998 90 000 00 00`)

Sinov rejimida (`BOSIM_DEV=1`, standart) SMS kod ekranda ko'rsatiladi, haqiqiy SMS yuborilmaydi.

## Sozlamalar (muhit o'zgaruvchilari)

| O'zgaruvchi | Standart | Nima qiladi |
|---|---|---|
| `PORT` | `8000` | Server porti |
| `BOSIM_DEV` | `1` | `1` — SMS kod javobda qaytadi (sinov). Ishlab chiqarishda `0` qiling |
| `ADMIN_PHONES` | `+998900000000` | Admin raqamlari, vergul bilan |
| `AUTO_APPROVE` | `0` | `1` — e'lonlar moderatsiyasiz chiqadi |
| `ESKIZ_EMAIL`, `ESKIZ_PASSWORD`, `ESKIZ_FROM` | — | eskiz.uz orqali haqiqiy SMS yuborish |

Masalan (PowerShell):

```powershell
$env:BOSIM_DEV="0"; $env:ADMIN_PHONES="+998901234567"; python server.py
```

> Eskiz.uz'da SMS matni shabloni (`Bosim Baraka: tasdiqlash kodi XXXXXX`) oldindan tasdiqlangan bo'lishi kerak.

## Rasmlar

Saytdagi barcha suratlar CC0 / Public Domain litsenziyasida (tijoratda ham bepul, muallif ko'rsatish shart emas). Manbalar ro'yxati: `public/assets/CREDITS.md`.

Rasmni almashtirish uchun shu fayllarni o'zingiznikiga almashtiring (nomi bir xil qolsin):

- `public/assets/hero/1.jpg`, `2.jpg`, `3.jpg` — bosh sahifadagi 3 ta katta rasm; `cta.jpg` — pastdagi banner
- `public/assets/categories/<slug>.jpg` — kategoriya rasmlari: `qoramol`, `qoy`, `echki`, `ot`, `parranda`, `boshqa`, `yem`, `uskuna`, `vet`
- `public/assets/seed/<n>.jpg` — namunaviy e'lonlar rasmlari (faqat bo'sh bazaga birinchi marta yoziladi)

Foydalanuvchilar yuklagan e'lon rasmlari `data/uploads/` ga saqlanadi.

## API (qisqacha)

| Metod | Yo'l | Izoh |
|---|---|---|
| GET | `/api/meta`, `/api/stats`, `/api/categories` | Ma'lumotnoma va statistika |
| GET | `/api/price-index?category=qoramol` | O'rtacha narx, 30 kunlik o'zgarish, hududlar |
| POST | `/api/auth/send-code` `{phone}` | SMS kod |
| POST | `/api/auth/verify` `{phone, code}` | Token qaytaradi |
| GET/PATCH/DELETE | `/api/me` | Profil |
| GET | `/api/listings?category=&q=&region=&sort=&limit=&offset=` | E'lonlar ro'yxati |
| GET/PATCH/DELETE | `/api/listings/{id}` | E'lon |
| POST | `/api/listings` | Yangi e'lon (rasmlar base64) |
| POST | `/api/listings/{id}/favorite`, `/report` | Saqlash, shikoyat |
| GET | `/api/my/listings`, `/api/my/favorites` | Kabinet |
| GET/POST/DELETE | `/api/requests` | Xaridor so'rovlari |
| GET | `/api/conversations`, `/api/messages?listing_id=&with=` | Chat |
| POST | `/api/messages` `{listing_id, to, text}` | Xabar yuborish |
| * | `/api/admin/...` | Moderatsiya, shikoyatlar, foydalanuvchilar |

Avtorizatsiya: `Authorization: Bearer <token>`.

## Serverga joylash

Server oddiy Python jarayon — VPS'da `python server.py` ni systemd yoki `nssm` bilan ishga tushiring va oldiga Nginx (HTTPS) qo'ying. `data/` papkasini zaxiralab boring.

## Mobil ilova (Android, test versiya)

Ilova — serverdagi mobil interfeysni (`/app/`) ochadigan Android qobig'i. Telefonda rasm tanlash va suratga olish, qo'ng'iroq qilish, ulashish va "orqaga" tugmasi ishlaydi.

- Mobil interfeys: `public/app/` (brauzerda ham ochiladi: http://localhost:8000/app/)
- Android loyihasi: `android/` (`MainActivity.java`, server manzili sahifasi `assets/setup.html`)
- Tayyor APK: `dist/BosimBaraka-0.2.1-test.apk`

### APK'ni qayta yig'ish

Kerak: JDK 17+ va Android SDK (`platforms;android-34`, `build-tools;34.0.0`). Standart joy: `C:\Users\<user>\android-tools\{jdk,sdk}` yoki `JAVA_HOME` / `ANDROID_HOME`.

```powershell
python android/build.py                                    # server: shu kompyuterning tarmoq IP manzili
python android/build.py --server https://bosimbaraka.uz --version 0.2.0 --code 2
```

Imzo kaliti birinchi yig'ishda `android/keystore/` ga yaratiladi (test uchun). Uni saqlab qo'ying — kalit almashsa, telefondagi ilovani yangilab bo'lmaydi, avval o'chirish kerak bo'ladi.

### Telefonda sinash

1. Kompyuterda `python server.py` ishlab tursin.
2. Telefon va kompyuter bitta tarmoqda (bitta router) bo'lsin.
3. APK'ni telefonga o'tkazing (Telegram, USB, Google Drive) va o'rnating — "Noma'lum manbalardan o'rnatish"ga ruxsat so'raladi.
4. Birinchi ochilishda server manzili so'raladi: `http://<kompyuter-IP>:8000` (masalan `http://192.168.2.7:8000`).

## Internet orqali sinash (ngrok)

Telefon kompyuter bilan bitta Wi-Fi'da bo'lmasa, server ngrok orqali internetga chiqariladi.

1. Bir marta: ngrok akkauntidagi tokenni kiriting: `ngrok config add-authtoken <TOKEN>`
2. `ishga_tushirish.bat` ni ikki marta bosing — server va ngrok alohida oynalarda ochiladi.
3. ngrok oynasidagi `Forwarding  https://....ngrok-free...` manzili — sayt va ilova manzili.
4. Ilovada: Profil → Server manzili (yoki birinchi ochilishda) shu manzilni kiriting.

Bepul ngrok'da manzil har qayta ishga tushganda o'zgaradi (doimiy domen olsangiz o'zgarmaydi).
Saytni brauzerda ochganda ngrok bir marta ogohlantirish sahifasini ko'rsatadi — "Visit Site" ni bosing; ilovada bu sahifa chiqmaydi.

**Xavfsizlik:** sinov rejimida (`BOSIM_DEV=1`) oddiy raqamlar uchun SMS kod ekranda ko'rinadi — ya'ni internetdagi istalgan odam istalgan oddiy raqam nomidan kira oladi. Admin raqamlari uchun kod ekranda chiqmaydi, faqat server oynasida `[ADMIN KOD]` qatorida. Haqiqiy foydalanuvchilarga ochishdan oldin eskiz.uz SMS'ni ulang va `BOSIM_DEV=0` qiling.

## Yuklanish qo'zichog'i

Sayt va ilovada nimadir yuklanayotganda oq qo'zichoq yugurib o'tadi va "baa" deydi (`public/js/lamb.js`, `public/css/lamb.css`).
Ovoz brauzerda sintez qilinadi; haqiqiy yozuv qo'ymoqchi bo'lsangiz — `public/assets/sounds/baa.mp3` faylini qo'ying, avtomatik o'shani ijro etadi.
Ovoz 4 soniyada ko'pi bilan bir marta chiqadi; o'chirish: saytda pastki qismdagi "🔊 Ovoz", ilovada Profil → Qo'zichoq ovozi.
