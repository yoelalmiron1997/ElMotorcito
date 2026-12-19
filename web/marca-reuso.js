// -*- coding: utf-8 -*-
// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// «Usar mi marca en otro producto»: el llavero con logo deja, solo en esta pestaña y solo si la
// persona lo pide, lo que eligió pasar (texto y color). El otro generador lo ofrece al abrirse con
// ?marca=1, dice antes qué se usa y qué no, y no aplica nada hasta que se confirma. Un generador
// abierto de otra forma no recibe nada. La imagen del logo no se pasa: ningún destino usa una
// imagen de pixeles, y el que usa dibujos (el mate) pide un SVG: un PNG no es un vector.

const CLAVE = "motorcito-marca";

// qué admite cada destino. texto: dónde va y cuántas letras entran; color: si tiene colores
// sueltos (se elige el más parecido); imagen: por qué no se pasa
export const DESTINOS = {
  chapita: { nombre: "Chapita con nombre", texto: { donde: "el nombre", max: 14 }, color: null, imagen: "no usa imágenes" },
  llaveros: { nombre: "Llaveros con nombre", texto: { donde: "un nombre más de la lista", max: 24 }, color: null, imagen: "no usa imágenes" },
  topper: { nombre: "Topper de torta", texto: { donde: "la línea 3", max: 24 }, color: null, imagen: "no usa imágenes" },
  mate: { nombre: "Mate con hueco", texto: { donde: "el texto en relieve", max: 30 }, color: "el color con que se ve el mate", imagen: "pide un SVG, y tu logo es una imagen de pixeles" },
  macetas: { nombre: "Macetas", texto: null, color: "el color con que se ve la maceta", imagen: "no usa imágenes" },
};

export function guardarMarca(m) {
  try { sessionStorage.setItem(CLAVE, JSON.stringify({ texto: m.texto || "", color: m.color || "", nombreColor: m.nombreColor || "" })); } catch {}
}
export function leerMarca() {
  try { return JSON.parse(sessionStorage.getItem(CLAVE) || "null"); } catch { return null; }
}
export function borrarMarca() {
  try { sessionStorage.removeItem(CLAVE); } catch {}
}

// qué se usa y qué no, en palabras, para un destino
export function planDeMarca(destino, m) {
  const D = DESTINOS[destino], usa = [], no = [];
  if (!D || !m) return { usa, no };
  if (m.texto) {
    if (!D.texto) no.push(`el texto «${m.texto}»: este producto no lleva texto tuyo`);
    else if ([...m.texto].length > D.texto.max) no.push(`el texto «${m.texto}»: no entra (hasta ${D.texto.max} letras)`);
    else usa.push(`«${m.texto}» como ${D.texto.donde}`);
  }
  if (m.color) {
    if (D.color) usa.push(`${m.nombreColor || m.color} (o el más parecido) como ${D.color}`);
    else no.push("los colores: este producto usa sus propias combinaciones");
  }
  no.push(`la imagen del logo: ${D.imagen}`);
  return { usa, no };
}

const rgb = (h) => [1, 3, 5].map((o) => parseInt(String(h).substr(o, 2), 16));
export function colorParecido(hex, opciones) {
  const a = rgb(hex);
  let mejor = null, d0 = Infinity;
  for (const o of opciones) {
    const b = rgb(o);
    if (b.some(Number.isNaN)) continue;
    const d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
    if (d < d0) { d0 = d; mejor = o; }
  }
  return mejor;
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

/**
 * En el generador de destino: si se abrió con ?marca=1 y hay una marca en esta pestaña, muestra
 * qué se va a usar y espera la confirmación. aplicar: { texto(t), color(hex) }; listo(): true
 * cuando el generador ya puede recibir cambios.
 */
export function montarMarcaRecibida(destino, { aplicar, listo }) {
  const url = new URL(location.href);
  if (!url.searchParams.has("marca")) return null;
  const m = leerMarca();
  url.searchParams.delete("marca");
  history.replaceState(null, "", url.pathname + (url.search || "") + url.hash);   // recargar no la vuelve a ofrecer
  if (!m) return null;
  const { usa, no } = planDeMarca(destino, m);
  const caja = document.createElement("section");
  caja.className = "reuso-recibida";
  caja.dataset.testid = "reuso-recibida";
  caja.setAttribute("aria-label", "Usar tu marca");
  caja.innerHTML = `<strong>¿Usamos tu marca acá?</strong>
    ${usa.length ? `<p>Se usa: ${usa.map(esc).join("; ")}.</p>` : "<p>Nada de tu marca se puede usar en este producto.</p>"}
    <p class="hint small">No se pasa: ${no.map(esc).join("; ")}.</p>
    <div class="reuso-acc">${usa.length ? `<button type="button" class="primary" data-testid="reuso-aplicar" disabled>Usar mi marca</button>` : ""}
    <button type="button" data-testid="reuso-descartar">Empezar sin mi marca</button></div>`;
  const panel = document.querySelector(".panel");
  (panel || document.querySelector("main") || document.body).prepend(caja);
  const ok = caja.querySelector("[data-testid=reuso-aplicar]");
  if (ok) {
    const t = setInterval(() => { if (listo()) { clearInterval(t); ok.disabled = false; } }, 150);
    ok.addEventListener("click", () => {
      const D = DESTINOS[destino];
      if (m.texto && D.texto && [...m.texto].length <= D.texto.max) aplicar.texto?.(m.texto);
      if (m.color && D.color) aplicar.color?.(m.color);
      caja.remove();
    });
  }
  caja.querySelector("[data-testid=reuso-descartar]").addEventListener("click", () => caja.remove());
  return caja;
}
