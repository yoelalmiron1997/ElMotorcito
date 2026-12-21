// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: texto en relieve con las mismas tipografías del sitio (py/fuentes/<id>.json, las
// que usan el mate, el topper y los llaveros). Arma la malla en el navegador, sin esperar al
// motor de Python: los contornos de cada letra se ubican con su avance y su kerning, igual que
// engine/mate_fuentes.py (contornos), y se extruyen.
import { earcut } from "./logo-motor.js";

export const FUENTES_TEXTO = [
  ["archivo_black", "Archivo Black"], ["ultra", "Ultra"], ["anton", "Anton"], ["fredoka", "Fredoka"],
  ["lilita_one", "Lilita One"], ["russo_one", "Russo One"], ["bungee", "Bungee"], ["luckiest_guy", "Luckiest Guy"],
  ["pacifico", "Pacifico"], ["lobster", "Lobster"],
];
export const MAX_TEXTO = 30;

const cache = new Map();
export function cargarFuente(id, base = "./py/fuentes/") {
  if (!/^[a-z0-9_]+$/.test(id)) return Promise.reject(new Error("Tipografía desconocida"));
  if (!cache.has(id)) {
    const p = fetch(base + id + ".json").then((r) => {
      if (!r.ok) throw new Error("No se pudo bajar la tipografía");
      return r.json();
    });
    p.catch(() => cache.delete(id));
    cache.set(id, p);
  }
  return cache.get(id);
}

const area = (c) => { let s = 0; for (let i = 0, n = c.length; i < n; i++) { const a = c[i], b = c[(i + 1) % n]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; };
function dentroDe(p, c) {
  let d = false;
  for (let i = 0, j = c.length - 1; i < c.length; j = i++) {
    const a = c[i], b = c[j];
    if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) d = !d;
  }
  return d;
}

/** Faltantes (caracteres que la tipografía no tiene) y el texto limpio. */
export function revisarTexto(texto, fuente) {
  const t = String(texto ?? "").split(/\s+/).filter(Boolean).join(" ");
  const falta = [...new Set([...t].filter((ch) => !fuente.glifos[ch]))];
  return { texto: t, falta, largo: [...t].length };
}

/** Contornos del texto (mm): alto = alto de las mayúsculas. */
export function contornosTexto(texto, fuente, alto) {
  const g = fuente.glifos, kern = fuente.kern || {}, k = alto / (fuente.cap || 700);
  const polis = [];
  let x = 0, prev = null;
  for (const ch of texto) {
    if (prev !== null) x += kern[prev + ch] || 0;
    const gl = g[ch];
    if (!gl) { prev = ch; continue; }
    for (const c of gl.c) {
      const pts = [];
      for (let i = 0; i < c.length; i += 2) pts.push([(x + c[i]) * k, c[i + 1] * k]);
      if (pts.length >= 3 && Math.abs(area(pts)) > 1e-6) polis.push(pts);
    }
    x += gl.a;
    prev = ch;
  }
  return polis;
}

// anillos sueltos → polígonos con agujeros (por inclusión: profundidad par = contorno)
function agrupar(polis) {
  const orden = polis.map((p) => ({ p, a: Math.abs(area(p)) })).sort((a, b) => b.a - a.a);
  const nodos = [];
  for (const o of orden) {
    let padre = null;
    for (let i = nodos.length - 1; i >= 0; i--) if (dentroDe(o.p[0], nodos[i].p)) { padre = nodos[i]; break; }
    const prof = padre ? padre.prof + 1 : 0;
    nodos.push({ p: o.p, prof, padre, hijos: [] });
    if (padre) padre.hijos.push(nodos[nodos.length - 1]);
  }
  const out = [];
  for (const n of nodos) {
    if (n.prof % 2) continue;
    const outer = area(n.p) < 0 ? [...n.p].reverse() : n.p;
    const holes = n.hijos.filter((h) => h.prof === n.prof + 1).map((h) => (area(h.p) > 0 ? [...h.p].reverse() : h.p));
    out.push({ outer, holes });
  }
  return out;
}

/** Malla del texto, apoyada en z=0 y centrada en x, y. */
export function mallaTexto(texto, fuente, { alto = 12, grosor = 4 } = {}) {
  const polis = contornosTexto(texto, fuente, alto);
  if (!polis.length) return null;
  const v = [], t = [];
  for (const P of agrupar(polis)) {
    const rings = [P.outer, ...P.holes], flat = [], holeIdx = [];
    for (const r of rings) { if (r !== P.outer) holeIdx.push(flat.length / 2); for (const p of r) flat.push(p[0], p[1]); }
    const tris = earcut(flat, holeIdx, 2);
    const n = flat.length / 2, base = v.length / 3;
    for (let i = 0; i < n; i++) v.push(flat[i * 2], flat[i * 2 + 1], 0);
    for (let i = 0; i < n; i++) v.push(flat[i * 2], flat[i * 2 + 1], grosor);
    for (let i = 0; i < tris.length; i += 3) {
      let a = tris[i], b = tris[i + 1], c = tris[i + 2];
      const cr = (flat[b * 2] - flat[a * 2]) * (flat[c * 2 + 1] - flat[a * 2 + 1]) - (flat[b * 2 + 1] - flat[a * 2 + 1]) * (flat[c * 2] - flat[a * 2]);
      if (cr < 0) { const s = b; b = c; c = s; }
      t.push(base + n + a, base + n + b, base + n + c, base + a, base + c, base + b);
    }
    let off = 0;
    for (const r of rings) {
      const m = r.length;
      for (let i = 0; i < m; i++) {
        const a = off + i, b = off + (i + 1) % m;
        t.push(base + a, base + b, base + n + b, base + a, base + n + b, base + n + a);
      }
      off += m;
    }
  }
  // centrado en x, y
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (let i = 0; i < v.length; i += 3) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); }
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  for (let i = 0; i < v.length; i += 3) { v[i] -= cx; v[i + 1] -= cy; }
  return { v: Float32Array.from(v), t: Uint32Array.from(t) };
}
