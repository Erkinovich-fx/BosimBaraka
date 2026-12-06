# Do'kon sahifasi matnlari (Play Market / App Store)

Rasmlar: `store/android/` (ikonka 512, banner 1024×500, 4 ta skrinshot 1080×1920), `store/ios/` (ikonka 1024, skrinshotlar 1290×2796).

## Asosiy ma'lumotlar

| Maydon | Qiymat |
|---|---|
| Ilova nomi | Bosim Baraka — chorva bozori |
| Package / Bundle ID | `uz.bosimbaraka.app` |
| Kategoriya | Shopping (Play) / Shopping (App Store) |
| Narx | Bepul (ichida pullik xizmat: e'lon joylash — to'lov Payme/Click orqali, saytdagi xizmat sifatida) |
| Maxfiylik siyosati | https://bosimbaraka.uz/privacy |
| Akkauntni o'chirish | https://bosimbaraka.uz/delete-account |
| Yordam sahifasi | https://bosimbaraka.uz/support |
| Aloqa e-mail | info@bosimbaraka.uz |
| Yosh chegarasi | 18+ emas — "Everyone / 4+" (foydalanuvchi kontenti bor, moderatsiya qilinadi) |

## Qisqa tavsif (80 belgigacha)

**UZ:** Qoramol, qo'y, echki, ot va yem-xashak e'lonlari — butun O'zbekiston bo'yicha.
**RU:** Объявления о продаже КРС, овец, коз, лошадей и кормов по всему Узбекистану.

## To'liq tavsif

**UZ:**
Bosim Baraka — O'zbekistondagi chorvadorlar uchun bozor. Qoramol, qo'y, echki, ot, parranda, yem-xashak, uskuna va veterinariya dorilari e'lonlarini bir joyda toping yoki o'zingiznikini joylang.

• Minglab e'lonlar — kategoriya, viloyat va narx bo'yicha saralash
• Rasm, zot, yosh, bosh soni va narx bilan batafsil e'lonlar
• Sotuvchiga qo'ng'iroq yoki ilova ichidagi chat
• «Qidiryapman» — nima kerakligini yozing, sotuvchilar o'zi bog'lanadi
• Narx indeksi — bozordagi o'rtacha narx va uning o'zgarishi
• Har bir e'lon moderatsiyadan o'tadi, ishonchli sotuvchilar belgilanadi
• Telefon raqam yoki Telegram orqali bir daqiqada kirish — parol kerak emas
• O'zbek va rus tillarida

E'lon joylash narxi kategoriyaga bog'liq, to'lov Payme yoki Click orqali. E'lon 30 kun turadi.

**RU:**
Bosim Baraka — рынок для животноводов Узбекистана. Находите и размещайте объявления о продаже КРС, овец, коз, лошадей, птицы, кормов, оборудования и ветпрепаратов.

• Тысячи объявлений с фильтрами по категории, области и цене
• Подробные объявления с фото, породой, возрастом и ценой
• Звонок продавцу или чат внутри приложения
• «Ищу» — опишите, что нужно, и продавцы свяжутся сами
• Индекс цен — средняя рыночная цена и её динамика
• Все объявления проходят модерацию
• Вход по номеру телефона или через Telegram — без пароля
• Узбекский и русский языки

Стоимость размещения зависит от категории, оплата через Payme или Click. Объявление активно 30 дней.

## Play Console: "Data safety" javoblari

| Savol | Javob |
|---|---|
| Ma'lumot yig'iladimi? | Ha |
| Shifrlab uzatiladimi? | Ha (HTTPS) |
| Foydalanuvchi o'chirishni so'ray oladimi? | Ha (ilovada va /delete-account) |
| **Personal info → Name** | Yig'iladi, ixtiyoriy emas emas — *ixtiyoriy*; maqsad: App functionality, Account management |
| **Personal info → Phone number** | Yig'iladi, majburiy; App functionality, Account management, Fraud prevention |
| **Photos** | Yig'iladi (foydalanuvchi e'longa qo'shgan rasmlar); App functionality |
| **Messages → Other in-app messages** | Yig'iladi; App functionality |
| **Financial info → Purchase history** | Yig'iladi (buyurtma summasi/sanasi); App functionality |
| **App activity → App interactions** | Yig'iladi (anonim statistika); Analytics |
| **Device or other IDs** | Yo'q (anonim tasodifiy identifikator — qurilma ID emas) |
| Uchinchi tomonga berish (sharing) | Yo'q |
| Reklama | Yo'q |

## Play Console: boshqa bo'limlar

- **Content rating (IARC):** Foydalanuvchilar o'zaro muloqot qiladi — "Ha"; foydalanuvchi kontenti — "Ha", moderatsiya bor. Zo'ravonlik/qimor — yo'q. Natija odatda "3+ / Everyone".
- **Target audience:** 18+.
- **Ads:** "No, my app does not contain ads".
- **Government app / Financial features:** Yo'q. (To'lov — xizmat uchun, moliyaviy xizmat emas.)
- **App access:** Ko'rib chiquvchilar uchun sinov akkaunti kerak bo'ladi: Telegram orqali kirish yoki maxsus sinov raqami. `LAUNCH.md` ga qarang.
- **Payments policy (XAVF):** Google pullik e'lon joylashni "raqamli xizmat" deb hisoblashi va Google Play Billing talab qilishi mumkin. OLX kabi e'lon platformalari ko'pincha tashqi to'lov bilan o'tadi, lekin kafolat yo'q. Rad etilsa, variantlar `LAUNCH.md` → "Do'kon to'lov siyosati" bo'limida.

## App Store Connect

- **Subtitle (30):** Chorva bozori bir bosishda
- **Keywords (100):** chorva,mol,qoramol,qo'y,echki,ot,bozor,e'lon,sigir,yem,скот,корова,овцы,бозор,объявления
- **Promotional text:** Endi Telegram orqali ham kirish mumkin!
- **App Review Notes:** sinov akkaunti va to'lov qanday ishlashini yozing (`LAUNCH.md` → App Store).
- **App Privacy:** Contact info (Phone, Name) — App Functionality, linked to user; User Content (Photos, Messages) — App Functionality; Purchases — App Functionality; Usage Data — Analytics, not linked. Tracking: No.
- **Guideline 3.1.1 (XAVF):** Apple pullik e'lon joylashni ilova ichidagi raqamli xizmat deb hisoblab, In-App Purchase talab qilishi mumkin. Rad etilsa — `LAUNCH.md` → "Do'kon to'lov siyosati".
