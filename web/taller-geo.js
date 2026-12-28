// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: geometría pura, en milímetros y con Z hacia arriba (como los motores).
// Una malla es { v: Float32Array (x,y,z…), t: Uint32Array (a,b,c…) }. Nada de acá toca la
// pantalla: lo usan la mesa, la exportación y los tests.
//
//   matriz(pos, rot, esc)     posición (mm), giro (grados, X→Y→Z) y escala → afín 3×4
//   aplicar(malla, M)         malla transformada (si la escala espeja, da vuelta las caras)
//   caja(malla, M?)           { min, max, tam }
//   volumen(malla)            mm³ (malla cerrada)
//   liviana(malla, tris)      copia con menos triángulos para la vista, con las mismas medidas
//   cortar(A, C)              A menos el cortador convexo C (Hueco), con avisos
//   formas: cubo, cilindro, cono, esfera, tubo, estrella

// ------------------------------------------------------------------ transformaciones
const RAD = Math.PI / 180;

export function matriz(pos = [0, 0, 0], rot = [0, 0, 0], esc = [1, 1, 1]) {
  const [ax, ay, az] = rot.map((g) => g * RAD);
  const cx = Math.cos(ax), sx = Math.sin(ax), cy = Math.cos(ay), sy = Math.sin(ay), cz = Math.cos(az), sz = Math.sin(az);
  // R = Rz · Ry · Rx (igual que el orden "XYZ" de three.js)
  const r = [
    cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx,
    sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx,
    -sy, cy * sx, cy * cx,
  ];
  const [ex, ey, ez] = esc;
  return [r[0] * ex, r[1] * ey, r[2] * ez, pos[0],
    r[3] * ex, r[4] * ey, r[5] * ez, pos[1],
    r[6] * ex, r[7] * ey, r[8] * ez, pos[2]];
}

export const IDENTIDAD = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];

export function componer(A, B) {               // A · B (afines 3×4)
  const o = new Array(12);
  for (let i = 0; i < 3; i++) {
    for (let j = 0; j < 4; j++) {
      let s = 0;
      for (let k = 0; k < 3; k++) s += A[i * 4 + k] * B[k * 4 + j];
      if (j === 3) s += A[i * 4 + 3];
      o[i * 4 + j] = s;
    }
  }
  return o;
}

export function invertir(M) {
  const [a, b, c, tx, d, e, f, ty, g, h, i, tz] = M;
  const A = e * i - f * h, B = -(d * i - f * g), C = d * h - e * g;
  const det = a * A + b * B + c * C;
  if (Math.abs(det) < 1e-12) throw new Error("matriz sin inversa");
  const r = [A, -(b * i - c * h), b * f - c * e, B, a * i - c * g, -(a * f - c * d), C, -(a * h - b * g), a * e - b * d].map((x) => x / det);
  return [r[0], r[1], r[2], -(r[0] * tx + r[1] * ty + r[2] * tz),
    r[3], r[4], r[5], -(r[3] * tx + r[4] * ty + r[5] * tz),
    r[6], r[7], r[8], -(r[6] * tx + r[7] * ty + r[8] * tz)];
}

const det3 = (M) => M[0] * (M[5] * M[10] - M[6] * M[9]) - M[1] * (M[4] * M[10] - M[6] * M[8]) + M[2] * (M[4] * M[9] - M[5] * M[8]);

export function punto(M, x, y, z) {
  return [M[0] * x + M[1] * y + M[2] * z + M[3], M[4] * x + M[5] * y + M[6] * z + M[7], M[8] * x + M[9] * y + M[10] * z + M[11]];
}

export function aplicar(m, M) {
  const v = m.v, n = v.length, o = new Float32Array(n);
  for (let i = 0; i < n; i += 3) {
    const x = v[i], y = v[i + 1], z = v[i + 2];
    o[i] = M[0] * x + M[1] * y + M[2] * z + M[3];
    o[i + 1] = M[4] * x + M[5] * y + M[6] * z + M[7];
    o[i + 2] = M[8] * x + M[9] * y + M[10] * z + M[11];
  }
  let t = m.t;
  if (det3(M) < 0) {                          // espejada: las caras se dan vuelta
    t = new Uint32Array(m.t.length);
    for (let i = 0; i < t.length; i += 3) { t[i] = m.t[i]; t[i + 1] = m.t[i + 2]; t[i + 2] = m.t[i + 1]; }
  }
  return { v: o, t: t instanceof Uint32Array ? t : Uint32Array.from(t) };
}

export function caja(m, M = null) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity], v = m.v;
  for (let i = 0; i < v.length; i += 3) {
    const p = M ? punto(M, v[i], v[i + 1], v[i + 2]) : [v[i], v[i + 1], v[i + 2]];
    for (let k = 0; k < 3; k++) { if (p[k] < min[k]) min[k] = p[k]; if (p[k] > max[k]) max[k] = p[k]; }
  }
  if (min[0] === Infinity) return { min: [0, 0, 0], max: [0, 0, 0], tam: [0, 0, 0] };
  return { min, max, tam: [max[0] - min[0], max[1] - min[1], max[2] - min[2]] };
}

export function volumen(m) {
  const v = m.v, t = m.t;
  let s = 0;
  for (let i = 0; i < t.length; i += 3) {
    const a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
    s += v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) - v[a + 1] * (v[b] * v[c + 2] - v[b + 2] * v[c]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c]);
  }
  return s / 6;
}

export function fusionar(mallas) {
  let nv = 0, nt = 0;
  for (const m of mallas) { nv += m.v.length; nt += m.t.length; }
  const v = new Float32Array(nv), t = new Uint32Array(nt);
  let ov = 0, ot = 0;
  for (const m of mallas) {
    v.set(m.v, ov);
    const b = ov / 3;
    for (let i = 0; i < m.t.length; i++) t[ot + i] = m.t[i] + b;
    ov += m.v.length; ot += m.t.length;
  }
  return { v, t };
}

// suelda vértices repetidos (sopa de triángulos → malla indexada); saca triángulos sin área
export function soldar(v, tol = 1e-4) {
  const mapa = new Map(), out = [], idx = [];
  const q = (x) => Math.round(x / tol);
  for (let i = 0; i < v.length; i += 3) {
    const k = q(v[i]) + "," + q(v[i + 1]) + "," + q(v[i + 2]);
    let j = mapa.get(k);
    if (j === undefined) { j = out.length / 3; mapa.set(k, j); out.push(v[i], v[i + 1], v[i + 2]); }
    idx.push(j);
  }
  const t = [];
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2];
    if (a !== b && b !== c && a !== c) t.push(a, b, c);
  }
  return { v: Float32Array.from(out), t: Uint32Array.from(t) };
}

// ------------------------------------------------------------------ vista liviana
// Agrupa los vértices en una grilla (cada celda queda en un solo vértice): rápido y estable,
// suficiente para manipular. Después estira el resultado a la caja original: las medidas que
// se ven son las mismas. El original no se toca y es el que se exporta.
export function liviana(m, objetivo = 6000) {
  const nt = m.t.length / 3;
  if (nt <= objetivo) return { malla: m, igual: true };
  const B = caja(m);
  const diag = Math.hypot(...B.tam) || 1;
  let celdas = Math.max(8, Math.round(Math.sqrt(objetivo / 2)));
  let res = null;
  for (let intento = 0; intento < 6; intento++) {
    const c = diag / celdas;
    const mapa = new Map(), suma = [], cuenta = [], idx = new Uint32Array(m.v.length / 3);
    for (let i = 0, j = 0; i < m.v.length; i += 3, j++) {
      const k = Math.floor((m.v[i] - B.min[0]) / c) + "," + Math.floor((m.v[i + 1] - B.min[1]) / c) + "," + Math.floor((m.v[i + 2] - B.min[2]) / c);
      let r = mapa.get(k);
      if (r === undefined) { r = cuenta.length; mapa.set(k, r); suma.push(0, 0, 0); cuenta.push(0); }
      suma[r * 3] += m.v[i]; suma[r * 3 + 1] += m.v[i + 1]; suma[r * 3 + 2] += m.v[i + 2]; cuenta[r]++;
      idx[j] = r;
    }
    const v = new Float32Array(suma.length);
    for (let r = 0; r < cuenta.length; r++) for (let k = 0; k < 3; k++) v[r * 3 + k] = suma[r * 3 + k] / cuenta[r];
    const vistos = new Set(), t = [];
    for (let i = 0; i < m.t.length; i += 3) {
      const a = idx[m.t[i]], b = idx[m.t[i + 1]], cc = idx[m.t[i + 2]];
      if (a === b || b === cc || a === cc) continue;
      const k = [a, b, cc].sort((x, y) => x - y).join(",");
      if (vistos.has(k)) continue;
      vistos.add(k);
      t.push(a, b, cc);
    }
    res = { v, t: Uint32Array.from(t) };
    if (t.length / 3 <= objetivo * 1.15) break;
    celdas = Math.max(6, Math.round(celdas * 0.75));
  }
  // misma caja que el original
  const b2 = caja(res);
  for (let i = 0; i < res.v.length; i += 3) {
    for (let k = 0; k < 3; k++) {
      const s = b2.tam[k] > 1e-9 ? B.tam[k] / b2.tam[k] : 1;
      res.v[i + k] = B.min[k] + (res.v[i + k] - b2.min[k]) * s;
    }
  }
  return { malla: res, igual: false };
}

// ------------------------------------------------------------------ formas básicas
function malla(v, t) { return { v: Float32Array.from(v), t: Uint32Array.from(t) }; }

// prisma vertical de un polígono convexo o no (anillo antihorario), de z0 a z1
function prisma(anillo, z0, z1) {
  const n = anillo.length, v = [], t = [];
  for (const [x, y] of anillo) v.push(x, y, z0);
  for (const [x, y] of anillo) v.push(x, y, z1);
  const cx = anillo.reduce((s, p) => s + p[0], 0) / n, cy = anillo.reduce((s, p) => s + p[1], 0) / n;
  const c0 = v.length / 3; v.push(cx, cy, z0); const c1 = c0 + 1; v.push(cx, cy, z1);
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    t.push(i, j, n + j, i, n + j, n + i);              // costado
    t.push(c0, j, i);                                   // abajo
    t.push(c1, n + i, n + j);                           // arriba
  }
  return malla(v, t);
}

const circulo = (r, n) => Array.from({ length: n }, (_, i) => [r * Math.cos(2 * Math.PI * i / n), r * Math.sin(2 * Math.PI * i / n)]);
const segs = (d) => Math.max(32, Math.min(96, Math.round(d * 4)));

// cada forma se arma apoyada en z=0 y centrada en x, y
export const FORMAS = {
  cubo: { convexa: true, medidas: { ancho: 20, fondo: 20, alto: 20 },
    malla: ({ ancho, fondo, alto }) => prisma([[-ancho / 2, -fondo / 2], [ancho / 2, -fondo / 2], [ancho / 2, fondo / 2], [-ancho / 2, fondo / 2]], 0, alto) },
  cilindro: { convexa: true, medidas: { diametro: 20, alto: 20 },
    malla: ({ diametro, alto }) => prisma(circulo(diametro / 2, segs(diametro)), 0, alto) },
  cono: { convexa: true, medidas: { diametro: 20, alto: 24 },
    malla: ({ diametro, alto }) => {
      const n = segs(diametro), v = [], t = [];
      for (const [x, y] of circulo(diametro / 2, n)) v.push(x, y, 0);
      v.push(0, 0, 0, 0, 0, alto);
      for (let i = 0; i < n; i++) { const j = (i + 1) % n; t.push(n, j, i, n + 1, i, j); }
      return malla(v, t);
    } },
  esfera: { convexa: true, medidas: { diametro: 20 },
    malla: ({ diametro }) => {
      const r = diametro / 2, an = segs(diametro), al = Math.max(12, an >> 1), v = [], t = [];
      v.push(0, 0, 0);                                                   // polo de abajo
      for (let j = 1; j < al; j++) {
        const fi = Math.PI * j / al, z = r - r * Math.cos(fi), rr = r * Math.sin(fi);
        for (let i = 0; i < an; i++) v.push(rr * Math.cos(2 * Math.PI * i / an), rr * Math.sin(2 * Math.PI * i / an), z);
      }
      v.push(0, 0, 2 * r);                                               // polo de arriba
      const top = v.length / 3 - 1, fila = (j) => 1 + (j - 1) * an;
      for (let i = 0; i < an; i++) t.push(0, fila(1) + (i + 1) % an, fila(1) + i);
      for (let j = 1; j < al - 1; j++) {
        for (let i = 0; i < an; i++) {
          const a = fila(j) + i, b = fila(j) + (i + 1) % an, c = fila(j + 1) + i, d = fila(j + 1) + (i + 1) % an;
          t.push(a, b, d, a, d, c);
        }
      }
      for (let i = 0; i < an; i++) t.push(top, fila(al - 1) + i, fila(al - 1) + (i + 1) % an);
      return malla(v, t);
    } },
  tubo: { convexa: false, medidas: { diametro: 24, interior: 14, alto: 16 },
    malla: ({ diametro, interior, alto }) => {
      const n = segs(diametro), R = diametro / 2, r = Math.min(interior, diametro - 1) / 2, v = [], t = [];
      for (const z of [0, alto]) {
        for (const [x, y] of circulo(R, n)) v.push(x, y, z);
        for (const [x, y] of circulo(r, n)) v.push(x, y, z);
      }
      const o0 = 0, i0 = n, o1 = 2 * n, i1 = 3 * n;
      for (let i = 0; i < n; i++) {
        const j = (i + 1) % n;
        t.push(o0 + i, o0 + j, o1 + j, o0 + i, o1 + j, o1 + i);          // afuera
        t.push(i0 + i, i1 + j, i0 + j, i0 + i, i1 + i, i1 + j);          // adentro
        t.push(o1 + i, o1 + j, i1 + j, o1 + i, i1 + j, i1 + i);          // arriba
        t.push(o0 + i, i0 + j, o0 + j, o0 + i, i0 + i, i0 + j);          // abajo
      }
      return malla(v, t);
    } },
  estrella: { convexa: false, medidas: { diametro: 30, alto: 6 },
    malla: ({ diametro, alto }) => {
      const R = diametro / 2, r = R * 0.45, an = [];
      for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + Math.PI * i / 5, rr = i % 2 ? r : R; an.push([rr * Math.cos(a), rr * Math.sin(a)]); }
      return prisma(an, 0, alto);                       // el centro está adentro: el abanico sirve
    } },
};

export function forma(tipo, medidas) {
  const F = FORMAS[tipo];
  if (!F) throw new Error("Forma desconocida: " + tipo);
  return F.malla({ ...F.medidas, ...medidas });
}

// ------------------------------------------------------------------ adentro / afuera
// Grilla en XY de los triángulos: un rayo vertical desde el punto cuenta cuántas veces cruza la
// malla (impar = adentro). El punto se corre un poquito para no caer justo en una arista.
export function acelerador(m) {
  const B = caja(m), nt = m.t.length / 3;
  const n = Math.max(1, Math.min(160, Math.round(Math.sqrt(nt / 2))));
  const cx = (B.tam[0] || 1) / n, cy = (B.tam[1] || 1) / n;
  const celdas = Array.from({ length: n * n }, () => []);
  const v = m.v, t = m.t;
  for (let i = 0; i < nt; i++) {
    const a = t[i * 3] * 3, b = t[i * 3 + 1] * 3, c = t[i * 3 + 2] * 3;
    const x0 = Math.min(v[a], v[b], v[c]), x1 = Math.max(v[a], v[b], v[c]), y0 = Math.min(v[a + 1], v[b + 1], v[c + 1]), y1 = Math.max(v[a + 1], v[b + 1], v[c + 1]);
    const i0 = Math.max(0, Math.floor((x0 - B.min[0]) / cx)), i1 = Math.min(n - 1, Math.floor((x1 - B.min[0]) / cx));
    const j0 = Math.max(0, Math.floor((y0 - B.min[1]) / cy)), j1 = Math.min(n - 1, Math.floor((y1 - B.min[1]) / cy));
    for (let ii = i0; ii <= i1; ii++) for (let jj = j0; jj <= j1; jj++) celdas[jj * n + ii].push(i);
  }
  return { m, B, n, cx, cy, celdas };
}

// cuántas veces cruza la malla una vertical desde (x, y, z) hacia arriba (o hacia abajo)
function cruces(A, x, y, z, arriba = true) {
  const { m, B, n, cx, cy, celdas } = A;
  if (x < B.min[0] || x > B.max[0] || y < B.min[1] || y > B.max[1]) return 0;
  const i = Math.min(n - 1, Math.floor((x - B.min[0]) / cx)), j = Math.min(n - 1, Math.floor((y - B.min[1]) / cy));
  const v = m.v, t = m.t;
  let k = 0;
  for (const tri of celdas[j * n + i]) {
    const a = t[tri * 3] * 3, b = t[tri * 3 + 1] * 3, c = t[tri * 3 + 2] * 3;
    const x1 = v[a], y1 = v[a + 1], x2 = v[b], y2 = v[b + 1], x3 = v[c], y3 = v[c + 1];
    const d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3);
    if (Math.abs(d) < 1e-14) continue;                   // triángulo vertical: no lo cruza un rayo vertical
    const l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / d, l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / d, l3 = 1 - l1 - l2;
    if (l1 < 0 || l2 < 0 || l3 < 0) continue;
    const zz = l1 * v[a + 2] + l2 * v[b + 2] + l3 * v[c + 2];
    if (arriba ? zz > z : zz < z) k++;
  }
  return k;
}

const SESGO = [[1.7e-4, 2.9e-4], [-3.1e-4, 1.3e-4], [2.3e-4, -3.7e-4]];
export function adentro(A, p) {
  let votos = 0;
  for (const [dx, dy] of SESGO) if (cruces(A, p[0] + dx, p[1] + dy, p[2]) % 2 === 1) votos++;
  return votos >= 2;
}

// ------------------------------------------------------------------ Hueco: A menos un cortador convexo
function planosDe(C) {
  const v = C.v, t = C.t, planos = [], cen = [0, 0, 0];
  for (let i = 0; i < v.length; i += 3) { cen[0] += v[i]; cen[1] += v[i + 1]; cen[2] += v[i + 2]; }
  for (let k = 0; k < 3; k++) cen[k] /= v.length / 3;
  for (let i = 0; i < t.length; i += 3) {
    const a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
    const ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2], wx = v[c] - v[a], wy = v[c + 1] - v[a + 1], wz = v[c + 2] - v[a + 2];
    let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
    const l = Math.hypot(nx, ny, nz);
    if (l < 1e-12) continue;
    nx /= l; ny /= l; nz /= l;
    let d = nx * v[a] + ny * v[a + 1] + nz * v[a + 2];
    if (nx * cen[0] + ny * cen[1] + nz * cen[2] - d > 0) { nx = -nx; ny = -ny; nz = -nz; d = -d; }   // normal hacia afuera
    if (!planos.some((p) => Math.abs(p[0] - nx) < 1e-6 && Math.abs(p[1] - ny) < 1e-6 && Math.abs(p[2] - nz) < 1e-6 && Math.abs(p[3] - d) < 1e-6)) planos.push([nx, ny, nz, d]);
  }
  return planos;
}

const EPS = 1e-7;
// parte un polígono por un plano: [delante (afuera), detrás (adentro)]
function partir(poli, p) {
  const del = [], det = [];
  const n = poli.length;
  const s = poli.map((q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2] - p[3]);
  for (let i = 0; i < n; i++) {
    const a = poli[i], b = poli[(i + 1) % n], sa = s[i], sb = s[(i + 1) % n];
    if (sa >= -EPS) del.push(a);
    if (sa <= EPS) det.push(a);
    if ((sa > EPS && sb < -EPS) || (sa < -EPS && sb > EPS)) {
      const k = sa / (sa - sb), q = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
      del.push(q); det.push(q);
    }
  }
  return [del.length >= 3 ? del : null, det.length >= 3 ? det : null];
}

const tri = (m, i) => { const v = m.v, t = m.t; return [0, 1, 2].map((k) => { const j = t[i * 3 + k] * 3; return [v[j], v[j + 1], v[j + 2]]; }); };
const solapa = (a, b, e = 1e-6) => a.min.every((x, k) => x <= b.max[k] + e) && b.min.every((x, k) => x <= a.max[k] + e);
const cajaPoli = (P) => { const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity]; for (const p of P) for (let k = 0; k < 3; k++) { min[k] = Math.min(min[k], p[k]); max[k] = Math.max(max[k], p[k]); } return { min, max }; };
const planoTri = (T) => {
  const [a, b, c] = T, u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
  const l = Math.hypot(...n);
  if (l < 1e-12) return null;
  n = n.map((x) => x / l);
  return [n[0], n[1], n[2], n[0] * a[0] + n[1] * a[1] + n[2] * a[2]];
};

/**
 * A (en mm, ya ubicada) menos el cortador convexo C (también ubicado).
 * { malla, toca, pasante, retirado (mm³), aviso } — si no toca, la malla es la misma A.
 */
export function cortar(A, C) {
  const P = planosDe(C), bC = caja(C), bA = caja(A);
  const vol0 = volumen(A);
  if (!solapa(bA, bC)) return { malla: A, toca: false, pasante: false, retirado: 0, aviso: "no_toca" };
  const sopa = [];
  const emitir = (poli, al) => {               // abanico; al = dar vuelta
    for (let i = 1; i + 1 < poli.length; i++) {
      const q = al ? [poli[0], poli[i + 1], poli[i]] : [poli[0], poli[i], poli[i + 1]];
      for (const p of q) sopa.push(p[0], p[1], p[2]);
    }
  };
  let toca = false;
  const ntA = A.t.length / 3;
  const cercaA = [];
  for (let i = 0; i < ntA; i++) {
    const T = tri(A, i), bt = cajaPoli(T);
    if (!solapa(bt, bC)) { emitir(T, false); continue; }
    cercaA.push(i);
    let resto = T;
    for (const p of P) {
      const [afuera, dentro] = partir(resto, p);
      if (afuera) emitir(afuera, false);
      resto = dentro;
      if (!resto) break;
    }
    if (resto) toca = true;                         // un pedazo queda dentro del cortador: se saca
  }
  // las caras del cortador que quedan dentro de A, dadas vuelta (son las paredes del hueco)
  const acA = acelerador(A);
  const ntC = C.t.length / 3;
  let paredes = 0;
  for (let i = 0; i < ntC; i++) {
    let trozos = [tri(C, i)];
    const bt = cajaPoli(trozos[0]);
    for (const j of cercaA) {
      const TA = tri(A, j);
      if (!solapa(cajaPoli(TA), bt)) continue;
      const pl = planoTri(TA);
      if (!pl) continue;
      const nuevos = [];
      for (const tr of trozos) {
        const [a, b] = partir(tr, pl);
        if (a && b) nuevos.push(a, b); else nuevos.push(tr);
      }
      trozos = nuevos;
    }
    for (const tr of trozos) {
      const c = [0, 0, 0];
      for (const p of tr) for (let k = 0; k < 3; k++) c[k] += p[k] / tr.length;
      if (adentro(acA, c)) { emitir(tr, true); paredes++; toca = true; }
    }
  }
  if (!toca) return { malla: A, toca: false, pasante: false, retirado: 0, aviso: "no_toca" };
  const malla = soldar(Float32Array.from(sopa));
  const retirado = vol0 - volumen(malla);
  // pasante: el eje del cortador entra y sale de la pieza (sus dos puntas quedan afuera)
  const cen = [(bC.min[0] + bC.max[0]) / 2, (bC.min[1] + bC.max[1]) / 2];
  const abajo = [cen[0], cen[1], bC.min[2] + 1e-3], arriba = [cen[0], cen[1], bC.max[2] - 1e-3];
  const pasante = !adentro(acA, abajo) && !adentro(acA, arriba) && cruces(acA, cen[0] + 1.7e-4, cen[1] + 2.9e-4, abajo[2]) > 0 && cruces(acA, cen[0] + 1.7e-4, cen[1] + 2.9e-4, arriba[2], false) > 0;
  return { malla, toca: true, pasante, retirado, paredes, aviso: pasante ? null : "no_pasante" };
}

// ¿se tocan? (para "Apoyar encima" y la revisión antes de exportar)
export function contacto(a, b, tol = 0.15) {
  const A = caja(a), B = caja(b);
  const se = A.min.every((x, k) => x <= B.max[k] + tol) && B.min.every((x, k) => x <= A.max[k] + tol);
  return se;
}

// altura de la superficie de `m` bajo (x, y) desde arriba (la cara superior), o null
export function alturaEn(m, x, y, acel = null) {
  const A = acel || acelerador(m);
  const { B, n, cx, cy, celdas } = A;
  if (x < B.min[0] || x > B.max[0] || y < B.min[1] || y > B.max[1]) return null;
  const i = Math.min(n - 1, Math.floor((x - B.min[0]) / cx)), j = Math.min(n - 1, Math.floor((y - B.min[1]) / cy));
  const v = m.v, t = m.t;
  let top = null;
  for (const tri2 of celdas[j * n + i]) {
    const a = t[tri2 * 3] * 3, b = t[tri2 * 3 + 1] * 3, c = t[tri2 * 3 + 2] * 3;
    const x1 = v[a], y1 = v[a + 1], x2 = v[b], y2 = v[b + 1], x3 = v[c], y3 = v[c + 1];
    const d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3);
    if (Math.abs(d) < 1e-14) continue;
    const l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / d, l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / d, l3 = 1 - l1 - l2;
    if (l1 < -1e-9 || l2 < -1e-9 || l3 < -1e-9) continue;
    const zz = l1 * v[a + 2] + l2 * v[b + 2] + l3 * v[c + 2];
    if (top === null || zz > top) top = zz;
  }
  return top;
}
