// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
import * as THREE from "three";
import { Viewer } from "./viewer.js";
import * as R from "./rodillo-motor.js";
import { threeMF, stl, zip } from "./logo-motor.js";
import { montarShell } from "./shell.js";

const $ = id => document.getElementById(id);
const state = { ready: false, busy: false, builds: 0, result: null, mask: null, errors: [] };
window.__rodillo = state;

montarShell({ paginaActiva: "rodillo", ctaHref: "rodillo.html", ctaTexto: "Nuevo sello" });
const viewer = new Viewer($("viewer"));
viewer.viewDist = 1.25;
viewer.viewDir = new THREE.Vector3(-0.42, 0.48, 1);
viewer.mats.RODILLO = new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.72, metalness: 0, side: THREE.DoubleSide });
viewer.mats.MANGO = new THREE.MeshStandardMaterial({ color: 0xe8e3d8, roughness: 0.68, metalness: 0, side: THREE.DoubleSide });

const canvas = $("preview"), cx = canvas.getContext("2d", { willReadFrequently: true });
let timer = null, source;
viewer.mats.RODILLO.flatShading = viewer.mats.MANGO.flatShading = true;

// Seguir los segmentos de contacto de la malla, incluidos los huecos de las letras.
function printPreview({parts,summary}) {
  const {width,arc,repeats} = summary;
  const edges = new Map(parts[0].mesh.outline);
  const commands = [];
  while (edges.size) {
    const start = edges.keys().next().value;
    let point = start;
    do {
      commands.push(point === start ? "M" : "L", (width/2+point.x).toFixed(3), (arc/2+point.y).toFixed(3));
      const next = edges.get(point);
      edges.delete(point);
      point = next;
    } while (point !== start);
    commands.push("Z");
  }
  $("print").setAttribute("viewBox", `0 0 ${width} ${arc*repeats}`);
  $("ink").setAttribute("d",commands.join(" "));
  showPaper(!$("paper").hidden);
}

function showPaper(on) {
  $("paper").hidden = !on;
  $("solid").setAttribute("aria-pressed",String(!on));
  $("stamp").setAttribute("aria-pressed",String(on));
  const s = state.summary;
  $("caption").textContent = on && s
    ? `Una vuelta · ${s.width} × ${(s.arc*s.repeats).toFixed(1).replace(".",",")} mm`
    : "Relieve en espejo · Se lee al estampar";
}
$("solid").onclick = () => showPaper(false);
$("stamp").onclick = () => showPaper(true);
viewer.alternativa2D = () => showPaper(true);

function status(text, kind = "") { const el = document.querySelector("[data-testid=estado]"); el.textContent = text; el.className = "status " + kind; }
function busy(on) { state.busy = on; $("busy").hidden = !on; for (const id of ["download-3mf","download-stl","download-handle"]) $(id).disabled = on || !state.result; }
function drawExample() {
  canvas.width = canvas.height = 1024;
  cx.save();
  cx.scale(canvas.width/320,canvas.height/320);
  const css = getComputedStyle(document.documentElement);
  cx.fillStyle = css.getPropertyValue("--color-panel").trim(); cx.fillRect(0, 0, canvas.width, canvas.height);
  cx.strokeStyle = css.getPropertyValue("--color-text").trim(); cx.fillStyle = cx.strokeStyle; cx.lineWidth = 13;
  cx.beginPath(); cx.arc(160, 160, 96, 0, Math.PI * 2); cx.stroke();
  cx.font = "900 68px sans-serif"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText("EM", 160, 162);
  cx.restore();
  state.mask = null;
  source = cx.getImageData(0,0,canvas.width,canvas.height);
  build(true);
}
function options() { return { width: +$("width").value, diameter: +$("diameter").value, bore: 8.4, relief: +$("relief").value, repeats: +$("repeats").value, logoPercent: +$("logo-size").value, handle: $("handle").checked }; }
function updateSize() {
  if (!state.mask) return;
  const {percent,maxPercent} = R.layout(state.mask,options());
  $("logo-size").max = maxPercent;
  $("logo-size").value = percent;
  $("logo-size-out").textContent = percent + " %";
  $("size-hint").textContent = "Máximo sin recortar ni superponer las marcas: " + maxPercent + " %.";
}
function updateOutputs() { updateSize(); $("width-out").textContent = $("width").value + " mm"; $("repeats-out").textContent = $("repeats").value; $("relief-out").textContent = (+$("relief").value).toFixed(1).replace(".", ",") + " mm"; }
function schedule() { busy(true); clearTimeout(timer); timer = setTimeout(() => build(false), 80); }

async function build(refit) {
  busy(true); await new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)));
  try {
    const im = source;
    if (!state.mask) state.mask = R.maskFromImage(im.data, im.width, im.height, $("invert").checked);
    if (!state.mask.data.some(Boolean)) throw new Error("No encontramos un dibujo separado del fondo.");
    updateSize();
    state.result = R.build(state.mask, options()); state.summary = state.result.summary;
    $("download-3mf").textContent = state.result.parts.length===2 ? "Descargar conjunto 3MF" : "Descargar rodillo 3MF";
    printPreview(state.result);
    viewer.showModel(state.result.parts.map(p => ({ name: p.role === "roller" ? "RODILLO" : "MANGO", positions: p.mesh.v, indices: p.mesh.t })), null, refit);
    const outline = state.result.parts[0].mesh.outline;
    const box = outline.reduce(([l,r,b,t],[p]) => [Math.min(l,p.x), Math.max(r,p.x),
      Math.min(b,p.y),Math.max(t,p.y)], [Infinity,-Infinity,Infinity,-Infinity]);
    const mm = n => n.toFixed(1).replace(".", ",");
    const s = state.result.summary, grams = state.result.parts.reduce((n,p) => n + R.volume(p.mesh), 0) / 1000 * 1.24;
    $("summary").innerHTML = `<div><dt>Rodillo</dt><dd>Ø ${s.diameter} × ${s.width} mm</dd></div><div><dt>Marca estampada</dt><dd>${mm(box[1]-box[0])} × ${mm(box[3]-box[2] - (s.repeats-1)*s.arc)} mm</dd></div><div><dt>Interfaz</dt><dd>Alojamiento Ø ${s.bore.toFixed(1).replace(".", ",")} mm</dd></div><div><dt>Diseño</dt><dd>${s.repeats} ${s.repeats === 1 ? "repetición" : "repeticiones"} · ${s.relief.toFixed(1).replace(".", ",")} mm</dd></div><div><dt>PLA al 100 %</dt><dd>${grams.toFixed(1).replace(".", ",")} g PLA</dd></div>`;
    state.builds++; status("Rodillo listo. Revisá el relieve en la vista 3D.", "ok");
  } catch (e) { state.errors.push(String(e)); state.result = null; state.summary = null; viewer.model.clear(); $("ink").removeAttribute("d"); $("summary").replaceChildren(); status(e.message, "err"); }
  finally { busy(false); }
}

async function loadFile(file) {
  if (!file || !file.type.startsWith("image/")) return;
  const url = URL.createObjectURL(file), img = new Image();
  try {
    await new Promise((resolve, reject) => { img.onload = resolve; img.onerror = reject; img.src = url; });
    const k = 1024 / Math.max(img.naturalWidth,img.naturalHeight);
    canvas.width = Math.max(2,Math.round(img.naturalWidth*k));
    canvas.height = Math.max(2,Math.round(img.naturalHeight*k));
    cx.imageSmoothingQuality = "high";
    cx.drawImage(img,0,0,canvas.width,canvas.height);
    state.mask = null;
    source = cx.getImageData(0,0,canvas.width,canvas.height);
    await build(true);
  } catch { status("No pudimos leer esa imagen. Probá con PNG, JPG, WEBP o SVG.", "err"); }
  finally { URL.revokeObjectURL(url); $("file").value = ""; }
}
function save(name, data, type) { const a=document.createElement("a"), u=URL.createObjectURL(data instanceof Blob ? data : new Blob([data],{type})); a.href=u; a.download=name; a.click(); setTimeout(()=>URL.revokeObjectURL(u),1000); }
async function download3mf() {
  const {diameter,width}=state.summary;
  const files=threeMF(R.printParts(state.result),0,"Sello de rodillo El Motorcito","Sello de rodillo");
  save(`sello_rodillo_D${diameter}_L${width}mm.3mf`,await zip(files),"model/3mf");
}
function downloadStl() {
  const {diameter,width}=state.summary;
  save(`rodillo_logo_D${diameter}_L${width}mm.stl`,stl(R.printParts(state.result)[0].mesh),"model/stl");
}
function downloadHandle() {
  save(`mango_encastrable_L${state.summary.width}mm.stl`,stl(R.handle(state.summary.width)),"model/stl");
}

$("file").addEventListener("change", e => loadFile(e.target.files[0]));
$("example").addEventListener("click", drawExample);
$("reset-size").onclick = () => { $("logo-size").value = 100; updateOutputs(); schedule(); };
$("invert").addEventListener("input", () => { state.mask = null; });
for (const id of ["logo-size","diameter","width","repeats","relief","handle","invert"]) $(id).addEventListener("input", () => { updateOutputs(); schedule(); });
$("download-3mf").addEventListener("click", download3mf); $("download-stl").addEventListener("click", downloadStl); $("download-handle").addEventListener("click", downloadHandle);
updateOutputs(); state.ready = true; drawExample();
