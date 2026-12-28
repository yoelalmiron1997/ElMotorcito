// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: el resultado final. Sale siempre de la geometría original de cada pieza (nunca de
// la vista liviana), con su ubicación y sus cortes de la última revisión confirmada. La grilla,
// los controles, las vistas previas y las formas en modo Hueco no van al archivo.
import * as G from "./taller-geo.js";
import { zip } from "./logo-motor.js";
import { nombreDe } from "./ams.js";

/** La malla con sus cortes, en coordenadas de la pieza. Con info=true devuelve también los avisos. */
export function resolverFinal(base, ops, info = false) {
  let m = base, ultimo = null;
  for (const op of ops || []) {
    if (op.tipo !== "corte") continue;
    const C = G.aplicar(G.forma(op.forma, op.medidas), op.M);
    ultimo = G.cortar(m, C);
    m = ultimo.malla;
  }
  return info ? { ...(ultimo || { toca: false, pasante: false, retirado: 0 }), malla: m } : m;
}

/** Lo que va al archivo y lo que conviene revisar antes. */
export function revisarExportacion(p, { mallaFinal, objeto }) {
  const objetos = [], avisos = [];
  for (const o of p.objetos) {
    if (o.modo === "hueco") { avisos.push({ tipo: "hole_left", nombre: o.nombre }); continue; }
    if (o.visible === false) { avisos.push({ tipo: "hidden", nombre: o.nombre }); continue; }
    const m = mallaFinal(o);
    if (!m) { avisos.push({ tipo: "missing", nombre: o.nombre }); continue; }
    const mundo = G.aplicar(m, G.matriz(o.pos, o.rot, o.esc));
    const B = G.caja(mundo);
    objetos.push({ id: o.id, nombre: o.nombre, color: o.color, malla: mundo, tam: B.tam, min: B.min, max: B.max });
    if (B.min[2] < -0.05) avisos.push({ tipo: "below", nombre: o.nombre, mm: (-B.min[2]).toFixed(1) });
    if (o.apoyo?.revisar) avisos.push({ tipo: "rest_review", nombre: o.nombre });
  }
  // piezas en el aire: ni en la mesa ni tocando otra
  for (const a of objetos) {
    if (a.min[2] <= 0.05) continue;
    const toca = objetos.some((b) => b !== a && b.min.every((x, k) => x <= a.max[k] + 0.15) && a.min.every((x, k) => x <= b.max[k] + 0.15));
    if (!toca) avisos.push({ tipo: "floating", nombre: a.nombre, mm: a.min[2].toFixed(1) });
  }
  const min = [0, 1, 2].map((k) => Math.min(...objetos.map((o) => o.min[k]))), max = [0, 1, 2].map((k) => Math.max(...objetos.map((o) => o.max[k])));
  const tam = objetos.length ? max.map((x, k) => x - min[k]) : [0, 0, 0];
  if (tam[0] > 256 || tam[1] > 256 || tam[2] > 256) avisos.push({ tipo: "too_big", mm: Math.max(...tam).toFixed(0) });
  return { objetos, avisos, tam, min };
}

// si hay más colores que bobinas: el color menos usado pasa al más parecido (con confirmación)
export function sugerirColores(objetos, ams) {
  const uso = new Map();
  for (const o of objetos) uso.set(o.color, (uso.get(o.color) || 0) + Math.abs(G.volumen(o.malla)));
  if (uso.size <= ams) return null;
  const canales = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const d = (a, b) => { const x = canales(a), y = canales(b); return (x[0] - y[0]) ** 2 + (x[1] - y[1]) ** 2 + (x[2] - y[2]) ** 2; };
  const menos = [...uso.entries()].sort((a, b) => a[1] - b[1])[0][0];
  const otro = [...uso.keys()].filter((c) => c !== menos).sort((a, b) => d(menos, a) - d(menos, b))[0];
  const deA = objetos.find((o) => o.color === otro)?.nombre || nombreDe(otro);
  const para = objetos.filter((o) => o.color === menos).map((o) => o.nombre).join(", ");
  return { colores: uso.size, ams, a: otro, b: menos, deA, para };
}

const limpio = (s) => String(s || "taller").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\w-]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40) || "taller";

function modelo3MF(objetos, colores, titulo) {
  const NS = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"';
  // todo junto se centra en la cama de 256 mm, apoyado en z = 0 (como lo dejaste en la mesa)
  const B = G.caja(G.fusionar(objetos.map((o) => o.malla)));
  const dx = 128 - (B.min[0] + B.max[0]) / 2, dy = 128 - (B.min[1] + B.max[1]) / 2, dz = -Math.min(0, B.min[2]);
  const res = [], items = [];
  objetos.forEach((o, i) => {
    const id = i + 1, v = o.malla.v, t = o.malla.t, out = [`<object id="${id}" name="${esc(o.nombre)}" type="model"><mesh><vertices>`];
    for (let k = 0; k < v.length; k += 3) out.push(`<vertex x="${(v[k] + dx).toFixed(4)}" y="${(v[k + 1] + dy).toFixed(4)}" z="${(v[k + 2] + dz).toFixed(4)}"/>`);
    out.push("</vertices><triangles>");
    for (let k = 0; k < t.length; k += 3) out.push(`<triangle v1="${t[k]}" v2="${t[k + 1]}" v3="${t[k + 2]}"/>`);
    out.push("</triangles></mesh></object>");
    res.push(out.join(""));
    items.push(`<item objectid="${id}" printable="1"/>`);
  });
  const main = `<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="es-AR" ${NS}><metadata name="Application">El Motorcito Taller 3D</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><metadata name="Title">${esc(titulo)}</metadata><resources>${res.join("")}</resources><build>${items.join("")}</build></model>`;
  let cfg = `<?xml version="1.0" encoding="UTF-8"?>\n<config>\n`;
  objetos.forEach((o, i) => {
    cfg += `  <object id="${i + 1}">\n    <metadata key="name" value="${esc(o.nombre)}"/>\n    <metadata key="extruder" value="${colores.indexOf(o.color) + 1}"/>\n  </object>\n`;
  });
  cfg += `  <plate>\n    <metadata key="plater_id" value="1"/>\n${objetos.map((_, i) => `    <model_instance>\n      <metadata key="object_id" value="${i + 1}"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n`).join("")}  </plate>\n</config>\n`;
  return [
    ["[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>'],
    ["_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'],
    ["3D/3dmodel.model", main],
    ["Metadata/model_settings.config", cfg],
    // los colores elegidos, para quien abra el archivo (el laminador asigna un filamento por número)
    ["Metadata/el_motorcito_colores.txt", colores.map((c, i) => `Filamento ${i + 1}: ${nombreDe(c)} (${c})`).join("\n") + "\n"],
  ];
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function stl(m) {
  const nt = m.t.length / 3, buf = new ArrayBuffer(84 + nt * 50), dv = new DataView(buf);
  dv.setUint32(80, nt, true);
  for (let i = 0; i < nt; i++) {
    const o = 84 + i * 50;
    for (let j = 0; j < 3; j++) {
      const k = m.t[i * 3 + j] * 3;
      dv.setFloat32(o + 12 + j * 12, m.v[k], true); dv.setFloat32(o + 16 + j * 12, m.v[k + 1], true); dv.setFloat32(o + 20 + j * 12, m.v[k + 2], true);
    }
  }
  return new Uint8Array(buf);
}

/** { nombre, datos (Blob), piezas, colores } */
export async function exportarProyecto(p, { mallaFinal, objeto, formato = "3mf", nombre }) {
  const rev = revisarExportacion(p, { mallaFinal, objeto });
  if (!rev.objetos.length) throw new Error("No hay piezas para exportar.");
  for (const o of rev.objetos) if (!o.malla.t.length) throw new Error(`«${o.nombre}» quedó vacía.`);
  const colores = [...new Set(rev.objetos.map((o) => o.color))];
  const base = limpio(nombre);
  if (formato === "3mf") {
    return { nombre: base + ".3mf", datos: await zip(modelo3MF(rev.objetos, colores, nombre)), piezas: rev.objetos.length, colores };
  }
  // STL: un archivo por color (cada uno con todas las piezas de ese color, en su lugar)
  const dz = -Math.min(0, rev.min[2]);
  const archivos = colores.map((c, i) => {
    const m = G.fusionar(rev.objetos.filter((o) => o.color === c).map((o) => G.aplicar(o.malla, G.matriz([0, 0, dz]))));
    return [`${base}_${i + 1}_${limpio(nombreDe(c))}.stl`, stl(m)];
  });
  return { nombre: base + "_STL.zip", datos: await zip(archivos), piezas: rev.objetos.length, colores };
}
