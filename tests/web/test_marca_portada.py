# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""La portada usa los colores y las tipografías de la marca y no muestra el lema viejo
(IDV-008, CA1 y CA7 del encargo 044). Lo que calcula el navegador, en los dos temas, contra DESIGN.md.
La portada se abre una vez por tamaño; no hace falta el motor ni las fotos."""
import os

import pytest
import yaml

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


# Contraste de todo texto visible dentro de `raiz`: el color del texto contra el fondo que se ve
# (se compone con los fondos de los ancestros; los degradés suaves se leen por lo que tienen debajo).
CONTRASTE = """(raiz) => {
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
  const r = raiz instanceof Element ? raiz : document.querySelector(raiz);
  const els = [r, ...r.querySelectorAll('*')].filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())
    && e.getClientRects().length && !e.closest('.tb-sr, svg, [hidden]') && getComputedStyle(e).visibility !== 'hidden');
  let min = 99, peor = '';
  for (const e of els) { const cs = getComputedStyle(e); const f = fondo(e); const t = rgba(cs.color).map((v, i) => i < 3 ? v * rgba(cs.color)[3] + f[i] * (1 - rgba(cs.color)[3]) : v);
    const a = lum(t), b = lum(f); const k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    if (k < min) { min = k; peor = e.className + ' | ' + e.textContent.trim().slice(0, 30); } }
  return { min, peor, n: els.length };
}"""


def abrir(browser, base_url, ancho, reducido=False):
    ctx = browser.new_context(viewport={"width": ancho, "height": 900 if ancho > 600 else 844}, color_scheme="light",
                              reduced_motion="reduce" if reducido else "no-preference")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'visitante'};")
    page = ctx.new_page()
    page.route("**/*.webp", lambda r: r.abort())
    page.goto(base_url + "index.html")
    page.wait_for_selector("[data-testid=btn-ingresar]")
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
    page.locator("[data-testid=cta-explorar]").focus()
    page.keyboard.press("Tab")
    page.locator("[data-testid=cta-explorar]").focus()
    for tema in ("light", "dark"):
        c = DESIGN[tema]
        poner_tema(page, tema)
        assert estilo(page, "body", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "html", "backgroundColor") == rgb(c["canvas"]), tema
        assert estilo(page, "body", "backgroundImage") == "none", "sin la cuadrícula de la marca vieja"
        assert estilo(page, "body", "color") == rgb(c["text"]), tema
        assert estilo(page, "[data-testid=cta-explorar]", "backgroundColor") == rgb(c["primary"]), tema
        assert estilo(page, "[data-testid=cta-explorar]", "color") == rgb(c["on-primary"]), tema
        assert estilo(page, ".tb-lead", "color") == rgb(c["text-muted"]), tema
        assert estilo(page, ".tb-hero h1 span", "color") == rgb(c["primary-text"]), tema
        assert estilo(page, ".tb-plan", "backgroundColor") == rgb(c["panel"]), tema
        foco = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, s.outlineWidth, s.outlineColor] }")
        assert foco == ["solid", "2px", rgb(c["focus"])], (tema, foco)
    for sel in ("body", ".tb-hero h1", ".tb-sec-cab h2", ".tb-card h3", ".tb-btn", ".tb-marca-txt", ".tb-plan h3", ".tb-pie-col h2"):
        assert UI in estilo(page, sel, "fontFamily"), sel
        assert estilo(page, sel, "textTransform") == "none", sel
    assert "Barlow" not in page.evaluate("[...document.fonts].map(f => f.family).join()")
    assert MONO in estilo(page, "#tb-n", "fontFamily"), "las cifras van en la mono"
    assert page.evaluate("document.querySelectorAll('.tb-card-3d').length") == 0
    ctx.close()


@pytest.mark.spec("IDV-008")
def test_sin_lema_y_sin_hueco_en_el_hero(browser, base_url):
    """CA7: no aparece el lema viejo (ni en el texto ni en el anillo) y a 1360 px la placa queda centrada
    junto a la lista, sin dejar un hueco abajo."""
    ctx, page = abrir(browser, base_url, 1360)
    texto = page.evaluate("document.body.innerText + ' ' + document.documentElement.outerHTML")
    for viejo in ("Despertá", "despertá", "tu tecnología", "tb-lema", "tb-pie-lema"):
        assert viejo not in texto, viejo
    anillo = page.locator(".tb-dial-txt").first.text_content().strip()
    assert anillo == " · ".join(["EL MOTORCITO"] * 7) + " ·", anillo
    caja = page.evaluate("""() => { const t = document.querySelector('.tb-hero-txt').getBoundingClientRect(),
        p = document.querySelector('.tb-placa').getBoundingClientRect();
        return { arriba: p.top - t.top, abajo: t.bottom - p.bottom, alto: p.height, izq: p.left - t.right }; }""")
    assert caja["arriba"] >= 0 and caja["abajo"] >= 0, caja
    assert abs(caja["arriba"] - caja["abajo"]) <= 4, ("centrada junto al texto", caja)
    assert caja["abajo"] < caja["alto"] * .4, ("sin hueco debajo de la placa", caja)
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
    # mouse encima y apretado
    for nombre, sel in (("cta", "[data-testid=cta-explorar]"), ("tutoriales", "[data-testid=cta-tutoriales]"),
                        ("indice", "[data-testid=indice-macetas]"), ("filtro", "[data-testid=filtro-impresion]"),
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
    """A 390 px: sin scroll horizontal, la placa va sobre el texto sin pisarlo, el menú abierto se lee
    (AA) y con movimiento reducido el logo no flota."""
    ctx, page = abrir(browser, base_url, 390, reducido=True)
    for tema in ("light", "dark"):
        poner_tema(page, tema)
        d = page.evaluate("""() => { const h1 = document.querySelector('.tb-hero h1').getBoundingClientRect(),
            p = document.querySelector('.tb-placa').getBoundingClientRect();
            return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                     placaAbajo: p.bottom, h1Arriba: h1.top, h1Der: h1.right }; }""")
        assert d["sw"] <= d["cw"], (tema, d)
        assert d["placaAbajo"] <= d["h1Arriba"], (tema, "el hero no se solapa", d)
        assert d["h1Der"] <= d["cw"], (tema, d)
        page.locator("[data-testid=btn-menu]").click()
        r = page.evaluate(CONTRASTE, ".tb-menu")
        assert r["n"] >= 6 and r["min"] >= 4.5, (tema, "menú", r)
        page.locator("[data-testid=btn-menu]").click()
    assert estilo(page, "[data-testid=logo-hero]", "animationName") == "none", "con movimiento reducido el logo no flota"
    ctx.close()
    ctx, page = abrir(browser, base_url, 1360)
    assert estilo(page, "[data-testid=logo-hero]", "animationName") != "none", "sin preferencia, el logo flota"
    ctx.close()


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
