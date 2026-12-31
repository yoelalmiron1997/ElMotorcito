# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Las esquinas de la marca se ven bien (IDV-007; diseño 044, PR 8, decisión D7).

Mira lo que pinta el navegador, no solo el estilo: (1) el anillo de foco entero, en los dos temas, en los botones
principales, que antes llevaban un clip-path con la esquina cortada y lo recortaba; (2) los radios que calcula el
navegador; (3) que ningún texto quede metido en una esquina redondeada. Cada página se abre una vez; se corta el
motor y las fotos."""
import base64
import re

import pytest

SIN_FOTOS = re.compile(r"\.(webp|jpe?g|glb|hdr)(\?|$)")
SIN_MOTOR = re.compile(r"(worker\.js|/vendor/pyodide/|/py/|\.wasm)")
LG, MD, PILDORA = 12, 8, 9999

# lo que hay que ver: el anillo de foco (outline) a cada lado y siguiendo la curva de las cuatro esquinas
PUNTOS_DEL_ANILLO = """(selector) => {
  const e = document.querySelector(selector);
  if (!e) return null;
  if (e.disabled) e.disabled = false;      // "Generar" nace deshabilitado hasta que responde el motor: acá no se carga
  e.scrollIntoView({ block: 'center', behavior: 'instant' });
  e.focus();
  const cs = getComputedStyle(e), r = e.getBoundingClientRect();
  const rr = Math.min(parseFloat(cs.borderTopLeftRadius) || 0, r.width / 2, r.height / 2);
  const d = parseFloat(cs.outlineOffset) + parseFloat(cs.outlineWidth) / 2;      // el centro del anillo
  const k = .70710678, [l, t, rg, b] = [r.left, r.top, r.right, r.bottom], mx = (l + rg) / 2, my = (t + b) / 2;
  const esq = (cx, cy, sx, sy) => [cx + sx * (rr + d) * k, cy + sy * (rr + d) * k];
  return { ancho: parseFloat(cs.outlineWidth), visible: e.getClientRects().length > 0, foco: e.matches(':focus-visible'), color: cs.outlineColor, estilo: cs.outlineStyle,
    clip: cs.clipPath, rect: [r.left, r.top, r.width, r.height], radio: rr,
    puntos: { arriba: [mx, t - d], abajo: [mx, b + d], izquierda: [l - d, my], derecha: [rg + d, my],
      'arriba-izquierda': esq(l + rr, t + rr, -1, -1), 'arriba-derecha': esq(rg - rr, t + rr, 1, -1),
      'abajo-izquierda': esq(l + rr, b - rr, -1, 1), 'abajo-derecha': esq(rg - rr, b - rr, 1, 1) } };
}"""

# el color pintado más parecido al del anillo en el entorno de cada punto (3 x 3 píxeles), en una captura
PINTADO = r"""async ([b64, x0, y0, color, puntos]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0);
  const m = color.match(/\d+/g).map(Number), out = {};
  for (const [n, [x, y]] of Object.entries(puntos)) {
    let mejor = 999;
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      const p = cx.getImageData(Math.round(x - x0) + dx, Math.round(y - y0) + dy, 1, 1).data;
      mejor = Math.min(mejor, Math.max(Math.abs(p[0] - m[0]), Math.abs(p[1] - m[1]), Math.abs(p[2] - m[2]))); }
    out[n] = mejor; }
  return out;
}"""

# ningún texto dentro de una esquina que se come: las cuatro puntas de cada renglón caen dentro del rectángulo redondeado
RECORTES = r"""(raiz) => {
  const base = document.querySelector(raiz) || document.body, malos = [];
  const sel = 'button, a.btn, a.tb-btn, a.tb-card-ir, .tb-card, .tb-plan, .tb-plan-tag, .tb-red, .tb-filtro, .role, .acc-btn, .tag, .tool-tag, .badge-pro, ' +
    '.badge-nuevo, .chip, .status, .warnings li, .compat li, .care-grid section, .panel, .care, .card, .modal-box, .fb-tag, .gate, .kpi, input, select, textarea';
  const dentro = (r, rad, x, y) => {
    const q = Math.min(rad, r.width / 2, r.height / 2);
    const cx = x < r.left + q ? r.left + q : x > r.right - q ? r.right - q : x, cy = y < r.top + q ? r.top + q : y > r.bottom - q ? r.bottom - q : y;
    return Math.hypot(x - cx, y - cy) <= q + .6; };
  for (const e of [...base.querySelectorAll(sel), ...(base.matches(sel) ? [base] : [])]) {
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    if (!r.width || !r.height || cs.visibility === 'hidden' || e.closest('[hidden], .tb-sr, option')) continue;
    const rad = parseFloat(cs.borderTopLeftRadius) || 0;
    if (rad <= 0) continue;
    // sin relleno ni borde no hay esquina que se vea (un botón de enlace): el texto no se puede recortar
    if (/^rgba\(.*,\s*0\)$|^transparent$/.test(cs.backgroundColor) && parseFloat(cs.borderTopWidth) === 0 && cs.backgroundImage === 'none') continue;
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (!n.textContent.trim() || n.parentElement.closest('[hidden], .tb-sr, option')) continue;
      const pr = n.parentElement.getBoundingClientRect();
      if (pr.width <= 2 || pr.height <= 2) continue;          // solo para lectores de pantalla (clip: rect(0 0 0 0))
      const g = document.createRange(); g.selectNodeContents(n);
      for (const t of g.getClientRects()) {
        if (!t.width || t.right > r.right + .5 || t.left < r.left - .5 || t.bottom > r.bottom + .5 || t.top < r.top - .5) continue;   // fuera de la caja: contenido que se desplaza
        if (![[t.left, t.top], [t.right, t.top], [t.left, t.bottom], [t.right, t.bottom]].every(([x, y]) => dentro(r, rad, x, y)))
          malos.push((e.tagName + '.' + String(e.className).slice(0, 30) + ' | ' + n.textContent.trim().slice(0, 24) + ' | r=' + rad)); } } }
  return malos;
}"""

# piezas que se ven (caja de 4 bordes o relleno) y tienen las cuatro esquinas rectas: lo que falta, no lo que sobra.
# Quedan afuera lo que no es una caja (barras de lado a lado, controles que dibuja el sistema, el isotipo, las caras del cubo
# de vistas) y lo que ya recorta un contenedor redondeado con overflow.
RECTAS = r"""() => {
  const out = new Set();
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('svg, [hidden], .tb-sr, option, canvas') || ['IMG', 'TR', 'TD', 'TH', 'THEAD', 'TBODY', 'TABLE', 'HR', 'SCRIPT', 'STYLE'].includes(e.tagName)) continue;
    if (e.matches('input[type=range], progress, .marca-iso, .cara, .shell-rail, .shell-topbar, .shell-bottom, .shell-drawer aside, .tb-pie')) continue;
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width < 8 || r.height < 8 || !e.getClientRects().length || cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (['TopLeft', 'TopRight', 'BottomLeft', 'BottomRight'].some((c) => parseFloat(cs['border' + c + 'Radius']) > 0)) continue;
    const visible = (c) => !/^rgba\(.*,\s*0\)$|^transparent$/.test(c);
    const caja = ['Top', 'Right', 'Bottom', 'Left'].every((s) => parseFloat(cs['border' + s + 'Width']) > 0 && cs['border' + s + 'Style'] !== 'none' && visible(cs['border' + s + 'Color']));
    if (!(caja || visible(cs.backgroundColor) || cs.backgroundImage !== 'none')) continue;
    if (r.width >= innerWidth - 2 && r.left <= 1) continue;
    let recorta = false;
    for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const k = getComputedStyle(a);
      if (k.overflow !== 'visible' && parseFloat(k.borderTopLeftRadius) > 0) { recorta = true; break; } }
    if (!recorta) out.add(e.tagName.toLowerCase() + '.' + String(e.className).trim().split(/\s+/).join('.') + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
  }
  return [...out];
}"""

RADIOS = """(selectores) => Object.fromEntries(selectores.map((s) => { const e = document.querySelector(s);
  if (!e) return [s, null]; const cs = getComputedStyle(e);
  return [s, { radio: cs.borderTopLeftRadius, abajo: cs.borderBottomRightRadius, clip: cs.clipPath }]; }))"""


def abrir(browser, base_url, pagina, rol, ancho=1360):
    ctx = browser.new_context(viewport={"width": ancho, "height": 900 if ancho > 600 else 844}, color_scheme="light")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: '%s', email: '%s@ejemplo.test'};" % (rol, rol))
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    page.route(SIN_MOTOR, lambda r: r.abort())
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + pagina)
    page.wait_for_selector("[data-testid=btn-ingresar]" if rol == "visitante" else "[data-testid=btn-cuenta]")
    if pagina == "herramientas.html":
        page.wait_for_selector("[data-testid=tool-macetas]")
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important } .tb-entra { opacity: 1 !important; translate: none !important }</style>'); }""")
    return ctx, page, errores


def tema(page, t):
    page.evaluate("(t) => { document.documentElement.dataset.theme = t; }", t)


def anillo(page, selector, donde):
    """El anillo de foco de un botón, mirado en los píxeles de una captura: a los cuatro lados y en las cuatro esquinas."""
    info = page.evaluate(PUNTOS_DEL_ANILLO, selector)
    assert info and info["visible"], (donde, selector, "no está o no se ve")
    assert info["foco"] and info["estilo"] != "none", (donde, selector, "no quedó enfocado con el teclado", info)
    x, y, w, h = info["rect"]
    margen = 12                                                    # de sobra para el anillo (2 px + separación de 2 o 3)
    x0, y0 = int(x) - margen, int(y) - margen
    ancho, alto = int(w) + 2 * margen + 2, int(h) + 2 * margen + 2
    assert x0 >= 0 and y0 >= 0, (donde, selector, "queda cortado por el borde de la ventana")
    png = page.screenshot(clip={"x": x0, "y": y0, "width": ancho, "height": alto})
    distancias = page.evaluate(PINTADO, [base64.b64encode(png).decode(), x0, y0, info["color"], info["puntos"]])
    falta = {lado: d for lado, d in distancias.items() if d > 48}
    assert not falta, (donde, selector, "el anillo no se pinta (diferencia con el color del foco, de 0 a 255)", falta,
                       "clip-path: " + info["clip"])
    return info


def sin_recortes(page, donde, raiz="body"):
    malos = page.evaluate(RECORTES, raiz)
    assert not malos, (donde, "texto metido en una esquina redondeada", malos[:6])


@pytest.mark.spec("IDV-007")
def test_portada_foco_entero_radios_y_nada_recortado(browser, base_url):
    """Portada, sin sesión: el anillo de "Crear llavero con mi logo", "Quiero Premium" y el botón principal del
    ingreso, en los dos temas; los radios de DESIGN.md; y el texto de cada botón, etiqueta, tarjeta y diálogo."""
    ctx, page, errores = abrir(browser, base_url, "herramientas.html", "visitante")
    page.keyboard.press("Tab")                                           # el teclado activa :focus-visible
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "[data-testid=accion-logo]", "herramientas.html " + t)
        assert info["radio"] == MD, ("accion-logo", "el botón principal de la portada tiene 8 px", info["radio"])
        page.evaluate("document.activeElement.blur()")
        anillo(page, ".tb-filtro", "herramientas.html filtro " + t)                   # las píldoras del catálogo
        page.evaluate("document.activeElement.blur()")
        assert anillo(page, "a.tb-saltar", "herramientas.html saltar al contenido " + t)["radio"] == MD
        page.evaluate("document.activeElement.blur()")
    sin_esquinas_rectas(page, "herramientas.html")
    r = page.evaluate(RADIOS, [".tb-card", ".tb-btn", "#tb-q", ".tb-filtro", ".tb-card-accion", ".tb-red",
                               ".tb .acc-btn", "#tb-orden"])
    esperado = {".tb-card": LG, ".tb-btn": MD, "#tb-q": MD, ".tb-filtro": PILDORA,
                ".tb-card-accion": MD, ".tb-red": MD, ".tb .acc-btn": MD, "#tb-orden": MD}
    for sel, px in esperado.items():
        assert r[sel] and r[sel]["clip"] == "none", (sel, "tiene clip-path", r[sel])
        assert r[sel]["radio"] == "%dpx" % px and r[sel]["abajo"] == "%dpx" % px, (sel, r[sel], px)
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "herramientas.html %d %s" % (ancho, t))
    # modal-planes: radios y anillo de Quiero Premium
    page.set_viewport_size({"width": 1360, "height": 900})
    page.goto(base_url + "herramientas.html#planes")        # el visitante no tiene la barra lateral (WEB-046)
    page.wait_for_selector("[data-testid=modal-planes][open]")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "[data-testid=plan-premium-cta]", "modal-planes " + t)
        assert info["radio"] == MD, ("plan-premium-cta", info["radio"])
        sin_recortes(page, "modal-planes " + t, "[data-testid=modal-planes]")
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.querySelector('dialog[open]')")
    # el diálogo de la herramienta (con su foto arriba, que sigue la curva) y el de ingreso (con su botón principal)
    page.locator(".tb-card-det").first.click()                          # "Ver detalles" abre el diálogo
    page.wait_for_selector("dialog[open]")
    r = page.evaluate(RADIOS, ["dialog[open] .modal-box", "dialog[open] .modal-hero", "dialog[open] .modal-x"])
    assert r["dialog[open] .modal-box"]["radio"] == "12px" and r["dialog[open] .modal-hero"]["radio"] == "12px", r
    assert r["dialog[open] .modal-hero"]["abajo"] == "0px", r
    assert r["dialog[open] .modal-x"]["radio"] == "8px", r
    sin_recortes(page, "dialogo de herramienta", "dialog[open]")
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.querySelector('dialog[open]')")
    page.locator("[data-testid=btn-ingresar]").click()
    page.wait_for_selector("dialog[open] [data-testid=login-email]")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        sin_recortes(page, "dialogo de ingreso " + t, "dialog[open]")
        anillo(page, "dialog[open] button.primary", "ingreso " + t)
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("IDV-007")
def test_herramienta_foco_entero_radios_y_nada_recortado(browser, base_url):
    """Una herramienta (la sopa), con sesión: el anillo del botón principal y del feedback flotante en los dos temas,
    los radios de paneles, visor y diálogos, y nada recortado a 1360 y a 390 px."""
    ctx, page, errores = abrir(browser, base_url, "sopa.html", "pro")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "button.primary#build", "sopa.html " + t)
        assert info["radio"] == MD, ("button.primary", info["radio"])
        page.evaluate("document.activeElement.blur()")
        if page.locator(".fb-flotante").count() and page.locator(".fb-flotante").is_visible():
            anillo(page, ".fb-flotante", "sopa.html feedback flotante " + t)
            page.evaluate("document.activeElement.blur()")
    sin_esquinas_rectas(page, "sopa.html")
    info = anillo(page, "input[type=checkbox]", "sopa.html casilla")
    assert info["ancho"] == 2, ("el anillo de las casillas es de 2 px (DESIGN.md)", info["ancho"])
    r = page.evaluate(RADIOS, [".panel", ".stage", "button.primary#build", ".panel select", ".role"])
    for sel, px in {".panel": 12, ".stage": 12, "button.primary#build": 8, ".panel select": 8, ".role": 4}.items():
        assert r[sel] and r[sel]["clip"] == "none", (sel, "tiene clip-path", r[sel])
        assert r[sel]["radio"] == "%dpx" % px and r[sel]["abajo"] == "%dpx" % px, (sel, r[sel], px)
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        page.evaluate("document.documentElement.classList.add('es-admin')")
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "sopa.html %d %s" % (ancho, t))
            for abrir_dialogo, testid in (("menu-feedback", "feedback"), ("btn-perfil", "perfil")):
                page.locator("[data-testid=btn-cuenta]").click()
                page.locator("[data-testid=%s]" % abrir_dialogo).click()
                page.wait_for_selector("dialog[open][data-testid=%s]" % testid)
                sin_recortes(page, "sopa.html %d %s %s" % (ancho, t, testid), "dialog[open]")
                if ancho == 1360 and t == "light":
                    r = page.evaluate(RADIOS, ["dialog[open] .modal-box"])
                    assert r["dialog[open] .modal-box"]["radio"] == "12px", r
                page.keyboard.press("Escape")
                page.wait_for_function("() => !document.querySelector('dialog[open]')")
    assert not errores, errores
    ctx.close()


def sin_esquinas_rectas(page, donde):
    rectas = page.evaluate(RECTAS)
    assert not rectas, (donde, "piezas con esquinas rectas al lado de las redondeadas", rectas[:8])


def abrir_menu(page):
    page.locator("[data-testid=btn-cuenta]").click()
    page.wait_for_selector("[data-testid=menu-cuenta]", state="visible")


@pytest.mark.spec("IDV-007")
def test_el_menu_de_la_cuenta_y_el_editor_de_logos_tienen_esquinas_de_la_marca(browser, base_url):
    """El menú de la cuenta (en casi todas las páginas) con su ítem resaltado, y logo.html (los dos recuadros de subir,
    sus etiquetas y el desplegable de ayuda): radios calculados, nada recortado y ninguna pieza recta, en los dos temas."""
    ctx, page, errores = abrir(browser, base_url, "logo.html", "pro")
    sin_esquinas_rectas(page, "logo.html")
    r = page.evaluate(RADIOS, [".lg-drop", ".lg-tag", ".lg-ia", ".lg-caras canvas"])
    for sel, px in {".lg-drop": 8, ".lg-tag": 4, ".lg-ia": 8, ".lg-caras canvas": 8}.items():
        assert r[sel] and r[sel]["radio"] == "%dpx" % px and r[sel]["abajo"] == "%dpx" % px, (sel, r[sel], px)
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "logo.html %d %s" % (ancho, t))
    abrir_menu(page)
    r = page.evaluate(RADIOS, ["[data-testid=menu-cuenta]", "[data-testid=menu-cuenta] [role=menuitem]"])
    assert r["[data-testid=menu-cuenta]"]["radio"] == "12px" and r["[data-testid=menu-cuenta] [role=menuitem]"]["radio"] == "8px", r
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "menu de la cuenta %d %s" % (ancho, t), "[data-testid=menu-cuenta]")
            sin_esquinas_rectas(page, "menu de la cuenta %d %s" % (ancho, t))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("IDV-007")
def test_colecciones_esquinas_foco_y_nada_recortado(browser, base_url):
    """Mis Colecciones (15.ª página): sin esquinas rectas, anillo de foco entero y nada recortado en 1360 y 390."""
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, color_scheme="light")
    ctx.add_init_script("""window.__EDEN_AUTH_MOCK = {
      role: 'pro', email: 'pro@ejemplo.test',
      disenos: [{ id: 1, herramienta: 'llaveros', nombre: 'Pedido Sofía', datos: { nombres: 'Sofía' }, miniatura: '', creado: '2026-12-20T10:00:00Z' }]
    };""")
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    page.route(SIN_MOTOR, lambda r: r.abort())
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + "colecciones.html")
    page.wait_for_selector("[data-testid=col-page-item-1]")
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important }</style>'); }""")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "[data-testid=col-page-abrir-1]", "colecciones.html " + t)
        assert info["radio"] == MD, ("col-page-abrir-1", info["radio"])
        page.evaluate("document.activeElement.blur()")
        anillo(page, "[data-testid=col-page-filtro-todos]", "colecciones.html filtro " + t)
        page.evaluate("document.activeElement.blur()")
    sin_esquinas_rectas(page, "colecciones.html")
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "colecciones.html %d %s" % (ancho, t))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("IDV-007")
def test_makes_esquinas_foco_y_nada_recortado(browser, base_url):
    """Makes de la comunidad (16.ª página): sin esquinas rectas, anillo de foco entero y nada recortado en 1360 y 390."""
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, color_scheme="light")
    ctx.add_init_script("""window.__EDEN_AUTH_MOCK = {role: 'pro', email: 'pro@ejemplo.test'};
      window.__EDEN_MAKES_MOCK = [{
        id: 1, autor: 'otro', nombre: 'Sofía', avatar: '', herramienta: 'macetas',
        foto: 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>',
        miniatura: 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>',
        texto: 'Maceta impresa en PLA mate', impresora: 'Bambu A1', estrellas: 5, likes: 3, dislikes: 0,
        creado: '2026-12-20T10:00:00Z'
      }];""")
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    page.route(SIN_MOTOR, lambda r: r.abort())
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + "makes.html")
    page.wait_for_selector("[data-testid=makes-page-card-1]")
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important }</style>'); }""")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "[data-testid=makes-page-subir]", "makes.html " + t)
        assert info["radio"] == MD, ("makes-page-subir", info["radio"])
        page.evaluate("document.activeElement.blur()")
        anillo(page, "[data-testid=makes-filtro-todos]", "makes.html filtro " + t)
        page.evaluate("document.activeElement.blur()")
    sin_esquinas_rectas(page, "makes.html")
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "makes.html %d %s" % (ancho, t))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("IDV-007", "QA-007")
def test_calidad_esquinas_foco_y_nada_recortado(browser, base_url):
    """Tablero de Calidad en App Shell: sin esquinas rectas, anillo de foco entero y nada recortado en 1360 y 390."""
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, color_scheme="light")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'admin', email: 'admin@ejemplo.test'};")
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    page.route(SIN_MOTOR, lambda r: r.abort())
    page.route("**/calidad/data.json", lambda r: r.fulfill(
        status=200,
        content_type="application/json",
        body='{"run":{"commit":"abc1234","rama":"main","fecha":"2026-12-21","gate":true},'
             '"totales":{"cobertura_specs_pct":100,"cubiertas":1,"activas":1,"passed":1,"tests":1,"failed":0,"pendientes":0,"segundos":2},'
             '"suites":[{"suite":"web","seconds":2.0}],"problemas":[],"areas":[{"area":"Web"}],'
             '"specs":[{"id":"QA-007","titulo":"Calidad","descripcion":"Desc","criterio":"Crit","archivo":"specs/calidad.yml","area":"Web","nivel":"web","prioridad":"alta","status":"ok","passed":1,"tests":["tests/web/test_web.py::t1"]}],'
             '"tests":[{"nodeid":"tests/web/test_web.py::t1","suite":"web","specs":["QA-007"],"outcome":"passed","duration":0.3}],'
             '"historial":[{"fecha":"2026-12-21","commit":"abc1234","cobertura_specs_pct":100,"passed":1,"tests":1,"failed":0,"gate":true}]}',
    ))
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + "calidad/")
    page.wait_for_selector("[data-testid=k-cobertura]")
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important }</style>'); }""")
    page.keyboard.press("Tab")
    for t in ("light", "dark"):
        tema(page, t)
        info = anillo(page, "#f-area", "calidad/ #f-area " + t)
        assert info["radio"] == MD, ("#f-area", info["radio"])
        page.evaluate("document.activeElement.blur()")
        anillo(page, "#f-q", "calidad/ #f-q " + t)
        page.evaluate("document.activeElement.blur()")
    sin_esquinas_rectas(page, "calidad/")
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        for t in ("light", "dark"):
            tema(page, t)
            sin_recortes(page, "calidad/ %d %s" % (ancho, t))
    assert not errores, errores
    ctx.close()
