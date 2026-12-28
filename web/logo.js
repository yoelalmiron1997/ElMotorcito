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
import { dorsoContacto, normalizarInstagram, avisoLegible } from "./logo-dorso.js";
import { estilizar4, AJUSTES4, aCanvas, COLORES4, PALETA4, textoUsuario } from "./logo4.js";
import { DESTINOS, guardarMarca, planDeMarca } from "./marca-reuso.js";
import { Viewer, SCENES } from "./viewer.js";
import { mountAccount, openLogin } from "./auth-ui.js";
import { onAuth, snapshot } from "./auth.js";
import { t, onLang, fmtNum } from "./i18n.js";
import { botonesPremium, avisarLimite } from "./premium.js";
import { conCupo, cupo, registrarDescarga, avisarCupo, montarCupo, LimiteError, LIMITE_DIARIO } from "./planes.js";
import { mostrarExportando } from "./exportando.js";

const HERRAMIENTA = "logo";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const num = (v, d = 1) => (+v).toFixed(d).replace(".", ",");
const DENSIDAD_PLA = 1.24;       // g/cm³
const CELDA_VISTA = 0.09;        // mm (vista); el archivo sale a 0,06 mm (los huecos finos entre letras)
const CELDA_ARCHIVO = 0.06;

// estado visible para los tests e2e (window.__logo)
const state = { ready: true, busy: false, prep: null, imgs: [null, null], summary: null, builds: 0, errors: [],
  auth: null, scene: "estudio", modo: "plano", forma: "circulo", formaAuto: true, lastDownload: null,
  ams: cargarAms(), ranura: [],
  // rediseño: un solo estado de diseño. paso del editor, cara que se mira, el dorso (cada modo con su
  // borrador: el usuario de Instagram, el texto y la imagen subida no se pisan entre sí), revisión
  // del diseño (sube con cada cambio; el archivo sólo sale de la revisión armada) y deshacer
  paso: 1, vista: "3d", esEjemplo: false, dorso: "imagen", dorsoIg: "", dorsoTexto: "", dorsoGen: null, dorsoAviso: "",
  rev: 0, builtRev: -1, historial: [],
  // "Logo en 4 colores": la imagen pasa a rojo, amarillo, blanco y negro (y la barra de Instagram
  // se rehace en esos colores). Se entra con ?estilo=4 o eligiéndolo en el paso 1.
  estilo4: new URLSearchParams(location.search).get("estilo") === "4", barra4: "rehacer", usuario4: "", info4: null, ajustes4: { ...AJUSTES4 } };
window.__logo = state;
state.celdas = { vista: CELDA_VISTA, archivo: CELDA_ARCHIVO };

// ------------------------------------------------------------------ visor
const viewer = new Viewer($("viewer"));
viewer.viewDist = 1.1;
viewer.viewDir = new THREE.Vector3(-0.2, 1.25, 0.9);
for (let f = 1; f <= 4; f++)
  viewer.mats["COLOR" + f] = new THREE.MeshStandardMaterial({ color: 0x888888, roughness: 0.55, metalness: 0, side: THREE.DoubleSide });
window.__logoViewer = viewer;
viewer.alternativa2D = () => ponerVista("frente");          // "Seguir en 2D": las dos caras del diseño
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
function setBusy(on, text = t("gen.calculating")) {
  state.busy = on;
  $("busy").hidden = !on;
  $("busy-text").textContent = text;
  const ok = !on && !!state.summary?.valid;
  for (const id of ["dl3mf", "dlstl", "photo", "lg-taller"]) $(id).disabled = !ok;
}
const espera = () => new Promise((r) => setTimeout(r, 20));

// ------------------------------------------------------------------ imágenes
async function cargarImagen(i, src, nombre) {
  const im = new Image();
  im.decoding = "async";
  im.src = src;
  try { await im.decode(); } catch { throw new Error("No pudimos leer esa imagen: puede estar dañada o en un formato que el navegador no abre. Probá con otro PNG, JPG o WEBP. Tu diseño anterior sigue acá."); }
  if (!im.naturalWidth || !im.naturalHeight) throw new Error("Esa imagen está vacía. Probá con otro archivo.");
  const max = 1600, k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight));
  const cv = document.createElement("canvas");
  cv.width = Math.round(im.naturalWidth * k);
  cv.height = Math.round(im.naturalHeight * k);
  const cx = cv.getContext("2d", { willReadFrequently: true });
  cx.fillStyle = "#fff";
  cx.fillRect(0, 0, cv.width, cv.height);
  cx.drawImage(im, 0, 0, cv.width, cv.height);
  state.imgs[i] = { canvas: cv, data: cx.getImageData(0, 0, cv.width, cv.height), nombre };
  vistaDrop(i, src);
}
// la miniatura de la zona de carga, con su botón para quitarla
function vistaDrop(i, src) {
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
const ADMITIDOS = /^image\/(png|jpeg|webp)$/;
async function desdeArchivo(i, file) {
  if (!file) return;
  error(null);
  if (!ADMITIDOS.test(file.type)) {
    error(/^image\//.test(file.type) ? "Ese formato no se puede usar. Subí un PNG, JPG o WEBP." : "Ese archivo no es una imagen. Subí un PNG, JPG o WEBP.");
    $("file" + i).value = "";
    return;
  }
  const antes = { img: state.imgs[i], dorsoEjemplo: state.dorsoEjemplo, esEjemplo: state.esEjemplo,
    forma: state.forma, formaAuto: state.formaAuto, dorso: state.dorso, otra: state.imgs[1 - i] };
  const url = URL.createObjectURL(file);
  try {
    await cargarImagen(i, url, file.name);
    if (antes.img && antes.img.url && antes.img.url !== url) URL.revokeObjectURL(antes.img.url);   // sin fugas al reemplazar
    state.imgs[i].url = url;
    state.previo = { i, ...antes };                    // para "Cancelar y volver al anterior"
    $("file" + i).value = "";                         // el mismo archivo se puede volver a elegir
    if (i === 0) { state.formaAuto = true; state.esEjemplo = false; }
    // el logo propio no se queda con el dorso del ejemplo
    if (i === 0 && state.dorsoEjemplo) { vaciar(1); state.dorso = "sin"; uiDorso(); }
    if (i === 1) { state.dorsoEjemplo = false; state.dorso = "imagen"; }
    marcarEjemplo();
    cambio();
    await analizar();
    if (i === 0) revisarColores();
    // con el logo listo se pasa a personalizar (si hay que simplificar colores, primero se decide eso)
    if (i === 0 && state.paso === 1 && $("simplif").hidden && state.summary) irPaso(2);
  } catch (e) {
    URL.revokeObjectURL(url);
    error(e.message);
    $("file" + i).value = "";
  }
}
function error(msg) {
  const e = $("lg-error");
  e.hidden = !msg;
  e.textContent = msg || "";
  if (msg) { setStatus(msg, "err"); $("drop0").setAttribute("aria-invalid", "true"); } else $("drop0").removeAttribute("aria-invalid");
}
for (const i of [0, 1]) {
  $("file" + i).addEventListener("change", (e) => desdeArchivo(i, e.target.files[0]));
  const d = $("drop" + i);
  d.addEventListener("dragover", (e) => { e.preventDefault(); d.classList.add("over"); });
  d.addEventListener("dragleave", () => d.classList.remove("over"));
  d.addEventListener("drop", (e) => { e.preventDefault(); d.classList.remove("over"); desdeArchivo(i, e.dataTransfer.files[0]); });
}
async function cargarEjemplo() {
  setBusy(true, t("lg.loading_sample"));
  error(null);
  try {
    await cargarImagen(0, "assets/herramientas/logo/ejemplo-frente.webp", "ejemplo-frente");
    await cargarImagen(1, "assets/herramientas/logo/ejemplo-dorso.webp", "ejemplo-dorso");
    state.formaAuto = true;
    state.dorsoEjemplo = true;
    state.esEjemplo = true;
    state.dorso = "imagen";
  } catch (e) { setStatus(e.message, "err"); }
  setBusy(false);
  marcarEjemplo();
  cambio();
  await analizar();
}
// la muestra se marca "Ejemplo" hasta que la persona sube su propio logo
function marcarEjemplo() {
  $("tag-ejemplo").hidden = !state.esEjemplo || !state.imgs[0];
  const im = state.imgs[0];
  $("lg-archivo-nombre").textContent = !im ? "Sin logo" : state.esEjemplo ? "Ejemplo · Costa Acuática" : im.nombre;
  if (im) { $("lg-archivo-img").src = im.canvas.toDataURL("image/png"); $("res-img").src = $("lg-archivo-img").src; }
  pintarMinis();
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

// el frente que va al motor: la imagen tal cual o, en 4 colores, su versión estilizada (se guarda
// para no rehacerla si no cambió la imagen, la barra ni el usuario)
let cache4 = null;
async function frenteMotor() {
  const im = state.imgs[0];
  if (!state.estilo4 || !im) return im;
  const clave = [state.barra4, textoUsuario(state.usuario4), JSON.stringify(state.ajustes4)].join("|");
  if (!cache4 || cache4.im !== im || cache4.clave !== clave) {
    const r = await estilizar4(im, { barra: state.barra4, usuario: state.usuario4, ajustes: state.ajustes4 });
    cache4 = { im, clave, img: { canvas: r.canvas, data: r.data, nombre: im.nombre }, info: r.info };
  }
  state.info4 = cache4.info;
  pintar4();
  return cache4.img;
}
async function dorsoMotor() {
  const d = await ladoDorso();
  if (!d || !state.estilo4 || state.dorso !== "imagen") return d;
  const r = await estilizar4(d, { barra: "imagen", ajustes: state.ajustes4 });             // el dorso subido, también en 4 colores
  return { canvas: r.canvas, data: r.data, nombre: d.nombre };
}

async function analizar() {
  if (!state.imgs[0]) {
    state.prep = null; state.summary = null; state.vista = null;
    viewer.model.clear();
    $("pal").innerHTML = "";
    $("facts").innerHTML = ""; $("warnings").innerHTML = ""; $("sku").textContent = "—";
    pintarCaras(null);
    setBusy(false);
    setStatus(state.imgs[1] ? t("lg.need_front") : t("lg.status_init"));
    return;
  }
  setBusy(true, t("lg.finding_colors"));
  await espera();
  try {
    const lista = [await frenteMotor(), await dorsoMotor()].filter(Boolean);
    state.prep = M.prepare(lista.map((x) => x.data), +$("k").value, lista.map((x) => recortador(x.canvas)),
      { ...(state.estilo4 ? { paleta: PALETA4, nucleo: "borde" } : {}), planos: lista.map((x) => !!x.plano) });
    // cada color del dibujo a la ranura del AMS más parecida (se puede cambiar)
    state.ranura = asignar(state.prep.pal, state.ams);
    // forma sugerida al cargar un frente nuevo: redondo → círculo; otra forma → su contorno
    if (state.formaAuto) { state.forma = state.prep.redondo ? "circulo" : "contorno"; state.formaAuto = false; ui(); }
    pintarPaleta();
  } catch (e) {
    state.errors.push(String(e));
    setStatus(t("lg.err_analyze", { msg: e.message }), "err");
    setBusy(false);
    return;
  }
  setBusy(false);
  await build(true);
}
$("k").addEventListener("change", () => { cambio(); if (state.imgs[0]) analizar(); });

// ------------------------------------------------------------------ mi AMS y paleta
// "Mi AMS": las 4 ranuras con su bobina (queda guardado). Cada color del dibujo se imprime con una
// ranura: la vista lo pinta con el color de esa bobina y el 3MF pone la parte en el filamento con
// el mismo número, así al sincronizar el AMS (Sobrescribir o Cartografía) no hay que tocar nada.
const hex = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
const colorDe = (ci) => state.ams[(state.ranura[ci] || 1) - 1].color;
function rolDe(ci) {
  const P = state.prep;
  const n = P.nucleo ?? P.dark;
  if (ci === n && ci !== P.dark) return t("lg4.role_edge");
  return ci === P.dark ? (n === P.dark ? "contorno y núcleo" : "contorno") : ci === P.sides[0].info.bg ? "fondo" : "detalle";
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
  pintarColores();
}
function cambioDeColores() {
  cambio();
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
  cambio();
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
      (!$("holeOn").checked ? "" : conAgujero ? " El dibujo ya trae un agujero arriba: se usa ese." : " Se le agrega una argolla arriba para colgarlo.")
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
  setBusy(true, t("llav.building"));
  state.revEnCurso = state.rev;                       // la revisión que se arma (si cambia algo mientras, se vuelve a armar)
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
    state.builtRev = state.summary.rev = state.revEnCurso;
    state.ultimo = foto();                              // lo que se recupera con "Deshacer"
    mostrarReporte(state.summary);
    state.builds++;
    setStatus(t("gen.ready_s", { s: num(state.summary.seconds, 2) }), "ok");
  } catch (e) {
    state.errors.push(String(e));
    state.summary = null;
    state.builtRev = state.revEnCurso;
    setStatus(t("gen.err_prefix", { msg: e.message }), "err");
  } finally {
    setBusy(false);
  }
  if (pendiente || state.builtRev !== state.rev) { pendiente = false; if (state.prep) build(); }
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
  state.dorsoAviso = state.dorso === "instagram" || state.dorso === "texto" ? avisoLegible(state.dorsoGen, p.diam, state.dorso) : "";
  if (state.dorsoAviso) avisos.unshift(state.dorsoAviso);
  const usadas = P.pal.map((_, ci) => state.ranura[ci]);
  const repetida = usadas.find((r, i) => usadas.indexOf(r) !== i);
  if (repetida) avisos.push(`Dos colores del dibujo van a la misma bobina (A${repetida}): salen del mismo color.`);
  return {
    valid: true, sku: `LLAVERO-LOGO-${p.diam}-${p.modo === "relieve" ? "REL" : "PLANO"}${libre ? "-CONTORNO" : ""}`,
    modo: p.modo, forma: p.forma, diam: p.diam, ancho: r.G.ancho, largo: r.G.alto, alto: r.total, dos, escalas: p.scales,
    agujero: dAgujero, agujeroTipo: p.hole.on ? H.tipo || "circulo" : "no",
    filamentos: fil, gramos: fil.reduce((s, f) => s + f.gramos, 0), warnings: avisos, dorso: state.dorso,
    dorsoTexto: state.dorso === "instagram" ? normalizarInstagram(state.dorsoIg) : state.dorso === "texto" ? state.dorsoTexto : "",
    triangulos: mallas.reduce((s, m) => s + m.t.length / 3, 0), seconds: ms / 1000,
  };
}

function mostrarReporte(s) {
  $("sku").textContent = s.sku;
  if (state.estilo4) queueMicrotask(pintar4);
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
  pintarResumen();
  uiDorso();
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
  pintarPlano();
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

// un solo pedido de descarga a la vez: un doble toque no arma (ni cuenta) dos archivos
let descargando = false;
async function download(kind) {
  if (descargando) return;
  descargando = true;
  state.pedidosDescarga = (state.pedidosDescarga || 0) + 1;
  try { await descargarAhora(kind); } finally { descargando = false; }
}
async function descargarAhora(kind) {
  if (state.busy || !state.summary?.valid) return;
  // si hay un cambio todavía sin armar, primero se arma: nunca sale la versión anterior
  if (tSlider || state.builtRev !== state.rev) { clearTimeout(tSlider); tSlider = null; await build(); if (!state.summary?.valid) return; }
  if (!state.auth?.perms.download) {
    pedirIngreso();
    return;
  }
  setBusy(true, kind === "3mf" ? t("lg.building_3mf") : t("llav.building_stl"));
  const modal = mostrarExportando({ herramienta: HERRAMIENTA, formato: kind === "3mf" ? "3mf" : "zip" });
  await espera();
  await new Promise((r) => setTimeout(r, 60));      // que se dibuje el modal antes de armar el archivo
  try {
    // plan gratis: 5 archivos por día por herramienta (Premium sin límite); lo anota la base
    if (conCupo() && !snapshot().perms.premium) {
      let c = null;
      try { c = await cupo(HERRAMIENTA); } catch (e) { if (!e.sinRespuesta) throw e; }   // sin respuesta: lo controla la anotación
      if (c && c.limite !== null && c.usadas >= c.limite) throw new LimiteError();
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
    if (conCupo()) {
      try { avisarCupo(HERRAMIENTA, await registrarDescarga(HERRAMIENTA)); }
      catch (e) { if (!e.sinRespuesta) throw e; }     // la base no contestó: el archivo ya está, sale igual
    }
    state.lastDownload = { name, bytes: data.size };
    save(name, data, kind === "3mf" ? "model/3mf" : "application/zip");
    modal.listo(name);
    setStatus(t("gen.downloaded", { name }), "ok");
  } catch (e) {
    if (e && e.limite) modal.cerrar(); else modal.error(e && e.message);
    if (e && e.limite) {
      avisarCupo(HERRAMIENTA, { usadas: LIMITE_DIARIO, limite: LIMITE_DIARIO });
      avisarLimite(snapshot());
    }
    state.errors.push(String(e));
    setStatus(e && e.limite ? t("lg.err_limit_kept") : t("lg.err_dl_kept", { msg: e.message }), "err");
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
  setStatus(t("gen.photo_downloaded"), "ok");
}

// ------------------------------------------------------------------ editor guiado (rediseño)
// Tres pasos (Tu logo · Personalizá · Descargá) sobre el mismo estado: cambiar de paso, de cara o de
// modo simple/avanzado no reinicia nada. Los controles simples manejan los de siempre (que quedan
// en "Ajustes de impresión"), así el motor y los tests ven lo mismo.
const pasoPanel = (n) => document.querySelector(`[data-paso-panel="${n}"]`);
function irPaso(n, foco = true) {
  n = Math.max(1, Math.min(3, +n));
  if (n > 1 && !state.imgs[0]) { error(t("lg.need_front_first")); n = 1; }
  state.paso = n;
  document.querySelector(".lg-editor").dataset.paso = String(n);
  for (const k of [1, 2, 3]) pasoPanel(k).hidden = k !== n;
  for (const b of document.querySelectorAll("#pasos [data-ir]")) {
    const k = +b.dataset.ir;
    if (k === n) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
    b.classList.toggle("hecho", k < n);
  }
  if (n === 3) pintarResumen();
  if (foco) { const h = pasoPanel(n).querySelector(".lg-h"); h.tabIndex = -1; h.focus({ preventScroll: true }); }
  if (foco && matchMedia("(max-width: 860px)").matches) pasoPanel(n).scrollIntoView({ block: "start" });
}

// cada cambio de diseño sube la revisión y guarda lo anterior para "Deshacer"
function foto() {
  const v = {};
  for (const el of document.querySelectorAll(".panel input, .panel select, .panel textarea"))
    if (el.id && el.type !== "file") v[el.id] = el.type === "checkbox" ? el.checked : el.value;
  return { v, modo: state.modo, forma: state.forma, dorso: state.dorso, dorsoIg: state.dorsoIg, dorsoTexto: state.dorsoTexto,
    ams: state.ams.map((r) => ({ ...r })), ranura: [...state.ranura], estilo4: state.estilo4, barra4: state.barra4, usuario4: state.usuario4, ajustes4: { ...state.ajustes4 } };
}
let ultimaFoto = 0;
function cambio() {
  state.rev++;
  const ahora = performance.now();
  if (ahora - ultimaFoto > 600 && state.ultimo) {         // un arrastre de control es un solo paso
    state.historial.push(state.ultimo);
    if (state.historial.length > 30) state.historial.shift();
  }
  ultimaFoto = ahora;
  $("deshacer").disabled = !state.historial.length;
}
async function deshacer() {
  const f = state.historial.pop();
  $("deshacer").disabled = !state.historial.length;
  if (!f) return;
  for (const [id, val] of Object.entries(f.v)) { const el = $(id); if (!el) continue; if (el.type === "checkbox") el.checked = val; else el.value = val; }
  Object.assign(state, { modo: f.modo, forma: f.forma, dorso: f.dorso, dorsoIg: f.dorsoIg, dorsoTexto: f.dorsoTexto, ams: f.ams, ranura: f.ranura,
    estilo4: !!f.estilo4, barra4: f.barra4 || "rehacer", usuario4: f.usuario4 || "", ajustes4: { ...AJUSTES4, ...(f.ajustes4 || {}) } });
  pintar4();
  for (const k of Object.keys(SL)) $("o-" + k).textContent = sliderText(k);
  guardarAms(state.ams);
  pintarAms();
  state.rev++;
  ui(); uiDorso();
  await analizar();
  setStatus(t("lg.undid"), "ok");
}

// ---- vista: Frente, Dorso (2D, del mismo diseño) o 3D
function ponerVista(v) {
  state.vista = v;
  for (const b of document.querySelectorAll("[data-vista]")) b.setAttribute("aria-selected", String(b.dataset.vista === v));
  const plano = v !== "3d";
  $("plano").hidden = !plano;
  $("viewer").classList.toggle("lg-oculto", plano);
  pintarPlano();
}
let zoom2d = 1;
function pintarPlano() {
  if (state.vista === "3d") return;
  const i = state.vista === "dorso" ? 1 : 0, src = $("cv" + i), cv = $("cv-plano"), cx = cv.getContext("2d");
  cx.clearRect(0, 0, cv.width, cv.height);
  const L = cv.width * zoom2d, o = (cv.width - L) / 2;
  cx.imageSmoothingQuality = "high";
  cx.drawImage(src, o, o, L, L);
  $("plano-cara").textContent = i ? (state.summary?.dos ? "Dorso (como se lee al darlo vuelta)" : "Sin dorso") : "Frente";
}
function zoom(k) {
  if (state.vista !== "3d") { zoom2d = Math.max(0.6, Math.min(2.5, zoom2d * k)); pintarPlano(); return; }
  const c = viewer.camera, t = viewer.controls.target;
  c.position.sub(t).multiplyScalar(1 / k).add(t);
  viewer.controls.update();
}

// colores sacados del dibujo (paleta del motor o la esquina de la imagen), para las vistas 2D
const aHex = (c) => "#" + c.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("");
function colorDeEsquina(cv) {
  const d = cv.getContext("2d", { willReadFrequently: true }).getImageData(1, 1, 1, 1).data;
  return aHex([d[0], d[1], d[2]]);
}

// ---- miniaturas de las dos formas, con el logo cargado (2D: no se arma ninguna malla de más)
function pintarMinis() {
  const im = state.imgs[0];
  for (const [id, forma] of [["mini-circulo", "circulo"], ["mini-contorno", "contorno"]]) {
    const cv = $(id), cx = cv.getContext("2d"), W = cv.width;
    cx.clearRect(0, 0, W, W);
    if (!im) continue;
    const src = im.canvas, lado = Math.max(src.width, src.height), k = (W - 8) / lado;
    const w = src.width * k, h = src.height * k, x = (W - w) / 2, y = (W - h) / 2;
    if (forma === "circulo") {
      cx.save();
      // el aro con el color oscuro del logo y adentro su fondo (los dos salen del dibujo, no de la interfaz)
      cx.beginPath(); cx.arc(W / 2, W / 2, W / 2 - 3, 0, Math.PI * 2); cx.fillStyle = state.prep ? aHex(state.prep.pal[state.prep.dark]) : colorDeEsquina(src); cx.fill();
      cx.beginPath(); cx.arc(W / 2, W / 2, W / 2 - 7, 0, Math.PI * 2); cx.clip();
      cx.fillStyle = colorDeEsquina(src); cx.fillRect(0, 0, W, W);
      const kk = Math.min((W - 14) / src.width, (W - 14) / src.height);
      cx.drawImage(src, (W - src.width * kk) / 2, (W - src.height * kk) / 2, src.width * kk, src.height * kk);
      cx.restore();
    } else {
      // el fondo de la imagen (el color de las esquinas) se vuelve transparente: queda la silueta
      const t = document.createElement("canvas");
      t.width = t.height = W;
      const tx = t.getContext("2d", { willReadFrequently: true });
      tx.drawImage(src, x, y, w, h);
      const d = tx.getImageData(0, 0, W, W), D = d.data;
      const p0 = ((Math.round(y) + 1) * W + Math.round(x) + 1) * 4, bg = [D[p0], D[p0 + 1], D[p0 + 2]];
      for (let q = 0; q < D.length; q += 4) {
        const dd = Math.abs(D[q] - bg[0]) + Math.abs(D[q + 1] - bg[1]) + Math.abs(D[q + 2] - bg[2]);
        if (dd < 60 || D[q + 3] === 0) D[q + 3] = 0;
      }
      tx.putImageData(d, 0, 0);
      cx.drawImage(t, 0, 0);
    }
  }
}

// ---- tamaño rápido: 4, 5 o 6 cm; la medida exacta del motor (Ajustes) no se redondea
function uiTamano() {
  const d = +$("diam").value, libre = state.forma === "contorno";
  // argolla: con o sin (el mismo control que "Agujero para la argolla" de Ajustes)
  const conArgolla = $("holeOn").checked;
  for (const b of document.querySelectorAll("[data-argolla]")) b.setAttribute("aria-pressed", String((b.dataset.argolla === "con") === conArgolla));
  $("argolla-hint").textContent = conArgolla ? "" : t("lg.ring_none_hint");
  // contorno: los botones son atajos del deslizador; el que coincide queda marcado
  const o = +$("outline").value, libreC = state.forma === "contorno";
  for (const b of document.querySelectorAll("[data-contorno]")) b.setAttribute("aria-pressed", String(Math.abs(+b.dataset.contorno - o) < 0.05));
  $("lg-contorno").textContent = libreC ? t("lg.edge_free") : t("lg.edge");
  $("contorno-hint").textContent = libreC ? t("lg.edge_free_hint") : t("lg.edge_hint");
  for (const b of document.querySelectorAll("[data-mm]")) b.setAttribute("aria-pressed", String(+b.dataset.mm === d));
  const s = state.summary;
  const real = !s ? "" : libre ? `Medida real: ${num(s.ancho, 0)} × ${num(s.largo, 0)} mm (el lado más largo, ${d} mm)` : `Diámetro: ${d} mm`;
  $("tam-hint").textContent = [real, [40, 50, 60].includes(d) ? "" : "Medida exacta elegida en Ajustes de impresión."].filter(Boolean).join(" · ");
  $("medida").innerHTML = !s ? "" : `<span class="lg-regla" aria-hidden="true"></span><span>${libre ? `${num(s.ancho, 0)} × ${num(s.largo, 0)} mm` : `${num(d / 10, d % 10 ? 1 : 0)} cm`}</span>`;
}

// ---- colores del logo: muestras con nombre (la bobina de cada color); la asignación a ranuras
//      del AMS sigue aparte, en Ajustes de impresión
let colorAbierto = null;
function pintarColores() {
  const P = state.prep, caja = $("colores");
  if (!P) { caja.innerHTML = ""; return; }
  const orden = P.pal.map((_, ci) => ci).sort((a, b) => P.ext[a] - P.ext[b]);
  caja.innerHTML = orden.map((ci) => {
    const r = state.ams[(state.ranura[ci] || 1) - 1];
    return `<button type="button" class="lg-color" data-ci="${ci}" data-testid="color-${P.ext[ci]}" aria-pressed="${colorAbierto === ci}"
      aria-label="${esc(rolDe(ci))}: ${esc(r.nombre)}. Cambiar"><span class="lg-ams-c" style="background:${r.color}"></span>
      <span><b>${esc(r.nombre)}</b><small>${esc(rolDe(ci))}</small></span></button>`;
  }).join("");
}
function abrirPicker(ci) {
  colorAbierto = colorAbierto === ci ? null : ci;
  pintarColores();
  const pk = $("picker");
  pk.hidden = colorAbierto === null;
  if (pk.hidden) return;
  const actual = state.ams[(state.ranura[ci] || 1) - 1].color.toUpperCase();
  pk.innerHTML = `<p class="hint small">Color para el ${esc(rolDe(ci))}:</p>` + PLA_BASIC.map(([n, c]) =>
    `<button type="button" class="lg-sw-op" data-c="${c}" data-testid="op-${c.slice(1)}" aria-pressed="${c.toUpperCase() === actual}" title="${esc(n)}">
      <span class="lg-ams-c" style="background:${c}"></span><span>${esc(n)}</span></button>`).join("");
  pk.querySelector('[aria-pressed="true"]')?.focus() || pk.querySelector("button")?.focus();
}
function elegirColor(ci, color) {
  const slot = (state.ranura[ci] || 1) - 1;
  state.ams[slot] = { color, nombre: nombreDe(color) };
  colorAbierto = null;
  $("picker").hidden = true;
  cambioDeColores();
  $("colores").querySelector(`[data-ci="${ci}"]`)?.focus();
}
// restaurar: cada color del dibujo vuelve a la bobina más parecida al color original del logo
function restaurarColores() {
  const P = state.prep;
  if (!P) return;
  const dist = (a, h) => { const b = [1, 3, 5].map((o) => parseInt(h.substr(o, 2), 16)); return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2; };
  P.pal.forEach((c, ci) => {
    const mejor = PLA_BASIC.reduce((m, x) => (dist(c, x[1]) < dist(c, m[1]) ? x : m), PLA_BASIC[0]);
    state.ams[(state.ranura[ci] || 1) - 1] = { color: mejor[1], nombre: mejor[0] };
  });
  cambioDeColores();
  setStatus(t("lg.restored_colors"), "ok");
}

// ---- dorso: Sin dorso, Instagram, Texto o Imagen (cada uno con su borrador)
let coloresCache = null;
// proporción del dibujo del frente (ancho y alto de lo que no es fondo), para el dorso en Silueta
let cajaCache = null;
function cajaFrente() {
  const im = state.estilo4 && cache4?.img ? cache4.img : state.imgs[0];
  if (cajaCache && cajaCache.im === im) return cajaCache.caja;
  const P = M.prepare([im.data], 2, [recortador(im.canvas)]);
  const S = P.sides[0].sil, [x0, y0, x1, y1] = S.bb, SRC = M.SRC;
  const lado = Math.max(x1 - x0 + 1, y1 - y0 + 1), pcx = (x0 + x1 + 1) / 2, pcy = (y0 + y1 + 1) / 2;
  // la silueta del frente como se ve del dorso (espejada), en una grilla de G×G sobre la imagen del
  // dorso, con la distancia de cada celda al borde (en fracción del lado): ahí tiene que entrar el texto
  const G = 200, dentro = new Uint8Array(G * G);
  for (let v = 0; v < G; v++) for (let u = 0; u < G; u++) {
    const X = Math.floor(pcx - ((u + 0.5) / G - 0.5) * lado), Y = Math.floor(pcy + ((v + 0.5) / G - 0.5) * lado);
    let ok = X >= 0 && Y >= 0 && X < SRC && Y < SRC && !S.fuera[Y * SRC + X];
    if (ok && S.hole && Math.hypot(X - S.hole.x, Y - S.hole.y) < S.hole.r * 1.6) ok = false;
    dentro[v * G + u] = ok ? 1 : 0;
  }
  cajaCache = { im, caja: { ancho: x1 - x0 + 1, alto: y1 - y0 + 1, G, dist: distanciaAdentro(dentro, G) } };
  return cajaCache.caja;
}
// distancia (en celdas, aproximada con chaflán 3-4) de cada celda de adentro al afuera
function distanciaAdentro(dentro, G) {
  const D = new Float32Array(G * G);
  for (let k = 0; k < G * G; k++) D[k] = dentro[k] ? 1e9 : 0;
  const at = (u, v) => (u < 0 || v < 0 || u >= G || v >= G ? 0 : D[v * G + u]);
  for (let v = 0; v < G; v++) for (let u = 0; u < G; u++) {
    const k = v * G + u; if (!D[k]) continue;
    D[k] = Math.min(D[k], at(u - 1, v) + 3, at(u, v - 1) + 3, at(u - 1, v - 1) + 4, at(u + 1, v - 1) + 4);
  }
  for (let v = G - 1; v >= 0; v--) for (let u = G - 1; u >= 0; u--) {
    const k = v * G + u; if (!D[k]) continue;
    D[k] = Math.min(D[k], at(u + 1, v) + 3, at(u, v + 1) + 3, at(u + 1, v + 1) + 4, at(u - 1, v + 1) + 4);
  }
  for (let k = 0; k < G * G; k++) D[k] /= 3 * G;              // en fracción del lado de la imagen
  return D;
}
function coloresFrente() {
  if (state.estilo4) return { fondo: COLORES4[0].hex, tinta: COLORES4[1].hex };
  const im = state.imgs[0], k = +$("k").value;
  if (coloresCache && coloresCache.im === im && coloresCache.k === k) return coloresCache;
  const P = M.prepare([im.data], k, [recortador(im.canvas)]);
  coloresCache = { im, k, fondo: aHex(P.pal[P.sides[0].info.bg]), tinta: aHex(P.pal[P.dark]) };
  return coloresCache;
}
async function ladoDorso() {
  if (state.dorso === "sin") { state.dorsoGen = null; return null; }
  if (state.dorso === "imagen") { state.dorsoGen = null; return state.imgs[1]; }
  if (!state.imgs[0]) return null;
  const c = coloresFrente();
  // en Silueta el dorso no es un disco: se dibuja del tamaño de la pieza y la llena entera
  const caja = state.forma === "contorno" ? cajaFrente() : null;
  const g = await dorsoContacto({ tipo: state.dorso, valor: state.dorso === "instagram" ? state.dorsoIg : state.dorsoTexto, fondo: c.fondo, tinta: c.tinta, caja });
  state.dorsoGen = g;
  return g ? { canvas: g.canvas, data: g.data, nombre: g.nombre, plano: !!g.plano } : null;
}
function uiDorso() {
  for (const b of document.querySelectorAll("[data-dorso]")) b.setAttribute("aria-pressed", String(b.dataset.dorso === state.dorso));
  $("row-instagram").hidden = state.dorso !== "instagram";
  $("row-texto").hidden = state.dorso !== "texto";
  $("row-imagen").hidden = state.dorso !== "imagen";
  if ($("inp-instagram").value !== state.dorsoIg && document.activeElement !== $("inp-instagram")) $("inp-instagram").value = state.dorsoIg;
  if ($("inp-texto").value !== state.dorsoTexto && document.activeElement !== $("inp-texto")) $("inp-texto").value = state.dorsoTexto;
  const vacio = (state.dorso === "instagram" && !normalizarInstagram(state.dorsoIg)) || (state.dorso === "texto" && !state.dorsoTexto.trim());
  const msg = state.dorso === "sin" ? "El dorso queda liso, del color del núcleo." : vacio
    ? (state.dorso === "instagram" ? "Escribí tu usuario: se ve con una sola @." : "Escribí el texto del dorso.")
    : state.dorso === "imagen" && !state.imgs[1] ? "Subí la imagen del dorso (opcional)." : state.dorsoAviso || "";
  $("dorso-aviso").textContent = msg;
  $("dorso-aviso").classList.toggle("err", !!state.dorsoAviso && msg === state.dorsoAviso);
  for (const id of ["inp-instagram", "inp-texto"]) $(id).setAttribute("aria-invalid", String(!!state.dorsoAviso && msg === state.dorsoAviso));
}
let tDorso = null;
function dorsoCambio(inmediato = false) {
  cambio();
  uiDorso();
  clearTimeout(tDorso);
  tDorso = setTimeout(async () => { tDorso = null; if (state.imgs[0]) { await analizar(); uiDorso(); } }, inmediato ? 0 : 450);
}

// ---- simplificación: si la imagen tiene degradados o más colores que los que se imprimen
function contarColores(im) {
  const D = im.data.data, n = new Map(), paso = Math.max(4, Math.floor(D.length / 4 / 40000)) * 4;
  let tot = 0;
  for (let q = 0; q < D.length; q += paso) { const key = (D[q] >> 4) << 8 | (D[q + 1] >> 4) << 4 | (D[q + 2] >> 4); n.set(key, (n.get(key) || 0) + 1); tot++; }
  return [...n.values()].filter((v) => v / tot > 0.004).length;
}
function revisarColores() {
  const im = state.imgs[0], k = +$("k").value;
  const muchos = im && !state.esEjemplo && !state.estilo4 && contarColores(im) > k * 3;   // en 4 colores ya se reduce sola
  $("simplif").hidden = !muchos;
  if (!muchos) return;
  $("simplif-k").textContent = String(k);
  const o = $("cv-orig").getContext("2d"), L = $("cv-orig").width;
  o.fillStyle = colorDeEsquina(im.canvas); o.fillRect(0, 0, L, L);
  const kk = Math.min(L / im.canvas.width, L / im.canvas.height);
  o.drawImage(im.canvas, (L - im.canvas.width * kk) / 2, (L - im.canvas.height * kk) / 2, im.canvas.width * kk, im.canvas.height * kk);
  $("cv-red").getContext("2d").drawImage($("cv0"), 0, 0, L, L);
}
async function cancelarSimplificacion() {
  const pv = state.previo;
  $("simplif").hidden = true;
  if (!pv) return;
  if (pv.img) { state.imgs[pv.i] = pv.img; vistaDrop(pv.i, pv.img.url || pv.img.canvas.toDataURL()); } else vaciar(pv.i);
  state.esEjemplo = pv.esEjemplo; state.dorsoEjemplo = pv.dorsoEjemplo;
  state.forma = pv.forma; state.formaAuto = false; state.dorso = pv.dorso;
  if (pv.i === 0 && pv.otra && !state.imgs[1]) {          // el dorso que se sacó al subir el logo vuelve
    state.imgs[1] = pv.otra;
    vistaDrop(1, pv.otra.url || pv.otra.canvas.toDataURL());
  }
  ui(); uiDorso();
  state.previo = null;
  marcarEjemplo();
  cambio();
  await analizar();
  setStatus(t("lg.back_prev_img"), "ok");
}

// ---- resumen y descarga
function pintarResumen() {
  const s = state.summary;
  uiTamano();
  if (!s) { $("res-linea").textContent = "—"; return; }
  const tam = s.forma === "contorno" ? `${num(s.ancho, 0)} × ${num(s.largo, 0)} mm` : `${num(s.diam / 10, s.diam % 10 ? 1 : 0)} cm`;
  const caras = s.dos ? "2 caras" : "1 cara";
  const n = s.filamentos.length;
  $("res-linea").textContent = `${tam} · ${n} ${n === 1 ? "color" : "colores"} · ${caras} · ${s.modo === "relieve" ? "En relieve" : "Plano"}`;
  pintarCuenta();
}
function pintarCuenta() {
  const a = state.auth, c = $("lg-cuenta");
  if (!a || !a.configured) { c.innerHTML = `<p>Descarga libre en esta versión. Este llavero no lleva marca de agua grabada.</p>`; return; }
  const marca = "Este llavero no lleva marca de agua grabada.";
  if (!a.user) {
    c.innerHTML = `<p><strong>Cuenta gratis</strong>: ${LIMITE_DIARIO} descargas por día en este generador. ${marca}</p>
      <p><strong>Uso personal</strong> · <a href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer">Consultar uso comercial</a></p>
      <button type="button" class="primary" data-testid="ingresar-descargar">Ingresar para descargar</button>
      <p class="hint small">Mirar el diseño y abrir este resumen no gasta descargas. Mientras ingresás, tu diseño queda guardado solo en este dispositivo.</p>`;
    c.querySelector("button").addEventListener("click", pedirIngreso);
    return;
  }
  c.innerHTML = `<p>${a.perms.premium ? "<strong>Premium</strong>: descargas sin límite." : `<strong>Cuenta gratis</strong>: ${LIMITE_DIARIO} descargas por día en este generador.`} ${marca}</p>
    <p><strong>Uso personal</strong> · <a href="https://www.instagram.com/elmotorcito3d/" target="_blank" rel="noopener noreferrer">Consultar uso comercial</a></p>`;
}

// ---- el borrador sobrevive al ingreso (también si el ingreso recarga la página, como con Google)
const BORRADOR = "lg-borrador";
function pedirIngreso() {
  guardarBorrador();
  openLogin(t("lg.login_dl_kept"));
}
function guardarBorrador() {
  if (!state.imgs[0]) return;
  try {
    sessionStorage.setItem(BORRADOR, JSON.stringify({ ...foto(), paso: state.paso, esEjemplo: state.esEjemplo, dorsoEjemplo: state.dorsoEjemplo,
      imgs: state.imgs.map((im) => im && { src: im.canvas.toDataURL("image/png"), nombre: im.nombre }) }));
  } catch { /* sin lugar: se sigue sin borrador */ }
}
async function recuperarBorrador() {
  let b = null;
  try { b = JSON.parse(sessionStorage.getItem(BORRADOR) || "null"); sessionStorage.removeItem(BORRADOR); } catch {}
  if (!b || !b.imgs || !b.imgs[0]) return false;
  try {
    for (const i of [0, 1]) if (b.imgs[i]) await cargarImagen(i, b.imgs[i].src, b.imgs[i].nombre);
  } catch { return false; }
  for (const [id, val] of Object.entries(b.v || {})) { const el = $(id); if (!el) continue; if (el.type === "checkbox") el.checked = val; else el.value = val; }
  Object.assign(state, { estilo4: !!b.estilo4, barra4: b.barra4 || "rehacer", usuario4: b.usuario4 || "", ajustes4: { ...AJUSTES4, ...(b.ajustes4 || {}) } });
  pintar4();
  Object.assign(state, { modo: b.modo, forma: b.forma, dorso: b.dorso, dorsoIg: b.dorsoIg || "", dorsoTexto: b.dorsoTexto || "",
    esEjemplo: !!b.esEjemplo, dorsoEjemplo: !!b.dorsoEjemplo, formaAuto: false });
  for (const k of Object.keys(SL)) $("o-" + k).textContent = sliderText(k);
  ui(); uiDorso(); marcarEjemplo();
  await analizar();
  irPaso(b.paso || 3, false);
  setStatus(t("lg.recovered"), "ok");
  return true;
}

function montarEditor() {
  document.querySelector(".lg-editor").addEventListener("click", (e) => {
    const b = e.target.closest("[data-ir]");
    if (b) irPaso(+b.dataset.ir);
  });
  for (const b of document.querySelectorAll("[data-vista]")) b.addEventListener("click", () => ponerVista(b.dataset.vista));
  $("zoom-mas").addEventListener("click", () => zoom(1.2));
  $("zoom-menos").addEventListener("click", () => zoom(1 / 1.2));
  $("vista-reset").addEventListener("click", () => { zoom2d = 1; if (state.vista === "3d") viewer.fit(); else pintarPlano(); });
  $("deshacer").addEventListener("click", deshacer);
  for (const b of document.querySelectorAll("[data-contorno]")) b.addEventListener("click", () => {
    const v = +b.dataset.contorno;
    if (Math.abs(+$("outline").value - v) < 1e-6) return;
    $("outline").value = v;
    $("outline").dispatchEvent(new Event("input"));
    $("outline").dispatchEvent(new Event("change"));
    uiTamano();
  });
  for (const b of document.querySelectorAll("[data-argolla]")) b.addEventListener("click", () => {
    const on = b.dataset.argolla === "con";
    if ($("holeOn").checked === on) return;
    $("holeOn").checked = on;
    $("holeOn").dispatchEvent(new Event("change"));
    uiTamano();
    ui();
  });
  for (const b of document.querySelectorAll("[data-mm]")) b.addEventListener("click", () => {
    if (+$("diam").value === +b.dataset.mm) return;
    cambio();
    $("diam").value = b.dataset.mm;
    $("o-diam").textContent = sliderText("diam");
    uiTamano();
    build(true);
  });
  $("colores").addEventListener("click", (e) => { const b = e.target.closest("[data-ci]"); if (b) abrirPicker(+b.dataset.ci); });
  $("picker").addEventListener("click", (e) => { const b = e.target.closest("[data-c]"); if (b && colorAbierto !== null) elegirColor(colorAbierto, b.dataset.c); });
  $("picker").addEventListener("keydown", (e) => { if (e.key === "Escape") { const ci = colorAbierto; colorAbierto = null; $("picker").hidden = true; pintarColores(); $("colores").querySelector(`[data-ci="${ci}"]`)?.focus(); } });
  $("colores-restaurar").addEventListener("click", restaurarColores);
  for (const b of document.querySelectorAll("[data-dorso]")) b.addEventListener("click", () => {
    if (state.dorso === b.dataset.dorso) return;
    state.dorso = b.dataset.dorso;
    dorsoCambio(true);
  });
  $("inp-instagram").addEventListener("input", (e) => { state.dorsoIg = e.target.value; dorsoCambio(); });
  $("inp-instagram").addEventListener("blur", (e) => { const v = normalizarInstagram(e.target.value); e.target.value = state.dorsoIg = v; });
  $("inp-texto").addEventListener("input", (e) => { state.dorsoTexto = e.target.value; dorsoCambio(); });
  $("simplif-ok").addEventListener("click", () => { $("simplif").hidden = true; state.previo = null; setStatus(t("lg.simplif_ready"), "ok"); irPaso(2); });
  $("simplif-no").addEventListener("click", cancelarSimplificacion);
  document.addEventListener("visor-3d", (e) => { if (!e.detail.ok && state.vista === "3d") setStatus(t("lg.err_webgl_2d"), "err"); });
  // teclado: la zona de carga se activa con Enter o Espacio
  const d0 = $("drop0");
  d0.tabIndex = 0;
  d0.setAttribute("role", "button");
  d0.setAttribute("aria-label", "Subir mi logo: tocá, arrastrá o presioná Enter");
  d0.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("file0").click(); } });
  onAuth(() => { if (state.paso === 3) pintarCuenta(); });
  ponerVista(viewer.sinVista3D ? "frente" : "3d");
  uiDorso();
  irPaso(1, false);
  montarReuso();
}
// ---- «Usar mi marca en otro producto»: texto del dorso y color principal, solo si se eligen
function marcaElegida() {
  const texto = state.dorso === "instagram" ? normalizarInstagram(state.dorsoIg) : state.dorso === "texto" ? state.dorsoTexto.trim().replace(/\s+/g, " ") : "";
  let color = "", nombreColor = "";
  if (state.prep) {
    const r = state.ams[(state.ranura[state.prep.sides[0].info.bg] || 1) - 1];
    color = r.color; nombreColor = r.nombre;
  }
  return { texto, color, nombreColor };
}
function pintarReuso() {
  const m = marcaElegida(), dest = $("reuso-destino").value;
  $("reuso-texto").disabled = !m.texto;
  if (!m.texto) $("reuso-texto").checked = false;
  $("reuso-texto-lbl").textContent = m.texto ? `Texto: «${m.texto}»` : "Texto (escribilo en el dorso: Instagram o Texto)";
  $("reuso-color-lbl").textContent = m.color ? `Color principal: ${m.nombreColor}` : "Color principal";
  const elegida = { texto: $("reuso-texto").checked ? m.texto : "", color: $("reuso-color").checked ? m.color : "", nombreColor: m.nombreColor };
  const { usa, no } = planDeMarca(dest, elegida);
  $("reuso-plan").textContent = (usa.length ? `Se usa: ${usa.join("; ")}. ` : "Nada de lo elegido se usa en ese producto. ") + `No se pasa: ${no.join("; ")}.`;
  $("reuso-ir").disabled = !usa.length;
  return elegida;
}
function montarReuso() {
  $("reuso-destino").innerHTML = Object.entries(DESTINOS).map(([k, d]) => `<option value="${k}">${esc(d.nombre)}</option>`).join("");
  for (const id of ["reuso-destino", "reuso-texto", "reuso-color"]) $(id).addEventListener("change", pintarReuso);
  $("reuso").addEventListener("toggle", () => { if ($("reuso").open) pintarReuso(); });
  $("reuso-ir").addEventListener("click", () => {
    const m = pintarReuso();
    guardarMarca(m);
    location.href = `${$("reuso-destino").value}.html?marca=1`;
  });
}

window.__logoEditor = { irPaso, ponerVista, deshacer, normalizarInstagram };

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
    cambio();
    clearTimeout(tSlider);
    tSlider = setTimeout(() => { tSlider = null; build(k === "diam"); }, 180);
  });
}
for (const id of ["holeOn", "escalonado", "holeTipo"]) $(id).addEventListener("change", () => { cambio(); build(); });
for (const b of document.querySelectorAll("[data-forma]")) {
  b.addEventListener("click", () => {
    if (state.forma === b.dataset.forma) return;
    cambio(); state.forma = b.dataset.forma; ui();
    // un dorso escrito se dibuja distinto en cada forma (disco o del tamaño de la pieza)
    if (state.dorso === "instagram" || state.dorso === "texto") analizar(); else build(true);
  });
}
$("auto").addEventListener("change", () => { cambio(); ui(); build(); });
for (const b of document.querySelectorAll("[data-modo]")) {
  b.addEventListener("click", () => { if (state.modo === b.dataset.modo) return; cambio(); state.modo = b.dataset.modo; ui(); build(); });
}
$("dl3mf").addEventListener("click", () => download("3mf"));
$("dlstl").addEventListener("click", () => download("stl"));
botonesPremium(state, [{ el: $("photo"), que: "El render (foto)", accion: () => takePhoto() }]);
// «Abrir una copia en el Taller 3D»: lo que se ve, con sus colores; el llavero no cambia
$("lg-taller").addEventListener("click", async () => {
  if (!state.summary?.valid || state.busy) return;
  const { enviarAlTaller } = await import("./taller-entrada.js");
  try { await enviarAlTaller({ herramienta: "logo", titulo: t("lg.taller_title"), viewer }); }
  catch (e) { setStatus(e.message, "err"); }
});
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

// ------------------------------------------------------------------ Logo en 4 colores
function pintar4() {
  for (const b of document.querySelectorAll("[data-estilo]")) b.setAttribute("aria-checked", String((b.dataset.estilo === "4") === state.estilo4));
  for (const b of document.querySelectorAll("[data-barra]")) b.setAttribute("aria-checked", String(b.dataset.barra === state.barra4));
  $("lg4").hidden = !state.estilo4;
  $("k").closest("label").hidden = state.estilo4;              // en 4 colores no se elige cuántos
  $("lg4-usuario-row").hidden = state.barra4 !== "rehacer";
  if (document.activeElement !== $("inp-usuario4")) $("inp-usuario4").value = state.usuario4;
  $("lg4-sw").innerHTML = COLORES4.map((c) => `<li><span class="lg-ams-c" style="background:${c.hex}"></span>${nombreDe(c.hex)}</li>`).join("");
  const i = state.info4;
  let msg = "";
  if (state.estilo4 && i) {
    if (i.barra === "rehacer") msg = i.texto?.texto ? (i.texto.cabe ? t("lg4.bar_done", { u: i.texto.texto }) : t("lg4.bar_small", { u: i.texto.texto })) : t("lg4.bar_need_user");
    else if (i.barra === "agregar") msg = i.texto?.texto ? t("lg4.bar_added", { u: i.texto.texto }) : t("lg4.bar_need_user");
    else if (state.barra4 === "sin" && i.barraHallada) msg = t("lg4.bar_removed");
    else if (state.barra4 === "imagen") msg = i.barraHallada ? t("lg4.bar_kept") : t("lg4.bar_none_found");
    else if (state.barra4 === "rehacer") msg = t("lg4.bar_need_user");
  }
  // alto real de las letras del usuario (mm): con menos de 3,5 mm se cierran sus huecos
  const sm = state.summary, txt = i?.texto;
  state.letra4 = 0;
  if (state.estilo4 && sm?.valid && txt?.alto && cache4?.img) {
    const mmLetra = txt.alto / cache4.img.data.height * sm.largo;
    state.letra4 = Math.round(mmLetra * 10) / 10;
    if (mmLetra < 3.5) msg += " " + t("lg4.text_mm", { mm: fmtNum(state.letra4, { maximumFractionDigits: 1 }) });
  }
  $("lg4-info").textContent = msg;
  $("lg4-info").classList.toggle("err", !!(state.estilo4 && state.letra4 && state.letra4 < 3.5));
  document.title = state.estilo4 ? t("lg4.title") : t("lg.seo_title");
  // el modo viaja en la URL (también al deshacer o recuperar el borrador)
  const u = new URL(location.href);
  if (state.estilo4 !== (u.searchParams.get("estilo") === "4")) {
    if (state.estilo4) u.searchParams.set("estilo", "4"); else u.searchParams.delete("estilo");
    history.replaceState(history.state, "", u.pathname + u.search + u.hash);
  }
}
// las 4 bobinas en el AMS (si no estaban): blanco, negro, rojo y amarillo
function ams4() {
  const faltan = COLORES4.filter((c) => !state.ams.some((r) => r.color.toUpperCase() === c.hex.toUpperCase()));
  if (!faltan.length) return;
  state.ams = COLORES4.map((c) => ({ color: c.hex, nombre: c.nombre }));
  guardarAms(state.ams);
  pintarAms();
  setStatus(t("lg4.ams_set"), "ok");
}
async function cambiar4(fn) {
  cambio();
  fn();
  pintar4();
  if (state.estilo4) ams4();
  if (state.imgs[0]) await analizar();
}
function elegir4(quiere) {
  if (quiere === state.estilo4) return;
  if (quiere) { $("simplif").hidden = true; state.previo = null; }   // en 4 colores ya se reduce sola
  cambiar4(() => {
    state.estilo4 = quiere; state.formaAuto = true;
    if (quiere) $("holeOn").checked = false;             // en 4 colores es un logo: de entrada sin argolla
  });
}
for (const b of document.querySelectorAll("[data-estilo]")) b.addEventListener("click", () => elegir4(b.dataset.estilo === "4"));
$("simplif-4").addEventListener("click", () => elegir4(true));
for (const b of document.querySelectorAll("[data-barra]")) b.addEventListener("click", () => {
  if (b.dataset.barra !== state.barra4) cambiar4(() => { state.barra4 = b.dataset.barra; });
});
let tUsuario4 = null;
$("inp-usuario4").addEventListener("input", (e) => {
  state.usuario4 = e.target.value;
  clearTimeout(tUsuario4);
  tUsuario4 = setTimeout(() => cambiar4(() => {}), 450);
});
// ---- ventana "Ajustar detección": se mueven los criterios y se ve el resultado al instante
const AJ4 = {               // control → [mín, máx, paso, cómo se muestra]
  fondo: [0.4, 2.5, 0.05, (v) => fmtNum(Math.round(v * 100)) + " %"],
  negro: [-0.08, 0.2, 0.01, (v) => (v > 0 ? "+" : "") + fmtNum(Math.round(v * 100))],
  gris: [0.15, 0.8, 0.01, (v) => fmtNum(Math.round(v * 100)) + " %"],
  tono: [12, 45, 1, (v) => fmtNum(v) + "°"],
  limpieza: [0, 6, 0.5, (v) => "×" + fmtNum(v, { maximumFractionDigits: 1 })],
  suave: [0, 4, 1, (v) => fmtNum(v)],
};
let aj4 = null, tAj4 = null, original4 = false, nAj4 = 0;
for (const [k, [mn, mx, paso]] of Object.entries(AJ4)) Object.assign($("aj4-" + k), { min: mn, max: mx, step: paso });
function pintarAj4() {
  for (const [k, [, , , txt]] of Object.entries(AJ4)) {
    $("aj4-" + k).value = aj4[k];
    $("o-aj4-" + k).textContent = txt(+aj4[k]);
  }
}
async function vistaAj4() {
  const im = state.imgs[0], cv = $("dlg4-cv");
  if (!im) return;
  const n = ++nAj4;
  const fuente = original4 ? aCanvas(im) : (await estilizar4(im, { barra: state.barra4, usuario: state.usuario4, ajustes: aj4 })).canvas;
  if (n !== nAj4) return;                         // ya hay otra vista más nueva
  const lado = 640, k = Math.min(lado / fuente.width, lado / fuente.height);
  cv.width = Math.round(fuente.width * k); cv.height = Math.round(fuente.height * k);
  const x = cv.getContext("2d");
  x.imageSmoothingEnabled = original4;
  x.clearRect(0, 0, cv.width, cv.height);
  x.drawImage(fuente, 0, 0, cv.width, cv.height);
  cv.dataset.listo = String(n);
}
$("btn-ajustar4").addEventListener("click", () => {
  if (!state.imgs[0]) return;
  aj4 = { ...state.ajustes4 };
  original4 = false;
  $("dlg4-orig").setAttribute("aria-pressed", "false");
  pintarAj4();
  $("dlg4").showModal();
  vistaAj4();
});
for (const k of Object.keys(AJ4)) $("aj4-" + k).addEventListener("input", (e) => {
  aj4[k] = +e.target.value;
  $("o-aj4-" + k).textContent = AJ4[k][3](aj4[k]);
  clearTimeout(tAj4);
  tAj4 = setTimeout(vistaAj4, 120);
});
$("dlg4-orig").addEventListener("click", () => {
  original4 = !original4;
  $("dlg4-orig").setAttribute("aria-pressed", String(original4));
  vistaAj4();
});
$("aj4-reset").addEventListener("click", () => { aj4 = { ...AJUSTES4 }; pintarAj4(); vistaAj4(); });
$("aj4-listo").addEventListener("click", () => {
  const nuevo = { ...aj4 };
  $("dlg4").close();
  if (JSON.stringify(nuevo) !== JSON.stringify(state.ajustes4)) cambiar4(() => { state.ajustes4 = nuevo; });
});
for (const b of $("dlg4").querySelectorAll("[data-close]")) b.addEventListener("click", () => $("dlg4").close());

pintar4();
if (state.estilo4) { ams4(); $("holeOn").checked = false; }
onLang(pintar4);

montarMakes("logo");                             // makes y comentarios, debajo del visor
montarEditor();
// al entrar ya hay un llavero armado con el ejemplo, para probar los controles enseguida; el logo
// propio lo reemplaza (si la persona subió uno antes de que termine, no se pisa). Si volvió de
// ingresar con un diseño a medio hacer, se recupera ese.
recuperarBorrador().then((hay) => {
  if (hay || state.imgs[0] || state.imgs[1]) return;
  cargarEjemplo().then(() => {
    state.ejemploInicial = true;
    if (state.summary) setStatus(t("lg.sample_note"));
    if (new URLSearchParams(location.search).has("ejemplo")) irPaso(2, false);
  });
});
