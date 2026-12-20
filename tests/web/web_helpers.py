# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Ayudas de los tests e2e."""
import json
READY_MS = 180_000


def open_app(browser, base_url, viewport=(1360, 900), role=None, path="macetas.html", users=None, color_scheme=None, locale="es-AR"):
    """Abre el generador. role = None (simula la web sin cuentas configuradas, descarga
    libre) o "visitante" / "usuario" / "pro" / "admin" con un login simulado (sólo localhost).
    color_scheme ("light" / "dark") es el tema del dispositivo; sin él, el que traiga el navegador."""
    opciones = {"color_scheme": color_scheme} if color_scheme else {}
    if locale:
        opciones["locale"] = locale
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                              accept_downloads=True, **opciones)
    if True:
        mock = {"role": role or "sin-cuentas", "email": "%s@eden3d.test" % role}
        if users:
            mock["users"] = users
        ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(mock))
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append(str(e)))
    page.goto(base_url + path)
    if path == "macetas.html":
        page.wait_for_function("window.__eden && window.__eden.builds >= 1 && !window.__eden.busy",
                               timeout=READY_MS)
    return page


def wait_build(page, before):
    page.wait_for_function("(n) => window.__eden.builds > n && !window.__eden.busy", arg=before,
                           timeout=READY_MS)


def open_mate(browser, base_url, viewport=(1360, 900), role="sin-cuentas", locale="es-AR"):
    """Abre mate.html (Mate con hueco) y espera el primer mate."""
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                              accept_downloads=True, locale=locale)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(
        {"role": role, "email": "%s@eden3d.test" % role}))
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append(str(e)))
    page.goto(base_url + "mate.html")
    page.wait_for_function("window.__mate && window.__mate.builds >= 1 && !window.__mate.busy",
                           timeout=READY_MS)
    return page


def wait_mate(page, before):
    page.wait_for_function("(n) => window.__mate.builds > n && !window.__mate.busy", arg=before,
                           timeout=READY_MS)


def open_sopa(browser, base_url, viewport=(1360, 900), locale="es-AR"):
    """Abre sopa.html (Sopa de letras 3D) y espera la primera sopa."""
    ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]},
                              accept_downloads=True, locale=locale)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append(str(e)))
    page.goto(base_url + "sopa.html")
    page.wait_for_function("window.__sopa && window.__sopa.builds >= 1 && !window.__sopa.busy",
                           timeout=READY_MS)
    return page


def wait_sopa(page, before):
    page.wait_for_function("(n) => window.__sopa.builds > n && !window.__sopa.busy", arg=before,
                           timeout=READY_MS)


# Contraste de todo texto visible dentro de `raiz` (un selector o un elemento): el color del texto contra el fondo
# que se ve (se compone con los fondos de los ancestros y su opacidad; los degradés suaves se leen por lo que
# tienen debajo). Mide también el texto de ejemplo de los campos vacíos (placeholder) y el de los dibujos SVG
# (fill). Deja afuera las <option> (las dibuja el sistema), lo que no se ve y lo que solo lee un lector de pantalla
# (.tb-sr). Lo deshabilitado se mide, salvo que se pida otra cosa: el argumento puede ser [raiz, True] para dejarlo
# afuera, como WCAG (lo hace test_contraste_paginas). Devuelve {min, peor, n, bajos}.
CONTRASTE = """(arg) => {
  const raiz = Array.isArray(arg) ? arg[0] : arg, sinDeshabilitados = Array.isArray(arg) && arg[1];
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const fondo = (el) => { const capas = [];
    for (let e = el; e; e = e.parentElement) { const a = rgba(getComputedStyle(e).backgroundColor); if (a[3] > 0) capas.push(a);
      if (a[3] === 1) break; }
    let base = [255, 255, 255]; for (const a of capas.reverse()) base = base.map((v, i) => a[i] * a[3] + v * (1 - a[3]));
    return base; };
  const opacidad = (el) => { let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const r = raiz instanceof Element ? raiz : document.querySelector(raiz);
  const pone = (e) => e.matches('input, textarea') && e.placeholder && !e.value;
  const els = [r, ...r.querySelectorAll('*')].filter((e) => ([...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) || pone(e))
    && e.getClientRects().length && !e.closest('.tb-sr, [hidden], option, optgroup, script, style, canvas' + (sinDeshabilitados ? ', :disabled' : ''))
    && getComputedStyle(e).visibility !== 'hidden');
  let min = 99, peor = ''; const bajos = [];
  for (const e of els) {
    const cs = getComputedStyle(e), ph = pone(e) ? getComputedStyle(e, '::placeholder') : null;
    const c = rgba(ph ? ph.color : e instanceof SVGElement ? cs.fill : cs.color);
    const o = (ph ? +ph.opacity : e instanceof SVGElement ? +cs.fillOpacity : 1) * opacidad(e);
    const f = fondo(e); const t = c.map((v, i) => i < 3 ? v * c[3] * o + f[i] * (1 - c[3] * o) : v);
    const a = lum(t), b = lum(f); const k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    const que = e.tagName.toLowerCase() + '.' + String(e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className)
      + ' | ' + (e.textContent.trim() || e.placeholder || '').slice(0, 30);
    if (k < min) { min = k; peor = que; }
    if (k < 4.5 && bajos.length < 6) bajos.push([que, Math.round(k * 100) / 100]); }
  return { min, peor, n: els.length, bajos };
}"""
