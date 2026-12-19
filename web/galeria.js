// -*- coding: utf-8 -*-
// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Galería de tipos con miniatura (como la del topper) arriba de un <select>: cada opción es un
// botón con la foto de la pieza hecha con el mismo generador (tools/miniaturas_tipos.py, en
// web/assets/tipos/<carpeta>/<valor>.webp). El <select> sigue siendo el que manda (y el que
// usan los tests): tocar una miniatura lo cambia y avisa "change"; si el select cambia por
// otro lado (un diseño guardado, deshacer), la galería se pone al día sola.
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Miniatura + nombre, para armar botones de tipo en otros lugares (forma, figura…). */
export function miniatura(carpeta, valor, nombre) {
  return `<img src="assets/tipos/${esc(carpeta)}/${esc(valor)}.webp" alt="" width="96" height="96" loading="lazy"
    decoding="async" onerror="this.hidden=true"><span>${esc(nombre)}</span>`;
}

/**
 * galeria(select, { carpeta, testid, nombre(opción) }) -> { sincronizar() }
 * Se llama con el select ya cargado de opciones.
 */
export function galeria(sel, { carpeta, testid, nombre = (o) => o.text, etiqueta = "Tipos" } = {}) {
  if (sel._galeria) sel._galeria.caja.remove();         // se volvió a cargar el select
  const caja = document.createElement("div");
  const n = sel.options.length;
  caja.className = n > 8 ? "tipos tipos-tira" : "tipos";
  caja.setAttribute("role", "group");
  caja.setAttribute("aria-label", etiqueta);
  if (testid) caja.dataset.testid = testid;
  caja.innerHTML = [...sel.options].map((o) =>
    `<button type="button" class="tipo" data-valor="${esc(o.value)}" data-testid="${esc((testid || "tipo") + "-" + o.value)}"
      aria-pressed="false" title="${esc(o.text)}">${miniatura(carpeta, o.value, nombre(o))}</button>`).join("");
  const donde = sel.closest("label") || sel;
  donde.parentNode.insertBefore(caja, donde);
  let ultimo = null;
  const sincronizar = () => {
    if (sel.value === ultimo) return;
    ultimo = sel.value;
    for (const b of caja.children) b.setAttribute("aria-pressed", String(b.dataset.valor === sel.value));
  };
  caja.addEventListener("click", (e) => {
    const b = e.target.closest(".tipo");
    if (!b || sel.disabled || b.dataset.valor === sel.value) return;
    sel.value = b.dataset.valor;
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    sincronizar();
  });
  sel.addEventListener("change", sincronizar);
  const reloj = setInterval(() => { if (!caja.isConnected) clearInterval(reloj); else sincronizar(); }, 600);   // cambios por código (sin "change")
  sincronizar();
  // la elegida, a la vista en la tira
  const elegida = caja.querySelector('[aria-pressed="true"]');
  if (elegida && caja.classList.contains("tipos-tira")) caja.scrollLeft = Math.max(0, elegida.offsetLeft - 8);
  sel._galeria = { sincronizar, caja };
  return sel._galeria;
}
