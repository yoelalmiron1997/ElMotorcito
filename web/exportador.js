// -*- coding: utf-8 -*-
// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// El 3MF adelantado: mientras mirás la pieza, un segundo motor (otro worker, en otro núcleo)
// ya arma el archivo para imprimir con lo que está en pantalla. Al tocar "3MF", si nada
// cambió, el archivo ya está (o está por estar) y se descarga al toque. El motor de la vista
// previa nunca espera a este: corren en paralelo.
//
// No corre con el servidor (ahí los archivos los arma el servidor), en equipos con poca
// memoria o pocos núcleos, ni en pantallas táctiles sin dato de memoria (iPhone/iPad),
// porque son dos motores.
// Si algo falla, se exporta como siempre, con el motor de la página.
import { hayServidor } from "./servidor.js";

const ESPERA_MS = 1200;          // quieto este rato después de armar la vista: se adelanta

function habilitado() {
  if (hayServidor() || window.__EDEN_SIN_ADELANTO) return false;
  if (window.__EDEN_ADELANTO) return true;          // forzado (los tests que lo miden)
  // con navegador automatizado (los e2e), no: el segundo motor le saca CPU a las
  // animaciones que esos tests miden
  if (navigator.webdriver) return false;
  // con 2 núcleos o menos, el segundo motor le saca fluidez a la vista: no se adelanta
  if (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4) return false;
  const mem = navigator.deviceMemory;
  if (mem) return mem >= 4;
  return !(window.matchMedia && matchMedia("(pointer: coarse)").matches);
}

function copia(v) {
  return v instanceof ArrayBuffer ? v.slice(0) : v;
}

/**
 * crearExportador("topper-worker.js") -> { adelantar(kind, opts, pieza), pedir(kind, payload, call),
 * espejar(type, payload) }.
 *   adelantar: se llama cada vez que la vista quedó armada y válida.
 *   pedir: va en lugar de `call` en exportar(); devuelve el archivo adelantado o lo pide a call.
 *   espejar: mensajes que dejan estado en el motor (p. ej. el SVG del mate), para los dos.
 */
export function crearExportador(url) {
  let w = null, listo = null, roto = false, n = 0, timer = 0;
  let version = 0;                                  // cambia con cada espejar
  const estado = new Map();                         // type -> payload (lo último espejado)
  const pend = new Map();
  const cache = new Map();                          // clave -> Promise<{name, data}>
  let enCurso = null, siguiente = null;
  const info = { hechos: 0, usados: 0 };            // para los tests (window.__exportador)

  const clave = (kind, opts, pieza) =>
    `${kind}|${kind === "3mf" ? "" : pieza || ""}|${version}|${JSON.stringify(opts)}`;

  function enviar(type, payload, transfer = []) {
    return new Promise((res, rej) => {
      const id = "x" + ++n;
      pend.set(id, { res, rej });
      w.postMessage({ id, type, ...payload }, transfer);
    });
  }

  function romper() {
    roto = true;
    for (const p of pend.values()) p.rej(new Error("El exportador adelantado se detuvo"));
    pend.clear();
    cache.clear();
    if (w) w.terminate();
  }

  function arrancar() {
    if (w) return listo;
    w = new Worker(url);
    w.onmessage = (e) => {
      const m = e.data;
      const p = m && m.id && pend.get(m.id);
      if (!p) return;                               // avisos de progreso del arranque
      pend.delete(m.id);
      if (m.ok) p.res(m.result); else p.rej(new Error(m.error));
    };
    w.onerror = romper;
    listo = enviar("init", {}).then(() => true, () => { romper(); return false; });
    for (const [type, payload] of estado) enviar(type, payload).catch(() => {});
    return listo;
  }

  function lanzar(kind, opts, pieza) {
    if (roto) return;
    const k = clave(kind, opts, pieza);
    if (cache.has(k)) return;
    if (enCurso) { siguiente = [kind, opts, pieza]; return; }   // queda sólo el último
    const p = (async () => {
      if (!(await arrancar())) throw new Error("sin exportador");
      const r = await enviar(kind, { opts, pieza, part: pieza });
      info.hechos++;
      return r;
    })();
    cache.set(k, p);
    while (cache.size > 2) cache.delete(cache.keys().next().value);
    p.catch(() => cache.delete(k));
    enCurso = p.catch(() => {}).finally(() => {
      enCurso = null;
      if (siguiente) { const s = siguiente; siguiente = null; lanzar(...s); }
    });
  }

  const api = {
    adelantar(kind, opts, pieza) {
      if (!habilitado() || roto || !opts) return;
      const o = JSON.parse(JSON.stringify(opts));   // lo que hay ahora, aunque después cambie
      clearTimeout(timer);
      timer = setTimeout(() => lanzar(kind, o, pieza), ESPERA_MS);
    },
    async pedir(kind, payload, call) {
      clearTimeout(timer);
      const p = cache.get(clave(kind, payload.opts, payload.pieza));
      if (p) {
        try {
          const r = await p;
          info.usados++;
          return { name: r.name, data: r.data.slice(0), adelantado: true };
        } catch { /* se arma como siempre */ }
      }
      return call(kind, payload);
    },
    espejar(type, payload) {
      const c = Object.fromEntries(Object.entries(payload).map(([k, v]) => [k, copia(v)]));
      estado.set(type, c);
      version++;
      cache.clear();
      if (w && !roto) enviar(type, Object.fromEntries(Object.entries(c).map(([k, v]) => [k, copia(v)]))).catch(() => {});
    },
    info,
  };
  window.__exportador = api;
  return api;
}
