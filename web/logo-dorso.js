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

function ajustar(cx, texto, y, pxMax) {
  let px = pxMax;
  for (let i = 0; i < 40; i++) {
    cx.font = `800 ${px}px ${FUENTE}`;
    const w = cx.measureText(texto).width, h = px * 0.78;
    if (w <= cuerda(y, h)) break;
    px *= 0.94;
  }
  return px;
}

/**
 * dorsoContacto({ tipo: "instagram" | "texto", valor, fondo, tinta })
 * -> null si no hay nada que escribir, o { canvas, data, nombre, texto, capFrac }
 *    capFrac: alto de las mayúsculas como fracción del diámetro del disco (para avisar si no se lee).
 */
export async function dorsoContacto({ tipo, valor, fondo, tinta }) {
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

/** Aviso antes de descargar si a este tamaño el contacto no se lee (nunca se recortan letras). */
export function avisoLegible(gen, diamMm, tipo) {
  if (!gen) return "";
  const cap = gen.capFrac * diamMm * 0.92;          // el motor deja el dibujo adentro del aro
  if (cap >= CAP_MIN_MM) return "";
  return tipo === "instagram"
    ? "El usuario no entra a este tamaño. Probá una pieza más grande o acortá el texto."
    : "El texto no entra a este tamaño. Probá una pieza más grande o acortá el texto.";
}
