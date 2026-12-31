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


def abrir(browser, base_url, ancho, reducido=False, rol="usuario"):   # WEB-046: la navegación es con sesión
    ctx = browser.new_context(viewport={"width": ancho, "height": 900 if ancho > 600 else 844}, color_scheme="light",
                              reduced_motion="reduce" if reducido else "no-preference")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: '%s', email: '%s@ejemplo.test'};" % (rol, rol))
    page = ctx.new_page()
    page.route("**/*.webp", lambda r: r.abort())
    page.goto(base_url + "herramientas.html")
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
    page.locator("[data-testid=cta-nuevo]").focus()
    page.keyboard.press("Tab")
    page.locator("[data-testid=cta-nuevo]").focus()
    for tema in ("light", "dark"):
        c = DESIGN[tema]
        poner_tema(page, tema)
        assert estilo(page, "body", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "html", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "body", "backgroundImage") == "none", "sin la cuadrícula de la marca vieja"
        assert estilo(page, "body", "color") == rgb(c["text"]), tema
        assert estilo(page, "[data-testid=cta-nuevo]", "backgroundColor") == rgb(c["primary"]), tema
        assert estilo(page, "[data-testid=cta-nuevo]", "color") == rgb(c["on-primary"]), tema
        assert estilo(page, ".tb-card", "backgroundColor") == rgb(c["panel"]), tema
        foco = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.outlineColor] }")
        assert foco == ["solid", "2px", rgb(c["focus"])], (tema, foco)
    for sel in ("body", "[data-testid=home-titulo]", ".tb-card h3", ".tb-btn", ".tb-marca-txt",
                "#tb-q", ".tb-filtro", "#tb-orden"):
        assert UI in estilo(page, sel, "fontFamily"), sel
        assert estilo(page, sel, "textTransform") == "none", sel
    assert "Barlow" not in page.evaluate("[...document.fonts].map(f => f.family).join()")
    assert MONO in estilo(page, "#tb-n", "fontFamily"), "las cifras van en la mono"
    assert page.evaluate("document.querySelectorAll('.tb-card-3d').length") == 0
    ctx.close()


@pytest.mark.spec("IDV-008")
def test_sin_lema_y_sin_hueco_en_el_hero(browser, base_url):
    """CA7: no aparece el lema viejo; a 1360 px el rail izquierdo y el contenido no se solapan."""
    ctx, page = abrir(browser, base_url, 1360)
    texto = page.evaluate("document.body.innerText + ' ' + document.documentElement.outerHTML")
    for viejo in ("Despertá", "despertá", "tu tecnología", "tb-lema", "tb-pie-lema"):
        assert viejo not in texto, viejo
    caja = page.evaluate("""() => { const r = document.querySelector('#shell-rail').getBoundingClientRect(),
        m = document.querySelector('#contenido').getBoundingClientRect();
        return { railDer: r.right, mainIzq: m.left }; }""")
    assert caja["railDer"] <= caja["mainIzq"] + 1, ("no se solapan", caja)
    ctx.close()


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_contraste_aa_en_la_portada_a_1360(browser, base_url, tema):
    """Todo texto de la portada llega a 4,5:1 en reposo, con el mouse encima, apretado, en el drawer del
    celular, en el pop-up de herramienta, en modal-planes y en el ingreso."""
    ctx, page = abrir(browser, base_url, 1360, rol="visitante")     # el ingreso es del visitante
    poner_tema(page, tema)
    medidas = {}

    def medir(nombre, raiz):
        r = page.evaluate(CONTRASTE, raiz)
        assert r["n"] > 0, nombre
        medidas[nombre] = r["min"]
        assert r["min"] >= 4.5, (tema, nombre, r)

    medir("pagina", "body")
    medir("topbar", "#shell-topbar")
    medir("aviso-cuenta", "[data-testid=aviso-cuenta]")              # WEB-046: sin sesión, la recomendación
    page.locator("#tb-q").fill("zzzz")
    page.wait_for_selector("[data-testid=sin-resultados]", state="visible")
    medir("sin-resultados", "[data-testid=sin-resultados]")
    page.locator("#tb-q").fill("")
    # mouse encima y apretado
    for nombre, sel in (("cta", "[data-testid=cta-nuevo]"), ("filtro", "[data-testid=filtro-todos]"),
                        ("ir", "[data-testid=ir-macetas]")):
        zona = ".tb-card" if nombre == "ir" else sel
        el = page.locator(sel).first
        el.scroll_into_view_if_needed()
        el.hover()
        medir("hover-" + nombre, zona)
        page.mouse.down()
        medir("apretado-" + nombre, zona)
        page.mouse.up()
        page.mouse.move(0, 0)
    # modal-planes (el visitante no tiene la barra lateral: entra por el link #planes)
    page.goto(base_url + "herramientas.html#planes")
    page.wait_for_selector("[data-testid=modal-planes][open]")
    poner_tema(page, tema)
    medir("planes", "[data-testid=modal-planes] .modal-box")
    for nombre, sel in (("premium", "[data-testid=plan-premium-cta]"), ("gratis", "[data-testid=plan-gratis-cta]")):
        el = page.locator(sel).first
        el.hover()
        medir("hover-" + nombre, sel)
        page.mouse.down()
        medir("apretado-" + nombre, sel)
        page.mouse.up()
        if page.locator("[data-testid=login]").is_visible():
            page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.querySelector('[data-testid=modal-planes]').open")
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
    page.mouse.up()
    page.wait_for_selector("dialog[open] [data-testid=login-email]")
    page.locator("[data-testid=login-email]").fill("persona@ejemplo.test")
    medir("ingreso", "dialog[open] .modal-box")
    page.evaluate("document.querySelector('[data-testid=login-msg]').textContent = 'No pudimos ingresar'")
    medir("ingreso-aviso", "dialog[open] .modal-box")
    ctx.close()
    # la barra lateral es con sesión (WEB-046)
    ctx, page = abrir(browser, base_url, 1360)
    poner_tema(page, tema)
    medir("rail", "#shell-rail")
    print("contraste mínimo %s: %.2f" % (tema, min(medidas.values())), medidas)
    ctx.close()


@pytest.mark.spec("IDV-008")
def test_celular_390_sin_desborde_ni_solapes_y_con_movimiento_reducido(browser, base_url):
    """A 390 px: sin scroll horizontal; título y buscador sin pisarse; drawer se lee (AA) y con movimiento reducido no hay transiciones."""
    ctx, page = abrir(browser, base_url, 390, reducido=True)
    for tema in ("light", "dark"):
        poner_tema(page, tema)
        d = page.evaluate("""() => { const h1 = document.querySelector('[data-testid=home-titulo]').getBoundingClientRect(),
            b = document.querySelector('[data-testid=buscar]').getBoundingClientRect();
            return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                     h1Arriba: h1.top, bAbajo: b.bottom, h1Der: h1.right }; }""")
        assert d["sw"] <= d["cw"], (tema, d)
        assert d["bAbajo"] <= d["h1Arriba"] + 1, (tema, "topbar y título no se solapan", d)
        assert d["h1Der"] <= d["cw"], (tema, d)
        page.locator("[data-testid=btn-menu]").click()
        r = page.evaluate(CONTRASTE, "#shell-drawer aside")
        assert r["n"] >= 5 and r["min"] >= 4.5, (tema, "drawer", r)
        page.keyboard.press("Escape")
    assert estilo(page, ".tb-card", "transitionDuration") in ("0s", "0.01ms", "1e-05s", "0s, 0s"), "con movimiento reducido no anima"
    ctx.close()


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("rol", ["usuario", "pro", "admin"])
def test_menu_de_cuenta_y_etiquetas_de_rol_se_leen_y_calidad_va_centrada(browser, base_url, rol):
    """Con sesión: la etiqueta del rol y el menú de la cuenta llegan a 4,5:1 en los dos temas; Calidad solo para admin."""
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
    assert page.locator("[data-testid=link-calidad]").is_visible() == (rol == "admin"), rol
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("[data-testid=btn-menu]").click()
    enlace = page.locator("[data-testid=drawer-calidad]")
    assert enlace.is_visible() == (rol == "admin"), rol
    ctx.close()


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_boton_principal_deshabilitado_se_distingue_en_el_ingreso(browser, base_url, tema):
    """En los diálogos de la portada el botón principal deshabilitado no se ve igual que el habilitado
    (relleno, borde o texto calculados distintos) y su texto también llega a 4,5:1."""
    ctx, page = abrir(browser, base_url, 1360, rol="visitante")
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


IG = "https://www.instagram.com/elmotorcito3d/"
GENERADORES = ["macetas", "mate", "sopa", "topper", "chapita", "trofeo", "banda", "llaveros", "medallas", "logo"]


@pytest.mark.spec("IDV-016")
def test_el_instagram_de_el_motorcito_en_toda_la_web(browser, base_url):
    """El Instagram propio (@elmotorcito3d) en la portada (pie y modal de planes) y en el pie de cada generador."""
    ctx, page = abrir(browser, base_url, 1360)
    red = page.locator("[data-testid=red-instagram]")
    assert red.get_attribute("href") == IG and "@elmotorcito3d" in red.text_content()
    page.locator("[data-testid=nav-planes]").click()
    page.wait_for_selector("[data-testid=modal-planes][open]")
    assert page.locator("[data-testid=plan-premium-cta]").get_attribute("href") == IG
    page.keyboard.press("Escape")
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


@pytest.mark.spec("IDV-008")
@pytest.mark.parametrize("ancho", [1887, 1360, 390])
def test_buscador_lupa_y_atajo_centrados(browser, base_url, ancho):
    """La lupa y el ⌘K del buscador van centrados en la altura del campo (antes quedaban pegados arriba)."""
    ctx, page = abrir(browser, base_url, ancho)
    d = page.evaluate("""() => { const q = document.querySelector('[data-testid=buscar]'), l = q.closest('label');
        const c = (e) => { const b = e.getBoundingClientRect(); return b.height ? (b.top + b.bottom) / 2 : null; };
        return { campo: c(q), lupa: c(l.querySelector('svg')), atajo: c(l.querySelector('kbd')) }; }""")
    assert abs(d["lupa"] - d["campo"]) <= 1.5, d
    if d["atajo"] is not None:                      # el ⌘K solo se ve en pantallas anchas
        assert abs(d["atajo"] - d["campo"]) <= 1.5, d
    ctx.close()
