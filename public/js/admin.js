/* ===================== Bosim Baraka — admin panel ===================== */
(() => {
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (n) => String(n ?? 0).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const price = (n) => (n == null ? "Kelishiladi" : `${num(n)} so'm`);
const date = (ts) => (ts ? new Date(ts * 1000).toLocaleString("ru-RU", { day: "2-digit", month: "2-digit", year: "2-digit", hour: "2-digit", minute: "2-digit" }) : "—");
const STATUS = { unpaid: "To'lanmagan", pending: "Moderatsiyada", active: "Faol", rejected: "Rad etilgan", sold: "Sotilgan", archived: "Arxivda", expired: "Muddati tugagan" };
const OSTATUS = { new: "Kutilmoqda", paid: "To'langan", cancelled: "Bekor qilingan" };
const PROV = { payme: "Payme", click: "Click", dev: "Sinov", admin: "Qo'lda", "": "—" };

let token = localStorage.getItem("bc_token");
let me = null;
let view = { sec: "dash", st: "pending", q: "", days: 30, ost: "" };

function toast(t, type = "") {
  const d = document.createElement("div");
  d.className = `toast ${type}`; d.textContent = t;
  $("#toasts").append(d); setTimeout(() => d.remove(), 3000);
}

async function api(path, opts = {}) {
  const headers = { "ngrok-skip-browser-warning": "1" };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch(`/api${path}`, { method: opts.method || "GET", headers, body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(data.error || "Xatolik"); e.status = r.status; throw e; }
  return data;
}

// ---------------------------------------------------------------- kirish
function loginView(msg = "") {
  $("#who").innerHTML = "";
  $("#side").hidden = true;
  $("#app").innerHTML = `
    <div class="login-box">
      <h2>Admin kirish</h2>
      <p class="sub muted">${esc(msg || "Admin telefon raqami bilan kiring.")}</p>
      <form class="form" id="f1">
        <div class="phone-input"><span>+998</span><input class="input" name="phone" inputmode="tel" placeholder="90 000 00 00" required></div>
        <button class="btn btn--accent btn--block">Kod olish</button>
      </form>
      <form class="form" id="f2" hidden style="margin-top:14px">
        <p class="hint" id="devHint" hidden></p>
        <input class="input code-input" name="code" maxlength="6" inputmode="numeric" placeholder="••••••" required>
        <button class="btn btn--accent btn--block">Kirish</button>
      </form>
      <p class="err" id="err"></p>
    </div>`;
  let phone = "";
  $("#f1").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await api("/auth/send-code", { method: "POST", body: { phone: "998" + e.target.phone.value.replace(/\D/g, "").slice(-9) } });
      phone = r.phone;
      $("#f2").hidden = false; $("#devHint").hidden = false;
      $("#devHint").innerHTML = r.dev_code ? `Sinov rejimi: kod <b>${esc(r.dev_code)}</b>`
        : (r.sms_sent ? "Kod SMS orqali yuborildi." : "Admin kodi ekranda chiqmaydi — server oynasida <b>[ADMIN KOD]</b> qatoriga qarang.");
      $("#f2 input").focus();
    } catch (err) { $("#err").textContent = err.message; }
  };
  $("#f2").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await api("/auth/verify", { method: "POST", body: { phone, code: e.target.code.value } });
      token = r.token; localStorage.setItem("bc_token", token);
      boot();
    } catch (err) { $("#err").textContent = err.message; }
  };
}

// ---------------------------------------------------------------- asosiy
const SECTIONS = [
  ["dash", "📊", "Statistika"], ["mod", "🛡", "E'lonlar"], ["orders", "💳", "To'lovlar"],
  ["users", "👥", "Foydalanuvchilar"], ["reports", "🚩", "Shikoyatlar"], ["settings", "⚙️", "Sozlamalar"], ["audit", "📜", "Jurnal"],
];

async function boot() {
  if (!token) return loginView();
  try { me = (await api("/me")).user; } catch { localStorage.removeItem("bc_token"); token = null; return loginView(); }
  if (!me.is_admin) return loginView(`${me.phone} — admin emas. Admin raqami bilan kiring.`);
  $("#who").innerHTML = `<span class="who-role">${me.role === "admin" ? "Admin" : "Moderator"}</span> <span style="opacity:.8;font-size:14px">${esc(me.phone)}</span>
    <button class="btn btn--ghost-light btn--sm" id="out">Chiqish</button>`;
  $("#out").onclick = async () => { try { await api("/auth/logout", { method: "POST" }); } catch {} localStorage.removeItem("bc_token"); token = null; loginView(); };
  const side = $("#side");
  side.hidden = false;
  side.innerHTML = SECTIONS.filter(([k]) => me.role === "admin" || !["settings", "audit"].includes(k))
    .map(([k, i, t]) => `<button data-sec="${k}"><span>${i}</span>${t}<i class="badge" id="b-${k}" hidden></i></button>`).join("");
  side.onclick = (e) => { const b = e.target.closest("[data-sec]"); if (b) { view.sec = b.dataset.sec; view.q = ""; render(); } };
  $("#app").onclick = onClick;
  const h = location.hash.slice(1);
  if (SECTIONS.some(([k]) => k === h)) view.sec = h;
  render();
  setInterval(badges, 60000);
}

async function badges() {
  try {
    const d = await api("/admin/dashboard?days=7");
    const set = (k, n) => { const b = $(`#b-${k}`); if (b) { b.hidden = !n; b.textContent = n; } };
    set("mod", d.totals.listings.pending || 0);
    set("reports", d.totals.reports || 0);
  } catch {}
}

function render() {
  document.querySelectorAll("#side [data-sec]").forEach((b) => b.classList.toggle("on", b.dataset.sec === view.sec));
  history.replaceState(null, "", "#" + view.sec);
  const app = $("#app");
  app.innerHTML = `<div class="skeleton" style="height:260px;margin-top:24px"></div>`;
  const fn = { dash: renderDash, mod: renderMod, orders: renderOrders, users: renderUsers, reports: renderReports, settings: renderSettings, audit: renderAudit }[view.sec];
  fn(app).catch((err) => { app.innerHTML = `<div class="empty">${esc(err.message)}</div>`; });
  badges();
}

// ---------------------------------------------------------------- grafiklar (kutubxonasiz SVG)
function chart(values, labels, { color = "#15452B", fmt = num, type = "bar", h = 180 } = {}) {
  const W = 640, H = h, pad = { l: 44, r: 8, t: 12, b: 24 };
  const max = Math.max(1, ...values);
  const nice = (() => { const p = Math.pow(10, Math.floor(Math.log10(max))); return Math.ceil(max / p) * p; })();
  const iw = W - pad.l - pad.r, ih = H - pad.t - pad.b, n = values.length;
  const x = (i) => pad.l + (n === 1 ? iw / 2 : (i * iw) / (n - 1));
  const y = (v) => pad.t + ih - (v / nice) * ih;
  const grid = [0, 0.5, 1].map((f) => `<line x1="${pad.l}" x2="${W - pad.r}" y1="${y(nice * f)}" y2="${y(nice * f)}" stroke="#E7E3D4"/>
    <text x="${pad.l - 6}" y="${y(nice * f) + 4}" text-anchor="end" font-size="11" fill="#8A8F80">${short(nice * f)}</text>`).join("");
  const step = Math.max(1, Math.ceil(n / 8));
  const xl = labels.map((l, i) => (i % step === 0 || i === n - 1) ? `<text x="${x(i)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="#8A8F80">${l.slice(5).replace("-", ".")}</text>` : "").join("");
  let body;
  if (type === "line") {
    const pts = values.map((v, i) => `${x(i)},${y(v)}`).join(" ");
    body = `<polygon points="${x(0)},${y(0)} ${pts} ${x(n - 1)},${y(0)}" fill="${color}" opacity=".08"/>
      <polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2.5" stroke-linejoin="round"/>`;
  } else {
    const bw = Math.max(2, (iw / n) * 0.62);
    body = values.map((v, i) => `<rect x="${x(i) - bw / 2}" y="${y(v)}" width="${bw}" height="${Math.max(0, y(0) - y(v))}" rx="2" fill="${color}"><title>${labels[i]}: ${fmt(v)}</title></rect>`).join("");
  }
  return `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img">${grid}${body}${xl}</svg>`;
}
const short = (v) => v >= 1e6 ? (v / 1e6).toFixed(v % 1e6 ? 1 : 0) + "M" : v >= 1e3 ? (v / 1e3).toFixed(v % 1e3 ? 1 : 0) + "k" : String(Math.round(v));
const sum = (a) => a.reduce((s, v) => s + v, 0);

// ---------------------------------------------------------------- statistika
async function renderDash(app) {
  const d = await api(`/admin/dashboard?days=${view.days}`);
  const T = d.totals, S = d.series, L = T.listings || {};
  const kpi = (v, k, sub = "") => `<div class="kpi"><b>${v}</b><small>${k}</small>${sub ? `<em>${sub}</em>` : ""}</div>`;
  const cfg = d.config;
  const warn = [];
  if (cfg.dev) warn.push("Sinov rejimi yoqilgan (BOSIM_DEV=1): SMS kod ekranda ko'rinadi. Ishga tushirishdan oldin o'chiring.");
  if (!cfg.payments.filter((p) => p !== "dev").length) warn.push("Payme/Click ulanmagan — foydalanuvchilar to'lov qila olmaydi.");
  if (!cfg.sms && !cfg.telegram_login) warn.push("SMS (eskiz.uz) ham, Telegram kirish ham sozlanmagan.");
  if (!cfg.admin_alerts) warn.push("Admin Telegram xabarnomalari sozlanmagan (TG_ADMIN_CHAT_ID).");
  app.innerHTML = `
    <div class="sec-head"><h1>Statistika</h1>
      <div class="seg">${[7, 30, 90].map((n) => `<button data-days="${n}" class="${view.days === n ? "on" : ""}">${n} kun</button>`).join("")}</div></div>
    ${warn.length ? `<div class="warnbox">${warn.map((w) => `<div>⚠️ ${esc(w)}</div>`).join("")}</div>` : ""}
    <div class="kpis">
      ${kpi(num(T.dau), "Bugungi tashrifchilar", `MAU: ${num(T.mau)}`)}
      ${kpi(num(T.users), "Foydalanuvchilar", `bugun +${T.users_today}`)}
      ${kpi(num(T.revenue_month) + " so'm", "Daromad (30 kun)", `jami ${num(T.revenue_total)}`)}
      ${kpi(num(T.revenue_today) + " so'm", "Bugungi daromad", `${num(T.orders_paid)} ta to'lov`)}
      ${kpi(num(L.active || 0), "Faol e'lonlar", `${num(L.pending || 0)} moderatsiyada`)}
      ${kpi(num(L.unpaid || 0), "To'lanmagan e'lonlar", `${num(T.orders_unpaid)} ochiq buyurtma`)}
      ${kpi(num(T.reports), "Ochiq shikoyatlar")}
      ${kpi(num(T.sms_today), "SMS (24 soat)")}
    </div>
    <div class="grid2">
      <div class="card"><h3>Tashrifchilar <small>${num(sum(S.visitors))} · ko'rishlar ${num(sum(S.views))}</small></h3>${chart(S.visitors, d.days, { type: "line" })}</div>
      <div class="card"><h3>Daromad <small>${num(sum(S.revenue))} so'm</small></h3>${chart(S.revenue, d.days, { color: "#E0A800", fmt: (v) => num(v) + " so'm" })}</div>
      <div class="card"><h3>Yangi foydalanuvchilar <small>${num(sum(S.signups))}</small></h3>${chart(S.signups, d.days, { color: "#2C6E4A" })}</div>
      <div class="card"><h3>Yangi e'lonlar <small>${num(sum(S.listings))} · qo'ng'iroqlar ${num(sum(S.contacts))}</small></h3>${chart(S.listings, d.days, { color: "#1E5A39" })}</div>
    </div>
    <div class="grid3">
      <div class="card"><h3>Kategoriyalar (faol)</h3>${bars(d.top_categories.map((c) => [c.icon + " " + c.name, c.n]))}</div>
      <div class="card"><h3>Hududlar (faol)</h3>${bars(d.top_regions.map((r) => [r.region, r.n]))}</div>
      <div class="card"><h3>Platformalar <small>${view.days} kun</small></h3>${bars(d.platforms.map((p) => [({ web: "Sayt", app: "Mobil sayt", android: "Android", ios: "iOS" }[p.platform] || p.platform || "—"), p.n]))}
        <h3 style="margin-top:18px">Ulanishlar</h3>
        <ul class="cfg">
          <li class="${cfg.payments.includes("payme") ? "ok" : ""}">Payme</li><li class="${cfg.payments.includes("click") ? "ok" : ""}">Click</li>
          <li class="${cfg.sms ? "ok" : ""}">SMS (eskiz.uz)</li><li class="${cfg.telegram_login ? "ok" : ""}">Telegram orqali kirish</li>
          <li class="${cfg.admin_alerts ? "ok" : ""}">Admin xabarnomalari</li><li class="${cfg.site_url ? "ok" : ""}">Domen: ${esc(cfg.site_url || "sozlanmagan")}</li>
        </ul></div>
    </div>`;
}
function bars(rows) {
  if (!rows.length) return `<p class="muted">Ma'lumot yo'q</p>`;
  const max = Math.max(1, ...rows.map((r) => r[1]));
  return `<div class="hbars">${rows.map(([k, v]) => `<div><span>${esc(k)}</span><i style="width:${(v / max) * 100}%"></i><b>${num(v)}</b></div>`).join("")}</div>`;
}

// ---------------------------------------------------------------- e'lonlar (moderatsiya)
async function renderMod(app) {
  const r = await api(`/admin/listings?status=${view.st}&q=${encodeURIComponent(view.q)}`);
  app.innerHTML = `
    <div class="sec-head"><h1>E'lonlar</h1>${search("Sarlavha, telefon, ism")}</div>
    <div class="atabs">${["pending", "active", "unpaid", "rejected", "expired", "sold", "archived", "all"].map((t) =>
      `<button class="chip ${view.st === t ? "on" : ""}" data-st-tab="${t}">${STATUS[t] || "Barchasi"}</button>`).join("")}</div>
    <div class="panel">${r.items.length ? `<table>
      <tr><th></th><th>E'lon</th><th class="hide-m">Tavsif</th><th>Sotuvchi</th><th>Holat</th><th></th></tr>
      ${r.items.map((l) => `<tr>
        <td><div class="thumb bg-${l.category}">${l.images[0] ? `<img src="${esc(l.images[0])}" alt="" loading="lazy">` : l.icon}</div></td>
        <td><b>${esc(l.title)}</b><br><span class="muted">${esc(l.category_name)} · ${price(l.price)}</span><br>
            <span class="muted" style="font-size:12px">${esc(l.region)}${l.district ? ", " + esc(l.district) : ""} · ${date(l.created_at)} · №${l.id}${l.images.length ? ` · 📷 ${l.images.length}` : ""} · 👁 ${l.views}</span></td>
        <td class="desc-cell hide-m">${esc(l.description).slice(0, 220)}</td>
        <td>${esc(l.seller.name)} ${l.seller.verified ? "✓" : ""}<br><span class="muted">${esc(l.phone)}</span></td>
        <td><span class="tag tag--${l.status}">${STATUS[l.status]}</span>${l.reject_reason ? `<br><small class="muted">${esc(l.reject_reason)}</small>` : ""}
            ${l.expires_at ? `<br><small class="muted">muddat: ${date(l.expires_at)}</small>` : ""}</td>
        <td><div class="acts">
          ${!["active", "unpaid"].includes(l.status) ? `<button class="btn btn--accent btn--sm" data-st="${l.id}:active">Tasdiqlash</button>` : ""}
          ${!["rejected", "unpaid"].includes(l.status) ? `<button class="btn btn--outline btn--sm" data-st="${l.id}:rejected">Rad etish</button>` : ""}
          <a class="btn btn--outline btn--sm" href="/e/${l.id}" target="_blank">Ko'rish</a>
          <button class="btn btn--danger btn--sm" data-del="${l.id}">O'chirish</button>
        </div></td></tr>`).join("")}
      </table>` : `<div class="empty">Bu bo'limda e'lon yo'q</div>`}</div>`;
  bindSearch();
}

// ---------------------------------------------------------------- to'lovlar
async function renderOrders(app) {
  const r = await api(`/admin/orders?status=${view.ost}`);
  const paid = r.items.filter((o) => o.status === "paid" && !["dev", "admin"].includes(o.provider));
  app.innerHTML = `
    <div class="sec-head"><h1>To'lovlar</h1><div class="muted">Ko'rsatilgan to'lovlar: <b>${num(sum(paid.map((o) => o.amount)))} so'm</b></div></div>
    <div class="atabs">${[["", "Barchasi"], ["paid", "To'langan"], ["new", "Kutilmoqda"], ["cancelled", "Bekor qilingan"]].map(([k, t]) =>
      `<button class="chip ${view.ost === k ? "on" : ""}" data-ost="${k}">${t}</button>`).join("")}
      <a class="btn btn--outline btn--sm" style="margin-left:auto" id="csv" href="#">CSV yuklab olish</a></div>
    <div class="panel">${r.items.length ? `<table>
      <tr><th>№</th><th>Foydalanuvchi</th><th>E'lon</th><th>Summa</th><th>Tizim</th><th>Holat</th><th>Sana</th><th></th></tr>
      ${r.items.map((o) => `<tr>
        <td>${o.id}</td><td>${esc(o.user_name || "—")}<br><span class="muted">${esc(o.user_phone || "")}</span></td>
        <td>${o.listing_id ? `<a href="/e/${o.listing_id}" target="_blank">${esc(o.listing_title || "№" + o.listing_id)}</a>` : "—"}<br><span class="muted">${o.kind === "renew" ? "uzaytirish" : "joylash"}</span></td>
        <td><b>${num(o.amount)}</b> so'm</td><td>${PROV[o.provider] || esc(o.provider)}</td>
        <td><span class="tag tag--${o.status === "paid" ? "active" : o.status === "new" ? "pending" : "rejected"}">${OSTATUS[o.status]}</span></td>
        <td>${date(o.paid_at || o.created_at)}</td>
        <td>${o.status === "new" && me.role === "admin" ? `<button class="btn btn--outline btn--sm" data-markpaid="${o.id}">Qo'lda tasdiqlash</button>` : ""}</td></tr>`).join("")}
      </table>` : `<div class="empty">To'lovlar yo'q</div>`}</div>`;
  $("#csv").onclick = (e) => {
    e.preventDefault();
    const rows = [["id", "user", "phone", "listing_id", "kind", "amount", "provider", "status", "created", "paid"]]
      .concat(r.items.map((o) => [o.id, o.user_name, o.user_phone, o.listing_id, o.kind, o.amount, o.provider, o.status, date(o.created_at), date(o.paid_at)]));
    const csv = rows.map((row) => row.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(";")).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv" }));
    a.download = `bosim-tolovlar-${new Date().toISOString().slice(0, 10)}.csv`; a.click();
  };
}

// ---------------------------------------------------------------- foydalanuvchilar
async function renderUsers(app) {
  const r = await api(`/admin/users?q=${encodeURIComponent(view.q)}`);
  app.innerHTML = `
    <div class="sec-head"><h1>Foydalanuvchilar</h1>${search("Telefon yoki ism")}</div>
    <div class="panel"><table>
    <tr><th>Ism</th><th>Telefon</th><th class="hide-m">Hudud</th><th>E'lonlar</th><th class="hide-m">Ro'yxatdan</th><th></th></tr>
    ${r.items.map((u) => `<tr>
      <td><b>${esc(u.name || "—")}</b> ${u.verified ? `<span class="tag tag--ok">✓</span>` : ""} ${u.role ? `<span class="tag tag--pending">${u.role}</span>` : ""} ${u.blocked ? `<span class="tag tag--rejected">bloklangan</span>` : ""}</td>
      <td>${esc(u.phone)}</td><td class="hide-m">${esc(u.region || "—")}</td><td>${u.listings}</td><td class="hide-m">${date(u.created_at)}</td>
      <td><div class="acts">
        <button class="btn btn--outline btn--sm" data-verify="${u.id}:${u.verified ? 0 : 1}">${u.verified ? "Tasdiqni olish" : "Tasdiqlash"}</button>
        ${u.id === me.id ? "" : `<button class="btn ${u.blocked ? "btn--outline" : "btn--danger"} btn--sm" data-block="${u.id}:${u.blocked ? 0 : 1}">${u.blocked ? "Blokdan chiqarish" : "Bloklash"}</button>`}
        ${me.role === "admin" && u.id !== me.id ? `<select class="input input--sm" data-role="${u.id}">
          ${[["", "Oddiy"], ["moderator", "Moderator"], ["admin", "Admin"]].map(([k, t]) => `<option value="${k}" ${u.role === k ? "selected" : ""}>${t}</option>`).join("")}</select>` : ""}
      </div></td></tr>`).join("")}
  </table></div>`;
  bindSearch();
  app.querySelectorAll("[data-role]").forEach((s) => s.onchange = async () => {
    try { await api(`/admin/users/${s.dataset.role}`, { method: "POST", body: { role: s.value } }); toast("Rol o'zgartirildi", "ok"); }
    catch (err) { toast(err.message, "err"); render(); }
  });
}

// ---------------------------------------------------------------- shikoyatlar
async function renderReports(app) {
  const r = await api("/admin/reports");
  app.innerHTML = `<div class="sec-head"><h1>Shikoyatlar</h1></div><div class="panel">${r.items.length ? `<table>
    <tr><th>Nima ustidan</th><th>Sabab</th><th>Kim yubordi</th><th>Sana</th><th></th></tr>
    ${r.items.map((x) => `<tr>
      <td>${x.reported_user_id
        ? `<span class="tag tag--pending">Chat</span> <b>${esc(x.reported_name || "—")}</b> <span class="muted">${esc(x.reported_phone || "")}</span>
           ${x.reported_blocked ? `<span class="tag tag--rejected">bloklangan</span>` : ""}<br><span class="muted">E'lon: <a href="/e/${x.listing_id}" target="_blank">${esc(x.title)}</a></span>`
        : `<a href="/e/${x.listing_id}" target="_blank"><b>${esc(x.title)}</b></a> <span class="muted">№${x.listing_id}</span>`}</td>
      <td>${esc(x.reason)}</td><td>${esc(x.user_name)}<br><span class="muted">${esc(x.user_phone)}</span></td><td>${date(x.created_at)}</td>
      <td><div class="acts">${x.reported_user_id
        ? (x.reported_blocked ? "" : `<button class="btn btn--danger btn--sm" data-block="${x.reported_user_id}:1">Foydalanuvchini bloklash</button>`)
        : `<button class="btn btn--outline btn--sm" data-st="${x.listing_id}:rejected">E'lonni rad etish</button>`}
        <button class="btn btn--accent btn--sm" data-resolve="${x.id}">Hal qilindi</button></div></td></tr>`).join("")}
    </table>` : `<div class="empty">Ochiq shikoyatlar yo'q 🎉</div>`}</div>`;
}

// ---------------------------------------------------------------- sozlamalar
async function renderSettings(app) {
  const [{ settings: s }, meta] = await Promise.all([api("/admin/settings"), api("/meta")]);
  app.innerHTML = `
    <div class="sec-head"><h1>Sozlamalar</h1></div>
    <form class="card settings" id="sf">
      <h3>E'lon joylash narxi</h3>
      <label class="sw"><input type="checkbox" name="paid_listings" ${s.paid_listings === "1" ? "checked" : ""}> E'lon joylash pullik</label>
      <div class="fgrid">
        <label>Bepul e'lonlar soni (har bir foydalanuvchiga)<input class="input" name="free_listings" type="number" min="0" value="${esc(s.free_listings)}"></label>
        <label>E'lon muddati (kun)<input class="input" name="listing_days" type="number" min="1" value="${esc(s.listing_days)}"></label>
      </div>
      <div class="fgrid">${meta.categories.map((c) => `<label>${c.icon} ${esc(c.name)}, so'm<input class="input" name="price_${c.slug}" type="number" min="0" step="500" value="${esc(s["price_" + c.slug])}"></label>`).join("")}</div>
      <h3 style="margin-top:20px">Texnik</h3>
      <label class="sw"><input type="checkbox" name="maintenance" ${s.maintenance === "1" ? "checked" : ""}> Texnik ishlar rejimi (saytda ogohlantirish chiqadi)</label>
      <div style="margin-top:18px"><button class="btn btn--accent">Saqlash</button></div>
      <p class="muted" style="margin-top:12px;font-size:13px">To'lov tizimlari, SMS va Telegram kalitlari serverdagi <code>.env</code> faylida saqlanadi (xavfsizlik uchun paneldan o'zgartirilmaydi).</p>
    </form>`;
  $("#sf").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target, out = {};
    for (const el of f.elements) if (el.name) out[el.name] = el.type === "checkbox" ? (el.checked ? "1" : "0") : el.value;
    try { await api("/admin/settings", { method: "POST", body: { settings: out } }); toast("Saqlandi", "ok"); }
    catch (err) { toast(err.message, "err"); }
  };
}

// ---------------------------------------------------------------- jurnal
async function renderAudit(app) {
  const r = await api("/admin/audit");
  app.innerHTML = `<div class="sec-head"><h1>Admin jurnali</h1></div><div class="panel">${r.items.length ? `<table>
    <tr><th>Sana</th><th>Kim</th><th>Amal</th><th>Obyekt</th><th>Tafsilot</th></tr>
    ${r.items.map((a) => `<tr><td>${date(a.created_at)}</td><td>${esc(a.admin_name || a.admin_phone || "—")}</td><td>${esc(a.action)}</td>
      <td>${esc(a.target)}</td><td class="desc-cell">${esc(a.details)}</td></tr>`).join("")}</table>` : `<div class="empty">Jurnal bo'sh</div>`}</div>`;
}

// ---------------------------------------------------------------- umumiy
function search(ph) {
  return `<input class="input" id="q" placeholder="Qidirish: ${ph}" value="${esc(view.q)}" style="min-width:240px">`;
}
function bindSearch() {
  const q = $("#q"); if (!q) return;
  let deb;
  q.oninput = () => { clearTimeout(deb); deb = setTimeout(() => { view.q = q.value.trim(); render(); setTimeout(() => { const n = $("#q"); n && (n.focus(), n.setSelectionRange(n.value.length, n.value.length)); }, 50); }, 400); };
}

async function onClick(e) {
  const t = e.target.closest("button, a") || e.target;
  const d = t.dataset || {};
  try {
    if (d.days) { view.days = +d.days; return render(); }
    if (d.stTab) { view.st = d.stTab; return render(); }
    if (d.ost !== undefined) { view.ost = d.ost; return render(); }
    if (d.st) {
      const [id, st] = d.st.split(":");
      let reason = "";
      if (st === "rejected") { reason = prompt("Rad etish sababi (foydalanuvchiga ko'rinadi):", "Qoidalarga mos emas"); if (reason === null) return; }
      await api(`/admin/listings/${id}/status`, { method: "POST", body: { status: st, reason } });
      toast(st === "active" ? "Tasdiqlandi" : "Rad etildi", "ok"); render();
    } else if (d.del) {
      if (!confirm(`№${d.del} e'lonni butunlay o'chirasizmi? Buni qaytarib bo'lmaydi.`)) return;
      await api(`/listings/${d.del}`, { method: "DELETE" });
      toast("O'chirildi"); render();
    } else if (d.resolve) {
      await api(`/admin/reports/${d.resolve}/resolve`, { method: "POST" }); render();
    } else if (d.verify) {
      const [id, v] = d.verify.split(":");
      await api(`/admin/users/${id}`, { method: "POST", body: { verified: v === "1" } }); render();
    } else if (d.block) {
      const [id, v] = d.block.split(":");
      if (v === "1" && !confirm("Foydalanuvchini bloklaysizmi? Uning e'lonlari arxivlanadi.")) return;
      await api(`/admin/users/${id}`, { method: "POST", body: { blocked: v === "1" } }); render();
    } else if (d.markpaid) {
      if (!confirm(`№${d.markpaid} buyurtmani naqd/bank orqali to'langan deb tasdiqlaysizmi?`)) return;
      await api(`/admin/orders/${d.markpaid}/mark-paid`, { method: "POST" }); toast("Tasdiqlandi", "ok"); render();
    }
  } catch (err) { toast(err.message, "err"); }
}

boot();
})();
