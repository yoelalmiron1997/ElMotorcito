// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// "Llavero desde tu logo": el logo redondo de una marca (frente) y, si se quiere, otro para el
// dorso (Instagram, WhatsApp…). Sale un llavero de dos caras para la A1 mini con AMS lite:
// en "Misma capa" los colores quedan al ras; "En relieve" el dibujo del frente sobresale.
// El motor es JavaScript puro (logo-motor.js): no usa Pyodide ni el servidor, y las imágenes
// nunca salen del navegador.
import * as THREE from "three";
import * as M from "./logo-motor.js";
import { montarMakes } from "./makes.js";
import { PLA_BASIC, RANURAS, cargarAms, guardarAms, asignar, nombreDe } from "./ams.js";
import { Viewer, SCENES } from "./viewer.js";
import { mountAccount, openLogin } from "./auth-ui.js";
import { onAuth, snapshot } from "./auth.js";
import { botonesPremium, avisarLimite } from "./premium.js";
import { conCupo, cupo, registrarDescarga, avisarCupo, montarCupo, LimiteError, LIMITE_DIARIO } from "./planes.js";
import { mostrarExportando } from "./exportando.js";

const HERRAMIENTA = "logo";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const num = (v, d = 1) => (+v).toFixed(d).replace(".", ",");
const DENSIDAD_PLA = 1.24;       // g/cm³
const CELDA_VISTA = 0.12;        // mm (vista); el archivo sale a 0,08 mm (letras chicas con sus huecos)
const CELDA_ARCHIVO = 0.08;

// estado visible para los tests e2e (window.__logo)
const state = { ready: true, busy: false, prep: null, imgs: [null, null], summary: null, builds: 0, errors: [],
  auth: null, scene: "estudio", modo: "plano", forma: "circulo", formaAuto: true, lastDownload: null,
  ams: cargarAms(), ranura: [] };
window.__logo = state;

// ------------------------------------------------------------------ visor
const viewer = new Viewer($("viewer"));
viewer.viewDist = 1.1;
viewer.viewDir = new THREE.Vector3(-0.2, 1.25, 0.9);
for (let f = 1; f <= 4; f++)
  viewer.mats["COLOR" + f] = new THREE.MeshStandardMaterial({ color: 0x888888, roughness: 0.55, metalness: 0, side: THREE.DoubleSide });
window.__logoViewer = viewer;
// normales con quiebre: techo, piso y paredes por separado (bordes nítidos, como la medalla)
viewer.geom = (p) => {
  const P = p.positions, I = p.indices;
  const nv = P.length / 3, mapa = new Map(), pos = [], idx = [];
  const v = (i, k) => P[3 * i + k];
  for (let t = 0; t < I.length; t += 3) {
    const a = I[t], b = I[t + 1], c = I[t + 2];
    const ux = v(b, 0) - v(a, 0), uy = v(b, 1) - v(a, 1), uz = v(b, 2) - v(a, 2);
    const wx = v(c, 0) - v(a, 0), wy = v(c, 1) - v(a, 1), wz = v(c, 2) - v(a, 2);
    const nz = ux * wy - uy * wx, nn = Math.hypot(uy * wz - uz * wy, uz * wx - ux * wz, nz) || 1;
    const grupo = Math.abs(nz / nn) > 0.7 ? (nz > 0 ? 1 : 2) : 0;
    for (const i of [a, b, c]) {
      const key = grupo * nv + i;
      let j = mapa.get(key);
      if (j === undefined) { j = pos.length / 3; mapa.set(key, j); pos.push(v(i, 0), v(i, 1), v(i, 2)); }
      idx.push(j);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(pos), 3));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1));
  g.computeVertexNormals();
  return g;
};
Object.defineProperty(state, "viewer", { get: () => ({
  meshes: viewer.model.children.filter((m) => m.isMesh).map((m) => m.name), triangles: viewer.triangles,
}) });

// ------------------------------------------------------------------ utilidades de la página
function setStatus(text, kind = "") {
  const s = document.querySelector("[data-testid=estado]");
  s.textContent = text;
  s.className = "status " + kind;
}
function setBusy(on, text = "Calculando…") {
  state.busy = on;
  $("busy").hidden = !on;
  $("busy-text").textContent = text;
  const ok = !on && !!state.summary?.valid;
  for (const id of ["dl3mf", "dlstl", "photo"]) $(id).disabled = !ok;
}
const espera = () => new Promise((r) => setTimeout(r, 20));

// ------------------------------------------------------------------ imágenes
async function cargarImagen(i, src, nombre) {
  const im = new Image();
  im.decoding = "async";
  im.src = src;
  try { await im.decode(); } catch { throw new Error("No pude leer esa imagen. Probá con un PNG o JPG."); }
  const max = 1600, k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight));
  const cv = document.createElement("canvas");
  cv.width = Math.round(im.naturalWidth * k);
  cv.height = Math.round(im.naturalHeight * k);
  const cx = cv.getContext("2d", { willReadFrequently: true });
  cx.fillStyle = "#fff";
  cx.fillRect(0, 0, cv.width, cv.height);
  cx.drawImage(im, 0, 0, cv.width, cv.height);
  state.imgs[i] = { canvas: cv, data: cx.getImageData(0, 0, cv.width, cv.height), nombre };
  const d = $("drop" + i);
  d.querySelector(".lg-ph").hidden = true;
  let p = d.querySelector("img");
  if (!p) { p = document.createElement("img"); d.appendChild(p); }
  p.src = src;
  p.alt = i ? "Dorso" : "Frente";
  if (!d.querySelector(".lg-x")) {
    const x = Object.assign(document.createElement("button"), { type: "button", className: "lg-x", textContent: "×", title: "Quitar" });
    x.dataset.testid = i ? "quitar-dorso" : "quitar-frente";
    x.addEventListener("click", (ev) => { ev.preventDefault(); ev.stopPropagation(); quitar(i); });
    d.appendChild(x);
  }
}
function vaciar(i) {
  state.imgs[i] = null;
  if (i === 1) state.dorsoEjemplo = false;
  const d = $("drop" + i);
  d.querySelectorAll("img,.lg-x").forEach((n) => n.remove());
  d.querySelector(".lg-ph").hidden = false;
  $("file" + i).value = "";
}
function quitar(i) {
  vaciar(i);
  analizar();
}
async function desdeArchivo(i, file) {
  if (!file) return;
  if (!/^image\//.test(file.type)) { setStatus("Ese archivo no es una imagen.", "err"); return; }
  try {
    await cargarImagen(i, URL.createObjectURL(file), file.name);
    if (i === 0) state.formaAuto = true;
    // el logo propio no se queda con el dorso del ejemplo
    if (i === 0 && state.dorsoEjemplo) vaciar(1);
    if (i === 1) state.dorsoEjemplo = false;
    await analizar();
  } catch (e) { setStatus(e.message, "err"); }
}
for (const i of [0, 1]) {
  $("file" + i).addEventListener("change", (e) => desdeArchivo(i, e.target.files[0]));
  const d = $("drop" + i);
  d.addEventListener("dragover", (e) => { e.preventDefault(); d.classList.add("over"); });
  d.addEventListener("dragleave", () => d.classList.remove("over"));
  d.addEventListener("drop", (e) => { e.preventDefault(); d.classList.remove("over"); desdeArchivo(i, e.dataTransfer.files[0]); });
}
async function cargarEjemplo() {
  setBusy(true, "Cargando el ejemplo…");
  try {
    await cargarImagen(0, "assets/herramientas/logo/ejemplo-frente.webp", "ejemplo-frente");
    await cargarImagen(1, "assets/herramientas/logo/ejemplo-dorso.webp", "ejemplo-dorso");
    state.formaAuto = true;
    state.dorsoEjemplo = true;
  } catch (e) { setStatus(e.message, "err"); }
  setBusy(false);
  await analizar();
}
$("ejemplo").addEventListener("click", () => cargarEjemplo());
for (const b of document.querySelectorAll("[data-copiar]")) {
  b.addEventListener("click", async () => {
    const t = $(b.dataset.copiar);
    try { await navigator.clipboard.writeText(t.value); } catch { t.select(); document.execCommand("copy"); }
    const antes = b.textContent;
    b.textContent = "Copiado ✓";
    setTimeout(() => { b.textContent = antes; }, 1600);
  });
}

// lo que el motor necesita de cada imagen: el dibujo en un cuadrado, sin deformar y con
// suavizado (lo que cae fuera de la imagen queda blanco)
function recortador(cv) {
  return (box) => {
    const c = document.createElement("canvas");
    c.width = c.height = M.SRC;
    const x = c.getContext("2d", { willReadFrequently: true });
    x.imageSmoothingQuality = "high";                // lo transparente el motor lo toma como blanco
    const k = M.SRC / box.lado;
    x.drawImage(cv, -box.x0 * k, -box.y0 * k, cv.width * k, cv.height * k);
    return x.getImageData(0, 0, M.SRC, M.SRC).data;
  };
}

async function analizar() {
  if (!state.imgs[0]) {
    state.prep = null; state.summary = null; state.vista = null;
    viewer.model.clear();
    $("pal").innerHTML = "";
    $("facts").innerHTML = ""; $("warnings").innerHTML = ""; $("sku").textContent = "—";
    pintarCaras(null);
    setBusy(false);
    setStatus(state.imgs[1] ? "Falta el logo del frente." : "Subí el logo del frente o probá con el ejemplo.");
    return;
  }
  setBusy(true, "Buscando los colores…");
  await espera();
  try {
    const lista = state.imgs.filter(Boolean);
    state.prep = M.prepare(lista.map((x) => x.data), +$("k").value, lista.map((x) => recortador(x.canvas)));
    // cada color del dibujo a la ranura del AMS más parecida (se puede cambiar)
    state.ranura = asignar(state.prep.pal, state.ams);
    // forma sugerida al cargar un frente nuevo: redondo → círculo; otra forma → su contorno
    if (state.formaAuto) { state.forma = state.prep.redondo ? "circulo" : "contorno"; state.formaAuto = false; ui(); }
    pintarPaleta();
  } catch (e) {
    state.errors.push(String(e));
    setStatus("No pude analizar la imagen: " + e.message, "err");
    setBusy(false);
    return;
  }
  setBusy(false);
  await build(true);
}
$("k").addEventListener("change", () => state.imgs[0] && analizar());

// ------------------------------------------------------------------ mi AMS y paleta
// "Mi AMS": las 4 ranuras con su bobina (queda guardado). Cada color del dibujo se imprime con una
// ranura: la vista lo pinta con el color de esa bobina y el 3MF pone la parte en el filamento con
// el mismo número, así al sincronizar el AMS (Sobrescribir o Cartografía) no hay que tocar nada.
const hex = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
const colorDe = (ci) => state.ams[(state.ranura[ci] || 1) - 1].color;
function rolDe(ci) {
  const P = state.prep;
  return ci === P.dark ? "contorno y núcleo" : ci === P.sides[0].info.bg ? "fondo" : "detalle";
}
function pintarAms() {
  $("ams").innerHTML = state.ams.map((r, i) => {
    const enLista = PLA_BASIC.some((c) => c[1] === r.color);
    return `<div class="lg-ams-r" data-testid="ams-${i + 1}">
      <span class="lg-ams-n">A${i + 1}</span><span class="lg-ams-c" style="background:${r.color}"></span>
      <select data-ams="${i}" data-testid="ams-color-${i + 1}" aria-label="Bobina de la ranura A${i + 1}">
        ${PLA_BASIC.map(([n, c]) => `<option value="${c}"${c === r.color ? " selected" : ""}>${n}</option>`).join("")}
        <option value="otro"${enLista ? "" : " selected"}>Otro color…</option></select>
      <input type="color" value="${r.color.toLowerCase()}" data-ams-otro="${i}" data-testid="ams-otro-${i + 1}" title="Otro color" aria-label="Otro color para A${i + 1}"${enLista ? " hidden" : ""}>
    </div>`;
  }).join("");
}
function pintarPaleta() {
  const P = state.prep;
  if (!P) { $("pal").innerHTML = ""; return; }
  const orden = P.pal.map((_, i) => i).sort((a, b) => P.ext[a] - P.ext[b]);
  $("pal").innerHTML = orden.map((ci) => `<div class="lg-sw" data-testid="filamento-${P.ext[ci]}">
      <span class="lg-ams-c" style="background:${colorDe(ci)}" title="Así se va a imprimir"></span>
      <span><b>${rolDe(ci)}</b> <code>${hex(P.pal[ci]).toUpperCase()}</code></span>
      <select data-ci="${ci}" data-testid="ranura-${P.ext[ci]}" aria-label="Ranura del AMS para el ${rolDe(ci)}">
        ${state.ams.map((r, i) => `<option value="${i + 1}"${state.ranura[ci] === i + 1 ? " selected" : ""}>A${i + 1} · ${esc(r.nombre)}</option>`).join("")}
      </select></div>`).join("");
  pintarMateriales();
}
function cambioDeColores() {
  guardarAms(state.ams);
  pintarAms();
  pintarPaleta();
  if (state.prep) build();
}
$("ams").addEventListener("change", (ev) => {
  const sel = ev.target.closest("select[data-ams]"), otro = ev.target.closest("input[data-ams-otro]");
  if (sel) {
    const i = +sel.dataset.ams;
    if (sel.value === "otro") { const inp = $("ams").querySelector(`[data-ams-otro="${i}"]`); inp.hidden = false; inp.click(); return; }
    state.ams[i] = { color: sel.value, nombre: nombreDe(sel.value) };
  } else if (otro) {
    const i = +otro.dataset.amsOtro;
    state.ams[i] = { color: otro.value.toUpperCase(), nombre: nombreDe(otro.value) };
  } else return;
  cambioDeColores();
});
$("pal").addEventListener("change", (ev) => {
  const t = ev.target.closest("select[data-ci]");
  if (!t) return;
  state.ranura[+t.dataset.ci] = +t.value;
  pintarPaleta();
  build();
});
function pintarMateriales() {
  for (let f = 1; f <= RANURAS; f++) viewer.mats["COLOR" + f].color.set(state.ams[f - 1].color);
}
// las partes del motor van al filamento de su ranura (y se llaman por ella)
function aRanuras(parts) {
  for (const pt of parts) {
    pt.ext = state.ranura[pt.ci] || 1;
    pt.name = pt.name.replace(/_color\d+$/, "_A" + pt.ext);
  }
  return parts;
}

// ------------------------------------------------------------------ opciones
const SL = { diam: [0, " mm"], outline: [1, " mm"], tColor: [1, " mm"], tCore: [1, " mm"], relieve: [1, " mm"],
  holeD: [1, " mm"], holeRim: [1, " mm"], holeGap: [1, " mm"], holeDown: [1, " mm"], s0: [1, " %"], s1: [1, " %"] };
function opts(cell) {
  const p = {
    cell, modo: state.modo, forma: state.forma, relieve: +$("relieve").value, escalonado: $("escalonado").checked,
    diam: +$("diam").value, outline: +$("outline").value, tColor: +$("tColor").value, tCore: +$("tCore").value,
    hole: { on: $("holeOn").checked, tipo: $("holeTipo").value, d: +$("holeD").value, rim: +$("holeRim").value, gap: +$("holeGap").value, down: +$("holeDown").value },
  };
  const sides = state.prep.sides;
  if (p.forma === "contorno") p.scales = sides.map(() => 1);   // el dibujo es la pieza: va entero
  else if ($("auto").checked) {
    p.scales = sides.map((s) => M.autoScale(p, s));
    p.scales.forEach((s, i) => { $("s" + i).value = s * 100; $("o-s" + i).textContent = sliderText("s" + i); });
  } else p.scales = sides.map((_, i) => +$("s" + i).value / 100);
  return p;
}
function sliderText(k) {
  const [d, u] = SL[k];
  return num($(k).value, d) + u;
}

function ui() {
  for (const b of document.querySelectorAll("[data-modo]")) b.setAttribute("aria-pressed", String(b.dataset.modo === state.modo));
  const rel = state.modo === "relieve";
  $("relieve-row").hidden = !rel;
  $("escalonado-row").hidden = !rel;
  $("modo-hint").textContent = rel
    ? "El fondo del frente queda abajo y los textos, el dibujo y el contorno sobresalen. El dorso va contra la cama: queda plano y liso."
    : "Todo al ras: los colores van en las últimas capas de cada cara, como un sticker. Es la opción más prolija para textos chicos.";
  $("s0").disabled = $("s1").disabled = $("auto").checked;
  const libre = state.forma === "contorno";
  for (const b of document.querySelectorAll("[data-forma]")) b.setAttribute("aria-pressed", String(b.dataset.forma === state.forma));
  const conAgujero = !!state.prep?.agujeroDibujado;
  $("forma-hint").textContent = libre
    ? "La pieza sigue el borde del dibujo, sin círculo alrededor. Ideal para stickers con forma, textos y figuras." +
      (conAgujero ? " El dibujo ya trae un agujero arriba: se usa ese." : " Se le agrega una argolla arriba para colgarlo.")
    : "Un disco con aro oscuro. Si el dibujo no es redondo, entra entero adentro del círculo, sin deformarse.";
  $("lbl-diam").textContent = libre ? "Lado más largo" : "Diámetro";
  $("lbl-outline").textContent = libre ? "Borde" : "Contorno";
  $("outline-row").title = libre ? "Un borde del color oscuro alrededor del dibujo, que lo hace más firme" : "El aro oscuro de afuera";
  $("holeTipo-row").hidden = !libre;
  $("holeGap-row").hidden = libre;
  $("agujero-hint").textContent = libre
    ? "Automático usa el agujero que trae el dibujo (como la argolla de un sticker) y, si no tiene, le agrega una argolla arriba."
    : "Va debajo del contorno. Si choca con el dibujo, el dibujo se achica lo justo para que no se toquen.";
  document.querySelector('fieldset[data-sec="dibujo"]').hidden = libre;
}

// ------------------------------------------------------------------ armar
let pendiente = false;
async function build(refit = false) {
  if (!state.prep) return;
  if (state.busy) { pendiente = true; return; }
  setBusy(true, "Armando el llavero…");
  await espera();
  // mientras tanto se pudo quitar el frente: no hay nada que armar (y no se pisa el cartel)
  if (!state.prep) { setBusy(false); pendiente = false; return; }
  const t0 = performance.now();
  try {
    const p = opts(CELDA_VISTA);
    const r = M.generate(state.prep, p);
    aRanuras(r.parts);
    const mallas = M.porFilamento(r.parts);
    viewer.showModel(mallas.map((m) => ({ name: "COLOR" + m.ext, positions: m.v, indices: m.t })), null, refit);
    pintarMateriales();
    state.vista = r.G;
    pintarCaras(r.G);
    state.summary = resumen(p, r, mallas, performance.now() - t0);
    state.builtOpts = p;
    mostrarReporte(state.summary);
    state.builds++;
    setStatus(`Listo · ${num(state.summary.seconds, 2)} s`, "ok");
  } catch (e) {
    state.errors.push(String(e));
    state.summary = null;
    setStatus("Error: " + e.message, "err");
  } finally {
    setBusy(false);
  }
  if (pendiente) { pendiente = false; build(); }
}

function resumen(p, r, mallas, ms) {
  const P = state.prep, dos = P.sides.length > 1;
  const roles = (ext) => [...new Set(P.pal.map((_, ci) => ci).filter((ci) => state.ranura[ci] === ext).map(rolDe))].join(" y ");
  const fil = mallas.map((m) => ({ ext: m.ext, ci: m.ci, color: state.ams[m.ext - 1].color, bobina: state.ams[m.ext - 1].nombre, rol: roles(m.ext),
    gramos: M.volumen(m) / 1000 * DENSIDAD_PLA }));
  const avisos = [];
  const libre = p.forma === "contorno", H = r.G.hole;
  if (!libre && p.hole.on && M.collides(p, P.sides, p.scales)) avisos.push("El agujero toca el dibujo: achicá el dibujo o activá el tamaño automático.");
  if (!libre && p.hole.on && p.scales[0] <= 0.6) avisos.push("El dibujo quedó muy chico para que entre el agujero: probá un agujero más chico o bajalo.");
  const dAgujero = !p.hole.on ? 0 : libre ? 2 * H.r : p.hole.d;
  if (dAgujero && dAgujero < 3) avisos.push(libre && H.tipo === "dibujo"
    ? "El agujero del dibujo queda chico a este tamaño: agrandá el llavero o elegí «Una argolla arriba»."
    : "Agujero chico: entra una anilla fina, no una argolla gruesa.");
  if (p.outline < 0.6) avisos.push(libre ? "Borde muy fino: con boquilla 0,4 puede salir cortado." : "Contorno muy fino: con boquilla 0,4 puede salir cortado.");
  if (p.diam < 50) avisos.push("A este tamaño los textos chicos pueden quedar empastados: mejor 55 mm o más.");
  if (P.pal.length > 4) avisos.push("Más de 4 colores: el AMS lite lleva 4.");
  const usadas = P.pal.map((_, ci) => state.ranura[ci]);
  const repetida = usadas.find((r, i) => usadas.indexOf(r) !== i);
  if (repetida) avisos.push(`Dos colores del dibujo van a la misma bobina (A${repetida}): salen del mismo color.`);
  return {
    valid: true, sku: `LLAVERO-LOGO-${p.diam}-${p.modo === "relieve" ? "REL" : "PLANO"}${libre ? "-CONTORNO" : ""}`,
    modo: p.modo, forma: p.forma, diam: p.diam, ancho: r.G.ancho, largo: r.G.alto, alto: r.total, dos, escalas: p.scales,
    agujero: dAgujero, agujeroTipo: p.hole.on ? H.tipo || "circulo" : "no",
    filamentos: fil, gramos: fil.reduce((s, f) => s + f.gramos, 0), warnings: avisos,
    triangulos: mallas.reduce((s, m) => s + m.t.length / 3, 0), seconds: ms / 1000,
  };
}

function mostrarReporte(s) {
  $("sku").textContent = s.sku;
  const facts = [
    ["Medidas", (s.forma === "contorno" ? `${num(s.ancho, 0)} × ${num(s.largo, 0)} mm` : `Ø ${s.diam} mm`) + ` · ${num(s.alto)} mm de espesor`, "f-medidas"],
    ["Forma", s.forma === "contorno" ? "Contorno del dibujo" : "Círculo", "f-forma"],
    ["Estilo", s.modo === "relieve" ? `En relieve · ${num($("relieve").value)} mm` : "Misma capa (al ras)", "f-estilo"],
    ["Caras", s.dos ? "Frente y dorso" : "Solo frente", "f-caras"],
    ["Agujero", s.agujero ? `Ø ${num(s.agujero)} mm` + (s.agujeroTipo === "dibujo" ? " (el del dibujo)" : s.agujeroTipo === "argolla" ? " (argolla agregada)" : "") : "Sin agujero", "f-agujero"],
    ["Dibujo", s.forma === "contorno" ? "Entero, siguiendo su borde" : s.escalas.map((x, i) => `${i ? "dorso" : "frente"} ${Math.round(x * 100)} %`).join(" · "), "f-dibujo"],
    ["Filamento", `${num(s.gramos)} g en total`, "f-gramos"],
  ];
  $("facts").innerHTML = facts.map(([k, v, t]) => `<div><dt>${k}</dt><dd data-testid="${t}">${v}</dd></div>`).join("")
    + s.filamentos.map((f) => `<div class="minor"><dt>AMS A${f.ext} · ${esc(f.bobina)}</dt><dd data-testid="f-fil-${f.ext}">
      <span class="lg-dot" style="background:${f.color}"></span>${esc(f.rol)} · ${num(f.gramos)} g</dd></div>`).join("");
  $("warnings").innerHTML = s.warnings.map((w) => `<li>${esc(w)}</li>`).join("");
}

// las dos caras vistas de frente (el dorso, como se ve al darlo vuelta)
function pintarCaras(G) {
  for (const i of [0, 1]) {
    const cv = $("cv" + i), cx = cv.getContext("2d");
    cx.clearRect(0, 0, cv.width, cv.height);
    if (!G || i >= G.grids.length) {
      // el cartel es interfaz: toma el texto del tema (llega a AA sobre el fondo del lienzo); no es color de la pieza
      cx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--color-text").trim();
      cx.font = "600 20px system-ui, sans-serif";
      cx.textAlign = "center";
      cx.fillText(!G ? "Esperando el logo" : "Sin dorso: del color del núcleo", cv.width / 2, cv.height / 2);
      continue;
    }
    const { N } = G, g = G.grids[i], P = state.prep;
    const rgb = P.pal.map((_, ci) => { const h = colorDe(ci); return [1, 3, 5].map((o) => parseInt(h.substr(o, 2), 16)); });
    const id = new ImageData(N, N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const v = g[(N - 1 - y) * N + (i ? N - 1 - x : x)];
      if (v < 0) continue;
      const o = (y * N + x) * 4, c = rgb[v];
      id.data[o] = c[0]; id.data[o + 1] = c[1]; id.data[o + 2] = c[2]; id.data[o + 3] = 255;
    }
    const tmp = document.createElement("canvas");
    tmp.width = tmp.height = N;
    tmp.getContext("2d").putImageData(id, 0, 0);
    cx.imageSmoothingEnabled = true;
    cx.imageSmoothingQuality = "high";
    cx.drawImage(tmp, 0, 0, cv.width, cv.height);
  }
}

// ------------------------------------------------------------------ descargas
function save(name, data, mime) {
  const url = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type: mime }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

async function download(kind) {
  if (state.busy || !state.summary?.valid) return;
  if (!state.auth?.perms.download) {
    openLogin("Ingresá o creá tu cuenta gratis para descargar los archivos para imprimir.");
    return;
  }
  setBusy(true, kind === "3mf" ? "Armando el 3MF para la impresora…" : "Armando los STL…");
  const modal = mostrarExportando({ herramienta: HERRAMIENTA, formato: kind === "3mf" ? "3mf" : "zip" });
  await espera();
  await new Promise((r) => setTimeout(r, 60));      // que se dibuje el modal antes de armar el archivo
  try {
    // plan gratis: 5 archivos por día por herramienta (Premium sin límite); lo anota la base
    if (conCupo() && !snapshot().perms.premium) {
      const c = await cupo(HERRAMIENTA);
      if (c.limite !== null && c.usadas >= c.limite) throw new LimiteError();
    }
    const p = { ...state.builtOpts, cell: CELDA_ARCHIVO };
    const r = M.generate(state.prep, p);
    aRanuras(r.parts);
    const base = `llavero_logo_${p.diam}mm_${p.modo}${p.forma === "contorno" ? "_contorno" : ""}`;
    let name, data;
    if (kind === "3mf") {
      name = base + ".3mf";
      data = await M.zip(M.threeMF(r.parts, 90));
    } else {
      name = base + "_STL.zip";
      data = await M.zip(M.porFilamento(r.parts).map((m) => [`${base}_A${m.ext}.stl`, M.stl(m)]));
    }
    if (conCupo()) avisarCupo(HERRAMIENTA, await registrarDescarga(HERRAMIENTA));
    state.lastDownload = { name, bytes: data.size };
    save(name, data, kind === "3mf" ? "model/3mf" : "application/zip");
    modal.listo(name);
    setStatus(`Descargado ${name}`, "ok");
  } catch (e) {
    if (e && e.limite) modal.cerrar(); else modal.error(e && e.message);
    if (e && e.limite) {
      avisarCupo(HERRAMIENTA, { usadas: LIMITE_DIARIO, limite: LIMITE_DIARIO });
      avisarLimite(snapshot());
    }
    state.errors.push(String(e));
    setStatus("Error: " + e.message, "err");
  } finally {
    setBusy(false);
  }
}

function takePhoto() {
  const r = viewer.photo(1080, 1350);
  const a = Object.assign(document.createElement("a"), { href: r.url, download: `${state.summary?.sku || "llavero"}.png` });
  document.body.appendChild(a);
  a.click();
  a.remove();
  state.lastPhoto = { width: r.width, height: r.height };
  setStatus("Foto descargada (1080×1350)", "ok");
}

// ------------------------------------------------------------------ armado de la página
function sceneButtons() {
  $("scenes").innerHTML = Object.entries(SCENES).map(([k, S]) => `
    <button type="button" role="radio" data-k="${k}" data-testid="escena-${k}" aria-pressed="${k === state.scene}">${S.label}</button>`).join("");
}
function sections() {
  const mobile = window.matchMedia("(max-width: 860px)").matches;
  for (const f of document.querySelectorAll("fieldset.sec")) {
    if (mobile && f.hasAttribute("data-closed-mobile")) f.classList.add("closed");
    const lg = f.querySelector("legend");
    lg.setAttribute("role", "button");
    lg.tabIndex = 0;
    lg.dataset.testid = "sec-" + f.dataset.sec;
    const toggle = () => { f.classList.toggle("closed"); lg.setAttribute("aria-expanded", String(!f.classList.contains("closed"))); };
    lg.setAttribute("aria-expanded", String(!f.classList.contains("closed")));
    lg.addEventListener("click", toggle);
    lg.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
  }
}

let tSlider = null;
for (const k of Object.keys(SL)) {
  $(k).addEventListener("input", () => {
    $("o-" + k).textContent = sliderText(k);
    clearTimeout(tSlider);
    tSlider = setTimeout(() => build(k === "diam"), 180);
  });
}
for (const id of ["holeOn", "escalonado", "holeTipo"]) $(id).addEventListener("change", () => build());
for (const b of document.querySelectorAll("[data-forma]")) {
  b.addEventListener("click", () => { state.forma = b.dataset.forma; ui(); build(true); });
}
$("auto").addEventListener("change", () => { ui(); build(); });
for (const b of document.querySelectorAll("[data-modo]")) {
  b.addEventListener("click", () => { state.modo = b.dataset.modo; ui(); build(); });
}
$("dl3mf").addEventListener("click", () => download("3mf"));
$("dlstl").addEventListener("click", () => download("stl"));
botonesPremium(state, [{ el: $("photo"), que: "El render (foto)", accion: () => takePhoto() }]);
$("scenes").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-k]");
  if (!b) return;
  state.scene = b.dataset.k;
  viewer.setScene(state.scene);
  sceneButtons();
});

sections();
sceneButtons();
ui();
pintarCaras(null);
pintarAms();
// el cartel de las caras se pinta con el color del tema: al cambiarlo se vuelve a dibujar
document.addEventListener("tema", () => pintarCaras(state.vista || null));
for (const k of Object.keys(SL)) $("o-" + k).textContent = sliderText(k);
mountAccount($("account"));
onAuth((a) => { state.auth = a; });
montarCupo(HERRAMIENTA);
window.addEventListener("error", (e) => state.errors.push(String(e.message)));
setBusy(false);

montarMakes("logo");                             // makes y comentarios, debajo del visor
// al entrar ya hay un llavero armado con el ejemplo, para probar los controles enseguida; el logo
// propio lo reemplaza (si la persona subió uno antes de que termine, no se pisa)
if (!state.imgs[0] && !state.imgs[1]) cargarEjemplo().then(() => {
  state.ejemploInicial = true;
  if (state.summary) setStatus("Este es el ejemplo: subí tu logo para reemplazarlo.");
});
