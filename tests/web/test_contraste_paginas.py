# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Las 14 páginas se leen y entran en el celular (IDV-013, CA5 del encargo 044).

Cada página se abre UNA vez y en esa carga se miden los dos temas, los dos anchos (1360 y 390 px), el menú de la
cuenta y los diálogos: el contraste de todo texto visible (4,5:1, también el texto de ejemplo de los campos y lo
que sale en el menú), el del anillo de foco (3:1, no es texto) y que no haya scroll horizontal. Se corta lo que no
hace falta (fotos y, salvo en macetas, llaveros y mate, el motor). En esas tres se espera el resultado: el
reporte, las placas y el relieve se dibujan recién cuando el motor responde. Lo deshabilitado queda afuera, como en
WCAG; el visor es un lienzo y no tiene texto en el DOM."""
import re

import pytest

from web_helpers import CONTRASTE, READY_MS

HERRAMIENTAS = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "logo"]
PAGINAS = ["index.html", "herramientas.html", "colecciones.html", "makes.html"] + [h + ".html" for h in HERRAMIENTAS] + ["admin.html", "calidad/", "licencia.html"]
# con motor: el estado que dice que el primer resultado ya está dibujado
CON_MOTOR = {"macetas.html": "__eden", "llaveros.html": "__llaveros", "mate.html": "__mate"}
SIN_FOTOS = re.compile(r"\.(webp|jpe?g|glb|hdr)(\?|$)")
SIN_MOTOR = re.compile(r"(worker\.js|/vendor/pyodide/|/py/|\.wasm)")
MINIMO_TEXTO, MINIMO_FOCO = 4.5, 3.0

# luminancia y contraste del anillo de foco contra el fondo que tiene detrás el elemento enfocado
FOCO = r"""() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const e = document.activeElement, s = getComputedStyle(e);
  const capas = []; for (let p = e.parentElement; p; p = p.parentElement) { const a = rgba(getComputedStyle(p).backgroundColor);
    if (a[3] > 0) capas.push(a); if (a[3] === 1) break; }
  let f = [255, 255, 255]; for (const a of capas.reverse()) f = f.map((v, i) => a[i] * a[3] + v * (1 - a[3]));
  const sombra = (s.boxShadow.match(/^(rgba?\([^)]*\)|color\([^)]*\))/) || [])[1];
  const caja = s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0 ? s.outlineColor : sombra || 'rgba(0, 0, 0, 0)';
  // un anillo transparente no se ve: se mezcla con el fondo (alfa 0 = el fondo, 1:1) en vez de leerlo como negro
  const c0 = rgba(caja), c = c0.slice(0, 3).map((v, i) => v * c0[3] + f[i] * (1 - c0[3])), a = lum(c), b = lum(f);
  return { k: (Math.max(a, b) + .05) / (Math.min(a, b) + .05), que: e.tagName + ' ' + String(e.className).slice(0, 30) };
}"""


def abrir(browser, base_url, pagina):
    ctx = browser.new_context(viewport={"width": 1360, "height": 900}, color_scheme="light")
    # "pro": ve su colección y la etiqueta del plan; en admin y calidad hace falta el administrador
    rol = "admin" if pagina in ("admin.html", "calidad/") else "pro"
    init = "window.__EDEN_AUTH_MOCK = {role: '%s', email: '%s@ejemplo.test'};" % (rol, rol)
    if pagina == "makes.html":
        init += ("window.__EDEN_MAKES_MOCK = [{id: 1, autor: 'otro', nombre: 'Sofía', avatar: '', herramienta: 'macetas', "
                 "foto: 'data:image/svg+xml,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"10\" height=\"10\"/>', "
                 "miniatura: 'data:image/svg+xml,<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"10\" height=\"10\"/>', "
                 "texto: 'Maceta impresa en PLA mate', impresora: 'Bambu A1', estrellas: 5, likes: 3, dislikes: 0, "
                 "creado: '2026-12-20T10:00:00Z'}];")
    ctx.add_init_script(init)
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    if pagina not in CON_MOTOR:
        page.route(SIN_MOTOR, lambda r: r.abort())
    if pagina == "calidad/":
        page.route("**/calidad/data.json", lambda r: r.fulfill(
            status=200,
            content_type="application/json",
            body='{"run":{"commit":"abc1234","rama":"main","fecha":"2026-12-21","gate":true,"mensaje":"CI ok"},'
                 '"totales":{"cobertura_specs_pct":98,"cubiertas":49,"activas":50,"passed":120,"tests":120,"failed":0,"pendientes":1,"segundos":14},'
                 '"suites":[{"suite":"motor","seconds":8.2},{"suite":"web","seconds":5.8}],'
                 '"problemas":[],"areas":[{"area":"Web"}],'
                 '"specs":[{"id":"WEB-001","titulo":"Título","descripcion":"Desc","criterio":"Crit","archivo":"specs/web.yml","area":"Web","nivel":"web","prioridad":"alta","status":"ok","passed":1,"tests":["tests/web/test_web.py::t1"]},'
                 '{"id":"WEB-002","titulo":"Falla","descripcion":"Desc","criterio":"Crit","archivo":"specs/web.yml","area":"Web","nivel":"web","prioridad":"alta","status":"falla","passed":0,"tests":["tests/web/test_web.py::t2"]}],'
                 '"tests":[{"nodeid":"tests/web/test_web.py::t1","suite":"web","specs":["WEB-001"],"outcome":"passed","duration":0.5},'
                 '{"nodeid":"tests/web/test_web.py::t2","suite":"web","specs":["WEB-002"],"outcome":"failed","duration":0.4}],'
                 '"historial":[{"fecha":"2026-12-19","commit":"111aaaa","cobertura_specs_pct":95,"passed":110,"tests":112,"failed":2,"gate":false},'
                 '{"fecha":"2026-12-20","commit":"222bbbb","cobertura_specs_pct":97,"passed":118,"tests":119,"failed":1,"gate":false},'
                 '{"fecha":"2026-12-21","commit":"abc1234","cobertura_specs_pct":98,"passed":120,"tests":120,"failed":0,"gate":true}]}',
        ))
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.goto(base_url + pagina)
    if pagina in CON_MOTOR:
        n = CON_MOTOR[pagina]
        page.wait_for_function("() => window.%s && window.%s.builds >= 1 && !window.%s.busy" % (n, n, n), timeout=READY_MS)
        # la pantalla de carga se desvanece y se saca hasta 0,7 s después del primer resultado: medir mientras
        # se desvanece daba el título "Cargando el motor…" con contraste 1:1 (falla intermitente en CI)
        page.wait_for_function("() => !document.querySelector('.carga')", timeout=READY_MS)
    elif pagina == "herramientas.html":
        page.wait_for_selector("[data-testid=tool-macetas]")
    elif pagina == "makes.html":
        page.wait_for_selector("[data-testid=makes-page-card-1]")
    elif pagina == "calidad/":
        page.wait_for_selector("[data-testid=k-cobertura]")
    if pagina != "licencia.html":
        page.wait_for_selector("[data-testid=btn-cuenta]")
    if pagina == "admin.html":
        page.wait_for_selector("#panel:not([hidden])")
    # se lee el color final: sin transiciones ni apariciones
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important; animation-duration: 0s !important } .tb-entra { opacity: 1 !important; translate: none !important }</style>'); }""")
    return ctx, page, errores


def tema(page, t):
    page.evaluate("(t) => { document.documentElement.dataset.theme = t; }", t)


def medir(page, donde, raiz):
    r = page.evaluate(CONTRASTE, [raiz, True])                            # sin lo deshabilitado
    assert r["n"] > 0, (donde, "no hay texto que medir en " + str(raiz))
    assert r["min"] >= MINIMO_TEXTO, (donde, r["bajos"])
    return r["min"]


# un elemento de cada clase que la página tenga: enlaces, botones, el botón principal, campos, listas y chips
ENFOCABLES = ["a[href]", "button:not(.primary):not(.chip)", "button.primary", "input:not([type=hidden]):not([type=file])",
              "select", "textarea", ".chip", "[role=menuitem]", "summary"]


def medir_foco(page, donde):
    """Con el teclado (así se ve el anillo): el primer elemento visible y habilitado de cada clase, no solo el primero."""
    n = 0
    for sel in ENFOCABLES:
        hay = page.evaluate("""(sel) => { const e = [...document.querySelectorAll(sel)].find((x) => x.offsetParent && !x.disabled
            && getComputedStyle(x).visibility !== 'hidden'); if (!e) return false; e.focus(); return true; }""", sel)
        if hay:
            f = page.evaluate(FOCO)
            assert f["k"] >= MINIMO_FOCO, (donde, "anillo de foco en " + sel, f)
            n += 1
    assert n or donde.startswith("licencia.html"), (donde, "una página sin nada que enfocar")   # la licencia es solo texto
    return n


@pytest.mark.spec("IDV-013")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_texto_foco_y_ancho_en_los_dos_temas_y_los_dos_anchos(browser, base_url, pagina):
    ctx, page, errores = abrir(browser, base_url, pagina)
    medidas = {}
    con_cuenta = pagina != "licencia.html"
    page.keyboard.press("Tab")                                                       # el teclado activa el anillo de foco
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900 if ancho > 600 else 844})
        page.evaluate("document.documentElement.classList.add('es-admin')")          # el encabezado más cargado
        page.wait_for_timeout(100)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (pagina, ancho, "scroll horizontal")
        for t in ("light", "dark"):
            tema(page, t)
            d = "%s %s %s" % (pagina, ancho, t)
            medidas[d] = medir(page, d, "body")
            medir_foco(page, d)
            page.evaluate("document.activeElement.blur()")
        if not con_cuenta:
            continue
        # menú de la cuenta, y desde él los diálogos de feedback y de perfil
        for abrir_dialogo, testid in ((None, "menu-cuenta"), ("menu-feedback", "feedback"), ("btn-perfil", "perfil")):
            page.locator("[data-testid=btn-cuenta]").click()
            if abrir_dialogo:
                page.locator("[data-testid=%s]" % abrir_dialogo).click()
                page.wait_for_selector("dialog[open][data-testid=%s]" % testid)
            else:
                page.wait_for_selector("[data-testid=%s]" % testid, state="visible")
            raiz = "dialog[open]" if abrir_dialogo else "[data-testid=menu-cuenta]"
            for t in ("light", "dark"):
                tema(page, t)
                d = "%s %s %s %s" % (pagina, ancho, t, testid)
                medidas[d] = medir(page, d, raiz)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (d, "scroll horizontal")
            page.keyboard.press("Escape")
            page.wait_for_function("() => !document.querySelector('dialog[open]')")
            if not abrir_dialogo:                                       # el menú se cierra con Escape, o con otro clic
                page.evaluate("() => document.querySelector('[data-testid=btn-cuenta]').getAttribute('aria-expanded') === 'true' && "
                              "document.querySelector('[data-testid=btn-cuenta]').click()")
    print("%s: contraste mínimo %.2f en %d medidas" % (pagina, min(medidas.values()), len(medidas)))
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("IDV-013")
def test_el_ingreso_y_el_aviso_de_error_se_leen_en_los_dos_temas(browser, base_url):
    """El diálogo de ingreso (campos con texto de ejemplo) y su aviso de error, que la portada abre sin sesión."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
    page = ctx.new_page()
    page.route(SIN_FOTOS, lambda r: r.abort())
    page.goto(base_url + "herramientas.html")
    page.locator("[data-testid=btn-ingresar]").click()
    page.wait_for_selector("dialog[open] [data-testid=login-email]")
    page.locator("[data-testid=login-toggle]").click()                  # "Crear cuenta": el formulario más largo
    page.evaluate("document.querySelector('[data-testid=login-msg]').textContent = 'No pudimos ingresar'")
    for t in ("light", "dark"):
        tema(page, t)
        r = page.evaluate(CONTRASTE, ["dialog[open] .modal-box", True])
        assert r["n"] >= 8 and r["min"] >= MINIMO_TEXTO, (t, r)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (t, "scroll horizontal")
    ctx.close()
