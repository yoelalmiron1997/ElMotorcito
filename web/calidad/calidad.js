// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados.
// Tablero de calidad: lee data.json (generado en CI por tools/spec_matrix.py).
import { onAuth } from "../auth.js";
import { openLogin } from "../auth-ui.js";
import { t, onLang, applyI18n } from "../i18n.js";
import { montarShell } from "../shell.js";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const STATUS = {
  ok: ["✓", "qa.st_ok", "bg-success-soft border-success-soft text-success-text"],
  passed: ["✓", "qa.st_passed", "bg-success-soft border-success-soft text-success-text"],
  falla: ["✕", "qa.st_falla", "bg-error-soft border-error-soft text-error-text"],
  failed: ["✕", "qa.st_failed", "bg-error-soft border-error-soft text-error-text"],
  error: ["✕", "qa.st_error", "bg-error-soft border-error-soft text-error-text"],
  "sin-tests": ["!", "qa.st_sin_tests", "bg-warning-soft border-warning-soft text-warning-text"],
  skipped: ["↷", "qa.st_skipped", "bg-warning-soft border-warning-soft text-warning-text"],
  pendiente: ["◷", "qa.st_pendiente", "bg-info-soft border-info-soft text-info-text"],
  obsoleta: ["–", "qa.st_obsoleta", "bg-info-soft border-info-soft text-info-text"],
};
const badge = (s) => {
  const info = STATUS[s];
  const cls = info ? info[2] : "bg-info-soft border-info-soft text-info-text";
  const label = info ? `${info[0]} ${esc(t(info[1]))}` : esc(s);
  return `<span class="badge ${esc(s)} ${cls}">${label}</span>`;
};
const short = (nodeid) => nodeid.replace(/^tests\//, "").replace(/\[chromium\]$/, "");

let DATA = null;
let cargando = false;
let errorCarga = false;
let loginAbierto = false;

function syncBuscarShell(valor) {
  const sb = document.querySelector('[data-testid="buscar"]');
  if (sb && sb.value !== valor) sb.value = valor;
}

function kpis(d) {
  const tv = d.totales;
  const items = [
    [`${tv.cobertura_specs_pct}%`, t("qa.kpi_cov"), "k-cobertura"],
    [`${tv.cubiertas}/${tv.activas}`, t("qa.kpi_specs"), "k-specs"],
    [`${tv.passed}/${tv.tests}`, t("qa.kpi_tests"), "k-tests"],
    [tv.failed, t("qa.kpi_fail"), "k-fallas"],
    [tv.pendientes, t("qa.kpi_pend"), "k-pendientes"],
    [`${Math.round(tv.segundos)} s`, t("qa.kpi_dur"), "k-duracion"],
  ];
  $("kpis").innerHTML = items.map(([v, l, id]) => `
    <div class="kpi rounded-lg border border-border bg-panel p-4 grid gap-1">
      <div class="v text-2xl font-bold text-text" data-testid="${id}">${esc(v)}</div>
      <div class="l text-xs text-text-muted">${esc(l)}</div>
    </div>`).join("");
}

function header(d) {
  const r = d.run;
  const link = r.run_url ? ` · <a href="${esc(r.run_url)}">${esc(t("qa.view_run"))}</a>` : "";
  $("run").innerHTML = t("qa.version_line", {
    commit: esc(r.commit || "local"),
    branch: esc(r.rama || ""),
    date: esc(r.fecha),
    msg: r.mensaje ? " · " + esc(r.mensaje) : "",
    link,
  });
  const g = $("gate");
  g.className = "gate font-mono text-sm font-bold px-4 py-2 rounded-md border " + (r.gate
    ? "ok bg-success-soft border-success-soft text-success-text"
    : "bad bg-error-soft border-error-soft text-error-text");
  g.textContent = r.gate ? t("qa.gate_ok") : t("qa.gate_bad");
  const s = d.suites.map((x) => x.missing ? t("qa.no_data", { suite: x.suite }) : `${x.suite}: ${x.seconds} s`).join(" · ");
  $("suites").textContent = s;
  if (d.problemas.length) {
    $("problemas").hidden = false;
    $("probs").innerHTML = d.problemas.map((p) => `<li><b>${esc(p.tipo)}</b>: ${esc(p.detalle)}</li>`).join("");
  } else {
    $("problemas").hidden = true;
    $("probs").innerHTML = "";
  }
}

function matrix() {
  if (!DATA) return;
  const area = $("f-area").value, est = $("f-estado").value, q = $("f-q").value.trim().toLowerCase();
  const byId = Object.fromEntries(DATA.tests.map((tm) => [tm.nodeid, tm]));
  const rows = DATA.specs.filter((s) => (!area || s.area === area) && (!est || s.status === est) &&
    (!q || (s.id + " " + s.titulo + " " + s.tests.join(" ")).toLowerCase().includes(q)));
  $("rows").innerHTML = rows.map((s) => {
    const tests = s.tests.map((n) => byId[n]).filter(Boolean);
    const det = `<tr class="det" hidden data-for="${s.id}"><td colspan="6">
      <p><b>${esc(t("qa.criteria"))}</b> ${esc(s.criterio)}</p>
      <p class="text-text-muted">${esc(s.descripcion)} · <code>${esc(s.archivo)}</code></p>
      ${tests.length ? `<ul>${tests.map((tm) => `<li>${badge(tm.outcome)} <code>${esc(short(tm.nodeid))}</code> · ${tm.duration.toFixed(2)} s${tm.message ? `<pre class="msg">${esc(tm.message)}</pre>` : ""}</li>`).join("")}</ul>` : `<p><i>${esc(t("qa.no_tests_yet"))}</i></p>`}
    </td></tr>`;
    return `<tr class="spec" data-id="${s.id}" data-testid="spec-${s.id}" tabindex="0" aria-expanded="false">
      <td class="id">${s.id}</td><td>${esc(s.titulo)}</td><td>${esc(s.nivel)}</td><td>${esc(s.prioridad)}</td>
      <td>${badge(s.status)}</td><td class="num">${s.passed}/${s.tests.length}</td></tr>${det}`;
  }).join("") || `<tr><td colspan="6" class="text-text-muted">${esc(t("qa.no_specs_match"))}</td></tr>`;
}

function testsTable() {
  if (!DATA) return;
  const o = $("t-out").value;
  const rows = DATA.tests.filter((tm) => !o || tm.outcome === o || (o === "failed" && tm.outcome === "error"));
  $("trows").innerHTML = rows.map((tm) => `<tr><td><code>${esc(short(tm.nodeid))}</code>${tm.doc ? `<div class="text-text-muted text-xs">${esc(tm.doc)}</div>` : ""}</td>
    <td>${esc(tm.suite)}</td><td>${tm.specs.map((x) => `<a class="id" href="#matriz" data-goto="${x}">${x}</a>`).join(" ") || "—"}</td>
    <td>${badge(tm.outcome)}</td><td class="num">${tm.duration.toFixed(2)} s</td></tr>`).join("");
}

function releases(h) {
  const host = $("q-releases");
  const ultimas = (h || []).slice(-3).reverse();
  if (!ultimas.length) {
    host.hidden = true;
    host.innerHTML = "";
    return;
  }
  host.hidden = false;
  host.innerHTML = `
    <div class="text-xs font-semibold text-text-muted">${esc(t("qa.releases_title"))}</div>
    <div class="grid grid-cols-1 md:grid-cols-3 gap-2">
      ${ultimas.map((r, i) => {
        const commit = r.commit || String(i);
        const stCls = r.gate ? "bg-success-soft border-success-soft text-success-text" : "bg-error-soft border-error-soft text-error-text";
        const stTxt = r.gate ? t("qa.releases_ok") : t("qa.releases_fail");
        return `<div data-testid="q-release-${esc(commit)}" class="rounded-md border border-border bg-input px-3 py-2 flex items-center justify-between gap-2 text-xs">
          <div class="min-w-0 grid gap-0.5">
            <span class="font-mono font-semibold text-text truncate">${esc(r.commit || "local")}</span>
            <span class="font-mono text-text-muted tabular-nums">${esc((r.fecha || "").slice(0, 10))} · ${esc(t("qa.releases_tests", { passed: r.passed ?? 0, tests: r.tests ?? 0 }))}</span>
          </div>
          <span class="shrink-0 rounded-full border px-2 py-0.5 font-semibold ${stCls}">${esc(stTxt)}</span>
        </div>`;
      }).join("")}
    </div>`;
}

// ---------- historial: una sola serie (cobertura %), con tooltip por punto
function history(h) {
  const host = $("hist");
  if (!h.length) { host.innerHTML = `<p class="text-sm text-text-muted">${esc(t("qa.no_history"))}</p>`; return; }
  const W = host.clientWidth || 800, H = 190, L = 40, R = 12, T = 10, B = 26;
  const x = (i) => h.length === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (h.length - 1);
  const y = (v) => T + (1 - v / 100) * (H - T - B);
  const grid = [0, 50, 100].map((v) => `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/>`).join("");
  const ylab = [0, 50, 100].map((v) => `<text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}%</text>`).join("");
  const step = Math.max(1, Math.ceil(h.length / 6));
  const xlab = h.map((r, i) => (i % step === 0 || i === h.length - 1)
    ? `<text x="${x(i)}" y="${H - 6}" text-anchor="middle">${esc((r.fecha || "").slice(5, 10))}</text>` : "").join("");
  const path = h.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r.cobertura_specs_pct)}`).join("");
  const dots = h.map((r, i) => `<circle class="dot ${r.gate ? "" : "bad"}" r="4.5" cx="${x(i)}" cy="${y(r.cobertura_specs_pct)}"/>`).join("");
  const hw = h.length > 1 ? (W - L - R) / (h.length - 1) : W;
  const hits = h.map((r, i) => `<rect class="hit" data-i="${i}" x="${x(i) - hw / 2}" y="${T}" width="${hw}" height="${H - T - B}"/>`).join("");
  host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(t("qa.hist_aria"))}">
    <g class="grid">${grid}</g><g class="axis">${ylab}${xlab}</g>
    <line class="cross" id="cross" y1="${T}" y2="${H - B}" x1="-10" x2="-10"/>
    <path class="line" d="${path}"/>${dots}${hits}</svg>`;
  const tip = $("tip");
  host.querySelectorAll(".hit").forEach((el) => {
    el.addEventListener("mousemove", (ev) => {
      const r = h[+el.dataset.i];
      const cx = x(+el.dataset.i);
      host.querySelector("#cross").setAttribute("x1", cx);
      host.querySelector("#cross").setAttribute("x2", cx);
      tip.innerHTML = `<b>${esc(r.fecha)} · ${esc(r.commit || "")}</b>${esc(t("qa.tip_cov", { pct: r.cobertura_specs_pct }))}<br>${esc(t("qa.tip_tests", { passed: r.passed, tests: r.tests }))}${r.failed ? esc(t("qa.tip_failed", { n: r.failed })) : ""}<br>${esc(t("qa.tip_gate", { st: r.gate ? "✓ OK" : t("qa.gate_fail_short") }))}${r.mensaje ? `<br><span class="text-text-muted">${esc(r.mensaje)}</span>` : ""}`;
      tip.hidden = false;
      tip.style.left = Math.min(ev.clientX + 14, innerWidth - 280) + "px";
      tip.style.top = ev.clientY + 14 + "px";
    });
    el.addEventListener("mouseleave", () => { tip.hidden = true; host.querySelector("#cross").setAttribute("x1", -10); host.querySelector("#cross").setAttribute("x2", -10); });
  });
}

function renderTodo() {
  if (!DATA) return;
  header(DATA);
  kpis(DATA);
  matrix();
  testsTable();
  history(DATA.historial || []);
  releases(DATA.historial || []);
}

async function cargarData() {
  if (cargando || DATA) return;
  cargando = true;
  errorCarga = false;
  try {
    DATA = await (await fetch("data.json", { cache: "no-cache" })).json();
  } catch (e) {
    errorCarga = true;
    cargando = false;
    $("run").textContent = t("qa.no_json");
    return;
  }
  cargando = false;
  window.__calidad = DATA;
  const fArea = $("f-area");
  while (fArea.options.length > 1) fArea.remove(1);
  for (const a of DATA.areas) fArea.insertAdjacentHTML("beforeend", `<option>${esc(a.area)}</option>`);
  renderTodo();
  if (location.hash === "#matriz") $("matriz").scrollIntoView();
}

function init() {
  montarShell({
    paginaActiva: "calidad",
    placeholderBuscar: t("qa.search_ph"),
    onBuscar: (q) => {
      $("f-q").value = q;
      if (DATA) matrix();
    },
  });

  const buscarEl = document.querySelector('[data-testid="buscar"]');
  if (buscarEl) {
    buscarEl.dataset.i18nPlaceholder = "qa.search_ph";
    buscarEl.placeholder = t("qa.search_ph");
  }

  $("f-area").addEventListener("input", matrix);
  $("f-estado").addEventListener("input", matrix);
  $("f-q").addEventListener("input", () => {
    syncBuscarShell($("f-q").value);
    matrix();
  });
  $("t-out").addEventListener("change", testsTable);
  $("rows").addEventListener("click", (ev) => {
    const tr = ev.target.closest("tr.spec");
    if (!tr) return;
    const det = $("rows").querySelector(`tr.det[data-for="${tr.dataset.id}"]`);
    det.hidden = !det.hidden;
    tr.setAttribute("aria-expanded", String(!det.hidden));
  });
  $("rows").addEventListener("keydown", (ev) => { if (ev.key === "Enter") ev.target.click(); });
  $("trows").addEventListener("click", (ev) => {
    const a = ev.target.closest("[data-goto]");
    if (!a) return;
    $("f-q").value = a.dataset.goto;
    $("f-area").value = "";
    $("f-estado").value = "";
    syncBuscarShell($("f-q").value);
    matrix();
    const tr = $("rows").querySelector("tr.spec");
    if (tr) tr.click();
  });
  addEventListener("resize", () => { if (DATA) history(DATA.historial || []); });

  onLang(() => {
    for (const sel of ["#q-denegado", "#q-main", "footer"]) {
      const el = document.querySelector(sel);
      if (el) applyI18n(el);
    }
    if (buscarEl) buscarEl.placeholder = t("qa.search_ph");
    if (errorCarga) { $("run").textContent = t("qa.no_json"); return; }
    if (DATA) renderTodo();
  });

  onAuth((a) => {
    const ok = !a.configured || a.perms.admin;
    $("q-main").hidden = !ok;
    $("q-denegado").hidden = ok;
    if (!ok && !a.user && !loginAbierto) {
      loginAbierto = true;
      openLogin(t("qa.login_why"));
    }
    if (ok && !cargando && !DATA) cargarData();
  });
}

init();
