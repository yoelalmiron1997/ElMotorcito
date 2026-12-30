// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
/** Configuración de Tailwind v3 (diseño 075, decisión D2).
 *  Sin preflight ni CDN: los colores, radios y fuentes salen exclusivamente de web/tokens.css.
 *  No usar modificadores de opacidad /NN sobre var(--color-*); para tintes usar color-mix en
 *  tools/tailwind/input.css. */
/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["selector", '[data-theme="dark"]'],
  corePlugins: { preflight: false },
  content: [
    "./web/index.html",
    "./web/herramientas.html",
    "./web/inicio.js",
    "./web/colecciones.html",
    "./web/makes.html",
    "./web/calidad/index.html",
    "./web/shell.js",
    "./web/home.js",
    "./web/colecciones-pagina.js",
    "./web/makes-pagina.js",
    "./web/makes-feedback-rail.js",
    "./web/calidad/calidad.js",
  ],
  theme: {
    colors: {
      transparent: "transparent",
      current: "currentColor",
      inherit: "inherit",
      canvas: "var(--color-canvas)",
      panel: "var(--color-panel)",
      input: "var(--color-input)",
      hover: "var(--color-hover)",
      border: "var(--color-border)",
      text: "var(--color-text)",
      "text-muted": "var(--color-text-muted)",
      primary: "var(--color-primary)",
      "primary-hover": "var(--color-primary-hover)",
      "primary-pressed": "var(--color-primary-pressed)",
      "on-primary": "var(--color-on-primary)",
      "primary-text": "var(--color-primary-text)",
      focus: "var(--color-focus)",
      success: "var(--color-success)",
      warning: "var(--color-warning)",
      error: "var(--color-error)",
      info: "var(--color-info)",
      "on-status": "var(--color-on-status)",
      "success-text": "var(--color-success-text)",
      "warning-text": "var(--color-warning-text)",
      "error-text": "var(--color-error-text)",
      "info-text": "var(--color-info-text)",
    },
    borderRadius: {
      none: "0",
      DEFAULT: "var(--radius-sm)",
      sm: "var(--radius-sm)",
      md: "var(--radius-md)",
      lg: "var(--radius-lg)",
      full: "var(--radius-full)",
    },
    fontFamily: {
      ui: "var(--font-ui)",
      mono: "var(--font-mono)",
    },
  },
};
