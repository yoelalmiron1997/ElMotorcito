# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""La portada usa los colores y las tipografías de la marca y no muestra el lema viejo
(IDV-008, CA1 y CA7 del encargo 044). Lo que calcula el navegador, en los dos temas, contra DESIGN.md.
La portada se abre una vez por tamaño; no hace falta el motor ni las fotos."""
import os

import pytest
import yaml

from web_helpers import CONTRASTE

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UI, MONO = "Plus Jakarta Sans", "JetBrains Mono"


def _design():
    with open(os.path.join(ROOT, "DESIGN.md"), encoding="utf-8") as fh:
        c = yaml.safe_load(fh.read().replace("\r\n", "\n").split("---\n", 2)[1])["colors"]
    claro = {k: v for k, v in c.items() if not k.endswith("-dark")}
    return {"light": claro, "dark": dict(claro, **{k[:-5]: v for k, v in c.items() if k.endswith("-dark")})}


DESIGN = _design()


def rgb(hexa):
    return "rgb(%d, %d, %d)" % tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def abrir(browser, base_url, ancho, reducido=False, rol="visitante"):
    ctx = browser.new_context(viewport={"width": ancho, "height": 900 if ancho > 600 else 844}, color_scheme="light",
                              reduced_motion="reduce" if reducido else "no-preference")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: '%s', email: '%s@ejemplo.test'};" % (rol, rol))
    page = ctx.new_page()
    page.route("**/*.webp", lambda r: r.abort())
    page.goto(base_url + "index.html")
    page.wait_for_selector("[data-testid=btn-ingresar]" if rol == "visitante" else "[data-testid=btn-cuenta]")
    page.wait_for_selector("[data-testid=tool-macetas]")
    # sin transiciones ni apariciones: se lee el color final y no uno intermedio
    page.evaluate("""() => { document.head.insertAdjacentHTML('beforeend',
        '<style>* { transition: none !important } .tb-entra { opacity: 1 !important; translate: none !important }</style>');
        document.addEventListener('click', (e) => { if (e.target.closest('a[href]')) e.preventDefault(); }, true); }""")
    return ctx, page


def poner_tema(page, tema):
    page.evaluate("(t) => { document.documentElement.dataset.theme = t; }", tema)


def estilo(page, selector, prop):
    return page.locator(selector).first.evaluate("(e, p) => getComputedStyle(e)[p]", prop)


@pytest.mark.spec("IDV-008")
def test_colores_y_tipografias_de_la_marca(browser, base_url):
    """Fondo, texto, botón principal, foco y familias de la portada coinciden con DESIGN.md, en los dos temas."""
    ctx, page = abrir(browser, base_url, 1360)
    page.locator("[data-testid=cta-logo]").focus()
    page.keyboard.press("Tab")
    page.locator("[data-testid=cta-logo]").focus()
    for tema in ("light", "dark"):
        c = DESIGN[tema]
        poner_tema(page, tema)
        assert estilo(page, "body", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "html", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "body", "backgroundImage") == "none", "sin la cuadrícula de la marca vieja"
        assert estilo(page, "body", "color") == rgb(c["text"]), tema
        assert estilo(page, "[data-testid=cta-logo]", "backgroundColor") == rgb(c["primary"]), tema
        assert estilo(page, "[data-testid=cta-logo]", "color") == rgb(c["on-primary"]), tema
        assert estilo(page, ".tb-lead", "color") == rgb(c["text"]), tema        # la bajada se lee entera (rediseño)
        assert estilo(page, ".tb-hero h1 span", "color") == rgb(c["primary-text"]), tema
        assert estilo(page, ".tb-plan", "backgroundColor") == rgb(c["panel"]), tema
        foco = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.outlineColor] }")
        assert foco == ["solid", "2px", rgb(c["focus"])], (tema, foco)
    for sel in ("body", ".tb-hero h1", ".tb-sec-cab h2", ".tb-card h3", ".tb-btn", ".tb-marca-txt", ".tb-plan h3", ".tb-pie-col h2",
                "#tb-q", ".tb-filtro", ".tb-pie-nota", ".tb-plan-tag"):          # el buscador y los filtros no heredan la fuente solos
        assert UI in estilo(page, sel, "fontFamily"), sel
        assert estilo(page, sel, "textTransform") == "none", sel
    assert "Barlow" not in page.evaluate("[...document.fonts].map(f => f.family).join()")
    assert MONO in estilo(page, "#tb-n", "fontFamily"), "las cifras van en la mono"
    assert page.evaluate("document.querySelectorAll('.tb-card-3d').length") == 0
    ctx.close()


@pytest.mark.spec("IDV-008")
def test_sin_lema_y_sin_hueco_en_el_hero(browser, base_url):
    """CA7: no aparece el lema viejo (ni en el texto ni en el anillo). Rediseño (WEB-019): a 1360 px el texto va
    a la izquierda y la muestra (logo plano → pieza 3D) a la derecha, centradas entre sí y sin solaparse."""
    ctx, page = abrir(browser, base_url, 1360)
    texto = page.evaluate("document.body.innerText + ' ' + document.documentElement.outerHTML")
    for viejo in ("Despertá", "despertá", "tu tecnología", "tb-lema", "tb-pie-lema"):
        assert viejo not in texto, viejo
    anillo = page.locator(".tb-dial-txt").first.text_content().strip()
    assert anillo == " · ".join(["EL MOTORCITO"] * 7) + " ·", anillo
    caja = page.evaluate("""() => { const t = document.querySelector('.tb-hero-txt').getBoundingClientRect(),
        p = document.querySelector('.tb-muestra').getBoundingClientRect();
        return { centroT: (t.top + t.bottom) / 2, centroM: (p.top + p.bottom) / 2, alto: p.height, izq: p.left - t.right }; }""")
    assert abs(caja["centroT"] - caja["centroM"]) <= caja["alto"] * .2, ("centradas entre sí", caja)
    assert caja["izq"] >= 0, ("no se solapan", caja)
    ctx.close()


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_contraste_aa_en_la_portada_a_1360(browser, base_url, tema):
    """Todo texto de la portada llega a 4,5:1 en reposo, con el mouse encima, apretado, con el menú de
    celular abierto, en el pop-up de herramienta y en el ingreso."""
    ctx, page = abrir(browser, base_url, 1360)
    poner_tema(page, tema)
    medidas = {}

    def medir(nombre, raiz):
        r = page.evaluate(CONTRASTE, raiz)
        assert r["n"] > 0, nombre
        medidas[nombre] = r["min"]
        assert r["min"] >= 4.5, (tema, nombre, r)

    medir("pagina", "body")
    medir("buscador", ".tb-buscar")                                  # el texto de ejemplo del campo (placeholder)
    medir("anillo", ".tb-dial")                                      # el nombre en el anillo del logo (SVG)
    page.locator("#tb-q").fill("zzzz")                               # sin resultados: "No encontramos productos con esa búsqueda"
    page.wait_for_selector("[data-testid=sin-resultados]", state="visible")
    medir("sin-resultados", "[data-testid=sin-resultados]")
    page.locator("#tb-q").fill("")
    # mouse encima y apretado
    for nombre, sel in (("cta", "[data-testid=cta-logo]"), ("tutoriales", "[data-testid=cta-tutoriales]"),
                        ("productos", "[data-testid=cta-productos]"), ("filtro", "[data-testid=filtro-todos]"),
                        ("premium", "[data-testid=plan-premium-cta]"),
                        ("gratis", "[data-testid=plan-gratis-cta]"), ("ir", "[data-testid=ir-macetas]")):
        zona = ".tb-card" if nombre == "ir" else sel                  # la flecha no tiene texto: se mide su tarjeta
        el = page.locator(sel).first
        el.scroll_into_view_if_needed()
        el.hover()
        medir("hover-" + nombre, zona)
        page.mouse.down()
        medir("apretado-" + nombre, zona)
        page.mouse.up()
        page.keyboard.press("Escape")                                # "Crear cuenta gratis" abre el ingreso
        page.mouse.move(0, 0)
    # pop-up de herramienta
    page.locator("[data-testid=tool-macetas]").click()
    page.wait_for_selector("#tool-modal[open]")
    medir("popup", "#tool-modal .modal-box")
    el = page.locator("[data-testid=abrir-macetas]")
    el.hover()
    medir("popup-hover", "#tool-modal .modal-box")
    page.mouse.down()
    medir("popup-apretado", "#tool-modal .modal-box")
    page.mouse.up()
    page.keyboard.press("Escape")
    # ingreso
    el = page.locator("[data-testid=btn-ingresar]")
    el.hover()
    medir("hover-ingresar", "[data-testid=btn-ingresar]")
    page.mouse.down()
    medir("apretado-ingresar", "[data-testid=btn-ingresar]")
    page.mouse.up()                                                    # el clic abre el ingreso
    page.wait_for_selector("dialog[open] [data-testid=login-email]")
    page.locator("[data-testid=login-email]").fill("persona@ejemplo.test")
    medir("ingreso", "dialog[open] .modal-box")
    page.evaluate("document.querySelector('[data-testid=login-msg]').textContent = 'No pudimos ingresar'")
    medir("ingreso-aviso", "dialog[open] .modal-box")
    print("contraste mínimo %s: %.2f" % (tema, min(medidas.values())), medidas)
    ctx.close()


@pytest.mark.spec("IDV-008")
def test_celular_390_sin_desborde_ni_solapes_y_con_movimiento_reducido(browser, base_url):
    """A 390 px: sin scroll horizontal; primero el título y la acción principal, después la muestra, sin
    pisarse (rediseño, WEB-019); el menú abierto se lee (AA) y con movimiento reducido nada flota."""
    ctx, page = abrir(browser, base_url, 390, reducido=True)
    for tema in ("light", "dark"):
        poner_tema(page, tema)
        d = page.evaluate("""() => { const h1 = document.querySelector('.tb-hero h1').getBoundingClientRect(),
            c = document.querySelector('[data-testid=cta-logo]').getBoundingClientRect(),
            m = document.querySelector('.tb-muestra').getBoundingClientRect();
            return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                     h1Abajo: h1.bottom, ctaAbajo: c.bottom, ctaArriba: c.top, muestraArriba: m.top, h1Der: h1.right, vh: innerHeight }; }""")
        assert d["sw"] <= d["cw"], (tema, d)
        assert d["h1Abajo"] <= d["ctaArriba"] and d["ctaAbajo"] <= d["muestraArriba"], (tema, "el hero no se solapa", d)
        assert d["ctaAbajo"] <= d["vh"], (tema, "la acción principal se ve sin bajar", d)
        assert d["h1Der"] <= d["cw"], (tema, d)
        page.locator("[data-testid=btn-menu]").click()
        r = page.evaluate(CONTRASTE, ".tb-menu")
        assert r["n"] >= 5 and r["min"] >= 4.5, (tema, "menú", r)
        page.locator("[data-testid=btn-menu]").click()
    assert estilo(page, ".tb-muestra-pieza img", "animationName") == "none", "con movimiento reducido la pieza no flota"
    ctx.close()
    ctx, page = abrir(browser, base_url, 1360)
    assert estilo(page, ".tb-muestra-pieza img", "animationName") != "none", "sin preferencia, la pieza flota"
    ctx.close()


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("rol", ["usuario", "pro", "admin"])
def test_menu_de_cuenta_y_etiquetas_de_rol_se_leen_y_calidad_va_centrada(browser, base_url, rol):
    """Con sesión: la etiqueta del rol y el menú de la cuenta llegan a 4,5:1 en los dos temas; y en el menú del
    celular el enlace "Calidad" (solo admin) queda centrado en su renglón, como los demás."""
    ctx, page = abrir(browser, base_url, 1360, rol=rol)
    page.locator("[data-testid=btn-cuenta]").click()
    page.wait_for_selector("[data-testid=menu-cuenta]", state="visible")
    for tema in ("light", "dark"):
        poner_tema(page, tema)
        r = page.evaluate(CONTRASTE, "[data-testid=menu-cuenta]")
        assert r["n"] >= 4 and r["min"] >= 4.5, (tema, rol, r)
        assert page.locator("[data-testid=rol]").count() == 1
        r = page.evaluate(CONTRASTE, "[data-testid=rol]")
        assert r["n"] == 1 and r["min"] >= 4.5, (tema, rol, "etiqueta del rol", r)
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("[data-testid=btn-menu]").click()
    enlace = page.locator("[data-testid=link-calidad]")
    assert enlace.is_visible() == (rol == "admin"), rol
    if rol == "admin":
        m = enlace.evaluate("""(a) => { const r = document.createRange(); r.selectNodeContents(a);
            const t = r.getBoundingClientRect(), b = a.getBoundingClientRect();
            return { arriba: t.top - b.top, abajo: b.bottom - t.bottom, alto: b.height, display: getComputedStyle(a).display }; }""")
        assert m["alto"] >= 50, m
        # el renglón lleva 1 px de filete abajo: centrado es hasta 4 px de diferencia; pegado arriba son 0 contra ~30
        assert m["arriba"] >= 8 and abs(m["arriba"] - m["abajo"]) <= 4, ("Calidad pegado arriba del renglón", m)


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_boton_principal_deshabilitado_se_distingue_en_el_ingreso(browser, base_url, tema):
    """En los diálogos de la portada el botón principal deshabilitado no se ve igual que el habilitado
    (relleno, borde o texto calculados distintos) y su texto también llega a 4,5:1."""
    ctx, page = abrir(browser, base_url, 1360)
    poner_tema(page, tema)
    page.locator("[data-testid=btn-ingresar]").click()
    page.wait_for_selector("dialog[open] [data-testid=login-ok]")
    page.mouse.move(0, 0)
    sel = "dialog[open] [data-testid=login-ok]"
    props = ("backgroundColor", "borderTopColor", "color", "opacity")
    leer = "(e, ps) => ps.map((p) => getComputedStyle(e)[p])"
    habilitado = page.locator(sel).evaluate(leer, list(props))
    assert page.evaluate(CONTRASTE, sel)["min"] >= 4.5
    page.locator(sel).evaluate("(e) => { e.disabled = true; }")
    deshabilitado = page.locator(sel).evaluate(leer, list(props))
    assert habilitado != deshabilitado, (tema, habilitado, deshabilitado)
    r = page.evaluate(CONTRASTE, sel)
    assert r["min"] >= 4.5, (tema, r)
    ctx.close()


@pytest.mark.spec("IDV-015")
def test_la_boquilla_traza_el_sello(browser, base_url):
    """Opción 3 del dueño: una boquilla de impresora 3D recorre el anillo y deja el trazo de filamento."""
    ctx, page = abrir(browser, base_url, 1360)
    assert page.locator("[data-testid=sello-traza]").count() == 1
    assert page.locator("[data-testid=sello-boquilla] rect, [data-testid=sello-boquilla] path").count() == 3
    assert estilo(page, "[data-testid=sello-traza]", "animationName") == "tb-traza"
    assert estilo(page, "[data-testid=sello-boquilla]", "animationName") == "tb-boquilla"
    # la boquilla se mueve: dos fotos separadas por un rato dan ángulos distintos
    giro = "getComputedStyle(document.querySelector('[data-testid=sello-boquilla]')).transform"
    a = page.evaluate(giro)
    page.wait_for_timeout(900)
    assert page.evaluate(giro) != a
    ctx.close()
    ctx, page = abrir(browser, base_url, 1360, reducido=True)
    assert estilo(page, "[data-testid=sello-traza]", "animationName") == "none"
    assert estilo(page, "[data-testid=sello-boquilla]", "animationName") == "none"
    assert estilo(page, "[data-testid=sello-traza]", "strokeDasharray").replace("px", "").split(",")[0].strip() == "300"
    m = page.evaluate(giro)                                          # rotate(300deg) = matrix(cos, sin, ...)
    cos_, sin_ = [float(x) for x in m[m.index("(") + 1:].split(",")[:2]]
    assert abs(cos_ - 0.5) < 0.01 and abs(sin_ + 0.866) < 0.01, m
    anillo = page.locator(".tb-dial-txt").first.text_content().strip()
    assert anillo == " · ".join(["EL MOTORCITO"] * 7) + " ·"
    ctx.close()


IG = "https://www.instagram.com/elmotorcito3d/"
GENERADORES = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "logo"]


@pytest.mark.spec("IDV-016")
def test_el_instagram_de_el_motorcito_en_toda_la_web(browser, base_url):
    """El Instagram propio (@elmotorcito3d) en la portada y en el pie de cada generador."""
    ctx, page = abrir(browser, base_url, 1360)
    red = page.locator("[data-testid=red-instagram]")
    assert red.get_attribute("href") == IG and "@elmotorcito3d" in red.text_content()
    assert page.locator("[data-testid=plan-premium-cta]").get_attribute("href") == IG
    for g in GENERADORES:
        page.goto(base_url + g + ".html", wait_until="domcontentloaded")
        a = page.locator("footer.foot [data-testid=pie-instagram]")
        assert a.count() == 1, g
        assert a.get_attribute("href") == IG and a.get_attribute("target") == "_blank", g
        assert a.get_attribute("rel") == "noopener noreferrer" and "@elmotorcito3d" in a.text_content(), g
    ctx.close()
    for raiz, _, archivos in os.walk("web"):
        for f in archivos:
            if f.endswith((".html", ".js", ".css")):
                assert "tecnobearr" not in open(os.path.join(raiz, f), encoding="utf-8").read().lower(), f


def _en(page, ms):
    page.evaluate("(t) => document.getAnimations().forEach((a) => { a.pause(); a.currentTime = t; })", ms)
    page.wait_for_timeout(80)


def _cartel(page):
    return page.evaluate("""() => [...document.querySelectorAll('[data-testid=sello-estado] > span')]
        .filter((s) => getComputedStyle(s).visibility === 'visible').map((s) => s.textContent.trim()).join(' | ')""")


def _fichas_visibles(page):
    return page.evaluate("""() => [...document.querySelectorAll('.tb-ficha')].filter((g) => getComputedStyle(g).visibility === 'visible'
        && g.getBoundingClientRect().width > 20).length""")


@pytest.mark.spec("IDV-017")
def test_el_sello_exporta_los_archivos(browser, base_url):
    ctx, page = abrir(browser, base_url, 1360)
    fichas = page.locator(".tb-ficha text").all_text_contents()
    assert fichas == ["3MF", "STL", "PDF"]
    assert estilo(page, ".tb-ficha--1", "animationName") == "tb-ficha-1"
    _en(page, 3000)                                   # a mitad de la vuelta: generando, con porcentaje
    txt = _cartel(page)
    assert txt.startswith("Generando archivos"), txt
    pct = int(page.evaluate("getComputedStyle(document.querySelector('[data-testid=sello-estado] i')).getPropertyValue('--tb-pct')"))
    assert 1 <= pct <= 99, pct
    assert _fichas_visibles(page) == 0
    _en(page, 7900)                                   # cerró la vuelta: listo y salen las fichas
    assert _cartel(page).startswith("¡Listo!"), _cartel(page)
    assert _fichas_visibles(page) >= 2
    for tema in ("light", "dark"):
        poner_tema(page, tema)
        r = page.evaluate(CONTRASTE, "[data-testid=sello-estado]")
        assert r["min"] >= 4.5, (tema, r)
    ctx.close()
    ctx, page = abrir(browser, base_url, 390, reducido=True)
    assert estilo(page, ".tb-ficha--1", "animationName") == "none"
    assert _fichas_visibles(page) == 0
    assert _cartel(page) == "¡Listo! · 3MF · STL · PDF"
    d = page.evaluate("""() => { const c = document.querySelector('[data-testid=sello-estado]').getBoundingClientRect(),
        p = document.querySelector('.tb-placa').getBoundingClientRect();
        return [c.left >= p.left, c.right <= p.right, c.bottom <= p.bottom]; }""")
    assert all(d), d
    ctx.close()
