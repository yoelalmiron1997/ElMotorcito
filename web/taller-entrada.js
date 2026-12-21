// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// «Abrir en Taller 3D» desde un generador: copia lo que se ve (cada parte del modelo con su
// color) y, si el generador está conectado al taller, sus valores para volver a armarla. El
// generador no cambia ni se gasta ninguna descarga: el taller trabaja sobre esta copia.
import { escribir } from "./taller-almacen.js";
import { nuevoId } from "./taller-modelo.js";

/** Lee las partes del visor de un generador (en mm, Z hacia arriba, como el motor). */
export function partesDelVisor(viewer) {
  const out = [];
  for (const mesh of viewer.model.children) {
    if (!mesh.isMesh || !mesh.visible || mesh.name === "AGUA") continue;
    const g = mesh.geometry, pos = g.getAttribute("position");
    if (!pos || !g.index) continue;
    mesh.updateMatrix();
    const e = mesh.matrix.elements, v = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      v[i * 3] = e[0] * x + e[4] * y + e[8] * z + e[12];
      v[i * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
      v[i * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
    }
    out.push({ nombre: mesh.name || "PIEZA", color: "#" + mesh.material.color.getHexString(), malla: { v, t: new Uint32Array(g.index.array) } });
  }
  return out;
}

/**
 * Deja la copia para el taller y lo abre. datos: { herramienta, titulo, opts?, viewer }.
 * Devuelve la URL (los tests la usan sin navegar).
 */
export async function enviarAlTaller({ herramienta, titulo, opts = null, viewer, navegar = true }) {
  const partes = partesDelVisor(viewer);
  if (!partes.length) throw new Error("Todavía no hay una pieza armada para abrir en el taller.");
  const clave = nuevoId("e");
  await escribir("entradas", clave, { herramienta, titulo, opts, partes, creado: new Date().toISOString() });
  const url = "taller.html?entrada=" + encodeURIComponent(clave);
  if (navegar) location.href = url;
  return url;
}
