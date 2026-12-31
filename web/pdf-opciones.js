// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Opciones de la guía PDF (IDV-019), arriba del botón «Guía PDF» de cada generador que la tiene:
//   · Material: con qué filamento se imprime (PLA, PETG, TPU, Nylon…), uno por generador.
//   · Tu marca: el nombre que va en el PDF en lugar de El Motorcito (la marca de agua de quien lo
//     manda al cliente); vacío, el PDF sale sin marca. Es la misma para todos los generadores.
// Se guardan en el navegador; servidor.js las lee al armar el PDF.
import { FILAMENTOS, filamento, marcaPdf } from "./filamentos.js";
import { t, onLang } from "./i18n.js";

const CLAVE_MARCA = "tb-pdf-marca";
const claveMaterial = (h) => "tb-pdf-material." + h;
const leer = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch { /* modo privado */ } };

export function herramientaDeLaPagina() {
  const m = /([a-z0-9-]+)\.html$/.exec(typeof location !== "undefined" ? location.pathname : "");
  return m ? m[1] : "";
}

export function opcionesPdf(herramienta = herramientaDeLaPagina()) {
  return { marca: marcaPdf(leer(CLAVE_MARCA) || ""), material: filamento(leer(claveMaterial(herramienta))).id };
}

export function montarOpcionesPdf(herramienta = herramientaDeLaPagina()) {
  const boton = document.getElementById("pdf");
  if (!boton || document.querySelector("[data-testid=pdf-opciones]")) return null;
  const caja = document.createElement("div");
  caja.className = "pdf-opciones";
  caja.dataset.testid = "pdf-opciones";
  caja.innerHTML = `
    <label><span data-k="pdf.material"></span>
      <select data-testid="sel-material">${FILAMENTOS.map((f) => `<option value="${f.id}">${f.nombre}</option>`).join("")}</select></label>
    <label><span data-k="pdf.brand"></span>
      <input type="text" data-testid="inp-marca-pdf" maxlength="40" autocomplete="organization"></label>`;
  // arriba de la fila del botón (en algunas páginas el botón está en una fila con otros)
  const fila = boton.parentElement && boton.parentElement.matches(".row2, .row3") ? boton.parentElement : boton;
  fila.parentElement.insertBefore(caja, fila);
  const sel = caja.querySelector("select"), inp = caja.querySelector("input");
  const o = opcionesPdf(herramienta);
  sel.value = o.material;
  inp.value = o.marca;
  sel.addEventListener("change", () => guardar(claveMaterial(herramienta), sel.value));
  inp.addEventListener("input", () => guardar(CLAVE_MARCA, marcaPdf(inp.value)));
  // en macetas y mate, la marca de agua que se graba en la pieza también es la del PDF si no puso otra
  const agua = document.getElementById("brand");
  if (agua) agua.addEventListener("change", () => {
    if (!agua.disabled && !inp.value.trim() && agua.value.trim() && agua.value.trim() !== "El Motorcito") {
      inp.value = marcaPdf(agua.value);
      guardar(CLAVE_MARCA, inp.value);
    }
  });
  const textos = () => {
    for (const el of caja.querySelectorAll("[data-k]")) el.textContent = t(el.dataset.k);
    inp.placeholder = t("pdf.brand_ph");
    inp.title = t("pdf.brand_hint");
  };
  textos();
  onLang(textos);
  return caja;
}

if (typeof document !== "undefined") {
  const montar = () => montarOpcionesPdf();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", montar, { once: true });
  else montar();
}
