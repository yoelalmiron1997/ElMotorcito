// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Mis Colecciones: vista unificada de diseños guardados (disenos) en las 9 herramientas con
// colección (tope real 45), KPIs reales, filtros, orden, búsqueda, borrado en 2 toques y ?diseno=1.
import { onAuth } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { abrirFeedback } from "./feedback.js";
import { HERRAMIENTAS } from "./herramientas.js";
import { t, onLang, applyI18n, fmtFecha, getLang } from "./i18n.js";
import { registrarReciente } from "./impresoras.js";
import {
  HERRAMIENTAS_CON_COLECCION,
  LIMITE_DIARIO,
  MAX_DISENOS,
  MAX_DISENOS_TOTAL,
  borrarDiseno,
  cuposDeHoy,
  listarTodosLosDisenos,
  prepararAperturaDiseno,
} from "./planes.js";
import { montarShell, mostrarToast } from "./shell.js";

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const POR_ID = Object.fromEntries(HERRAMIENTAS.map((h) => [h.id, h]));

function nombreHerramienta(id) {
  const k = `tool.${id}`;
  const tr = t(k);
  if (tr !== k) return tr;
  return (POR_ID[id] && (POR_ID[id].corto || POR_ID[id].nombre)) || id;
}

let filtroHerramienta = "todos";
let ordenActual = "recientes";
let busquedaActual = "";
let authActual = null;
let disenos = [];
let cupos = {};
let cargaSeq = 0;
let hayError = false;
let ultimoError = "";

montarShell({
  paginaActiva: "colecciones",
  placeholderBuscar: t("colpage.search_ph"),
  onBuscar: (q) => {
    busquedaActual = q;
    pintarLista();
  },
});

const inputBuscar = $('[data-testid="buscar"]');
if (inputBuscar) {
  inputBuscar.dataset.i18nPlaceholder = "colpage.search_ph";
  inputBuscar.placeholder = t("colpage.search_ph");
}

function sincronizarTextosDinamicos() {
  const sub = $("#col-subtitulo");
  if (sub) {
    sub.textContent = t("colpage.subtitle", {
      tools: HERRAMIENTAS_CON_COLECCION.length,
      max: MAX_DISENOS_TOTAL,
      per: MAX_DISENOS,
    });
  }
  const visDesc = $("#col-visitante-desc");
  if (visDesc) visDesc.textContent = t("colpage.guest_desc", { per: MAX_DISENOS });
  const freeDesc = $("#col-free-desc");
  if (freeDesc) freeDesc.textContent = t("colpage.free_desc", { per: MAX_DISENOS, max: MAX_DISENOS_TOTAL });
  if (inputBuscar) inputBuscar.placeholder = t("colpage.search_ph");
}

function ocultarEstados() {
  for (const sel of [
    '[data-testid="col-sin-cuentas"]',
    '[data-testid="col-visitante"]',
    '[data-testid="col-free"]',
    '[data-testid="col-page-error"]',
    "#col-principal",
  ]) {
    const el = $(sel);
    if (el) el.hidden = true;
  }
}

function pintarKpis() {
  const esPro = !!(authActual && authActual.perms && authActual.perms.premium);
  $("#kpi-guardados-val").textContent = `${disenos.length} / ${MAX_DISENOS_TOTAL}`;
  $("#kpi-guardados-sub").textContent = t("colpage.kpi_saved_sub", { per: MAX_DISENOS });

  const usadas = new Set(disenos.map((d) => d.herramienta).filter((h) => HERRAMIENTAS_CON_COLECCION.includes(h)));
  $("#kpi-herramientas-val").textContent = `${usadas.size} / ${HERRAMIENTAS_CON_COLECCION.length}`;
  const ultimo = disenos[0]?.creado ? fmtFecha(disenos[0].creado, { day: "numeric", month: "short" }) : "";
  $("#kpi-herramientas-sub").textContent = ultimo ? t("colpage.kpi_last_saved", { fecha: ultimo }) : "—";

  if (esPro) {
    $("#kpi-descargas-val").textContent = t("colpage.kpi_downloads_unlimited");
    $("#kpi-descargas-sub").textContent = t("colpage.kpi_downloads_pro_sub");
  } else {
    const totalHoy = Object.values(cupos).reduce((acc, n) => acc + (Number(n) || 0), 0);
    $("#kpi-descargas-val").textContent = String(totalHoy);
    $("#kpi-descargas-sub").textContent = t("colpage.kpi_downloads_free_sub");
  }
}

function pintarFiltros() {
  const conteos = {};
  for (const d of disenos) {
    conteos[d.herramienta] = (conteos[d.herramienta] || 0) + 1;
  }
  const cls = (activo) => activo
    ? "inline-flex items-center gap-1.5 min-h-[44px] px-3.5 py-2 rounded-full border border-primary bg-primary text-on-primary text-xs font-semibold cursor-pointer focus-ring"
    : "inline-flex items-center gap-1.5 min-h-[44px] px-3.5 py-2 rounded-full border border-border bg-input text-text text-xs font-medium cursor-pointer hover:bg-hover focus-ring";

  const cntCls = (activo) => activo
    ? "font-mono tabular-nums text-[11px]"
    : "font-mono tabular-nums text-[11px] text-text-muted";

  const botones = [
    `<button type="button" data-filtro="todos" data-testid="col-page-filtro-todos" aria-pressed="${filtroHerramienta === "todos"}" class="${cls(filtroHerramienta === "todos")}">
      <span>${esc(t("colpage.filter_all"))}</span>
      <span class="${cntCls(filtroHerramienta === "todos")}">${disenos.length}</span>
    </button>`,
    ...HERRAMIENTAS_CON_COLECCION.map((h) => {
      const n = conteos[h] || 0;
      const activo = filtroHerramienta === h;
      return `<button type="button" data-filtro="${h}" data-testid="col-page-filtro-${h}" aria-pressed="${activo}" class="${cls(activo)}">
        <span>${esc(nombreHerramienta(h))}</span>
        <span class="${cntCls(activo)}">${n}/${MAX_DISENOS}</span>
      </button>`;
    }),
  ];
  $("#col-filtros").innerHTML = botones.join("");
}

function filtrarYOrdenar() {
  const q = busquedaActual.trim().toLowerCase();
  const loc = getLang();
  const filtrados = disenos.filter((d) => {
    if (filtroHerramienta !== "todos" && d.herramienta !== filtroHerramienta) return false;
    if (!q) return true;
    const nom = String(d.nombre || "").toLowerCase();
    const herr = nombreHerramienta(d.herramienta).toLowerCase();
    return nom.includes(q) || herr.includes(q);
  });

  filtrados.sort((a, b) => {
    if (ordenActual === "antiguos") return String(a.creado || "").localeCompare(String(b.creado || ""));
    if (ordenActual === "az") return String(a.nombre || "").localeCompare(String(b.nombre || ""), loc);
    if (ordenActual === "herramienta") {
      return nombreHerramienta(a.herramienta).localeCompare(nombreHerramienta(b.herramienta), loc)
        || String(b.creado || "").localeCompare(String(a.creado || ""));
    }
    return String(b.creado || "").localeCompare(String(a.creado || ""));
  });
  return filtrados;
}

function pintarLista() {
  const listaEl = $("#col-lista");
  const vaciaEl = $('[data-testid="col-page-vacia"]');
  const items = filtrarYOrdenar();

  if (!items.length) {
    listaEl.innerHTML = "";
    listaEl.hidden = true;
    vaciaEl.hidden = false;
    const hayFiltro = filtroHerramienta !== "todos" || !!busquedaActual.trim();
    $("#col-vacia-titulo").textContent = hayFiltro ? t("colpage.empty_filter") : t("colpage.empty_title");
    $("#col-vacia-desc").hidden = hayFiltro;
    $("#col-vacia-explorar").hidden = hayFiltro;
    $("#col-limpiar-filtro").hidden = !hayFiltro;
    return;
  }

  vaciaEl.hidden = true;
  listaEl.hidden = false;
  listaEl.innerHTML = items.map((d) => {
    const idAttr = esc(d.id);
    const fecha = d.creado ? fmtFecha(d.creado, { day: "numeric", month: "short", year: "numeric" }) : "";
    const thumb = d.miniatura
      ? `<img src="${esc(d.miniatura)}" alt="" width="160" height="90" class="w-full h-full object-cover">`
      : `<span class="w-full h-full flex items-center justify-center text-xs font-mono text-text-muted" aria-hidden="true">3D</span>`;
    return `
      <li data-testid="col-page-item-${idAttr}" data-id="${idAttr}"
        class="rounded-lg border border-border bg-panel p-3.5 flex flex-col sm:flex-row sm:items-center gap-4">
        <div class="aspect-video w-full sm:w-28 rounded-md overflow-hidden border border-border bg-input shrink-0">${thumb}</div>
        <div class="min-w-0 flex-1 grid gap-1">
          <strong class="text-sm font-semibold text-text truncate">${esc(d.nombre)}</strong>
          <div class="flex flex-wrap items-center gap-2">
            <span class="inline-flex items-center px-2 py-0.5 rounded-sm border border-border bg-input font-mono text-[11px] text-text-muted">${esc(nombreHerramienta(d.herramienta))}</span>
            ${fecha ? `<span class="text-xs text-text-muted">${esc(fecha)}</span>` : ""}
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2 shrink-0">
          <button type="button" data-abrir="${idAttr}" data-testid="col-page-abrir-${idAttr}"
            class="inline-flex items-center justify-center min-h-[44px] px-3.5 py-2 rounded-md bg-primary text-on-primary font-semibold text-xs border-0 cursor-pointer hover:bg-primary-hover focus-ring">
            ${esc(t("colpage.open_studio"))}
          </button>
          <button type="button" data-borrar="${idAttr}" data-testid="col-page-borrar-${idAttr}" aria-label="${esc(t("col.delete_aria", { nombre: d.nombre }))}"
            class="inline-flex items-center justify-center min-h-[44px] px-3.5 py-2 rounded-md border border-border bg-input text-text font-semibold text-xs cursor-pointer hover:bg-hover focus-ring">
            ${esc(t("common.delete"))}
          </button>
        </div>
      </li>`;
  }).join("");
}

function pintarRailCupos() {
  const esPro = !!(authActual && authActual.perms && authActual.perms.premium);
  $("#col-cupo-sub").textContent = esPro
    ? t("colpage.quota_panel_pro")
    : t("colpage.quota_panel_sub", { limite: LIMITE_DIARIO });

  $("#col-cupo-lista").innerHTML = HERRAMIENTAS_CON_COLECCION.map((h) => {
    const usadas = Number(cupos[h]) || 0;
    const pct = Math.min(100, Math.round((usadas / LIMITE_DIARIO) * 100));
    const valor = esPro ? t("colpage.quota_unlimited") : `${usadas} / ${LIMITE_DIARIO}`;
    return `
      <li class="grid gap-1">
        <div class="flex items-center justify-between gap-2 text-xs">
          <span class="text-text truncate">${esc(nombreHerramienta(h))}</span>
          <span class="font-mono tabular-nums text-text-muted shrink-0">${esc(valor)}</span>
        </div>
        ${esPro ? "" : `<span class="block h-1.5 w-full rounded-full bg-border overflow-hidden"><span class="block h-full rounded-full bg-primary" style="width:${pct}%"></span></span>`}
      </li>`;
  }).join("");

  const fbSec = $("#col-rail-feedback");
  if (fbSec) fbSec.hidden = !(authActual && authActual.configured);
}

function mostrarErrorCarga() {
  ocultarEstados();
  const errBox = $('[data-testid="col-page-error"]');
  $("#col-error-msg").textContent = ultimoError
    ? `${t("colpage.error_title")}: ${ultimoError}`
    : t("colpage.error_title");
  if (errBox) errBox.hidden = false;
}

function renderizarTodo() {
  sincronizarTextosDinamicos();
  if (!authActual) return;
  if (hayError) {
    mostrarErrorCarga();
    return;
  }
  ocultarEstados();

  if (!authActual.configured) {
    $('[data-testid="col-sin-cuentas"]').hidden = false;
    return;
  }
  if (!authActual.user) {
    $('[data-testid="col-visitante"]').hidden = false;
    return;
  }

  const esPro = !!(authActual.perms && authActual.perms.premium);
  if (!esPro && disenos.length === 0) {
    $('[data-testid="col-free"]').hidden = false;
    return;
  }

  $("#col-principal").hidden = false;
  $('[data-testid="col-banner-pro"]').hidden = esPro;
  pintarKpis();
  pintarFiltros();
  pintarLista();
  pintarRailCupos();
}

async function cargarDatos() {
  const seq = ++cargaSeq;
  if (!authActual || !authActual.configured || !authActual.user) {
    hayError = false;
    ultimoError = "";
    disenos = [];
    cupos = {};
    renderizarTodo();
    return;
  }

  try {
    const esPro = !!(authActual.perms && authActual.perms.premium);
    const [lista, c] = await Promise.all([
      listarTodosLosDisenos(),
      esPro ? Promise.resolve({}) : cuposDeHoy().catch(() => ({})),
    ]);
    if (seq !== cargaSeq) return;
    hayError = false;
    ultimoError = "";
    disenos = Array.isArray(lista) ? lista : [];
    cupos = c || {};
    renderizarTodo();
  } catch (e) {
    if (seq !== cargaSeq) return;
    hayError = true;
    ultimoError = (e && e.message) ? String(e.message) : "";
    mostrarErrorCarga();
  }
}

$("#col-btn-ingresar")?.addEventListener("click", () => {
  openLogin(t("col.login_why"), "in");
});

$("#col-reintentar")?.addEventListener("click", () => {
  cargarDatos();
});

$("#col-btn-feedback")?.addEventListener("click", () => {
  abrirFeedback();
});

$("#col-filtros")?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-filtro]");
  if (!btn) return;
  filtroHerramienta = btn.dataset.filtro || "todos";
  pintarFiltros();
  pintarLista();
});

$("#col-orden")?.addEventListener("change", (e) => {
  ordenActual = e.target.value || "recientes";
  pintarLista();
});

$("#col-limpiar-filtro")?.addEventListener("click", () => {
  filtroHerramienta = "todos";
  busquedaActual = "";
  if (inputBuscar) inputBuscar.value = "";
  pintarFiltros();
  pintarLista();
});

$("#col-lista")?.addEventListener("click", async (e) => {
  const btnAbrir = e.target.closest("[data-abrir]");
  if (btnAbrir) {
    const d = disenos.find((item) => String(item.id) === btnAbrir.dataset.abrir);
    if (!d) return;
    registrarReciente(d.herramienta);
    prepararAperturaDiseno(d.herramienta, d.datos, d.nombre);
    location.href = `${d.herramienta}.html?diseno=1`;
    return;
  }

  const btnBorrar = e.target.closest("[data-borrar]");
  if (!btnBorrar) return;
  const idStr = btnBorrar.dataset.borrar;
  const d = disenos.find((item) => String(item.id) === idStr);
  if (!d) return;

  if (!btnBorrar.dataset.seguro) {
    btnBorrar.dataset.seguro = "1";
    btnBorrar.textContent = t("colpage.delete_confirm");
    btnBorrar.className = "inline-flex items-center justify-center min-h-[44px] px-3.5 py-2 rounded-md border border-error bg-input text-error-text font-semibold text-xs cursor-pointer hover:bg-hover focus-ring";
    setTimeout(() => {
      if (btnBorrar.isConnected && btnBorrar.dataset.seguro) {
        delete btnBorrar.dataset.seguro;
        btnBorrar.textContent = t("common.delete");
        btnBorrar.className = "inline-flex items-center justify-center min-h-[44px] px-3.5 py-2 rounded-md border border-border bg-input text-text font-semibold text-xs cursor-pointer hover:bg-hover focus-ring";
      }
    }, 4000);
    return;
  }

  btnBorrar.disabled = true;
  try {
    await borrarDiseno(d.id);
    disenos = disenos.filter((item) => String(item.id) !== idStr);
    if (filtroHerramienta !== "todos" && !disenos.some((item) => item.herramienta === filtroHerramienta)) {
      filtroHerramienta = "todos";
    }
    renderizarTodo();
    mostrarToast(t("colpage.toast_deleted"));
  } catch {
    btnBorrar.disabled = false;
    delete btnBorrar.dataset.seguro;
    btnBorrar.textContent = t("common.delete");
    mostrarToast(t("colpage.toast_delete_error"), "error");
  }
});

onAuth((a) => {
  authActual = a;
  cargarDatos();
});

onLang(() => {
  applyI18n(document);
  renderizarTodo();
});

applyI18n(document);
sincronizarTextosDinamicos();
