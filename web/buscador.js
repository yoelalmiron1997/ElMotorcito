// -*- coding: utf-8 -*-
// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Buscador del catálogo ("¿Qué querés crear?"). Sin dependencias y sin red: todo en el navegador.
//   · normaliza mayúsculas, espacios, tildes y signos;
//   · lleva cada palabra a su singular ("llaveros" → "llavero", "flores" → "flor");
//   · ignora conectores ("con", "de", "para"…);
//   · ordena: título o alias exacto primero, después las que tienen todas las palabras en el
//     título o un alias, y por último las que las tienen en cualquier lado (descripción…);
//   · aparte, las sugerencias: herramientas que sirven para lo que se busca ("empresa",
//     "souvenir"…) sin que la palabra esté en ellas.
// Lo usa home.js; los tests lo llaman con window.__buscador.

const CONECTORES = new Set(["con", "de", "del", "la", "el", "los", "las", "para", "un", "una", "unos", "unas",
  "y", "o", "a", "al", "en", "mi", "mis", "tu", "tus", "su", "sus", "que", "por", "quiero", "hacer", "crear"]);

export function normalizar(s) {
  return String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9ñ@.\s-]/g, " ").replace(/[.\-@]/g, " ").replace(/\s+/g, " ").trim();
}

// singular aproximado del castellano: alcanza para el catálogo (no es un lematizador)
export function singular(w) {
  if (w.length <= 3 || !/s$/.test(w) || /ss$/.test(w)) return w;
  if (/ces$/.test(w)) return w.slice(0, -3) + "z";                       // luces → luz
  if (/[aeiou][lrndzjy]es$/.test(w)) return w.slice(0, -2);               // flores → flor, panes → pan
  return w.slice(0, -1);                                                   // llaveros → llavero, mates → mate
}

export const palabras = (s) => normalizar(s).split(" ").filter((w) => w && !CONECTORES.has(w)).map(singular);
const frase = (s) => palabras(s).join(" ");

/** Índice de una herramienta: textos normalizados por campo. */
export function indexar(h, extras = {}) {
  const titulos = [h.nombre, h.corto, h.producto, ...(h.alias || [])].filter(Boolean);
  return {
    id: h.id, h,
    titulos: titulos.map(frase),
    tituloPalabras: new Set(titulos.flatMap(palabras)),
    todo: new Set([...titulos, h.descripcion, ...(h.personaliza || []), ...(extras.necesidades || [])].flatMap(palabras)),
    intenciones: (h.intenciones || []).map(frase),
    necesidades: h.necesidades || [],
  };
}

// cada palabra buscada tiene que estar (o ser el comienzo de una palabra, desde 3 letras)
function contiene(conjunto, w) {
  if (conjunto.has(w)) return true;
  if (w.length < 3) return false;
  for (const x of conjunto) if (x.startsWith(w)) return true;
  return false;
}

function puntaje(ix, ws, q) {
  if (!ws.length) return 1;
  if (ix.titulos.includes(q)) return 100;
  if (ws.every((w) => contiene(ix.tituloPalabras, w))) return 60 + ws.length;
  if (ws.every((w) => contiene(ix.todo, w))) return 20 + ws.length;
  return 0;
}

/**
 * buscar(consulta, indices, filtro) -> { resultados, fuera, sugerencias }
 *   resultados: ids que coinciden y están en el filtro, ordenados (mejor primero);
 *   fuera: ids que coinciden pero el filtro los oculta;
 *   sugerencias: ids que no coinciden por texto pero sirven para lo buscado.
 */
export function buscar(consulta, indices, filtro = "todos") {
  const ws = palabras(consulta), q = ws.join(" ");
  const enFiltro = (ix) => filtro === "todos" || ix.necesidades.includes(filtro);
  const puntos = indices.map((ix, orden) => ({ ix, orden, p: puntaje(ix, ws, q) })).filter((x) => x.p > 0);
  puntos.sort((a, b) => b.p - a.p || a.orden - b.orden);
  const resultados = puntos.filter((x) => enFiltro(x.ix)).map((x) => x.ix.id);
  const fuera = puntos.filter((x) => !enFiltro(x.ix)).map((x) => x.ix.id);
  const ya = new Set(puntos.map((x) => x.ix.id));
  const sugerencias = !ws.length ? [] : indices.filter((ix) => !ya.has(ix.id) && ix.intenciones.some((t) =>
    t === q || ws.every((w) => t.split(" ").some((x) => x === w || (w.length >= 4 && x.startsWith(w)))))).map((ix) => ix.id);
  return { resultados, fuera, sugerencias, palabras: ws };
}
