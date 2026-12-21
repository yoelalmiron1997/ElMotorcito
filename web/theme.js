// © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados.
// Modo claro u oscuro: un botón en el encabezado de todas las páginas, recordado por navegador.
// Quien nunca lo tocó ve el tema de su dispositivo: lo resuelve el script del <head> antes de
// pintar y deja siempre data-theme en "light" o "dark".
import { t, onLang } from "./i18n.js";

const KEY = "tb-tema";
const ICON = {
  dark: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.5 14.6A8 8 0 0 1 9.4 4.5a8 8 0 1 0 10.1 10.1z" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
  light: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" stroke="currentColor" stroke-width="1.6"/></svg>',
};

// "light" o "dark": el que dejó el script del <head> (lo guardado, o el del dispositivo)
export function getTheme() {
  const t = document.documentElement.dataset.theme;
  if (t === "light" || t === "dark") return t;
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

// la barra del navegador toma el fondo (canvas) del tema elegido, no el del dispositivo
function pintarThemeColor() {
  const c = getComputedStyle(document.documentElement).getPropertyValue("--color-canvas").trim();
  if (c) document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute("content", c));
}

export function setTheme(t) {
  t = t === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  pintarThemeColor();
  try { localStorage.setItem(KEY, t); } catch (e) { /* sin almacenamiento: sólo esta vez */ }
  document.dispatchEvent(new CustomEvent("tema", { detail: t }));
}

// un solo botón: muestra la luna en oscuro y el sol en claro; cada toque cambia
export function mountTheme(host) {
  if (!host) return;
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "tema-btn";
  btn.dataset.testid = "btn-tema";
  const pintar = () => {
    const th = getTheme();
    btn.dataset.tema = th;
    btn.innerHTML = ICON[th];
    const actual = t(th === "dark" ? "theme.dark" : "theme.light").toLowerCase();
    const otro = t(th === "dark" ? "theme.light" : "theme.dark").toLowerCase();
    btn.setAttribute("aria-label", t("theme.aria", { actual, otro }));
    btn.title = t("theme.title", { otro });
  };
  btn.addEventListener("click", () => setTheme(getTheme() === "dark" ? "light" : "dark"));
  document.addEventListener("tema", pintar);
  onLang(pintar);
  pintar();
  host.prepend(btn);
}
