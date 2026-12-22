// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Impresoras sugeridas (única fuente de verdad para auth-ui.js y el App Shell) y preferencias
// locales de la persona: impresora elegida (tb-impresora) y últimos 3 generadores (tb-recientes).
import { HERRAMIENTAS } from "./herramientas.js";

export const IMPRESORAS = ["Bambu Lab A1 mini", "Bambu Lab A1", "Bambu Lab P1S", "Bambu Lab P1P", "Bambu Lab X1 Carbon", "Bambu Lab H2D",
  "Creality Ender 3 V3", "Creality Ender 3", "Creality K1", "Creality K1C", "Creality K2 Plus", "Prusa MK4S", "Prusa Mini+",
  "Prusa Core One", "Elegoo Neptune 4", "Anycubic Kobra 3", "Sovol SV06", "Flashforge Adventurer 5M", "Otra"];

const CLAVE_IMPRESORA = "tb-impresora";
const CLAVE_RECIENTES = "tb-recientes";
const MAX_IMPRESORA = 50;
const MAX_RECIENTES = 3;
const IDS_VALIDOS = new Set(HERRAMIENTAS.map((h) => h.id));

export function leerImpresoraLocal() {
  try {
    const v = localStorage.getItem(CLAVE_IMPRESORA);
    return typeof v === "string" ? v.trim().replace(/\s+/g, " ").slice(0, MAX_IMPRESORA) : "";
  } catch {
    return "";
  }
}

export function guardarImpresoraLocal(nombre) {
  const limpia = String(nombre ?? "").trim().replace(/\s+/g, " ").slice(0, MAX_IMPRESORA);
  try {
    if (limpia) localStorage.setItem(CLAVE_IMPRESORA, limpia);
    else localStorage.removeItem(CLAVE_IMPRESORA);
  } catch { /* sin almacenamiento */ }
  return limpia;
}

export function leerRecientes() {
  try {
    const crudo = JSON.parse(localStorage.getItem(CLAVE_RECIENTES) || "[]");
    if (!Array.isArray(crudo)) return [];
    const vistos = new Set();
    const salida = [];
    for (const item of crudo) {
      if (!item || typeof item !== "object" || !IDS_VALIDOS.has(item.id) || vistos.has(item.id)) continue;
      vistos.add(item.id);
      salida.push({ id: item.id, ts: Number.isFinite(item.ts) ? item.ts : 0 });
      if (salida.length >= MAX_RECIENTES) break;
    }
    return salida;
  } catch {
    return [];
  }
}

export function registrarReciente(id) {
  if (!IDS_VALIDOS.has(id)) return leerRecientes();
  const lista = [{ id, ts: Date.now() }, ...leerRecientes().filter((r) => r.id !== id)].slice(0, MAX_RECIENTES);
  try { localStorage.setItem(CLAVE_RECIENTES, JSON.stringify(lista)); } catch { /* sin almacenamiento */ }
  return lista;
}
