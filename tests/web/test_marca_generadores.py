# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Los generadores, administración, calidad y licencia usan los colores y las tipografías de la marca
(IDV-007, CA1 del encargo 044): lo que calcula el navegador, en los dos temas, contra DESIGN.md.
Cada página se abre una vez y sin motor ni visor: acá alcanza con el HTML, el CSS y los botones."""
import os
import re

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERRAMIENTAS = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "logo"]
PAGINAS = [h + ".html" for h in HERRAMIENTAS] + ["admin.html", "calidad/", "licencia.html"]
UI, MONO = "Plus Jakarta Sans", "JetBrains Mono"
# lo que no hace falta: en las herramientas ningún script (motor, three.js, visor); en admin, el motor
SIN_SCRIPTS = re.compile(r"\.(js|mjs|wasm|py|zip|data)(\?|$)")
SIN_MOTOR = re.compile(r"(worker\.js|/vendor/pyodide/|/py/)")


def _design():
    with open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8") as fh:
        c = yaml.safe_load(fh.read().replace("\r\n", "\n").split("---\n", 2)[1])["colors"]
    claro = {k: v for k, v in c.items() if not k.endswith("-dark")}
    return {"light": claro, "dark": dict(claro, **{k[:-5]: v for k, v in c.items() if k.endswith("-dark")})}


DESIGN = _design()


def rgb(hexa):
    return "rgb(%d, %d, %d)" % tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def abrir(browser, base_url, pagina, sin, ancho=1360, rol="admin"):
    ctx = browser.new_context(viewport={"width": ancho, "height": 900}, color_scheme="light")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: '%s', email: '%s@eden3d.test'};" % (rol, rol))
    page = ctx.new_page()
    page.route(sin, lambda r: r.abort())
    page.goto(base_url + pagina)
    return ctx, page


def poner_tema(page, tema):
    """Cambia el tema y apaga las transiciones, para leer el color final y no uno intermedio."""
    page.evaluate("""(t) => { document.documentElement.dataset.theme = t;
        if (!document.getElementById('quieto')) document.head.insertAdjacentHTML('beforeend',
          '<style id="quieto">* { transition: none !important }</style>'); }""", tema)


def estilo(page, selector, prop):
    return page.locator(selector).first.evaluate("(e, p) => getComputedStyle(e)[p]", prop)


@pytest.mark.spec("IDV-007")
@pytest.mark.parametrize("pagina", PAGINAS)
def test_colores_y_tipografias_de_la_marca(browser, base_url, pagina):
    herramienta = pagina[:-5] in HERRAMIENTAS
    es_shell = pagina == "calidad/"
    ctx, page = abrir(browser, base_url, pagina, SIN_SCRIPTS if herramienta else SIN_MOTOR)
    if pagina == "admin.html":
        page.wait_for_selector("#panel:not([hidden])")
        page.locator("[data-testid=tab-cobertura]").click()
    if pagina in ("admin.html", "calidad/"):
        page.wait_for_selector("[data-testid=btn-cuenta]")
    if es_shell:
        page.wait_for_selector("[data-testid=shell-topbar]")
    page.keyboard.press("Tab")                                                      # con el teclado, el foco se ve
    page.locator("[data-testid=logo-nav]" if es_shell else ".brand").first.focus()
    page.evaluate("() => document.querySelectorAll('button.primary').forEach(b => { b.disabled = false; })")
    primario = "button.primary:visible"
    for tema in ("light", "dark"):
        c = DESIGN[tema]
        poner_tema(page, tema)
        assert estilo(page, "body", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "body", "backgroundImage") == "none", "sin la cuadrícula de la marca vieja"
        assert estilo(page, "body", "color") == rgb(c["text"]), tema
        if es_shell:
            assert estilo(page, ".tb-marca-txt", "color") == rgb(c["text"])
        else:
            assert estilo(page, ".brand-sub", "color") == rgb(c["text-muted"]) and estilo(page, ".brand-tb", "color") == rgb(c["text"])
        foco = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.outlineColor] }")
        assert foco == ["solid", "2px", rgb(c["focus"])], (tema, foco)
        if herramienta or pagina == "admin.html":                                   # las que tienen un botón principal
            assert estilo(page, primario, "backgroundColor") == rgb(c["primary"]), tema
            assert estilo(page, primario, "color") == rgb(c["on-primary"]) and estilo(page, primario, "fontWeight") == "600"
        if herramienta:
            assert estilo(page, ".panel", "backgroundColor") == rgb(c["panel"])
            assert estilo(page, ".panel", "borderTopColor") == rgb(c["border"])
            assert estilo(page, "legend", "color") == rgb(c["text"])
            assert estilo(page, "legend", "textTransform") == "none"
    # tipografías: la de interfaz en todo, salvo los datos (monoespaciada); ninguna de la marca vieja
    familias = page.evaluate("() => [...new Set([...document.querySelectorAll('body, body *')].map(e => getComputedStyle(e).fontFamily))]")
    assert estilo(page, "body", "fontFamily").startswith('"%s"' % UI)
    assert not [f for f in familias if re.search(r"Barlow|Inter|Segoe", f)], familias
    assert page.evaluate("(f) => document.fonts.load('600 14px \"' + f + '\"').then(r => r.length && r[0].status)", UI) == "loaded"
    if pagina == "calidad/":                              # el sitio de prueba no trae resultados: un indicador y un ID de muestra
        page.evaluate("""() => { document.getElementById('kpis').innerHTML =
            '<div class="kpi"><div class="v">431/433</div></div><span class="id">WEB-001</span>'; }""")
    datos = [".kpi .v", ".id"] if pagina == "calidad/" else ["main pre"] if pagina == "licencia.html" else \
        [".slider output"] if herramienta else []
    assert datos or pagina == "admin.html", "las herramientas y calidad muestran datos"
    for dato in datos:
        assert estilo(page, dato, "fontFamily").startswith('"%s"' % MONO), dato
    # en el celular entra todo, y el nombre de la marca en un renglón
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("document.documentElement.classList.add('es-admin')")               # el encabezado más cargado
    page.wait_for_timeout(100)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "scroll horizontal a 390 px"
    nombre_sel = ".tb-marca-txt" if es_shell else ".brand-tb"
    alto = page.locator(nombre_sel).first.evaluate("e => e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).fontSize)")
    assert alto < 1.5, "El Motorcito se parte en dos renglones"
    assert page.locator("[data-testid=logo-nav]" if es_shell else ".brand").first.is_visible(), "la salida al inicio"
    if not es_shell:
        assert page.locator(".top .nav > a:visible").count() == 0, "los enlaces no entran junto a la marca y la cuenta"
    ctx.close()


# los controles que cambian de relleno, cada uno con su estado
MUESTRA = """
  <button class="primary" id="m1">Descargar</button><a class="btn primary" id="m2" href="#">Quiero Premium</a>
  <button class="acc-btn" id="m3">Ingresar</button><button class="llavero-btn" id="m4" style="position:static">Ver</button>
  <button class="fb-flotante" id="m5" style="position:static"><span>Feedback</span></button>
  <button class="primary" disabled>Publicar <span class="badge-pro">Pro</span></button><button disabled>Parar <small>hoy</small></button>
  <div class="seg"><button aria-pressed="true">Sí</button><button aria-pressed="true" disabled>No</button><button disabled>Quizás</button></div>
  <button class="chip" aria-pressed="true">Cactus <small>sol</small></button><button class="chip" disabled>Helecho <small>sombra</small></button>
  <div class="historial" style="position:static"><button disabled>Default</button></div>
  <span class="role role-pro">Pro</span><span class="role role-admin">Admin</span><span class="badge-nuevo">nuevo</span>
  <span class="fb-tag tipo-idea">Idea</span><span class="fb-tag tipo-error">Error</span><span class="fb-tag tipo-comentario">Comentario</span>
  <span class="fb-tag ok">Resuelto</span><span class="make-marca" style="position:static">Oculta</span><span class="makes-cara">SP</span>
  <p class="status err">Error</p><ul class="warnings"><li>Aviso</li><li class="err">Error</li></ul><p class="login-msg">Mal</p>
  <p class="cupo agotado">Usaste las 5</p><p class="col-error">No se guardó</p><p class="makes-error">No se subió</p><p class="makes-oculto">Oculta</p>
  <ul class="fb-lista"><li class="fb-item resuelto"><small class="muted">hace 2 días</small><span class="fb-tag tipo-error">No anda</span></li></ul>
  <table class="sopa-tabla sol"><tr><td class="w">A</td><td class="h">B</td></tr></table>
  <ul><li><button class="fb-borrar" disabled>Borrar</button></li></ul>
  <div class="report"><h2>Maceta-S</h2><dl><div><dt>Peso</dt><dd>46 g</dd></div></dl></div>
  <span class="stepper"><output>10</output></span><code>#0095F6</code><pre class="msg">1 != 2</pre>
  <div class="modal-box"><h2>Premium <span class="badge-pro" id="m7">Pro</span></h2></div>
  <div class="coleccion"><div class="modal-box"><h2>Tu colección <span class="badge-pro" id="m8">Pro</span></h2></div></div>
  <input type="text" placeholder="Nombre" id="m6">"""
CONTRASTE = """() => {
  const num = (c) => { const v = c.match(/[\\d.]+/g).map(Number), k = c.startsWith('color(') ? 255 : 1; return [v[0] * k, v[1] * k, v[2] * k, v[3] ?? 1]; };
  const lum = (c) => { const f = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
  const mezcla = (a, b, o) => [0, 1, 2].map(i => a[i] * o + b[i] * (1 - o));
  const mide = (e, texto) => {
    const cadena = []; for (let p = e; p; p = p.parentElement) cadena.unshift(getComputedStyle(p));
    let fondo = [255, 255, 255]; const grupos = [];
    for (const s of cadena) { if (+s.opacity < 1) grupos.push([fondo, +s.opacity]); const f = num(s.backgroundColor); fondo = mezcla(f, fondo, f[3]); }
    const t = num(texto); let letra = mezcla(t, fondo, t[3]);
    for (const [atras, o] of grupos.reverse()) { letra = mezcla(letra, atras, o); fondo = mezcla(fondo, atras, o); }
    const a = lum(letra), b = lum(fondo); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
  };
  const r = [];
  for (const e of document.querySelectorAll('#muestra *')) {
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) r.push([e.className + (e.closest(':disabled') ? ' (deshabilitado)' : '') + ' ' + e.textContent.trim(), mide(e, getComputedStyle(e).color)]);
    if (e.placeholder) { const s = getComputedStyle(e, '::placeholder'); r.push(['placeholder', s.opacity === '1' ? mide(e, s.color) : 0]); }
  }
  return r;
}"""


@pytest.mark.spec("IDV-007")
def test_hover_apretado_y_deshabilitado_se_leen(browser, base_url):
    """Todos los estados en una página liviana: con el mouse encima y apretados, los azules de DESIGN.md; y
    ningún texto (tampoco los deshabilitados) por debajo de 4,5."""
    ctx, page = abrir(browser, base_url, "licencia.html", SIN_SCRIPTS)
    page.evaluate("(h) => { document.querySelector('main').innerHTML = '<div class=\"panel\" id=\"muestra\">' + h + '</div>'; }", MUESTRA)
    for dato in (".report h2", ".report dd", ".stepper output", "#muestra code", "#muestra pre", ".sopa-tabla td"):
        assert estilo(page, dato, "fontFamily").startswith('"%s"' % MONO), dato
    for etiqueta in ("#m7", "#m8"):                     # una etiqueta chica, no un cuadrado del alto del título
        assert page.locator(etiqueta).evaluate("e => e.getBoundingClientRect().height") < 20, etiqueta
    for tema in ("light", "dark"):
        c = DESIGN[tema]
        poner_tema(page, tema)
        page.mouse.move(0, 0)
        medidos = page.evaluate(CONTRASTE)
        assert len(medidos) >= 35
        assert [m for m in medidos if m[1] < 4.5] == [], tema
        for i in ("m1", "m2", "m3", "m4", "m5"):
            page.locator("#" + i).hover()
            assert estilo(page, "#" + i, "backgroundColor") == rgb(c["primary-hover"]), (tema, i)
            page.mouse.down()
            assert estilo(page, "#" + i, "backgroundColor") == rgb(c["primary-pressed"]), (tema, i)
            assert estilo(page, "#" + i, "color") == rgb(c["on-primary"]), (tema, i)
            page.mouse.move(0, 0)                       # se suelta afuera: el enlace no navega
            page.mouse.up()
        page.locator("#m6").focus()
        assert rgb(c["focus"]) in estilo(page, "#m6", "boxShadow"), tema          # en los campos, el foco es un filete
    ctx.close()


@pytest.mark.spec("IDV-007")
def test_la_grilla_de_la_sopa_mantiene_el_ancho_y_no_desborda(browser, base_url):
    """Con la monoespaciada de la marca, las celdas miden lo de antes (1,7 letras; en el celular se angostan hasta
    entrar en la tarjeta) y la letra entra en la celda. Con la grilla más grande que arma la página."""
    ctx, page = abrir(browser, base_url, "sopa.html", SIN_SCRIPTS)
    page.evaluate("""() => {
        const n = Math.max(...[...document.querySelectorAll('#grilla option')].map(o => parseInt(o.value) || 0), 14);
        const t = document.getElementById('tabla');
        for (let p = t; p; p = p.parentElement) p.hidden = false;
        t.innerHTML = ('<tr>' + '<td>W</td>'.repeat(n) + '</tr>').repeat(n); }""")
    page.evaluate("(f) => document.fonts.load('700 15px \"' + f + '\"').then(() => true)", MONO)
    for ancho in (1360, 390):
        page.set_viewport_size({"width": ancho, "height": 900})
        m = page.evaluate("""() => {
            const t = document.getElementById('tabla'), td = t.querySelector('td'), r = document.createRange();
            r.selectNodeContents(td);
            return { fuente: getComputedStyle(t).fontFamily, letra: r.getBoundingClientRect().width, n: t.rows[0].cells.length,
                celda: td.getBoundingClientRect().width, alto: td.getBoundingClientRect().height,
                tabla: t.getBoundingClientRect().width, caja: t.parentElement.clientWidth,
                pagina: document.documentElement.scrollWidth - innerWidth }; }""")
        assert m["fuente"].startswith('"%s"' % MONO) and m["n"] >= 14
        esperada = min(25.5, m["caja"] / m["n"])                            # 1,7 × 15 px, o lo que deja la tarjeta
        assert abs(m["celda"] - esperada) < .6 and abs(m["alto"] - 25.5) < .6, (ancho, m)
        assert m["tabla"] <= m["caja"] + 1 and m["letra"] <= m["celda"] and m["pagina"] <= 0, (ancho, m)
    ctx.close()


@pytest.mark.spec("CUE-005", "CUE-006")
def test_en_el_celular_el_admin_llega_a_calidad_desde_el_menu(browser, base_url):
    """Los enlaces del encabezado no entran en 390 px: Calidad está en el menú de la cuenta, sólo para el admin."""
    for rol, veces in (("usuario", 0), ("admin", 1)):
        ctx, page = abrir(browser, base_url, "admin.html", SIN_MOTOR, ancho=390, rol=rol)
        page.locator("[data-testid=btn-cuenta]").click()
        page.wait_for_selector("[data-testid=btn-salir]")
        enlace = page.locator("[data-testid=menu-calidad]")
        assert enlace.count() == veces, rol
        if veces:
            assert enlace.is_visible() and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            enlace.click()
            page.wait_for_selector("[data-testid=q-gate]")
            assert page.evaluate("location.pathname").endswith("/calidad/")
            page.locator("[data-testid=btn-cuenta]").click()            # y desde una subcarpeta, el mismo destino
            assert page.locator("[data-testid=menu-calidad]").evaluate("e => e.pathname === location.pathname")
        ctx.close()
