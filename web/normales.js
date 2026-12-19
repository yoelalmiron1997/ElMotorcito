// -*- coding: utf-8 -*-
// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Normales con pliegue: las paredes curvas de una pieza extruida se ven lisas y los bordes
// (la tapa contra la pared) quedan filosos. Sin esto, las normales promediadas entre la tapa
// y la pared dejan triángulos oscuros en los costados de las letras.
import * as THREE from "three";

export function normalesConPliegue(geo, grados = 35) {
  const g = geo.index ? geo.toNonIndexed() : geo.clone();
  const p = g.attributes.position.array;
  const nf = p.length / 9;
  const fn = new Float32Array(nf * 3);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let f = 0; f < nf; f++) {
    a.fromArray(p, f * 9); b.fromArray(p, f * 9 + 3); c.fromArray(p, f * 9 + 6);
    b.sub(a); c.sub(a); b.cross(c);
    const l = b.length() || 1;
    fn[f * 3] = b.x / l; fn[f * 3 + 1] = b.y / l; fn[f * 3 + 2] = b.z / l;
  }
  // los vértices que comparten posición (redondeada) comparten normal si sus caras no se pliegan
  const k = (i) => `${Math.round(p[i] * 1e3)},${Math.round(p[i + 1] * 1e3)},${Math.round(p[i + 2] * 1e3)}`;
  const grupos = new Map();
  for (let v = 0; v < nf * 3; v++) {
    const key = k(v * 3);
    let L = grupos.get(key);
    if (!L) grupos.set(key, (L = []));
    L.push(v);
  }
  const lim = Math.cos(THREE.MathUtils.degToRad(grados));
  const n = new Float32Array(p.length);
  for (const L of grupos.values()) {
    for (const v of L) {
      const f = (v / 3) | 0;
      let x = 0, y = 0, z = 0;
      for (const w of L) {
        const h = (w / 3) | 0;
        const d = fn[f * 3] * fn[h * 3] + fn[f * 3 + 1] * fn[h * 3 + 1] + fn[f * 3 + 2] * fn[h * 3 + 2];
        if (d >= lim) { x += fn[h * 3]; y += fn[h * 3 + 1]; z += fn[h * 3 + 2]; }
      }
      const l = Math.hypot(x, y, z) || 1;
      n[v * 3] = x / l; n[v * 3 + 1] = y / l; n[v * 3 + 2] = z / l;
    }
  }
  g.setAttribute("normal", new THREE.BufferAttribute(n, 3));
  return g;
}
