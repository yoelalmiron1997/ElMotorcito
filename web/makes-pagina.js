// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Makes de la comunidad: feed público multi-herramienta con filtros reales, orden, búsqueda,
// paginación, lightbox con enlace al generador y subida con borrado EXIF/GPS y tope 5/día.
import { onAuth, snapshot, perfil } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { caraHTML } from "./avatares.js";
import { HERRAMIENTAS } from "./herramientas.js";
import { t, onLang, applyI18n, fmtFechaRel, getLang } from "./i18n.js";
import { registrarReciente } from "./impresoras.js";
import {
  datos,
  iniciales,
  estrellasHTML,
  votosHTML,
  crearDialogoSubirMake,
  crearVisorMake,
} from "./makes.js";
import { montarShell, mostrarToast } from "./shell.js";
import { montarFeedbackRail } from "./makes-feedback-rail.js";

const POR_PAGINA = 12;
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
let filtroImpresora = "todas";
let ordenActual = "recientes";
let busquedaActual = "";
let paginaLimite = POR_PAGINA;
let lista = [];
let mias = new Map();
let cargaSeq = 0;
let hayError = false;

function impresoraDefault() {
  try {
    return perfil().impresora || localStorage.getItem("tb-impresora") || "";
  } catch {
    return perfil().impresora || "";
  }
}

const subidor = crearDialogoSubirMake({
  selectorHerramienta: true,
  obtenerImpresoraDefault: impresoraDefault,
  onSubido: async () => {
    mostrarToast(t("makespage.toast_uploaded"));
    await cargar();
  },
});

const visor = crearVisorMake({
  mostrarLinkGenerador: true,
  onVotar: (b, m) => votar(b, m),
  onCambio: async (acc) => {
    if (acc === "borrar") mostrarToast(t("makespage.toast_deleted"));
    await cargar();
  },
});

function abrirSubir() {
  if (!snapshot().configured) return;
  subidor.abrir({
    herramienta: filtroHerramienta !== "todos" ? filtroHerramienta : null,
  });
}

function actualizarCtaSubir() {
  const configurado = !!snapshot().configured;
  const btnSubir = $("#makes-subir");
  if (btnSubir) btnSubir.hidden = !configurado;
  const ctaTop = $('[data-testid="cta-nuevo"]');
  if (ctaTop) ctaTop.hidden = !configurado;
  const ctaDrawer = $("#shell-drawer [data-drawer-cta]");
  if (ctaDrawer) ctaDrawer.hidden = !configurado;
}

montarShell({
  paginaActiva: "makes",
  ctaTexto: t("makespage.cta_upload"),
  ctaI18nKey: "makespage.cta_upload",
  ctaHref: "#subir",
  placeholderBuscar: t("makespage.search_ph"),
  onBuscar: (q) => {
    busquedaActual = q;
    paginaLimite = POR_PAGINA;
    pintarLista();
  },
  onNuevo: (e) => {
    e.preventDefault();
    abrirSubir();
  },
});

const inputBuscar = $('[data-testid="buscar"]');
if (inputBuscar) {
  inputBuscar.dataset.i18nPlaceholder = "makespage.search_ph";
  inputBuscar.placeholder = t("makespage.search_ph");
}

function sincronizarTextosDinamicos() {
  const sub = $("#makes-subtitulo");
  if (sub) sub.textContent = t("makespage.subtitle", { tools: HERRAMIENTAS.length });
  if (inputBuscar) inputBuscar.placeholder = t("makespage.search_ph");
  if (hayError) {
    const errMsg = $("#makes-error-msg");
    if (errMsg) errMsg.textContent = t("makespage.error_title");
  }
}

function mostrarEstado(estado) {
  const sinCuentas = $('[data-testid="makes-page-sin-cuentas"]');
  const errorBox = $('[data-testid="makes-page-error"]');
  const principal = $("#makes-principal");
  if (sinCuentas) sinCuentas.hidden = estado !== "sin-cuentas";
  if (errorBox) errorBox.hidden = estado !== "error";
  if (principal) principal.hidden = estado !== "ok";
}

function pintarFiltros() {
  const conteos = {};
  for (const m of lista) {
    conteos[m.herramienta] = (conteos[m.herramienta] || 0) + 1;
  }
  const cls = (activo) => activo
    ? "inline-flex items-center gap-1.5 shrink-0 min-h-[44px] px-3.5 py-2 rounded-full border border-primary bg-primary text-on-primary text-xs font-semibold cursor-pointer focus-ring"
    : "inline-flex items-center gap-1.5 shrink-0 min-h-[44px] px-3.5 py-2 rounded-full border border-border bg-input text-text text-xs font-medium cursor-pointer hover:bg-hover focus-ring";

  const cntCls = (activo) => activo
    ? "font-mono tabular-nums text-[11px]"
    : "font-mono tabular-nums text-[11px] text-text-muted";

  const botones = [
    `<button type="button" data-filtro="todos" data-testid="makes-filtro-todos" aria-pressed="${filtroHerramienta === "todos"}" class="${cls(filtroHerramienta === "todos")}">
      <span>${esc(t("makespage.filter_all"))}</span>
      <span class="${cntCls(filtroHerramienta === "todos")}">${lista.length}</span>
    </button>`,
    ...HERRAMIENTAS.map((h) => {
      const n = conteos[h.id] || 0;
      const activo = filtroHerramienta === h.id;
      return `<button type="button" data-filtro="${esc(h.id)}" data-testid="makes-filtro-${esc(h.id)}" aria-pressed="${activo}" class="${cls(activo)}">
        <span>${esc(nombreHerramienta(h.id))}</span>
        <span class="${cntCls(activo)}">${n}</span>
      </button>`;
    }),
  ];
  const host = $("#makes-filtros");
  if (host) host.innerHTML = botones.join("");
}

function pintarImpresoras() {
  const sel = $("#makes-filtro-impresora");
  if (!sel) return;
  const loc = getLang();
  const unicas = [...new Set(
    lista.map((m) => String(m.impresora || "").trim()).filter(Boolean)
  )].sort((a, b) => a.localeCompare(b, loc));
  if (filtroImpresora !== "todas" && !unicas.includes(filtroImpresora)) {
    filtroImpresora = "todas";
  }
  sel.innerHTML = [
    `<option value="todas">${esc(t("makespage.printer_all"))}</option>`,
    ...unicas.map((imp) => `<option value="${esc(imp)}">${esc(imp)}</option>`),
  ].join("");
  sel.value = filtroImpresora;
}

function filtrarYOrdenar() {
  const q = busquedaActual.trim().toLowerCase();
  const filtrados = lista.filter((m) => {
    if (filtroHerramienta !== "todos" && m.herramienta !== filtroHerramienta) return false;
    if (filtroImpresora !== "todas" && String(m.impresora || "").trim() !== filtroImpresora) return false;
    if (!q) return true;
    const texto = String(m.texto || "").toLowerCase();
    const nombre = String(m.nombre || "").toLowerCase();
    const impresora = String(m.impresora || "").toLowerCase();
    const herr = nombreHerramienta(m.herramienta).toLowerCase();
    return texto.includes(q) || nombre.includes(q) || impresora.includes(q) || herr.includes(q);
  });

  filtrados.sort((a, b) => {
    if (ordenActual === "votados") {
      const va = (a.likes || 0) - (a.dislikes || 0);
      const vb = (b.likes || 0) - (b.dislikes || 0);
      return vb - va || String(b.creado || "").localeCompare(String(a.creado || ""));
    }
    if (ordenActual === "estrellas") {
      const ea = a.estrellas || 0;
      const eb = b.estrellas || 0;
      return eb - ea || String(b.creado || "").localeCompare(String(a.creado || ""));
    }
    return String(b.creado || "").localeCompare(String(a.creado || ""));
  });
  return filtrados;
}

function renderCard(m, yo) {
  const mio = !!(yo && yo === m.autor);
  const herrNombre = nombreHerramienta(m.herramienta);
  const impresora = String(m.impresora || "").trim();
  const altFoto = m.texto || t("makes.printed_by", { nombre: m.nombre });

  return `<li data-testid="makes-page-card-${m.id}" class="rounded-lg border border-border bg-panel flex flex-col">
    <div class="relative bg-canvas rounded-t-lg">
      <button type="button" data-ver="${m.id}" data-testid="makes-page-ver-${m.id}"
        aria-label="${esc(t("makes.view_photo_of", { nombre: m.nombre }))}"
        class="block w-full aspect-[4/3] p-0 border-0 bg-transparent cursor-pointer overflow-hidden rounded-t-lg focus-ring">
        <img src="${esc(m.miniUrl || m.fotoUrl)}" alt="${esc(altFoto)}" loading="lazy" class="w-full h-full object-cover block">
      </button>
      <div class="pointer-events-none absolute top-2 left-2 right-2 flex flex-wrap items-center justify-between gap-1.5">
        <span class="inline-flex items-center px-2 py-0.5 rounded-full bg-panel border border-border text-[11px] font-semibold text-text">${esc(herrNombre)}</span>
        ${m.oculto ? `<span class="inline-flex items-center px-2 py-0.5 rounded-full bg-warning-soft border border-warning-soft text-[11px] font-semibold text-warning-text">${esc(t("makes.hidden_badge"))}</span>` : ""}
      </div>
      ${impresora ? `<span class="pointer-events-none absolute bottom-2 left-2 max-w-[calc(100%-1rem)] truncate px-2 py-0.5 rounded-md bg-panel border border-border font-mono text-[11px] text-text-muted">${esc(impresora)}</span>` : ""}
    </div>

    <div class="p-3.5 flex-1 flex flex-col gap-2.5">
      <div class="flex items-center gap-2.5 min-w-0">
        <span class="makes-cara shrink-0">${caraHTML(m.avatar, iniciales(m.nombre))}</span>
        <div class="min-w-0 flex-1">
          <strong class="block text-sm font-semibold text-text truncate">${esc(m.nombre)}</strong>
          <span class="block text-xs text-text-muted">${esc(fmtFechaRel(m.creado))}</span>
        </div>
        ${estrellasHTML(m.estrellas)}
      </div>

      ${m.texto ? `<p class="text-sm text-text m-0 line-clamp-2">${esc(m.texto)}</p>` : ""}

      <div class="mt-auto pt-2 border-t border-border flex flex-wrap items-center justify-between gap-2">
        <a href="${esc(m.herramienta)}.html" data-testid="make-abrir-base-${m.id}" data-abrir-base="${esc(m.herramienta)}"
          class="inline-flex items-center min-h-[44px] px-2 text-xs font-semibold text-primary-text no-underline hover:underline rounded-md focus-ring">${esc(t("makespage.open_base"))}</a>
        ${votosHTML("make", m, mias.get("make:" + m.id), mio)}
      </div>
    </div>
  </li>`;
}

function pintarLista() {
  const ul = $("#makes-lista");
  const vacia = $('[data-testid="makes-page-vacia"]');
  const masWrap = $("#makes-mas-wrap");
  const conteo = $("#makes-conteo");
  if (!ul || !vacia || !masWrap) return;

  const a = snapshot();
  const yo = a.user && a.user.id;
  const filtrados = filtrarYOrdenar();
  const visibles = filtrados.slice(0, paginaLimite);

  if (conteo) {
    conteo.textContent = filtrados.length === 1
      ? t("makespage.count_one")
      : t("makespage.count_many", { n: filtrados.length });
  }

  if (!visibles.length) {
    ul.innerHTML = "";
    masWrap.hidden = true;
    vacia.hidden = false;
    const hayFiltroActivo = filtroHerramienta !== "todos" || filtroImpresora !== "todas" || !!busquedaActual.trim();
    $("#makes-vacia-titulo").textContent = hayFiltroActivo ? t("makespage.empty_filter") : t("makespage.empty_title");
    $("#makes-vacia-desc").hidden = hayFiltroActivo;
    $("#makes-subir-vacia").hidden = hayFiltroActivo;
    $("#makes-limpiar").hidden = !hayFiltroActivo;
    return;
  }

  vacia.hidden = true;
  ul.innerHTML = visibles.map((m) => renderCard(m, yo)).join("");
  masWrap.hidden = filtrados.length <= paginaLimite;
}

async function votar(b, objDirecto = null) {
  if (!snapshot().user) {
    openLogin(t("makes.login_vote"));
    return;
  }
  const id = +b.dataset.id;
  const val = +b.dataset.voto;
  const m = objDirecto || lista.find((x) => x.id === id);
  if (!m) return;
  const antes = mias.get("make:" + id) || 0;
  const nuevo = antes === val ? 0 : val;
  try {
    await datos.reaccionar("make", m, nuevo, antes);
    if (nuevo) mias.set("make:" + id, nuevo);
    else mias.delete("make:" + id);
    if (antes === 1) m.likes = Math.max(0, (m.likes || 0) - 1);
    if (antes === -1) m.dislikes = Math.max(0, (m.dislikes || 0) - 1);
    if (nuevo === 1) m.likes = (m.likes || 0) + 1;
    if (nuevo === -1) m.dislikes = (m.dislikes || 0) + 1;
    pintarLista();
    if (visor.vis.open && String(visor.vis.dataset.id) === String(m.id)) {
      visor.abrir(m, mias);
    }
  } catch (err) {
    mostrarToast(err.message || t("makespage.toast_error"), "error");
  }
}

async function cargar() {
  const a = snapshot();
  if (!a.configured) {
    hayError = false;
    mostrarEstado("sin-cuentas");
    return;
  }
  const seq = ++cargaSeq;
  try {
    const [filas, reac] = await Promise.all([
      datos.listarTodos({ limite: 120 }),
      a.user ? datos.misReacciones() : Promise.resolve(new Map()),
    ]);
    if (seq !== cargaSeq) return;
    lista = filas;
    mias = reac;
    hayError = false;
    mostrarEstado("ok");
    pintarFiltros();
    pintarImpresoras();
    pintarLista();
  } catch {
    if (seq !== cargaSeq) return;
    hayError = true;
    sincronizarTextosDinamicos();
    mostrarEstado("error");
  }
}

// Eventos de UI
$("#makes-subir")?.addEventListener("click", abrirSubir);
$("#makes-subir-vacia")?.addEventListener("click", abrirSubir);
$("#makes-reintentar")?.addEventListener("click", () => cargar());

$("#makes-filtros")?.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-filtro]");
  if (!btn) return;
  filtroHerramienta = btn.dataset.filtro;
  paginaLimite = POR_PAGINA;
  pintarFiltros();
  pintarLista();
});

$("#makes-filtro-impresora")?.addEventListener("change", (e) => {
  filtroImpresora = e.target.value || "todas";
  paginaLimite = POR_PAGINA;
  pintarLista();
});

$("#makes-orden")?.addEventListener("change", (e) => {
  ordenActual = e.target.value || "recientes";
  paginaLimite = POR_PAGINA;
  pintarLista();
});

$("#makes-mas")?.addEventListener("click", () => {
  paginaLimite += POR_PAGINA;
  pintarLista();
});

$("#makes-limpiar")?.addEventListener("click", () => {
  filtroHerramienta = "todos";
  filtroImpresora = "todas";
  busquedaActual = "";
  paginaLimite = POR_PAGINA;
  if (inputBuscar) inputBuscar.value = "";
  const selImp = $("#makes-filtro-impresora");
  if (selImp) selImp.value = "todas";
  pintarFiltros();
  pintarLista();
});

$("#makes-lista")?.addEventListener("click", (e) => {
  const votoBtn = e.target.closest("[data-voto]");
  if (votoBtn) {
    e.stopPropagation();
    votar(votoBtn);
    return;
  }
  const linkBase = e.target.closest("[data-abrir-base]");
  if (linkBase) {
    registrarReciente(linkBase.dataset.abrirBase);
    return;
  }
  const verBtn = e.target.closest("[data-ver]");
  if (verBtn) {
    const m = lista.find((x) => String(x.id) === String(verBtn.dataset.ver));
    if (m) visor.abrir(m, mias);
  }
});

onLang(() => {
  applyI18n(document);
  sincronizarTextosDinamicos();
  if (!hayError && snapshot().configured) {
    pintarFiltros();
    pintarImpresoras();
    pintarLista();
  }
});

sincronizarTextosDinamicos();
actualizarCtaSubir();
montarFeedbackRail($("#makes-rail-host"));
onAuth(() => {
  actualizarCtaSubir();
  cargar();
});
