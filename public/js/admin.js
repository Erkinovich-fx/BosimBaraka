/* ===================== Bosim Baraka — admin panel ===================== */
(() => {
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const price = (n) => (n == null ? "Kelishiladi" : `${num(n)} so'm`);
const date = (ts) => new Date(ts * 1000).toLocaleString("uz-UZ", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
const STATUS = { pending: "Moderatsiyada", active: "Faol", rejected: "Rad etilgan", sold: "Sotilgan", archived: "Arxivda" };

let token = localStorage.getItem("bc_token");
let view = { tab: "pending", q: "" };

function toast(t, type = "") {
  const d = document.createElement("div");
  d.className = `toast ${type}`; d.textContent = t;
  $("#toasts").append(d); setTimeout(() => d.remove(), 3000);
}

async function api(path, opts = {}) {
  const headers = {};
  headers["ngrok-skip-browser-warning"] = "1";
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch(`/api${path}`, { method: opts.method || "GET", headers, body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(data.error || "Xatolik"); e.status = r.status; throw e; }
  return data;
}

// ---- kirish
function loginView(msg = "") {
  $("#who").innerHTML = "";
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
      const r = await api("/auth/send-code", { method: "POST", body: { phone: "998" + e.target.phone.value.replace(/\D/g, "") } });
      phone = r.phone;
      $("#f2").hidden = false;
      $("#devHint").hidden = false;
      $("#devHint").innerHTML = r.dev_code ? `Sinov rejimi: kod <b>${esc(r.dev_code)}</b>`
        : (r.sms_sent ? "Kod SMS orqali yuborildi." : "Admin kodi xavfsizlik uchun ekranda chiqmaydi — server oynasida <b>[ADMIN KOD]</b> qatoriga qarang.");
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

// ---- asosiy
async function boot() {
  if (!token) return loginView();
  let me;
  try { me = await api("/me"); } catch { localStorage.removeItem("bc_token"); token = null; return loginView(); }
  if (!me.user.is_admin) return loginView(`${me.user.phone} — admin emas. Admin raqami bilan kiring.`);
  $("#who").innerHTML = `<span style="opacity:.8;font-size:14px">${esc(me.user.phone)}</span> <button class="btn btn--ghost-light btn--sm" id="out">Chiqish</button>`;
  $("#out").onclick = async () => { try { await api("/auth/logout", { method: "POST" }); } catch {} localStorage.removeItem("bc_token"); token = null; loginView(); };
  $("#app").innerHTML = `
    <div class="kpis" id="kpis"></div>
    <div class="atabs" id="tabs">
      ${["pending", "active", "rejected", "sold", "archived", "all"].map((t) => `<button class="chip" data-tab="${t}">${STATUS[t] || "Barchasi"}</button>`).join("")}
      <button class="chip" data-tab="reports">Shikoyatlar</button>
      <button class="chip" data-tab="users">Foydalanuvchilar</button>
      <input class="input" id="q" placeholder="Qidirish: sarlavha, telefon, ism" style="margin-left:auto;min-width:240px">
    </div>
    <div class="panel" id="panel"></div>`;
  $("#tabs").onclick = (e) => { const b = e.target.closest("[data-tab]"); if (b) { view.tab = b.dataset.tab; render(); } };
  let deb;
  $("#q").oninput = (e) => { clearTimeout(deb); deb = setTimeout(() => { view.q = e.target.value.trim(); render(); }, 300); };
  $("#panel").onclick = onPanelClick;
  render();
}

async function loadKpis() {
  const s = await api("/admin/stats");
  const L = s.listings;
  $("#kpis").innerHTML = [
    ["Moderatsiyada", L.pending || 0], ["Faol e'lonlar", L.active || 0], ["Rad etilgan", L.rejected || 0],
    ["Foydalanuvchilar", s.users], ["Shikoyatlar", s.reports], ["So'rovlar", s.requests], ["Xabarlar", s.messages],
  ].map(([k, v]) => `<div class="kpi"><b>${num(v)}</b><small>${k}</small></div>`).join("");
}

async function render() {
  document.querySelectorAll("#tabs .chip").forEach((c) => c.classList.toggle("on", c.dataset.tab === view.tab));
  loadKpis().catch(() => {});
  const p = $("#panel");
  p.innerHTML = `<div class="skeleton" style="height:200px"></div>`;
  try {
    if (view.tab === "reports") return renderReports(p);
    if (view.tab === "users") return renderUsers(p);
    const r = await api(`/admin/listings?status=${view.tab}&q=${encodeURIComponent(view.q)}`);
    p.innerHTML = r.items.length ? `<table>
      <tr><th></th><th>E'lon</th><th class="hide-m">Tavsif</th><th>Sotuvchi</th><th>Holat</th><th></th></tr>
      ${r.items.map((l) => `<tr>
        <td><div class="thumb bg-${l.category}">${l.images[0] ? `<img src="${esc(l.images[0])}" alt="">` : l.icon}</div></td>
        <td><b>${esc(l.title)}</b><br><span class="muted">${esc(l.category_name)} · ${price(l.price)}</span><br>
            <span class="muted" style="font-size:12px">${esc(l.region)}${l.district ? ", " + esc(l.district) : ""} · ${date(l.created_at)} · №${l.id}${l.images.length ? ` · 📷 ${l.images.length}` : ""}</span></td>
        <td class="desc-cell hide-m">${esc(l.description).slice(0, 220)}</td>
        <td>${esc(l.seller.name)} ${l.seller.verified ? "✓" : ""}<br><span class="muted">${esc(l.phone)}</span></td>
        <td><span class="tag tag--${l.status}">${STATUS[l.status]}</span>${l.reject_reason ? `<br><small class="muted">${esc(l.reject_reason)}</small>` : ""}</td>
        <td><div class="acts">
          ${l.status !== "active" ? `<button class="btn btn--accent btn--sm" data-st="${l.id}:active">Tasdiqlash</button>` : ""}
          ${l.status !== "rejected" ? `<button class="btn btn--outline btn--sm" data-st="${l.id}:rejected">Rad etish</button>` : ""}
          <a class="btn btn--outline btn--sm" href="/?listing=${l.id}" target="_blank">Ko'rish</a>
          <button class="btn btn--danger btn--sm" data-del="${l.id}">O'chirish</button>
        </div></td></tr>`).join("")}
      </table>` : `<div class="empty">Bu bo'limda e'lon yo'q</div>`;
  } catch (err) { p.innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}

async function renderReports(p) {
  const r = await api("/admin/reports");
  p.innerHTML = r.items.length ? `<table>
    <tr><th>E'lon</th><th>Sabab</th><th>Kim</th><th>Sana</th><th></th></tr>
    ${r.items.map((x) => `<tr>
      <td><a href="/?listing=${x.listing_id}" target="_blank"><b>${esc(x.title)}</b></a> <span class="muted">№${x.listing_id}</span></td>
      <td>${esc(x.reason)}</td><td>${esc(x.user_name)}<br><span class="muted">${esc(x.user_phone)}</span></td><td>${date(x.created_at)}</td>
      <td><div class="acts"><button class="btn btn--outline btn--sm" data-st="${x.listing_id}:rejected">E'lonni rad etish</button>
        <button class="btn btn--accent btn--sm" data-resolve="${x.id}">Hal qilindi</button></div></td></tr>`).join("")}
    </table>` : `<div class="empty">Ochiq shikoyatlar yo'q 🎉</div>`;
}

async function renderUsers(p) {
  const r = await api(`/admin/users?q=${encodeURIComponent(view.q)}`);
  p.innerHTML = `<table>
    <tr><th>Ism</th><th>Telefon</th><th class="hide-m">Hudud</th><th>E'lonlar</th><th class="hide-m">Ro'yxatdan</th><th></th></tr>
    ${r.items.map((u) => `<tr>
      <td><b>${esc(u.name || "—")}</b> ${u.verified ? `<span class="tag tag--ok">✓</span>` : ""} ${u.is_admin ? `<span class="tag tag--pending">admin</span>` : ""} ${u.blocked ? `<span class="tag tag--rejected">bloklangan</span>` : ""}</td>
      <td>${esc(u.phone)}</td><td class="hide-m">${esc(u.region || "—")}</td><td>${u.listings}</td><td class="hide-m">${date(u.created_at)}</td>
      <td><div class="acts">
        <button class="btn btn--outline btn--sm" data-verify="${u.id}:${u.verified ? 0 : 1}">${u.verified ? "Tasdiqni olish" : "Tasdiqlash"}</button>
        ${u.is_admin ? "" : `<button class="btn ${u.blocked ? "btn--outline" : "btn--danger"} btn--sm" data-block="${u.id}:${u.blocked ? 0 : 1}">${u.blocked ? "Blokdan chiqarish" : "Bloklash"}</button>`}
      </div></td></tr>`).join("")}
  </table>`;
}

async function onPanelClick(e) {
  const t = e.target;
  try {
    if (t.dataset.st) {
      const [id, st] = t.dataset.st.split(":");
      let reason = "";
      if (st === "rejected") { reason = prompt("Rad etish sababi (foydalanuvchiga ko'rinadi):", "Qoidalarga mos emas"); if (reason === null) return; }
      await api(`/admin/listings/${id}/status`, { method: "POST", body: { status: st, reason } });
      toast(st === "active" ? "Tasdiqlandi" : "Rad etildi", "ok"); render();
    } else if (t.dataset.del) {
      if (!confirm(`№${t.dataset.del} e'lonni butunlay o'chirasizmi? Buni qaytarib bo'lmaydi.`)) return;
      await api(`/listings/${t.dataset.del}`, { method: "DELETE" });
      toast("O'chirildi"); render();
    } else if (t.dataset.resolve) {
      await api(`/admin/reports/${t.dataset.resolve}/resolve`, { method: "POST" }); render();
    } else if (t.dataset.verify) {
      const [id, v] = t.dataset.verify.split(":");
      await api(`/admin/users/${id}`, { method: "POST", body: { verified: v === "1" } }); render();
    } else if (t.dataset.block) {
      const [id, v] = t.dataset.block.split(":");
      if (v === "1" && !confirm("Foydalanuvchini bloklaysizmi? Uning e'lonlari arxivlanadi.")) return;
      await api(`/admin/users/${id}`, { method: "POST", body: { blocked: v === "1" } }); render();
    }
  } catch (err) { toast(err.message, "err"); }
}

boot();
})();
