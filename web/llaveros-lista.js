// -*- coding: utf-8 -*-
// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// La lista de nombres con su cantidad, igual que la lee el motor (engine/llavero_core.py, leer_nombres):
// "Lucas x3", "Lucas ×3", "Lucas *3", "3 x Lucas", "Lucas, 3" o "Lucas (3)"; un nombre por renglón o
// varios separados por coma. Sirve para mostrar la lista editable y el total al instante, sin esperar
// al motor, y para reescribir el texto cuando se cambia una cantidad.

const CANT = [/^(?<n>.+?)\s*[x×*]\s*(?<c>\d{1,3})$/i, /^(?<c>\d{1,3})\s*[x×*]\s*(?<n>.+)$/i,
  /^(?<n>.+?)\s*[,;:]\s*(?<c>\d{1,3})$/, /^(?<n>.+?)\s*\(\s*(?<c>\d{1,3})\s*\)$/];

export function leerNombres(texto) {
  const out = [];
  for (const crudo of String(texto ?? "").replace(/\r/g, "").split("\n")) {
    const r = crudo.split(/\s+/).filter(Boolean).join(" ");
    if (!r) continue;
    const partes = r.includes(",") && !/,\s*\d{1,3}$/.test(r) ? r.split(",").map((p) => p.trim()).filter(Boolean) : [r];
    for (const p of partes) {
      let nombre = p, cantidad = 1;
      for (const rx of CANT) {
        const m = p.match(rx);
        if (m) { nombre = m.groups.n.trim(); cantidad = +m.groups.c; break; }
      }
      if (nombre) out.push({ nombre, cantidad });
    }
  }
  return out;
}

export function escribirNombres(lista) {
  return lista.map((n) => (n.cantidad > 1 ? `${n.nombre} x${n.cantidad}` : n.nombre)).join("\n");
}

export function totales(lista) {
  return { nombres: lista.length, llaveros: lista.reduce((a, n) => a + n.cantidad, 0) };
}
