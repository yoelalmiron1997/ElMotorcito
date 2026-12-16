// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados.
// "Mi AMS": qué bobina hay en cada ranura (A1 a A4) del AMS / AMS lite. Se carga una vez y queda
// guardado en el navegador. Cada color del dibujo se imprime con una ranura, y el 3MF pone cada
// parte en el filamento con ese mismo número: al sincronizar el AMS en Bambu Studio u Orca (con
// "Sobrescribir", que ordena los filamentos A1, A2, A3, A4, o con "Cartografía") cada parte cae en
// su bobina sin tocar nada.
// Los colores de la lista son los de PLA Basic de Bambu Lab (tabla de la tienda): son colores de la
// pieza, no de la interfaz.

export const PLA_BASIC = [
  ["Blanco jade", "#FFFFFF"], ["Negro", "#000000"], ["Gris claro", "#D1D3D5"], ["Gris", "#8E9089"],
  ["Gris oscuro", "#545454"], ["Plata", "#A6A9AA"], ["Beige", "#F7E6DE"], ["Dorado", "#E4BD68"],
  ["Bronce", "#847D48"], ["Marrón", "#9D432C"], ["Marrón cacao", "#6F5034"], ["Bordó", "#9D2235"],
  ["Rojo", "#C12E1F"], ["Magenta", "#EC008C"], ["Rosa", "#F55A74"], ["Naranja", "#FF6A13"],
  ["Naranja calabaza", "#FF9016"], ["Amarillo girasol", "#FEC600"], ["Amarillo", "#F4EE2A"],
  ["Verde lima", "#BECF00"], ["Verde Bambu", "#00AE42"], ["Verde muérdago", "#3F8E43"],
  ["Turquesa", "#00B1B7"], ["Cian", "#0086D6"], ["Azul cobalto", "#0056B8"], ["Azul", "#0A2989"],
  ["Violeta", "#5E43B7"], ["Violeta índigo", "#482960"], ["Gris azulado", "#5B6579"],
];
export const RANURAS = 4;
const CLAVE = "motorcito-ams";
const DEFECTO = ["Blanco jade", "Negro", "Rojo", "Azul"];

const deLista = (nombre) => { const c = PLA_BASIC.find((x) => x[0] === nombre); return { nombre: c[0], color: c[1] }; };
const esColor = (c) => typeof c === "string" && /^#[0-9a-fA-F]{6}$/.test(c);

export function nombreDe(color) {
  const c = PLA_BASIC.find((x) => x[1].toLowerCase() === String(color).toLowerCase());
  return c ? c[0] : "Otro color";
}

export function cargarAms() {
  let g = null;
  try { g = JSON.parse(localStorage.getItem(CLAVE) || "null"); } catch { g = null; }
  return Array.from({ length: RANURAS }, (_, i) => {
    const r = Array.isArray(g) ? g[i] : null;
    return r && esColor(r.color) ? { color: r.color.toUpperCase(), nombre: nombreDe(r.color) } : deLista(DEFECTO[i]);
  });
}
export function guardarAms(ams) {
  try { localStorage.setItem(CLAVE, JSON.stringify(ams.map((r) => ({ color: r.color })))); } catch { /* modo privado: solo esta vez */ }
}

const aRGB = (h) => [1, 3, 5].map((o) => parseInt(h.substr(o, 2), 16));
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

// a cada color del dibujo (pal: [[r,g,b]...]) la ranura del AMS más parecida, sin repetir mientras
// alcancen las ranuras: primero los pares más parecidos. Devuelve un número de ranura (1..4) por color.
export function asignar(pal, ams) {
  const pares = [];
  pal.forEach((c, ci) => ams.forEach((r, ri) => pares.push([dist(c, aRGB(r.color)), ci, ri])));
  pares.sort((a, b) => a[0] - b[0]);
  const out = pal.map(() => 0), usada = new Set();
  for (const [, ci, ri] of pares) if (!out[ci] && !usada.has(ri)) { out[ci] = ri + 1; usada.add(ri); }
  for (let ci = 0; ci < pal.length; ci++) if (!out[ci]) {   // más colores que ranuras: la más parecida
    let b = 0; ams.forEach((r, ri) => { if (dist(pal[ci], aRGB(r.color)) < dist(pal[ci], aRGB(ams[b].color))) b = ri; });
    out[ci] = b + 1;
  }
  return out;
}
