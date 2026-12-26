// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// "Logo en 4 colores": pasa cualquier imagen de un logo (aunque sea una foto o un render con
// sombras y degradados) a exactamente 4 colores de filamento —rojo, amarillo, blanco y negro—,
// para imprimirlo con un AMS de 4 ranuras. Además rehace la barra de Instagram de abajo (el
// ícono de colores no entra en 4 colores) con el mismo estilo: borde rojo, fondo blanco, ícono y
// usuario en negro. Todo en el navegador; la imagen no sale del equipo.
//
//   estilizar4(img, { barra, usuario, fuente }) → { canvas, data, info }
//     barra: "rehacer" | "imagen" | "agregar" | "sin"
import { PLA_BASIC } from "./ams.js";

// los 4 colores (de las bobinas PLA Basic) y el orden de sus índices
const BOBINAS = ["Blanco jade", "Negro", "Rojo", "Amarillo girasol"];
export const BLANCO = 0, NEGRO = 1, ROJO = 2, AMARILLO = 3;
const OTRO = 4;                    // verdes, celestes, azules, violetas: se deciden por zona (ver zonasOtras)
const aRGB = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const COLORES4 = BOBINAS.map((n) => ({ nombre: n, hex: PLA_BASIC.find((x) => x[0] === n)[1], rgb: aRGB(PLA_BASIC.find((x) => x[0] === n)[1]) }));
export const PALETA4 = COLORES4.map((c) => c.rgb);

const MAX = 1200;                  // lado máximo de trabajo (el motor usa 1000)

// Ajustes finos de la detección (la ventana "Ajustar detección"). Los valores por defecto son los
// que andan con la mayoría de los logos; cada uno mueve un solo criterio.
//   fondo:    cuánto se parece algo al fondo para sacarlo (×, 0,4 a 2,5)
//   negro:    cuánta sombra pasa a negro (se suma a los umbrales de luz, −0,08 a +0,2)
//   gris:     de qué luz para arriba un gris es blanco (0,15 a 0,8)
//   tono:     la frontera entre rojo y amarillo, en grados (12 a 45)
//   limpieza: el tamaño mínimo de una manchita (×, 0 a 6)
//   suave:    pasadas para emprolijar los bordes (0 a 4)
export const AJUSTES4 = Object.freeze({ fondo: 1, negro: 0, gris: 0.4, tono: 26, limpieza: 1, suave: 2 });
const conDef = (a) => ({ ...AJUSTES4, ...(a || {}) });

// ------------------------------------------------------------------ cada píxel a uno de los 4
// Por tono y luz (no por distancia RGB): las sombras del rojo siguen siendo rojo, los brillos del
// blanco siguen siendo blanco, el naranja y el rosa van a rojo, los azules y verdes a blanco o
// negro según qué tan claros sean.
export function clasificar(r, g, b, A = AJUSTES4) {
  const c = clasificarCrudo(r, g, b, A);
  if (c !== OTRO) return c;
  return (Math.max(r, g, b) + Math.min(r, g, b)) / 510 > 0.6 ? BLANCO : NEGRO;
}
function clasificarCrudo(r, g, b, A = AJUSTES4) {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  const l = (mx + mn) / 510, d = (mx - mn) / 255;
  const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1) || 1);
  const N = A.negro;
  if (l < 0.11 + N) return NEGRO;
  // sin color (blancos, grises, sombras sobre blanco, negros): por luz
  if (s < 0.3 || d < 0.17) return l > Math.max(A.gris, 0.11 + N) ? BLANCO : NEGRO;
  let h;
  if (mx === r) h = ((g - b) / (mx - mn)) * 60; else if (mx === g) h = ((b - r) / (mx - mn)) * 60 + 120; else h = ((r - g) / (mx - mn)) * 60 + 240;
  if (h < 0) h += 360;
  // con color: el costado oscuro de una letra roja sigue siendo rojo; el de una estrella, amarillo
  if (h >= A.tono && h <= 80) return l < 0.16 + N ? NEGRO : AMARILLO;
  if (h < A.tono || h >= 285) return l < 0.13 + N ? NEGRO : ROJO;
  return OTRO;                               // verdes, celestes, azules, violetas
}

// ------------------------------------------------------------------ fondo
// El fondo es lo que toca los bordes de la imagen y se parece al color de los bordes (una
// pared gris con su sombra, un fondo blanco o transparente). Se recorre desde los bordes.
export function fondoDe(data, w, h, F = 1) {
  const n = w * h, px = data.data;
  const borde = [];
  for (let x = 0; x < w; x++) borde.push(x, (h - 1) * w + x);
  for (let y = 0; y < h; y++) borde.push(y * w, y * w + w - 1);
  const transp = (k) => px[k * 4 + 3] < 40;
  const med = [0, 1, 2].map((c) => { const v = borde.map((k) => px[k * 4 + c]).sort((a, b) => a - b); return v[v.length >> 1]; });
  const dist = (k) => Math.abs(px[k * 4] - med[0]) + Math.abs(px[k * 4 + 1] - med[1]) + Math.abs(px[k * 4 + 2] - med[2]);
  const db = borde.map(dist).sort((a, b) => a - b);
  const tol = Math.max(48, Math.min(150, db[Math.floor(db.length * 0.95)] * 1.4 + 30)) * F;
  const satMed = (Math.max(...med) - Math.min(...med)) / 255;
  const sat = (k) => (Math.max(px[k * 4], px[k * 4 + 1], px[k * 4 + 2]) - Math.min(px[k * 4], px[k * 4 + 1], px[k * 4 + 2])) / 255;
  // se avanza a un vecino si se parece al fondo, o (en un fondo gris) si es gris y cambia de a
  // poco: así entra la sombra que proyecta el cartel, que se oscurece suave, pero no un borde
  // negro nítido del dibujo
  const parece = (k, desde) => {
    if (transp(k)) return true;
    if (dist(k) <= tol && (satMed >= 0.15 || sat(k) < 0.16)) return true;
    if (satMed < 0.15 && desde >= 0 && sat(k) < 0.14) {
      const paso = Math.abs(px[k * 4] - px[desde * 4]) + Math.abs(px[k * 4 + 1] - px[desde * 4 + 1]) + Math.abs(px[k * 4 + 2] - px[desde * 4 + 2]);
      return paso <= 9 * F;
    }
    return false;
  };
  const fondo = new Uint8Array(n), pila = new Int32Array(n);
  let top = 0;
  for (const k of borde) if (!fondo[k] && parece(k, -1)) { fondo[k] = 1; pila[top++] = k; }
  while (top) {
    const k = pila[--top], x = k % w;
    for (const q of [x > 0 ? k - 1 : -1, x < w - 1 ? k + 1 : -1, k - w, k + w]) {
      if (q < 0 || q >= n || fondo[q]) continue;
      if (parece(q, k)) { fondo[q] = 1; pila[top++] = q; }
    }
  }
  return fondo;
}

// ------------------------------------------------------------------ limpieza
// filtro de mayoría 3×3 (el antialias de los bordes y el ruido del JPG) …
function mayoria(lab, w, h, fijo) {
  const out = lab.slice(), c = new Int32Array(5);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const k = y * w + x;
    if (fijo[k]) continue;
    c.fill(0);
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const v = lab[k + dy * w + dx]; if (v >= 0) c[v]++; }
    let best = lab[k], bc = c[lab[k]] || 0;
    for (let v = 0; v < 4; v++) if (c[v] > bc + 1) { best = v; bc = c[v]; }
    out[k] = best;
  }
  return out;
}
// … y las islas chicas (manchitas que no se pueden imprimir) pasan al color que las rodea
function sinIslas(lab, w, h, fijo, minimo) {
  const n = w * h, visto = new Uint8Array(n), pila = new Int32Array(n), comp = [];
  for (let s0 = 0; s0 < n; s0++) {
    if (visto[s0] || fijo[s0]) continue;
    const v = lab[s0];
    let top = 0, a = 0;
    comp.length = 0;
    pila[top++] = s0; visto[s0] = 1;
    const vec = [0, 0, 0, 0];
    while (top) {
      const k = pila[--top], x = k % w;
      comp.push(k); a++;
      for (const q of [x > 0 ? k - 1 : -1, x < w - 1 ? k + 1 : -1, k - w, k + w]) {
        if (q < 0 || q >= n || fijo[q]) continue;
        if (lab[q] === v) { if (!visto[q]) { visto[q] = 1; pila[top++] = q; } } else vec[lab[q]]++;
      }
    }
    if (a >= minimo) continue;
    let mejor = -1, mc = 0;
    for (let j = 0; j < 4; j++) if (vec[j] > mc) { mc = vec[j]; mejor = j; }
    if (mejor >= 0) for (const k of comp) lab[k] = mejor;
  }
  return lab;
}

function etiquetar(data, w, h, fondo, A = AJUSTES4) {
  const px = data.data, lab = new Int8Array(w * h);
  let hay = false;
  for (let k = 0; k < w * h; k++) {
    lab[k] = fondo[k] ? -1 : clasificarCrudo(px[k * 4], px[k * 4 + 1], px[k * 4 + 2], A);
    if (lab[k] === OTRO) hay = true;
  }
  if (hay) zonasOtras(lab, px, w, h);
  return lab;
}

// Un color que no es ninguno de los 4 (el celeste de un fondo, un verde) no se decide píxel por píxel
// (cerca del umbral sale una lluvia de puntitos blancos y negros): cada zona pareja va entera a
// blanco o a negro. Gana el que más contrasta con lo que la rodea (un fondo celeste con letras y aro
// negros pasa a blanco; con letras blancas, a negro); si la rodean los dos parecido, decide su luz.
// Las zonas chiquitas (ruido de la foto) toman el color de su alrededor.
function zonasOtras(lab, px, w, h) {
  const n = w * h, vista = new Uint8Array(n), pila = new Int32Array(n), zona = [];
  // ruido de la foto: unos pocos píxeles (el hueco de una R o de una A es más grande y se decide por contraste)
  const chica = Math.max(12, Math.round(n * 0.00001));
  for (let s0 = 0; s0 < n; s0++) {
    if (lab[s0] !== OTRO || vista[s0]) continue;
    let top = 0, luz = 0, bl = 0, ng = 0, otros = 0;
    zona.length = 0;
    vista[s0] = 1; pila[top++] = s0;
    while (top) {
      const k = pila[--top], x = k % w;
      zona.push(k);
      luz += (Math.max(px[k * 4], px[k * 4 + 1], px[k * 4 + 2]) + Math.min(px[k * 4], px[k * 4 + 1], px[k * 4 + 2])) / 510;
      for (const q of [x > 0 ? k - 1 : -1, x < w - 1 ? k + 1 : -1, k - w, k + w]) {
        if (q < 0 || q >= n) continue;
        const v = lab[q];
        if (v === OTRO) { if (!vista[q]) { vista[q] = 1; pila[top++] = q; } }
        else if (v === BLANCO || v === -1) bl++;
        else if (v === NEGRO) ng++;
        else otros++;
      }
    }
    let c;
    if (zona.length < chica) c = ng > bl ? NEGRO : bl > 0 || ng > 0 ? BLANCO : luz / zona.length > 0.5 ? BLANCO : NEGRO;
    else if (ng >= 1.5 * bl && ng > 0) c = BLANCO;
    else if (bl >= 1.5 * ng && bl > 0) c = NEGRO;
    else c = luz / zona.length > 0.5 ? BLANCO : NEGRO;
    for (const k of zona) lab[k] = c;
  }
}

function limpiar(lab, w, h, fondo, A = AJUSTES4) {
  let L = lab;
  for (let i = 0; i < Math.round(A.suave); i++) L = mayoria(L, w, h, fondo);
  return A.limpieza > 0 ? sinIslas(L, w, h, fondo, Math.max(4, Math.round(w * h * 0.00012 * A.limpieza))) : L;
}

// ------------------------------------------------------------------ la barra de abajo
// Ancho de lo dibujado en cada fila: la barra es una franja ancha abajo; arriba de ella el
// dibujo se angosta (la parte de abajo del círculo) y después se vuelve a ensanchar.
export function detectarBarra(fondo, w, h) {
  const x0 = new Int32Array(h).fill(-1), x1 = new Int32Array(h).fill(-1);
  let yTop = -1, yBot = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) if (!fondo[y * w + x]) { if (x0[y] < 0) x0[y] = x; x1[y] = x; }
    if (x0[y] >= 0) { if (yTop < 0) yTop = y; yBot = y; }
  }
  if (yBot < 0) return null;
  const alto = yBot - yTop + 1, E = (y) => (x0[y] < 0 ? 0 : x1[y] - x0[y] + 1);
  let maxB = 0;
  for (let y = yBot; y > yBot - alto * 0.12; y--) maxB = Math.max(maxB, E(y));
  let y = yBot, bajos = 0, barTop = -1;
  for (; y > yTop; y--) {
    if (E(y) < 0.75 * maxB) { if (++bajos >= 3 && yBot - y > alto * 0.04) { barTop = y + 3; break; } } else bajos = 0;
  }
  if (barTop < 0) return null;
  const hb = yBot - barTop + 1;
  // tiene que ser una franja (5 % a 35 % del alto), ancha, y arriba tiene que haber dibujo más ancho
  let arriba = 0;
  for (let yy = barTop - 1; yy > yTop; yy--) arriba = Math.max(arriba, E(yy));
  if (hb < alto * 0.05 || hb > alto * 0.35 || maxB < 0.35 * (Math.max(...Array.from({ length: h }, (_, i) => E(i)))) || arriba <= E(barTop - 4)) return null;
  let bx0 = w, bx1 = 0;
  for (let yy = barTop; yy <= yBot; yy++) if (x0[yy] >= 0) { bx0 = Math.min(bx0, x0[yy]); bx1 = Math.max(bx1, x1[yy]); }
  return { x: bx0, y: barTop, w: bx1 - bx0 + 1, h: hb, logoTop: yTop };
}

// contornos de las letras (py/fuentes/<id>.json, las mismas tipografías del sitio)
const fuentes = new Map();
export function cargarFuente(id = "anton", base = "./py/fuentes/") {
  if (!fuentes.has(id)) {
    const p = fetch(base + id + ".json").then((r) => { if (!r.ok) throw new Error("No se pudo bajar la tipografía"); return r.json(); });
    p.catch(() => fuentes.delete(id));
    fuentes.set(id, p);
  }
  return fuentes.get(id);
}
function trazarTexto(cx, texto, f, x, yBase, alto) {
  const k = alto / (f.cap || 700);
  let pos = 0, prev = null;
  cx.beginPath();
  for (const ch of texto) {
    if (prev !== null) pos += (f.kern || {})[prev + ch] || 0;
    const g = f.glifos[ch];
    if (g) for (const c of g.c) {
      for (let i = 0; i < c.length; i += 2) {
        const px = x + (pos + c[i]) * k, py = yBase - c[i + 1] * k;
        if (i === 0) cx.moveTo(px, py); else cx.lineTo(px, py);
      }
      cx.closePath();
    }
    pos += g ? g.a : (f.espacio || 250);
    prev = ch;
  }
  cx.fill("nonzero");
}
function anchoTexto(texto, f, alto) {
  const k = alto / (f.cap || 700);
  let pos = 0, prev = null;
  for (const ch of texto) { if (prev !== null) pos += (f.kern || {})[prev + ch] || 0; const g = f.glifos[ch]; pos += g ? g.a : (f.espacio || 250); prev = ch; }
  return pos * k;
}

export function textoUsuario(u) {
  return String(u || "").trim().replace(/^@+/, "").replace(/\s+/g, "").toUpperCase();
}

const rr = (cx, x, y, w, h, r) => { cx.beginPath(); cx.roundRect(x, y, w, h, r); };
/** La barra: borde rojo, fondo blanco, ícono de Instagram y usuario en negro, separador rojo. */
export function dibujarBarra(cx, B, usuario, fuente) {
  const col = (i) => COLORES4[i].hex;
  const borde = Math.max(3, B.h * 0.11), radio = B.h * 0.36;
  cx.fillStyle = col(ROJO); rr(cx, B.x, B.y, B.w, B.h, radio); cx.fill();
  cx.fillStyle = col(BLANCO); rr(cx, B.x + borde, B.y + borde, B.w - 2 * borde, B.h - 2 * borde, Math.max(1, radio - borde)); cx.fill();
  const ih = B.h - 2 * borde, lado = ih * 0.6, ix = B.x + borde + ih * 0.24, iy = B.y + borde + (ih - lado) / 2;
  const trazo = Math.max(2.5, lado * 0.13);
  // ícono de Instagram: cuadrado redondeado, círculo y punto
  cx.fillStyle = col(NEGRO); rr(cx, ix, iy, lado, lado, lado * 0.3); cx.fill();
  cx.fillStyle = col(BLANCO); rr(cx, ix + trazo, iy + trazo, lado - 2 * trazo, lado - 2 * trazo, Math.max(1, lado * 0.3 - trazo)); cx.fill();
  cx.fillStyle = col(NEGRO); cx.beginPath(); cx.arc(ix + lado / 2, iy + lado / 2, lado * 0.24, 0, Math.PI * 2); cx.fill();
  cx.fillStyle = col(BLANCO); cx.beginPath(); cx.arc(ix + lado / 2, iy + lado / 2, lado * 0.24 - trazo, 0, Math.PI * 2); cx.fill();
  cx.fillStyle = col(NEGRO); cx.beginPath(); cx.arc(ix + lado * 0.77, iy + lado * 0.23, trazo * 0.65, 0, Math.PI * 2); cx.fill();
  // separador
  const sx = ix + lado + ih * 0.2, sw = Math.max(2.5, borde * 0.6);
  cx.fillStyle = col(ROJO); cx.fillRect(sx, B.y + borde + ih * 0.18, sw, ih * 0.64);
  // usuario: lo más grande que entre
  const texto = textoUsuario(usuario);
  if (!texto || !fuente) return { texto, cabe: true, alto: 0 };
  const x0 = sx + sw + ih * 0.2, libre = B.x + B.w - borde - ih * 0.16 - x0;
  let alto = ih * 0.56;
  const a0 = anchoTexto(texto, fuente, alto);
  if (a0 > libre) alto *= libre / a0;
  cx.fillStyle = col(NEGRO);
  trazarTexto(cx, texto, fuente, x0 + (libre - anchoTexto(texto, fuente, alto)) / 2, B.y + B.h / 2 + alto / 2, alto);
  return { texto, cabe: alto >= ih * 0.3, alto, altoRel: alto / B.h };
}

// ------------------------------------------------------------------ todo junto
export function aCanvas(img) {
  const src = img.canvas;
  const k = Math.min(1, MAX / Math.max(src.width, src.height));
  const c = document.createElement("canvas");
  c.width = Math.round(src.width * k); c.height = Math.round(src.height * k);
  const cx = c.getContext("2d", { willReadFrequently: true });
  cx.imageSmoothingQuality = "high";
  cx.drawImage(src, 0, 0, c.width, c.height);
  return c;
}
function pintarEtiquetas(lab, w, h) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const cx = c.getContext("2d", { willReadFrequently: true });
  const d = cx.createImageData(w, h), px = d.data;
  for (let k = 0; k < w * h; k++) {
    const rgb = lab[k] < 0 ? COLORES4[BLANCO].rgb : COLORES4[lab[k]].rgb;
    px[k * 4] = rgb[0]; px[k * 4 + 1] = rgb[1]; px[k * 4 + 2] = rgb[2]; px[k * 4 + 3] = 255;
  }
  cx.putImageData(d, 0, 0);
  return { c, cx };
}

/**
 * img: { canvas } (la imagen subida). Devuelve el logo en 4 colores sobre fondo blanco, listo
 * para el motor del llavero, y qué se encontró (barra, colores usados).
 */
export async function estilizar4(img, { barra = "rehacer", usuario = "", fuenteId = "anton", ajustes = null } = {}) {
  const A = conDef(ajustes);
  let c = aCanvas(img);
  let w = c.width, h = c.height;
  const data0 = c.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, w, h);
  const fondo = fondoDe(data0, w, h, A.fondo);
  const hallada = detectarBarra(fondo, w, h);
  let lab = limpiar(etiquetar(data0, w, h, fondo, A), w, h, fondo, A);
  let B = null, modo = barra;
  // sin barra en la imagen: se agrega una solo si hay un usuario para escribir
  if (modo === "rehacer" && !hallada) modo = textoUsuario(usuario) ? "agregar" : "sin";
  // con barra pero sin usuario escrito: mientras tanto queda la de la imagen (no una barra vacía)
  if (modo === "rehacer" && hallada && !textoUsuario(usuario)) modo = "imagen";
  if ((modo === "rehacer" || modo === "sin") && hallada) {
    // se borra la barra de la imagen (lo que tapaba del dibujo queda tapado por la barra nueva)
    for (let y = hallada.y; y < h; y++) for (let x = 0; x < w; x++) lab[y * w + x] = -1;
    if (modo === "rehacer") B = { ...hallada };
  }
  if (modo === "agregar") {
    let yb = -1, x0 = w, x1 = -1;
    for (let k = 0; k < w * h; k++) if (lab[k] >= 0) { const x = k % w, y = (k - x) / w; yb = Math.max(yb, y); x0 = Math.min(x0, x); x1 = Math.max(x1, x); }
    if (yb >= 0) {
      const bw = (x1 - x0 + 1) * 0.8, bh = bw * 0.2;
      B = { x: (x0 + x1 + 1) / 2 - bw / 2, y: yb - bh * 0.3, w: bw, h: bh };
    }
  }
  // lienzo final: alto para que entre la barra
  const altoFinal = B ? Math.max(h, Math.ceil(B.y + B.h + 2)) : h;
  const lienzo = document.createElement("canvas");
  lienzo.width = w; lienzo.height = altoFinal;
  const cx = lienzo.getContext("2d", { willReadFrequently: true });
  cx.fillStyle = COLORES4[BLANCO].hex;
  cx.fillRect(0, 0, w, altoFinal);
  cx.drawImage(pintarEtiquetas(lab, w, h).c, 0, 0);
  let texto = null;
  if (B) {
    const f = usuario ? await cargarFuente(fuenteId) : null;
    texto = dibujarBarra(cx, B, usuario, f);
    // lo dibujado se vuelve a pasar a los 4 colores (los bordes suaves de la barra)
    const d = cx.getImageData(0, 0, w, altoFinal), nada = new Uint8Array(w * altoFinal);
    const fuera = new Uint8Array(w * altoFinal);
    // el fondo sigue siendo fondo: lo que estaba afuera del dibujo y de la barra
    for (let y = 0; y < altoFinal; y++) for (let x = 0; x < w; x++) {
      const k = y * w + x;
      const enBarra = x >= B.x - 1 && x <= B.x + B.w + 1 && y >= B.y - 1 && y <= B.y + B.h + 1;
      fuera[k] = !enBarra && (y >= h || lab[k] < 0) ? 1 : 0;
    }
    const l2 = mayoria(etiquetar(d, w, altoFinal, fuera, A), w, altoFinal, nada);
    const p = pintarEtiquetas(l2, w, altoFinal);
    cx.drawImage(p.c, 0, 0);
  }
  const data = cx.getImageData(0, 0, w, altoFinal);
  const usados = [0, 0, 0, 0];
  for (let k = 0; k < w * altoFinal; k++) {
    const r = data.data[k * 4];
    const i = COLORES4.findIndex((cc) => cc.rgb[0] === r && cc.rgb[1] === data.data[k * 4 + 1] && cc.rgb[2] === data.data[k * 4 + 2]);
    if (i >= 0) usados[i]++;
  }
  return {
    canvas: lienzo, data,
    info: { barraHallada: !!hallada, barra: B ? modo : (modo === "imagen" && hallada ? "imagen" : "sin"), texto, usados, nombre: img.nombre },
  };
}
