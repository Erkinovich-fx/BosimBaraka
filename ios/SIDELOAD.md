# iPhone'da $99 to'lamasdan sinash (Sideloadly, Windows)

Ilova oddiy Apple ID bilan imzolanadi va **7 kun** ishlaydi, keyin qayta o'rnatiladi. Do'konga chiqarish uchun baribir Apple Developer ($99) kerak.

## 1. IPA faylni olish (GitHub)

1. Kompyuterda server va ngrok ishlab tursin (ngrok manzilini bilib oling).
2. GitHub → **Erkinovich-fx/BosimBaraka** → **Actions** → chapda **"iOS IPA (imzosiz)"** → **Run workflow**.
3. "Ilova ochadigan server" maydoniga ngrok manzilini yozing, masalan `https://conch-baguette-gilled.ngrok-free.dev` → **Run workflow**.
   (Bo'sh qoldirsangiz, ilova `https://bosimbaraka.uz` ni ochadi — u hali ishlamaydi.)
4. ~5–10 daqiqadan keyin run yashil ✓ bo'ladi. Run sahifasining pastida **Artifacts → BosimBaraka-unsigned-ipa** → yuklab oling va zipdan chiqaring → `BosimBaraka-unsigned.ipa`.

## 2. Sideloadly bilan o'rnatish

1. **iTunes** (Apple saytidan, Microsoft Store versiyasi emas) va **iCloud** o'rnatilgan bo'lsin — Sideloadly iPhone bilan shular orqali ishlaydi.
2. **Sideloadly**'ni rasmiy saytidan yuklab oling: sideloadly.io (boshqa saytlardan emas).
3. iPhone'ni USB kabel bilan ulang, telefonda "Bu kompyuterga ishonasizmi?" → **Ishonish**.
4. Sideloadly'da: IPA faylni sudrab tashlang → **Apple account** maydoniga Apple ID yozing → **Start** → parolni so'raydi.
   - Xavfsizlik: Sideloadly uchinchi tomon dasturi. Iloji bo'lsa, **alohida (asosiy bo'lmagan) Apple ID** ishlating.
5. iPhone'da: **Sozlamalar → Umumiy → VPN va qurilmalarni boshqarish** → Apple ID'ingiz → **Ishonish**.
6. iOS 16+ da: **Sozlamalar → Maxfiylik va xavfsizlik → Developer Mode** → yoqing → telefon qayta yonadi → "Yoqish".
7. Bosh ekrandagi **Bosim Baraka**'ni oching.

## Muammolar

| Belgi | Yechim |
|---|---|
| "Untrusted Developer" | 5-qadam |
| Ilova ochilib yopiladi | 6-qadam (Developer Mode) |
| "Internet bilan aloqa yo'q" | Kompyuterda server/ngrok ishlayaptimi; ngrok manzili o'zgargan bo'lsa — IPA'ni yangi manzil bilan qayta yig'ing |
| 7 kundan keyin ochilmaydi | Sideloadly'da qayta **Start** (ma'lumotlar saqlanadi) |
| "Maximum number of apps" | Bepul Apple ID bilan ko'pi bilan 3 ta shunday ilova; eskisini o'chiring |
