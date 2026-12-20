// -*- coding: utf-8 -*-
// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Modal "Generando tu archivo": mientras se arma el 3MF o el STL muestra la vista previa de lo
// generado, una barra de avance y mensajes de que falta poco. El avance es estimado (el motor
// no informa pasos): sube rápido al principio y se frena cerca del final, calibrado con lo que
// tardó la última exportación de esa herramienta; al terminar llega al 100 % y se cierra solo.
// Las rayas de la barra se mueven con CSS (transform), así siguen vivas aunque el hilo
// principal esté ocupado (el llavero desde tu logo arma el archivo en la página).

const FRASES = [
  [0, "Armando la pieza con la malla fina de impresión…"],
  [22, "Calculando las paredes, los huecos y los colores…"],
  [48, "Uniendo todo en una sola pieza lista para imprimir…"],
  [70, "Empaquetando el archivo para tu impresora…"],
  [86, "Falta poco, ya está llegando…"],
  [94, "Últimos detalles, ya casi…"],
];
const NOMBRES = { "3mf": "el 3MF", stl: "el STL", zip: "los STL" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function estimado(clave) {
  try { const v = +localStorage.getItem("eden3d:exporta:" + clave); if (v > 0.3 && v < 120) return v; } catch { /* sin storage */ }
  return 5;
}
function anotar(clave, s) {
  try { localStorage.setItem("eden3d:exporta:" + clave, String(Math.round(s * 10) / 10)); } catch { /* sin storage */ }
}

// la vista previa: lo que muestra el visor ahora (el canvas guarda el último cuadro)
function foto() {
  const c = document.querySelector("[data-testid=visor] canvas");
  if (!c) return "";
  try {
    // el canvas es transparente: se pinta sobre el fondo del visor (si no, el JPG sale negro)
    const k = Math.min(1, 900 / Math.max(c.width, c.height));
    const o = document.createElement("canvas");
    o.width = Math.max(1, Math.round(c.width * k));
    o.height = Math.max(1, Math.round(c.height * k));
    const g = o.getContext("2d");
    const vis = c.closest("[data-testid=visor]");
    let fondo = vis ? getComputedStyle(vis).backgroundColor : "";
    if (!fondo || /rgba\(.*,\s*0\)$|transparent/.test(fondo)) fondo = getComputedStyle(document.body).backgroundColor;
    g.fillStyle = fondo;
    g.fillRect(0, 0, o.width, o.height);
    g.drawImage(c, 0, 0, o.width, o.height);
    return o.toDataURL("image/jpeg", 0.85);
  } catch { return ""; }
}

let dlg = null;
function dialogo() {
  if (dlg) return dlg;
  dlg = document.createElement("dialog");
  dlg.className = "modal exportando";
  dlg.dataset.testid = "exportando";
  dlg.setAttribute("aria-labelledby", "exportando-titulo");
  dlg.innerHTML = `
    <div class="modal-box">
      <div class="exp-previa"><img alt="Vista previa de lo que se está exportando" data-testid="exportando-previa"></div>
      <h2 id="exportando-titulo" data-testid="exportando-titulo"></h2>
      <div class="exp-barra" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" data-testid="exportando-barra">
        <span class="exp-lleno"><span class="exp-rayas"></span></span>
      </div>
      <p class="exp-pie"><span data-testid="exportando-msg" aria-live="polite"></span><strong data-testid="exportando-pct">0 %</strong></p>
      <p class="makes-error" role="alert" data-testid="exportando-error" hidden></p>
      <button type="button" class="primary" data-testid="exportando-cerrar" hidden>Cerrar</button>
      <button type="button" class="ghost" data-testid="exportando-cancelar" hidden>Cancelar</button>
    </div>`;
  document.body.appendChild(dlg);
  // mientras se exporta no se cierra con Escape (no se puede cancelar a mitad)
  dlg.addEventListener("cancel", (e) => { if (dlg.dataset.corriendo) e.preventDefault(); });
  dlg.querySelector("[data-testid=exportando-cerrar]").addEventListener("click", () => dlg.close());
  dlg.querySelector("[data-testid=exportando-cancelar]").addEventListener("click", () => dlg._cancelar && dlg._cancelar());
  return dlg;
}

// pasado lo estimado, el modal cuenta los segundos (se ve que sigue trabajando) y a los
// CANCELAR_S ofrece cancelar: nunca queda una barra quieta sin salida
const CANCELAR_S = 20;
const cancelarS = () => window.__EDEN_CANCELAR_S || CANCELAR_S;      // tests: más corto

/** Abre el modal. Devuelve { listo(nombre), error(mensaje), cerrar(), cancelado }:
 *  `cancelado` es una promesa que se rechaza si la persona toca "Cancelar". */
export function mostrarExportando({ herramienta = "", formato = "3mf" } = {}) {
  const d = dialogo();
  const $ = (t) => d.querySelector(`[data-testid=${t}]`);
  const clave = herramienta + ":" + formato;
  const tau = estimado(clave) / 2.2;                  // a los ~2,2 τ llega cerca del 90 %
  const t0 = performance.now();
  let pct = 0, raf = 0, fin = false;
  const src = foto();
  $("exportando-previa").src = src;
  $("exportando-previa").parentElement.hidden = !src;
  $("exportando-titulo").textContent = `Generando ${NOMBRES[formato] || "el archivo"}…`;
  $("exportando-error").hidden = true;
  $("exportando-cerrar").hidden = true;
  $("exportando-cancelar").hidden = true;
  const est = estimado(clave);
  let cancelar;
  const cancelado = new Promise((_, rej) => { cancelar = rej; });
  cancelado.catch(() => {});
  d.classList.remove("listo", "fallo");
  d.dataset.corriendo = "1";
  const pintar = (p, msg) => {
    pct = p;
    d.querySelector(".exp-lleno").style.width = p.toFixed(1) + "%";
    $("exportando-barra").setAttribute("aria-valuenow", String(Math.round(p)));
    $("exportando-pct").textContent = Math.round(p) + " %";
    $("exportando-msg").textContent = msg || FRASES.filter(([k]) => p >= k).pop()[1];
  };
  const paso = () => {
    if (fin) return;
    const t = (performance.now() - t0) / 1000;
    const p = Math.max(pct, 96 * (1 - Math.exp(-t / tau)));
    if (t > est * 1.4 && t > Math.min(6, cancelarS())) {
      pintar(p, `Sigue trabajando, en este equipo tarda un poco más… ${Math.floor(t)} s`);
      if (t > cancelarS()) $("exportando-cancelar").hidden = false;
    } else pintar(p);
    raf = requestAnimationFrame(paso);
  };
  pintar(0);
  if (!d.open) d.showModal();
  raf = requestAnimationFrame(paso);
  const parar = () => { fin = true; cancelAnimationFrame(raf); delete d.dataset.corriendo; d._cancelar = null; $("exportando-cancelar").hidden = true; };
  d._cancelar = () => {
    parar();
    if (d.open) d.close();
    const e = new Error("Cancelaste la exportación.");
    e.cancelado = true;
    cancelar(e);
  };
  return {
    cancelado,
    listo(nombre, { medir = true } = {}) {
      if (fin) return;
      // un archivo que ya estaba armado (exportador.js) no cuenta para estimar la próxima vez
      if (medir) anotar(clave, (performance.now() - t0) / 1000);
      parar();
      d.classList.add("listo");
      // el "¡Listo!" queda un momento pero ya sin bloquear la página (deja de ser modal)
      if (d.open) { d.close(); d.show(); }
      $("exportando-titulo").textContent = "¡Listo!";
      pintar(100, nombre ? `Descargando ${nombre}` : "Descargando tu archivo");
      setTimeout(() => { if (d.classList.contains("listo")) d.close(); }, 1100);
    },
    error(msg) {
      if (fin) return;
      parar();
      d.classList.add("fallo");
      $("exportando-titulo").textContent = "No se pudo generar el archivo";
      $("exportando-msg").textContent = "";
      $("exportando-error").hidden = false;
      $("exportando-error").textContent = msg || "Probá de nuevo en un rato.";
      $("exportando-cerrar").hidden = false;
    },
    cerrar() { parar(); if (d.open) d.close(); },
  };
}
