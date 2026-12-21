// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: volver a armar una pieza con el motor de su generador (el mismo worker que usa
// la página del generador). Solo los generadores conectados acá: el taller sabe qué parte de
// su resultado es cada pieza y qué valor cambia el texto.
//
// CONECTADOS[herramienta] = { worker, texto: { campo, fuente, alto } | null, partes: {NOMBRE: rol} }
export const CONECTADOS = {
  llaveros: {
    worker: "llaveros-worker.js",
    // en el llavero, el texto es el nombre (uno solo en el taller) y la base es el llavero
    texto: { campo: "nombres", fuente: "fuente", alto: "alto", max: 24 },
    partes: { LETRAS: "texto", LLAVERO: "base" },
  },
};

const workers = new Map();
function motor(h) {
  const C = CONECTADOS[h];
  if (!C) throw new Error("Este generador no se puede volver a armar desde el taller.");
  if (!workers.has(h)) {
    const w = new Worker(C.worker);
    const pend = new Map();
    let n = 0;
    w.onmessage = (e) => {
      const m = e.data, p = m && m.id && pend.get(m.id);
      if (!p) return;
      pend.delete(m.id);
      if (m.ok) p.res(m.result); else p.rej(new Error(m.error));
    };
    w.onerror = (e) => { for (const p of pend.values()) p.rej(new Error(e.message || "El motor se detuvo")); pend.clear(); workers.delete(h); };
    const llamar = (type, payload = {}) => new Promise((res, rej) => { const id = "t" + ++n; pend.set(id, { res, rej }); w.postMessage({ id, type, ...payload }); });
    const listo = llamar("init");
    workers.set(h, { w, llamar, listo });
  }
  return workers.get(h);
}

/** Vuelve a armar con otros valores: { partes: [{ nombre, malla }], resumen }. */
export async function rearmar(herramienta, opts) {
  const m = motor(herramienta);
  await m.listo;
  const r = await m.llamar("build", { opts });
  if (r.summary && r.summary.valid === false) {
    const err = (r.summary.errors || []).join(" ") || "El generador no pudo armar la pieza con esos valores.";
    throw new Error(err);
  }
  return {
    resumen: r.summary,
    partes: r.parts.map((p) => ({ nombre: p.name, malla: { v: new Float32Array(p.positions), t: new Uint32Array(p.indices) } })),
  };
}

export const rolDe = (herramienta, parte) => CONECTADOS[herramienta]?.partes?.[parte] || null;
export const textoDe = (herramienta) => CONECTADOS[herramienta]?.texto || null;
