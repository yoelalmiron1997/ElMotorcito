// -*- coding: utf-8 -*-
// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// El dorso del llavero desde un contacto que se escribe (Instagram o un texto propio). Se dibuja
// acá, en el navegador, como una segunda imagen con los colores del frente (el fondo y el color
// oscuro del contorno), y entra al mismo proceso de geometría y color que una imagen de dorso
// subida: el motor la convierte en pieza y la espeja una sola vez para que se lea al dar vuelta
// el llavero. Nada sale del dispositivo.

const LADO = 1000;                    // px del dibujo (el motor lo lleva a su resolución de trabajo)
const R_DISCO = 492, ARO = 44;        // disco del color de fondo con su aro oscuro, como el ejemplo
const R_UTIL = R_DISCO - ARO - 26;    // área segura: adentro del aro, con aire
export const CAP_MIN_MM = 2.6;        // letra más chica que se lee y sale con boquilla 0,4
const FUENTE = '"Plus Jakarta Sans", system-ui, sans-serif';

/** "costa.acuatica", "@costa.acuatica" y "  @@costa.acuatica " → "@costa.acuatica" (una sola arroba). */
export function normalizarInstagram(v) {
  const u = String(v ?? "").trim().replace(/^@+/, "").replace(/\s+/g, "");
  return u ? "@" + u : "";
}

// el ícono de Instagram (cuadrado redondeado, círculo y punto), con trazo grueso para que se imprima
function icono(cx, x, y, lado, color) {
  const g = lado / 24, rr = 5 * g;
  cx.save();
  cx.strokeStyle = color;
  cx.fillStyle = color;
  cx.lineWidth = 2.4 * g;
  cx.beginPath();
  cx.roundRect(x - lado / 2 + 1.2 * g, y - lado / 2 + 1.2 * g, lado - 2.4 * g, lado - 2.4 * g, rr);
  cx.stroke();
  cx.beginPath();
  cx.arc(x, y, 4.6 * g, 0, Math.PI * 2);
  cx.stroke();
  cx.beginPath();
  cx.arc(x + 5.4 * g, y - 5.4 * g, 1.5 * g, 0, Math.PI * 2);
  cx.fill();
  cx.restore();
}

// ancho de cuerda del área segura a la altura y (desde el centro), con alto h de renglón
const cuerda = (y, h) => 2 * Math.sqrt(Math.max(0, R_UTIL * R_UTIL - (Math.abs(y) + h / 2) ** 2)) * 0.94;

function ajustar(cx, texto, y, pxMax, ancho = null) {
  let px = pxMax;
  for (let i = 0; i < 40; i++) {
    cx.font = `800 ${px}px ${FUENTE}`;
    const w = cx.measureText(texto).width, h = px * 0.78;
    if (w <= (ancho ?? cuerda(y, h))) break;
    px *= 0.94;
  }
  return px;
}

// Área segura adentro de una pieza con forma libre (la Silueta): la caja de la pieza ocupa la imagen
// por su lado más largo; el texto va en el centro, con aire para los bordes curvos del dibujo.
const SEGURA_ANCHO = 0.7, SEGURA_ALTO = 0.56;         // solo si no llega la silueta

/**
 * dorsoContacto({ tipo: "instagram" | "texto", valor, fondo, tinta, caja })
 *  caja: { ancho, alto } de la pieza (Silueta). Sin caja: disco con su aro (la forma Circular).
 *  Con caja: la imagen entera del color de fondo, del tamaño de la pieza, y el texto centrado adentro.
 * -> null si no hay nada que escribir, o { canvas, data, nombre, texto, capFrac }
 *    capFrac: alto de las mayúsculas como fracción del diámetro del disco (para avisar si no se lee).
 */
export async function dorsoContacto({ tipo, valor, fondo, tinta, caja = null }) {
  const renglones = tipo === "instagram"
    ? [normalizarInstagram(valor)].filter(Boolean)
    : String(valor ?? "").split(/\r?\n/).map((l) => l.trim()).filter(Boolean).slice(0, 2);
  if (!renglones.length) return null;
  try { await document.fonts.load(`800 100px ${FUENTE}`, renglones.join(" ")); } catch {}
  const cv = document.createElement("canvas");
  cv.width = cv.height = LADO;
  const cx = cv.getContext("2d", { willReadFrequently: true });
  cx.fillStyle = "#ffffff";
  cx.fillRect(0, 0, LADO, LADO);
  const c = LADO / 2;
  if (caja) {
    // forma libre: todo del color de fondo (el borde de la pieza ya lo pone el motor)
    cx.fillStyle = fondo;
    cx.fillRect(0, 0, LADO, LADO);
    return libre(cx, cv, tipo, renglones, tinta, caja);
  }
  cx.fillStyle = tinta;
  cx.beginPath(); cx.arc(c, c, R_DISCO, 0, Math.PI * 2); cx.fill();
  cx.fillStyle = fondo;
  cx.beginPath(); cx.arc(c, c, R_DISCO - ARO, 0, Math.PI * 2); cx.fill();
  cx.fillStyle = tinta;
  cx.textAlign = "center";
  cx.textBaseline = "middle";
  let pxMin = Infinity;
  if (tipo === "instagram") {
    const lado = 300, yIco = -110, yTxt = 175;
    icono(cx, c, c + yIco, lado, tinta);
    const px = ajustar(cx, renglones[0], yTxt, 150);
    cx.font = `800 ${px}px ${FUENTE}`;
    cx.fillText(renglones[0], c, c + yTxt);
    pxMin = px;
  } else {
    const n = renglones.length, paso = n > 1 ? 1.2 : 0;
    let px = 190;
    // los dos renglones con la misma letra: la que entra en el más justo
    for (let k = 0; k < n; k++) px = Math.min(px, ajustar(cx, renglones[k], (k - (n - 1) / 2) * paso * px, px));
    for (let k = 0; k < n; k++) {
      cx.font = `800 ${px}px ${FUENTE}`;
      cx.fillText(renglones[k], c, c + (k - (n - 1) / 2) * paso * px);
    }
    pxMin = px;
  }
  const data = cx.getImageData(0, 0, LADO, LADO);
  return { canvas: cv, data, nombre: tipo === "instagram" ? "dorso-instagram" : "dorso-texto", texto: renglones.join(" / "),
    capFrac: (pxMin * 0.72) / (2 * R_DISCO) };
}

// ¿entran estos rectángulos (en px de la imagen) adentro de la silueta, con aire? Sin silueta, en la caja.
const AIRE = 0.045;                   // aire al borde, en fracción del lado (≈ 2,7 mm a 60 mm)
function entra(rects, caja, W, H) {
  const c = LADO / 2;
  if (!caja.dist) return rects.every(([x0, y0, x1, y1]) => x0 >= c - W / 2 && x1 <= c + W / 2 && y0 >= c - H / 2 && y1 <= c + H / 2);
  const G = caja.G, f = G / LADO;
  for (const [x0, y0, x1, y1] of rects) {
    for (let v = Math.max(0, Math.floor(y0 * f)); v <= Math.min(G - 1, Math.floor(y1 * f)); v++)
      for (let u = Math.max(0, Math.floor(x0 * f)); u <= Math.min(G - 1, Math.floor(x1 * f)); u++)
        if (caja.dist[v * G + u] < AIRE) return false;
  }
  return true;
}

// el texto (o el ícono y el usuario) lo más grande que entra adentro de la pieza de forma libre;
// prueba el centro y un poco más arriba o más abajo (los dibujos no siempre tienen el lugar al medio)
function libre(cx, cv, tipo, renglones, tinta, caja) {
  const c = LADO / 2, mayor = Math.max(caja.ancho, caja.alto);
  const W = LADO * caja.ancho / mayor * SEGURA_ANCHO, H = LADO * caja.alto / mayor * SEGURA_ALTO;
  const anchoDe = (p, t) => { cx.font = `800 ${p}px ${FUENTE}`; return cx.measureText(t).width; };
  // armados posibles: cada uno da sus rectángulos para un tamaño de letra y un centro vertical
  const armados = [];
  if (tipo === "instagram") {
    const u = renglones[0];
    armados.push({ nombre: "lado", rects: (p, y) => { const w = anchoDe(p, u) + p * 1.25, x0 = c - w / 2;
      return [[x0, y - p * 0.55, x0 + w, y + p * 0.55]]; } });
    armados.push({ nombre: "arriba", rects: (p, y) => { const w = anchoDe(p, u), i = p * 1.5;
      return [[c - i / 2, y - p * 0.55 - i / 2, c + i / 2, y - p * 0.55 + i / 2], [c - w / 2, y + p * 0.85 - p * 0.45, c + w / 2, y + p * 0.85 + p * 0.45]]; } });
  } else {
    const n = renglones.length, paso = 1.2;
    armados.push({ nombre: "texto", rects: (p, y) => renglones.map((t, k) => { const w = anchoDe(p, t), yk = y + (k - (n - 1) / 2) * paso * p;
      return [c - w / 2, yk - p * 0.42, c + w / 2, yk + p * 0.42]; }) });
  }
  let mejor = null;
  for (const a of armados) for (const dy of [0, -0.04, 0.04, -0.08, 0.08, -0.12, 0.12]) {
    const y = c + dy * LADO;
    let p = 190;
    for (let i = 0; i < 60 && p > 8 && !entra(a.rects(p, y), caja, W, H); i++) p *= 0.95;
    if (p > 8 && entra(a.rects(p, y), caja, W, H) && (!mejor || p > mejor.p * 1.02)) mejor = { a, p, y };
  }
  if (!mejor) mejor = { a: armados[0], p: 8, y: c };
  const { p: px, y } = mejor;
  cx.fillStyle = tinta;
  cx.textBaseline = "middle";
  cx.font = `800 ${px}px ${FUENTE}`;
  if (mejor.a.nombre === "lado") {
    const w = anchoDe(px, renglones[0]), x0 = c - (w + px * 1.25) / 2, ico = px * 1.05;
    icono(cx, x0 + ico / 2, y, ico, tinta);
    cx.textAlign = "left";
    cx.fillText(renglones[0], x0 + px * 1.25, y);
  } else if (mejor.a.nombre === "arriba") {
    icono(cx, c, y - px * 0.55, px * 1.5, tinta);
    cx.textAlign = "center";
    cx.fillText(renglones[0], c, y + px * 0.85);
  } else {
    cx.textAlign = "center";
    const n = renglones.length;
    renglones.forEach((t, k) => cx.fillText(t, c, y + (k - (n - 1) / 2) * 1.2 * px));
  }
  const data = cx.getImageData(0, 0, LADO, LADO);
  return { canvas: cv, data, nombre: tipo === "instagram" ? "dorso-instagram" : "dorso-texto", texto: renglones.join(" / "),
    capFrac: (px * 0.72) / LADO, plano: true };
}

/** Aviso antes de descargar si a este tamaño el contacto no se lee (nunca se recortan letras). */
export function avisoLegible(gen, diamMm, tipo) {
  if (!gen) return "";
  const cap = gen.capFrac * diamMm * 0.92;          // el motor deja el dibujo adentro del aro
  if (cap >= CAP_MIN_MM) return "";
  return tipo === "instagram"
    ? "El usuario no entra a este tamaño. Probá una pieza más grande o acortá el texto."
    : "El texto no entra a este tamaño. Probá una pieza más grande o acortá el texto.";
}
