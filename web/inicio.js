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

montarShell({ paginaActiva: "inicio" });

function pintar() {
  $("#in-n").textContent = String(HERRAMIENTAS.length);
  for (const el of document.querySelectorAll("[data-limite]")) el.textContent = String(LIMITE_DIARIO);
  $("#tb-redes").innerHTML = REDES.map((r) => `
    <a class="tb-red" href="${r.url}" target="_blank" rel="noopener noreferrer" data-testid="red-${r.id}">${ico(r.id)}
      <span><strong>${esc(r.nombre)}</strong> ${esc(r.usuario)}</span><span class="tb-sr">${esc(t("common.open_new_tab"))}</span></a>`).join("");
  const anio = $("#tb-anio");
  if (anio) anio.textContent = String(new Date().getFullYear());
}

applyI18n(document);
pintar();
onLang(pintar);
window.__inicio = { herramientas: HERRAMIENTAS.length };
