// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Inicio: la home de presentación (qué es, cómo funciona en 3 pasos) con el App Shell.
// El catálogo de generadores vive en herramientas.html (home.js).
import { HERRAMIENTAS, REDES } from "./herramientas.js";
import { LIMITE_DIARIO } from "./planes.js";
import { montarShell } from "./shell.js";
import { t, onLang, applyI18n } from "./i18n.js";

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ico = (id) => `<svg class="tb-ico" aria-hidden="true"><use href="#i-${id}"/></svg>`;

montarShell({ paginaActiva: "inicio", railSoloConCuenta: true });

function pintar() {
  $("#in-n").textContent = String(HERRAMIENTAS.length);
  for (const el of document.querySelectorAll("[data-limite]")) el.textContent = String(LIMITE_DIARIO);
  $("#tb-redes").innerHTML = REDES.map((r) => `
    <a class="tb-red" href="${r.url}" target="_blank" rel="noopener noreferrer" data-testid="red-${r.id}">${ico(r.id)}
      <span><strong>${esc(r.nombre)}</strong> ${esc(r.usuario)}</span><span class="tb-sr">${esc(t("common.open_new_tab"))}</span></a>`).join("");
  const anio = $("#tb-anio");
  if (anio) anio.textContent = String(new Date().getFullYear());
}

// WEB-045: las fotos del inicio rotan entre todos los generadores, con un fundido y un acercamiento
// lento; cada foto lleva al generador que muestra. Se frenan con el puntero o el foco encima, con la
// pestaña oculta y con «reducir movimiento».
const ORDEN = ["logo", "macetas", "topper", "trofeo", "llaveros", "mate", "medallas", "banda", "chapita", "sopa"];
const ROTA_MS = 3800;
const reducir = () => window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

function armarMosaico() {
  const figuras = [...document.querySelectorAll(".in-mosaico .in-foto")];
  const porId = Object.fromEntries(HERRAMIENTAS.map((h) => [h.id, h]));
  const ids = ORDEN.filter((id) => porId[id]);
  const fotos = figuras.map((fig, i) => {
    const lista = ids.filter((_, k) => k % figuras.length === i).map((id) => porId[id]);
    const a = document.createElement("a");
    a.className = "in-foto";
    a.dataset.testid = "in-foto-" + i;
    const img = fig.querySelector("img");
    img.classList.add("in-capa", "activa");
    img.removeAttribute("data-i18n-alt");          // el texto lo pone la rotación
    const otra = img.cloneNode(false);
    otra.classList.remove("activa");
    otra.removeAttribute("srcset");
    otra.alt = "";
    otra.loading = "eager";
    const nombre = document.createElement("span");
    nombre.className = "in-foto-nombre";
    a.append(img, otra, nombre);
    fig.replaceWith(a);
    const f = { a, capas: [img, otra], nombre, lista, n: 0, quieta: false, foco: false };
    a.addEventListener("focusin", () => { f.quieta = true; });
    a.addEventListener("focusout", () => { f.quieta = false; });
    rotular(f);
    return f;
  });
  // con el puntero sobre el mosaico (que no se mueve, las fotos sí) no rota ninguna
  const caja = document.querySelector(".in-mosaico");
  let encima = false;
  caja.addEventListener("pointerenter", () => { encima = true; });
  caja.addEventListener("pointerleave", () => { encima = false; });
  for (const f of fotos) Object.defineProperty(f, "quieta", { get: () => encima || f.foco, set: (v) => { f.foco = v; } });
  window.__inicio.mosaico = fotos.map((f) => f.lista.map((h) => h.id));
  window.__inicio.cambios = 0;
  if (reducir()) return;
  fotos.forEach((f, i) => setTimeout(() => setInterval(() => siguiente(f), ROTA_MS), 900 * i + 1200));
}

function rotular(f) {
  const h = f.lista[f.n];
  f.a.href = h.ruta || h.id + ".html";
  f.nombre.textContent = t("tool." + h.id);
  f.a.setAttribute("aria-label", t("tool." + h.id));
  f.a.dataset.herramienta = h.id;
}

async function siguiente(f) {
  if (f.quieta || document.hidden || f.lista.length < 2) return;
  const n = (f.n + 1) % f.lista.length, h = f.lista[n];
  const [vista, oculta] = f.capas[0].classList.contains("activa") ? f.capas : [f.capas[1], f.capas[0]];
  oculta.removeAttribute("srcset");              // con srcset el navegador ignora el src nuevo
  oculta.src = h.imagen || `assets/herramientas/miniaturas/${h.id}_600.webp`;
  oculta.alt = h.alt || t("tool." + h.id);
  try { await oculta.decode(); } catch { return; }
  if (f.quieta || document.hidden) return;        // el puntero llegó mientras cargaba: no se cambia
  vista.classList.remove("activa");
  oculta.classList.add("activa");
  vista.alt = "";
  f.n = n;
  rotular(f);
  window.__inicio.cambios++;
}

window.__inicio = { herramientas: HERRAMIENTAS.length };
applyI18n(document);
pintar();
armarMosaico();
onLang(() => { pintar(); for (const a of document.querySelectorAll(".in-mosaico .in-foto")) a.querySelector(".in-foto-nombre").textContent = t("tool." + a.dataset.herramienta); });
