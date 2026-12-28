// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: el proyecto (la mesa) y su historial.
//
// El proyecto es JSON con versión de formato: alcanza para reconstruir la escena al reabrirlo.
// La geometría va aparte, por clave (taller-almacen.js); las piezas de un generador guardan
// además la herramienta y sus valores, para volver a armarlas.
//
// objeto: { id, nombre, tipo: "generador"|"malla"|"forma"|"texto", malla (clave),
//   origen: { herramienta, opts, parte, fuente, titulo } | { archivo, formato, bytes },
//   forma: { tipo, medidas }, texto: { valor, fuente, alto, grosor },
//   modo: "solido"|"hueco", destino, color, pos [mm], rot [grados], esc,
//   visible, bloqueado, grupo, apoyo: { sobre, revisar }, ops: [{ id, tipo: "corte", forma, medidas, M }] }
import { PLA_BASIC } from "./ams.js";

export const FORMATO = "motorcito-taller";
export const VERSION_FORMATO = 1;

let n = 0;
export const nuevoId = (p = "o") => `${p}${Date.now().toString(36)}${(++n).toString(36)}${Math.random().toString(36).slice(2, 5)}`;

export function proyectoVacio(nombre = "Mesa sin nombre") {
  const ahora = new Date().toISOString();
  return { formato: FORMATO, version: VERSION_FORMATO, id: nuevoId("p"), nombre, creado: ahora, editado: ahora,
    objetos: [], grupos: [], ajuste: 1, notas: [] };
}

export function nuevoObjeto(datos) {
  return { visible: true, bloqueado: false, grupo: null, apoyo: null, ops: [], modo: "solido", destino: null,
    pos: [0, 0, 0], rot: [0, 0, 0], esc: [1, 1, 1], color: COLOR_PIEZA, ...datos, id: datos.id || nuevoId() };
}

export function validarProyecto(p) {
  if (!p || p.formato !== FORMATO) throw new Error("No es un proyecto del Taller 3D.");
  if (!(p.version >= 1)) throw new Error("Proyecto sin versión.");
  if (p.version > VERSION_FORMATO) throw new Error("El proyecto es de una versión más nueva del taller: actualizá la página.");
  if (!Array.isArray(p.objetos)) throw new Error("Proyecto dañado: faltan las piezas.");
  for (const o of p.objetos) {
    if (!o.id || !Array.isArray(o.pos) || !Array.isArray(o.rot) || !Array.isArray(o.esc)) throw new Error("Proyecto dañado: una pieza no tiene ubicación.");
  }
  return p;
}

const clonar = (x) => JSON.parse(JSON.stringify(x));

// Historial: cada acción confirmada (un arrastre terminado, un valor escrito, agregar, cortar…)
// es un paso. Deshacer y rehacer cambian el proyecto entero (sin la geometría, que no cambia).
export class Historial {
  constructor(limite = 120) { this.pasos = []; this.pos = -1; this.limite = limite; }
  reiniciar(p) { this.pasos = [{ p: clonar(p), etiqueta: "inicio" }]; this.pos = 0; }
  registrar(p, etiqueta) {
    const s = JSON.stringify(p);
    if (this.pos >= 0 && JSON.stringify(this.pasos[this.pos].p) === s) return false;
    this.pasos = this.pasos.slice(0, this.pos + 1);
    this.pasos.push({ p: JSON.parse(s), etiqueta });
    if (this.pasos.length > this.limite) this.pasos.shift();
    this.pos = this.pasos.length - 1;
    return true;
  }
  get puedeDeshacer() { return this.pos > 0; }
  get puedeRehacer() { return this.pos < this.pasos.length - 1; }
  deshacer() { if (!this.puedeDeshacer) return null; this.pos--; return { p: clonar(this.pasos[this.pos].p), etiqueta: this.pasos[this.pos + 1].etiqueta }; }
  rehacer() { if (!this.puedeRehacer) return null; this.pos++; return { p: clonar(this.pasos[this.pos].p), etiqueta: this.pasos[this.pos].etiqueta }; }
}

// las piezas nuevas toman bobinas PLA Basic (los colores reales del filamento, de ams.js), sin
// repetir mientras haya
const ORDEN = ["Azul cobalto", "Beige", "Naranja", "Amarillo girasol", "Verde Bambu", "Violeta", "Rojo", "Negro", "Cian", "Blanco jade"];
export const PALETA = ORDEN.map((n) => PLA_BASIC.find((x) => x[0] === n)[1].toLowerCase());
export const COLOR_PIEZA = PALETA[1];
export function colorLibre(p) {
  const usados = new Set(p.objetos.map((o) => o.color));
  return PALETA.find((c) => !usados.has(c)) || PALETA[p.objetos.length % PALETA.length];
}
