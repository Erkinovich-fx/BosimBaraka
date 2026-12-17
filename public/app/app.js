/* ============ Bosim Baraka — mobil ilova (SPA) ============ */
(() => {
"use strict";
const APP_VERSION = "1.0.0";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const price = (n) => (n == null ? "Kelishiladi" : `${num(n)} so'm`);
const initials = (name, phone) => (name || "").trim().split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase() || (phone || "").slice(-2);
const native = window.BosimNative || null;   // Android qobig'i bergan interfeys
const UNIT = (c) => (["yem", "vet", "uskuna"].includes(c) ? "dona" : "bosh");
const ICO = {
  back: '<svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>',
  heart: '<svg viewBox="0 0 24 24"><path d="M12 21s-7.5-4.6-9.5-9.3C1.2 8.4 3.3 5 6.8 5c2 0 3.4 1.1 4.2 2.4h2C13.8 6.1 15.2 5 17.2 5c3.5 0 5.6 3.4 4.3 6.7C19.5 16.4 12 21 12 21z"/></svg>',
  heartFull: '<svg viewBox="0 0 24 24" style="fill:#E5484D;stroke:#E5484D"><path d="M12 21s-7.5-4.6-9.5-9.3C1.2 8.4 3.3 5 6.8 5c2 0 3.4 1.1 4.2 2.4h2C13.8 6.1 15.2 5 17.2 5c3.5 0 5.6 3.4 4.3 6.7C19.5 16.4 12 21 12 21z"/></svg>',
  share: '<svg viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
  phone: '<svg viewBox="0 0 24 24"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
  chat: '<svg viewBox="0 0 24 24"><path d="M21 12a8 8 0 0 1-11.8 7L4 20l1.1-4.6A8 8 0 1 1 21 12Z"/></svg>',
  send: '<svg viewBox="0 0 24 24"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/></svg>',
  camera: '<svg viewBox="0 0 24 24"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>',
  list: '<svg viewBox="0 0 24 24"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></svg>',
  user: '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
  server: '<svg viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="8" rx="2"/><rect x="2" y="13" width="20" height="8" rx="2"/><path d="M6 7h.01M6 17h.01"/></svg>',
  globe: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>',
  out: '<svg viewBox="0 0 24 24"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/></svg>',
  trash: '<svg viewBox="0 0 24 24"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/></svg>',
  chev: '<svg viewBox="0 0 24 24" class="chev"><path d="m9 18 6-6-6-6"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  flag: '<svg viewBox="0 0 24 24"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1zM4 22v-7"/></svg>',
  home: '<svg viewBox="0 0 24 24"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/></svg>',
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  chart: '<svg viewBox="0 0 24 24"><path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-7"/></svg>',
  help: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/></svg>',
  shield: '<svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
  pin: '<svg viewBox="0 0 24 24"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>',
};

function timeAgo(ts) {
  const d = Math.max(0, Date.now() / 1000 - ts);
  if (d < 60) return "hozirgina";
  if (d < 3600) return `${Math.floor(d / 60)} daq oldin`;
  if (d < 86400) return `${Math.floor(d / 3600)} soat oldin`;
  if (d < 86400 * 30) return `${Math.floor(d / 86400)} kun oldin`;
  return `${Math.floor(d / 86400 / 30)} oy oldin`;
}
const hhmm = (ts) => { const d = new Date(ts * 1000); return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };

function toast(text, type = "") {
  const t = document.createElement("div");
  t.className = `toast ${type}`;
  t.textContent = text;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 3000);
}
function vibrate() { try { navigator.vibrate && navigator.vibrate(12); } catch { /* */ } }

// ---------- holat va API ----------
const S = {
  token: localStorage.getItem("bc_token"),
  user: null, unread: 0,
  meta: { regions: [], categories: [], images: { categories: {} } },
  feed: { category: "", q: "", region: "", sort: "", offset: 0, total: 0, items: [], loading: false },
  draft: null,
  scroll: {},
};
const catPic = (slug) => S.meta.images?.categories?.[slug];
const catOf = (slug) => S.meta.categories.find((c) => c.slug === slug) || { name: slug, icon: "🐾" };

async function api(path, { method = "GET", body } = {}) {
  const headers = { "ngrok-skip-browser-warning": "1" };
  if (S.token) headers.Authorization = `Bearer ${S.token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let r;
  try { r = await fetch(`/api${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined }); }
  catch { throw new Error("Internet yoki server bilan aloqa yo'q"); }
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && S.token) setSession(null, null);
  if (!r.ok) throw new Error(data.error || "Xatolik yuz berdi");
  return data;
}
function setSession(token, user) {
  S.token = token; S.user = user;
  if (token) localStorage.setItem("bc_token", token); else localStorage.removeItem("bc_token");
  renderSide();
}
async function loadMe() {
  if (!S.token) { S.user = null; return; }
  try { const r = await api("/me"); S.user = r.user; S.unread = r.unread; } catch { /* */ }
  $("#unreadDot").hidden = !S.unread;
  renderSide();
}

// ---------- marshrutlash ----------
const view = () => $("#view");
const ROUTES = [
  [/^\/?$/, home, "home"],
  [/^\/requests$/, requests, "requests"],
  [/^\/chats$/, chats, "chats", true],
  [/^\/profile$/, profile, "profile"],
  [/^\/listing\/(\d+)$/, listing],
  [/^\/chat\/(\d+)\/(\d+)$/, chat, null, true],
  [/^\/new$/, newListing, null, true],
  [/^\/new-request$/, newRequest, null, true],
  [/^\/my$/, myListings, null, true],
  [/^\/favs$/, favs, null, true],
  [/^\/edit-profile$/, editProfile, null, true],
  [/^\/login$/, login],
  [/^\/prices$/, prices, "prices"],
  [/^\/pay\/(\d+)$/, payScreen, null, true],
];
let cleanup = [];
let currentPath = "";
async function router() {
  cleanup.forEach((f) => f()); cleanup = [];
  const path = (location.hash.slice(1) || "/").split("?")[0];
  if (currentPath) S.scroll[currentPath] = scrollY;
  currentPath = path;
  for (const [rx, fn, tab, auth] of ROUTES) {
    const m = path.match(rx);
    if (!m) continue;
    if (auth && !S.user) { location.replace(`#/login?next=${encodeURIComponent(path)}`); return; }
    document.body.classList.toggle("no-tabbar", !tab);
    renderSide(path);
    $$("#tabbar [data-tab]").forEach((a) => a.classList.toggle("on", a.dataset.tab === tab));
    closeSheet();
    await fn(...m.slice(1));
    requestAnimationFrame(() => scrollTo(0, tab ? S.scroll[path] || 0 : 0));
    return;
  }
  location.replace("#/");
}
const go = (p) => { location.hash = p; };
const back = (fallback = "#/") => { if (history.length > 1) history.back(); else location.replace(fallback); };
const qparam = (k) => new URLSearchParams(location.hash.split("?")[1] || "").get(k);

// ---------- yon panel (kompyuter ekrani) ----------
const NAV = [
  ["Bozor", [["/", "home", "Bosh sahifa"], ["/requests", "search", "Qidiryapman"], ["/prices", "chart", "Narxlar"]]],
  ["Shaxsiy", [["/chats", "chat", "Xabarlar"], ["/my", "list", "Mening e'lonlarim"], ["/favs", "heart", "Saqlanganlar"], ["/profile", "user", "Profil"]]],
];
function renderSide(path = (location.hash.slice(1) || "/").split("?")[0]) {
  const side = $("#side"); if (!side) return;
  const u = S.user;
  const active = (p) => (p === "/" ? path === "/" || path.startsWith("/listing") : path === p || path.startsWith(p + "/"));
  side.innerHTML = `
    <a class="side__brand" href="#/"><img src="/assets/logo.svg" alt=""><span>Bosim <b>Baraka</b><small>Chorva bozori</small></span></a>
    <a class="btn btn--y btn--block side__add" href="#/new">${ICO.plus} E'lon berish</a>
    <nav class="side__nav">${NAV.map(([label, items]) => `<div class="side__label">${label}</div>` + items.map(([p, ic, t]) => `<a href="#${p}" class="${active(p) ? "on" : ""}">${ICO[ic]}<span>${t}</span>${p === "/chats" && S.unread ? `<i class="badge">${S.unread}</i>` : ""}</a>`).join("")).join("")}
      <div class="side__label">Boshqa</div>
      ${u && u.is_admin ? `<a href="/admin" target="_blank">${ICO.shield}<span>Admin panel</span></a>` : ""}
      <a href="/support" target="_blank">${ICO.help}<span>Yordam</span></a>
      <a href="/?landing=1">${ICO.globe}<span>Sayt</span></a>
    </nav>
    <div class="side__user">${u ? `
      <span class="avatar">${esc(initials(u.name, u.phone))}</span>
      <div class="side__who"><b>${esc(u.name || "Foydalanuvchi")}</b><small>${esc(u.phone)}</small></div>
      <button class="side__out" id="sideOut" title="Chiqish">${ICO.out}</button>`
      : `<a class="btn btn--w btn--block" href="#/login?next=/">Kirish</a>`}</div>`;
  const out = $("#sideOut");
  if (out) out.onclick = async () => {
    try { await api("/auth/logout", { method: "POST" }); } catch { /* */ }
    setSession(null, null); S.unread = 0; toast("Tizimdan chiqdingiz"); location.hash = "#/"; renderSide();
  };
}

// ---------- sheet ----------
function openSheet(html) { $("#sheetBox").innerHTML = html; $("#sheet").hidden = false; return $("#sheetBox"); }
function closeSheet() { $("#sheet").hidden = true; $("#sheetBox").innerHTML = ""; }
document.addEventListener("click", (e) => { if (e.target.closest("[data-close-sheet]")) closeSheet(); });

// ================= BOZOR (bosh sahifa) =================
function lcard(l) {
  return `<a class="lcard" href="#/listing/${l.id}">
    <div class="lcard__img">${l.icon}${l.images[0] ? `<img src="${esc(l.images[0])}" loading="lazy" alt="">` : ""}
      <div class="lcard__tags">${l.urgent ? '<span class="tag tag--urgent">Shoshilinch</span>' : ""}${l.seller.verified ? '<span class="tag tag--ok">✓</span>' : ""}</div></div>
    <div class="lcard__body">
      <div class="lcard__title">${esc(l.title)}${l.heads > 1 ? `, ${l.heads} ${UNIT(l.category)}` : ""}</div>
      <div class="lcard__meta">${ICO.pin}<span>${esc(l.district || l.region)} · ${timeAgo(l.created_at)}</span></div>
      <div class="lcard__price">${price(l.price)}</div></div></a>`;
}

async function home() {
  const f = S.feed;
  view().innerHTML = `
    <div class="home-head">
      <div class="home-head__row">
        <div class="brand"><img src="/assets/logo.svg" alt=""><span>Bosim <b>Baraka</b></span></div>
      </div>
      <form class="search" id="sf">
        <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <input type="search" name="q" placeholder="Zot, hayvon, tuman..." value="${esc(f.q)}" enterkeyhint="search">
        <button>Izlash</button>
      </form>
      <div class="pi" id="pi"><div><small>Narx indeksi · Qoramol</small><b>—</b></div><span></span></div>
    </div>
    <div class="dhead">
      <div><div class="dhead__hi">${S.user ? `Assalomu alaykum, ${esc(S.user.name || "do'st")}` : "Xush kelibsiz"}</div><h1>Bosh sahifa</h1></div>
      <form class="dsearch" id="dsf">${ICO.search}<input type="search" name="q" placeholder="Zot, hayvon, tuman..." value="${esc(f.q)}"></form>
      <a class="btn btn--g" href="#/new">${ICO.plus} E'lon berish</a>
    </div>
    <div class="dhero">
      ${S.meta.images?.hero?.["1"] ? `<img src="${esc(S.meta.images.hero["1"])}" alt="">` : ""}
      <div class="dhero__in">
        <span class="dhero__pill" id="dActive">E'lonlar</span>
        <h2>Chorva bozori — bir joyda</h2>
        <p>Qoramol, qo'y, echki, ot va yem-xashak — butun O'zbekiston bo'yicha. Toping, solishtiring va sotuvchi bilan to'g'ridan-to'g'ri bog'laning.</p>
        <div class="dhero__btns"><a class="btn btn--y" href="#grid" id="toFeed">E'lonlarni ko'rish</a><a class="btn btn--ghost" href="#/requests">Qidiryapman</a></div>
      </div>
    </div>
    <div class="dcards">
      <div class="dcard dcard--g" id="dPi"><small>Narx indeksi · Qoramol</small><b>—</b><span></span></div>
      <a class="dcard dcard--y" href="#/requests"><small>Xaridorlar qidiryapti</small><b id="dReq">—</b><span>Sotuvchi sifatida javob bering →</span></a>
      <a class="dcard" href="${S.user ? "#/my" : "#/login?next=/my"}" id="dMine"><small>Mening e'lonlarim</small><b>${S.user ? "—" : "Kirish"}</b><span>${S.user ? "Holat va to'lovlar →" : "E'lon berish uchun kiring →"}</span></a>
    </div>
    <div class="section-title"><h2>Kategoriyalar</h2></div>
    <div class="cats" id="cats">${[{ slug: "", name: "Barchasi", icon: "✨" }, ...S.meta.categories].map((c) => `
      <button class="cat ${c.slug === f.category ? "on" : ""}" data-cat="${c.slug}">
        <div class="cat__img">${catPic(c.slug) ? `<img src="${esc(catPic(c.slug))}" alt="">` : c.icon}</div><span>${esc(c.name)}</span><small class="cat__n" data-n="${c.slug}"></small></button>`).join("")}</div>
    <div class="filters">
      <select id="fr"><option value="">Barcha hududlar</option>${S.meta.regions.map((r) => `<option ${r === f.region ? "selected" : ""}>${esc(r)}</option>`).join("")}</select>
      <select id="fs">${[["", "Eng yangi"], ["price_asc", "Arzonroq"], ["price_desc", "Qimmatroq"], ["popular", "Ommabop"]].map(([v, t]) => `<option value="${v}" ${v === f.sort ? "selected" : ""}>${t}</option>`).join("")}</select>
    </div>
    <div class="section-title"><h2 id="feedTitle">So'nggi e'lonlar</h2><span class="muted small" id="feedCount"></span></div>
    <div class="grid" id="grid"></div>
    <div class="sentinel" id="sentinel"></div>`;

  $("#sf").onsubmit = (e) => { e.preventDefault(); e.target.q.blur(); f.q = e.target.q.value.trim(); reloadFeed(); };
  $("#dsf").onsubmit = (e) => { e.preventDefault(); f.q = e.target.q.value.trim(); reloadFeed(); $("#grid").scrollIntoView({ behavior: "smooth" }); };
  $("#toFeed").onclick = (e) => { e.preventDefault(); $("#feedTitle").scrollIntoView({ behavior: "smooth" }); };
  loadDashCards();
  $("#cats").onclick = (e) => {
    const b = e.target.closest("[data-cat]"); if (!b) return;
    vibrate(); f.category = b.dataset.cat;
    $$(".cat", $("#cats")).forEach((x) => x.classList.toggle("on", x === b));
    reloadFeed();
  };
  $("#fr").onchange = (e) => { f.region = e.target.value; reloadFeed(); };
  $("#fs").onchange = (e) => { f.sort = e.target.value; reloadFeed(); };

  api("/price-index?category=qoramol").then((p) => {
    const cls = p.change > 0 ? "up" : p.change < 0 ? "down" : "";
    const d = $("#dPi");
    if (d) d.innerHTML = `<small>Narx indeksi · ${esc(p.category_name)}</small><b>${p.avg ? price(p.avg) : "—"}</b>
      <span class="${cls}">${p.change > 0 ? "▲" : p.change < 0 ? "▼" : "•"} ${Math.abs(p.change).toFixed(1)}% · ${p.days} kun</span>`;
    $("#pi") && ($("#pi").innerHTML = `<div><small>Narx indeksi · ${esc(p.category_name)}</small><b>${p.avg ? price(p.avg) : "—"}</b></div>
      <span class="${cls}">${p.change > 0 ? "▲" : p.change < 0 ? "▼" : "•"} ${Math.abs(p.change).toFixed(1)}% · ${p.days} kun</span>`);
  }).catch(() => {});

  if (f.items.length) renderFeed(); else await reloadFeed();
  const io = new IntersectionObserver((en) => { if (en[0].isIntersecting) loadMore(); }, { rootMargin: "400px" });
  io.observe($("#sentinel"));
  cleanup.push(() => io.disconnect());
}
async function loadDashCards() {
  api("/categories").then((r) => {
    let total = 0;
    r.items.forEach((c) => { total += c.count; const el = $(`[data-n="${c.slug}"]`); if (el) el.textContent = `${c.count} e'lon`; });
    const all = $('[data-n=""]'); if (all) all.textContent = `${total} e'lon`;
    const a = $("#dActive"); if (a) a.textContent = `${total} ta faol e'lon`;
  }).catch(() => {});
  api("/stats").then((s) => { const el = $("#dReq"); if (el) el.textContent = `${s.requests} ta so'rov`; }).catch(() => {});
  if (S.user) api("/my/listings").then((r) => {
    const el = $("#dMine b"); if (!el) return;
    const act = r.items.filter((l) => l.status === "active").length;
    const wait = r.items.filter((l) => ["pending", "unpaid"].includes(l.status)).length;
    el.textContent = `${act} faol${wait ? ` · ${wait} kutilmoqda` : ""}`;
  }).catch(() => {});
}
function renderFeed() {
  const f = S.feed;
  const g = $("#grid"); if (!g) return;
  g.innerHTML = f.items.map(lcard).join("") || `<div class="empty" style="grid-column:1/-1"><b>🔍</b>Hech narsa topilmadi</div>`;
  $("#feedTitle").textContent = f.q ? `«${f.q}»` : f.category ? catOf(f.category).name : "So'nggi e'lonlar";
  $("#feedCount").textContent = f.total ? `${f.total} ta` : "";
}
async function reloadFeed() {
  const f = S.feed;
  f.offset = 0; f.items = []; f.total = 0;
  const g = $("#grid");
  if (g) g.innerHTML = Lamb.html("E'lonlar yuklanmoqda...");
  Lamb.baa();
  await loadMore(true, performance.now());
}
async function loadMore(force = false, t0 = 0) {
  const f = S.feed;
  if (f.loading || (!force && f.items.length >= f.total)) return;
  f.loading = true;
  const sent = $("#sentinel");
  if (!force && sent) { sent.style.height = "auto"; sent.innerHTML = Lamb.html("Yana e'lonlar..."); }
  const qs = new URLSearchParams({ limit: 12, offset: f.offset });
  for (const k of ["category", "q", "region", "sort"]) if (f[k]) qs.set(k, f[k]);
  try {
    const r = await api(`/listings?${qs}`);
    if (t0) await Lamb.hold(t0);
    f.items.push(...r.items); f.total = r.total; f.offset += r.items.length;
    renderFeed();
  } catch (err) {
    const g = $("#grid"); if (g && !f.items.length) g.innerHTML = `<div class="empty" style="grid-column:1/-1"><b>⚠️</b>${esc(err.message)}</div>`;
  } finally {
    f.loading = false;
    if (sent) { sent.innerHTML = ""; sent.style.height = ""; }
  }
}

// ================= NARXLAR =================
async function prices() {
  view().innerHTML = `<div class="topbar"><h1>Narxlar</h1></div>
    <p class="muted small" style="margin:12px 14px">Kategoriya bo'yicha o'rtacha narx (faol va sotilgan e'lonlar asosida) va 30 kunlik o'zgarish.</p>
    <div class="pgrid" id="pg">${Lamb.html("Narxlar hisoblanmoqda...")}</div>`;
  const cats = S.meta.categories;
  const rows = await Promise.all(cats.map((c) => api(`/price-index?category=${c.slug}`).catch(() => null)));
  $("#pg").innerHTML = rows.map((p, i) => {
    if (!p) return "";
    const c = cats[i], cls = p.change > 0 ? "up" : p.change < 0 ? "down" : "";
    return `<div class="pcard"><div class="pcard__h">${catPic(c.slug) ? `<img src="${esc(catPic(c.slug))}" alt="">` : `<span>${c.icon}</span>`}<b>${esc(c.name)}</b></div>
      <div class="pcard__v">${p.avg ? price(p.avg) : "Ma'lumot yo'q"}</div>
      <div class="pcard__c ${cls}">${p.change > 0 ? "▲" : p.change < 0 ? "▼" : "•"} ${Math.abs(p.change).toFixed(1)}% · ${p.samples} ta e'lon</div>
      ${p.regions.length ? `<div class="pcard__r">${p.regions.slice(0, 3).map((r) => `<div><span>${esc(r.region)}</span><b>${price(r.avg)}</b></div>`).join("")}</div>` : ""}</div>`;
  }).join("");
}

// ================= E'LON SAHIFASI =================
async function listing(id) {
  view().innerHTML = `<div style="padding-top:22vh">${Lamb.html("E'lon ochilmoqda...")}</div>`;
  Lamb.baa();
  const t0 = performance.now();
  let l;
  try { l = await api(`/listings/${id}`); await Lamb.hold(t0); }
  catch (err) { view().innerHTML = `<div class="topbar topbar--light"><button class="iconbtn" data-back>${ICO.back}</button><h1>E'lon</h1></div><div class="empty"><b>😕</b>${esc(err.message)}</div>`; bindBack(); return; }
  const imgs = l.images;
  const props = [
    ["Kategoriya", `${l.icon} ${l.category_name}`], l.breed && ["Zot", l.breed], l.age && ["Yoshi", l.age],
    ["Soni", `${l.heads} ${UNIT(l.category)}`], ["Hudud", [l.region, l.district].filter(Boolean).join(", ")], ["Ko'rishlar", l.views],
  ].filter(Boolean);
  view().innerHTML = `
    <div class="gallery">
      <div class="gallery__track" id="gt">${imgs.length ? imgs.map((u) => `<img src="${esc(u)}" alt="">`).join("") : `<div class="gallery__ph">${l.icon}</div>`}</div>
      ${imgs.length > 1 ? `<span class="gallery__count" id="gc">1 / ${imgs.length}</span>` : ""}
      <div class="gallery__top">
        <button class="iconbtn" data-back>${ICO.back}</button>
        <div style="display:flex;gap:8px"><button class="iconbtn" id="shareBtn">${ICO.share}</button>${l.is_owner ? "" : `<button class="iconbtn" id="favBtn">${l.favorite ? ICO.heartFull : ICO.heart}</button>`}</div>
      </div>
    </div>
    <div class="detail">
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        ${l.status !== "active" ? `<span class="tag tag--${l.status}">${statusName(l.status)}</span>` : ""}
        ${l.urgent ? '<span class="tag tag--urgent">Shoshilinch</span>' : ""}${l.vet_doc ? '<span class="tag tag--vet">Vet hujjati bor</span>' : ""}
      </div>
      <div class="detail__price">${price(l.price)}</div>
      <div class="detail__title">${esc(l.title)}</div>
      <div class="muted small">${timeAgo(l.created_at)} · №${l.id}</div>
      <div class="props">${props.map(([k, v]) => `<div><small>${k}</small>${esc(v)}</div>`).join("")}</div>
      ${l.description ? `<div class="desc">${esc(l.description)}</div>` : ""}
      <div class="seller"><span class="avatar">${esc(initials(l.seller.name))}</span>
        <div style="flex:1"><b>${esc(l.seller.name || "Sotuvchi")}</b> ${l.seller.verified ? '<span class="tag tag--ok">✓ Tasdiqlangan</span>' : ""}
        <div class="muted small">${l.seller.listings} ta faol e'lon</div></div></div>
      ${l.is_owner ? "" : `<div class="linkrow"><button id="reportBtn">Shikoyat qilish</button></div>`}
    </div>
    <div class="actionbar">
      ${l.is_owner ? `<a class="btn btn--g" href="#/my">Mening e'lonlarim</a>` : `
        <button class="btn btn--w" id="chatBtn">${ICO.chat} Yozish</button>
        ${l.phone ? `<a class="btn btn--y" data-contact="${l.id}" href="tel:${esc(l.phone)}">${ICO.phone} Qo'ng'iroq</a>` : `<button class="btn btn--y" id="callBtn">${ICO.phone} Qo'ng'iroq</button>`}`}
    </div>`;
  bindBack();
  const gt = $("#gt");
  if (imgs.length > 1) gt.addEventListener("scroll", () => { $("#gc").textContent = `${Math.round(gt.scrollLeft / gt.clientWidth) + 1} / ${imgs.length}`; }, { passive: true });
  const needLogin = () => go(`/login?next=${encodeURIComponent(`/listing/${id}`)}`);
  $("#shareBtn").onclick = async () => {
    const url = `${location.origin}/e/${l.id}`;
    const text = `${l.title} — ${price(l.price)}`;
    if (native?.share) native.share(text, url);
    else if (window.BosimIOS) window.BosimIOS.share(text, url);
    else if (navigator.share) navigator.share({ title: text, url }).catch(() => {});
    else { try { await navigator.clipboard.writeText(url); toast("Havola nusxalandi"); } catch { toast(url); } }
  };
  if (l.is_owner) return;
  $("#chatBtn").onclick = () => (S.user ? go(`/chat/${l.id}/${l.seller.id}`) : needLogin());
  $("#callBtn") && ($("#callBtn").onclick = needLogin);
  $("#favBtn").onclick = async () => {
    if (!S.user) return needLogin();
    try { const r = await api(`/listings/${l.id}/favorite`, { method: "POST" }); vibrate(); $("#favBtn").innerHTML = r.favorite ? ICO.heartFull : ICO.heart; toast(r.favorite ? "Saqlandi" : "Saqlanganlardan olindi"); }
    catch (err) { toast(err.message, "err"); }
  };
  $("#reportBtn").onclick = () => {
    if (!S.user) return needLogin();
    const box = openSheet(`<h3>Shikoyat sababi</h3><div class="form">
      ${["Firibgarlik", "Noto'g'ri narx yoki ma'lumot", "Allaqachon sotilgan", "Taqiqlangan kontent"].map((r) => `<button class="btn btn--w btn--block" data-r="${r}">${r}</button>`).join("")}
      <button class="btn btn--block" data-close-sheet>Bekor qilish</button></div>`);
    box.onclick = async (e) => {
      const b = e.target.closest("[data-r]"); if (!b) return;
      try { await api(`/listings/${l.id}/report`, { method: "POST", body: { reason: b.dataset.r } }); closeSheet(); toast("Shikoyat yuborildi. Rahmat!", "ok"); }
      catch (err) { toast(err.message, "err"); }
    };
  };
}
const statusName = (s) => ({ unpaid: "To'lanmagan", pending: "Moderatsiyada", active: "Faol", rejected: "Rad etilgan", sold: "Sotilgan", archived: "Arxivda", expired: "Muddati tugagan" }[s] || s);
const PLATFORM = native ? "android" : (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.bosim) ? "ios" : "app";
function bindBack(fallback) { $$("[data-back]").forEach((b) => (b.onclick = () => back(fallback))); }

// ================= KIRISH =================
function login() {
  const next = qparam("next") || "/profile";
  const auth = S.meta.auth || {};
  // SMS ulanmagan, Telegram bor — Telegram asosiy usul, raqam orqali kirish yashirin (admin / do'kon tekshiruvi uchun)
  const tgFirst = !!(auth.telegram && !auth.sms);
  const tgBtn = `<button class="btn btn--tg btn--block" id="tgBtn" type="button">✈️ Telegram orqali kirish</button>`;
  const phoneForm = `<form class="form" id="pf">
        <label class="phone-in">+998<input name="phone" type="tel" inputmode="tel" placeholder="90 123 45 67" autocomplete="tel" required></label>
        <div class="err" id="err"></div>
        <button class="btn btn--y btn--block">Kod olish</button>
      </form>`;
  view().innerHTML = `
    <div class="topbar topbar--light"><button class="iconbtn" data-back>${ICO.back}</button><h1></h1></div>
    <div class="pad">
      <img src="/assets/logo.svg" alt="" style="width:64px;height:64px;margin:8px 0 16px">
      <h2 style="font-size:26px">Kirish</h2>
      ${tgFirst ? `<p class="muted" style="margin:6px 0 22px">Telegram orqali kiring — raqamingizni bot orqali tasdiqlaysiz. Parol kerak emas.</p>
      ${tgBtn}
      <details class="altlogin"><summary>Telefon raqam orqali kirish</summary>${phoneForm}</details>` : `
      <p class="muted" style="margin:6px 0 22px">Telefon raqamingizni kiriting — SMS orqali kod yuboramiz. Parol kerak emas.</p>
      ${phoneForm}
      ${auth.telegram ? `<div class="or"><span>yoki</span></div>${tgBtn}` : ""}`}
      <p class="muted small" style="margin-top:16px;text-align:center">Kirish orqali <a href="/oferta" target="_blank">foydalanish shartlari</a> va
        <a href="/privacy" target="_blank">maxfiylik siyosati</a>ga rozilik bildirasiz.</p>
    </div>`;
  bindBack();
  $("#tgBtn") && ($("#tgBtn").onclick = () => tgLogin(next));
  const inp = $("#pf input");
  inp.addEventListener("input", () => {
    const d = inp.value.replace(/\D/g, "").replace(/^998/, "").slice(0, 9);
    inp.value = [d.slice(0, 2), d.slice(2, 5), d.slice(5, 7), d.slice(7, 9)].filter(Boolean).join(" ");
  });
  $("#pf").onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("button", e.target); btn.disabled = true;
    try { codeStep(await api("/auth/send-code", { method: "POST", body: { phone: "998" + inp.value.replace(/\D/g, "") } }), next); }
    catch (err) { $("#err").textContent = err.message; btn.disabled = false; }
  };
}
async function tgLogin(next) {
  let r;
  try { r = await api("/auth/tg/start", { method: "POST" }); } catch (err) { return toast(err.message, "err"); }
  if (native && native.openExternal) native.openExternal(r.url);
  else if (window.BosimIOS) window.BosimIOS.openExternal(r.url);
  else window.open(r.url, "_blank");
  view().innerHTML = `<div class="topbar topbar--light"><button class="iconbtn" data-back>${ICO.back}</button><h1></h1></div>
    <div class="pad"><h2 style="font-size:24px">Telegram orqali kirish</h2>
      <p class="muted" style="margin:8px 0 18px">Telegram'da botni oching va <b>«📱 Raqamni yuborish»</b> tugmasini bosing. Shundan so'ng shu yerga qayting.</p>
      <a class="btn btn--tg btn--block" href="${esc(r.url)}" target="_blank">Telegram'ni ochish</a>
      <p class="muted" style="text-align:center;margin-top:16px" id="tgw">Tasdiqlash kutilmoqda...</p></div>`;
  bindBack();
  let alive = true; cleanup.push(() => { alive = false; });
  const t0 = Date.now();
  while (alive && Date.now() - t0 < 15 * 60 * 1000) {
    await new Promise((res) => setTimeout(res, 2000));
    if (!alive) return;
    try {
      const c = await api("/auth/tg/check", { method: "POST", body: { token: r.token, platform: PLATFORM, lang: I18N.lang } });
      if (c.status === "ok") {
        setSession(c.token, c.user); await loadMe();
        if (c.is_new || !c.user.name) return location.replace(`#/edit-profile?first=1&next=${encodeURIComponent(next)}`);
        toast("Xush kelibsiz!", "ok"); return location.replace(`#${next}`);
      }
    } catch (err) { const w = $("#tgw"); if (w) w.textContent = err.message; return; }
  }
}

function codeStep(info, next) {
  view().innerHTML = `
    <div class="topbar topbar--light"><button class="iconbtn" id="b">${ICO.back}</button><h1></h1></div>
    <div class="pad">
      <h2 style="font-size:26px">SMS kod</h2>
      <p class="muted" style="margin:6px 0 18px"><b>${esc(info.phone)}</b> raqamiga 6 xonali kod yubordik.</p>
      ${info.dev_code ? `<p class="hint">Sinov rejimi: kod <b>${esc(info.dev_code)}</b></p>` : ""}
      <form class="form" id="cf">
        <input class="input code" name="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="••••••" required>
        <div class="err" id="err"></div>
        <button class="btn btn--y btn--block">Tasdiqlash</button>
        <button type="button" class="btn btn--block" id="rs" disabled>Qayta yuborish</button>
      </form>
    </div>`;
  $("#b").onclick = login;
  const code = $("#cf input");
  setTimeout(() => code.focus(), 100);
  let left = 60;
  const t = setInterval(() => { left--; const b = $("#rs"); if (!b) return clearInterval(t); b.textContent = left > 0 ? `Qayta yuborish (${left})` : "Qayta yuborish"; b.disabled = left > 0; if (left <= 0) clearInterval(t); }, 1000);
  cleanup.push(() => clearInterval(t));
  $("#rs").onclick = async () => { try { clearInterval(t); codeStep(await api("/auth/send-code", { method: "POST", body: { phone: info.phone } }), next); } catch (err) { $("#err").textContent = err.message; } };
  const submit = async () => {
    const btn = $("#cf button"); btn.disabled = true;
    try {
      const r = await api("/auth/verify", { method: "POST", body: { phone: info.phone, code: code.value, platform: PLATFORM, lang: I18N.lang } });
      setSession(r.token, r.user); await loadMe();
      if (r.is_new || !r.user.name) return location.replace(`#/edit-profile?first=1&next=${encodeURIComponent(next)}`);
      toast("Xush kelibsiz!", "ok"); location.replace(`#${next}`);
    } catch (err) { $("#err").textContent = err.message; btn.disabled = false; }
  };
  $("#cf").onsubmit = (e) => { e.preventDefault(); submit(); };
  code.addEventListener("input", () => { if (code.value.replace(/\D/g, "").length === 6) submit(); });
}

// ================= PROFIL =================
async function profile() {
  await loadMe();
  if (!S.user) {
    view().innerHTML = `<div class="guest">
      <img src="/assets/logo.svg" alt="">
      <h2>Bosim Baraka'ga xush kelibsiz</h2>
      <p class="muted">E'lon berish, sotuvchiga yozish va saqlash uchun kiring.</p>
      <a class="btn btn--y btn--block" href="#/login?next=/profile">Kirish / Ro'yxatdan o'tish</a></div>
      <div class="menu">${langItem()}${soundItem()}${nativeMenu()}<a href="/" target="_blank">${ICO.globe} Saytni ochish ${ICO.chev}</a></div>
      ${docsMenu()}
      <div class="ver">Bosim Baraka ${APP_VERSION}</div>`;
    bindNativeMenu(); return;
  }
  const u = S.user;
  view().innerHTML = `
    <div class="prof"><span class="avatar">${esc(initials(u.name, u.phone))}</span>
      <div><b>${esc(u.name || "Foydalanuvchi")}</b><span style="opacity:.8">${esc(u.phone)}</span>${u.verified ? ' <span class="tag tag--ok">✓</span>' : ""}</div></div>
    <div class="menu">
      <a href="#/my">${ICO.list} Mening e'lonlarim ${ICO.chev}</a>
      <a href="#/favs">${ICO.heart} Saqlanganlar ${ICO.chev}</a>
      <a href="#/chats">${ICO.chat} Xabarlar ${S.unread ? `<span class="badge" style="margin-left:auto">${S.unread}</span>` : ICO.chev}</a>
      <a href="#/edit-profile">${ICO.user} Profilni tahrirlash ${ICO.chev}</a>
    </div>
    <div class="menu">${langItem()}${soundItem()}${nativeMenu()}<a href="/" target="_blank">${ICO.globe} Saytni ochish ${ICO.chev}</a>${u.is_admin ? `<a href="/admin" target="_blank">${ICO.server} Admin panel ${ICO.chev}</a>` : ""}</div>
    ${docsMenu()}
    <div class="menu">
      <button id="logout">${ICO.out} Chiqish</button>
      <button id="del" class="red">${ICO.trash} Akkauntni o'chirish</button>
    </div>
    <div class="ver">Bosim Baraka ${APP_VERSION}</div>`;
  bindNativeMenu();
  $("#logout").onclick = async () => { try { await api("/auth/logout", { method: "POST" }); } catch { /* */ } setSession(null, null); S.unread = 0; $("#unreadDot").hidden = true; toast("Tizimdan chiqdingiz"); profile(); };
  $("#del").onclick = () => {
    const box = openSheet(`<h3>Akkauntni o'chirish</h3><p class="muted">Akkauntingiz, barcha e'lonlaringiz va xabarlaringiz butunlay o'chiriladi. Buni qaytarib bo'lmaydi.</p>
      <div class="form"><button class="btn btn--danger btn--block" id="yes">Ha, butunlay o'chirish</button><button class="btn btn--block" data-close-sheet>Bekor qilish</button></div>`);
    $("#yes", box).onclick = async () => { try { await api("/me", { method: "DELETE" }); setSession(null, null); closeSheet(); toast("Akkaunt o'chirildi"); profile(); } catch (err) { toast(err.message, "err"); } };
  };
}
function langItem() {
  return `<button id="langBtn">🌐&nbsp; Til / Язык <span class="muted small" style="margin-left:auto">${I18N.lang === "ru" ? "Русский" : "O'zbekcha"}</span></button>`;
}
function docsMenu() {
  return `<div class="menu"><a href="/support" target="_blank">💬&nbsp; Yordam ${ICO.chev}</a><a href="/oferta" target="_blank">📄&nbsp; Ommaviy oferta ${ICO.chev}</a>
    <a href="/privacy" target="_blank">🔒&nbsp; Maxfiylik siyosati ${ICO.chev}</a></div>`;
}
function nativeMenu() {
  if (!native) return "";
  try { if (native.isRelease && native.isRelease()) return ""; } catch { /* */ }
  let srv = ""; try { srv = native.getServer(); } catch { /* */ }
  return `<button id="srvBtn">${ICO.server} Server manzili <span class="muted small" style="margin-left:auto">${esc(srv.replace(/^https?:\/\//, ""))}</span></button>`;
}
function soundItem() {
  return `<button id="sndBtn">${Lamb.muted() ? "🔇" : "🔊"}&nbsp; Qo'zichoq ovozi <span class="muted small" style="margin-left:auto">${Lamb.muted() ? "o'chirilgan" : "yoqilgan"}</span></button>`;
}
function bindNativeMenu() {
  const b = $("#srvBtn"); if (b) b.onclick = () => native.openSetup();
  const lb = $("#langBtn"); if (lb) lb.onclick = () => I18N.toggle();
  const s = $("#sndBtn");
  if (s) s.onclick = () => { Lamb.setMuted(!Lamb.muted()); s.outerHTML = soundItem(); bindNativeMenu(); if (!Lamb.muted()) Lamb.baa(true); };
}

function editProfile() {
  const first = qparam("first"), next = qparam("next") || "/profile";
  const u = S.user;
  view().innerHTML = `
    <div class="topbar topbar--light">${first ? "" : `<button class="iconbtn" data-back>${ICO.back}</button>`}<h1>${first ? "Tanishib olaylik" : "Profil"}</h1></div>
    <form class="form pad" id="ef">
      <label class="field">Ismingiz<input class="input" name="name" value="${esc(u.name)}" maxlength="60" required placeholder="Masalan: Akmal Rahimov"></label>
      <label class="field">Hudud<select name="region"><option value="">Tanlang</option>${S.meta.regions.map((r) => `<option ${r === u.region ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>
      <div class="err" id="err"></div>
      <button class="btn btn--y btn--block">Saqlash</button>
    </form>`;
  bindBack("#/profile");
  $("#ef").onsubmit = async (e) => {
    e.preventDefault();
    try { const r = await api("/me", { method: "PATCH", body: { name: e.target.name.value, region: e.target.region.value } }); S.user = r.user; toast("Saqlandi", "ok"); location.replace(`#${next}`); }
    catch (err) { $("#err").textContent = err.message; }
  };
}

// ================= MENING E'LONLARIM / SAQLANGANLAR =================
function itemRow(l, acts = "") {
  return `<div class="item"><a class="item__img" href="#/listing/${l.id}">${l.images[0] ? `<img src="${esc(l.images[0])}" alt="">` : l.icon}</a>
    <div class="item__body"><a href="#/listing/${l.id}"><b>${esc(l.title)}</b></a>
      <p>${price(l.price)} · 👁 ${l.views} · ${timeAgo(l.created_at)}</p>
      ${l.status ? `<span class="tag tag--${l.status}">${statusName(l.status)}</span>${l.reject_reason ? ` <span class="muted small">${esc(l.reject_reason)}</span>` : ""}` : ""}
      ${acts ? `<div class="item__acts">${acts}</div>` : ""}</div></div>`;
}
async function myListings() {
  view().innerHTML = `<div class="topbar"><button class="iconbtn" data-back>${ICO.back}</button><h1>Mening e'lonlarim</h1><a class="iconbtn" href="#/new">${ICO.plus}</a></div><div class="list" style="padding-top:14px" id="ml">${Lamb.html()}</div>`;
  bindBack("#/profile");
  const render = async () => {
    const r = await api("/my/listings");
    $("#ml").innerHTML = r.items.map((l) => itemRow(l, `
      ${l.status === "unpaid" ? `<button class="btn btn--y btn--sm" data-pay="${l.id}">To'lash</button>` : ""}
      ${l.status === "expired" ? `<button class="btn btn--y btn--sm" data-pay="${l.id}">Uzaytirish</button>` : ""}
      ${l.status === "active" ? `<button class="btn btn--w btn--sm" data-st="${l.id}:sold">Sotildi</button>` : ""}
      ${["sold", "archived"].includes(l.status) ? `<button class="btn btn--w btn--sm" data-st="${l.id}:active">Qayta faollashtirish</button>` : ""}
      <button class="btn btn--danger btn--sm" data-del="${l.id}">O'chirish</button>`)).join("")
      || `<div class="empty"><b>📭</b>Hali e'lon yo'q<br><br><a class="btn btn--y" href="#/new">E'lon berish</a></div>`;
  };
  try { await render(); } catch (err) { $("#ml").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
  $("#ml").onclick = async (e) => {
    const st = e.target.closest("[data-st]"), del = e.target.closest("[data-del]"), pay = e.target.closest("[data-pay]");
    try {
      if (pay) { const o = await api(`/listings/${pay.dataset.pay}/pay`, { method: "POST" }); return go(`/pay/${o.id}`); }
      if (st) { const [id, s] = st.dataset.st.split(":"); await api(`/listings/${id}`, { method: "PATCH", body: { status: s } }); toast("Yangilandi", "ok"); S.feed.items = []; render(); }
      if (del) {
        const box = openSheet(`<h3>E'lonni o'chirasizmi?</h3><p class="muted">Buni qaytarib bo'lmaydi.</p><div class="form"><button class="btn btn--danger btn--block" id="yes">O'chirish</button><button class="btn btn--block" data-close-sheet>Bekor qilish</button></div>`);
        $("#yes", box).onclick = async () => { await api(`/listings/${del.dataset.del}`, { method: "DELETE" }); closeSheet(); toast("O'chirildi"); S.feed.items = []; render(); };
      }
    } catch (err) { toast(err.message, "err"); }
  };
}
async function favs() {
  view().innerHTML = `<div class="topbar"><button class="iconbtn" data-back>${ICO.back}</button><h1>Saqlanganlar</h1></div><div class="grid" style="padding-top:14px" id="fg">${Lamb.html()}</div>`;
  bindBack("#/profile");
  try { const r = await api("/my/favorites"); $("#fg").innerHTML = r.items.map(lcard).join("") || `<div class="empty" style="grid-column:1/-1"><b>♡</b>Hali hech narsa saqlanmagan</div>`; }
  catch (err) { $("#fg").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}

// ================= YANGI E'LON (4 qadam) =================
function resizeImage(file, max = 1280) {
  return new Promise((resolve, reject) => {
    const img = new Image(); const url = URL.createObjectURL(file);
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height));
      const c = document.createElement("canvas"); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
      resolve(c.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Rasmni o'qib bo'lmadi")); };
    img.src = url;
  });
}
function newListing() {
  if (!S.draft) S.draft = { step: 1, category: "", images: [], title: "", breed: "", age: "", heads: 1, price: "", negotiable: false, description: "", urgent: false, vet_doc: false, region: S.user.region || "", district: "", phone: S.user.phone };
  renderWizard();
}
const STEPS = ["Nima sotasiz?", "Rasmlar qo'shing", "Ma'lumotlar", "Hudud va aloqa"];
function renderWizard() {
  const d = S.draft;
  const head = `<div class="wiz-head"><div class="topbar topbar--light"><button class="iconbtn" id="wb">${ICO.back}</button><h1>Yangi e'lon</h1><span class="muted small">${d.step} / 4</span></div>
    <div class="progress"><i style="width:${d.step * 25}%"></i></div></div><div class="wiz-q">${STEPS[d.step - 1]}</div>`;
  let body = "";
  if (d.step === 1) {
    body = `<div class="catgrid">${S.meta.categories.map((c) => `<button class="catpick ${c.slug === d.category ? "on" : ""}" data-c="${c.slug}">${catPic(c.slug) ? `<img src="${esc(catPic(c.slug))}" alt="">` : ""}<span>${c.icon} ${esc(c.name)}</span></button>`).join("")}</div>`;
  } else if (d.step === 2) {
    body = `<p class="muted small" style="margin:-6px 14px 12px">6 tagacha rasm. Birinchi rasm asosiy bo'ladi. Yaxshi yorug'likda, hayvonni to'liq ko'rsatib suratga oling.</p>
      <div class="photos">${d.images.map((src, i) => `<div class="photo"><img src="${src}" alt="">${i ? "" : '<span class="main">Asosiy</span>'}<button data-rm="${i}">×</button></div>`).join("")}
      ${d.images.length < 6 ? `<label class="photo-add"><div>${ICO.camera}<br>Rasm qo'shish</div><input type="file" accept="image/*" multiple hidden id="fi"></label>` : ""}</div>`;
  } else if (d.step === 3) {
    body = `<div class="form pad" style="padding-top:0">
      <label class="field">Sarlavha<input class="input" id="t" maxlength="80" value="${esc(d.title)}" placeholder="Masalan: Golshtin sigir, sog'in"></label>
      <div class="row2"><label class="field">Zot<input class="input" id="br" maxlength="40" value="${esc(d.breed)}" placeholder="Hisori"></label>
      <label class="field">Yoshi<input class="input" id="ag" maxlength="30" value="${esc(d.age)}" placeholder="2 yosh"></label></div>
      <label class="field">Soni (${UNIT(d.category)})<input class="input" id="hd" type="number" inputmode="numeric" min="1" value="${esc(d.heads)}"></label>
      <label class="field">Narx, so'm<input class="input" id="pr" inputmode="numeric" value="${d.price ? num(d.price) : ""}" placeholder="15 000 000" ${d.negotiable ? "disabled" : ""}></label>
      <label class="switch">Narxi kelishiladi<input type="checkbox" id="ng" ${d.negotiable ? "checked" : ""}></label>
      <label class="field">Tavsif<textarea id="ds" maxlength="2000" placeholder="Holati, sut miqdori, hujjatlari...">${esc(d.description)}</textarea></label>
      <label class="switch">Shoshilinch sotiladi<input type="checkbox" id="ur" ${d.urgent ? "checked" : ""}></label>
      <label class="switch">Vet hujjati bor<input type="checkbox" id="vt" ${d.vet_doc ? "checked" : ""}></label></div>`;
  } else {
    body = `<div class="form pad" style="padding-top:0">
      <label class="field">Viloyat<select id="rg"><option value="">Tanlang</option>${S.meta.regions.map((r) => `<option ${r === d.region ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>
      <label class="field">Tuman<input class="input" id="dt" maxlength="40" value="${esc(d.district)}" placeholder="Masalan: Zomin"></label>
      <label class="field">Aloqa uchun telefon<input class="input" id="ph" type="tel" inputmode="tel" value="${esc(d.phone)}"></label>
      ${priceFor(d.category) ? `<p class="hint small">E'lon joylash narxi: <b>${num(priceFor(d.category))} so'm</b> · ${S.meta.billing.days} kun. To'lov Payme yoki Click orqali.</p>` : ""}
      <p class="hint small">E'lon moderatsiyadan o'tgach chiqadi — odatda bir necha soat ichida.</p>
      <div class="err" id="err"></div></div>`;
  }
  const canNext = d.step === 1 ? !!d.category : true;
  view().innerHTML = head + `<div class="wiz-body">${body}</div>
    <div class="wiz-foot">${d.step > 1 ? '<button class="btn btn--w" id="prev">Orqaga</button>' : ""}
    <button class="btn btn--y" id="next" ${canNext ? "" : "disabled"}>${d.step === 4 ? "E'lonni joylash" : "Davom etish"}</button></div>`;

  const save3 = () => {
    if (d.step !== 3) return;
    d.title = $("#t").value.trim(); d.breed = $("#br").value.trim(); d.age = $("#ag").value.trim();
    d.heads = $("#hd").value || 1; d.price = $("#pr").value.replace(/\D/g, ""); d.negotiable = $("#ng").checked;
    d.description = $("#ds").value; d.urgent = $("#ur").checked; d.vet_doc = $("#vt").checked;
  };
  const save4 = () => { if (d.step !== 4) return; d.region = $("#rg").value; d.district = $("#dt").value.trim(); d.phone = $("#ph").value.trim(); };
  $("#wb").onclick = () => { save3(); save4(); if (d.step > 1) { d.step--; renderWizard(); } else { back(); } };
  $("#prev") && ($("#prev").onclick = () => { save3(); save4(); d.step--; renderWizard(); scrollTo(0, 0); });

  if (d.step === 1) $(".catgrid").onclick = (e) => { const b = e.target.closest("[data-c]"); if (!b) return; vibrate(); d.category = b.dataset.c; d.step = 2; renderWizard(); scrollTo(0, 0); };
  if (d.step === 2) {
    const fi = $("#fi");
    fi && (fi.onchange = async () => {
      for (const f of [...fi.files].slice(0, 6 - d.images.length)) { try { d.images.push(await resizeImage(f)); } catch (err) { toast(err.message, "err"); } }
      renderWizard();
    });
    $(".photos").onclick = (e) => { const rm = e.target.closest("[data-rm]"); if (rm) { d.images.splice(+rm.dataset.rm, 1); renderWizard(); } };
  }
  if (d.step === 3) {
    const pr = $("#pr");
    pr.oninput = () => { const v = pr.value.replace(/\D/g, ""); pr.value = v ? num(+v) : ""; };
    $("#ng").onchange = (e) => { pr.disabled = e.target.checked; if (e.target.checked) pr.value = ""; };
  }
  $("#next").onclick = async () => {
    save3(); save4();
    if (d.step === 2 && !d.images.length) {
      const box = openSheet(`<h3>Rasmsiz davom etasizmi?</h3><p class="muted">Rasmli e'lonlar 5 barobar ko'p ko'riladi.</p><div class="form"><button class="btn btn--y btn--block" data-close-sheet>Rasm qo'shaman</button><button class="btn btn--w btn--block" id="skip">Rasmsiz davom etish</button></div>`);
      $("#skip", box).onclick = () => { closeSheet(); d.step = 3; renderWizard(); scrollTo(0, 0); };
      return;
    }
    if (d.step === 3) {
      if (!d.title) return toast("Sarlavhani yozing", "err");
      if (!d.negotiable && !d.price) return toast("Narxni yozing yoki «Kelishiladi»ni yoqing", "err");
    }
    if (d.step < 4) { d.step++; renderWizard(); scrollTo(0, 0); return; }
    if (!d.region) return toast("Viloyatni tanlang", "err");
    const btn = $("#next"); btn.disabled = true; btn.textContent = "Yuborilmoqda...";
    try {
      const r = await api("/listings", { method: "POST", body: {
        category: d.category, title: d.title, breed: d.breed, age: d.age, heads: d.heads,
        price: d.negotiable ? null : d.price, description: d.description, urgent: d.urgent, vet_doc: d.vet_doc,
        region: d.region, district: d.district, phone: d.phone, images: d.images } });
      S.draft = null; S.feed.items = [];
      if (r.status === "unpaid" && r.order) return location.replace(`#/pay/${r.order.id}`);
      view().innerHTML = `<div class="guest" style="padding-top:80px"><div style="font-size:72px">🎉</div>
        <h2>${r.status === "active" ? "E'lon chop etildi!" : "E'lon moderatsiyaga yuborildi"}</h2>
        <p class="muted">${r.status === "active" ? "E'loningiz bozorda ko'rinmoqda." : "Tekshiruvdan so'ng chiqadi. Holatini «Mening e'lonlarim»da kuzating."}</p>
        <a class="btn btn--y btn--block" href="#/my">Mening e'lonlarim</a><br><br><a class="btn btn--w btn--block" href="#/">Bozorga qaytish</a></div>`;
    } catch (err) { btn.disabled = false; btn.textContent = "E'lonni joylash"; $("#err").textContent = err.message; toast(err.message, "err"); }
  };
}

// ================= TO'LOV =================
function priceFor(slug) { const b = S.meta.billing; return b && b.paid ? (b.prices[slug] || 0) : 0; }
async function payScreen(id) {
  view().innerHTML = `<div class="topbar"><button class="iconbtn" data-back>${ICO.back}</button><h1>To'lov</h1></div><div id="pv">${Lamb.html()}</div>`;
  bindBack("#/my");
  let o;
  try { o = await api(`/orders/${id}`); } catch (err) { $("#pv").innerHTML = `<div class="empty">${esc(err.message)}</div>`; return; }
  const draw = () => {
    if (o.status === "paid") {
      $("#pv").innerHTML = `<div class="guest" style="padding-top:50px"><div style="font-size:72px">✅</div><h2>To'lov qabul qilindi!</h2>
        <p class="muted">E'loningiz moderatsiyaga yuborildi — odatda bir necha soat ichida chop etiladi.</p>
        <a class="btn btn--y btn--block" href="#/my">Mening e'lonlarim</a></div>`;
      return;
    }
    const L = o.pay || {}, provs = (S.meta.billing && S.meta.billing.providers) || [];
    $("#pv").innerHTML = `<div class="pad">
      <p class="muted">${o.kind === "renew" ? "E'lon muddatini uzaytirish" : "E'lonni joylashtirish"}${o.listing ? `: <b>${esc(o.listing.title)}</b>` : ""}</p>
      <div class="paybox"><small>To'lov summasi</small><b>${num(o.amount)} so'm</b><span class="muted small">${S.meta.billing.days} kun davomida saytda va ilovada ko'rinadi</span></div>
      <div class="form">
        ${L.payme ? `<a class="paybtn paybtn--payme" href="${esc(L.payme)}">Payme orqali to'lash</a>` : ""}
        ${L.click ? `<a class="paybtn paybtn--click" href="${esc(L.click)}">Click orqali to'lash</a>` : ""}
        ${!L.payme && !L.click && provs.includes("dev") ? `<button class="btn btn--y btn--block" id="devPay">Sinov to'lovi (haqiqiy pul yechilmaydi)</button>` : ""}
        ${o.status === "cancelled" ? `<p class="err">Buyurtma bekor qilingan.</p>` : ""}
      </div>
      <p class="muted small" style="text-align:center;margin-top:14px">To'lovdan so'ng e'lon moderatsiyadan o'tib chop etiladi. <a href="/oferta" target="_blank">Ommaviy oferta</a></p></div>`;
    const dp = $("#devPay");
    if (dp) dp.onclick = async () => { try { await api(`/orders/${o.id}/dev-pay`, { method: "POST" }); } catch (err) { toast(err.message, "err"); } };
  };
  draw();
  let alive = true; cleanup.push(() => { alive = false; });
  while (alive && o.status === "new") {
    await new Promise((res) => setTimeout(res, 3000));
    if (!alive) return;
    try { const n = await api(`/orders/${id}`); if (n.status !== o.status) { o = n; S.feed.items = []; draw(); } } catch { /* */ }
  }
}

// ================= QIDIRYAPMAN =================
async function requests() {
  view().innerHTML = `<div class="topbar"><h1>Xaridorlar qidiryapti</h1></div>
    <p class="muted small" style="margin:12px 14px">Sizda shu narsa bormi? Xaridor bilan bog'laning.</p>
    <div class="list" id="rl">${Lamb.html("So'rovlar yuklanmoqda...")}</div>
    <a class="fab" href="#/new-request">${ICO.plus} So'rov qoldirish</a>`;
  try {
    const r = await api("/requests?limit=50");
    $("#rl").innerHTML = r.items.map((q) => `<div class="req">
      <div class="req__top"><span style="font-size:20px">${q.icon}</span>${esc(q.category_name)} · ${esc(q.region || "Butun O'zbekiston")} · ${timeAgo(q.created_at)}</div>
      <p>${esc(q.text)}</p>
      <div class="req__foot"><span class="req__budget">${q.budget ? price(q.budget) : "Byudjet kelishiladi"}</span>
        ${S.user && q.user_id === S.user.id ? `<button class="btn btn--danger btn--sm" data-del="${q.id}">O'chirish</button>`
          : q.phone ? `<a class="btn btn--g btn--sm" href="tel:${esc(q.phone)}">${ICO.phone} ${esc(q.user_name || "Qo'ng'iroq")}</a>`
          : `<a class="btn btn--g btn--sm" href="#/login?next=/requests">Bog'lanish</a>`}</div></div>`).join("")
      || `<div class="empty"><b>🙌</b>Hozircha so'rovlar yo'q</div>`;
    $("#rl").onclick = async (e) => {
      const d = e.target.closest("[data-del]"); if (!d) return;
      try { await api(`/requests/${d.dataset.del}`, { method: "DELETE" }); toast("O'chirildi"); requests(); } catch (err) { toast(err.message, "err"); }
    };
  } catch (err) { $("#rl").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}
function newRequest() {
  view().innerHTML = `<div class="topbar topbar--light"><button class="iconbtn" data-back>${ICO.back}</button><h1>So'rov qoldirish</h1></div>
    <form class="form pad" id="rf">
      <label class="field">Kategoriya<select name="category" required><option value="">Tanlang</option>${S.meta.categories.map((c) => `<option value="${c.slug}">${c.icon} ${esc(c.name)}</option>`).join("")}</select></label>
      <label class="field">Nima qidiryapsiz?<textarea name="text" maxlength="300" required placeholder="Masalan: kuniga 15 litrdan ko'p sut beradigan sigir"></textarea></label>
      <label class="field">Hudud<select name="region"><option value="">Butun O'zbekiston</option>${S.meta.regions.map((r) => `<option ${r === S.user.region ? "selected" : ""}>${esc(r)}</option>`).join("")}</select></label>
      <label class="field">Byudjet, so'm <small>(ixtiyoriy)</small><input class="input" name="budget" inputmode="numeric" placeholder="20 000 000"></label>
      <div class="err" id="err"></div>
      <button class="btn btn--y btn--block">Joylash</button>
    </form>`;
  bindBack("#/requests");
  const b = $("#rf").budget; b.oninput = () => { const v = b.value.replace(/\D/g, ""); b.value = v ? num(+v) : ""; };
  $("#rf").onsubmit = async (e) => {
    e.preventDefault(); const f = e.target;
    try { await api("/requests", { method: "POST", body: { category: f.category.value, text: f.text.value, region: f.region.value, budget: f.budget.value.replace(/\D/g, "") || null } }); toast("So'rovingiz joylandi", "ok"); location.replace("#/requests"); }
    catch (err) { $("#err").textContent = err.message; }
  };
}

// ================= XABARLAR =================
async function chats() {
  view().innerHTML = `<div class="topbar"><h1>Xabarlar</h1></div><div class="list" style="padding-top:14px" id="cl">${Lamb.html("Xabarlar yuklanmoqda...")}</div>`;
  const render = async () => {
    const r = await api("/conversations");
    $("#cl") && ($("#cl").innerHTML = r.items.map((c) => `<a class="item" href="#/chat/${c.listing_id}/${c.other.id}">
      <div class="item__img">${c.listing_image ? `<img src="${esc(c.listing_image)}" alt="">` : "💬"}</div>
      <div class="item__body"><b>${esc(c.other.name)}</b><p class="small" style="color:var(--green-3)">${esc(c.listing_title)}</p><p>${c.last_mine ? "Siz: " : ""}${esc(c.last_text)}</p></div>
      ${c.unread ? `<span class="badge">${c.unread}</span>` : `<span class="muted small">${timeAgo(c.last_at)}</span>`}</a>`).join("")
      || `<div class="empty"><b>💬</b>Hali xabarlar yo'q.<br>E'lon sahifasidan sotuvchiga yozing.</div>`);
  };
  try { await render(); } catch (err) { $("#cl").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
  const t = setInterval(() => render().catch(() => {}), 8000);
  cleanup.push(() => clearInterval(t));
}
async function chat(listingId, otherId) {
  view().innerHTML = `<div class="chat">
    <div class="topbar"><button class="iconbtn" data-back>${ICO.back}</button>
      <div style="flex:1;min-width:0"><h1 id="who">...</h1><a class="small" style="opacity:.8" id="about" href="#/listing/${listingId}"></a></div>
      <button class="iconbtn" id="chatMenu" aria-label="Shikoyat yoki bloklash">${ICO.flag}</button></div>
    <div class="chat__msgs" id="msgs"></div>
    <div class="chat__blocked" id="blk" hidden></div>
    <form class="chat__form" id="mf"><input name="text" placeholder="Xabar yozing..." autocomplete="off" maxlength="1000"><button aria-label="Yuborish">${ICO.send}</button></form></div>`;
  bindBack("#/chats");
  let lastId = 0, stop = false, blocked = { by_me: false, by_them: false };
  const box = $("#msgs");
  // bloklangan bo'lsa — yozish maydoni o'rniga izoh
  const showBlocked = () => {
    const b = $("#blk"), f = $("#mf");
    if (!b || !f) return;
    const on = blocked.by_me || blocked.by_them;
    b.hidden = !on; f.hidden = on;
    b.innerHTML = blocked.by_me
      ? `Siz bu foydalanuvchini blokladingiz. <button class="linkbtn" id="unblk">Blokdan chiqarish</button>`
      : "Bu foydalanuvchiga xabar yuborib bo'lmaydi.";
    $("#unblk") && ($("#unblk").onclick = () => setBlock(false));
  };
  const setBlock = async (on) => {
    try {
      const r = await api(`/users/${otherId}/block`, { method: "POST", body: { blocked: on } });
      blocked = r.blocked; showBlocked(); closeSheet();
      toast(on ? "Foydalanuvchi bloklandi" : "Blokdan chiqarildi", "ok");
    } catch (err) { toast(err.message, "err"); }
  };
  $("#chatMenu").onclick = () => {
    const sb = openSheet(`<h3>${esc($("#who").textContent)}</h3><div class="form">
      <button class="btn btn--w btn--block" id="repU">🚩 Shikoyat qilish</button>
      <button class="btn btn--w btn--block" id="blkU">${blocked.by_me ? "Blokdan chiqarish" : "⛔ Bloklash"}</button>
      <button class="btn btn--block" data-close-sheet>Bekor qilish</button></div>`);
    $("#blkU", sb).onclick = () => setBlock(!blocked.by_me);
    $("#repU", sb).onclick = () => {
      const rs = openSheet(`<h3>Shikoyat sababi</h3><div class="form">
        ${["Haqorat yoki tahdid", "Firibgarlik", "Spam yoki reklama", "Taqiqlangan kontent"].map((r) => `<button class="btn btn--w btn--block" data-r="${r}">${r}</button>`).join("")}
        <label class="chk"><input type="checkbox" id="alsoBlock" checked> Shu foydalanuvchini bloklash</label>
        <button class="btn btn--block" data-close-sheet>Bekor qilish</button></div>`);
      rs.onclick = async (e) => {
        const b = e.target.closest("[data-r]"); if (!b) return;
        try {
          await api(`/users/${otherId}/report`, { method: "POST", body: { listing_id: +listingId, reason: b.dataset.r } });
          if ($("#alsoBlock", rs).checked && !blocked.by_me) await setBlock(true);
          closeSheet(); toast("Shikoyat yuborildi. Moderator ko'rib chiqadi", "ok");
        } catch (err) { toast(err.message, "err"); }
      };
    };
  };
  const add = (items) => {
    if (!items.length) return;
    if (box.querySelector(".empty")) box.innerHTML = "";
    box.insertAdjacentHTML("beforeend", items.map((m) => `<div class="msg ${m.mine ? "mine" : ""}">${esc(m.text)}<small>${hhmm(m.created_at)}</small></div>`).join(""));
    lastId = items[items.length - 1].id; box.scrollTop = box.scrollHeight;
  };
  const poll = async (first) => {
    try {
      const r = await api(`/messages?listing_id=${listingId}&with=${otherId}&after=${lastId}`);
      if (stop) return;
      if (first) {
        $("#who").textContent = r.other?.name || "Foydalanuvchi"; $("#about").textContent = r.listing.title;
        if (!r.items.length) box.innerHTML = `<div class="empty small">Salom yozing — javob shu yerda ko'rinadi.</div>`;
      }
      if (r.blocked && (r.blocked.by_me !== blocked.by_me || r.blocked.by_them !== blocked.by_them)) { blocked = r.blocked; showBlocked(); }
      add(r.items);
    } catch (err) { if (first) box.innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
  };
  await poll(true);
  const t = setInterval(() => poll(false), 3000);
  cleanup.push(() => { stop = true; clearInterval(t); loadMe(); });
  $("#mf").onsubmit = async (e) => {
    e.preventDefault();
    const inp = e.target.text; const text = inp.value.trim(); if (!text) return;
    inp.value = "";
    try { await api("/messages", { method: "POST", body: { listing_id: +listingId, to: +otherId, text } }); await poll(false); }
    catch (err) { toast(err.message, "err"); inp.value = text; }
  };
}

// ================= ishga tushirish =================
window.BosimApp = {
  // Android "orqaga" tugmasi: true qaytarsa — ilova o'zi hal qildi
  onBack() {
    if (!$("#sheet").hidden) { closeSheet(); return true; }
    if (S.draft && location.hash === "#/new" && S.draft.step > 1) { S.draft.step--; renderWizard(); return true; }
    const p = (location.hash.slice(1) || "/").split("?")[0];
    if (p === "/" ) return false;
    if (["/requests", "/chats", "/profile"].includes(p)) { location.hash = "#/"; return true; }
    history.back(); return true;
  },
};

async function init() {
  view().innerHTML = `<div style="padding-top:30vh">${Lamb.html("Bosim Baraka ochilmoqda...")}</div>`;
  try { S.meta = await api("/meta"); Lamb.setSoundUrl(S.meta.sound); Lamb.baa(); }
  catch (err) {
    view().innerHTML = `<div class="guest" style="padding-top:90px"><div style="font-size:60px">📡</div><h2>Server bilan aloqa yo'q</h2>
      <p class="muted">${esc(err.message)}</p><button class="btn btn--y btn--block" onclick="location.reload()">Qayta urinish</button>
      ${native ? `<br><br><button class="btn btn--w btn--block" onclick="BosimNative.openSetup()">Server manzilini o'zgartirish</button>` : ""}</div>`;
    document.body.classList.add("no-tabbar");
    return;
  }
  await loadMe();
  localStorage.setItem("bb_from_app", "1");
  document.addEventListener("click", (e) => {
    const c = e.target.closest("[data-contact]");
    if (c) api(`/listings/${c.dataset.contact}/contact`, { method: "POST" }).catch(() => {});
  });
  if (S.meta.maintenance) document.body.insertAdjacentHTML("afterbegin", `<div class="maint">⚙️ Texnik ishlar olib borilmoqda</div>`);
  let vid = localStorage.getItem("bb_vid");
  if (!vid) { vid = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now()).replace(/[^a-zA-Z0-9-]/g, ""); localStorage.setItem("bb_vid", vid); }
  api("/t", { method: "POST", body: { vid, path: "/app/", platform: PLATFORM } }).catch(() => {});
  addEventListener("hashchange", router);
  router();
  setInterval(() => { if (S.user) loadMe(); }, 30000);
}
init();
})();
