// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// Historial de cada generador: deshacer / rehacer (Ctrl+Z, Ctrl+Shift+Z o Ctrl+Y), volver
// a la vista inicial de la cámara y volver a los valores por defecto ("Default").
//
// Cada vez que el motor termina de armar un modelo se guarda un paso: el valor de los
// controles del modelo (no los de la vista: colores, escenario, plantas) y el estado propio
// de la página (la forma de la chapita, la figura del trofeo, la decoración del mate…).
// Deshacer vuelve a poner esos valores, refresca la página y vuelve a armar el modelo; ese
// armado no crea un paso nuevo. El primer modelo es el "origen": "Default" vuelve a él como
// un paso más, así que también se puede deshacer.
//
//   window.__historial = montarHistorial({
//     controles: () => ["ancho", "nombre", …],        // ids de los controles del modelo
//     extra: { capturar: () => ({ forma: state.forma }), restaurar: (x) => { … } },
//     refrescar: () => { …etiquetas, ui()… },          // después de poner los valores
//     generar: () => build(),
//     version: () => state.builds, ocupado: () => state.busy,
//     viewer,                                          // para el botón "Inicio" de la cámara
//   });

import { montarColecciones } from "./colecciones.js";
import { montarCupo, herramientaDeLaPagina, consumirAperturaDiseno } from "./planes.js";
import { montarMakes } from "./makes.js";
import { t, onLang } from "./i18n.js";
import { compartir, disenoDelLink } from "./compartir.js";

const MAX_PASOS = 100;

export function montarHistorial({ controles, extra = null, refrescar = () => {}, generar, version, ocupado, viewer, taller = null }) {
  let pila = [];            // [{ c: {id: valor}, x: {...}, clave }]
  let pos = -1;
  let origen = null;
  let visto = null;         // última versión del modelo registrada
  let restaurando = false;  // el próximo modelo es el de un deshacer/rehacer/de cero
  let tAplicar = 0;
  let tocado = false;       // la persona cambió algo después de deshacer
  for (const tipo of ["input", "change", "click"]) {
    document.addEventListener(tipo, (e) => {
      if (e.isTrusted && !(e.target.closest && e.target.closest(".historial, .vistas, dialog"))) tocado = true;
    }, true);
  }

  const capturar = () => {
    const c = {};
    for (const id of controles()) {
      const el = document.getElementById(id);
      if (!el || el.type === "file") continue;
      c[id] = el.type === "checkbox" || el.type === "radio" ? el.checked : el.value;
    }
    const x = extra ? JSON.parse(JSON.stringify(extra.capturar() ?? null)) : null;
    const paso = { c, x };
    paso.clave = JSON.stringify([c, x]);
    return paso;
  };

  const poner = (c) => {
    for (const [id, v] of Object.entries(c)) {
      const el = document.getElementById(id);
      if (!el) continue;
      if (el.type === "checkbox" || el.type === "radio") el.checked = !!v;
      else if (el.tagName === "SELECT" && ![...el.options].some((o) => o.value === v)) continue;
      else el.value = v;
    }
  };

  const aplicar = (paso) => {
    restaurando = true;
    tocado = false;
    tAplicar = Date.now();
    // dos pasadas: hay controles que aparecen o cambian según otros (selects, figura…)
    poner(paso.c);
    if (extra) extra.restaurar(JSON.parse(JSON.stringify(paso.x)));
    poner(paso.c);
    // las etiquetas de los sliders se actualizan con su evento "input" (no arma nada)
    for (const id of Object.keys(paso.c)) {
      const el = document.getElementById(id);
      if (el && el.type === "range") el.dispatchEvent(new Event("input", { bubbles: true }));
    }
    refrescar();
    generar();
    pintar();
  };

  const registrar = () => {
    const v = version();
    if (!v || v === visto || ocupado()) return;          // todavía no hay ningún modelo armado
    visto = v;
    const paso = capturar();
    if (restaurando && tocado) restaurando = false;   // lo nuevo es un cambio de la persona
    if (restaurando) {
      // el modelo del paso restaurado: se guarda como quedó (el motor puede completar
      // valores, p. ej. dónde quedó el relieve del mate), sin crear un paso nuevo
      restaurando = false;
      if (pos >= 0) pila[pos] = paso;
    } else if (pos < 0 || pila[pos].clave !== paso.clave) {
      pila = pila.slice(0, pos + 1);
      pila.push(paso);
      if (pila.length > MAX_PASOS) pila.shift();
      pos = pila.length - 1;
    }
    if (!origen) origen = paso;
    pintar();
  };
  // si el armado restaurado falla (modelo inválido) no queda "restaurando" para siempre
  const vigilar = () => {
    if (restaurando && Date.now() - tAplicar > 60000) restaurando = false;
    registrar();
    if (disenoPendiente && visto !== null && origen && !ocupado()) {
      const pendiente = disenoPendiente;
      disenoPendiente = null;
      abrirDiseno(pendiente.datos);
    }
  };
  setInterval(vigilar, 250);

  const deshacer = () => { if (pos > 0) { pos--; aplicar(pila[pos]); } };
  const rehacer = () => { if (pos < pila.length - 1) { pos++; aplicar(pila[pos]); } };
  const deCero = () => {
    if (!origen) return;
    if (pila[pos] && pila[pos].clave === origen.clave) return;
    pila = pila.slice(0, pos + 1);
    pila.push(origen);
    pos = pila.length - 1;
    aplicar(origen);
  };

  // ---------------------------------------------------------------- botones sobre el visor
  const host = viewer && viewer.renderer ? viewer.renderer.domElement.parentElement : null;
  const bar = document.createElement("div");
  bar.className = "historial";
  bar.setAttribute("role", "toolbar");
  bar.dataset.testid = "historial";
  bar.innerHTML = `
    <button type="button" data-h="deshacer" data-testid="btn-deshacer">↶</button>
    <button type="button" data-h="rehacer" data-testid="btn-rehacer">↷</button>
    <button type="button" data-h="cero" data-testid="btn-default"></button>
    <button type="button" data-h="taller" data-testid="btn-taller" class="btn-taller"></button>
    <button type="button" data-h="compartir" data-testid="btn-compartir" class="btn-compartir"></button>`;
  const pintarI18n = () => {
    bar.setAttribute("aria-label", t("hist.aria"));
    const bU = bar.querySelector("[data-h=deshacer]");
    bU.title = t("hist.undo_title"); bU.setAttribute("aria-label", t("hist.undo"));
    const bR = bar.querySelector("[data-h=rehacer]");
    bR.title = t("hist.redo_title"); bR.setAttribute("aria-label", t("hist.redo"));
    const bC = bar.querySelector("[data-h=cero]");
    bC.title = t("hist.default_title"); bC.textContent = t("hist.default");
    const bT = bar.querySelector("[data-h=taller]");
    bT.title = t("hist.taller_title"); bT.textContent = t("hist.taller");
    const bS = bar.querySelector("[data-h=compartir]");
    bS.title = t("share.button_title"); bS.textContent = t("share.button");
  };
  pintarI18n();
  onLang(pintarI18n);
  bar.addEventListener("click", (ev) => {
    const b = ev.target.closest("button[data-h]");
    if (!b || b.disabled) return;
    ({ deshacer, rehacer, cero: deCero, taller: () => abrirEnTaller(), compartir: () => compartirDiseno() })[b.dataset.h]();
  });
  if (host) host.appendChild(bar);

  function pintar() {
    bar.querySelector("[data-h=deshacer]").disabled = pos <= 0;
    bar.querySelector("[data-h=rehacer]").disabled = pos >= pila.length - 1;
    bar.querySelector("[data-h=cero]").disabled = !origen || (pila[pos] && pila[pos].clave === origen.clave);
    bar.querySelector("[data-h=taller]").disabled = !visto || ocupado();
    bar.querySelector("[data-h=compartir]").disabled = !visto || ocupado();
  }
  pintar();

  // ---------------------------------------------------------------- teclado
  // En un campo de texto, Ctrl+Z deshace lo escrito (lo normal del navegador); en el resto
  // de la página deshace el último cambio del modelo.
  document.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k !== "z" && k !== "y") return;
    const t = e.target;
    const escribe = t && (t.isContentEditable || t.tagName === "TEXTAREA"
      || (t.tagName === "INPUT" && !["range", "checkbox", "radio", "button", "color", "file"].includes(t.type)));
    if (escribe || document.querySelector("dialog[open]")) return;
    e.preventDefault();
    if (k === "y" || e.shiftKey) rehacer();
    else deshacer();
  });

  // ---------------------------------------------------------------- planes: colección y cupo del día
  // abrir un diseño guardado es un paso más del historial (se puede deshacer)
  const abrirDiseno = (datos) => {
    const paso = { c: (datos && datos.c) || {}, x: datos && "x" in datos ? datos.x : null };
    paso.clave = JSON.stringify([paso.c, paso.x]);
    pila = pila.slice(0, pos + 1);
    pila.push(paso);
    pos = pila.length - 1;
    aplicar(paso);
  };
  const herramienta = herramientaDeLaPagina();
  // «Abrir en Taller 3D»: una copia de lo que se ve (el generador queda como está). Si el
  // generador está conectado al taller, van también sus valores para volver a armarla.
  const abrirEnTaller = async (navegar = true) => {
    if (!visto || ocupado()) return null;
    const { enviarAlTaller } = await import("./taller-entrada.js");
    const extraT = taller ? taller() : {};
    return enviarAlTaller({ herramienta, titulo: extraT.titulo || t("tool." + herramienta), opts: extraT.opts || null, viewer, navegar });
  };
  // desde la colección: abre el diseño, espera a que se arme y lo manda al taller
  const alTaller = (datos) => new Promise((res, rej) => {
    const antes = version();
    abrirDiseno(datos);
    const t0 = Date.now();
    const espera = setInterval(() => {
      if (version() !== antes && !ocupado()) { clearInterval(espera); abrirEnTaller().then(res, rej); }
      else if (Date.now() - t0 > 90000) { clearInterval(espera); rej(new Error(t("hist.taller_timeout"))); }
    }, 200);
  });
  // handoff desde Mis Colecciones (?diseno=1): se lee y limpia una sola vez al cargar
  let disenoPendiente = null;
  const url = new URL(location.href);
  if (url.searchParams.get("diseno") === "1") {
    disenoPendiente = herramienta ? consumirAperturaDiseno(herramienta) : null;
    url.searchParams.delete("diseno");
    history.replaceState(null, "", url.pathname + (url.search || "") + url.hash);
  }
  // un diseño compartido (#d=… en el link, WEB-043): se abre como uno guardado, después del primer modelo
  disenoDelLink().then((d) => { if (d && !disenoPendiente) disenoPendiente = { datos: d }; });
  const compartirDiseno = () => {
    if (!visto || ocupado()) return null;
    const p = capturar();
    return compartir({ capturar: () => ({ c: p.c, x: p.x }), viewer, herramienta, nombre: t("tool." + herramienta) });
  };
  const coleccion = montarColecciones({ herramienta, viewer, barra: bar, abrir: abrirDiseno, alTaller,
    capturar: () => { const p = capturar(); return { c: p.c, x: p.x }; } });
  montarCupo(herramienta);
  montarMakes(herramienta);                      // makes y comentarios, debajo del visor

  return {
    deshacer, rehacer, deCero, coleccion, abrirEnTaller, compartir: compartirDiseno,
    get pasos() { return pila.length; },
    get posicion() { return pos; },
    get origen() { return origen; },
    get claves() { return pila.map((p) => p.clave); },
    capturar,
  };
}
