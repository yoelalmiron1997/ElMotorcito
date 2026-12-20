// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados.
// Panel de administración: roles de los usuarios y cobertura de la marca de agua en
// cada maceta. Que alguien sea admin lo decide la base (RLS), no esta página.
import { mountAccount, openLogin } from "./auth-ui.js";
import { onAuth, listUsers, setRole, roleLabel } from "./auth.js";
import { t, onLang, fmtFecha } from "./i18n.js";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const state = { auth: null, users: [], cov: { rows: [], running: false, stop: false }, info: null };
window.__edenAdmin = state;
let worker = null, seq = 0;                 // (arriba: onAuth puede llamar ya a startEngine)
const pending = new Map();

mountAccount($("account"));
onAuth(async (a) => {
  state.auth = a;
  const ok = a.perms.admin;
  $("panel").hidden = !ok;
  $("denied").hidden = ok;
  if (!ok) {
    $("denied-msg").textContent = !a.configured
      ? t("admin.denied_unconf")
      : a.user ? t("admin.denied_not_admin") : t("admin.denied_default");
    if (a.configured && !a.user) openLogin(t("admin.login_why"));
    return;
  }
  loadUsers();
  startEngine();
});

// ------------------------------------------------------------------ pestañas
document.querySelector(".tabs").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-tab]");
  if (!b) return;
  for (const t of document.querySelectorAll("[data-tab]")) t.setAttribute("aria-selected", String(t === b));
  for (const p of document.querySelectorAll("[data-pane]")) p.hidden = p.dataset.pane !== b.dataset.tab;
});

// ------------------------------------------------------------------ usuarios
async function loadUsers() {
  try {
    state.users = await listUsers();
    renderUsers();
  } catch (e) {
    $("users-msg").textContent = t("admin.users_err_list", { msg: e.message });
  }
}

function renderUsers() {
  const opts = (r) => ["usuario", "pro", "admin"].map((k) =>
    `<option value="${k}" ${k === r ? "selected" : ""}>${esc(roleLabel(k))}</option>`).join("");
  $("users").innerHTML = state.users.map((u) => `
    <tr><td>${esc(u.email)}</td>
      <td><select data-id="${esc(u.id)}" data-testid="rol-${esc(u.email)}" ${u.id === state.auth.user.id ? `disabled title='${esc(t("admin.own_role_title"))}'` : ""}>${opts(u.rol)}</select></td>
      <td>${u.creado ? fmtFecha(u.creado) : ""}</td></tr>`).join("")
    || `<tr><td colspan="3" class="muted">${esc(t("admin.no_users"))}</td></tr>`;
  $("users-msg").textContent = t("admin.users_summary", { total: state.users.length, pro: state.users.filter((u) => u.rol === "pro").length });
}

onLang(() => {
  if (state.auth && state.auth.perms.admin && state.users.length) renderUsers();
  if (state.info && !state.cov.running && !state.cov.rows.length) {
    $("cov-status").textContent = t("admin.cov_ready", { n: state.info.designs.length });
  }
});

$("users").addEventListener("change", async (e) => {
  const sel = e.target.closest("select[data-id]");
  if (!sel) return;
  try {
    await setRole(sel.dataset.id, sel.value);
    const u = state.users.find((x) => x.id === sel.dataset.id);
    if (u) u.rol = sel.value;
    $("users-msg").textContent = t("admin.role_updated", { email: u ? u.email : "", rol: roleLabel(sel.value) });
  } catch (err) {
    $("users-msg").textContent = t("admin.role_err", { msg: err.message });
    renderUsers();
  }
});

// ------------------------------------------------------------------ cobertura
function call(type, payload = {}) {
  const id = ++seq;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, type, ...payload });
  });
}

async function startEngine() {
  if (worker) return;
  worker = new Worker("worker.js");
  worker.onmessage = (ev) => {
    const { id, ok, result, error } = ev.data;
    const p = pending.get(id);
    if (!p) return;
    pending.delete(id);
    ok ? p.resolve(result) : p.reject(new Error(error));
  };
  const boot = await call("init");
  state.info = boot.info;
  $("cov-sizes").innerHTML = boot.info.sizes.map((s) =>
    `<label class="check"><input type="checkbox" value="${s}" ${s === "S" ? "checked" : ""} data-testid="cov-t-${s}"> ${s}</label>`).join("");
  $("cov-designs").innerHTML += boot.info.designs.map((d) => `<option value="${d.code}">${esc(d.code)} · ${esc(d.name)}</option>`).join("");
  $("cov-run").disabled = false;
  $("cov-status").textContent = t("admin.cov_ready", { n: boot.info.designs.length });
  state.engineReady = true;
}

const mm = (v) => (v ? `${v} mm` : t("admin.cov_no_fit"));

async function runCoverage() {
  const text = $("cov-text").value;
  const chk = await call("brand", { text });
  if (chk.error) { $("cov-status").textContent = chk.error; return; }
  const sizes = [...document.querySelectorAll("#cov-sizes input:checked")].map((i) => i.value);
  const designs = $("cov-designs").value ? [$("cov-designs").value] : state.info.designs.map((d) => d.code);
  const jobs = designs.flatMap((d) => sizes.map((s) => [d, s]));
  if (!jobs.length) { $("cov-status").textContent = t("admin.cov_pick_size"); return; }
  const C = state.cov;
  C.rows = [];
  C.running = true;
  C.stop = false;
  C.text = chk.text;
  $("cov-rows").innerHTML = "";
  $("cov-run").disabled = true;
  $("cov-stop").disabled = false;
  $("cov-csv").disabled = true;
  $("cov-bar").max = jobs.length;
  for (const [i, [design, size]] of jobs.entries()) {
    if (C.stop) break;
    $("cov-bar").value = i;
    $("cov-status").textContent = t("admin.cov_testing", { design, size, i: i + 1, total: jobs.length });
    const t0 = performance.now();
    const row = { design, size };
    try {
      const r = await call("build", { opts: { design, size, mode: "screw_dish_sw", drain: "leaf", quality: "preview",
        brand: chk.text, check: true } });
      const s = r.summary;
      const pieces = s.brand ? s.brand.pieces : {};
      const plato = Object.keys(pieces).find((k) => k !== "MACETA");
      const mc = s.mesh_check || {};
      row.valid = s.valid;
      row.closed = Object.values(mc).length > 0 && Object.values(mc).every((m) => m.closed);
      row.maceta = pieces.MACETA || null;
      row.plato = plato ? pieces[plato] : null;
      row.warnings = s.warnings.length;
      row.detail = [...s.errors, ...s.warnings].join(" · ");
      row.ok = s.valid && row.closed && !!(row.maceta || row.plato);
    } catch (e) {
      row.valid = false; row.ok = false; row.detail = e.message;
    }
    row.seconds = +((performance.now() - t0) / 1000).toFixed(1);
    C.rows.push(row);
    $("cov-rows").insertAdjacentHTML("beforeend", `
      <tr class="${row.ok ? "ok" : "bad"}" title="${esc(row.detail)}"><td>${esc(design)}</td><td>${size}</td>
        <td>${row.ok ? t("admin.cov_ok") : t("admin.cov_check")}</td><td>${row.closed ? t("admin.cov_closed") : t("admin.cov_broken")}</td>
        <td>${mm(row.maceta)}</td><td>${mm(row.plato)}</td><td>${row.warnings ?? "-"}</td><td>${row.seconds}</td></tr>`);
  }
  const ok = C.rows.filter((r) => r.ok).length;
  $("cov-bar").value = C.rows.length;
  $("cov-status").textContent = t("admin.cov_done", { ok, total: C.rows.length, text: C.text, stopped: C.stop ? t("admin.cov_stopped") : "" });
  C.running = false;
  $("cov-run").disabled = false;
  $("cov-stop").disabled = true;
  $("cov-csv").disabled = !C.rows.length;
}

$("cov-run").addEventListener("click", () => runCoverage());
$("cov-stop").addEventListener("click", () => { state.cov.stop = true; });
$("cov-csv").addEventListener("click", () => {
  const head = "diseno,tamano,ok,valida,malla_cerrada,marca_maceta_mm,marca_plato_mm,avisos,segundos,detalle";
  const q = (v) => `"${String(v ?? "").replaceAll('"', '""')}"`;
  const lines = state.cov.rows.map((r) => [r.design, r.size, r.ok, r.valid, r.closed, r.maceta ?? "", r.plato ?? "",
    r.warnings ?? "", r.seconds, q(r.detail)].join(","));
  const blob = new Blob([[head, ...lines].join("\n")], { type: "text/csv" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob),
    download: `cobertura_marca_${state.cov.text.replace(/[^\p{L}\p{N}_-]+/gu, "_")}.csv` });
  document.body.appendChild(a);
  a.click();
  a.remove();
});
