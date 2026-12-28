// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: leer archivos del equipo. STL (binario o de texto) y 3MF (el paquete ZIP con
// 3D/*.model, con sus objetos, componentes, colores y unidades). Todo en el navegador: el
// archivo no sale del equipo. Devuelve qué se pudo leer antes de agregar nada a la mesa.
import { soldar, caja, aplicar, componer, IDENTIDAD } from "./taller-geo.js";

export const MAX_BYTES = 60 * 1024 * 1024;
export const ADMITIDOS = [".stl", ".3mf"];

export class ErrorArchivo extends Error {
  constructor(msg) { super(msg); this.archivo = true; }
}

export async function leerArchivo(file) {
  const nombre = file.name || "archivo";
  const ext = (nombre.match(/\.[^.]+$/) || [""])[0].toLowerCase();
  if (!ADMITIDOS.includes(ext)) throw new ErrorArchivo(`«${nombre}» no es STL ni 3MF. El taller abre archivos .stl y .3mf.`);
  if (file.size > MAX_BYTES) throw new ErrorArchivo(`«${nombre}» pesa ${(file.size / 1048576).toFixed(0)} MB: el taller abre hasta ${MAX_BYTES / 1048576} MB.`);
  const buf = await file.arrayBuffer();
  const info = ext === ".stl" ? leerSTL(buf, nombre) : await leer3MF(buf, nombre);
  info.bytes = file.size;
  return info;
}

// ------------------------------------------------------------------ STL
export function leerSTL(buf, nombre = "pieza.stl") {
  const u8 = new Uint8Array(buf);
  if (u8.length < 15) throw new ErrorArchivo(`«${nombre}» está vacío o cortado.`);
  const dv = new DataView(buf);
  const esBinario = u8.length >= 84 && 84 + dv.getUint32(80, true) * 50 === u8.length;
  let sopa;
  if (esBinario) {
    const n = dv.getUint32(80, true);
    sopa = new Float32Array(n * 9);
    for (let i = 0; i < n; i++) {
      const o = 84 + i * 50 + 12;
      for (let k = 0; k < 9; k++) sopa[i * 9 + k] = dv.getFloat32(o + k * 4, true);
    }
  } else {
    const txt = new TextDecoder().decode(u8);
    if (!/^\s*solid/i.test(txt) || !/facet/i.test(txt)) throw new ErrorArchivo(`«${nombre}» no se pudo leer: no es un STL válido (puede estar dañado).`);
    const nums = [];
    const re = /vertex\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)/g;
    let m;
    while ((m = re.exec(txt))) nums.push(+m[1], +m[2], +m[3]);
    if (nums.length % 9) throw new ErrorArchivo(`«${nombre}» está cortado: un triángulo quedó incompleto.`);
    sopa = Float32Array.from(nums);
  }
  if (!sopa.length) throw new ErrorArchivo(`«${nombre}» no tiene triángulos.`);
  for (let i = 0; i < sopa.length; i++) if (!Number.isFinite(sopa[i])) throw new ErrorArchivo(`«${nombre}» tiene coordenadas inválidas: puede estar dañado.`);
  const malla = soldar(sopa, 1e-5);
  return resumen({ tipo: "STL", nombre, objetos: [{ nombre: nombre.replace(/\.[^.]+$/, ""), malla, color: null }],
    unidades: null, notas: ["Un STL no trae unidades ni colores: confirmá en qué unidad está.", "Es una malla: se puede mover, girar, escalar, perforar y sumarle texto, pero sus letras (si tiene) no se editan como texto."] });
}

// ------------------------------------------------------------------ 3MF
async function inflar(datos) {
  if (typeof DecompressionStream === "undefined") throw new ErrorArchivo("Este navegador no puede abrir 3MF comprimidos. Probá con STL o con otro navegador.");
  const s = new Blob([datos]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

export async function leerZip(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(buf);
  let fin = -1;
  for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { fin = i; break; }
  if (fin < 0) throw new ErrorArchivo("no es un ZIP");
  const n = dv.getUint16(fin + 10, true);
  let p = dv.getUint32(fin + 16, true);
  const archivos = new Map(), td = new TextDecoder();
  for (let k = 0; k < n; k++) {
    if (dv.getUint32(p, true) !== 0x02014b50) throw new ErrorArchivo("índice del ZIP dañado");
    const metodo = dv.getUint16(p + 10, true), comp = dv.getUint32(p + 20, true);
    const ln = dv.getUint16(p + 28, true), le = dv.getUint16(p + 30, true), lc = dv.getUint16(p + 32, true), off = dv.getUint32(p + 42, true);
    const nombre = td.decode(u8.subarray(p + 46, p + 46 + ln));
    const ini = off + 30 + dv.getUint16(off + 26, true) + dv.getUint16(off + 28, true);
    archivos.set(nombre.replace(/^\//, ""), { metodo, datos: u8.subarray(ini, ini + comp) });
    p += 46 + ln + le + lc;
  }
  return {
    nombres: [...archivos.keys()],
    async texto(nombre) {
      const a = archivos.get(nombre.replace(/^\//, ""));
      if (!a) return null;
      const raw = a.metodo === 0 ? a.datos : a.metodo === 8 ? await inflar(a.datos) : null;
      if (!raw) throw new ErrorArchivo("compresión no admitida");
      return td.decode(raw);
    },
  };
}

const UNIDADES = { micron: 0.001, millimeter: 1, centimeter: 10, inch: 25.4, foot: 304.8, meter: 1000 };
const matrizDe = (s) => {
  if (!s) return IDENTIDAD;
  const a = s.trim().split(/\s+/).map(Number);
  if (a.length !== 12 || a.some((x) => !Number.isFinite(x))) return IDENTIDAD;
  // 3MF: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (filas; la traslación al final)
  return [a[0], a[3], a[6], a[9], a[1], a[4], a[7], a[10], a[2], a[5], a[8], a[11]];
};
const hex = (c) => { const m = /^#?([0-9a-f]{6})/i.exec(c || ""); return m ? "#" + m[1].toLowerCase() : null; };

export async function leer3MF(buf, nombre = "pieza.3mf") {
  let z;
  try { z = await leerZip(buf); } catch (e) { throw new ErrorArchivo(`«${nombre}» no se pudo abrir: no es un 3MF válido (puede estar dañado).`); }
  const modelos = z.nombres.filter((n) => /^3D\/.*\.model$/i.test(n));
  if (!modelos.length) throw new ErrorArchivo(`«${nombre}» no tiene ningún modelo 3D adentro.`);
  const dp = new DOMParser();
  const docs = new Map();
  let unidad = "millimeter";
  for (const ruta of modelos) {
    const xml = await z.texto(ruta);
    const doc = dp.parseFromString(xml, "application/xml");
    if (doc.getElementsByTagName("parsererror").length) throw new ErrorArchivo(`«${nombre}» tiene un modelo dañado (${ruta}).`);
    docs.set("/" + ruta, doc);
    if (/^3D\/3dmodel\.model$/i.test(ruta)) unidad = doc.documentElement.getAttribute("unit") || "millimeter";
  }
  const escala = UNIDADES[unidad] ?? 1;
  // colores del laminador (Bambu: un extrusor por objeto o parte) y materiales base del 3MF
  let colores = [];
  const cfg = z.nombres.find((n) => /Metadata\/project_settings\.config$/i.test(n));
  if (cfg) { try { colores = (JSON.parse(await z.texto(cfg)).filament_colour || []).map(hex); } catch { /* sin colores */ } }
  const extrusores = new Map();                    // "objeto/parte" -> extrusor
  const ms = z.nombres.find((n) => /Metadata\/model_settings\.config$/i.test(n));
  if (ms) {
    const doc = dp.parseFromString(await z.texto(ms), "application/xml");
    for (const o of doc.getElementsByTagName("object")) {
      const ext = [...o.children].find((c) => c.tagName === "metadata" && c.getAttribute("key") === "extruder");
      if (ext) extrusores.set(o.getAttribute("id"), +ext.getAttribute("value"));
      for (const p of o.getElementsByTagName("part")) {
        const e2 = [...p.children].find((c) => c.tagName === "metadata" && c.getAttribute("key") === "extruder");
        if (e2) extrusores.set(o.getAttribute("id") + "/" + p.getAttribute("id"), +e2.getAttribute("value"));
      }
    }
  }
  const principal = docs.get("/3D/3dmodel.model") || [...docs.values()][0];
  const rutaPrincipal = [...docs.entries()].find(([, d]) => d === principal)[0];
  const buscar = (ruta, id) => {
    const doc = docs.get(ruta);
    if (!doc) return null;
    for (const o of doc.getElementsByTagName("object")) if (o.getAttribute("id") === String(id)) return { o, doc };
    return null;
  };
  const basecolor = (doc, pid, pindex) => {
    if (!pid) return null;
    for (const bm of doc.getElementsByTagName("basematerials")) {
      if (bm.getAttribute("id") !== pid) continue;
      const b = bm.getElementsByTagName("base")[+pindex || 0];
      return b ? hex(b.getAttribute("displaycolor")) : null;
    }
    for (const cg of doc.getElementsByTagName("m:colorgroup")) {
      if (cg.getAttribute("id") !== pid) continue;
      const c = cg.getElementsByTagName("m:color")[+pindex || 0];
      return c ? hex(c.getAttribute("color")) : null;
    }
    return null;
  };
  // cada objeto del build → una o varias mallas (las partes de un objeto con componentes)
  const salida = [];
  const notas = [];
  const juntar = (ruta, id, M, raiz, parte, depth = 0) => {
    if (depth > 8) return;
    const f = buscar(ruta, id);
    if (!f) { notas.push(`Falta el objeto ${id} del archivo: se saltea.`); return; }
    const mesh = [...f.o.children].find((c) => c.localName === "mesh");
    if (mesh) {
      const vs = mesh.getElementsByTagName("vertex"), ts = mesh.getElementsByTagName("triangle");
      const v = new Float32Array(vs.length * 3);
      for (let i = 0; i < vs.length; i++) {
        v[i * 3] = +vs[i].getAttribute("x") * escala; v[i * 3 + 1] = +vs[i].getAttribute("y") * escala; v[i * 3 + 2] = +vs[i].getAttribute("z") * escala;
      }
      const t = new Uint32Array(ts.length * 3);
      for (let i = 0; i < ts.length; i++) {
        t[i * 3] = +ts[i].getAttribute("v1"); t[i * 3 + 1] = +ts[i].getAttribute("v2"); t[i * 3 + 2] = +ts[i].getAttribute("v3");
        if (t[i * 3] >= vs.length || t[i * 3 + 1] >= vs.length || t[i * 3 + 2] >= vs.length) throw new ErrorArchivo(`«${nombre}» tiene triángulos rotos (índices fuera de rango).`);
      }
      const Mm = M.slice(); Mm[3] *= 1; // la traslación ya viene en la unidad del archivo
      const malla = aplicar({ v, t }, [Mm[0], Mm[1], Mm[2], Mm[3] * escala, Mm[4], Mm[5], Mm[6], Mm[7] * escala, Mm[8], Mm[9], Mm[10], Mm[11] * escala]);
      const ext = extrusores.get(raiz + "/" + (parte ?? id)) ?? extrusores.get(String(raiz));
      const color = (ext && colores[ext - 1]) || basecolor(f.doc, f.o.getAttribute("pid"), f.o.getAttribute("pindex")) || null;
      salida.push({ nombre: f.o.getAttribute("name") || `Objeto ${raiz}${parte ? "·" + parte : ""}`, malla, color, raiz });
      return;
    }
    for (const c of f.o.getElementsByTagName("component")) {
      const ruta2 = c.getAttribute("p:path") || c.getAttributeNS("http://schemas.microsoft.com/3dmanufacturing/production/2015/06", "path") || ruta;
      juntar(ruta2.startsWith("/") ? ruta2 : "/" + ruta2, c.getAttribute("objectid"), componer(M, matrizDe(c.getAttribute("transform"))), raiz, c.getAttribute("objectid"), depth + 1);
    }
  };
  const items = principal.getElementsByTagName("item");
  if (!items.length) throw new ErrorArchivo(`«${nombre}» no tiene piezas en la placa.`);
  for (const it of items) juntar(rutaPrincipal, it.getAttribute("objectid"), matrizDe(it.getAttribute("transform")), it.getAttribute("objectid"), null);
  if (!salida.length) throw new ErrorArchivo(`«${nombre}» no tiene mallas que se puedan leer.`);
  // el 3MF viene en su lugar de la placa: se centra, pero se conservan las posiciones relativas
  if (colores.some(Boolean)) notas.push(`Se leyeron ${colores.filter(Boolean).length} colores del laminador.`);
  else notas.push("El archivo no trae colores: se usan los del taller.");
  if (unidad !== "millimeter") notas.push(`El archivo está en ${unidad}: se pasó a milímetros.`);
  notas.push("Se importan las mallas, sus posiciones y colores; no los parámetros del programa que lo hizo (soportes, alturas de capa, etc.).");
  return resumen({ tipo: "3MF", nombre, objetos: salida.map((o) => ({ nombre: o.nombre, malla: soldar(o.malla.v.length ? desindexar(o.malla) : o.malla.v, 1e-5), color: o.color })), unidades: "mm", notas });
}

function desindexar(m) {
  const o = new Float32Array(m.t.length * 3);
  for (let i = 0; i < m.t.length; i++) { const j = m.t[i] * 3; o[i * 3] = m.v[j]; o[i * 3 + 1] = m.v[j + 1]; o[i * 3 + 2] = m.v[j + 2]; }
  return o;
}

function resumen(info) {
  const todas = info.objetos.map((o) => o.malla);
  const cajas = todas.map((m) => caja(m));
  const min = [0, 1, 2].map((k) => Math.min(...cajas.map((b) => b.min[k]))), max = [0, 1, 2].map((k) => Math.max(...cajas.map((b) => b.max[k])));
  info.tam = max.map((x, k) => x - min[k]);
  info.triangulos = todas.reduce((s, m) => s + m.t.length / 3, 0);
  info.piezas = info.objetos.length;
  // si el tamaño es raro para milímetros, se sugiere otra unidad (pulgadas o metros)
  const mayor = Math.max(...info.tam);
  info.sugerida = info.unidades ? info.unidades : mayor < 3 ? (mayor * 25.4 <= 400 ? "in" : "m") : mayor > 2000 ? "um" : "mm";
  return info;
}

export const FACTORES = { mm: 1, cm: 10, in: 25.4, m: 1000, um: 0.001 };
