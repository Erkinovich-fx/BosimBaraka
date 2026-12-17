/* ===================== Bosim Baraka — frontend ===================== */
(() => {
"use strict";

// ---------- yordamchilar ----------
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const fmtPrice = (n) => (n == null ? "Kelishiladi" : `${num(n)} so'm`);
const initials = (name, phone) => (name || "").trim().split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase() || (phone || "").slice(-2);

function timeAgo(ts) {
  const d = Math.max(0, Date.now() / 1000 - ts);
  if (d < 60) return "hozirgina";
  if (d < 3600) return `${Math.floor(d / 60)} daqiqa oldin`;
  if (d < 86400) return `${Math.floor(d / 3600)} soat oldin`;
  if (d < 86400 * 30) return `${Math.floor(d / 86400)} kun oldin`;
  return `${Math.floor(d / 86400 / 30)} oy oldin`;
}
const hhmm = (ts) => new Date(ts * 1000).toLocaleTimeString("uz-UZ", { hour: "2-digit", minute: "2-digit" });

function toast(text, type = "") {
  const t = document.createElement("div");
  t.className = `toast ${type}`;
  t.textContent = text;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 3500);
}

// ---------- holat ----------
const state = {
  token: localStorage.getItem("bc_token"),
  user: null,
  unread: 0,
  meta: { regions: [], categories: [], dev: false },
  cats: [],
  filter: { category: "", q: "", region: "", sort: "" },
  offset: 0,
  limit: 12,
};
const catBySlug = (slug) => state.meta.categories.find((c) => c.slug === slug) || { icon: "🐾", name: slug };

// ---------- API ----------
async function api(path, { method = "GET", body } = {}) {
  const headers = {};
  headers["ngrok-skip-browser-warning"] = "1";
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let r;
  try {
    r = await fetch(`/api${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error("Server bilan aloqa yo'q");
  }
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && state.token) setSession(null, null);
  if (!r.ok) throw new Error(data.error || "Xatolik yuz berdi");
  return data;
}

function setSession(token, user) {
  state.token = token;
  state.user = user;
  if (token) localStorage.setItem("bc_token", token);
  else localStorage.removeItem("bc_token");
  renderAuth();
}

// ---------- modal ----------
let onModalClose = [];
function openModal(html, { wide = false } = {}) {
  closeHooks();
  $("#modalBody").innerHTML = html;
  $(".modal__box").classList.toggle("wide", wide);
  $("#modal").hidden = false;
  document.body.style.overflow = "hidden";
  const f = $("#modalBody input:not([type=hidden]):not([type=file]), #modalBody textarea");
  if (f && window.innerWidth > 700) setTimeout(() => f.focus(), 50);
  return $("#modalBody");
}
function closeHooks() { onModalClose.forEach((fn) => fn()); onModalClose = []; }
function closeModal() {
  closeHooks();
  $("#modal").hidden = true;
  $("#modalBody").innerHTML = "";
  document.body.style.overflow = "";
}

function requireAuth(next, route = "/") {
  if (state.user) return next();
  state.afterLogin = route;
  openLogin(next);
}

// Kirgandan keyin — yon panelli kabinet (/app/)
function goCabinet(route) {
  location.href = "/app/#" + (route || state.afterLogin || "/");
}

// ---------- header / auth ----------
function renderAuth() {
  const slot = $("#authSlot");
  if (!state.user) {
    slot.innerHTML = `<button class="btn btn--accent" data-action="login">Kirish</button>`;
    return;
  }
  const u = state.user;
  slot.innerHTML = `
    <div style="position:relative">
      <button class="user-btn" id="userBtn">
        <span class="avatar">${esc(initials(u.name, u.phone))}</span>
        <span class="uname">${esc(u.name || u.phone)}</span>
        ${state.unread ? `<span class="badge-dot">${state.unread}</span>` : ""}
      </button>
      <div class="dropdown" id="userMenu" hidden>
        <div class="who"><b>${esc(u.name || "Foydalanuvchi")}</b>${esc(u.phone)}</div>
        <button data-action="cabinet">Kabinetga o'tish →</button>
        <button data-action="new-listing">+ E'lon berish</button>
        <button data-action="my-listings">Mening e'lonlarim</button>
        <button data-action="messages">Xabarlar ${state.unread ? `<span class="conv__unread">${state.unread}</span>` : ""}</button>
        <button data-action="favorites">Saqlanganlar</button>
        <button data-action="profile">Profil</button>
        ${u.is_admin ? `<a href="/admin">Admin panel ↗</a>` : ""}
        <hr><button data-action="logout">Chiqish</button>
      </div>
    </div>`;
  $("#userBtn").onclick = (e) => { e.stopPropagation(); $("#userMenu").hidden = !$("#userMenu").hidden; };
}
document.addEventListener("click", () => { const m = $("#userMenu"); if (m) m.hidden = true; });

async function loadMe() {
  if (!state.token) return renderAuth();
  try {
    const r = await api("/me");
    const changed = !state.user || state.unread !== r.unread || state.user.name !== r.user.name;
    state.user = r.user;
    state.unread = r.unread;
    const menuOpen = $("#userMenu") && !$("#userMenu").hidden;
    if (!changed && $("#userBtn")) return;
    if (menuOpen) return;
  } catch { /* token eskirgan */ }
  renderAuth();
}

// ---------- kirish (SMS) ----------
function openLogin(next) {
  const auth = state.meta.auth || {};
  // SMS ulanmagan, Telegram bor — Telegram asosiy usul, raqam orqali kirish yashirin (admin / do'kon tekshiruvi uchun)
  const tgFirst = !!(auth.telegram && !auth.sms);
  const tgBtn = `<button class="btn btn--tg btn--block" id="tgLogin" type="button">✈️ Telegram orqali kirish</button>`;
  const phoneForm = `<form class="form" id="phoneForm">
      <label>Telefon raqam
        <div class="phone-input"><span>+998</span><input class="input" name="phone" inputmode="tel" placeholder="90 123 45 67" maxlength="12" required></div>
      </label>
      <div class="err" id="loginErr"></div>
      <button class="btn btn--accent btn--block">Kod olish</button>
    </form>`;
  const body = openModal(`${tgFirst ? `
    <h2>Kirish</h2>
    <p class="sub">Telegram orqali kiring — raqamingizni bot orqali tasdiqlaysiz. Parol kerak emas.</p>
    ${tgBtn}
    <details class="altlogin"><summary>Telefon raqam orqali kirish</summary>${phoneForm}</details>` : `
    <h2>Kirish</h2>
    <p class="sub">Telefon raqamingizni kiriting — SMS orqali kod yuboramiz.</p>
    ${phoneForm}
    ${auth.telegram ? `<div class="or"><span>yoki</span></div>${tgBtn}` : ""}`}
    <p class="muted" style="font-size:12px;margin-top:12px;text-align:center">Kirish orqali <a href="/oferta" target="_blank">foydalanish shartlari</a> va
      <a href="/privacy" target="_blank">maxfiylik siyosati</a>ga rozilik bildirasiz.</p>`);
  $("#tgLogin") && ($("#tgLogin").onclick = () => tgLogin(next));
  const inp = $("input[name=phone]", body);
  inp.addEventListener("input", () => {
    const d = inp.value.replace(/\D/g, "").slice(0, 9);
    inp.value = [d.slice(0, 2), d.slice(2, 5), d.slice(5, 7), d.slice(7, 9)].filter(Boolean).join(" ");
  });
  $("#phoneForm").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("button", e.target);
    btn.disabled = true;
    try {
      const r = await api("/auth/send-code", { method: "POST", body: { phone: "998" + inp.value.replace(/\D/g, "") } });
      codeStep(r, next);
    } catch (err) {
      $("#loginErr").textContent = err.message;
      btn.disabled = false;
    }
  };
}

async function tgLogin(next) {
  let r;
  const win = window.open("about:blank", "_blank");
  try { r = await api("/auth/tg/start", { method: "POST" }); }
  catch (err) { win && win.close(); return toast(err.message, "err"); }
  if (win) win.location = r.url; else location.href = r.url;
  openModal(`<h2>Telegram orqali kirish</h2>
    <p class="sub">Telegram'da botni oching va <b>«📱 Raqamni yuborish»</b> tugmasini bosing. Shundan so'ng shu yerga qayting.</p>
    <a class="btn btn--tg btn--block" href="${esc(r.url)}" target="_blank" rel="noopener">Telegram'ni ochish</a>
    <p class="muted" style="text-align:center;margin-top:14px" id="tgWait">Tasdiqlash kutilmoqda...</p>`);
  let alive = true;
  onModalClose.push(() => { alive = false; });
  const started = Date.now();
  while (alive && Date.now() - started < 15 * 60 * 1000) {
    await new Promise((res) => setTimeout(res, 2000));
    if (!alive) return;
    try {
      const c = await api("/auth/tg/check", { method: "POST", body: { token: r.token, platform: "web", lang: I18N.lang } });
      if (c.status === "ok") {
        setSession(c.token, c.user);
        await loadMe();
        if (c.is_new || !c.user.name) return openProfile(() => goCabinet(), true);
        toast("Xush kelibsiz!", "ok");
        return goCabinet();
      }
    } catch (err) { $("#tgWait") && ($("#tgWait").textContent = err.message); return; }
  }
}

function codeStep(info, next) {
  openModal(`
    <h2>SMS kod</h2>
    <p class="sub"><b>${esc(info.phone)}</b> raqamiga 6 xonali kod yubordik.</p>
    ${info.dev_code ? `<p class="hint">Sinov rejimi: kodingiz <b>${esc(info.dev_code)}</b></p>` : ""}
    <form class="form" id="codeForm">
      <input class="input code-input" name="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="••••••" required>
      <div class="err" id="codeErr"></div>
      <button class="btn btn--accent btn--block">Tasdiqlash</button>
      <p class="muted" style="margin:0;text-align:center;font-size:14px">
        <button type="button" class="linkbtn" id="resend" disabled>Kodni qayta yuborish</button> <span id="timer"></span>
      </p>
    </form>`);
  let left = 60;
  const tick = setInterval(() => {
    left--;
    $("#timer") && ($("#timer").textContent = left > 0 ? `(${left})` : "");
    if (left <= 0) { clearInterval(tick); $("#resend") && ($("#resend").disabled = false); }
  }, 1000);
  onModalClose.push(() => clearInterval(tick));
  $("#resend").onclick = async () => {
    try { codeStep(await api("/auth/send-code", { method: "POST", body: { phone: info.phone } }), next); }
    catch (err) { $("#codeErr").textContent = err.message; }
  };
  $("#codeForm").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("button[type=submit], button:not([type])", e.target);
    btn.disabled = true;
    try {
      const r = await api("/auth/verify", { method: "POST", body: { phone: info.phone, code: e.target.code.value, platform: "web", lang: I18N.lang } });
      setSession(r.token, r.user);
      await loadMe();
      if (r.is_new || !r.user.name) return openProfile(() => goCabinet(), true);
      toast("Xush kelibsiz!", "ok");
      return goCabinet();
    } catch (err) {
      $("#codeErr").textContent = err.message;
      btn.disabled = false;
    }
  };
}

function regionOptions(sel = "", empty = "Hududni tanlang") {
  return `<option value="">${empty}</option>` + state.meta.regions.map((r) => `<option ${r === sel ? "selected" : ""}>${esc(r)}</option>`).join("");
}
function catOptions(sel = "") {
  return `<option value="">Kategoriyani tanlang</option>` + state.meta.categories.map((c) => `<option value="${c.slug}" ${c.slug === sel ? "selected" : ""}>${c.icon} ${esc(c.name)}</option>`).join("");
}

function openProfile(next, first = false) {
  const u = state.user;
  openModal(`
    <h2>${first ? "Tanishib olaylik" : "Profil"}</h2>
    <p class="sub">${first ? "Ismingiz e'lonlaringizda ko'rinadi." : esc(u.phone)}</p>
    <form class="form" id="profForm">
      <label>Ism <input class="input" name="name" value="${esc(u.name)}" maxlength="60" required></label>
      <label>Hudud <select name="region">${regionOptions(u.region)}</select></label>
      <div class="err" id="profErr"></div>
      <button class="btn btn--accent btn--block">Saqlash</button>
      ${first ? "" : `<button type="button" class="btn btn--outline btn--block" data-action="logout">Chiqish</button>`}
    </form>`);
  $("#profForm").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await api("/me", { method: "PATCH", body: { name: e.target.name.value, region: e.target.region.value } });
      state.user = r.user;
      renderAuth();
      toast("Saqlandi", "ok");
      closeModal();
      next && next();
    } catch (err) { $("#profErr").textContent = err.message; }
  };
}

async function logout() {
  try { await api("/auth/logout", { method: "POST" }); } catch { /* */ }
  setSession(null, null);
  state.unread = 0;
  closeModal();
  toast("Tizimdan chiqdingiz");
}

// ---------- statistika, narx indeksi ----------
function animateCount(el, to) {
  const from = 0, dur = 900, t0 = performance.now();
  const step = (t) => {
    const p = Math.min(1, (t - t0) / dur);
    el.textContent = num(Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))));
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
async function loadStats() {
  try {
    const s = await api("/stats");
    $$("[data-stat]").forEach((el) => animateCount(el, s[el.dataset.stat] ?? 0));
  } catch { /* */ }
}
async function loadPriceIndex() {
  try {
    const p = await api("/price-index?category=qoramol");
    $("[data-pi=name]").textContent = p.category_name;
    $("[data-pi=avg]").textContent = p.avg ? fmtPrice(p.avg) : "—";
    const ch = $("[data-pi=change]");
    ch.textContent = `${p.change > 0 ? "▲" : p.change < 0 ? "▼" : "•"} ${Math.abs(p.change).toFixed(1)}% · ${p.days} kun`;
    ch.className = p.change > 0 ? "up" : p.change < 0 ? "down" : "";
    state.priceIndex = p;
  } catch { /* */ }
}

// ---------- kategoriyalar ----------
async function loadCategories() {
  const r = await api("/categories");
  state.cats = r.items;
  const catPics = state.meta.images?.categories || {};
  $("#cats").innerHTML = r.items.map((c) => `
    <button class="cat" data-cat="${c.slug}">
      <div class="cat__img bg-${c.slug}">${c.icon}${catPics[c.slug] ? `<img src="${esc(catPics[c.slug])}" alt="" loading="lazy">` : ""}</div>
      <b>${esc(c.name)}</b><small>${c.count} e'lon</small>
    </button>`).join("");
  renderChips();
}
function renderChips() {
  const list = [{ slug: "", name: "Barchasi" }, ...state.cats.filter((c) => c.count > 0 || c.slug === state.filter.category)];
  $("#chips").innerHTML = list.map((c) => `<button class="chip ${c.slug === state.filter.category ? "on" : ""}" data-chip="${c.slug}">${esc(c.name)}</button>`).join("");
}

// ---------- e'lonlar ----------
function cardHtml(l) {
  const img = l.images[0];
  return `
  <article class="card" data-id="${l.id}">
    <div class="card__img bg-${l.category}">
      ${l.icon}
      ${img ? `<img src="${esc(img)}" alt="" loading="lazy">` : ""}
      <div class="card__badges">
        ${l.urgent ? `<span class="tag tag--urgent">Shoshilinch</span>` : ""}
        ${l.seller.verified ? `<span class="tag tag--ok">✓ Tasdiqlangan</span>` : ""}
      </div>
      ${l.images.length > 1 ? `<span class="card__count">📷 ${l.images.length}</span>` : ""}
    </div>
    <div class="card__body">
      <div class="card__price">${fmtPrice(l.price)}</div>
      <div class="card__title">${esc(l.title)}${l.age ? `, ${esc(l.age)}` : ""}${l.heads > 1 ? `, ${l.heads} ${["yem", "vet", "uskuna"].includes(l.category) ? "dona" : "bosh"}` : ""}</div>
      <div class="card__meta">${esc(l.district || l.region)} · ${timeAgo(l.created_at)}</div>
    </div>
  </article>`;
}

async function loadListings(append = false) {
  const t0 = performance.now();
  if (!append) {
    state.offset = 0;
    $("#grid").innerHTML = Lamb.html("E'lonlar yuklanmoqda...");
  } else {
    $("#grid").insertAdjacentHTML("beforeend", Lamb.html("Yana e'lonlar yuklanmoqda...").replace('class="lamb-loader"', 'class="lamb-loader" id="moreLamb"'));
  }
  Lamb.baa();
  const f = state.filter;
  const qs = new URLSearchParams({ limit: state.limit, offset: state.offset });
  for (const k of ["category", "q", "region", "sort"]) if (f[k]) qs.set(k, f[k]);
  try {
    const r = await api(`/listings?${qs}`);
    await Lamb.hold(t0);
    $("#moreLamb")?.remove();
    const html = r.items.map(cardHtml).join("");
    if (append) $("#grid").insertAdjacentHTML("beforeend", html);
    else $("#grid").innerHTML = html || `<div class="empty"><b>🔍</b>Hech narsa topilmadi. Boshqa so'z bilan qidirib ko'ring yoki <button class="linkbtn" data-action="new-request">so'rov qoldiring</button>.</div>`;
    state.offset += r.items.length;
    $("#moreBtn").hidden = state.offset >= r.total;
    $("#listingsSub").textContent = f.q || f.category || f.region ? `${r.total} ta e'lon topildi` : "Yangi joylangan e'lonlar.";
    const aq = $("#activeQ");
    aq.hidden = !f.q;
    if (f.q) aq.innerHTML = `Qidiruv: <b>«${esc(f.q)}»</b> <button data-action="clear-q">✕ tozalash</button>`;
  } catch (err) {
    $("#grid").innerHTML = `<div class="empty"><b>⚠️</b>${esc(err.message)}</div>`;
  }
}

function setFilter(patch, scroll = true) {
  Object.assign(state.filter, patch);
  renderChips();
  loadListings();
  if (scroll) $("#listings").scrollIntoView({ behavior: "smooth" });
}

// ---------- e'lon tafsiloti ----------
async function openListing(id) {
  openModal(Lamb.html("E'lon ochilmoqda..."), { wide: true });
  Lamb.baa();
  const t0 = performance.now();
  let l;
  try { l = await api(`/listings/${id}`); await Lamb.hold(t0); }
  catch (err) { return openModal(`<h2>Xatolik</h2><p class="sub">${esc(err.message)}</p>`); }
  const unit = ["yem", "vet", "uskuna"].includes(l.category) ? "dona" : "bosh";
  const props = [
    ["Kategoriya", `${l.icon} ${l.category_name}`],
    l.breed && ["Zot", l.breed],
    l.age && ["Yoshi", l.age],
    ["Soni", `${l.heads} ${unit}`],
    ["Hudud", [l.region, l.district].filter(Boolean).join(", ")],
    ["Ko'rishlar", l.views],
  ].filter(Boolean);
  const body = openModal(`
    <div class="detail">
      <div>
        <div class="gallery__main bg-${l.category}" id="gMain">${l.icon}${l.images[0] ? `<img src="${esc(l.images[0])}" alt="">` : ""}</div>
        ${l.images.length > 1 ? `<div class="gallery__thumbs">${l.images.map((u, i) => `<img src="${esc(u)}" data-g="${i}" class="${i ? "" : "on"}" alt="">`).join("")}</div>` : ""}
        ${l.description ? `<p class="desc">${esc(l.description)}</p>` : ""}
      </div>
      <div>
        <div class="card__badges" style="position:static">
          ${l.status !== "active" ? `<span class="tag tag--${l.status}">${statusName(l.status)}</span>` : ""}
          ${l.urgent ? `<span class="tag tag--urgent">Shoshilinch</span>` : ""}
          ${l.vet_doc ? `<span class="tag tag--vet">Vet hujjati bor</span>` : ""}
        </div>
        <div class="detail__price">${fmtPrice(l.price)}</div>
        <div class="detail__title">${esc(l.title)}</div>
        <div class="muted" style="font-size:14px">${timeAgo(l.created_at)} joylangan · №${l.id}</div>
        <div class="props">${props.map(([k, v]) => `<div><small>${k}</small>${esc(v)}</div>`).join("")}</div>
        <div class="seller">
          <span class="avatar">${esc(initials(l.seller.name))}</span>
          <div><b>${esc(l.seller.name || "Sotuvchi")}</b> ${l.seller.verified ? `<span class="tag tag--ok">✓</span>` : ""}
          <div class="muted" style="font-size:13px">${l.seller.listings} ta faol e'lon</div></div>
        </div>
        <div class="actions">
          ${l.is_owner ? `<button class="btn btn--green" data-action="my-listings">Mening e'lonlarim</button>` : `
            ${l.phone ? `<a class="btn btn--accent" href="tel:${esc(l.phone)}">📞 ${esc(l.phone)}</a>`
                      : `<button class="btn btn--accent" id="showPhone">📞 Raqamni ko'rsatish</button>`}
            <button class="btn btn--green" id="chatBtn">💬 Chatda yozish</button>
            <div class="row2">
              <button class="btn btn--outline" id="favBtn">${l.favorite ? "♥ Saqlangan" : "♡ Saqlash"}</button>
              <button class="btn btn--outline" id="reportBtn">⚑ Shikoyat</button>
            </div>`}
        </div>
      </div>
    </div>`, { wide: true });

  $$(".gallery__thumbs img", body).forEach((t) => (t.onclick = () => {
    $$(".gallery__thumbs img", body).forEach((x) => x.classList.remove("on"));
    t.classList.add("on");
    const main = $("#gMain img", body);
    if (main) main.src = t.src;
  }));
  if (l.is_owner) return;
  const tel = $("a[href^='tel:']", body);
  tel && tel.addEventListener("click", () => { api(`/listings/${l.id}/contact`, { method: "POST" }).catch(() => {}); });
  $("#showPhone", body) && ($("#showPhone", body).onclick = () => requireAuth(() => openListing(id)));
  $("#chatBtn", body).onclick = () => requireAuth(() => openChat(l.id, l.seller.id));
  $("#favBtn", body).onclick = () => requireAuth(async () => {
    try {
      const r = await api(`/listings/${l.id}/favorite`, { method: "POST" });
      const b = $("#favBtn");
      if (b) b.textContent = r.favorite ? "♥ Saqlangan" : "♡ Saqlash";
      else openListing(l.id);
      toast(r.favorite ? "Saqlanganlarga qo'shildi" : "Saqlanganlardan olindi");
    } catch (err) { toast(err.message, "err"); }
  });
  $("#reportBtn", body).onclick = () => requireAuth(() => openReport(l.id));
}

function openReport(id) {
  openModal(`
    <h2>Shikoyat qilish</h2>
    <p class="sub">E'londa nima noto'g'ri?</p>
    <form class="form" id="repForm">
      ${["Firibgarlik", "Noto'g'ri narx yoki ma'lumot", "Hayvon allaqachon sotilgan", "Taqiqlangan kontent"].map((r, i) =>
        `<label class="check"><input type="radio" name="reason" value="${r}" ${i ? "" : "checked"}> ${r}</label>`).join("")}
      <textarea name="extra" placeholder="Qo'shimcha izoh (ixtiyoriy)" maxlength="200"></textarea>
      <button class="btn btn--accent btn--block">Yuborish</button>
    </form>`);
  $("#repForm").onsubmit = async (e) => {
    e.preventDefault();
    const reason = [e.target.reason.value, e.target.extra.value.trim()].filter(Boolean).join(": ");
    try {
      await api(`/listings/${id}/report`, { method: "POST", body: { reason } });
      toast("Shikoyat yuborildi. Rahmat!", "ok");
      closeModal();
    } catch (err) { toast(err.message, "err"); }
  };
}

const statusName = (s) => ({ unpaid: "To'lanmagan", pending: "Moderatsiyada", active: "Faol", rejected: "Rad etilgan", sold: "Sotilgan", archived: "Arxivda", expired: "Muddati tugagan" }[s] || s);

// ---------- to'lov ----------
const PAY_LOGO = { payme: "Payme", click: "Click", dev: "Sinov to'lovi" };
function priceFor(slug) {
  const b = state.meta.billing;
  return b && b.paid ? (b.prices[slug] || 0) : 0;
}
async function openPayment(order) {
  if (!order) return;
  const links = order.pay || {};
  const provs = (state.meta.billing && state.meta.billing.providers) || [];
  const body = openModal(`
    <h2>To'lov</h2>
    <p class="sub">${order.kind === "renew" ? "E'lon muddatini uzaytirish" : "E'lonni joylashtirish"}${order.listing ? `: <b>${esc(order.listing.title)}</b>` : ""}</p>
    <div class="paybox"><small>To'lov summasi</small><b>${num(order.amount)} so'm</b>
      <span class="muted">${state.meta.billing.days} kun davomida saytda va ilovada ko'rinadi</span></div>
    <div class="paybtns">
      ${links.payme ? `<a class="paybtn paybtn--payme" href="${esc(links.payme)}">Payme orqali to'lash</a>` : ""}
      ${links.click ? `<a class="paybtn paybtn--click" href="${esc(links.click)}">Click orqali to'lash</a>` : ""}
      ${!links.payme && !links.click && provs.includes("dev") ? `<button class="btn btn--accent btn--block" id="devPay">Sinov to'lovi (haqiqiy pul yechilmaydi)</button>` : ""}
      ${!links.payme && !links.click && !provs.includes("dev") ? `<p class="err">To'lov tizimlari hali ulanmagan. Iltimos, keyinroq urinib ko'ring.</p>` : ""}
    </div>
    <p class="muted" style="font-size:13px;text-align:center">To'lovdan so'ng e'lon moderatsiyadan o'tib chop etiladi. <a href="/oferta" target="_blank">Ommaviy oferta</a></p>
    <p class="muted" id="payWait" style="text-align:center;font-size:13px"></p>`);
  $("#devPay", body) && ($("#devPay", body).onclick = async () => {
    try { await api(`/orders/${order.id}/dev-pay`, { method: "POST" }); } catch (err) { toast(err.message, "err"); }
  });
  let alive = true;
  onModalClose.push(() => { alive = false; });
  while (alive) {
    await new Promise((r) => setTimeout(r, 3000));
    if (!alive) return;
    try {
      const o = await api(`/orders/${order.id}`);
      if (o.status === "paid") {
        toast("To'lov qabul qilindi! E'lon moderatsiyaga yuborildi.", "ok");
        refreshAll(); return openMyListings();
      }
      if (o.status === "cancelled") { $("#payWait") && ($("#payWait").textContent = "Buyurtma bekor qilingan."); return; }
    } catch { /* tarmoq */ }
  }
}
async function payListing(id) {
  try { openPayment(await api(`/listings/${id}/pay`, { method: "POST" })); }
  catch (err) { toast(err.message, "err"); }
}

// ---------- e'lon berish / tahrirlash ----------
function resizeImage(file, max = 1280) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * k);
      c.height = Math.round(img.height * k);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      resolve(c.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Rasmni o'qib bo'lmadi")); };
    img.src = url;
  });
}

function openListingForm(existing = null) {
  const l = existing || { category: state.filter.category || "", region: state.user.region || "", heads: 1, phone: state.user.phone };
  const images = [];
  const body = openModal(`
    <h2>${existing ? "E'lonni tahrirlash" : "Yangi e'lon"}</h2>
    <p class="sub">${existing ? "O'zgartirilgan e'lon qayta moderatsiyadan o'tadi." : "Ma'lumotlarni to'ldiring — e'lon moderatsiyadan so'ng chiqadi."}</p>
    <form class="form" id="lForm">
      <div class="row2">
        <label>Kategoriya <select name="category" required>${catOptions(l.category)}</select></label>
        <label>Hudud <select name="region" required>${regionOptions(l.region)}</select></label>
      </div>
      <label>Sarlavha <input class="input" name="title" maxlength="80" required placeholder="Masalan: Golshtin sigir, sog'in" value="${esc(l.title)}"></label>
      <div class="row3">
        <label>Zot <input class="input" name="breed" maxlength="40" placeholder="Hisori" value="${esc(l.breed)}"></label>
        <label>Yoshi <input class="input" name="age" maxlength="30" placeholder="2 yosh" value="${esc(l.age)}"></label>
        <label>Soni <input class="input" name="heads" type="number" min="1" value="${esc(l.heads)}"></label>
      </div>
      <div class="row2">
        <label>Narx, so'm <small>(bo'sh qoldirsangiz — «Kelishiladi»)</small>
          <input class="input" name="price" inputmode="numeric" placeholder="15 000 000" value="${l.price ? num(l.price) : ""}"></label>
        <label>Tuman <input class="input" name="district" maxlength="40" placeholder="Zomin" value="${esc(l.district)}"></label>
      </div>
      <label>Tavsif <textarea name="description" maxlength="2000" placeholder="Hayvon holati, sut miqdori, hujjatlari...">${esc(l.description)}</textarea></label>
      <label>Aloqa uchun telefon <input class="input" name="phone" inputmode="tel" value="${esc(l.phone)}"></label>
      <div class="row2">
        <label class="check"><input type="checkbox" name="urgent" ${l.urgent ? "checked" : ""}> Shoshilinch</label>
        <label class="check"><input type="checkbox" name="vet_doc" ${l.vet_doc ? "checked" : ""}> Vet hujjati bor</label>
      </div>
      ${existing ? "" : `
      <label>Rasmlar <small>(6 tagacha)</small>
        <div class="uploader" id="uploader"><label class="uploader__add">+<input type="file" accept="image/*" multiple hidden id="fileInp"></label></div>
      </label>`}
      <div class="err" id="lErr"></div>
      ${existing ? "" : `<div class="pricenote" id="priceNote" hidden></div>`}
      <button class="btn btn--accent btn--block" type="submit">${existing ? "Saqlash" : "E'lonni joylash"}</button>
    </form>`);
  const note = $("#priceNote", body);
  const updNote = () => {
    if (!note) return;
    const p = priceFor($("select[name=category]", body).value);
    note.hidden = !p;
    note.innerHTML = p ? `E'lon joylash narxi: <b>${num(p)} so'm</b> · ${state.meta.billing.days} kun. To'lov Payme yoki Click orqali.` : "";
  };
  $("select[name=category]", body).addEventListener("change", updNote);
  updNote();

  const price = $("input[name=price]", body);
  price.addEventListener("input", () => { const d = price.value.replace(/\D/g, ""); price.value = d ? num(+d) : ""; });

  const renderUploads = () => {
    const up = $("#uploader", body);
    $$(".uploader__img", up).forEach((x) => x.remove());
    images.forEach((src, i) => {
      up.insertAdjacentHTML("beforeend", `<div class="uploader__img"><img src="${src}" alt=""><button type="button" data-rm="${i}">×</button></div>`);
    });
    $(".uploader__add", up).hidden = images.length >= 6;
  };
  if (!existing) {
    $("#fileInp", body).onchange = async (e) => {
      for (const f of [...e.target.files].slice(0, 6 - images.length)) {
        try { images.push(await resizeImage(f)); } catch (err) { toast(err.message, "err"); }
      }
      e.target.value = "";
      renderUploads();
    };
    $("#uploader", body).addEventListener("click", (e) => {
      const rm = e.target.closest("[data-rm]");
      if (rm) { images.splice(+rm.dataset.rm, 1); renderUploads(); }
    });
  }

  $("#lForm").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target;
    const btn = $("button[type=submit]", f);
    const data = {
      category: f.category.value, region: f.region.value, title: f.title.value, breed: f.breed.value,
      age: f.age.value, heads: f.heads.value, price: f.price.value.replace(/\D/g, "") || null,
      district: f.district.value, description: f.description.value, phone: f.phone.value,
      urgent: f.urgent.checked, vet_doc: f.vet_doc.checked,
    };
    if (!existing) data.images = images;
    btn.disabled = true;
    btn.textContent = "Yuborilmoqda...";
    try {
      const r = existing
        ? await api(`/listings/${existing.id}`, { method: "PATCH", body: data })
        : await api("/listings", { method: "POST", body: data });
      if (r.status === "unpaid" && r.order) { refreshAll(); return openPayment(r.order); }
      toast(r.status === "active" ? "E'lon chop etildi!" : "E'lon moderatsiyaga yuborildi", "ok");
      refreshAll();
      openMyListings();
    } catch (err) {
      $("#lErr").textContent = err.message;
      btn.disabled = false;
      btn.textContent = existing ? "Saqlash" : "E'lonni joylash";
    }
  };
}

// ---------- mening e'lonlarim / saqlanganlar ----------
function miniItem(l, acts = "") {
  return `
  <div class="mine-item">
    <div class="conv__img bg-${l.category}">${l.images[0] ? `<img src="${esc(l.images[0])}" alt="">` : l.icon}</div>
    <div class="mine-item__body">
      <b><a href="#" data-open="${l.id}">${esc(l.title)}</a></b>
      <span class="muted" style="font-size:13px">${fmtPrice(l.price)} · ${timeAgo(l.created_at)} · 👁 ${l.views}</span><br>
      ${l.status ? `<span class="tag tag--${l.status}">${statusName(l.status)}</span>` : ""}
      ${l.reject_reason ? `<span class="muted" style="font-size:13px"> ${esc(l.reject_reason)}</span>` : ""}
    </div>
    <div class="mine-item__acts">${acts}</div>
  </div>`;
}

async function openMyListings(tab = "mine") {
  const body = openModal(`
    <h2>Mening kabinetim</h2>
    <p class="sub">${esc(state.user.name)} · ${esc(state.user.phone)}</p>
    <div class="tabs"><button data-t="mine" class="${tab === "mine" ? "on" : ""}">E'lonlarim</button><button data-t="fav" class="${tab === "fav" ? "on" : ""}">Saqlanganlar</button></div>
    <div id="mineList">${Lamb.html()}</div>
    <button class="btn btn--accent btn--block" data-action="new-listing" style="margin-top:12px">+ Yangi e'lon</button>`, { wide: true });
  $$(".tabs button", body).forEach((b) => (b.onclick = () => openMyListings(b.dataset.t)));
  try {
    if (tab === "fav") {
      const r = await api("/my/favorites");
      $("#mineList").innerHTML = r.items.map((l) => miniItem({ ...l, status: "" }, `<button class="btn btn--outline btn--sm" data-unfav="${l.id}">Olib tashlash</button>`)).join("")
        || `<div class="empty"><b>♡</b>Hali hech narsa saqlanmagan</div>`;
    } else {
      const r = await api("/my/listings");
      state.myListings = r.items;
      $("#mineList").innerHTML = r.items.map((l) => miniItem(l, `
        ${l.status === "unpaid" ? `<button class="btn btn--accent btn--sm" data-pay="${l.id}">To'lash</button>` : ""}
        ${l.status === "expired" ? `<button class="btn btn--accent btn--sm" data-pay="${l.id}">Uzaytirish</button>` : ""}
        <button class="btn btn--outline btn--sm" data-edit="${l.id}">Tahrirlash</button>
        ${l.status === "active" ? `<button class="btn btn--outline btn--sm" data-st="${l.id}:sold">Sotildi</button>` : ""}
        ${["sold", "archived"].includes(l.status) ? `<button class="btn btn--outline btn--sm" data-st="${l.id}:active">Faollashtirish</button>` : ""}
        <button class="btn btn--danger btn--sm" data-del="${l.id}">O'chirish</button>`)).join("")
        || `<div class="empty"><b>📭</b>Sizda hali e'lon yo'q</div>`;
    }
  } catch (err) { $("#mineList").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }

  $("#mineList").onclick = async (e) => {
    const t = e.target;
    try {
      if (t.dataset.open) { e.preventDefault(); return openListing(t.dataset.open); }
      if (t.dataset.pay) return payListing(t.dataset.pay);
      if (t.dataset.edit) return openListingForm(state.myListings.find((x) => x.id === +t.dataset.edit));
      if (t.dataset.unfav) { await api(`/listings/${t.dataset.unfav}/favorite`, { method: "POST" }); return openMyListings("fav"); }
      if (t.dataset.st) {
        const [id, st] = t.dataset.st.split(":");
        await api(`/listings/${id}`, { method: "PATCH", body: { status: st } });
        toast("Holat yangilandi", "ok"); refreshAll(); return openMyListings();
      }
      if (t.dataset.del) {
        if (!confirm("E'lonni butunlay o'chirasizmi? Buni qaytarib bo'lmaydi.")) return;
        await api(`/listings/${t.dataset.del}`, { method: "DELETE" });
        toast("E'lon o'chirildi"); refreshAll(); return openMyListings();
      }
    } catch (err) { toast(err.message, "err"); }
  };
}

// ---------- chat ----------
async function openMessages() {
  const body = openModal(`<h2>Xabarlar</h2><p class="sub">Sotuvchi va xaridorlar bilan yozishmalar</p><div id="convs">${Lamb.html("Xabarlar yuklanmoqda...")}</div>`);
  try {
    const r = await api("/conversations");
    $("#convs", body).innerHTML = r.items.map((c) => `
      <div class="conv" data-l="${c.listing_id}" data-u="${c.other.id}">
        <div class="conv__img">${c.listing_image ? `<img src="${esc(c.listing_image)}" alt="">` : "💬"}</div>
        <div class="conv__body"><b>${esc(c.other.name)}</b> <span class="muted" style="font-size:13px">· ${esc(c.listing_title)}</span>
          <p>${c.last_mine ? "Siz: " : ""}${esc(c.last_text)}</p></div>
        ${c.unread ? `<span class="conv__unread">${c.unread}</span>` : `<span class="muted" style="font-size:12px">${timeAgo(c.last_at)}</span>`}
      </div>`).join("") || `<div class="empty"><b>💬</b>Hali xabarlar yo'q. E'lon sahifasidan sotuvchiga yozing.</div>`;
    $$(".conv", body).forEach((c) => (c.onclick = () => openChat(+c.dataset.l, +c.dataset.u, true)));
  } catch (err) { $("#convs", body).innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}

async function openChat(listingId, otherId, fromList = false) {
  const body = openModal(`
    <div class="chat">
      <div class="chat__head">
        ${fromList ? `<button class="btn btn--outline btn--sm" id="backBtn">←</button>` : ""}
        <div><b id="chatWho">...</b><div class="muted" style="font-size:13px" id="chatAbout"></div></div>
        <div class="chat__tools">
          <button class="btn btn--outline btn--sm" id="repBtn" type="button">🚩 Shikoyat</button>
          <button class="btn btn--outline btn--sm" id="blkBtn" type="button">⛔ Bloklash</button>
        </div>
      </div>
      <div class="chat__msgs" id="msgs"></div>
      <div class="chat__panel" id="repPanel" hidden>
        ${["Haqorat yoki tahdid", "Firibgarlik", "Spam yoki reklama", "Taqiqlangan kontent"].map((r) => `<button class="btn btn--outline btn--sm" type="button" data-r="${r}">${r}</button>`).join("")}
      </div>
      <div class="chat__note" id="blkNote" hidden></div>
      <form class="chat__form" id="chatForm">
        <input class="input" name="text" placeholder="Xabar yozing..." autocomplete="off" maxlength="1000" required>
        <button class="btn btn--accent">Yuborish</button>
      </form>
    </div>`);
  let lastId = 0, stopped = false, blocked = { by_me: false, by_them: false };
  const box = $("#msgs", body);
  const showBlocked = () => {
    const on = blocked.by_me || blocked.by_them;
    $("#chatForm", body).hidden = on;
    $("#blkNote", body).hidden = !on;
    $("#blkNote", body).textContent = blocked.by_me ? "Siz bu foydalanuvchini blokladingiz." : "Bu foydalanuvchiga xabar yuborib bo'lmaydi.";
    $("#blkBtn", body).textContent = blocked.by_me ? "Blokdan chiqarish" : "⛔ Bloklash";
  };
  $("#blkBtn", body).onclick = async () => {
    const on = !blocked.by_me;
    if (on && !confirm("Bu foydalanuvchini bloklaysizmi? U sizga yoza olmaydi.")) return;
    try {
      const r = await api(`/users/${otherId}/block`, { method: "POST", body: { blocked: on } });
      blocked = r.blocked; showBlocked(); toast(on ? "Foydalanuvchi bloklandi" : "Blokdan chiqarildi", "ok");
    } catch (err) { toast(err.message, "err"); }
  };
  $("#repBtn", body).onclick = () => { const p = $("#repPanel", body); p.hidden = !p.hidden; };
  $("#repPanel", body).onclick = async (e) => {
    const b = e.target.closest("[data-r]"); if (!b) return;
    try {
      await api(`/users/${otherId}/report`, { method: "POST", body: { listing_id: listingId, reason: b.dataset.r } });
      $("#repPanel", body).hidden = true; toast("Shikoyat yuborildi. Moderator ko'rib chiqadi", "ok");
    } catch (err) { toast(err.message, "err"); }
  };
  const add = (items) => {
    if (!items.length) return;
    const atBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
    box.insertAdjacentHTML("beforeend", items.map((m) => `<div class="msg ${m.mine ? "mine" : ""}">${esc(m.text)}<small>${hhmm(m.created_at)}</small></div>`).join(""));
    lastId = items[items.length - 1].id;
    if (atBottom || lastId) box.scrollTop = box.scrollHeight;
  };
  const poll = async (first = false) => {
    try {
      const r = await api(`/messages?listing_id=${listingId}&with=${otherId}&after=${lastId}`);
      if (stopped) return;
      if (first) {
        $("#chatWho", body).textContent = r.other?.name || "Foydalanuvchi";
        $("#chatAbout", body).textContent = r.listing.title;
        if (!r.items.length) box.innerHTML = `<p class="muted" style="text-align:center;font-size:14px">Salom yozing — sotuvchi javob berganda shu yerda ko'rasiz.</p>`;
      }
      if (r.items.length && box.querySelector("p.muted")) box.innerHTML = "";
      if (r.blocked && (r.blocked.by_me !== blocked.by_me || r.blocked.by_them !== blocked.by_them)) { blocked = r.blocked; showBlocked(); }
      add(r.items);
    } catch (err) { if (first) box.innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
  };
  await poll(true);
  const timer = setInterval(poll, 4000);
  onModalClose.push(() => { stopped = true; clearInterval(timer); loadMe(); });
  $("#backBtn", body) && ($("#backBtn", body).onclick = openMessages);
  $("#chatForm", body).onsubmit = async (e) => {
    e.preventDefault();
    const inp = e.target.text;
    const text = inp.value.trim();
    if (!text) return;
    inp.value = "";
    try {
      await api("/messages", { method: "POST", body: { listing_id: listingId, to: otherId, text } });
      await poll();
    } catch (err) { toast(err.message, "err"); inp.value = text; }
  };
}

// ---------- xaridor so'rovlari ----------
async function loadRequests() {
  try {
    const r = await api("/requests?limit=6");
    $("#requests").innerHTML = r.items.map((q) => `
      <div class="req">
        <div class="req__top"><span>${q.icon}</span><span>${esc(q.category_name)} · ${esc(q.region || "Butun O'zbekiston")} · ${timeAgo(q.created_at)}</span></div>
        <p>${esc(q.text)}</p>
        <div class="req__foot">
          <span class="req__budget">${q.budget ? "Byudjet: " + fmtPrice(q.budget) : "Byudjet: kelishiladi"}</span>
          ${state.user && q.user_id === state.user.id
            ? `<button class="btn btn--danger btn--sm" data-delreq="${q.id}">O'chirish</button>`
            : q.phone ? `<a class="btn btn--green btn--sm" href="tel:${esc(q.phone)}">📞 ${esc(q.user_name || "Bog'lanish")}</a>`
                      : `<button class="btn btn--green btn--sm" data-action="login">Bog'lanish</button>`}
        </div>
      </div>`).join("") || `<div class="empty" style="grid-column:1/-1"><b>🙌</b>Hozircha so'rovlar yo'q</div>`;
  } catch { /* */ }
}

function openRequestForm() {
  openModal(`
    <h2>Qidiryapman</h2>
    <p class="sub">Nima kerakligini yozing — sotuvchilar o'zlari bog'lanadi.</p>
    <form class="form" id="rForm">
      <div class="row2">
        <label>Kategoriya <select name="category" required>${catOptions()}</select></label>
        <label>Hudud <select name="region">${regionOptions(state.user.region, "Butun O'zbekiston")}</select></label>
      </div>
      <label>Nima qidiryapsiz? <textarea name="text" maxlength="300" required placeholder="Masalan: kuniga 15 litrdan ko'p sut beradigan sigir"></textarea></label>
      <label>Byudjet, so'm <small>(ixtiyoriy)</small><input class="input" name="budget" inputmode="numeric" placeholder="20 000 000"></label>
      <div class="err" id="rErr"></div>
      <button class="btn btn--accent btn--block">So'rovni joylash</button>
    </form>`);
  const b = $("#rForm input[name=budget]");
  b.addEventListener("input", () => { const d = b.value.replace(/\D/g, ""); b.value = d ? num(+d) : ""; });
  $("#rForm").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api("/requests", { method: "POST", body: { category: f.category.value, region: f.region.value, text: f.text.value, budget: f.budget.value.replace(/\D/g, "") || null } });
      toast("So'rovingiz joylandi", "ok");
      closeModal();
      loadRequests(); loadStats();
      $("#buyers").scrollIntoView({ behavior: "smooth" });
    } catch (err) { $("#rErr").textContent = err.message; }
  };
}

// ---------- ilova bo'limi (telefon maketi) ----------
const APP_TABS = {
  bozor: {
    title: "Butun bozor cho'ntagingizda",
    text: "Minglab e'lonlar — kategoriya, hudud va narx bo'yicha saralang.",
    screen: () => `<p class="ps-title">Bozor</p>` + ["🐄|Golshtin sigir|24 000 000 so'm|qoramol", "🐑|Hisori qo'ylar|3 200 000 so'm|qoy", "🐎|Qorabayir ot|28 000 000 so'm|ot", "🌾|Silos, 20 tonna|900 000 so'm|yem", "🐐|Zaanen echki|4 500 000 so'm|echki"]
      .map((s) => { const [i, t, p, c] = s.split("|"); return `<div class="ps-card"><span class="bg-${c}">${i}</span><div><b>${t}</b><small class="muted">${p}</small></div></div>`; }).join(""),
  },
  ishonch: {
    title: "Ishonchli sotuvchilar",
    text: "Tasdiqlangan profil, vet hujjati va shikoyat tizimi — firibgarlikdan himoya.",
    screen: () => `<p class="ps-title">Ishonch</p>` + ["Telefon raqam tasdiqlangan", "Har bir e'lon moderatsiyadan o'tadi", "Vet hujjati belgisi", "Shubhali e'londan shikoyat", "Raqamsiz ichki chat"]
      .map((t) => `<div class="ps-check"><b>✓</b>${t}</div>`).join(""),
  },
  narx: {
    title: "Bozor narxini biling",
    text: "Kategoriya va hudud bo'yicha o'rtacha narx — sotishdan oldin solishtiring.",
    screen: () => {
      const p = state.priceIndex;
      const regs = p?.regions?.length ? p.regions : [{ region: "—", avg: 1 }];
      const max = Math.max(...regs.map((r) => r.avg));
      return `<p class="ps-title">Narx indeksi</p><div class="ps-item"><small>${esc(p?.category_name || "Qoramol")} · o'rtacha</small><b style="font-size:20px">${p?.avg ? fmtPrice(p.avg) : "—"}</b></div>
        <div class="ps-bars">${regs.map((r) => `<i style="height:${Math.max(12, (r.avg / max) * 100)}%" title="${esc(r.region)}"></i>`).join("")}</div>
        ${regs.slice(0, 4).map((r) => `<div style="display:flex;justify-content:space-between;padding:4px 0"><span>${esc(r.region)}</span><b>${r.avg ? num(r.avg) : "—"}</b></div>`).join("")}`;
    },
  },
  elon: {
    title: "3 daqiqada e'lon bering",
    text: "4 qadam: kategoriya, rasm, narx va hudud — tayyor.",
    screen: () => `<div class="ps-progress"><i></i></div><p class="ps-title">Nima sotasiz?</p><div class="ps-grid">` +
      state.meta.categories.slice(0, 8).map((c, i) => `<div class="ps-item ${i === 1 ? "on" : ""}">${c.icon} <b>${esc(c.name)}</b><small>${i === 1 ? "tanlandi" : "&nbsp;"}</small></div>`).join("") + `</div>`,
  },
};
function setAppTab(key) {
  const t = APP_TABS[key];
  $$("#appTabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === key));
  $("#appTitle").textContent = t.title;
  $("#appText").textContent = t.text;
  const s = $("#phoneScreen");
  s.style.animation = "none"; void s.offsetWidth; s.style.animation = "";
  s.innerHTML = t.screen();
}

// ---------- umumiy ----------
function refreshAll() { loadCategories().catch(() => {}); loadListings(); loadStats(); loadPriceIndex(); }

function renderSoundToggle() {
  const b = $("#soundToggle");
  if (b) b.textContent = Lamb.muted() ? "🔇 Ovoz: o'chirilgan" : "🔊 Ovoz: yoqilgan";
}

async function deleteAccount() {
  if (!state.user) return openLogin(deleteAccount);
  if (!confirm("Akkauntingiz va barcha e'lonlaringiz butunlay o'chiriladi. Davom etasizmi?")) return;
  try {
    await api("/me", { method: "DELETE" });
    setSession(null, null);
    toast("Akkaunt o'chirildi");
    refreshAll();
  } catch (err) { toast(err.message, "err"); }
}

const ACTIONS = {
  login: () => openLogin(),
  logout,
  profile: () => requireAuth(() => openProfile()),
  "new-listing": () => requireAuth(() => openListingForm(), "/new"),
  "new-request": () => requireAuth(openRequestForm),
  "my-listings": () => requireAuth(() => openMyListings(), "/my"),
  favorites: () => requireAuth(() => openMyListings("fav"), "/favs"),
  messages: () => requireAuth(openMessages, "/chats"),
  cabinet: () => goCabinet("/"),
  "delete-account": deleteAccount,
  lang: () => I18N.toggle(),
  "toggle-sound": () => { Lamb.setMuted(!Lamb.muted()); renderSoundToggle(); if (!Lamb.muted()) Lamb.baa(true); },
  "clear-q": () => { $("#heroSearch").q.value = ""; setFilter({ q: "" }, false); },
};

document.addEventListener("click", async (e) => {
  const a = e.target.closest("[data-action]");
  if (a) { e.preventDefault(); $("#nav").classList.remove("open"); return ACTIONS[a.dataset.action]?.(); }
  if (e.target.closest("[data-close]")) return closeModal();
  const sc = e.target.closest("[data-scroll]");
  if (sc) return $(sc.dataset.scroll).scrollIntoView({ behavior: "smooth" });
  const cat = e.target.closest("[data-cat]");
  if (cat) return setFilter({ category: cat.dataset.cat });
  const chip = e.target.closest("[data-chip]");
  if (chip) return setFilter({ category: chip.dataset.chip }, false);
  const card = e.target.closest(".card[data-id]");
  if (card) return openListing(card.dataset.id);
  const dr = e.target.closest("[data-delreq]");
  if (dr) {
    if (!confirm("So'rovni o'chirasizmi?")) return;
    try { await api(`/requests/${dr.dataset.delreq}`, { method: "DELETE" }); loadRequests(); loadStats(); } catch (err) { toast(err.message, "err"); }
  }
  if (e.target.closest(".nav a")) $("#nav").classList.remove("open");
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#modal").hidden) closeModal(); });

async function init() {
  const qs1 = new URLSearchParams(location.search);
  if (state.token && qs1.get("landing") !== "1") {
    try {
      const me = await api("/me");
      if (me.user) {
        const lid0 = window.__OPEN_LISTING || qs1.get("listing");
        return location.replace("/app/#" + (lid0 ? `/listing/${lid0}` : qs1.get("my") === "1" ? "/my" : "/"));
      }
    } catch { /* token eskirgan — oddiy sahifa */ }
  }
  $("#year").textContent = new Date().getFullYear();
  const header = $("#header");
  const onScroll = () => header.classList.toggle("scrolled", scrollY > 20);
  addEventListener("scroll", onScroll, { passive: true }); onScroll();
  $("#burger").onclick = (e) => { e.stopPropagation(); $("#nav").classList.toggle("open"); };

  const io = new IntersectionObserver((ents) => ents.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("visible"); io.unobserve(en.target); } }), { threshold: 0.08 });
  $$(".reveal").forEach((el) => io.observe(el));

  $("#heroSearch").onsubmit = (e) => { e.preventDefault(); setFilter({ q: e.target.q.value.trim() }); };
  $("#fRegion").onchange = (e) => setFilter({ region: e.target.value }, false);
  $("#fSort").onchange = (e) => setFilter({ sort: e.target.value }, false);
  $("#moreBtn").onclick = () => loadListings(true);
  $$("#appTabs button").forEach((b) => (b.onclick = () => setAppTab(b.dataset.tab)));

  try {
    state.meta = await api("/meta");
    Lamb.setSoundUrl(state.meta.sound);
    renderSoundToggle();
  } catch (err) {
    toast("Server ishlamayapti: " + err.message, "err");
    return;
  }
  $("#fRegion").innerHTML = regionOptions("", "Barcha hududlar");
  const heroPics = state.meta.images?.hero || {};
  $$("[data-hero]").forEach((t) => {
    const src = heroPics[t.dataset.hero];
    if (src) t.insertAdjacentHTML("beforeend", `<img src="${esc(src)}" alt="">`);
  });
  setAppTab("elon");
  await Promise.all([loadMe(), loadCategories().catch(() => {}), loadStats(), loadPriceIndex(), loadListings()]);
  loadRequests();
  setInterval(() => { if (state.user) loadMe(); }, 30000);

  // ?listing=ID yoki /e/ID bilan ochilsa — e'lonni ko'rsatish
  const lid = window.__OPEN_LISTING || new URLSearchParams(location.search).get("listing");
  if (lid) openListing(lid);
  const qs0 = new URLSearchParams(location.search);
  if (qs0.get("my") === "1") requireAuth(() => openMyListings());
  if (qs0.get("login") === "1" && !state.user) openLogin();
  if (state.meta.maintenance) document.body.insertAdjacentHTML("afterbegin",
    `<div class="maint">⚙️ Saytda texnik ishlar olib borilmoqda. Ba'zi funksiyalar vaqtincha ishlamasligi mumkin.</div>`);
  trackView();
}

function trackView() {
  let vid = localStorage.getItem("bb_vid");
  if (!vid) { vid = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now()).replace(/[^a-zA-Z0-9-]/g, ""); localStorage.setItem("bb_vid", vid); }
  const ref = document.referrer && !document.referrer.startsWith(location.origin) ? document.referrer : "";
  api("/t", { method: "POST", body: { vid, path: location.pathname + location.search, ref, platform: "web" } }).catch(() => {});
}

init();
})();
