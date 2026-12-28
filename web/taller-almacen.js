// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: lo que se guarda en este dispositivo (IndexedDB).
//   proyectos  — cada mesa: su JSON (formato versionado) y cuándo se escribió
//   mallas     — las geometrías, por clave (un proyecto se reabre sin enlaces temporales)
//   piezas     — "Mi colección" del taller: piezas 3D y proyectos copiados, con carpeta
//   entradas   — lo que un generador le pasa al taller ("Abrir en Taller 3D"), de un solo uso
// Guardado quiere decir que la escritura terminó (la transacción se confirmó).
const DB = "motorcito-taller";
const VERSION = 1;
let abierta = null;

function abrir() {
  if (abierta) return abierta;
  abierta = new Promise((res, rej) => {
    if (typeof indexedDB === "undefined") { rej(new Error("Este navegador no guarda datos locales.")); return; }
    const r = indexedDB.open(DB, VERSION);
    r.onupgradeneeded = () => {
      const db = r.result;
      for (const s of ["proyectos", "mallas", "piezas", "entradas"]) if (!db.objectStoreNames.contains(s)) db.createObjectStore(s);
    };
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error || new Error("No se pudo abrir el almacenamiento local."));
    r.onblocked = () => rej(new Error("El almacenamiento local está ocupado por otra pestaña."));
  });
  abierta.catch(() => { abierta = null; });
  return abierta;
}

async function tx(store, modo, fn) {
  const db = await abrir();
  return new Promise((res, rej) => {
    const t = db.transaction(store, modo);
    const s = t.objectStore(store);
    let out;
    const r = fn(s);
    if (r && "onsuccess" in r) r.onsuccess = () => { out = r.result; };
    t.oncomplete = () => res(out);                 // confirmada
    t.onerror = () => rej(t.error || new Error("No se pudo guardar."));
    t.onabort = () => rej(t.error || new Error("Se canceló el guardado (¿sin espacio?)."));
  });
}

export const leer = (store, clave) => tx(store, "readonly", (s) => s.get(clave));
export const escribir = (store, clave, valor) => tx(store, "readwrite", (s) => s.put(valor, clave));
export const borrar = (store, clave) => tx(store, "readwrite", (s) => s.delete(clave));
export async function todos(store) {
  const db = await abrir();
  return new Promise((res, rej) => {
    const out = [];
    const t = db.transaction(store, "readonly");
    const r = t.objectStore(store).openCursor();
    r.onsuccess = () => { const c = r.result; if (c) { out.push({ clave: c.key, valor: c.value }); c.continue(); } };
    t.oncomplete = () => res(out);
    t.onerror = () => rej(t.error);
  });
}

// claves de malla: contenido → la misma malla se guarda una sola vez
export async function claveDeMalla(m) {
  const bytes = new Uint8Array(m.v.byteLength + m.t.byteLength);
  bytes.set(new Uint8Array(m.v.buffer, m.v.byteOffset, m.v.byteLength), 0);
  bytes.set(new Uint8Array(m.t.buffer, m.t.byteOffset, m.t.byteLength), m.v.byteLength);
  if (crypto?.subtle) {
    const h = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
    return "m-" + [...h.slice(0, 12)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  let h = 2166136261;
  for (let i = 0; i < bytes.length; i++) { h ^= bytes[i]; h = Math.imul(h, 16777619); }
  return "m-" + (h >>> 0).toString(16) + "-" + bytes.length;
}

export async function guardarMalla(m) {
  const clave = await claveDeMalla(m);
  if (!(await leer("mallas", clave))) await escribir("mallas", clave, { v: m.v.slice(), t: m.t.slice() });
  return clave;
}
export async function leerMalla(clave) {
  const m = await leer("mallas", clave);
  if (!m) return null;
  return { v: new Float32Array(m.v), t: new Uint32Array(m.t) };
}
