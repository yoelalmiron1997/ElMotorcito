// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// App Shell compartido para Inicio (index.html), Explorar (herramientas.html), Mis Colecciones (colecciones.html),
// Makes de la comunidad (makes.html) y Tablero de Calidad (calidad/index.html).
// Rellena los slots #shell-rail, #shell-topbar, #shell-drawer y #shell-bottom, monta la
// cuenta en el topbar (#account), el widget de plan real, recientes y los modales Planes/Ayuda.
import { onAuth, perfil } from "./auth.js";
import { mountAccount, openLogin } from "./auth-ui.js";
import { abrirFeedback } from "./feedback.js";
import { HERRAMIENTAS } from "./herramientas.js";
import { t, onLang, applyI18n } from "./i18n.js";
import { IMPRESORAS, leerImpresoraLocal, guardarImpresoraLocal, leerRecientes } from "./impresoras.js";
import { LIMITE_DIARIO, cuposDeHoy } from "./planes.js";

const RAIZ_PATH = new URL("./", import.meta.url).pathname;      // "/" o "/ElMotorcito/"
const PAGE_DIR = typeof location !== "undefined" ? location.pathname.replace(/[^/]*$/, "") : "";
const REL_DIR = PAGE_DIR.startsWith(RAIZ_PATH) ? PAGE_DIR.slice(RAIZ_PATH.length) : "";
const PROFUNDIDAD = REL_DIR.split("/").filter(Boolean).length;
const BASE_AUTO = PROFUNDIDAD > 0 ? "../".repeat(PROFUNDIDAD) : "";

export function resolverHrefShell(p, base = BASE_AUTO) {
  if (!p || /^(?:https?:|#|\/|\.\.\/)/.test(p)) return p;
  if (!base) return p;                                          // raíz: devuelve "./", "logo.html", etc. exactos
  return p === "./" ? base : base + p.replace(/^\.\//, "");
}

function corregirLinksModales(base) {
  const href = resolverHrefShell("licencia.html", base);
  if (href === "licencia.html") return;
  document.querySelectorAll('#modal-planes a[href="licencia.html"], #modal-ayuda a[href="licencia.html"]')
    .forEach((a) => a.setAttribute("href", href));
}

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ico = (id, cls = "w-5 h-5") => `<svg class="shell-ico ${cls}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><use href="#i-${id}"/></svg>`;
const POR_ID = Object.fromEntries(HERRAMIENTAS.map((h) => [h.id, h]));

const SPRITE_SVG = `
  <symbol id="i-flecha" viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"/></symbol>
  <symbol id="i-play" viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></symbol>
  <symbol id="i-lupa" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></symbol>
  <symbol id="i-todas" viewBox="0 0 24 24"><path d="M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z"/></symbol>
  <symbol id="i-cubo" viewBox="0 0 24 24"><path d="M12 2.8 20 7.3v9.4l-8 4.5-8-4.5V7.3z"/><path d="M4 7.3l8 4.5 8-4.5M12 11.8v9.4"/></symbol>
  <symbol id="i-lapiz" viewBox="0 0 24 24"><path d="M15.2 4.8l4 4L8.6 19.4 3.8 20.2l.8-4.8z"/><path d="M13 7l4 4"/></symbol>
  <symbol id="i-pieza" viewBox="0 0 24 24"><path d="M4 9h3.2a2.3 2.3 0 1 1 4.6 0H15v3.2a2.3 2.3 0 1 1 0 4.6V20H4z"/><path d="M15 9V4h5v5h-2.3"/></symbol>
  <symbol id="i-planta" viewBox="0 0 24 24"><path d="M12 14c0-4.5-2.8-7.5-7-7.5 0 4.2 2.8 7.5 7 7.5zM12 14c0-3.6 2.4-6 6-6 0 3.6-2.4 6-6 6z"/><path d="M12 14v2.5M7 16.5h10l-1.4 4.5H8.4z"/></symbol>
  <symbol id="i-engranaje" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.2"/><path d="M12 3.5v2.3M12 18.2v2.3M3.5 12h2.3M18.2 12h2.3M6 6l1.6 1.6M16.4 16.4 18 18M6 18l1.6-1.6M16.4 7.6 18 6"/><circle cx="12" cy="12" r="6.2"/></symbol>
  <symbol id="i-birrete" viewBox="0 0 24 24"><path d="M2.5 9.5 12 5l9.5 4.5L12 14z"/><path d="M6.5 11.5v4.3c1.4 1.5 3.4 2.2 5.5 2.2s4.1-.7 5.5-2.2v-4.3M21.5 9.5v5"/></symbol>
  <symbol id="i-torta" viewBox="0 0 24 24"><path d="M4.5 20.5h15v-7h-15zM4.5 16.5c2.5 1.4 5 1.4 7.5 0s5-1.4 7.5 0M8 13.5V10M12 13.5V10M16 13.5V10"/><path d="M8 7.5v-.5M12 7.5v-.5M16 7.5v-.5"/></symbol>
  <symbol id="i-pata" viewBox="0 0 24 24"><path d="M12 12.5c-3 0-5.5 3.2-5.5 5.4 0 1.9 1.6 2.6 3.3 2.1 1-.3 1.4-.6 2.2-.6s1.2.3 2.2.6c1.7.5 3.3-.2 3.3-2.1 0-2.2-2.5-5.4-5.5-5.4z"/><ellipse cx="5.5" cy="10.5" rx="1.7" ry="2.2"/><ellipse cx="9.2" cy="6.2" rx="1.8" ry="2.4"/><ellipse cx="14.8" cy="6.2" rx="1.8" ry="2.4"/><ellipse cx="18.5" cy="10.5" rx="1.7" ry="2.2"/></symbol>
  <symbol id="i-copa" viewBox="0 0 24 24"><path d="M7 4h10v4.5a5 5 0 0 1-10 0z"/><path d="M7 5.5H4c0 3 1.3 4.6 3.4 5M17 5.5h3c0 3-1.3 4.6-3.4 5M12 13.5v3.5M8.5 20.5h7l-.8-3.5h-5.4z"/></symbol>
  <symbol id="i-destello" viewBox="0 0 24 24"><path d="M10 3.5c.6 4.2 2.3 5.9 6.5 6.5-4.2.6-5.9 2.3-6.5 6.5-.6-4.2-2.3-5.9-6.5-6.5 4.2-.6 5.9-2.3 6.5-6.5zM18 14.5c.3 2 1.1 2.7 3 3-1.9.3-2.7 1-3 3-.3-2-1.1-2.7-3-3 1.9-.3 2.7-1 3-3z"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><path d="M3.5 6.5h17M3.5 12h17M3.5 17.5h17"/></symbol>
  <symbol id="i-cerrar" viewBox="0 0 24 24"><path d="M5.5 5.5l13 13M18.5 5.5l-13 13"/></symbol>
  <symbol id="i-gratis" viewBox="0 0 24 24"><path d="M3.5 12.5 11.5 4.5H20v8.5l-8 8z"/><circle cx="15.8" cy="8.2" r="1.5"/></symbol>
  <symbol id="i-rayo" viewBox="0 0 24 24"><path d="M13.5 2.5 5 13.5h6l-1 8 8.5-11h-6z"/></symbol>
  <symbol id="i-capas" viewBox="0 0 24 24"><path d="M12 3.5 21 8l-9 4.5L3 8z"/><path d="M3 12l9 4.5 9-4.5M3 16l9 4.5 9-4.5"/></symbol>
  <symbol id="i-comunidad" viewBox="0 0 24 24"><circle cx="9" cy="8.5" r="3.2"/><path d="M3 19.5c.6-3.3 3-5.2 6-5.2s5.4 1.9 6 5.2"/><path d="M15.5 5.6a3.2 3.2 0 0 1 0 5.8M17.5 14.6c1.8.6 3 2.4 3.5 4.9"/></symbol>
  <symbol id="i-youtube" viewBox="0 0 24 24"><path d="M21.2 8.2a2.6 2.6 0 0 0-1.8-1.9C17.8 5.9 12 5.9 12 5.9s-5.8 0-7.4.4a2.6 2.6 0 0 0-1.8 1.9C2.4 9.8 2.4 12 2.4 12s0 2.2.4 3.8a2.6 2.6 0 0 0 1.8 1.9c1.6.4 7.4.4 7.4.4s5.8 0 7.4-.4a2.6 2.6 0 0 0 1.8-1.9c.4-1.6.4-3.8.4-3.8s0-2.2-.4-3.8z"/><path d="M10 9.2v5.6l4.8-2.8z"/></symbol>
  <symbol id="i-instagram" viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="17" height="17" rx="4.5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r=".6"/></symbol>
  <symbol id="i-subir" viewBox="0 0 24 24"><path d="M12 15.5V4M7 8.5 12 3.5l5 5M4.5 14.5v4.5h15v-4.5"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="M4.5 12.5l4.5 4.5L19.5 6.5"/></symbol>
  <symbol id="i-externo" viewBox="0 0 24 24"><path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/></symbol>
  <symbol id="i-brujula" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m15.8 8.2-2.2 5.4-5.4 2.2 2.2-5.4z"/></symbol>
  <symbol id="i-coleccion" viewBox="0 0 24 24"><path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h3.2l2 2H17.5A2.5 2.5 0 0 1 20 8.5v9A2.5 2.5 0 0 1 17.5 20h-11A2.5 2.5 0 0 1 4 17.5z"/></symbol>
  <symbol id="i-impresora" viewBox="0 0 24 24"><path d="M5 4h14v16H5z"/><path d="M8 8h8M12 8v5M10.5 13h3l-1.5 2zM8 17h8"/></symbol>
  <symbol id="i-ayuda" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 0 1 4.9.8c0 1.7-2.4 2.2-2.4 3.7"/><circle cx="12" cy="17.2" r=".6"/></symbol>
  <symbol id="i-plan" viewBox="0 0 24 24"><path d="M12 3.5 14.7 9l6 .9-4.3 4.2 1 6-5.4-2.8-5.4 2.8 1-6L3.3 9.9l6-.9z"/></symbol>
  <symbol id="i-reloj" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/></symbol>
  <symbol id="i-mas" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
  <symbol id="i-basura" viewBox="0 0 24 24"><path d="M4.5 7h15M9.5 7V4.5h5V7M7.5 7l.8 12.5h7.4L16.5 7"/></symbol>
  <symbol id="i-feedback" viewBox="0 0 24 24"><path d="M4 5.5h16v11H9l-5 4z"/><path d="M8 10h8M8 13h5"/></symbol>
  <symbol id="i-calidad" viewBox="0 0 24 24"><path d="M12 3.5 19 6.5v5.5c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6.5z"/><path d="m9 12.2 2.2 2.2 4-4.2"/></symbol>
  <symbol id="i-estrella" viewBox="0 0 24 24"><path d="M12 3.5 14.7 9l6 .9-4.3 4.2 1 6-5.4-2.8-5.4 2.8 1-6L3.3 9.9l6-.9z"/></symbol>
  <symbol id="i-pulgar-arriba" viewBox="0 0 24 24"><path d="M7 11v9H4v-9zM7 11l3.5-7a2 2 0 0 1 3.5 1.3V9h5.2a2 2 0 0 1 2 2.3l-1.2 7A2 2 0 0 1 18 20H7"/></symbol>
  <symbol id="i-pulgar-abajo" viewBox="0 0 24 24"><path d="M7 13V4H4v9zM7 13l3.5 7a2 2 0 0 0 3.5-1.3V15h5.2a2 2 0 0 0 2-2.3l-1.2-7A2 2 0 0 0 18 4H7"/></symbol>
  <symbol id="i-escudo" viewBox="0 0 24 24"><path d="M12 3.5 19 6.5v5.5c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6.5z"/></symbol>
  <symbol id="i-flecha-arriba" viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6"/></symbol>`;

function inyectarSprite() {
  if (document.getElementById("shell-sprite")) return;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.id = "shell-sprite";
  svg.setAttribute("class", "shell-sprite");
  svg.setAttribute("width", "0");
  svg.setAttribute("height", "0");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.innerHTML = SPRITE_SVG;
  document.body.prepend(svg);
}

// ------------------------------------------------------------------ Toast
let toastTimer = 0;
export function mostrarToast(texto, tipo = "ok") {
  let el = document.querySelector('[data-testid="toast"]');
  if (!el) {
    el = document.createElement("div");
    el.dataset.testid = "toast";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    document.body.appendChild(el);
  }
  const acento = tipo === "error" ? "border-error text-error-text"
    : tipo === "info" ? "border-info text-info-text"
      : "border-success text-text";
  el.className = `fixed bottom-20 md:bottom-6 right-4 md:right-6 z-50 max-w-sm px-4 py-3 rounded-md border bg-panel text-sm font-medium flex items-center gap-2 ${acento}`;
  el.innerHTML = `${ico(tipo === "error" ? "cerrar" : "check", "w-4 h-4 shrink-0")}<span>${esc(texto)}</span>`;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 3500);
}

// ------------------------------------------------------------------ Modales Planes y Ayuda (autocontenidos, sin depender de home.css)
function crearModalPlanes(paginaActiva, base) {
  if (document.getElementById("modal-planes")) return document.getElementById("modal-planes");
  const hrefGratis = paginaActiva === "explorar" && document.getElementById("herramientas")
    ? "#herramientas"
    : resolverHrefShell("herramientas.html#herramientas", base);
  const d = document.createElement("dialog");
  d.className = "modal";
  d.id = "modal-planes";
  d.dataset.testid = "modal-planes";
  d.setAttribute("aria-labelledby", "h-planes");
  d.innerHTML = `
    <div class="modal-box max-w-4xl w-[94vw] max-h-[90vh] overflow-y-auto p-6">
      <button type="button" class="modal-x focus-ring" aria-label="Cerrar" data-i18n-aria="common.close" data-close>×</button>
      <h2 id="h-planes" class="text-2xl font-bold text-text m-0" data-i18n="home.plans_h2">Gratis o Premium</h2>
      <p class="text-sm text-text-muted mt-1 mb-5 max-w-2xl" data-i18n="home.plans_sub">Las herramientas son las mismas. Gratis bajás ${LIMITE_DIARIO} archivos por día en cada una; Premium es para la gente de la comunidad que produce más.</p>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <article class="flex flex-col gap-3 p-5 rounded-lg border border-border bg-input" data-testid="plan-gratis" aria-labelledby="h-plan-gratis">
          <h3 id="h-plan-gratis" class="text-xl font-bold text-text m-0" data-i18n="home.plan_free_h3">Gratis</h3>
          <p class="text-sm text-text-muted m-0" data-i18n="home.plan_free_txt">Para diseñar, ver en 3D y bajar tus archivos.</p>
          <ul class="list-none p-0 m-0 divide-y divide-border flex-1 text-sm text-text">
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n="home.plan_free_1">Todas las herramientas, con vista 3D, foto y vista capa por capa</span></li>
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_free_2"><strong>${LIMITE_DIARIO} descargas por día en cada herramienta</strong> (3MF o STL) con tu cuenta gratis; se renuevan a las 00:00</span></li>
            <li class="flex items-start gap-2.5 py-2.5 text-text-muted">${ico("cerrar", "w-4 h-4 shrink-0 mt-0.5 text-text-muted")}<span data-i18n="home.plan_free_3">Sin colección: los diseños no se guardan en tu cuenta</span></li>
            <li class="flex items-start gap-2.5 py-2.5 text-text-muted">${ico("cerrar", "w-4 h-4 shrink-0 mt-0.5 text-text-muted")}<span data-i18n="home.plan_free_4">Las piezas salen con la marca de agua</span></li>
            <li class="flex items-start gap-2.5 py-2.5 text-text-muted">${ico("cerrar", "w-4 h-4 shrink-0 mt-0.5 text-text-muted")}<span data-i18n="home.plan_free_5">Sin render ni PDF con consideraciones para clientes</span></li>
          </ul>
          <a class="mt-auto inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2.5 rounded-md border border-border bg-panel text-text font-semibold text-sm no-underline hover:bg-hover focus-ring" href="${hrefGratis}" id="tb-plan-gratis-cta" data-testid="plan-gratis-cta">Empezar gratis${ico("flecha", "w-4 h-4")}</a>
        </article>
        <article class="flex flex-col gap-3 p-5 rounded-lg border border-primary bg-primary-soft" data-testid="plan-premium" aria-labelledby="h-plan-premium">
          <h3 id="h-plan-premium" class="text-xl font-bold text-text m-0 flex items-center gap-2">Premium <span class="font-semibold text-[11px] px-2 py-0.5 border border-border rounded-sm bg-panel text-text" data-i18n="shell.community">Comunidad</span></h3>
          <p class="text-sm text-text-muted m-0" data-i18n="home.plan_prem_txt">Todo lo del plan gratis, y además:</p>
          <ul class="list-none p-0 m-0 divide-y divide-border flex-1 text-sm text-text">
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_prem_1"><strong>Descargas sin límite</strong>: todos los archivos que necesites, todos los días, en todas las herramientas.</span></li>
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_prem_2"><strong>Tu colección</strong>: guardás hasta 5 diseños por herramienta en tu cuenta (con su nombre y su foto) y los volvés a abrir cuando quieras.</span></li>
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_prem_3"><strong>Sin marca de agua</strong>: sacás la marca de tus piezas o ponés la tuya.</span></li>
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_prem_4"><strong>Render y PDF con consideraciones</strong>: en cada herramienta, la foto de tu pieza y un PDF con cómo imprimirla, para mandarle a tu cliente.</span></li>
            <li class="flex items-start gap-2.5 py-2.5">${ico("check", "w-4 h-4 shrink-0 mt-0.5 text-primary-text")}<span data-i18n-html="home.plan_prem_5"><strong>Actualizaciones más directas</strong>: las novedades y mejoras de las herramientas te llegan primero.</span></li>
          </ul>
          <a class="mt-auto inline-flex items-center justify-center gap-2 min-h-[44px] px-4 py-2.5 rounded-md bg-primary text-on-primary font-semibold text-sm no-underline hover:bg-primary-hover focus-ring" href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer" data-testid="plan-premium-cta"><span data-i18n="home.plan_prem_cta">Quiero Premium</span>${ico("flecha", "w-4 h-4")}<span class="sr-only" data-i18n="home.ig_sr"> (abre Instagram en otra pestaña)</span></a>
          <p class="text-xs text-text-muted m-0" data-i18n="home.plan_prem_note">Escribinos por Instagram y te contamos cómo sumarte.</p>
        </article>
      </div>
      <p class="text-sm text-text-muted mt-4 mb-0" data-testid="planes-uso" data-i18n-html="home.plans_use">Los dos planes son para <strong>uso personal</strong>: Premium no incluye permiso para vender piezas.
        ¿Querés usarlo para tu negocio? <a href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer" data-testid="planes-uso-comercial" class="text-primary-text underline">Consultar uso comercial<span class="sr-only"> (abre Instagram en otra pestaña)</span></a> · <a href="licencia.html" class="text-primary-text underline">Ver la licencia</a></p>
    </div>`;
  document.body.appendChild(d);

  const cta = d.querySelector("#tb-plan-gratis-cta");
  let registro = false;
  const pintarCtaGratis = () => {
    if (cta.firstChild) cta.firstChild.textContent = t(registro ? "home.plan_free_cta_signup" : "home.plan_free_cta_start");
  };
  onAuth((a) => {
    registro = a.configured && !a.user;
    pintarCtaGratis();
  });
  onLang(pintarCtaGratis);
  cta.addEventListener("click", (e) => {
    if (registro) {
      e.preventDefault();
      d.close();
      openLogin(t("home.plan_free_login_why"), "up");
      return;
    }
    if (document.getElementById("herramientas")) {
      d.close();
    }
  });
  return d;
}

function crearModalAyuda() {
  if (document.getElementById("modal-ayuda")) return document.getElementById("modal-ayuda");
  const d = document.createElement("dialog");
  d.className = "modal";
  d.id = "modal-ayuda";
  d.dataset.testid = "modal-ayuda";
  d.setAttribute("aria-labelledby", "h-ayuda");
  d.innerHTML = `
    <div class="modal-box max-w-3xl w-[94vw] max-h-[90vh] overflow-y-auto p-6">
      <button type="button" class="modal-x focus-ring" aria-label="Cerrar" data-i18n-aria="common.close" data-close>×</button>
      <h2 id="h-ayuda" class="text-2xl font-bold text-text m-0" data-i18n="shell.help_title">Ayuda y cómo funciona</h2>
      <ol class="mt-4 mb-5 grid gap-3 list-none p-0">
        <li class="flex items-start gap-3 p-3 rounded-md border border-border bg-input">
          <span class="w-8 h-8 rounded-md border border-border bg-panel font-mono font-bold text-sm flex items-center justify-center shrink-0 text-primary-text" aria-hidden="true">1</span>
          <div><h3 class="text-sm font-semibold text-text m-0" data-i18n="home.how_1_h3">Elegí qué crear</h3><p class="text-sm text-text-muted mt-1 mb-0" data-i18n="home.how_1_p">Un llavero con tu logo, una maceta, un topper… Probá sin cuenta.</p></div>
        </li>
        <li class="flex items-start gap-3 p-3 rounded-md border border-border bg-input">
          <span class="w-8 h-8 rounded-md border border-border bg-panel font-mono font-bold text-sm flex items-center justify-center shrink-0 text-primary-text" aria-hidden="true">2</span>
          <div><h3 class="text-sm font-semibold text-text m-0" data-i18n="home.how_2_h3">Personalizalo</h3><p class="text-sm text-text-muted mt-1 mb-0" data-i18n="home.how_2_p">Subí tu imagen o escribí el texto, elegí forma, tamaño y colores. Lo ves en 3D al instante, y todo se procesa en tu dispositivo.</p></div>
        </li>
        <li class="flex items-start gap-3 p-3 rounded-md border border-border bg-input">
          <span class="w-8 h-8 rounded-md border border-border bg-panel font-mono font-bold text-sm flex items-center justify-center shrink-0 text-primary-text" aria-hidden="true">3</span>
          <div><h3 class="text-sm font-semibold text-text m-0" data-i18n="home.how_3_h3">Descargá el archivo</h3><p class="text-sm text-text-muted mt-1 mb-0" data-i18n="home.how_3_p">Bajás el 3MF o el STL para tu impresora 3D. Para descargar, ingresás gratis.</p></div>
        </li>
      </ol>
      <div class="grid gap-2" data-testid="faq">
        <details class="rounded-md border border-border bg-input">
          <summary class="min-h-[48px] px-4 py-3 flex items-center font-semibold text-sm text-text cursor-pointer" data-i18n="home.faq_1_q">¿Qué archivo me conviene descargar?</summary>
          <p class="m-0 px-4 pb-4 pt-2 text-sm text-text-muted border-t border-border" data-i18n-html="home.faq_1_a"><strong>3MF</strong> si usás Bambu Studio u Orca: trae cada color como una parte, lista para asignar a tu AMS. <strong>STL</strong> si tu laminador no abre 3MF: sale un archivo por color. En los dos casos la impresión la preparás vos en el laminador.</p>
        </details>
        <details class="rounded-md border border-border bg-input">
          <summary class="min-h-[48px] px-4 py-3 flex items-center font-semibold text-sm text-text cursor-pointer" data-i18n="home.faq_2_q">No tengo impresora 3D, ¿qué hago?</summary>
          <p class="m-0 px-4 pb-4 pt-2 text-sm text-text-muted border-t border-border" data-i18n-html="home.faq_2_a">Podés diseñar igual y llevar el archivo a un taller o a alguien con impresora 3D: pasale el 3MF o los STL. Antes de mandarlo, fijate que las <a href="licencia.html" class="text-primary-text underline">condiciones de uso</a> permiten imprimirlo solo para uso personal.</p>
        </details>
        <details class="rounded-md border border-border bg-input">
          <summary class="min-h-[48px] px-4 py-3 flex items-center font-semibold text-sm text-text cursor-pointer" data-i18n="home.faq_3_q">¿Puedo vender lo que imprimo?</summary>
          <p class="m-0 px-4 pb-4 pt-2 text-sm text-text-muted border-t border-border" data-i18n-html="home.faq_3_a">Las descargas son para uso personal. Para usarlas en tu negocio o vender piezas, <a href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer" class="text-primary-text underline">consultanos el uso comercial<span class="sr-only"> (abre Instagram en otra pestaña)</span></a>.</p>
        </details>
        <details class="rounded-md border border-border bg-input">
          <summary class="min-h-[48px] px-4 py-3 flex items-center font-semibold text-sm text-text cursor-pointer" data-i18n="home.faq_4_q">¿Mi logo se sube a algún lado?</summary>
          <p class="m-0 px-4 pb-4 pt-2 text-sm text-text-muted border-t border-border" data-i18n-html="home.faq_4_a">No. Las imágenes y los textos se procesan en tu dispositivo. Solo se guarda algo en tu cuenta si vos elegís guardarlo en tu colección.</p>
        </details>
        <details class="rounded-md border border-border bg-input">
          <summary class="min-h-[48px] px-4 py-3 flex items-center font-semibold text-sm text-text cursor-pointer" data-i18n="home.faq_5_q">¿Cuántas descargas tengo?</summary>
          <p class="m-0 px-4 pb-4 pt-2 text-sm text-text-muted border-t border-border" data-i18n-html="home.faq_5_a">Con la cuenta gratis, <span data-limite>${LIMITE_DIARIO}</span> descargas por día en cada herramienta; con Premium, sin límite. Ver un diseño o abrir el resumen no gasta descargas.</p>
        </details>
      </div>
      <div class="mt-5 flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-border">
        <a class="inline-flex items-center gap-2 min-h-[44px] px-4 py-2 rounded-md border border-border bg-input text-text font-semibold text-sm no-underline hover:bg-hover focus-ring" href="https://www.youtube.com/@TecnoBearARG/videos" target="_blank" rel="noopener noreferrer" data-testid="cta-tutoriales">
          ${ico("play", "w-4 h-4")}<span data-i18n="home.how_cta">Ver tutoriales</span><span class="sr-only" data-i18n="home.yt_sr"> en YouTube (abre en otra pestaña)</span></a>
        <p class="text-xs text-text-muted m-0">
          <a href="licencia.html" class="text-primary-text underline" data-i18n="home.license">Licencia</a> ·
          <a href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer" class="text-primary-text underline">@elmotorcito3d</a>
        </p>
      </div>
    </div>`;
  document.body.appendChild(d);
  return d;
}

function enlazarDialogo(dlg) {
  dlg.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dlg.close()));
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
}

// ------------------------------------------------------------------ Recientes y Plan
function pintarRecientes(host, base = BASE_AUTO) {
  if (!host) return;
  const lista = leerRecientes().map((r) => POR_ID[r.id]).filter(Boolean);
  if (!lista.length) {
    host.hidden = true;
    host.innerHTML = "";
    return;
  }
  host.hidden = false;
  host.innerHTML = `
    <p class="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-text-muted" data-i18n="shell.recent">${esc(t("shell.recent"))}</p>
    <div class="grid gap-0.5">
      ${lista.map((h) => {
        const k = `tool.${h.id}`;
        const label = t(k) !== k ? t(k) : (h.corto || h.nombre);
        return `
        <a href="${esc(resolverHrefShell(h.ruta, base))}" data-reciente-id="${h.id}"
          class="flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs font-medium text-text-muted hover:text-text hover:bg-hover no-underline transition-colors focus-ring">
          ${ico("reloj", "w-3.5 h-3.5 shrink-0")}
          <span class="truncate">${esc(label)}</span>
        </a>`;
      }).join("")}
    </div>`;
}

function actualizarWidgetPlan(widget, auth) {
  if (!widget || !auth) return;
  if (!auth.configured) {
    widget.hidden = true;
    return;
  }
  widget.hidden = false;
  if (!auth.user) {
    widget.innerHTML = `
      <div class="p-3 rounded-md border border-border bg-input grid gap-2">
        <p class="text-xs font-semibold text-text m-0">${esc(t("shell.plan_free_title"))}</p>
        <p class="text-xs text-text-muted m-0">${esc(t("shell.plan_daily_limit", { n: LIMITE_DIARIO }))}</p>
        <button type="button" data-abrir-modal="planes"
          class="w-full px-3 py-1.5 rounded-md bg-primary text-on-primary text-xs font-semibold border-0 cursor-pointer hover:bg-primary-hover focus-ring">
          ${esc(t("premium.see_plans"))}
        </button>
      </div>`;
    return;
  }
  if (auth.perms.premium) {
    widget.innerHTML = `
      <div class="p-3 rounded-md border border-primary-soft bg-primary-soft grid gap-1">
        <span class="inline-flex items-center gap-1.5 text-xs font-semibold text-primary-text">
          ${ico("plan", "w-3.5 h-3.5")}${esc(t("shell.plan_pro_unlimited"))}
        </span>
      </div>`;
    return;
  }
  widget.innerHTML = `
    <div class="p-3 rounded-md border border-border bg-input grid gap-1.5">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-semibold text-text">${esc(t("home.plan_free_h3"))}</span>
        <span class="font-mono text-[11px] text-text-muted tabular-nums">${esc(t("shell.plan_daily_limit", { n: LIMITE_DIARIO }))}</span>
      </div>
      <p class="text-[11px] text-text-muted m-0" data-plan-detalle>${esc(t("shell.plan_checking_today"))}</p>
    </div>`;
  const detalle = widget.querySelector("[data-plan-detalle]");
  cuposDeHoy().then((conteo) => {
    if (!detalle || !detalle.isConnected) return;
    const entradas = Object.entries(conteo).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);
    if (!entradas.length) {
      detalle.textContent = t("shell.plan_zero_today");
      return;
    }
    const [topId, topN] = entradas[0];
    const k = `tool.${topId}`;
    const nombre = t(k) !== k ? t(k) : ((POR_ID[topId] && (POR_ID[topId].corto || POR_ID[topId].nombre)) || topId);
    const pct = Math.min(100, Math.round((topN / LIMITE_DIARIO) * 100));
    detalle.innerHTML = `
      <span class="block font-mono tabular-nums text-text">${esc(t("shell.plan_used_today", { nombre, n: topN, limite: LIMITE_DIARIO }))}</span>
      <span class="mt-1 block h-1.5 w-full rounded-full bg-border overflow-hidden">
        <span class="block h-full rounded-full bg-primary" style="width:${pct}%"></span>
      </span>`;
  }).catch(() => {
    if (detalle && detalle.isConnected) detalle.textContent = t("shell.plan_quota_unavail");
  });
}

// ------------------------------------------------------------------ Shell principal
export function montarShell({
  paginaActiva = "explorar",
  placeholderBuscar = "Buscar productos: llavero, maceta, topper…",
  valorBuscar = "",
  onBuscar = null,
  onNuevo = null,
  ctaTexto = "Nuevo diseño",
  ctaI18nKey = "shell.new_design",
  ctaHref = "logo.html",
  base = null,
  // WEB-046 (antes WEB-044, sólo en la home): la navegación (la barra lateral, el menú del celular y la
  // barra de abajo) se habilita con la sesión iniciada; sin sesión los generadores se usan igual y
  // arriba queda el logo con la recomendación de ingresar. Sin cuentas configuradas, va siempre.
  navSoloConCuenta = true,
  railSoloConCuenta = null,                     // nombre viejo de la opción
} = {}) {
  inyectarSprite();
  const soloConCuenta = railSoloConCuenta ?? navSoloConCuenta;
  const railConCuenta = (conCuenta) => {
    if (!soloConCuenta) return;
    document.body.classList.toggle("sin-nav", !conCuenta);
  };
  railConCuenta(false);                         // hasta saber si hay sesión: sin navegación (no parpadea al visitante)

  const baseHref = base === null ? BASE_AUTO : base;
  const rail = document.getElementById("shell-rail");
  const topbar = document.getElementById("shell-topbar");
  const drawer = document.getElementById("shell-drawer");
  const bottom = document.getElementById("shell-bottom");

  const clsNav = (activo) => activo
    ? "flex items-center gap-2.5 px-3 py-2.5 min-h-[44px] rounded-md text-sm font-semibold bg-primary-soft text-primary-text no-underline focus-ring"
    : "flex items-center gap-2.5 px-3 py-2.5 min-h-[44px] rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover no-underline transition-colors focus-ring";
  const attrActivo = (activo) => (activo ? ' aria-current="page"' : "");

  if (rail) {
    rail.dataset.testid = "shell-rail";
    rail.className = "shell-rail hidden md:flex md:flex-col w-60 sticky top-0 h-screen shrink-0 border-r border-border bg-panel p-4 gap-5 overflow-y-auto";
    rail.innerHTML = `
      <a href="${esc(resolverHrefShell("./", baseHref))}" class="flex items-center gap-2.5 no-underline text-text focus-ring rounded-md px-1 py-0.5" aria-label="El Motorcito, inicio" data-i18n-aria="nav.home_aria">
        <span class="tb-iso marca-iso" aria-hidden="true" data-shell-logo="rail"></span>
        <span class="tb-marca-txt font-bold text-base tracking-tight">El Motorcito</span>
        <span class="ml-auto font-mono text-[11px] px-1.5 py-0.5 rounded-sm border border-border bg-input text-text-muted">App</span>
      </a>
      <nav class="grid gap-1" aria-label="Principal" data-i18n-aria="home.nav_aria">
        <a href="${esc(resolverHrefShell("herramientas.html", baseHref))}" data-testid="nav-explorar" class="${clsNav(paginaActiva === "explorar")}"${attrActivo(paginaActiva === "explorar")}>${ico("brujula")}<span data-i18n="nav.explore">Explorar</span></a>
        <a href="${esc(resolverHrefShell("colecciones.html", baseHref))}" data-testid="nav-colecciones" class="${clsNav(paginaActiva === "colecciones")}"${attrActivo(paginaActiva === "colecciones")}>${ico("coleccion")}<span data-i18n="nav.collections">Mis Colecciones</span></a>
        <a href="${esc(resolverHrefShell("taller.html", baseHref))}" data-testid="nav-taller" class="${clsNav(paginaActiva === "taller")}"${attrActivo(paginaActiva === "taller")}>${ico("cubo")}<span data-i18n="nav.taller">Taller 3D</span></a>
        <a href="${esc(resolverHrefShell("makes.html", baseHref))}" data-testid="nav-makes" class="${clsNav(paginaActiva === "makes")}"${attrActivo(paginaActiva === "makes")}>${ico("comunidad")}<span data-i18n="nav.makes">Makes de la comunidad</span></a>
        <div class="solo-admin">
          <a href="${esc(resolverHrefShell("calidad/", baseHref))}" data-testid="link-calidad" class="${clsNav(paginaActiva === "calidad")}"${attrActivo(paginaActiva === "calidad")}>${ico("calidad")}<span data-i18n="nav.quality">Calidad</span></a>
        </div>
      </nav>
      <div class="grid gap-1 pt-3 border-t border-border">
        <button type="button" data-testid="nav-planes" data-abrir-modal="planes"
          class="flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover bg-transparent border-0 text-left cursor-pointer focus-ring">
          ${ico("plan")}<span data-i18n="home.nav_plans">Planes</span>
        </button>
        <button type="button" data-testid="nav-ayuda" data-abrir-modal="ayuda"
          class="flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover bg-transparent border-0 text-left cursor-pointer focus-ring">
          ${ico("ayuda")}<span data-i18n="home.nav_help">Ayuda</span>
        </button>
        <a href="https://www.youtube.com/@TecnoBearARG" target="_blank" rel="noopener noreferrer"
          class="flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover no-underline focus-ring">
          ${ico("youtube")}<span data-i18n="home.nav_tutorials">Tutoriales</span><span class="sr-only" data-i18n="home.nav_tutorials_sr"> en YouTube (abre en otra pestaña)</span>
        </a>
      </div>
      <div data-testid="shell-recientes" class="pt-3 border-t border-border"></div>
      <div class="mt-auto grid gap-3">
        <div data-testid="widget-plan" hidden></div>
        <div data-shell-perfil-nota hidden class="flex items-center justify-between gap-2 px-2.5 py-2 rounded-md border border-border bg-input text-xs">
          <span class="truncate text-text-muted" data-shell-perfil-imp></span>
          <button type="button" data-shell-ir-perfil data-i18n="auth.my_profile" class="text-primary-text font-semibold bg-transparent border-0 p-0 cursor-pointer shrink-0 focus-ring">Mi perfil</button>
        </div>
      </div>`;
  }

  const ctaKey = ctaI18nKey && (ctaTexto === "Nuevo diseño" || ctaI18nKey !== "shell.new_design") ? ctaI18nKey : "";
  const ctaAttr = ctaKey ? ` data-i18n="${esc(ctaKey)}"` : "";
  const ctaAriaAttr = ctaKey ? ` data-i18n-aria="${esc(ctaKey)}" data-i18n-title="${esc(ctaKey)}"` : "";
  const ctaHrefResuelto = resolverHrefShell(ctaHref, baseHref);
  const ariaDescBuscar = document.getElementById("tb-n-txt-largo") ? ' aria-describedby="tb-n-txt-largo"' : "";

  if (topbar) {
    topbar.dataset.testid = "shell-topbar";
    topbar.className = "shell-topbar sticky top-0 z-30 w-full max-w-full min-w-0 border-b border-border bg-panel px-3 lg:px-6 py-2 md:py-0 md:min-h-[56px] flex flex-wrap md:flex-nowrap items-center gap-1.5 lg:gap-3";
    topbar.innerHTML = `
      <button type="button" data-testid="btn-menu" aria-expanded="false" aria-controls="shell-drawer" aria-label="Abrir menú" data-i18n-aria="home.menu_open"
        class="md:hidden inline-flex items-center justify-center w-11 h-11 rounded-md border border-border bg-input text-text cursor-pointer shrink-0 focus-ring">
        ${ico("menu")}
      </button>
      <a href="${esc(resolverHrefShell("./", baseHref))}" data-shell-marca-top data-testid="topbar-marca" class="md:hidden flex items-center justify-center sm:justify-start gap-2 min-w-[44px] sm:min-w-0 min-h-[44px] no-underline text-text mr-auto focus-ring rounded-md" aria-label="El Motorcito, inicio" data-i18n-aria="nav.home_aria">
        <span class="tb-iso marca-iso w-7 h-7 shrink-0" aria-hidden="true" data-shell-logo="topbar"></span>
        <span class="tb-marca-txt hidden sm:inline font-bold text-sm tracking-tight truncate">El Motorcito</span>
      </a>
      <label class="order-last w-full md:order-none md:w-auto md:flex-1 md:min-w-0 md:max-w-md relative flex items-center">
        <span class="sr-only" data-i18n="home.search_sr">Buscar productos</span>
        <span class="absolute left-3 inset-y-0 flex items-center text-text-muted pointer-events-none">${ico("lupa", "w-4 h-4")}</span>
        <input type="search" id="tb-q" data-testid="buscar" autocomplete="off"
          placeholder="${esc(placeholderBuscar)}" value="${esc(valorBuscar)}" data-i18n-placeholder="home.search_ph"${ariaDescBuscar}
          class="w-full min-w-0 min-h-[44px] pl-9 pr-3 lg:pr-12 rounded-md border border-border bg-input text-text text-sm placeholder:text-text-muted focus-ring">
        <kbd class="hidden lg:inline-flex items-center px-1.5 py-0.5 rounded-sm border border-border bg-panel font-mono text-[11px] text-text-muted absolute right-2.5 inset-y-0 my-auto h-5 pointer-events-none" aria-hidden="true">⌘K</kbd>
      </label>
      <div class="hidden md:flex items-center gap-1.5 lg:gap-2 shrink-0 ml-auto">
        <label class="sr-only" for="shell-impresora" data-i18n="auth.printer">Tu impresora 3D</label>
        <select id="shell-impresora" data-testid="selector-impresora" aria-label="Tu impresora 3D" data-i18n-aria="auth.printer"
          class="min-h-[38px] w-[118px] lg:w-[170px] xl:w-[190px] min-w-0 px-2 rounded-md border border-border bg-input text-text text-xs font-medium focus-ring">
          <option value="" data-i18n="shell.printer_placeholder">Elegir impresora…</option>
          ${IMPRESORAS.map((imp) => `<option value="${esc(imp)}">${esc(imp)}</option>`).join("")}
        </select>
        <a href="${esc(ctaHrefResuelto)}" data-testid="cta-nuevo" aria-label="${esc(ctaTexto)}" title="${esc(ctaTexto)}"${ctaAriaAttr}
          class="inline-flex items-center justify-center gap-1.5 min-h-[38px] px-2.5 lg:px-3.5 rounded-md bg-primary text-on-primary text-xs font-semibold no-underline hover:bg-primary-hover shrink-0 focus-ring">
          ${ico("mas", "w-4 h-4")}<span class="hidden lg:inline"${ctaAttr}>${esc(ctaTexto)}</span>
        </a>
      </div>
      <div class="flex items-center gap-1.5 lg:gap-2 shrink-0">
        <button type="button" data-testid="btn-feedback" hidden aria-label="Enviar feedback" title="Enviar feedback" data-i18n-aria="fb.btn_aria" data-i18n-title="fb.btn_aria"
          class="inline-flex items-center justify-center min-w-[44px] min-h-[44px] px-2 rounded-md border border-border bg-input text-text cursor-pointer hover:border-primary-text hover:text-primary-text focus-ring">
          ${ico("feedback", "w-4 h-4")}
        </button>
        <span id="shell-tema" class="inline-flex items-center"></span>
        <span id="account" class="account"></span>
      </div>`;
  }

  // Sincroniza data-testid="logo-nav" en el único isotipo visible según breakpoint md (768px)
  const mqDesktop = matchMedia("(min-width: 768px)");
  const sincronizarLogoTestId = () => {
    const logoRail = rail ? rail.querySelector('[data-shell-logo="rail"]') : null;
    const logoTopbar = topbar ? topbar.querySelector('[data-shell-logo="topbar"]') : null;
    if (mqDesktop.matches && logoRail) {
      logoRail.dataset.testid = "logo-nav";
      if (logoTopbar) delete logoTopbar.dataset.testid;
    } else if (logoTopbar) {
      logoTopbar.dataset.testid = "logo-nav";
      if (logoRail) delete logoRail.dataset.testid;
    } else if (logoRail) {
      logoRail.dataset.testid = "logo-nav";
    }
  };
  sincronizarLogoTestId();
  mqDesktop.addEventListener("change", sincronizarLogoTestId);

  if (drawer) {
    drawer.dataset.testid = "shell-drawer";
    drawer.hidden = true;
    drawer.className = "shell-drawer fixed inset-0 z-50 md:hidden";
    drawer.innerHTML = `
      <div data-drawer-fondo class="fixed inset-0 bg-canvas opacity-80"></div>
      <aside class="relative z-10 w-72 max-w-[85vw] h-full bg-panel border-r border-border p-4 flex flex-col gap-4 overflow-y-auto" aria-label="Menú móvil" data-i18n-aria="home.mobile_nav_aria">
        <div class="flex items-center justify-between gap-2">
          <span class="font-bold text-base text-text">El Motorcito</span>
          <button type="button" data-drawer-cerrar aria-label="Cerrar menú" data-i18n-aria="home.menu_close"
            class="inline-flex items-center justify-center w-11 h-11 rounded-md border border-border bg-input text-text cursor-pointer focus-ring">
            ${ico("cerrar")}
          </button>
        </div>
        <nav class="grid gap-1" aria-label="Menú móvil" data-i18n-aria="home.mobile_nav_aria">
          <a href="${esc(resolverHrefShell("herramientas.html", baseHref))}" data-testid="drawer-explorar" class="${clsNav(paginaActiva === "explorar")}"${attrActivo(paginaActiva === "explorar")}>${ico("brujula")}<span data-i18n="nav.explore">Explorar</span></a>
          <a href="${esc(resolverHrefShell("colecciones.html", baseHref))}" data-testid="drawer-colecciones" class="${clsNav(paginaActiva === "colecciones")}"${attrActivo(paginaActiva === "colecciones")}>${ico("coleccion")}<span data-i18n="nav.collections">Mis Colecciones</span></a>
          <a href="${esc(resolverHrefShell("taller.html", baseHref))}" data-testid="drawer-taller" class="${clsNav(paginaActiva === "taller")}"${attrActivo(paginaActiva === "taller")}>${ico("cubo")}<span data-i18n="nav.taller">Taller 3D</span></a>
          <a href="${esc(resolverHrefShell("makes.html", baseHref))}" data-testid="drawer-makes" class="${clsNav(paginaActiva === "makes")}"${attrActivo(paginaActiva === "makes")}>${ico("comunidad")}<span data-i18n="nav.makes">Makes de la comunidad</span></a>
          <div class="solo-admin">
            <a href="${esc(resolverHrefShell("calidad/", baseHref))}" data-testid="drawer-calidad" class="${clsNav(paginaActiva === "calidad")}"${attrActivo(paginaActiva === "calidad")}>${ico("calidad")}<span data-i18n="nav.quality">Calidad</span></a>
          </div>
          <button type="button" data-testid="drawer-planes" data-abrir-modal="planes"
            class="flex items-center gap-2.5 px-3 py-2.5 min-h-[44px] rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover bg-transparent border-0 text-left cursor-pointer focus-ring">
            ${ico("plan")}<span data-i18n="home.nav_plans">Planes</span>
          </button>
          <button type="button" data-testid="drawer-ayuda" data-abrir-modal="ayuda"
            class="flex items-center gap-2.5 px-3 py-2.5 min-h-[44px] rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover bg-transparent border-0 text-left cursor-pointer focus-ring">
            ${ico("ayuda")}<span data-i18n="home.nav_help">Ayuda</span>
          </button>
          <a href="https://www.youtube.com/@TecnoBearARG" target="_blank" rel="noopener noreferrer"
            class="flex items-center gap-2.5 px-3 py-2.5 min-h-[44px] rounded-md text-sm font-medium text-text-muted hover:text-text hover:bg-hover no-underline focus-ring">
            ${ico("youtube")}<span data-i18n="home.nav_tutorials">Tutoriales</span>
          </a>
        </nav>
        <div class="mt-auto pt-3 border-t border-border grid gap-2">
          <a href="${esc(ctaHrefResuelto)}" data-drawer-cta class="inline-flex items-center justify-center gap-2 min-h-[44px] px-4 rounded-md bg-primary text-on-primary text-sm font-semibold no-underline focus-ring">
            ${ico("mas", "w-4 h-4")}<span${ctaAttr}>${esc(ctaTexto)}</span>
          </a>
        </div>
      </aside>`;
  }

  if (bottom) {
    bottom.dataset.testid = "shell-bottom";
    bottom.className = "shell-bottom md:hidden fixed bottom-0 inset-x-0 z-30 border-t border-border bg-panel px-1 pt-1 pb-[max(0.25rem,env(safe-area-inset-bottom))] grid grid-cols-5 gap-0.5";
    const clsBot = (activo) => activo
      ? "flex flex-col items-center justify-center px-0.5 min-w-[44px] min-h-[48px] rounded-md text-[10px] leading-tight font-semibold text-primary-text bg-primary-soft no-underline focus-ring"
      : "flex flex-col items-center justify-center px-0.5 min-w-[44px] min-h-[48px] rounded-md text-[10px] leading-tight font-medium text-text-muted hover:text-text bg-transparent border-0 cursor-pointer no-underline focus-ring";
    bottom.innerHTML = `
      <a href="${esc(resolverHrefShell("herramientas.html", baseHref))}" data-testid="bottom-explorar" class="${clsBot(paginaActiva === "explorar")}"${attrActivo(paginaActiva === "explorar")}>${ico("brujula", "w-5 h-5")}<span class="truncate max-w-full" data-i18n="nav.explore">Explorar</span></a>
      <a href="${esc(resolverHrefShell("colecciones.html", baseHref))}" data-testid="bottom-colecciones" class="${clsBot(paginaActiva === "colecciones")}"${attrActivo(paginaActiva === "colecciones")}>${ico("coleccion", "w-5 h-5")}<span class="truncate max-w-full" data-i18n="nav.collections_short">Colecciones</span></a>
      <a href="${esc(resolverHrefShell("makes.html", baseHref))}" data-testid="bottom-makes" class="${clsBot(paginaActiva === "makes")}"${attrActivo(paginaActiva === "makes")}>${ico("comunidad", "w-5 h-5")}<span class="truncate max-w-full" data-i18n="nav.makes_short">Makes</span></a>
      <button type="button" data-testid="bottom-planes" data-abrir-modal="planes" class="${clsBot(false)}">${ico("plan", "w-5 h-5")}<span class="truncate max-w-full" data-i18n="home.nav_plans">Planes</span></button>
      <button type="button" data-testid="bottom-ayuda" data-abrir-modal="ayuda" class="${clsBot(false)}">${ico("ayuda", "w-5 h-5")}<span class="truncate max-w-full" data-i18n="home.nav_help">Ayuda</span></button>`;
  }

  // Modales compartidos y deep-links
  const modalPlanes = crearModalPlanes(paginaActiva, baseHref);
  const modalAyuda = crearModalAyuda();
  enlazarDialogo(modalPlanes);
  enlazarDialogo(modalAyuda);

  const abrirModal = (cual, disparador = null, limpiarHash = false) => {
    const dlg = cual === "planes" ? modalPlanes : modalAyuda;
    if (dlg.open) return;
    dlg.showModal();
    dlg.addEventListener("close", () => {
      if (limpiarHash && ["#planes", "#ayuda", "#como-funciona"].includes(location.hash)) {
        history.replaceState(null, "", location.pathname + location.search);
      }
      if (disparador && disparador.isConnected) disparador.focus();
    }, { once: true });
  };

  const revisarHash = () => {
    if (location.hash === "#planes") abrirModal("planes", null, true);
    else if (location.hash === "#ayuda" || location.hash === "#como-funciona") abrirModal("ayuda", null, true);
  };
  revisarHash();
  addEventListener("hashchange", revisarHash);

  document.addEventListener("click", (e) => {
    const btnModal = e.target.closest("[data-abrir-modal]");
    if (btnModal) {
      e.preventDefault();
      abrirModal(btnModal.dataset.abrirModal, btnModal);
      return;
    }
    const enlaceHash = e.target.closest('a[href="#planes"], a[href="#ayuda"], a[href="#como-funciona"]');
    if (enlaceHash) {
      e.preventDefault();
      const h = enlaceHash.getAttribute("href");
      abrirModal(h === "#planes" ? "planes" : "ayuda", enlaceHash);
    }
  });

  // Cuenta + tema + feedback único en topbar
  const accountHost = document.getElementById("account");
  const themeHost = document.getElementById("shell-tema");
  if (accountHost) {
    mountAccount(accountHost, { themeHost, sinBotonFeedbackFlotante: true });
  }

  const btnFeedback = topbar ? topbar.querySelector('[data-testid="btn-feedback"]') : null;
  if (btnFeedback) {
    btnFeedback.addEventListener("click", () => abrirFeedback());
  }

  // Selector de impresora local
  const selImp = topbar ? topbar.querySelector('[data-testid="selector-impresora"]') : null;
  const sincronizarImpresora = (sugerida = "") => {
    const guardada = leerImpresoraLocal();
    const valor = guardada || sugerida;
    if (selImp && valor) {
      if (![...selImp.options].some((o) => o.value === valor)) {
        const opt = document.createElement("option");
        opt.value = valor;
        opt.textContent = valor;
        selImp.appendChild(opt);
      }
      selImp.value = valor;
    }
    const notaImp = rail ? rail.querySelector("[data-shell-perfil-imp]") : null;
    if (notaImp) notaImp.textContent = valor || t("shell.no_printer");
  };
  sincronizarImpresora();
  if (selImp) {
    selImp.addEventListener("change", () => {
      guardarImpresoraLocal(selImp.value);
      sincronizarImpresora();
    });
  }

  // Recientes, widget de plan y nota de perfil en el rail
  const recientesHost = rail ? rail.querySelector('[data-testid="shell-recientes"]') : null;
  const widgetPlan = rail ? rail.querySelector('[data-testid="widget-plan"]') : null;
  const perfilNota = rail ? rail.querySelector("[data-shell-perfil-nota]") : null;
  pintarRecientes(recientesHost, baseHref);

  if (rail) {
    const btnPerfil = rail.querySelector("[data-shell-ir-perfil]");
    if (btnPerfil) {
      btnPerfil.addEventListener("click", () => {
        const btnReal = document.querySelector('[data-testid="btn-perfil"]');
        if (btnReal) btnReal.click();
      });
    }
  }

  let ultimoAuth = null;
  onAuth((a) => {
    ultimoAuth = a;
    railConCuenta(!a.configured || !!a.user);
    if (btnFeedback) btnFeedback.hidden = !a.configured;
    actualizarWidgetPlan(widgetPlan, a);
    if (perfilNota) perfilNota.hidden = !(a.configured && a.user);
    sincronizarImpresora(a.user ? perfil().impresora : "");
  });

  onLang(() => {
    pintarRecientes(recientesHost, baseHref);
    corregirLinksModales(baseHref);
    if (ultimoAuth) {
      actualizarWidgetPlan(widgetPlan, ultimoAuth);
      sincronizarImpresora(ultimoAuth.user ? perfil().impresora : "");
    } else {
      sincronizarImpresora();
    }
  });

  applyI18n(document);
  corregirLinksModales(baseHref);

  // Buscador + atajo ⌘K / Ctrl+K
  const inputBuscar = topbar ? topbar.querySelector('[data-testid="buscar"]') : null;
  if (inputBuscar) {
    if (typeof onBuscar === "function") {
      inputBuscar.addEventListener("input", () => onBuscar(inputBuscar.value));
    } else {
      inputBuscar.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          const q = inputBuscar.value.trim();
          const raizHref = resolverHrefShell("herramientas.html", baseHref);
          location.href = q ? `${raizHref}?q=${encodeURIComponent(q)}` : raizHref;
        }
      });
    }
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        if (document.querySelector("dialog[open]")) return;
        e.preventDefault();
        inputBuscar.focus();
        inputBuscar.select?.();
      }
    });
  }

  if (onNuevo) {
    const btnNuevo = topbar ? topbar.querySelector('[data-testid="cta-nuevo"]') : null;
    if (btnNuevo) btnNuevo.addEventListener("click", (e) => onNuevo(e));
    const btnDrawerNuevo = drawer ? drawer.querySelector("[data-drawer-cta]") : null;
    if (btnDrawerNuevo) btnDrawerNuevo.addEventListener("click", (e) => onNuevo(e));
  }

  // Drawer móvil
  const btnMenu = topbar ? topbar.querySelector('[data-testid="btn-menu"]') : null;
  if (drawer && btnMenu) {
    const setDrawer = (abierto) => {
      drawer.hidden = !abierto;
      btnMenu.setAttribute("aria-expanded", String(abierto));
      if (!abierto && document.activeElement && drawer.contains(document.activeElement)) {
        btnMenu.focus();
      }
    };
    btnMenu.addEventListener("click", () => setDrawer(drawer.hidden));
    drawer.querySelector("[data-drawer-fondo]")?.addEventListener("click", () => setDrawer(false));
    drawer.querySelector("[data-drawer-cerrar]")?.addEventListener("click", () => setDrawer(false));
    drawer.addEventListener("click", (e) => {
      if (e.target.closest("a, button[data-abrir-modal]")) setDrawer(false);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !drawer.hidden) {
        setDrawer(false);
        btnMenu.focus();
      }
    });
    mqDesktop.addEventListener("change", (m) => { if (m.matches) setDrawer(false); });
  }

  return {
    refrescarRecientes: () => pintarRecientes(recientesHost, baseHref),
    abrirPlanes: (disparador) => abrirModal("planes", disparador),
    abrirAyuda: (disparador) => abrirModal("ayuda", disparador),
  };
}
