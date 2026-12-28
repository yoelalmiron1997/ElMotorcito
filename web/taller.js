// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: la mesa de edición. Junta piezas de los generadores, formas, texto, piezas de la
// colección y archivos propios; se acomodan, se apoyan, se agrupan, se perforan y se exportan.
//
// Todo trabaja sobre copias: abrir un diseño o mirarlo no cambia el original ni gasta
// descargas. Cada acción confirmada es un paso de deshacer y se guarda en este dispositivo.
// La geometría que se exporta (y la de los cortes) sale siempre del original, nunca de la
// vista liviana.
import * as G from "./taller-geo.js";
import { Mesa } from "./taller-escena.js";
import { Historial, proyectoVacio, nuevoObjeto, nuevoId, validarProyecto, colorLibre, PALETA } from "./taller-modelo.js";
import * as A from "./taller-almacen.js";
import { leerArchivo, FACTORES, ErrorArchivo } from "./taller-import.js";
import { cargarFuente, mallaTexto, revisarTexto, FUENTES_TEXTO, MAX_TEXTO } from "./taller-texto.js";
import { rearmar, rolDe, textoDe, CONECTADOS } from "./taller-motores.js";
import { exportarProyecto, resolverFinal, revisarExportacion, sugerirColores } from "./taller-export.js";
import { PLA_BASIC, nombreDe } from "./ams.js";
import { mountAccount, openLogin } from "./auth-ui.js";
import { onAuth, snapshot } from "./auth.js";
import { t, onLang, fmtNum, fmtFecha, applyI18n } from "./i18n.js";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const mm = (x) => fmtNum(Math.round(x * 10) / 10, { maximumFractionDigits: 1 });
const ACTUAL = "taller-actual";
const celu = matchMedia("(max-width: 860px)");

const state = {
  p: proyectoVacio(),
  hist: new Historial(),
  mallas: new Map(),        // clave → malla de origen (la que se exporta)
  finales: new Map(),       // clave + cortes → malla con los cortes (local)
  livianas: new Map(),      // malla → copia liviana
  liviano: false,
  sel: [],
  panel: "",
  previa: null,
  guardado: { estado: "nuevo", cuando: null, error: null },
  ocupado: false,
  errores: [],
  bloqueoMedidas: true,
  pasosGuardados: 0,
};
window.__taller = state;

// ------------------------------------------------------------------ geometría de cada pieza
const objeto = (id) => state.p.objetos.find((o) => o.id === id);
const M = (o) => G.matriz(o.pos, o.rot, o.esc);

function mallaOrigen(o) { return state.mallas.get(o.malla) || null; }

// la malla con sus cortes, en coordenadas de la pieza (se recalcula solo si cambian los cortes)
function mallaFinal(o) {
  const base = mallaOrigen(o);
  if (!base || !o.ops?.length) return base;
  const k = o.malla + "|" + JSON.stringify(o.ops);
  if (!state.finales.has(k)) state.finales.set(k, resolverFinal(base, o.ops));
  return state.finales.get(k);
}

function mallaVista(o) {
  const m = mallaFinal(o);
  if (!m || !state.liviano) return m;
  if (!state.livianas.has(m)) state.livianas.set(m, G.liviana(m, 6000).malla);
  return state.livianas.get(m);
}

function cajaMundo(o) { const m = mallaFinal(o); return m ? G.caja(m, M(o)) : null; }
function cajaDe(ids) {
  const cs = ids.map(objeto).filter(Boolean).map(cajaMundo).filter(Boolean);
  if (!cs.length) return null;
  const min = [0, 1, 2].map((k) => Math.min(...cs.map((b) => b.min[k]))), max = [0, 1, 2].map((k) => Math.max(...cs.map((b) => b.max[k])));
  return { min, max, tam: max.map((x, k) => x - min[k]) };
}

// ------------------------------------------------------------------ estado y pasos
let mesa = null;
function confirmar(etiqueta) {
  state.p.editado = new Date().toISOString();
  if (state.hist.registrar(state.p, etiqueta)) guardarPronto();
  pintar();
}
function pintar() {
  if (mesa) { mesa.sincronizar(state.p.objetos, mallaVista); mesa.seleccionar(state.sel, false); }
  pintarBarra();
  pintarSeleccion();
  pintarLista();
  $("tl-vacia").hidden = state.p.objetos.length > 0 || !!state.previa;
  $("tl-vacia").textContent = t("taller.empty");
  if ($("tl-nombre") !== document.activeElement) $("tl-nombre").value = state.p.nombre;
  document.title = `${state.p.nombre} · ${t("taller.sub")} · El Motorcito`;
}
function seleccionar(ids) {
  state.sel = ids.filter((id) => objeto(id));
  mesa?.seleccionar(state.sel, false);
  pintarSeleccion();
  pintarLista();
  pintarBarra();
}
// tocar una pieza de un grupo elige el grupo entero
function conGrupo(id) {
  const o = objeto(id);
  if (!o || !o.grupo) return [id];
  return state.p.objetos.filter((x) => x.grupo === o.grupo).map((x) => x.id);
}

function deshacer() { const r = state.hist.deshacer(); if (r) { state.p = r.p; tras("undo", r.etiqueta); } }
function rehacer() { const r = state.hist.rehacer(); if (r) { state.p = r.p; tras("redo", r.etiqueta); } }
function tras(cual, etiqueta) {
  state.sel = state.sel.filter((id) => objeto(id));
  avisar(t(cual === "undo" ? "taller.undone" : "taller.redone", { que: t("taller.step_" + etiqueta) !== "taller.step_" + etiqueta ? t("taller.step_" + etiqueta) : etiqueta }), "ok");
  pintar();
  guardarPronto();
}

// ------------------------------------------------------------------ mensajes
let tAviso = 0;
let avisoHasta = 0;
function avisar(msg, tipo = "info") {
  const el = $("tl-guardado");
  clearTimeout(tAviso);
  const dura = tipo === "err" ? 8000 : 3500;
  avisoHasta = Date.now() + dura - 100;
  el.dataset.tipo = tipo;
  el.textContent = msg;
  tAviso = setTimeout(() => pintarGuardado(true), dura);
}
function pintarGuardado(forzar = false) {
  const g = state.guardado, el = $("tl-guardado");
  if (!forzar && g.estado !== "error" && Date.now() < avisoHasta) return;   // primero se lee el aviso
  avisoHasta = 0;
  el.dataset.tipo = g.estado === "error" ? "err" : g.estado === "ok" ? "ok" : "info";
  if (g.estado === "ok") el.innerHTML = `<span aria-hidden="true">✓</span> ${esc(t("taller.saved_device", { hora: fmtFecha(g.cuando, { hour: "2-digit", minute: "2-digit" }) }))}`;
  else if (g.estado === "guardando") el.textContent = t("taller.saving");
  else if (g.estado === "error") el.innerHTML = `${esc(t("taller.save_failed"))} <button type="button" class="link" data-testid="tl-reintentar-guardar">${esc(t("taller.retry"))}</button>`;
  else el.textContent = t("taller.not_saved");
  el.querySelector("[data-testid=tl-reintentar-guardar]")?.addEventListener("click", () => guardar());
}

// ------------------------------------------------------------------ guardar en este dispositivo
let tGuardar = 0;
function guardarPronto() { clearTimeout(tGuardar); tGuardar = setTimeout(guardar, 500); }
async function guardar() {
  clearTimeout(tGuardar);
  state.guardado = { estado: "guardando", cuando: null };
  pintarGuardado();
  try {
    // primero las mallas (por clave), después el proyecto: si algo falla, el anterior queda
    for (const o of state.p.objetos) {
      if (!o.malla || state.mallasGuardadas?.has(o.malla)) continue;
      const m = state.mallas.get(o.malla);
      if (m) await A.escribir("mallas", o.malla, { v: m.v, t: m.t });
      (state.mallasGuardadas ||= new Set()).add(o.malla);
    }
    if (window.__TALLER_FALLAR_GUARDADO) throw new Error("falla simulada");
    await A.escribir("proyectos", state.p.id, { proyecto: state.p, miniatura: mesa?.captura(240) || "", escrito: new Date().toISOString() });
    try { localStorage.setItem(ACTUAL, state.p.id); } catch {}
    state.guardado = { estado: "ok", cuando: new Date() };
    state.pasosGuardados++;
  } catch (e) {
    state.guardado = { estado: "error", cuando: null, error: e.message };
    state.errores.push("guardar: " + e.message);
  }
  pintarGuardado();
}

async function registrarMalla(m) {
  const k = await A.claveDeMalla(m);
  state.mallas.set(k, m);
  return k;
}

async function abrirProyecto(id) {
  const r = await A.leer("proyectos", id);
  if (!r) throw new Error(t("taller.project_missing"));
  const p = validarProyecto(r.proyecto);
  const faltan = [];
  for (const o of p.objetos) {
    if (!o.malla || state.mallas.has(o.malla)) continue;
    const m = await A.leerMalla(o.malla);
    if (m) { state.mallas.set(o.malla, m); (state.mallasGuardadas ||= new Set()).add(o.malla); } else faltan.push(o.nombre);
  }
  state.p = p;
  state.sel = [];
  state.hist.reiniciar(p);
  state.guardado = { estado: "ok", cuando: new Date(r.escrito) };
  try { localStorage.setItem(ACTUAL, p.id); } catch {}
  pintar();
  pintarGuardado();
  mesa?.encuadrar();
  if (faltan.length) avisar(t("taller.missing_meshes", { lista: faltan.join(", ") }), "err");
}

function empezarMesa(nombre) {
  state.p = proyectoVacio(nombre || t("taller.untitled"));
  state.sel = [];
  state.hist.reiniciar(state.p);
  state.guardado = { estado: "nuevo", cuando: null };
  pintar();
  pintarGuardado();
}

// ------------------------------------------------------------------ agregar piezas (con vista previa)
// items: [{ nombre, color, malla (local, apoyada), tipo, origen, forma, texto, M? (relativa) }]
function proponer(items, { titulo, origen, alConfirmar, separadas = true } = {}) {
  // a la derecha de lo que ya hay, apoyadas en la mesa
  const hay = cajaDe(state.p.objetos.map((o) => o.id));
  const cajas = items.map((it) => G.caja(it.malla, it.M || G.IDENTIDAD));
  const ancho = cajas.reduce((s, b) => s + b.tam[0], 0) + (items.length - 1) * 6;
  let x = hay ? hay.max[0] + 8 : -ancho / 2;
  const relativas = items.some((it) => it.M);           // un conjunto o un archivo con varias piezas: se respeta cómo vienen
  const ubic = [];
  if (relativas) {
    const B = { min: [0, 1, 2].map((k) => Math.min(...cajas.map((b) => b.min[k]))), max: [0, 1, 2].map((k) => Math.max(...cajas.map((b) => b.max[k]))) };
    const dx = (hay ? hay.max[0] + 8 : -(B.max[0] - B.min[0]) / 2) - B.min[0], dy = -(B.min[1] + B.max[1]) / 2, dz = -B.min[2];
    for (const it of items) {
      const Mi = it.M || G.IDENTIDAD;
      const p = G.punto(Mi, 0, 0, 0);
      ubic.push({ pos: [p[0] + dx, p[1] + dy, p[2] + dz], M: G.componer(G.matriz([dx, dy, dz]), Mi) });
    }
  } else {
    items.forEach((it, i) => {
      const b = cajas[i];
      const pos = [x - b.min[0], -(b.min[1] + b.max[1]) / 2, -b.min[2]];
      x += b.tam[0] + 6;
      ubic.push({ pos, M: G.matriz(pos) });
    });
  }
  state.previa = { items, ubic, titulo, origen, alConfirmar, separadas };
  if (celu.matches && state.panel) abrirCajon("");            // en el celular, la vista previa necesita la pantalla
  mesa?.mostrarFantasmas(items.map((it, i) => ({ malla: it.malla, M: ubic[i].M })));
  pintarPrevia();
  pintar();
}

function pintarPrevia() {
  const P = state.previa, el = $("tl-previa");
  el.hidden = !P;
  if (!P) { el.innerHTML = ""; return; }
  const n = P.items.length;
  el.innerHTML = `<div class="tl-previa-cab"><strong>${esc(P.titulo || t("taller.preview_title", { n }))}</strong>
      <span class="muted">${esc(t("taller.preview_meta", { n, origen: P.origen || "" }))}</span></div>
    <ul class="tl-previa-lista">${P.items.map((it) => `<li><img alt="" src="${miniatura(it.malla, it.color, it.M)}"><span>${esc(it.nombre)}</span></li>`).join("")}</ul>
    <p class="hint small">${esc(t("taller.preview_hint"))}</p>
    ${n > 1 ? `<label class="check"><input type="checkbox" id="tl-separadas" data-testid="tl-separadas" ${P.separadas === false ? "" : "checked"}> ${esc(t("taller.keep_separate"))}</label>` : ""}
    <div class="tl-previa-acc">
      <button type="button" data-testid="tl-previa-cancelar" id="tl-previa-cancelar">${esc(t("common.cancel"))}</button>
      <button type="button" class="primary" data-testid="tl-previa-agregar" id="tl-previa-agregar">${esc(n === 1 ? t("taller.add_to_table") : t("taller.add_n", { n }))}</button>
    </div>`;
  $("tl-previa-cancelar").addEventListener("click", cancelarPrevia);
  $("tl-previa-agregar").addEventListener("click", confirmarPrevia);
  $("tl-previa-agregar").focus({ preventScroll: true });
}
function cancelarPrevia() {
  state.previa = null;
  mesa?.mostrarFantasmas([]);
  pintarPrevia();
  pintar();
}
async function confirmarPrevia() {
  const P = state.previa;
  if (!P) return;
  const separadas = $("tl-separadas") ? $("tl-separadas").checked : true;
  const grupo = !separadas && P.items.length > 1 ? nuevoId("g") : null;
  if (grupo) state.p.grupos.push({ id: grupo, nombre: P.titulo || t("taller.group_name") });
  const ids = [];
  for (let i = 0; i < P.items.length; i++) {
    const it = P.items[i], u = P.ubic[i];
    const clave = await registrarMalla(it.malla);
    const o = nuevoObjeto({ nombre: it.nombre, tipo: it.tipo || "malla", malla: clave, color: it.color || colorLibre(state.p),
      origen: it.origen || null, forma: it.forma || null, texto: it.texto || null, modo: it.modo || "solido",
      pos: u.pos, rot: it.rot || [0, 0, 0], esc: it.esc || [1, 1, 1], grupo });
    if (it.M) {                                        // ubicación relativa del conjunto
      const Mu = u.M;
      o.pos = [Mu[3], Mu[7], Mu[11]];
      const k = Math.hypot(Mu[0], Mu[4], Mu[8]);
      o.esc = [k, Math.hypot(Mu[1], Mu[5], Mu[9]), Math.hypot(Mu[2], Mu[6], Mu[10])];
      o.rot = [0, 0, Math.round(Math.atan2(Mu[4], Mu[0]) * 180 / Math.PI * 1000) / 1000];
    }
    state.p.objetos.push(o);
    ids.push(o.id);
  }
  state.previa = null;
  mesa?.mostrarFantasmas([]);
  pintarPrevia();
  P.alConfirmar?.(ids);
  confirmar("agregar");
  seleccionar(ids.length === 1 ? ids : ids);
  avisar(t("taller.added_n", { n: ids.length }), "ok");
}

// ------------------------------------------------------------------ miniaturas (de frente y un poco desde arriba, sombreadas)
function miniatura(m, color = PALETA[0], Mx = null, W = 72, H = 52) {
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const cx = c.getContext("2d");
  if (!m) return c.toDataURL();
  const mw = Mx ? G.aplicar(m, Mx) : m;
  const a = 50 * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
  // pantalla: x = x; y = z·cos + y·sen (se mira desde adelante y arriba); profundidad = y·cos − z·sen
  const v = mw.v, tr = mw.t, n = tr.length / 3;
  const P = new Float32Array(v.length / 3 * 3);
  for (let i = 0, j = 0; i < v.length; i += 3, j += 3) { P[j] = v[i]; P[j + 1] = v[i + 2] * ca + v[i + 1] * sa; P[j + 2] = v[i + 1] * ca - v[i + 2] * sa; }
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (let i = 0; i < P.length; i += 3) { x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); y0 = Math.min(y0, P[i + 1]); y1 = Math.max(y1, P[i + 1]); }
  const k = Math.min((W - 6) / ((x1 - x0) || 1), (H - 6) / ((y1 - y0) || 1));
  const ox = (W - (x1 - x0) * k) / 2, oy = (H - (y1 - y0) * k) / 2;
  const orden = [], paso = Math.max(1, Math.floor(n / 8000));
  for (let i = 0; i < n; i += paso) orden.push([i, (P[tr[i * 3] * 3 + 2] + P[tr[i * 3 + 1] * 3 + 2] + P[tr[i * 3 + 2] * 3 + 2]) / 3]);
  orden.sort((p, q) => q[1] - p[1]);                  // del fondo hacia adelante
  const base = [1, 3, 5].map((o) => parseInt(String(color).slice(o, o + 2), 16) || 0);
  for (const [i] of orden) {
    const A = tr[i * 3] * 3, B = tr[i * 3 + 1] * 3, D = tr[i * 3 + 2] * 3;
    const vx = v[B] - v[A], vy = v[B + 1] - v[A + 1], vz = v[B + 2] - v[A + 2], qx = v[D] - v[A], qy = v[D + 1] - v[A + 1], qz = v[D + 2] - v[A + 2];
    const nx = vy * qz - vz * qy, ny = vz * qx - vx * qz, nz = vx * qy - vy * qx, l = Math.hypot(nx, ny, nz) || 1;
    if (ny * ca - nz * sa >= 0) continue;              // de espaldas (se mira hacia +y y hacia abajo)
    const luz = 0.5 + 0.5 * Math.max(0, (nz * 0.75 - ny * 0.45 - nx * 0.3) / l);
    cx.fillStyle = "#" + base.map((x) => Math.round(Math.min(255, x * luz)).toString(16).padStart(2, "0")).join("");
    cx.strokeStyle = cx.fillStyle;
    cx.lineWidth = 0.6;
    cx.beginPath();
    cx.moveTo(ox + (P[A] - x0) * k, H - (oy + (P[A + 1] - y0) * k));
    cx.lineTo(ox + (P[B] - x0) * k, H - (oy + (P[B + 1] - y0) * k));
    cx.lineTo(ox + (P[D] - x0) * k, H - (oy + (P[D + 1] - y0) * k));
    cx.closePath();
    cx.fill();
    cx.stroke();
  }
  return c.toDataURL();
}

// ------------------------------------------------------------------ barra de acciones
function pintarBarra() {
  const b = $("tl-barra");
  b.querySelector("[data-acc=deshacer]").disabled = !state.hist.puedeDeshacer;
  b.querySelector("[data-acc=rehacer]").disabled = !state.hist.puedeRehacer;
  const hay = state.sel.length > 0;
  for (const k of ["alinear", "agrupar"]) b.querySelector(`[data-acc=${k}]`).disabled = !hay;
  const g = b.querySelector("[data-acc=agrupar]");
  const enGrupo = hay && state.sel.every((id) => objeto(id)?.grupo) && new Set(state.sel.map((id) => objeto(id).grupo)).size === 1;
  g.querySelector("[data-i18n]").textContent = enGrupo ? t("taller.ungroup") : t("taller.group");
  g.dataset.desagrupar = enGrupo ? "1" : "";
  g.disabled = !hay || (!enGrupo && state.sel.length < 2);
  for (const m of b.querySelectorAll("[data-modo]")) m.setAttribute("aria-checked", String(m.dataset.modo === (mesa?.modo || "mover")));
  $("tl-exportar").disabled = !state.p.objetos.some((o) => o.modo !== "hueco");
}

// ------------------------------------------------------------------ panel de la pieza elegida
function medidasDe(o) { const b = cajaMundo(o); return b ? b.tam : [0, 0, 0]; }

function pintarSeleccion() {
  const el = $("tl-sel");
  document.querySelector(".tl").dataset.sel = state.sel.length ? "1" : "";
  const sel = state.sel.map(objeto).filter(Boolean);
  if (!sel.length) {
    el.innerHTML = `<p class="muted small" data-testid="tl-sin-sel">${esc(t("taller.no_selection"))}</p>`;
    return;
  }
  if (sel.length > 1) {
    const B = cajaDe(state.sel);
    el.innerHTML = `<div class="tl-sel-cab"><h2>${esc(t("taller.n_selected", { n: sel.length }))}</h2></div>
      <p class="tl-medida" data-testid="tl-medida-grupo">${mm(B.tam[0])} × ${mm(B.tam[1])} × ${mm(B.tam[2])} mm</p>
      <div class="tl-sel-acc">
        <button type="button" data-testid="tl-unir" id="tl-unir">${esc(t("taller.merge"))}</button>
        <button type="button" data-testid="tl-duplicar" data-acc2="duplicar">${esc(t("taller.duplicate"))}</button>
        <button type="button" data-testid="tl-borrar" data-acc2="borrar">${esc(t("common.delete"))}</button>
      </div>
      <p class="hint small">${esc(t("taller.merge_hint"))}</p>`;
    $("tl-unir").addEventListener("click", unir);
    cablearAcc2(el);
    return;
  }
  const o = sel[0], [ax, ay, az] = medidasDe(o), B = cajaMundo(o);
  const esHueco = o.modo === "hueco", convexa = o.forma && G.FORMAS[o.forma.tipo]?.convexa;
  const regen = o.tipo === "generador" && o.origen?.herramienta && CONECTADOS[o.origen.herramienta] && rolDe(o.origen.herramienta, o.origen.parte) === "texto";
  const destinos = state.p.objetos.filter((x) => x.id !== o.id && x.modo !== "hueco");
  const gruposDestino = state.p.grupos.filter((g) => destinos.some((x) => x.grupo === g.id));
  const tipoTxt = { generador: t("taller.kind_generator", { tool: o.origen?.titulo || o.origen?.herramienta || "" }), malla: t("taller.kind_mesh"), forma: t("taller.kind_shape"), texto: t("taller.kind_text") }[o.tipo] || "";
  el.innerHTML = `
    <div class="tl-sel-cab"><img alt="" class="tl-sel-mini" src="${miniatura(mallaFinal(o), o.color)}">
      <div><input class="tl-sel-nombre" id="tl-sel-nombre" data-testid="tl-sel-nombre" value="${esc(o.nombre)}" aria-label="${esc(t("taller.piece_name"))}" maxlength="40">
      <p class="muted small" data-testid="tl-sel-tipo">${esc(tipoTxt)}</p></div></div>
    ${o.tipo === "malla" ? `<p class="tl-nota" data-testid="tl-nota-malla">${esc(t("taller.mesh_note"))}</p>` : ""}
    ${o.tipo === "generador" && !regen ? `<p class="tl-nota" data-testid="tl-nota-generador">${esc(o.origen?.herramienta && CONECTADOS[o.origen.herramienta] ? t("taller.gen_base_note") : t("taller.gen_note"))}</p>` : ""}
    ${o.apoyo?.revisar ? `<p class="tl-nota err" data-testid="tl-revisar">${esc(t("taller.rest_review"))}</p>` : ""}
    ${o.forma ? `<div class="seg tl-modo-pieza" role="radiogroup" aria-label="${esc(t("taller.solid_or_hole"))}">
      <button type="button" role="radio" data-modo-pieza="solido" data-testid="tl-solido" aria-checked="${!esHueco}">${esc(t("taller.solid"))}</button>
      <button type="button" role="radio" data-modo-pieza="hueco" data-testid="tl-hueco" aria-checked="${esHueco}" ${convexa ? "" : "disabled"}>${esc(t("taller.hole"))}</button></div>
      ${convexa ? "" : `<p class="hint small">${esc(t("taller.hole_convex"))}</p>`}` : ""}
    ${esHueco ? `<div class="tl-hueco" data-testid="tl-panel-hueco">
      <p class="tl-nota"><span aria-hidden="true">ⓘ</span> ${esc(t("taller.hole_note"))}</p>
      <label>${esc(t("taller.drill"))}<select id="tl-destino" data-testid="tl-destino">${gruposDestino.map((g) => `<option value="g:${g.id}" ${"g:" + g.id === o.destino ? "selected" : ""}>${esc(g.nombre)} (${esc(t("taller.group_chip").toLowerCase())})</option>`).join("")}${destinos.map((d) => `<option value="${d.id}" ${d.id === o.destino ? "selected" : ""}>${esc(d.nombre)}</option>`).join("")}</select></label>
      <button type="button" class="primary" id="tl-aplicar-corte" data-testid="tl-aplicar-corte" ${destinos.length ? "" : "disabled"}>${esc(t("taller.apply_cut"))}</button>
      <p class="tl-aviso" id="tl-aviso-corte" data-testid="tl-aviso-corte" role="alert"></p></div>` : ""}
    ${regen ? textoGeneradorHtml(o) : ""}
    ${o.tipo === "texto" ? textoPropioHtml(o) : ""}
    ${o.forma ? formaHtml(o) : ""}
    <h3 class="tl-h3">${esc(t("taller.size"))} <button type="button" class="tl-candado" id="tl-candado" data-testid="tl-candado" aria-pressed="${state.bloqueoMedidas}" aria-label="${esc(t("taller.keep_proportions"))}" title="${esc(t("taller.keep_proportions"))}">${state.bloqueoMedidas ? "🔒" : "🔓"}</button></h3>
    <div class="tl-campos">
      ${campo("ancho", t("taller.width"), ax)}${campo("fondo", t("taller.depth"), ay)}${campo("alto", t("taller.height"), az)}
    </div>
    <h3 class="tl-h3">${esc(t("taller.position"))}</h3>
    <div class="tl-campos">
      ${campo("x", "X", (B.min[0] + B.max[0]) / 2)}${campo("y", "Y", (B.min[1] + B.max[1]) / 2)}${campo("z", t("taller.over_table"), B.min[2])}
    </div>
    <h3 class="tl-h3">${esc(t("taller.rotation"))}</h3>
    <div class="tl-campos">${campo("rx", "X", o.rot[0], "°")}${campo("ry", "Y", o.rot[1], "°")}${campo("rz", "Z", o.rot[2], "°")}</div>
    ${esHueco ? "" : `<h3 class="tl-h3">${esc(t("taller.color"))}</h3>
    <div class="tl-colores" role="radiogroup" aria-label="${esc(t("taller.color"))}">${coloresHtml(o)}</div>`}
    ${o.ops?.length ? `<h3 class="tl-h3">${esc(t("taller.cuts"))}</h3><ul class="tl-cortes" data-testid="tl-cortes">${o.ops.map((op, i) => `<li>${esc(op.nombre || t("taller.cut"))}
      <button type="button" class="link" data-editar-corte="${i}" data-testid="tl-editar-corte-${i}">${esc(t("taller.edit"))}</button></li>`).join("")}</ul>` : ""}
    <div class="tl-sel-acc">
      <button type="button" data-testid="tl-duplicar" data-acc2="duplicar">${esc(t("taller.duplicate"))}</button>
      <button type="button" data-testid="tl-borrar" data-acc2="borrar">${esc(t("common.delete"))}</button>
    </div>`;
  cablearSeleccion(o);
}

const campo = (k, etiqueta, valor, unidad = "mm") => `<label class="tl-campo"><span>${esc(etiqueta)}</span>
  <span class="tl-campo-in"><button type="button" class="tl-paso" data-paso="-1" data-campo="${k}" aria-label="${esc(t("taller.less", { que: etiqueta }))}">−</button>
  <input type="text" inputmode="decimal" data-campo="${k}" data-testid="tl-c-${k}" value="${mm(valor)}" aria-label="${esc(etiqueta)} (${unidad})">
  <button type="button" class="tl-paso" data-paso="1" data-campo="${k}" aria-label="${esc(t("taller.more", { que: etiqueta }))}">+</button></span>
  <span class="tl-unidad" aria-hidden="true">${unidad}</span></label>`;

function coloresHtml(o) {
  const usados = [...new Set([...state.p.objetos.map((x) => x.color), ...PALETA])].slice(0, 10);
  return usados.map((c) => `<button type="button" role="radio" class="tl-color" data-color="${c}" data-testid="tl-color-${c.slice(1)}" aria-checked="${c === o.color}" title="${esc(nombreDe(c))}" aria-label="${esc(nombreDe(c))}"><span style="background:${c}"></span></button>`).join("")
    + `<label class="tl-color-mas"><span class="visually-hidden">${esc(t("taller.more_colors"))}</span><select data-testid="tl-color-lista" id="tl-color-lista"><option value="">${esc(t("taller.more_colors"))}</option>${PLA_BASIC.map(([n, c]) => `<option value="${c.toLowerCase()}">${esc(n)}</option>`).join("")}</select></label>`;
}

function textoGeneradorHtml(o) {
  const T = textoDe(o.origen.herramienta), opts = o.origen.opts || {};
  const valor = String(opts[T.campo] || "").split(/\n/)[0];
  return `<div class="tl-texto" data-testid="tl-texto-gen">
    <label>${esc(t("taller.text"))}<input id="tl-texto-valor" data-testid="tl-texto-valor" value="${esc(valor)}" maxlength="${T.max}" autocomplete="off" spellcheck="false"></label>
    <label>${esc(t("taller.letter_height"))}<input id="tl-texto-alto" data-testid="tl-texto-alto" type="number" min="6" max="40" step="0.5" value="${esc(opts[T.alto] ?? 14)}"></label>
    <button type="button" class="primary" id="tl-texto-aplicar" data-testid="tl-texto-aplicar">${esc(t("taller.apply_text"))}</button>
    <p class="hint small">${esc(t("taller.regen_hint", { tool: t("tool." + o.origen.herramienta) }))}</p>
    <p class="tl-aviso" id="tl-texto-aviso" data-testid="tl-texto-aviso" role="alert"></p></div>`;
}
function textoPropioHtml(o) {
  const T = o.texto;
  return `<div class="tl-texto" data-testid="tl-texto-propio">
    <label>${esc(t("taller.text"))}<input id="tl-texto-valor" data-testid="tl-texto-valor" value="${esc(T.valor)}" maxlength="${MAX_TEXTO}" autocomplete="off" spellcheck="false"></label>
    <label>${esc(t("taller.font"))}<select id="tl-texto-fuente" data-testid="tl-texto-fuente">${FUENTES_TEXTO.map(([id, n]) => `<option value="${id}" ${id === T.fuente ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label>
    <div class="tl-campos2"><label>${esc(t("taller.letter_height"))}<input id="tl-texto-alto" data-testid="tl-texto-alto" type="number" min="3" max="120" step="0.5" value="${T.alto}"></label>
    <label>${esc(t("taller.thickness"))}<input id="tl-texto-grosor" data-testid="tl-texto-grosor" type="number" min="0.6" max="40" step="0.2" value="${T.grosor}"></label></div>
    <button type="button" class="primary" id="tl-texto-aplicar" data-testid="tl-texto-aplicar">${esc(t("taller.apply_text"))}</button>
    <p class="tl-aviso" id="tl-texto-aviso" data-testid="tl-texto-aviso" role="alert"></p></div>`;
}
function formaHtml(o) {
  const F = G.FORMAS[o.forma.tipo], md = { ...F.medidas, ...o.forma.medidas };
  const nombres = { ancho: t("taller.width"), fondo: t("taller.depth"), alto: t("taller.height"), diametro: t("taller.diameter"), interior: t("taller.inner") };
  return `<div class="tl-forma" data-testid="tl-forma-medidas"><h3 class="tl-h3">${esc(t("taller.shape_measures"))}</h3><div class="tl-campos">
    ${Object.keys(F.medidas).map((k) => `<label class="tl-campo"><span>${esc(nombres[k] || k)}</span><span class="tl-campo-in">
      <input type="text" inputmode="decimal" data-forma="${k}" data-testid="tl-f-${k}" value="${mm(md[k])}" aria-label="${esc(nombres[k] || k)} (mm)"></span><span class="tl-unidad" aria-hidden="true">mm</span></label>`).join("")}
  </div></div>`;
}

function cablearAcc2(el) {
  for (const b of el.querySelectorAll("[data-acc2]")) b.addEventListener("click", () => (b.dataset.acc2 === "borrar" ? borrar() : duplicar()));
}

function cablearSeleccion(o) {
  const el = $("tl-sel");
  cablearAcc2(el);
  $("tl-sel-nombre").addEventListener("change", (e) => { o.nombre = e.target.value.trim() || o.nombre; confirmar("renombrar"); });
  $("tl-candado").addEventListener("click", () => { state.bloqueoMedidas = !state.bloqueoMedidas; pintarSeleccion(); });
  // campos: Enter o salir del campo confirma; los − y + cambian de a 1 (mm o grados)
  for (const inp of el.querySelectorAll("input[data-campo]")) {
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); inp.blur(); } if (e.key === "Escape") { inp.value = inp.defaultValue; inp.blur(); } });
    inp.addEventListener("change", () => ponerCampo(o, inp.dataset.campo, inp.value));
  }
  for (const b of el.querySelectorAll(".tl-paso")) {
    b.addEventListener("click", () => {
      const inp = el.querySelector(`input[data-campo="${b.dataset.campo}"]`);
      const v = numero(inp.value);
      if (v === null) return;
      ponerCampo(o, b.dataset.campo, String(v + +b.dataset.paso * (b.dataset.campo.startsWith("r") ? 15 : state.p.ajuste || 1)));
    });
  }
  for (const inp of el.querySelectorAll("input[data-forma]")) {
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); inp.blur(); } });
    inp.addEventListener("change", () => cambiarForma(o, inp.dataset.forma, inp.value));
  }
  for (const b of el.querySelectorAll("[data-modo-pieza]")) b.addEventListener("click", () => {
    if (b.disabled || o.modo === b.dataset.modoPieza) return;
    o.modo = b.dataset.modoPieza;
    if (o.modo === "hueco" && !o.destino) o.destino = destinoProbable(o);
    confirmar(o.modo === "hueco" ? "hueco" : "solido");
  });
  $("tl-destino")?.addEventListener("change", (e) => { o.destino = e.target.value; confirmar("destino"); });
  $("tl-aplicar-corte")?.addEventListener("click", () => aplicarCorte(o));
  for (const b of el.querySelectorAll(".tl-color")) b.addEventListener("click", () => { o.color = b.dataset.color; confirmar("color"); });
  $("tl-color-lista")?.addEventListener("change", (e) => { if (e.target.value) { o.color = e.target.value; confirmar("color"); } });
  $("tl-texto-aplicar")?.addEventListener("click", () => (o.tipo === "texto" ? aplicarTextoPropio(o) : aplicarTextoGenerador(o)));
  $("tl-texto-valor")?.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); $("tl-texto-aplicar").click(); } });
  for (const b of el.querySelectorAll("[data-editar-corte]")) b.addEventListener("click", () => editarCorte(o, +b.dataset.editarCorte));
}

function numero(s) {
  const v = parseFloat(String(s).replace(",", ".").replace(/[^\d.+-]/g, ""));
  return Number.isFinite(v) ? v : null;
}

// medidas y ubicación escritas
function ponerCampo(o, k, valor) {
  const v = numero(valor);
  if (v === null) { pintarSeleccion(); return; }
  const B = cajaMundo(o);
  if (k === "ancho" || k === "fondo" || k === "alto") {
    const eje = { ancho: 0, fondo: 1, alto: 2 }[k];
    if (v <= 0.2 || v > 2000) { avisar(t("taller.bad_size"), "err"); pintarSeleccion(); return; }
    const f = v / B.tam[eje];
    if (!Number.isFinite(f) || Math.abs(f - 1) < 1e-6) { pintarSeleccion(); return; }
    const fondo = [B.min[0], B.min[1], B.min[2]], centro = [(B.min[0] + B.max[0]) / 2, (B.min[1] + B.max[1]) / 2];
    if (state.bloqueoMedidas) o.esc = o.esc.map((x) => x * f);
    else o.esc[ejeLocal(o, eje)] *= f;
    // se escala desde la base, sin moverla del lugar
    const B2 = cajaMundo(o);
    o.pos = [o.pos[0] + centro[0] - (B2.min[0] + B2.max[0]) / 2, o.pos[1] + centro[1] - (B2.min[1] + B2.max[1]) / 2, o.pos[2] + fondo[2] - B2.min[2]];
    confirmar("escalar");
    return;
  }
  if (k === "x") o.pos[0] += v - (B.min[0] + B.max[0]) / 2;
  else if (k === "y") o.pos[1] += v - (B.min[1] + B.max[1]) / 2;
  else if (k === "z") o.pos[2] += v - B.min[2];
  else if (k === "rx" || k === "ry" || k === "rz") {
    const i = { rx: 0, ry: 1, rz: 2 }[k], z0 = B.min[2];
    o.rot[i] = ((v % 360) + 360) % 360;
    if (o.rot[i] > 180) o.rot[i] -= 360;
    const B2 = cajaMundo(o);
    o.pos[2] += z0 - B2.min[2];                         // girar no la hunde en la mesa
    confirmar("girar");
    return;
  }
  o.pos = o.pos.map((x) => Math.round(x * 1000) / 1000);
  confirmar("mover");
}
// el eje propio de la pieza que más se parece al eje de la mesa pedido
function ejeLocal(o, eje) {
  const R = G.matriz([0, 0, 0], o.rot, [1, 1, 1]);
  let mejor = 0, mv = -1;
  for (let j = 0; j < 3; j++) { const v = Math.abs(R[eje * 4 + j]); if (v > mv) { mv = v; mejor = j; } }
  return mejor;
}

async function cambiarForma(o, k, valor) {
  const v = numero(valor);
  if (v === null || v <= 0.2 || v > 1000) { avisar(t("taller.bad_size"), "err"); pintarSeleccion(); return; }
  const medidas = { ...G.FORMAS[o.forma.tipo].medidas, ...o.forma.medidas, [k]: v };
  if (o.forma.tipo === "tubo" && medidas.interior >= medidas.diametro - 0.8) { avisar(t("taller.tube_wall"), "err"); pintarSeleccion(); return; }
  o.forma = { ...o.forma, medidas };
  o.malla = await registrarMalla(G.forma(o.forma.tipo, medidas));
  if (o.tipo === "forma" && o.forma.tipo === "cilindro") o.nombre = o.nombre.replace(/Ø[\d.,]+ mm/, `Ø${mm(medidas.diametro)} mm`);
  confirmar("medidas");
}

function destinoProbable(o) {
  const b = cajaMundo(o);
  let mejor = null, area = 0;
  for (const x of state.p.objetos) {
    if (x.id === o.id || x.modo === "hueco") continue;
    const c = cajaMundo(x);
    const sx = Math.min(b.max[0], c.max[0]) - Math.max(b.min[0], c.min[0]), sy = Math.min(b.max[1], c.max[1]) - Math.max(b.min[1], c.min[1]);
    const a = Math.max(0, sx) * Math.max(0, sy);
    if (a > area || !mejor) { area = a; mejor = x.grupo ? "g:" + x.grupo : x.id; }
  }
  return mejor;
}

// ------------------------------------------------------------------ texto: del generador y propio
async function aplicarTextoGenerador(o) {
  const T = textoDe(o.origen.herramienta);
  const valor = $("tl-texto-valor").value.split(/\s+/).filter(Boolean).join(" ");
  const alto = numero($("tl-texto-alto").value);
  const aviso = $("tl-texto-aviso");
  if (!valor) { aviso.textContent = t("taller.text_empty"); return; }
  const fuenteId = o.origen.fuente;
  const piezas = state.p.objetos.filter((x) => x.origen?.fuente === fuenteId && x.tipo === "generador");
  const opts = { ...o.origen.opts, [T.campo]: valor, ...(alto ? { [T.alto]: alto } : {}) };
  $("tl-texto-aplicar").disabled = true;
  aviso.textContent = t("taller.regenerating");
  try {
    const r = await rearmar(o.origen.herramienta, opts);
    for (const x of piezas) {
      const parte = r.partes.find((p) => p.nombre === x.origen.parte);
      if (!parte) continue;
      x.malla = await registrarMalla(parte.malla);
      x.origen = { ...x.origen, opts };
      if (rolDe(x.origen.herramienta, x.origen.parte) === "texto") x.nombre = t("taller.text_name", { texto: valor });
    }
    recalcularApoyos(piezas.map((x) => x.id));
    confirmar("texto");
    avisar(t("taller.text_updated", { texto: valor }), "ok");
  } catch (e) {
    state.errores.push("rearmar: " + e.message);
    pintarSeleccion();
    $("tl-texto-aviso").innerHTML = `${esc(t("taller.regen_failed", { msg: e.message }))} <button type="button" class="link" data-testid="tl-texto-reintentar">${esc(t("taller.retry"))}</button>`;
    $("tl-texto-aviso").querySelector("button").addEventListener("click", () => { $("tl-texto-valor").value = valor; aplicarTextoGenerador(o); });
  }
}

async function armarTexto({ valor, fuente, alto, grosor }) {
  const f = await cargarFuente(fuente);
  const r = revisarTexto(valor, f);
  if (!r.texto) throw new Error(t("taller.text_empty"));
  if (r.largo > MAX_TEXTO) throw new Error(t("taller.text_long", { n: MAX_TEXTO }));
  if (r.falta.length) throw new Error(t("taller.text_missing", { lista: r.falta.join(" ") }));
  const m = mallaTexto(r.texto, f, { alto, grosor });
  if (!m) throw new Error(t("taller.text_empty"));
  return { malla: m, valor: r.texto };
}

async function aplicarTextoPropio(o) {
  const datos = { valor: $("tl-texto-valor").value, fuente: $("tl-texto-fuente").value, alto: numero($("tl-texto-alto").value) || o.texto.alto, grosor: numero($("tl-texto-grosor").value) || o.texto.grosor };
  try {
    const r = await armarTexto(datos);
    o.texto = { ...datos, valor: r.valor };
    o.malla = await registrarMalla(r.malla);
    o.nombre = t("taller.text_name", { texto: r.valor });
    recalcularApoyos([o.id]);
    confirmar("texto");
  } catch (e) {
    $("tl-texto-aviso").textContent = e.message;
  }
}

// ------------------------------------------------------------------ apoyos
// alturas de la superficie de arriba de una pieza bajo la huella de otra
function apoyoSobre(o, base) {
  const mb = G.aplicar(mallaFinal(base), M(base)), ac = G.acelerador(mb);
  const b = cajaMundo(o);
  const zs = [];
  const n = 7;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const x = b.min[0] + (b.max[0] - b.min[0]) * (i + 0.5) / n, y = b.min[1] + (b.max[1] - b.min[1]) * (j + 0.5) / n;
    const z = G.alturaEn(mb, x, y, ac);
    if (z !== null) zs.push(z);
  }
  return zs.length ? Math.max(...zs) : null;
}
function apoyarEncima(ids, baseId) {
  const base = objeto(baseId);
  const libres = ids.filter((id) => id !== baseId && !objeto(id)?.bloqueado);
  const fallan = [];
  for (const id of libres) {
    const o = objeto(id), z = apoyoSobre(o, base);
    if (z === null) { fallan.push(o.nombre); continue; }
    const b = cajaMundo(o);
    o.pos[2] += z - b.min[2];
    o.apoyo = { sobre: baseId, revisar: false };
  }
  if (fallan.length) { avisar(t("taller.not_over", { piezas: fallan.join(", "), base: base.nombre }), "err"); if (fallan.length === libres.length) return false; }
  confirmar("apoyar");
  const ok = libres.every((id) => fallan.includes(objeto(id).nombre) || hayContacto(objeto(id), base));
  if (ok) avisar(t("taller.contact_ok", { base: base.nombre }), "ok");
  return ok;
}
function hayContacto(o, base) {
  const z = apoyoSobre(o, base);
  return z !== null && Math.abs(cajaMundo(o).min[2] - z) < 0.05;
}
function apoyarEnLaMesa(ids) {
  for (const id of ids) {
    const o = objeto(id);
    if (!o || o.bloqueado) continue;
    o.pos[2] -= cajaMundo(o).min[2];
    o.apoyo = { sobre: "mesa", revisar: false };
  }
  confirmar("apoyar");
}
// cuando cambia una pieza (otro nombre, otra medida), lo que estaba apoyado encima se vuelve a apoyar
function recalcularApoyos(cambiadas) {
  for (const o of state.p.objetos) {
    if (!o.apoyo || o.apoyo.sobre === "mesa" || !cambiadas.includes(o.apoyo.sobre)) continue;
    const base = objeto(o.apoyo.sobre);
    const z = base ? apoyoSobre(o, base) : null;
    if (z === null) { o.apoyo.revisar = true; continue; }
    o.pos[2] += z - cajaMundo(o).min[2];
    o.apoyo.revisar = false;
  }
}

function elegirBase(titulo, alElegir) {
  const ids = state.sel;
  const otros = state.p.objetos.filter((x) => !ids.includes(x.id) && x.modo !== "hueco");
  if (!otros.length) { avisar(t("taller.no_other"), "err"); return; }
  dialogo(`<h2>${esc(titulo)}</h2>
    <p class="muted">${esc(t("taller.pick_surface"))}</p>
    <div class="tl-opciones" role="radiogroup">${otros.map((x, i) => `<label class="tl-opcion"><input type="radio" name="tl-base" value="${x.id}" ${i === 0 ? "checked" : ""} data-testid="tl-base-${i}">
      <img alt="" src="${miniatura(mallaFinal(x), x.color)}"><span>${esc(x.nombre)}</span></label>`).join("")}</div>
    <div class="tl-dlg-acc"><button type="button" data-cerrar data-testid="tl-dlg-cancelar">${esc(t("common.cancel"))}</button>
      <button type="button" class="primary" data-testid="tl-dlg-ok" id="tl-dlg-ok">${esc(t("taller.rest_here"))}</button></div>`);
  $("tl-dlg-ok").addEventListener("click", () => {
    const v = document.querySelector("input[name=tl-base]:checked")?.value;
    cerrarDialogo();
    if (v) alElegir(v);
  });
}

// ------------------------------------------------------------------ agrupar, unir, duplicar, borrar
function agrupar() {
  const b = $("tl-barra").querySelector("[data-acc=agrupar]");
  if (b.dataset.desagrupar) {
    const g = objeto(state.sel[0]).grupo;
    for (const o of state.p.objetos) if (o.grupo === g) o.grupo = null;
    state.p.grupos = state.p.grupos.filter((x) => x.id !== g);
    confirmar("desagrupar");
    avisar(t("taller.ungrouped"), "ok");
    return;
  }
  if (state.sel.length < 2) return;
  const g = nuevoId("g");
  state.p.grupos.push({ id: g, nombre: t("taller.group_name") });
  for (const id of state.sel) objeto(id).grupo = g;
  confirmar("agrupar");
  avisar(t("taller.grouped", { n: state.sel.length }), "ok");
}

async function unir() {
  const sel = state.sel.map(objeto).filter((o) => o && o.modo !== "hueco");
  if (sel.length < 2) return;
  const partes = sel.map((o) => G.aplicar(mallaFinal(o), M(o)));
  const unida = G.fusionar(partes);
  const B = G.caja(unida);
  const centro = [(B.min[0] + B.max[0]) / 2, (B.min[1] + B.max[1]) / 2, B.min[2]];
  const local = G.aplicar(unida, G.matriz(centro.map((x) => -x)));
  const o = nuevoObjeto({ nombre: t("taller.merged_name", { n: sel.length }), tipo: "malla", malla: await registrarMalla(local), color: sel[0].color,
    pos: centro, origen: { unidas: sel.map((x) => x.nombre) }, unida: true });
  state.p.objetos = state.p.objetos.filter((x) => !state.sel.includes(x.id));
  state.p.objetos.push(o);
  state.sel = [o.id];
  confirmar("unir");
  avisar(t("taller.merged_check"), "ok");
}

async function duplicar() {
  const nuevos = [];
  const grupos = new Map();
  for (const id of state.sel) {
    const o = objeto(id);
    const c = JSON.parse(JSON.stringify(o));
    c.id = nuevoId();
    c.pos = [o.pos[0] + 10, o.pos[1] + 10, o.pos[2]];
    if (o.grupo) { if (!grupos.has(o.grupo)) grupos.set(o.grupo, nuevoId("g")); c.grupo = grupos.get(o.grupo); }
    c.apoyo = null;
    state.p.objetos.push(c);
    nuevos.push(c.id);
  }
  for (const g of grupos.values()) state.p.grupos.push({ id: g, nombre: t("taller.group_name") });
  state.sel = nuevos;
  confirmar("duplicar");
}

function borrar() {
  const ids = new Set(state.sel);
  if (!ids.size) return;
  state.p.objetos = state.p.objetos.filter((o) => !ids.has(o.id));
  for (const o of state.p.objetos) if (o.apoyo && ids.has(o.apoyo.sobre)) o.apoyo.revisar = true;
  state.sel = [];
  confirmar("borrar");
  avisar(t("taller.deleted"), "ok");
}

// ------------------------------------------------------------------ Hueco: aplicar y editar el corte
function aplicarCorte(c) {
  const sel = $("tl-destino")?.value || c.destino || "";
  const av = $("tl-aviso-corte");
  const destinos = sel.startsWith("g:") ? state.p.objetos.filter((x) => x.grupo === sel.slice(2) && x.modo !== "hueco") : [objeto(sel)].filter(Boolean);
  if (!destinos.length) { av.textContent = t("taller.pick_target"); return; }
  const nombre = sel.startsWith("g:") ? (state.p.grupos.find((g) => g.id === sel.slice(2))?.nombre || t("taller.group_name")) : destinos[0].nombre;
  // ¿toca? ¿atraviesa? se mira con todo el destino junto, en la mesa (con la geometría original)
  const Cw = G.aplicar(G.forma(c.forma.tipo, { ...G.FORMAS[c.forma.tipo].medidas, ...c.forma.medidas }), M(c));
  let prueba;
  try { prueba = G.cortar(G.fusionar(destinos.map((d) => G.aplicar(mallaFinal(d), M(d)))), Cw); }
  catch (e) { av.textContent = t("taller.cut_failed", { msg: e.message }); return; }
  if (!prueba.toca) { av.textContent = t("taller.cut_misses", { pieza: nombre }); av.dataset.estado = "no_toca"; return; }
  const aplicar = () => {
    let retirado = 0;
    for (const d of destinos) {
      const Mrel = G.componer(G.invertir(M(d)), M(c));
      const op = { id: nuevoId("c"), tipo: "corte", forma: c.forma.tipo, medidas: { ...G.FORMAS[c.forma.tipo].medidas, ...c.forma.medidas }, M: Mrel, nombre: c.nombre };
      const r = resolverFinal(mallaFinal(d), [op], true);
      if (!r.toca) continue;                            // a esta parte del grupo no la toca
      d.ops = [...(d.ops || []), op];
      retirado += r.retirado;
    }
    state.p.objetos = state.p.objetos.filter((x) => x.id !== c.id);
    state.sel = sel.startsWith("g:") ? destinos.map((d) => d.id) : [destinos[0].id];
    confirmar("cortar");
    avisar(t("taller.cut_done", { pieza: nombre, mm3: mm(retirado) }), "ok");
  };
  if (!prueba.pasante) {
    av.dataset.estado = "no_pasante";
    av.innerHTML = `${esc(t("taller.cut_blind"))} <button type="button" class="link" data-testid="tl-corte-igual">${esc(t("taller.apply_anyway"))}</button>`;
    av.querySelector("button").addEventListener("click", aplicar);
    return;
  }
  aplicar();
}
// el corte vuelve a ser un cilindro (o la forma que era) en su lugar, para moverlo y aplicarlo de nuevo
async function editarCorte(o, i) {
  const op = o.ops[i];
  const Mw = G.componer(M(o), op.M);
  const malla = await registrarMalla(G.forma(op.forma, op.medidas));
  const pos = [Mw[3], Mw[7], Mw[11]];
  const esc2 = [Math.hypot(Mw[0], Mw[4], Mw[8]), Math.hypot(Mw[1], Mw[5], Mw[9]), Math.hypot(Mw[2], Mw[6], Mw[10])];
  const rz = Math.atan2(Mw[4] / esc2[0], Mw[0] / esc2[0]) * 180 / Math.PI;
  const c = nuevoObjeto({ nombre: op.nombre, tipo: "forma", forma: { tipo: op.forma, medidas: op.medidas }, malla, modo: "hueco", destino: o.id, pos, rot: [0, 0, rz], esc: esc2 });
  o.ops = o.ops.filter((_, j) => j !== i);
  state.p.objetos.push(c);
  state.sel = [c.id];
  confirmar("editar_corte");
}

// ------------------------------------------------------------------ lista de piezas
function pintarLista() {
  const ul = $("tl-lista");
  ul.innerHTML = state.p.objetos.map((o, i) => `<li class="tl-item ${state.sel.includes(o.id) ? "sel" : ""} ${o.modo === "hueco" ? "hueco" : ""}" data-id="${o.id}">
    <button type="button" class="tl-item-elegir" data-elegir="${o.id}" data-testid="tl-pieza-${i}" aria-pressed="${state.sel.includes(o.id)}">
      <img alt="" src="${miniaturaCache(o)}"><span class="tl-item-nombre">${esc(o.nombre)}</span>
      ${o.grupo ? `<span class="tl-chip">${esc(t("taller.group_chip"))}</span>` : ""}${o.modo === "hueco" ? `<span class="tl-chip">${esc(t("taller.hole"))}</span>` : ""}</button>
    <button type="button" class="tl-item-ico" data-ver="${o.id}" data-testid="tl-ver-${i}" aria-pressed="${o.visible !== false}" aria-label="${esc(t(o.visible !== false ? "taller.hide" : "taller.show", { nombre: o.nombre }))}">${o.visible !== false ? "👁" : "⌀"}</button>
    <button type="button" class="tl-item-ico" data-lock="${o.id}" data-testid="tl-lock-${i}" aria-pressed="${!!o.bloqueado}" aria-label="${esc(t(o.bloqueado ? "taller.unlock" : "taller.lock", { nombre: o.nombre }))}">${o.bloqueado ? "🔒" : "🔓"}</button></li>`).join("")
    || `<li class="muted small">${esc(t("taller.no_pieces"))}</li>`;
}
const minis = new Map();
function miniaturaCache(o) {
  const m = mallaFinal(o);
  const k = (o.malla || "") + JSON.stringify(o.ops || []) + o.color + o.modo;
  if (!minis.has(k)) minis.set(k, miniatura(m, o.modo === "hueco" ? PALETA[8] : o.color));
  return minis.get(k);
}
$("tl-lista").addEventListener("click", (e) => {
  const el = e.target.closest("[data-elegir]"), ver = e.target.closest("[data-ver]"), lock = e.target.closest("[data-lock]");
  if (el) {
    const id = el.dataset.elegir;
    seleccionar(e.shiftKey || e.ctrlKey || e.metaKey ? (state.sel.includes(id) ? state.sel.filter((x) => x !== id) : [...state.sel, id]) : conGrupo(id));
    mesa?.encuadrar(state.sel);
  } else if (ver) { const o = objeto(ver.dataset.ver); o.visible = o.visible === false; confirmar("ver"); }
  else if (lock) { const o = objeto(lock.dataset.lock); o.bloqueado = !o.bloqueado; confirmar("bloquear"); }
});

// ------------------------------------------------------------------ cajón: formas, texto, colección, importar, mesas
function abrirCajon(cual) {
  if (state.panel === cual) cual = "";
  state.panel = cual;
  document.querySelector(".tl").dataset.panel = cual;
  for (const b of document.querySelectorAll(".tl-rail [data-panel]")) b.setAttribute("aria-pressed", String(b.dataset.panel === cual));
  const caj = $("tl-cajon");
  caj.hidden = !cual;
  if (!cual) return;
  const titulos = { agregar: t("taller.add_title"), formas: t("taller.shapes"), texto: t("taller.text"), coleccion: t("taller.my_collection"), importar: t("taller.import_title"), mesas: t("taller.tables") };
  $("tl-cajon-titulo").textContent = titulos[cual];
  const cuerpo = $("tl-cajon-cuerpo");
  ({ agregar: cajonAgregar, formas: cajonFormas, texto: cajonTexto, coleccion: cajonColeccion, importar: cajonImportar, mesas: cajonMesas })[cual](cuerpo);
  caj.querySelector("button, input, select")?.focus({ preventScroll: true });
}
function cajonAgregar(c) {
  c.innerHTML = `<div class="tl-agregar">${["formas", "texto", "coleccion", "importar"].map((k) => `<button type="button" data-ir="${k}" data-testid="tl-ir-${k}">${esc(t("taller.add_" + k))}<small>${esc(t("taller.add_" + k + "_hint"))}</small></button>`).join("")}</div>`;
  for (const b of c.querySelectorAll("[data-ir]")) b.addEventListener("click", () => { state.panel = ""; abrirCajon(b.dataset.ir); });
}
function cajonFormas(c) {
  const nombres = { cubo: t("taller.s_cube"), cilindro: t("taller.s_cylinder"), esfera: t("taller.s_sphere"), cono: t("taller.s_cone"), tubo: t("taller.s_tube"), estrella: t("taller.s_star") };
  c.innerHTML = `<p class="hint small">${esc(t("taller.shapes_hint"))}</p><div class="tl-formas">${Object.keys(nombres).map((k) => `<button type="button" data-forma-nueva="${k}" data-testid="tl-forma-${k}">
    <img alt="" src="${miniatura(G.forma(k, {}), PALETA[["cubo", "cilindro", "esfera", "cono", "tubo", "estrella"].indexOf(k) % PALETA.length])}"><span>${esc(nombres[k])}</span></button>`).join("")}</div>`;
  for (const b of c.querySelectorAll("[data-forma-nueva]")) b.addEventListener("click", () => {
    const tipo = b.dataset.formaNueva, md = { ...G.FORMAS[tipo].medidas };
    const nombre = tipo === "cilindro" ? `${nombres[tipo]} Ø${mm(md.diametro)} mm` : nombres[tipo];
    proponer([{ nombre, tipo: "forma", forma: { tipo, medidas: md }, malla: G.forma(tipo, md), color: colorLibre(state.p) }], { titulo: nombres[tipo], origen: t("taller.origin_shapes") });
  });
}
function cajonTexto(c) {
  c.innerHTML = `<form class="tl-form" id="tl-form-texto" data-testid="tl-form-texto">
    <label>${esc(t("taller.text"))}<input id="tl-nt-valor" data-testid="tl-nt-valor" maxlength="${MAX_TEXTO}" required autocomplete="off" spellcheck="false" placeholder="${esc(t("taller.text_ph"))}"></label>
    <label>${esc(t("taller.font"))}<select id="tl-nt-fuente" data-testid="tl-nt-fuente">${FUENTES_TEXTO.map(([id, n]) => `<option value="${id}">${esc(n)}</option>`).join("")}</select></label>
    <div class="tl-campos2"><label>${esc(t("taller.letter_height"))}<input id="tl-nt-alto" data-testid="tl-nt-alto" type="number" min="3" max="120" step="0.5" value="12"></label>
    <label>${esc(t("taller.thickness"))}<input id="tl-nt-grosor" data-testid="tl-nt-grosor" type="number" min="0.6" max="40" step="0.2" value="4"></label></div>
    <button type="submit" class="primary" data-testid="tl-nt-agregar">${esc(t("taller.preview_text"))}</button>
    <p class="tl-aviso" id="tl-nt-aviso" data-testid="tl-nt-aviso" role="alert"></p></form>`;
  $("tl-form-texto").addEventListener("submit", async (e) => {
    e.preventDefault();
    const datos = { valor: $("tl-nt-valor").value, fuente: $("tl-nt-fuente").value, alto: numero($("tl-nt-alto").value) || 12, grosor: numero($("tl-nt-grosor").value) || 4 };
    try {
      const r = await armarTexto(datos);
      proponer([{ nombre: t("taller.text_name", { texto: r.valor }), tipo: "texto", texto: { ...datos, valor: r.valor }, malla: r.malla, color: colorLibre(state.p) }], { titulo: t("taller.text_name", { texto: r.valor }), origen: t("taller.origin_text") });
    } catch (err) { $("tl-nt-aviso").textContent = err.message; }
  });
}

// --- colección del taller (en este dispositivo): piezas 3D, conjuntos y proyectos, con carpetas
async function leerColeccion() {
  try { return (await A.todos("piezas")).map((x) => x.valor).sort((a, b) => b.creado.localeCompare(a.creado)); }
  catch { return []; }
}
async function cajonColeccion(c) {
  c.innerHTML = `<p class="muted small">${esc(t("common.loading"))}</p>`;
  const lista = await leerColeccion();
  if (state.panel !== "coleccion") return;
  const carpetas = [...new Set(lista.map((x) => x.carpeta || t("taller.folder_default")))];
  const filtro = c.dataset.carpeta || "";
  const vis = lista.filter((x) => !filtro || (x.carpeta || t("taller.folder_default")) === filtro);
  c.innerHTML = `<p class="hint small">${esc(t("taller.collection_hint"))}</p>
    ${carpetas.length > 1 ? `<div class="tl-carpetas" role="radiogroup" aria-label="${esc(t("taller.folders"))}"><button type="button" role="radio" data-carpeta="" aria-checked="${!filtro}">${esc(t("common.all"))}</button>${carpetas.map((n) => `<button type="button" role="radio" data-carpeta="${esc(n)}" aria-checked="${n === filtro}">${esc(n)}</button>`).join("")}</div>` : ""}
    ${vis.length ? `<ul class="tl-col" data-testid="tl-col-lista">${vis.map((x) => `<li><label class="tl-col-item" data-testid="tl-col-${esc(x.nombre)}">
      <input type="checkbox" value="${x.id}" data-testid="tl-col-chk-${esc(x.nombre)}"><img alt="" src="${x.miniatura || ""}">
      <span><b>${esc(x.nombre)}</b><small>${esc(t("taller.col_kind_" + x.tipo, { n: x.objetos?.length || 0 }))} · ${esc(x.carpeta || t("taller.folder_default"))}</small></span></label></li>`).join("")}</ul>
      <button type="button" class="primary" id="tl-col-agregar" data-testid="tl-col-agregar" disabled>${esc(t("taller.add_to_table"))}</button>`
      : `<p class="muted" data-testid="tl-col-vacia">${esc(t("taller.collection_empty"))}</p>`}
    <hr><button type="button" data-testid="tl-guardar-coleccion" id="tl-guardar-coleccion" ${state.p.objetos.length ? "" : "disabled"}>${esc(t("taller.save_copy"))}</button>`;
  for (const b of c.querySelectorAll("[data-carpeta]")) b.addEventListener("click", () => { c.dataset.carpeta = b.dataset.carpeta; cajonColeccion(c); });
  const chks = [...c.querySelectorAll(".tl-col input[type=checkbox]")];
  const btn = $("tl-col-agregar");
  const elegidos = () => chks.filter((x) => x.checked).map((x) => lista.find((y) => y.id === x.value));
  for (const k of chks) k.addEventListener("change", () => {
    const n = elegidos().length;
    btn.disabled = !n;
    btn.textContent = n > 1 ? t("taller.add_items_n", { n }) : t("taller.add_to_table");
  });
  btn?.addEventListener("click", () => agregarDeColeccion(elegidos()));
  $("tl-guardar-coleccion").addEventListener("click", dialogoGuardarCopia);
}
async function agregarDeColeccion(elegidos) {
  const items = [];
  for (const x of elegidos) {
    if (x.tipo === "proyecto") {
      for (const o of x.proyecto.objetos) {
        const m = await A.leerMalla(o.malla);
        if (m) items.push({ ...o, malla: m, M: G.matriz(o.pos, o.rot, o.esc), id: undefined });
      }
      continue;
    }
    for (const p of x.objetos) {
      const m = await A.leerMalla(p.malla);
      if (!m) continue;
      items.push({ nombre: p.nombre, color: p.color, tipo: "malla", malla: m, origen: { coleccion: x.nombre }, M: x.objetos.length > 1 || elegidos.length > 1 ? G.matriz(p.pos || [0, 0, 0]) : null });
    }
  }
  if (!items.length) { avisar(t("taller.collection_missing"), "err"); return; }
  // varios elegidos sueltos (no un conjunto): van uno al lado del otro
  if (elegidos.length > 1) items.forEach((it) => { it.M = null; });
  proponer(items, { titulo: elegidos.length === 1 ? elegidos[0].nombre : t("taller.add_items_n", { n: items.length }), origen: t("taller.origin_collection") });
}

function dialogoGuardarCopia() {
  leerColeccion().then((lista) => {
    const carpetas = [...new Set([t("taller.folder_default"), ...lista.map((x) => x.carpeta).filter(Boolean)])];
    const haySel = state.sel.length > 0;
    dialogo(`<h2>${esc(t("taller.save_copy"))}</h2>
      <form id="tl-form-guardar" class="tl-form" data-testid="tl-form-guardar">
        <label>${esc(t("taller.name"))}<input id="tl-g-nombre" data-testid="tl-g-nombre" required maxlength="60" value="${esc(state.p.nombre)}"></label>
        <label>${esc(t("taller.folder"))}<input id="tl-g-carpeta" data-testid="tl-g-carpeta" list="tl-carpetas" maxlength="40" value="${esc(carpetas[carpetas.length - 1])}"></label>
        <datalist id="tl-carpetas">${carpetas.map((n) => `<option value="${esc(n)}">`).join("")}</datalist>
        <fieldset class="tl-opciones"><legend>${esc(t("taller.save_as"))}</legend>
          <label class="tl-opcion"><input type="radio" name="tl-g-tipo" value="proyecto" checked data-testid="tl-g-proyecto"><span><b>${esc(t("taller.save_project"))}</b><small>${esc(t("taller.save_project_hint"))}</small></span></label>
          <label class="tl-opcion"><input type="radio" name="tl-g-tipo" value="pieza" data-testid="tl-g-pieza"><span><b>${esc(t("taller.save_piece"))}</b><small>${esc(t(haySel ? "taller.save_piece_sel" : "taller.save_piece_all"))}</small></span></label>
          ${state.sel.length > 1 ? `<label class="tl-opcion"><input type="radio" name="tl-g-tipo" value="conjunto" data-testid="tl-g-conjunto"><span><b>${esc(t("taller.save_set"))}</b><small>${esc(t("taller.save_set_hint", { n: state.sel.length }))}</small></span></label>` : ""}
        </fieldset>
        <p class="tl-aviso" id="tl-g-aviso" role="alert" data-testid="tl-g-aviso"></p>
        <div class="tl-dlg-acc"><button type="button" data-cerrar>${esc(t("common.cancel"))}</button><button type="submit" class="primary" data-testid="tl-g-ok">${esc(t("common.save"))}</button></div>
      </form>`);
    $("tl-form-guardar").addEventListener("submit", async (e) => {
      e.preventDefault();
      const tipo = document.querySelector("input[name=tl-g-tipo]:checked").value;
      try {
        await guardarCopia({ nombre: $("tl-g-nombre").value.trim(), carpeta: $("tl-g-carpeta").value.trim() || t("taller.folder_default"), tipo });
        cerrarDialogo();
        avisar(t("taller.copy_saved", { carpeta: $("tl-g-carpeta")?.value || "" }), "ok");
        if (state.panel === "coleccion") cajonColeccion($("tl-cajon-cuerpo"));
      } catch (err) { $("tl-g-aviso").textContent = err.message; }
    });
  });
}

async function guardarCopia({ nombre, carpeta, tipo }) {
  if (!nombre) throw new Error(t("plans.design_name_req"));
  const id = nuevoId("c");
  const item = { id, nombre, carpeta, tipo, creado: new Date().toISOString(), miniatura: "" };
  if (tipo === "proyecto") {
    for (const o of state.p.objetos) { const m = state.mallas.get(o.malla); if (m) await A.escribir("mallas", o.malla, { v: m.v, t: m.t }); }
    item.proyecto = JSON.parse(JSON.stringify(state.p));
    item.miniatura = mesa?.captura(160) || "";
  } else {
    // pieza 3D: el resultado (con sus cortes y su escala), listo para otra mesa
    const ids = (state.sel.length ? state.sel : state.p.objetos.map((o) => o.id)).filter((id) => objeto(id)?.modo !== "hueco");
    const B = cajaDe(ids);
    const c0 = [(B.min[0] + B.max[0]) / 2, (B.min[1] + B.max[1]) / 2, B.min[2]];
    item.objetos = [];
    for (const idO of ids) {
      const o = objeto(idO);
      const mundo = G.aplicar(mallaFinal(o), M(o));
      const bo = G.caja(mundo);
      const centro = [(bo.min[0] + bo.max[0]) / 2, (bo.min[1] + bo.max[1]) / 2, bo.min[2]];
      const local = G.aplicar(mundo, G.matriz(centro.map((x) => -x)));
      const k = await A.claveDeMalla(local);
      await A.escribir("mallas", k, { v: local.v, t: local.t });
      item.objetos.push({ nombre: o.nombre, color: o.color, malla: k, pos: centro.map((x, i) => x - c0[i]) });
    }
    if (tipo === "pieza" && item.objetos.length > 1) item.tipo = "conjunto";
    const primero = objeto(ids[0]);
    item.miniatura = miniatura(mallaFinal(primero), primero.color, null, 120, 90);
  }
  await A.escribir("piezas", id, item);
  return item;
}

// --- importar
function cajonImportar(c) {
  c.innerHTML = `<div class="tl-soltar" id="tl-soltar" data-testid="tl-soltar" tabindex="0" role="button" aria-label="${esc(t("taller.import_drop"))}">
      <span aria-hidden="true">⇪</span><b>${esc(t("taller.import_drop"))}</b><small>${esc(t("taller.import_formats"))}</small></div>
    <p class="hint small">${esc(t("taller.import_local"))}</p>`;
  const z = $("tl-soltar");
  z.addEventListener("click", () => $("tl-archivo").click());
  z.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("tl-archivo").click(); } });
  z.addEventListener("dragover", (e) => { e.preventDefault(); z.classList.add("sobre"); });
  z.addEventListener("dragleave", () => z.classList.remove("sobre"));
  z.addEventListener("drop", (e) => { e.preventDefault(); z.classList.remove("sobre"); const f = e.dataTransfer.files[0]; if (f) importar(f); });
}
$("tl-archivo").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) importar(f); });

async function importar(file) {
  let info;
  try {
    info = await leerArchivo(file);
  } catch (e) {
    state.errores.push("importar: " + e.message);
    dialogo(`<h2>${esc(t("taller.import_failed"))}</h2><p data-testid="tl-import-error">${esc(e instanceof ErrorArchivo ? e.message : t("taller.import_unknown", { nombre: file.name }))}</p>
      <p class="muted small">${esc(t("taller.import_kept"))}</p>
      <div class="tl-dlg-acc"><button type="button" class="primary" data-cerrar data-testid="tl-dlg-ok">${esc(t("common.close"))}</button></div>`);
    return;
  }
  const u0 = info.unidades || info.sugerida;
  const pintarInfo = (u) => {
    const f = FACTORES[u] || 1;
    return `${mm(info.tam[0] * f)} × ${mm(info.tam[1] * f)} × ${mm(info.tam[2] * f)} mm`;
  };
  dialogo(`<h2>${esc(t("taller.import_check"))}</h2>
    <dl class="tl-ficha" data-testid="tl-import-ficha">
      <dt>${esc(t("taller.file"))}</dt><dd>${esc(info.nombre)} · ${esc(info.tipo)} · ${(info.bytes / 1024).toFixed(0)} KB</dd>
      <dt>${esc(t("taller.pieces_found"))}</dt><dd data-testid="tl-import-piezas">${info.piezas} · ${fmtNum(info.triangulos)} ${esc(t("taller.triangles"))}</dd>
      <dt>${esc(t("taller.physical_size"))}</dt><dd data-testid="tl-import-tam" id="tl-import-tam">${pintarInfo(u0)}</dd>
      <dt>${esc(t("taller.units"))}</dt><dd>${info.unidades ? esc(t("taller.units_from_file")) : `<select id="tl-import-u" data-testid="tl-import-u">
        ${Object.keys(FACTORES).map((k) => `<option value="${k}" ${k === u0 ? "selected" : ""}>${esc(t("taller.unit_" + k))}</option>`).join("")}</select>`}</dd>
    </dl>
    ${!info.unidades ? `<p class="tl-nota" data-testid="tl-import-confirmar-u">${esc(t("taller.units_confirm"))}</p>` : ""}
    <ul class="tl-notas">${info.notas.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>
    <div class="tl-dlg-acc"><button type="button" data-cerrar data-testid="tl-dlg-cancelar">${esc(t("common.cancel"))}</button>
      <button type="button" class="primary" id="tl-import-ok" data-testid="tl-import-ok">${esc(t("taller.import_preview"))}</button></div>`);
  $("tl-import-u")?.addEventListener("change", (e) => { $("tl-import-tam").textContent = pintarInfo(e.target.value); });
  $("tl-import-ok").addEventListener("click", () => {
    const f = FACTORES[$("tl-import-u")?.value || u0] || 1;
    cerrarDialogo();
    const B = G.caja(G.fusionar(info.objetos.map((o) => o.malla)));
    const items = info.objetos.map((o, i) => {
      const escala = G.aplicar(o.malla, G.matriz([0, 0, 0], [0, 0, 0], [f, f, f]));
      // cada objeto centrado en su caja, con su lugar relativo en el archivo
      const b = G.caja(escala);
      const centro = [(b.min[0] + b.max[0]) / 2, (b.min[1] + b.max[1]) / 2, b.min[2]];
      return { nombre: o.nombre, color: o.color || colorLibre({ objetos: [...state.p.objetos, ...info.objetos.slice(0, i).map((x) => ({ color: x.color }))] }),
        tipo: "malla", malla: G.aplicar(escala, G.matriz(centro.map((x) => -x))),
        origen: { archivo: info.nombre, formato: info.tipo, bytes: info.bytes, unidades: $("tl-import-u")?.value || u0 },
        M: info.objetos.length > 1 ? G.matriz([centro[0] - B.min[0] * f, centro[1], centro[2]]) : null };
    });
    proponer(items, { titulo: info.nombre, origen: t("taller.origin_file", { tipo: info.tipo }) });
  });
}

// --- mesas guardadas en este dispositivo
async function cajonMesas(c) {
  c.innerHTML = `<button type="button" class="primary" data-testid="tl-mesa-nueva" id="tl-mesa-nueva">${esc(t("taller.new_table"))}</button>
    <p class="hint small">${esc(t("taller.tables_hint"))}</p><ul class="tl-mesas" id="tl-mesas-lista"><li class="muted small">${esc(t("common.loading"))}</li></ul>`;
  $("tl-mesa-nueva").addEventListener("click", async () => { await guardar(); empezarMesa(); abrirCajon(""); avisar(t("taller.new_table_ok"), "ok"); });
  let lista = [];
  try { lista = (await A.todos("proyectos")).map((x) => x.valor).sort((a, b) => b.escrito.localeCompare(a.escrito)); } catch {}
  if (state.panel !== "mesas") return;
  $("tl-mesas-lista").innerHTML = lista.map((r, i) => `<li><button type="button" data-abrir-mesa="${r.proyecto.id}" data-testid="tl-mesa-${i}" ${r.proyecto.id === state.p.id ? 'aria-current="true"' : ""}>
    <img alt="" src="${r.miniatura || ""}"><span><b>${esc(r.proyecto.nombre)}</b><small>${esc(t("taller.table_meta", { n: r.proyecto.objetos.length, fecha: fmtFecha(r.escrito, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) }))}</small></span></button></li>`).join("")
    || `<li class="muted small">${esc(t("taller.no_tables"))}</li>`;
  for (const b of c.querySelectorAll("[data-abrir-mesa]")) b.addEventListener("click", async () => {
    await guardar();
    try { await abrirProyecto(b.dataset.abrirMesa); abrirCajon(""); } catch (e) { avisar(e.message, "err"); }
  });
}

// ------------------------------------------------------------------ diálogo
function dialogo(html) {
  const d = $("tl-dialogo");
  $("tl-dialogo-cuerpo").innerHTML = `<button type="button" class="modal-x" data-cerrar aria-label="${esc(t("common.close"))}">×</button>` + html;
  for (const b of d.querySelectorAll("[data-cerrar]")) b.addEventListener("click", cerrarDialogo);
  if (!d.open) d.showModal();
}
function cerrarDialogo() { const d = $("tl-dialogo"); if (d.open) d.close(); }
$("tl-dialogo").addEventListener("click", (e) => { if (e.target === $("tl-dialogo")) cerrarDialogo(); });

// ------------------------------------------------------------------ exportar
function dialogoExportar() {
  const rev = revisarExportacion(state.p, { mallaFinal, objeto });
  const colores = [...new Set(rev.objetos.map((o) => o.color))];
  const ams = +(localStorage.getItem("taller-ams") || 4);
  const sug = sugerirColores(rev.objetos, ams);
  dialogo(`<h2>${esc(t("taller.export_title"))}</h2>
    <p class="muted small">${esc(t("taller.export_hint"))}</p>
    <ul class="tl-exp" data-testid="tl-exp-lista">${rev.objetos.map((o) => `<li><span class="tl-sw" style="background:${o.color}"></span>
      <b>${esc(o.nombre)}</b><span>${mm(o.tam[0])} × ${mm(o.tam[1])} × ${mm(o.tam[2])} mm</span></li>`).join("")}</ul>
    <p data-testid="tl-exp-total"><b>${esc(t("taller.export_total", { n: rev.objetos.length, c: colores.length }))}</b> · ${mm(rev.tam[0])} × ${mm(rev.tam[1])} × ${mm(rev.tam[2])} mm</p>
    ${rev.avisos.length ? `<ul class="tl-avisos" data-testid="tl-exp-avisos">${rev.avisos.map((a) => `<li>${esc(t("taller.w_" + a.tipo, a))}</li>`).join("")}</ul>` : `<p class="tl-ok" data-testid="tl-exp-ok">✓ ${esc(t("taller.export_checks_ok"))}</p>`}
    <label class="tl-ams">${esc(t("taller.printer_colors"))} <select id="tl-exp-ams" data-testid="tl-exp-ams">${[1, 2, 3, 4, 5, 6, 7, 8].map((n) => `<option ${n === ams ? "selected" : ""}>${n}</option>`).join("")}</select></label>
    <div id="tl-exp-sug" data-testid="tl-exp-sug">${sug ? sugerenciaHtml(sug) : ""}</div>
    <fieldset class="tl-opciones"><legend>${esc(t("taller.format"))}</legend>
      <label class="tl-opcion"><input type="radio" name="tl-fmt" value="3mf" checked data-testid="tl-fmt-3mf"><span><b>3MF</b><small>${esc(t("taller.fmt_3mf"))}</small></span></label>
      <label class="tl-opcion"><input type="radio" name="tl-fmt" value="stl" data-testid="tl-fmt-stl"><span><b>STL</b><small>${esc(t("taller.fmt_stl"))}</small></span></label>
    </fieldset>
    <p class="tl-aviso" id="tl-exp-aviso" role="alert" data-testid="tl-exp-aviso"></p>
    <div class="tl-dlg-acc"><button type="button" data-cerrar>${esc(t("common.cancel"))}</button>
      <button type="button" class="primary" id="tl-exp-ok" data-testid="tl-exp-descargar" ${rev.objetos.length ? "" : "disabled"}>${esc(t("taller.download"))}</button></div>`);
  $("tl-exp-ams").addEventListener("change", (e) => {
    try { localStorage.setItem("taller-ams", e.target.value); } catch {}
    const s = sugerirColores(rev.objetos, +e.target.value);
    $("tl-exp-sug").innerHTML = s ? sugerenciaHtml(s) : "";
    cablearSugerencia(s);
  });
  cablearSugerencia(sug);
  $("tl-exp-ok").addEventListener("click", () => descargar(document.querySelector("input[name=tl-fmt]:checked").value));
}
function sugerenciaHtml(s) {
  return `<div class="tl-sug" data-testid="tl-sugerencia"><p>${esc(t("taller.too_many_colors", { n: s.colores, ams: s.ams }))}</p>
    <p><b>${esc(t("taller.use_color_for", { color: nombreDe(s.a), de: s.deA, para: s.para }))}</b></p>
    <div class="tl-antes-despues"><span>${esc(t("taller.before"))}</span><span class="tl-sw" style="background:${s.b}"></span><span aria-hidden="true">→</span><span>${esc(t("taller.after"))}</span><span class="tl-sw" style="background:${s.a}"></span></div>
    <button type="button" data-testid="tl-sug-aplicar" id="tl-sug-aplicar">${esc(t("taller.apply_change"))}</button></div>`;
}
function cablearSugerencia(s) {
  $("tl-sug-aplicar")?.addEventListener("click", () => {
    for (const o of state.p.objetos) if (o.color === s.b) o.color = s.a;
    confirmar("color");
    cerrarDialogo();
    dialogoExportar();
    avisar(t("taller.color_changed"), "ok");
  });
}

const save = (name, data, mime) => {
  const url = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type: mime }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
};

async function descargar(fmt) {
  const av = $("tl-exp-aviso"), btn = $("tl-exp-ok");
  if (state.descargando) return;
  const { conCupo, cupo, registrarDescarga, avisarCupo, LimiteError, LIMITE_DIARIO } = await import("./planes.js");
  const auth = snapshot();
  if (!auth?.perms?.download) {
    await guardar();                                   // la mesa queda guardada mientras ingresás
    cerrarDialogo();
    openLogin(t("taller.login_to_download"));
    return;
  }
  state.descargando = true;
  btn.disabled = true;
  av.textContent = t("taller.building_file");
  try {
    if (conCupo() && !auth.perms.premium) {
      let c = null;
      try { c = await cupo("taller"); } catch (e) { if (!e.sinRespuesta) throw e; }
      if (c && c.limite !== null && c.usadas >= c.limite) throw new LimiteError();
    }
    const r = await exportarProyecto(state.p, { mallaFinal, objeto, formato: fmt, nombre: state.p.nombre });
    if (conCupo()) {
      try { avisarCupo("taller", await registrarDescarga("taller")); } catch (e) { if (!e.sinRespuesta) throw e; }
    }
    state.ultimaDescarga = { nombre: r.nombre, bytes: r.datos.size, piezas: r.piezas };
    save(r.nombre, r.datos, fmt === "3mf" ? "model/3mf" : "application/zip");
    av.textContent = t("taller.downloaded", { nombre: r.nombre });
    av.dataset.estado = "ok";
  } catch (e) {
    state.errores.push("descargar: " + e.message);
    av.dataset.estado = "err";
    av.textContent = e.limite ? t("taller.limit_kept", { n: LIMITE_DIARIO }) : t("taller.download_failed", { msg: e.message });
  } finally {
    state.descargando = false;
    btn.disabled = false;
  }
}

// ------------------------------------------------------------------ entrada desde un generador
async function recibirEntrada(clave) {
  const e = await A.leer("entradas", clave);
  if (!e) { avisar(t("taller.entry_missing"), "err"); return; }
  await A.borrar("entradas", clave);
  const conectado = CONECTADOS[e.herramienta];
  const fuente = nuevoId("s");
  const titulo = e.titulo || t("tool." + e.herramienta);
  const items = e.partes.map((p) => {
    const rol = conectado ? rolDe(e.herramienta, p.nombre) : null;
    let opts = e.opts;
    const T = textoDe(e.herramienta);
    if (opts && T) opts = { ...opts, [T.campo]: String(opts[T.campo] || "").split(/\n/)[0] };
    const nombre = rol === "texto" ? t("taller.text_name", { texto: opts?.[T.campo] || titulo }) : rol === "base" ? t("taller.base") : `${titulo} · ${p.nombre.toLowerCase()}`;
    return { nombre, color: p.color, tipo: "generador", malla: p.malla, M: G.IDENTIDAD,
      origen: { herramienta: e.herramienta, opts: conectado ? opts : null, parte: p.nombre, fuente, titulo } };
  });
  const agregar = () => proponer(items, { titulo: conectado ? t("taller.from_generator", { tool: t("tool." + e.herramienta) }) : titulo, origen: t("taller.origin_generator", { tool: t("tool." + e.herramienta) }), separadas: !!conectado || items.length < 2,
    alConfirmar: () => { if (state.p.objetos.length === items.length && /sin nombre|untitled/i.test(state.p.nombre)) state.p.nombre = titulo; } });
  if (state.p.objetos.length) {
    dialogo(`<h2>${esc(t("taller.entry_title", { tool: t("tool." + e.herramienta) }))}</h2>
      <p>${esc(t("taller.entry_has_table", { nombre: state.p.nombre }))}</p>
      <div class="tl-dlg-acc tl-dlg-col">
        <button type="button" class="primary" data-testid="tl-agregar-a-esta" id="tl-agregar-a-esta">${esc(t("taller.add_to_this"))}</button>
        <button type="button" data-testid="tl-otra-mesa" id="tl-otra-mesa">${esc(t("taller.start_other"))}</button></div>
      <p class="hint small">${esc(t("taller.entry_kept"))}</p>`);
    $("tl-agregar-a-esta").addEventListener("click", () => { cerrarDialogo(); agregar(); });
    $("tl-otra-mesa").addEventListener("click", async () => { cerrarDialogo(); await guardar(); empezarMesa(titulo); agregar(); });
  } else {
    if (!state.p.objetos.length) state.p.nombre = titulo;
    agregar();
  }
}

// ------------------------------------------------------------------ teclado
document.addEventListener("keydown", (e) => {
  const tg = e.target;
  const escribe = tg && (tg.isContentEditable || tg.tagName === "TEXTAREA" || tg.tagName === "SELECT" || (tg.tagName === "INPUT" && !["checkbox", "radio", "button", "range", "file"].includes(tg.type)));
  if (document.querySelector("dialog[open]")) return;
  if ((e.ctrlKey || e.metaKey) && !e.altKey) {
    const k = e.key.toLowerCase();
    if (escribe) return;                                // en un campo, los atajos son del texto
    if (k === "z") { e.preventDefault(); e.shiftKey ? rehacer() : deshacer(); }
    else if (k === "y") { e.preventDefault(); rehacer(); }
    else if (k === "d" && state.sel.length) { e.preventDefault(); duplicar(); }
    else if (k === "g" && state.sel.length) { e.preventDefault(); agrupar(); }
    return;
  }
  if (escribe) return;
  if (e.key === "Escape") {
    if (mesa?.arrastre) return;                          // lo cancela la mesa
    if (state.previa) { cancelarPrevia(); return; }
    if (state.panel) { abrirCajon(""); return; }
    seleccionar([]);
    return;
  }
  if (!state.sel.length) return;
  if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); borrar(); return; }
  const paso = (state.p.ajuste || 1) * (e.shiftKey ? 10 : 1);
  const d = { ArrowLeft: [-paso, 0, 0], ArrowRight: [paso, 0, 0], ArrowUp: [0, paso, 0], ArrowDown: [0, -paso, 0], PageUp: [0, 0, paso], PageDown: [0, 0, -paso] }[e.key];
  if (!d) return;
  e.preventDefault();
  for (const id of state.sel) { const o = objeto(id); if (!o.bloqueado) o.pos = o.pos.map((x, k) => Math.round((x + d[k]) * 1000) / 1000); }
  confirmar("mover");
});

// ------------------------------------------------------------------ armado de la página
function montarMesa() {
  const host = $("tl-vista");
  host.innerHTML = "";
  mesa = new Mesa(host, {
    alCambiar: (piezas, tipo) => {
      for (const p of piezas) { const o = objeto(p.id); if (o) { o.pos = p.pos; o.rot = p.rot; o.esc = p.esc; if (tipo !== "mover" || o.apoyo) o.apoyo = o.apoyo ? { ...o.apoyo, revisar: tipo !== "mover" } : null; } }
      confirmar(tipo === "plano" ? "mover" : tipo);
    },
    alSeleccionar: (ids) => { state.sel = ids; pintarSeleccion(); pintarLista(); pintarBarra(); },
    alFallar: () => { $("tl-falla").hidden = false; },
  });
  mesa.alPedirSeleccion = conGrupo;
  mesa.ponerAjuste(state.p.ajuste ?? 1);
  $("tl-falla").hidden = !mesa.falla;
  window.__taller.mesa = mesa;
  mesa.sincronizar(state.p.objetos, mallaVista);
  if (state.previa) mesa.mostrarFantasmas(state.previa.items.map((it, i) => ({ malla: it.malla, M: state.previa.ubic[i].M })));
}

$("tl-reintentar").addEventListener("click", () => { montarMesa(); mesa.seleccionar(state.sel, false); mesa.encuadrar(); });
$("tl-barra").addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || b.disabled) return;
  if (b.dataset.modo) { mesa?.ponerModo(b.dataset.modo); pintarBarra(); return; }
  const acc = b.dataset.acc;
  const menu = $("tl-menu-alinear");
  if (acc !== "alinear") { menu.hidden = true; $("tl-barra").querySelector("[data-acc=alinear]").setAttribute("aria-expanded", "false"); }
  if (acc === "deshacer") deshacer();
  else if (acc === "rehacer") rehacer();
  else if (acc === "alinear") { menu.hidden = !menu.hidden; b.setAttribute("aria-expanded", String(!menu.hidden)); if (!menu.hidden) menu.querySelector("button").focus(); }
  else if (acc === "agrupar") agrupar();
  else if (acc === "apoyar-base") apoyarEnLaMesa(state.sel);
  else if (acc === "apoyar-encima") elegirBase(t("taller.rest_on_title"), (base) => apoyarEncima(state.sel, base));
  else if (acc === "centrar") elegirBase(t("taller.center_title"), (base) => {
    const bb = cajaMundo(objeto(base)), bs = cajaDe(state.sel);
    const dx = (bb.min[0] + bb.max[0]) / 2 - (bs.min[0] + bs.max[0]) / 2, dy = (bb.min[1] + bb.max[1]) / 2 - (bs.min[1] + bs.max[1]) / 2;
    for (const id of state.sel) { const o = objeto(id); o.pos[0] += dx; o.pos[1] += dy; }
    confirmar("centrar");
  });
});
document.querySelector(".tl-vistas").addEventListener("click", (e) => {
  const b = e.target.closest("[data-vista]");
  if (!b || !mesa) return;
  if (b.dataset.vista === "encuadrar") mesa.encuadrar(); else mesa.vista(b.dataset.vista);
  for (const x of document.querySelectorAll(".tl-vistas [data-vista]")) x.setAttribute("aria-pressed", String(x === b));
});
document.querySelector(".tl-zoom").addEventListener("click", (e) => { const b = e.target.closest("[data-zoom]"); if (b) mesa?.zoom(+b.dataset.zoom); });
$("tl-ajuste").addEventListener("change", (e) => { state.p.ajuste = +e.target.value; mesa?.ponerAjuste(state.p.ajuste); confirmar("ajuste"); });
$("tl-liviano").addEventListener("change", (e) => {
  state.liviano = e.target.checked;
  pintar();
  const tris = (fn) => state.p.objetos.reduce((s, o) => s + ((fn(o)?.t.length || 0) / 3), 0);
  avisar(state.liviano ? t("taller.light_on", { a: fmtNum(Math.round(tris(mallaFinal))), b: fmtNum(Math.round(tris(mallaVista))) }) : t("taller.light_off"), "ok");
});
$("tl-nombre").addEventListener("change", (e) => { state.p.nombre = e.target.value.trim() || state.p.nombre; confirmar("renombrar"); });
$("tl-exportar").addEventListener("click", dialogoExportar);
document.querySelector(".tl-rail").addEventListener("click", (e) => { const b = e.target.closest("[data-panel]"); if (b) abrirCajon(b.dataset.panel); });
document.querySelector("[data-cerrar-cajon]").addEventListener("click", () => abrirCajon(""));

// celular: la barra de herramientas va en el panel de abajo (una sola, nunca duplicada)
function ubicarBarra() {
  const barra = $("tl-barra");
  if (celu.matches) $("tl-props").insertBefore(barra, $("tl-sel").nextSibling);
  else document.querySelector(".tl-escena").prepend(barra);
}
celu.addEventListener("change", ubicarBarra);
ubicarBarra();

onLang(() => { applyI18n(); pintar(); pintarGuardado(); if (state.panel) { const p = state.panel; state.panel = ""; abrirCajon(p); } });
new MutationObserver(() => mesa?.retema()).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
mountAccount($("account"));
onAuth(() => {});

async function iniciar() {
  montarMesa();
  const url = new URL(location.href);
  const entrada = url.searchParams.get("entrada");
  let id = null;
  try { id = localStorage.getItem(ACTUAL); } catch {}
  if (id) { try { await abrirProyecto(id); } catch { empezarMesa(); } } else empezarMesa();
  if (entrada) {
    url.searchParams.delete("entrada");
    history.replaceState(null, "", url.pathname + (url.search || "") + url.hash);
    try { await recibirEntrada(entrada); } catch (e) { avisar(e.message, "err"); }
  }
  pintar();
  pintarGuardado();
  mesa.encuadrar();
  state.listo = true;
}
iniciar();

// para los tests (sin pasar por la pantalla)
Object.assign(window.__taller, {
  objeto, cajaMundo, mallaFinal, mallaVista, seleccionar, confirmar, deshacer, rehacer, guardar, abrirProyecto, empezarMesa,
  apoyarEncima, apoyarEnLaMesa, hayContacto, importar, proponer, confirmarPrevia, cancelarPrevia, abrirCajon, guardarCopia, descargar,
  ponerCampo, recibirEntrada, G,
});
