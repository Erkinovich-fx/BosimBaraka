/* ===================== Bosim Baraka — til (o'zbek / rus) =====================
 * Sahifa o'zbek tilida yoziladi; rus tili tanlanganda matnlar shu lug'at bo'yicha
 * avtomatik almashtiriladi (dinamik qo'shilgan elementlar ham — MutationObserver).
 * Yangi matn qo'shsangiz: RU ga  "O'zbekcha": "Ruscha"  juftligini qo'shing.
 */
(() => {
"use strict";
const KEY = "bb_lang";
const saved = localStorage.getItem(KEY);
const lang = saved || ((navigator.language || "").toLowerCase().startsWith("ru") ? "ru" : "uz");

const RU = {
  // --- umumiy
  "Bosim Baraka · Chorva bozori": "Bosim Baraka · Скотный рынок",
  "Bosim Baraka — chorva bozori bir bosishda": "Bosim Baraka — скотный рынок в один клик",
  "Chorva savdosi endi": "Торговля скотом теперь", "bir bosishda": "в один клик",
  "Qoramol, qo'y, echki, ot va yem-xashak — butun O'zbekiston bo'yicha bitta joyda. E'lon bering, sotuvchi bilan to'g'ridan-to'g'ri bog'laning va bozordagi narxni bilib turing.":
    "КРС, овцы, козы, лошади и корма — по всему Узбекистану в одном месте. Подавайте объявления, связывайтесь с продавцом напрямую и следите за рыночными ценами.",
  "Imkoniyatlar": "Возможности", "E'lonlar": "Объявления", "Xaridorlar": "Покупатели", "Ilova": "Приложение", "Savollar": "Вопросы",
  "+ E'lon berish": "+ Подать объявление", "E'lon berish": "Подать объявление", "Kirish": "Войти", "Chiqish": "Выйти", "Menyu": "Меню",
  "Qidirish": "Найти", "Zot, hayvon yoki tuman...": "Порода, животное или район...", "Izlash": "Поиск",
  "faol e'lon": "активных объявлений", "kategoriya": "категорий", "xaridor so'rovi": "запросов покупателей", "foydalanuvchi": "пользователей",
  "Narx indeksi": "Индекс цен", "Narx indeksi ·": "Индекс цен ·", "Narx indeksi · Qoramol": "Индекс цен · КРС", "· o'rtacha": "· средняя",
  "Xaridorlar qidiryapti": "Покупатели ищут", "ta faol so'rov": "активных запросов", "ta faol e'lon": "активных объявлений",
  "Kategoriyalar": "Категории", "Barchasi": "Все", "Barcha hududlar": "Все регионы", "Saralash": "Сортировка",
  "Eng yangi": "Сначала новые", "Arzonroq": "Сначала дешевле", "Qimmatroq": "Сначала дороже", "Ko'p ko'rilgan": "Популярные",
  "So'nggi e'lonlar": "Последние объявления", "Yangi joylangan e'lonlar.": "Недавно размещённые объявления.",
  "Yana ko'rsatish": "Показать ещё", "Yana e'lonlar...": "Ещё объявления...", "Hech narsa topilmadi": "Ничего не найдено",
  "Hech narsa topilmadi. Boshqa so'z bilan qidirib ko'ring yoki": "Ничего не найдено. Попробуйте другой запрос или",
  "so'rov qoldiring": "оставьте запрос", "✕ tozalash": "✕ сбросить", "Qidiruv:": "Поиск:", "ta e'lon topildi": "объявлений найдено",
  "Kelishiladi": "Договорная", "Narxi kelishiladi": "Цена договорная", "so'm": "сум",
  "Shoshilinch": "Срочно", "Shoshilinch sotiladi": "Срочная продажа", "Vet hujjati bor": "Есть ветсправка", "Vet hujjati belgisi": "Отметка о ветсправке",
  "Yuklanmoqda...": "Загрузка...", "E'lonlar yuklanmoqda...": "Загрузка объявлений...", "Yana e'lonlar yuklanmoqda...": "Загружаем ещё...",
  "E'lon ochilmoqda...": "Открываем объявление...", "Baa-a-a": "Бе-е-е",
  "Xatolik": "Ошибка", "Xatolik yuz berdi": "Произошла ошибка", "Server bilan aloqa yo'q": "Нет связи с сервером",
  "Internet yoki server bilan aloqa yo'q": "Нет связи с интернетом или сервером", "Server ishlamayapti:": "Сервер не работает:",
  "Qayta urinish": "Повторить", "Yopish": "Закрыть", "Bekor qilish": "Отмена", "Saqlash": "Сохранить", "Saqlandi": "Сохранено",
  "Tahrirlash": "Редактировать", "O'chirish": "Удалить", "O'chirildi": "Удалено", "Yuborish": "Отправить", "Yuborilmoqda...": "Отправка...",
  "Tanlang": "Выберите", "Yangilandi": "Обновлено", "Holat yangilandi": "Статус обновлён", "Olib tashlash": "Убрать",
  "Tasdiqlash": "Подтвердить", "Xush kelibsiz!": "Добро пожаловать!", "Tizimdan chiqdingiz": "Вы вышли из аккаунта",
  "Havola nusxalandi": "Ссылка скопирована", "Bozor": "Рынок", "Qidiryapman": "Ищу", "Xabarlar": "Сообщения", "Profil": "Профиль",
  "Bosim": "Bosim", "Baraka": "Baraka",

  // --- imkoniyatlar / landing
  "Bozor uchun kerakli hamma narsa": "Всё необходимое для рынка",
  "Sotuvchi, xaridor va xizmat ko'rsatuvchilar uchun bitta platforma.": "Единая платформа для продавцов, покупателей и сервисов.",
  "Minglab e'lonlar — kategoriya, hudud va narx bo'yicha saralang.": "Тысячи объявлений — фильтруйте по категории, региону и цене.",
  "Hayvon, yem va uskunalarni rasm va narxi bilan joylang yoki toping.": "Размещайте или находите животных, корма и оборудование с фото и ценой.",
  "Bozor narxini biling": "Знайте рыночную цену",
  "Kategoriya va hudud bo'yicha o'rtacha narx va uning o'zgarishini kuzating.": "Следите за средней ценой и её изменением по категории и региону.",
  "Kategoriya va hudud bo'yicha o'rtacha narx — sotishdan oldin solishtiring.": "Средняя цена по категории и региону — сравните перед продажей.",
  "Ichki chat": "Внутренний чат", "Raqamsiz ichki chat": "Чат без раскрытия номера",
  "Sotuvchiga sayt ichida yozing — raqamingizni oshkor qilish shart emas.": "Пишите продавцу прямо на сайте — номер раскрывать не нужно.",
  "Ishonchli sotuvchilar": "Надёжные продавцы", "Ishonch": "Доверие", "Tekshirilgan e'lonlar": "Проверенные объявления",
  "Tasdiqlangan profil, vet hujjati va shikoyat tizimi — firibgarlikdan himoya.": "Подтверждённый профиль, ветсправка и система жалоб — защита от мошенников.",
  "Har bir e'lon moderatsiyadan o'tadi, ishonchli sotuvchilar belgi bilan ajratiladi.": "Каждое объявление проходит модерацию, надёжные продавцы отмечены значком.",
  "Har bir e'lon moderatsiyadan o'tadi": "Каждое объявление проходит модерацию",
  "Xizmatlar": "Услуги", "Veterinar, tashuvchi, qassob va yem yetkazib beruvchilarni hududingizdan toping.": "Найдите ветеринара, перевозчика, мясника и поставщиков кормов в своём регионе.",
  "Butun O'zbekiston": "Весь Узбекистан",
  "Nima kerakligini yozib qoldiring — sotuvchilarning o'zi sizga murojaat qiladi.": "Опишите, что нужно, — продавцы сами свяжутся с вами.",
  "Nima kerakligini yozing — sotuvchilar o'zlari bog'lanadi.": "Напишите, что нужно, — продавцы сами свяжутся.",
  "+ So'rov qoldirish": "+ Оставить запрос", "So'rov qoldirish": "Оставить запрос", "Hozircha so'rovlar yo'q": "Пока нет запросов",
  "Sizda shu narsa bormi? Xaridor bilan bog'laning.": "Есть такой товар? Свяжитесь с покупателем.",
  "Mobil ilova": "Мобильное приложение", "Butun bozor cho'ntagingizda": "Весь рынок в вашем кармане",
  "Uch qadamda boshlang": "Начните в три шага", "Telefon raqam bilan kiring": "Войдите по номеру телефона",
  "Parol kerak emas — SMS kod bilan bir daqiqada.": "Без пароля — по SMS-коду за минуту.",
  "E'lon bering yoki qidiring": "Подайте или найдите объявление", "Sotuvchi bilan kelishing": "Договоритесь с продавцом",
  "Qo'ng'iroq qiling yoki chatda yozing.": "Позвоните или напишите в чат.", "Kategoriya, hudud va narx bo'yicha kerakli e'lonni toping.": "Найдите нужное объявление по категории, региону и цене.",
  "Ko'p beriladigan savollar": "Частые вопросы", "Qanday ro'yxatdan o'taman?": "Как зарегистрироваться?",
  "Telefon raqamingizni kiriting va SMS orqali kelgan kodni yozing. Parol kerak emas.": "Введите номер телефона и код из SMS. Пароль не нужен.",
  "Bosim Baraka'dan foydalanish pullikmi?": "Использование Bosim Baraka платное?",
  "E'lonim qachon chiqadi?": "Когда опубликуют моё объявление?",
  "Har bir e'lon moderatsiyadan o'tadi — odatda bir necha soat ichida. Holatini «Mening e'lonlarim» bo'limida kuzatasiz.":
    "Каждое объявление проходит модерацию — обычно в течение нескольких часов. Статус видно в разделе «Мои объявления».",
  "Sotuvchiga qanday ishonaman?": "Как доверять продавцу?",
  "«Tasdiqlangan sotuvchi» va «Vet hujjati bor» belgilariga e'tibor bering. Shubhali e'lon bo'lsa, «Shikoyat» tugmasi orqali xabar bering.":
    "Обращайте внимание на значки «Проверенный продавец» и «Есть ветсправка». Если объявление подозрительное — нажмите «Пожаловаться».",
  "Bugunoq boshlang": "Начните сегодня", "Bugunoq boshlang — bepul": "Начните сегодня",
  "Ro'yxatdan o'tish bir daqiqa vaqt oladi.": "Регистрация занимает минуту.",
  "Ro'yxatdan o'tish, qidirish va sotuvchiga yozish bepul. E'lon joylash kategoriyaga qarab 5 000 so'mdan boshlanadi va 30 kun turadi. To'lov Payme yoki Click orqali.":
    "Регистрация, поиск и переписка с продавцом бесплатны. Размещение объявления — от 5 000 сум в зависимости от категории, срок 30 дней. Оплата через Payme или Click.",
  "Ommaviy oferta": "Публичная оферта", "Maxfiylik siyosati": "Политика конфиденциальности", "Yordam": "Помощь",
  "Akkauntni o'chirish": "Удалить аккаунт", "🔊 Ovoz: yoqilgan": "🔊 Звук: включён", "🔇 Ovoz: o'chirilgan": "🔇 Звук: выключен",

  // --- kirish
  "Kirish / Ro'yxatdan o'tish": "Вход / Регистрация", "Kirish / Ro'yxatdan o'tish →": "Вход / Регистрация →",
  "Telefon raqamingizni kiriting — SMS orqali kod yuboramiz.": "Введите номер телефона — мы отправим код по SMS.",
  "Telefon raqamingizni kiriting — SMS orqali kod yuboramiz. Parol kerak emas.": "Введите номер телефона — мы отправим код по SMS. Пароль не нужен.",
  "Telefon raqam": "Номер телефона", "Kod olish": "Получить код", "SMS kod": "SMS-код", "raqamiga 6 xonali kod yubordik.": "— отправили 6-значный код.",
  "Kodni qayta yuborish": "Отправить код ещё раз", "Qayta yuborish": "Отправить ещё раз", "Qayta yuborish (": "Отправить ещё раз (",
  "Telegram orqali kiring — raqamingizni bot orqali tasdiqlaysiz. Parol kerak emas.": "Войдите через Telegram — номер подтверждается через бота. Пароль не нужен.",
  "Telefon raqam orqali kirish": "Войти по номеру телефона",
  "🚩 Shikoyat qilish": "🚩 Пожаловаться", "🚩 Shikoyat": "🚩 Жалоба", "⛔ Bloklash": "⛔ Заблокировать", "Bloklash": "Заблокировать",
  "Blokdan chiqarish": "Разблокировать", "Haqorat yoki tahdid": "Оскорбление или угроза", "Spam yoki reklama": "Спам или реклама",
  "Shu foydalanuvchini bloklash": "Заблокировать этого пользователя", "Foydalanuvchi bloklandi": "Пользователь заблокирован",
  "Blokdan chiqarildi": "Пользователь разблокирован", "Shikoyat yuborildi. Moderator ko'rib chiqadi": "Жалоба отправлена. Модератор её рассмотрит",
  "Siz bu foydalanuvchini blokladingiz.": "Вы заблокировали этого пользователя.", "Bu foydalanuvchiga xabar yuborib bo'lmaydi.": "Этому пользователю нельзя написать.",
  "Siz bu foydalanuvchini blokladingiz. Yozish uchun blokdan chiqaring": "Вы заблокировали этого пользователя. Разблокируйте, чтобы написать",
  "Bu foydalanuvchiga xabar yuborib bo'lmaydi": "Этому пользователю нельзя отправить сообщение",
  "Bu foydalanuvchini bloklaysizmi? U sizga yoza olmaydi.": "Заблокировать этого пользователя? Он не сможет вам писать.",
  
  "SMS orqali kirish hozircha ishlamaydi. Iltimos, Telegram orqali kiring": "Вход по SMS пока недоступен. Пожалуйста, войдите через Telegram",
  "Sinov rejimi: kodingiz": "Тестовый режим: ваш код", "yoki": "или", "Telegram orqali kirish": "Войти через Telegram",
  "✈️ Telegram orqali kirish": "✈️ Войти через Telegram", "Telegram'ni ochish": "Открыть Telegram",
  "Telegram'da botni oching va": "Откройте бота в Telegram и нажмите", "«📱 Raqamni yuborish»": "«📱 Отправить номер»",
  "tugmasini bosing. Shundan so'ng shu yerga qayting.": ". Затем вернитесь сюда.", "Tasdiqlash kutilmoqda...": "Ожидаем подтверждения...",
  "Kirish orqali": "Входя, вы соглашаетесь с", "foydalanish shartlari": "условиями использования", "va": "и",
  "maxfiylik siyosati": "политикой конфиденциальности", "ga rozilik bildirasiz.": ".",
  "E'lon berish, sotuvchiga yozish va saqlash uchun kiring.": "Войдите, чтобы подавать объявления, писать продавцам и сохранять.",
  "Bosim Baraka'ga xush kelibsiz": "Добро пожаловать в Bosim Baraka",
  "Tanishib olaylik": "Давайте познакомимся", "Ismingiz e'lonlaringizda ko'rinadi.": "Ваше имя будет видно в объявлениях.",
  "Ism": "Имя", "Ismingiz": "Ваше имя", "Hudud": "Регион", "Hududni tanlang": "Выберите регион", "Viloyat": "Область", "Viloyatni tanlang": "Выберите область",
  "Profilni tahrirlash": "Редактировать профиль", "Telefon raqam tasdiqlangan": "Номер подтверждён",

  // --- e'lon
  "Kategoriya": "Категория", "Zot": "Порода", "Yoshi": "Возраст", "Soni": "Количество", "Soni (": "Количество (", "Ko'rishlar": "Просмотры",
  "joylangan · №": "размещено · №", "📞 Raqamni ko'rsatish": "📞 Показать номер", "💬 Chatda yozish": "💬 Написать в чат",
  "♡ Saqlash": "♡ Сохранить", "♥ Saqlangan": "♥ Сохранено", "⚑ Shikoyat": "⚑ Пожаловаться", "Qo'ng'iroq": "Позвонить",
  "Saqlanganlarga qo'shildi": "Добавлено в избранное", "Saqlanganlardan olindi": "Удалено из избранного",
  "Shikoyat qilish": "Пожаловаться", "E'londa nima noto'g'ri?": "Что не так с объявлением?", "Shikoyat sababi": "Причина жалобы",
  "Firibgarlik": "Мошенничество", "Noto'g'ri narx yoki ma'lumot": "Неверная цена или информация", "Hayvon allaqachon sotilgan": "Животное уже продано",
  "Taqiqlangan kontent": "Запрещённый контент", "Qo'shimcha izoh (ixtiyoriy)": "Комментарий (необязательно)",
  "Shikoyat yuborildi. Rahmat!": "Жалоба отправлена. Спасибо!", "Shubhali e'londan shikoyat": "Жалоба на подозрительное объявление",
  "ta faol e'lon ": "активных объявлений", "Sotuvchi": "Продавец", "Mening e'lonlarim": "Мои объявления",
  "Yangi e'lon": "Новое объявление", "+ Yangi e'lon": "+ Новое объявление", "E'lonni tahrirlash": "Редактирование объявления",
  "O'zgartirilgan e'lon qayta moderatsiyadan o'tadi.": "Изменённое объявление снова пройдёт модерацию.",
  "Ma'lumotlarni to'ldiring — e'lon moderatsiyadan so'ng chiqadi.": "Заполните данные — объявление появится после модерации.",
  "Sarlavha": "Заголовок", "Sarlavhani yozing": "Введите заголовок", "Narx, so'm": "Цена, сум", "(bo'sh qoldirsangiz — «Kelishiladi»)": "(пусто — «Договорная»)",
  "Tuman": "Район", "Tavsif": "Описание", "Aloqa uchun telefon": "Телефон для связи", "Rasmlar": "Фото", "(6 tagacha)": "(до 6)",
  "E'lonni joylash": "Разместить объявление", "Joylash": "Разместить", "Kategoriyani tanlang": "Выберите категорию",
  "Masalan: Golshtin sigir, sog'in": "Например: Голштинская корова, дойная", "Hayvon holati, sut miqdori, hujjatlari...": "Состояние, удой, документы...",
  "E'lon chop etildi!": "Объявление опубликовано!", "E'lon moderatsiyaga yuborildi": "Объявление отправлено на модерацию",
  "Rasmni o'qib bo'lmadi": "Не удалось прочитать фото", "E'lon o'chirildi": "Объявление удалено",
  "E'lonni butunlay o'chirasizmi? Buni qaytarib bo'lmaydi.": "Удалить объявление навсегда? Это необратимо.", "E'lonni o'chirasizmi?": "Удалить объявление?",
  "Mening kabinetim": "Мой кабинет", "E'lonlarim": "Мои объявления", "Saqlanganlar": "Избранное",
  "Sizda hali e'lon yo'q": "У вас пока нет объявлений", "Hali e'lon yo'q": "Пока нет объявлений", "Hali hech narsa saqlanmagan": "Пока ничего не сохранено",
  "Sotildi": "Продано", "Faollashtirish": "Активировать", "To'lash": "Оплатить", "Uzaytirish": "Продлить",
  "To'lanmagan": "Не оплачено", "Moderatsiyada": "На модерации", "Faol": "Активно", "Rad etilgan": "Отклонено", "Sotilgan": "Продано",
  "Arxivda": "В архиве", "Muddati tugagan": "Срок истёк",
  "3 daqiqada e'lon bering": "Подайте объявление за 3 минуты", "4 qadam: kategoriya, rasm, narx va hudud — tayyor.": "4 шага: категория, фото, цена и регион — готово.",
  "Nima sotasiz?": "Что продаёте?", "Nima kerak? Bo'limni tanlang.": "Что нужно? Выберите раздел.", "Rasmlar qo'shing": "Добавьте фото",
  "6 tagacha rasm. Birinchi rasm asosiy bo'ladi. Yaxshi yorug'likda, hayvonni to'liq ko'rsatib suratga oling.": "До 6 фото. Первое — главное. Снимайте при хорошем освещении, животное целиком.",
  "Rasmli e'lonlar 5 barobar ko'p ko'riladi.": "Объявления с фото смотрят в 5 раз чаще.", "Rasm qo'shaman": "Добавлю фото",
  "Rasmsiz davom etasizmi?": "Продолжить без фото?", "Rasmsiz davom etish": "Продолжить без фото",
  "Narxni yozing yoki «Kelishiladi»ni yoqing": "Укажите цену или включите «Договорная»", "Hudud va aloqa": "Регион и контакты",
  "Ma'lumotlar": "Данные", "E'lon": "Объявление", "e'lon": "объявление", "(ixtiyoriy)": "(необязательно)",
  "E'lon moderatsiyadan o'tgach chiqadi — odatda bir necha soat ichida.": "Объявление появится после модерации — обычно в течение нескольких часов.",
  "Bozorga qaytish": "Вернуться на рынок", "Saytni ochish": "Открыть сайт",

  // --- to'lov
  "To'lov": "Оплата", "To'lov summasi": "Сумма к оплате", "E'lonni joylashtirish": "Размещение объявления", "E'lon muddatini uzaytirish": "Продление объявления",
  "kun davomida saytda va ilovada ko'rinadi": "дней на сайте и в приложении", "Payme orqali to'lash": "Оплатить через Payme", "Click orqali to'lash": "Оплатить через Click",
  "Sinov to'lovi (haqiqiy pul yechilmaydi)": "Тестовая оплата (деньги не списываются)",
  "To'lov tizimlari hali ulanmagan. Iltimos, keyinroq urinib ko'ring.": "Платёжные системы ещё не подключены. Попробуйте позже.",
  "To'lovdan so'ng e'lon moderatsiyadan o'tib chop etiladi.": "После оплаты объявление пройдёт модерацию и будет опубликовано.",
  "To'lov qabul qilindi! E'lon moderatsiyaga yuborildi.": "Оплата получена! Объявление отправлено на модерацию.",
  "Buyurtma bekor qilingan.": "Заказ отменён.", "E'lon joylash narxi:": "Стоимость размещения:", "kun. To'lov Payme yoki Click orqali.": "дней. Оплата через Payme или Click.",

  // --- chat / so'rovlar
  "Sotuvchi va xaridorlar bilan yozishmalar": "Переписка с продавцами и покупателями", "Hali xabarlar yo'q.": "Сообщений пока нет.",
  "Hali xabarlar yo'q. E'lon sahifasidan sotuvchiga yozing.": "Сообщений пока нет. Напишите продавцу со страницы объявления.",
  "E'lon sahifasidan sotuvchiga yozing.": "Напишите продавцу со страницы объявления.",
  "Salom yozing — javob shu yerda ko'rinadi.": "Напишите «Здравствуйте» — ответ появится здесь.",
  "Salom yozing — sotuvchi javob berganda shu yerda ko'rasiz.": "Напишите «Здравствуйте» — ответ продавца появится здесь.",
  "Xabar yozing...": "Напишите сообщение...", "Nima qidiryapsiz?": "Что ищете?", "Byudjet, so'm": "Бюджет, сум",
  "So'rovni joylash": "Разместить запрос", "So'rovingiz joylandi": "Ваш запрос размещён", "So'rovni o'chirasizmi?": "Удалить запрос?",
  "Bog'lanish": "Связаться",

  // --- profil / ilova
  "Server manzili": "Адрес сервера", "Qo'zichoq ovozi": "Звук ягнёнка", "Akkaunt o'chirildi": "Аккаунт удалён",
  "Akkauntingiz va barcha e'lonlaringiz butunlay o'chiriladi. Davom etasizmi?": "Аккаунт и все объявления будут удалены навсегда. Продолжить?",
  "Akkauntingiz, barcha e'lonlaringiz va xabarlaringiz butunlay o'chiriladi. Buni qaytarib bo'lmaydi.": "Аккаунт, все объявления и сообщения будут удалены навсегда. Это необратимо.",
  "Ha, butunlay o'chirish": "Да, удалить навсегда", "Buni qaytarib bo'lmaydi.": "Это необратимо.", "Foydalanuvchi": "Пользователь",
  "Til": "Язык", "Til / Язык": "Til / Язык", "To'lovlarim": "Мои платежи",
  "⚙️ Saytda texnik ishlar olib borilmoqda. Ba'zi funksiyalar vaqtincha ishlamasligi mumkin.": "⚙️ На сайте ведутся технические работы. Некоторые функции могут временно не работать.",

  // --- vaqt
  "hozirgina": "только что", "daqiqa oldin": "мин. назад", "daq oldin": "мин. назад", "soat oldin": "ч. назад", "kun oldin": "дн. назад", "oy oldin": "мес. назад", "kecha": "вчера",

  // --- kategoriyalar va hududlar (serverdan keladi)
  "Qoramol": "КРС", "Qo'y": "Овцы", "Echki": "Козы", "Ot": "Лошади", "Parranda": "Птица", "Boshqa hayvonlar": "Другие животные",
  "Yem-xashak": "Корма", "Uskuna": "Оборудование", "Veterinariya dorilari": "Ветпрепараты",
  "Toshkent shahri": "г. Ташкент", "Toshkent viloyati": "Ташкентская обл.", "Andijon": "Андижан", "Buxoro": "Бухара", "Farg'ona": "Фергана",
  "Jizzax": "Джизак", "Xorazm": "Хорезм", "Namangan": "Наманган", "Navoiy": "Навои", "Qashqadaryo": "Кашкадарья",
  "Qoraqalpog'iston": "Каракалпакстан", "Samarqand": "Самарканд", "Sirdaryo": "Сырдарья", "Surxondaryo": "Сурхандарья",

  // --- server xabarlari
  "Telefon raqam noto'g'ri. Masalan: +998 90 123 45 67": "Неверный номер. Например: +998 90 123 45 67",
  "Kod noto'g'ri": "Неверный код", "Kod eskirgan. Yangi kod so'rang": "Код устарел. Запросите новый",
  "Urinishlar ko'p bo'ldi. Yangi kod so'rang": "Слишком много попыток. Запросите новый код",
  "Avval tizimga kiring": "Сначала войдите в аккаунт", "Akkaunt bloklangan": "Аккаунт заблокирован",
  "Bu raqamga juda ko'p kod so'raldi. 1 soatdan keyin urinib ko'ring": "Слишком много запросов кода. Попробуйте через час",
  "Juda ko'p so'rov. Birozdan keyin urinib ko'ring": "Слишком много запросов. Попробуйте чуть позже",
  "E'lon topilmadi": "Объявление не найдено", "Hudud noto'g'ri": "Неверный регион", "Kategoriya noto'g'ri": "Неверная категория",
  "E'lon muddati tugagan. Qayta faollashtirish uchun to'lov qiling": "Срок объявления истёк. Оплатите продление",
  "Havola eskirgan. Qaytadan urinib ko'ring": "Ссылка устарела. Попробуйте снова",
};

// Qismiy almashtirish (raqam yoki nom bilan birga keladigan matnlar uchun)
const RU_PARTS = [
  ["ta faol e'lon", "активных объявлений"], ["ta e'lon topildi", "объявлений найдено"], ["ta faol so'rov", "активных запросов"],
  ["daqiqa oldin", "мин. назад"], ["soat oldin", "ч. назад"], ["kun oldin", "дн. назад"], ["oy oldin", "мес. назад"],
  [" joylangan · №", " размещено · №"], ["Kodni qayta so'rashdan oldin", "Перед повторным запросом подождите"], ["soniya kuting", "сек."],
  [" so'm", " сум"], ["Kelishiladi", "Договорная"], [/(\d)\s*bosh\b/g, "$1 гол."], [/(\d)\s*dona\b/g, "$1 шт."],
  [/(\d+) e'lon\b/g, "$1 объявл."], [/(\d+) kun\b/g, "$1 дн."], ["Byudjet:", "Бюджет:"], ["kelishiladi", "договорная"],
  ["✓ Tasdiqlangan", "✓ Проверен"], ["Admin panel", "Админ-панель"], ["tanlandi", "выбрано"],
];

const I18N = {
  lang,
  t(s) { return lang === "ru" && RU[s] ? RU[s] : s; },
  set(l) { localStorage.setItem(KEY, l); location.reload(); },
  toggle() { this.set(lang === "ru" ? "uz" : "ru"); },
};
window.I18N = I18N;
document.documentElement.lang = lang;

function trText(s) {
  const key = s.replace(/\s+/g, " ").trim();
  if (!key) return s;
  if (RU[key]) return s.replace(key, RU[key]);
  let out = s, changed = false;
  for (const [a, b] of RU_PARTS) {
    if (a instanceof RegExp) { const n = out.replace(a, b); if (n !== out) { out = n; changed = true; } }
    else if (out.includes(a)) { out = out.split(a).join(b); changed = true; }
  }
  return changed ? out : s;
}
const ATTRS = ["placeholder", "title", "aria-label"];
function walk(root) {
  if (root.nodeType === 3) {
    const v = trText(root.nodeValue);
    if (v !== root.nodeValue) root.nodeValue = v;
    return;
  }
  if (root.nodeType !== 1 || root.tagName === "SCRIPT" || root.tagName === "STYLE" || root.closest?.("[data-noi18n]")) return;
  for (const a of ATTRS) {
    const v = root.getAttribute && root.getAttribute(a);
    if (v) { const t = trText(v); if (t !== v) root.setAttribute(a, t); }
  }
  if ((root.tagName === "INPUT" && (root.type === "submit" || root.type === "button")) && root.value) root.value = trText(root.value);
  for (const c of root.childNodes) walk(c);
}

if (lang === "ru") {
  const start = () => {
    walk(document.body);
    document.title = trText(document.title);
    new MutationObserver((muts) => {
      for (const m of muts) {
        if (m.type === "characterData") { walk(m.target); continue; }
        m.addedNodes.forEach(walk);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-action=lang], .langbtn").forEach((b) => { b.textContent = lang === "ru" ? "UZ" : "RU"; });
});
})();
