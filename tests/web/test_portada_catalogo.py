# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Portada, catálogo y buscador del rediseño (WEB-019, WEB-020, WEB-021).
Los casos de búsqueda vienen de tests/web/datos/busqueda.json (BUS-01…BUS-16)."""
import json
import os

import pytest

T = "[data-testid=%s]"
DATOS = os.path.join(os.path.dirname(__file__), "datos")
CASOS = json.load(open(os.path.join(DATOS, "busqueda.json"), encoding="utf-8"))["casos"]
FILTROS = {"Con mi logo": "logo", "Con nombres": "nombres", "Eventos": "eventos", "Hogar y plantas": "hogar",
           "Mascotas": "mascotas", "Juegos y educación": "juegos"}


def abrir(browser, base_url, ancho=1366, alto=900, rol="usuario"):   # WEB-046: la navegación es con sesión
    ctx = browser.new_context(viewport={"width": ancho, "height": alto}, reduced_motion="reduce")
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": rol}))
    pg = ctx.new_page()
    pg.errores = []
    pg.on("console", lambda m: pg.errores.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.errores.append(str(e)))
    pg.goto(base_url + "herramientas.html")
    pg.wait_for_selector(T % "card-logo")
    return ctx, pg


def rutas(pg, ids):
    return pg.evaluate("(ids) => ids.map((id) => window.__buscador.porId[id].ruta)", ids)


@pytest.fixture
def portada(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    yield pg
    ctx.close()


@pytest.mark.spec("WEB-020")
@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_casos_de_busqueda(portada, caso):
    pg = portada
    f = FILTROS.get(caso.get("filtro"), "todos")
    r = pg.evaluate("([q, f]) => window.__buscador.buscar(q, f)", [caso["consulta"], f])
    R, F, S = rutas(pg, r["resultados"]), rutas(pg, r["fuera"]), rutas(pg, r["sugerencias"])
    assert len(set(R)) == len(R), "resultados duplicados"
    for x in caso.get("incluye", []):
        assert x in R, (x, R)
    if "primero" in caso:
        assert R and R[0] == caso["primero"], R
    if "mismoConjuntoQue" in caso:
        otro = next(c for c in CASOS if c["id"] == caso["mismoConjuntoQue"])
        r2 = pg.evaluate("([q, f]) => window.__buscador.buscar(q, f)", [otro["consulta"], FILTROS.get(otro.get("filtro"), "todos")])
        assert sorted(rutas(pg, r2["resultados"])) == sorted(R)
    for x in caso.get("resultadosOSugerenciasIncluyen", []):
        assert x in R or x in S, (x, R, S)
    if "coincidencias" in caso:
        assert len(R) == caso["coincidencias"], R
    if caso.get("mostrarFueraDeFiltro"):
        assert F, "el filtro tapa coincidencias y tienen que poder verse"
    if "primeroAlQuitarFiltro" in caso:
        r3 = pg.evaluate("(q) => window.__buscador.buscar(q, 'todos')", caso["consulta"])
        assert rutas(pg, r3["resultados"])[0] == caso["primeroAlQuitarFiltro"]


def visibles(pg):
    return pg.evaluate("() => [...document.querySelectorAll('.tb-card:not([hidden])')].map((li) => li.dataset.id)")


def buscar_ui(pg, q, filtro="todos"):
    pg.locator(T % ("filtro-" + filtro)).click()
    pg.locator(T % "buscar").fill(q)


@pytest.mark.spec("WEB-020")
def test_buscador_en_la_interfaz(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    buscar_ui(pg, " LLAVEROS  CON  LOGO ")
    assert visibles(pg)[0] == "logo"
    assert pg.locator(T % "contador").inner_text() == str(len(visibles(pg)))
    buscar_ui(pg, "llaveros con nombre")
    assert visibles(pg)[0] == "llaveros"
    buscar_ui(pg, "llavero")
    assert set(visibles(pg)) >= {"logo", "llaveros"}
    # el filtro tapa la coincidencia: se avisa y se puede ver
    buscar_ui(pg, "llaveros con logo", "mascotas")
    assert visibles(pg) == [] and pg.locator(T % "fuera-de-filtro").is_visible()
    pg.locator(T % "ver-fuera-de-filtro").click()
    assert visibles(pg)[0] == "logo"
    assert pg.locator(T % "filtro-todos").get_attribute("aria-pressed") == "true"
    # sugerencias aparte de los resultados
    buscar_ui(pg, "empresa")
    assert pg.locator(T % "sugerencias").is_visible() and pg.locator(T % "sugerencia-logo").is_visible()
    buscar_ui(pg, "souvenir")
    assert pg.locator(T % "sugerencia-logo").is_visible() and pg.locator(T % "sugerencia-llaveros").is_visible()
    # sin coincidencias: ejemplos y limpiar
    buscar_ui(pg, "zzzxq8147", "eventos")
    assert visibles(pg) == [] and pg.locator(T % "sin-resultados").is_visible()
    assert pg.locator(T % "ejemplo-llavero").is_visible()
    pg.locator(T % "limpiar-busqueda").click()
    assert len(visibles(pg)) == 10 and pg.locator(T % "buscar").input_value() == ""
    assert pg.locator(T % "filtro-todos").get_attribute("aria-pressed") == "true"
    pg.locator(T % "buscar").fill("zzzxq8147")
    pg.locator(T % "ejemplo-maceta").click()
    assert visibles(pg)[0] == "macetas"
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-019")
def test_portada_dice_que_hacer(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    assert " ".join(pg.locator(T % "home-titulo").inner_text().split()) == "Catálogo de Generadores"
    assert pg.locator(T % "cta-nuevo").get_attribute("href") == "logo.html"
    assert pg.locator(T % "uso-comercial").is_visible()
    assert pg.locator(T % "nav-explorar").is_visible()
    assert pg.locator(T % "nav-colecciones").is_visible()
    assert pg.locator(T % "nav-planes").is_visible()
    assert pg.locator(T % "nav-ayuda").is_visible()
    for ancla in ("#herramientas", "#categorias", "#productos", "#contacto"):
        assert pg.locator(ancla).count() == 1, ancla
    # la portada no inicia el motor 3D
    assert pg.evaluate("() => !window.__edenViewer && !document.querySelector('canvas')")
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-019")
def test_crear_llavero_abre_el_editor_sin_pedir_cuenta(browser, base_url):
    ctx, pg = abrir(browser, base_url, rol="visitante")
    pg.locator(T % "cta-nuevo").click()
    pg.wait_for_url("**/logo.html")
    pg.wait_for_function("window.__logo && window.__logo.builds >= 1", timeout=60_000)
    assert pg.evaluate("document.querySelectorAll('dialog[open]').length") == 0
    ctx.close()


@pytest.mark.spec("WEB-021")
def test_tarjetas_y_detalles_con_teclado(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    ids = pg.evaluate("Object.keys(window.__buscador.porId)")
    assert len(ids) == 10
    for i in ids:
        assert pg.locator(T % ("accion-" + i)).is_visible() and pg.locator(T % ("tool-" + i)).is_visible()
        assert pg.evaluate("(i) => (window.__buscador.porId[i].necesidades || []).length", i) >= 1, i
        assert pg.locator(T % ("foto-" + i)).get_attribute("href") == pg.locator(T % ("ir-" + i)).get_attribute("href")
    det = pg.locator(T % "tool-mate")
    det.focus()
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#mate-modal[open]")
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('#mate-modal').open")
    assert pg.evaluate("document.activeElement.dataset.testid") == "tool-mate"
    pg.keyboard.press("Tab")
    assert pg.evaluate("document.activeElement.dataset.testid") != "tool-mate"
    ctx.close()


@pytest.mark.spec("WEB-021")
def test_volver_del_editor_recupera_busqueda_filtro_y_posicion(browser, base_url):
    ctx, pg = abrir(browser, base_url, ancho=390, alto=800)
    pg.locator(T % "filtro-nombres").click()
    pg.locator(T % "buscar").fill("llavero")
    pg.locator(T % "card-llaveros").scroll_into_view_if_needed()
    pg.mouse.wheel(0, 120)
    pg.wait_for_timeout(400)
    y = pg.evaluate("scrollY")
    pg.locator(T % "ir-llaveros").click()
    pg.wait_for_url("**/llaveros.html")
    pg.go_back()
    pg.wait_for_selector(T % "card-llaveros")
    pg.wait_for_timeout(500)
    assert pg.locator(T % "buscar").input_value() == "llavero"
    assert pg.locator(T % "filtro-nombres").get_attribute("aria-pressed") == "true"
    assert visibles(pg) == ["llaveros"]
    assert abs(pg.evaluate("scrollY") - y) < 80
    assert pg.locator(T % "ir-llaveros").is_visible()
    ctx.close()


@pytest.mark.spec("WEB-033")
def test_app_shell_responsive_impresora_recientes_y_calidad_solo_admin(browser, base_url):
    for ancho, alto in ((390, 844), (768, 1024), (1366, 900)):
        ctx, pg = abrir(browser, base_url, ancho=ancho, alto=alto, rol="usuario")
        over = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert over <= 0, (ancho, over)
        assert pg.locator(T % "shell-topbar").is_visible()
        assert pg.locator(T % "btn-feedback").count() == 1
        if ancho >= 768:
            assert pg.locator(T % "shell-rail").is_visible()
            assert not pg.locator(T % "shell-bottom").is_visible()
            assert not pg.locator(T % "link-calidad").is_visible()
        else:
            assert not pg.locator(T % "shell-rail").is_visible()
            assert pg.locator(T % "shell-bottom").is_visible()
            assert pg.locator(T % "btn-menu").is_visible()
        ctx.close()

    for rol in ("visitante", "usuario", "pro", "admin"):
        ctx, pg = abrir(browser, base_url, ancho=390, alto=844, rol=rol)
        med = pg.evaluate("""() => {
            const tb = document.querySelector('[data-testid=shell-topbar]');
            const r = tb.getBoundingClientRect();
            const ctrls = [...tb.querySelectorAll('button, a, input, select')]
                .filter(e => e.offsetParent !== null)
                .map(e => {
                    const er = e.getBoundingClientRect();
                    return { id: e.dataset.testid || e.id || e.tagName, w: Math.round(er.width), h: Math.round(er.height) };
                });
            return { height: Math.round(r.height), scrollWidth: document.documentElement.scrollWidth, ctrls };
        }""")
        assert med["height"] <= 116, (rol, med)
        assert med["scrollWidth"] == 390, (rol, med)
        assert all(c["w"] >= 44 and c["h"] >= 44 for c in med["ctrls"]), (rol, med["ctrls"])
        ctx.close()

    # admin ve link-calidad; selector de impresora persiste en localStorage["tb-impresora"]
    ctx, pg = abrir(browser, base_url, ancho=1366, alto=900, rol="admin")
    assert pg.locator(T % "link-calidad").is_visible()
    pg.select_option(T % "selector-impresora", "Bambu Lab A1 mini")
    assert pg.evaluate("localStorage.getItem('tb-impresora')") == "Bambu Lab A1 mini"
    pg.reload()
    pg.wait_for_selector(T % "selector-impresora")
    assert pg.locator(T % "selector-impresora").input_value() == "Bambu Lab A1 mini"
    # recientes se actualizan al abrir tarjetas (hasta 3)
    pg.evaluate("() => document.addEventListener('click', (e) => { if (e.target.closest('a[href]')) e.preventDefault(); }, true)")
    for tid in ("ir-mate", "ir-macetas", "ir-topper", "ir-llaveros"):
        pg.locator(T % tid).click()
    rec = pg.evaluate("JSON.parse(localStorage.getItem('tb-recientes') || '[]')")
    assert [x["id"] for x in rec] == ["llaveros", "topper", "macetas"]
    assert pg.locator(T % "shell-recientes" + " [data-reciente-id]").count() == 3
    ctx.close()


@pytest.mark.spec("WEB-034")
def test_explorar_ordenamiento_atajo_cmdk_y_miniaturas_16_9(browser, base_url):
    ctx, pg = abrir(browser, base_url)
    # ⌘K / Ctrl+K enfoca el buscador
    pg.keyboard.press("Control+k")
    assert pg.evaluate("document.activeElement.dataset.testid") == "buscar"
    # ordenamiento A-Z y Z-A
    pg.select_option(T % "orden-catalogo", "az")
    az = visibles(pg)
    pg.select_option(T % "orden-catalogo", "za")
    za = visibles(pg)
    assert az == list(reversed(za)) and az != za
    # miniaturas 16:9 (aspect-video)
    ratio = pg.evaluate("() => { const r = document.querySelector('[data-testid=foto-logo]').getBoundingClientRect(); return r.width / r.height; }")
    assert abs(ratio - 16 / 9) < 0.08, ratio
    assert not pg.errores, pg.errores
    ctx.close()


@pytest.mark.spec("WEB-035")
@pytest.mark.spec("PLN-003")
def test_modales_planes_y_ayuda_y_deep_links(browser, base_url):
    ctx, pg = abrir(browser, base_url)                    # la barra con Planes es con sesión (WEB-046)
    btn_planes = pg.locator(T % "nav-planes")
    btn_planes.click()
    pg.wait_for_selector(T % "modal-planes" + "[open]")
    assert pg.locator(T % "plan-gratis").is_visible()
    assert pg.locator(T % "plan-premium").is_visible()
    assert pg.locator(T % "planes-uso-comercial").is_visible()
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('[data-testid=modal-planes]').open")
    assert pg.evaluate("document.activeElement.dataset.testid") == "nav-planes"

    pg.goto(base_url + "herramientas.html#como-funciona")
    pg.wait_for_selector(T % "modal-ayuda" + "[open]")
    assert pg.locator(T % "faq").is_visible()
    assert pg.locator(T % "cta-tutoriales").is_visible()
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('[data-testid=modal-ayuda]').open")
    ctx.close()


@pytest.mark.spec("WEB-039")
def test_shell_makes_bottom_5_y_aria_current(browser, base_url):
    # Desktop: nav-makes visible, aria-current="page" en vista activa, cta-nuevo conserva logo.html
    ctx, pg = abrir(browser, base_url, ancho=1366, alto=900)
    assert pg.locator(T % "cta-nuevo").get_attribute("href") == "logo.html"
    assert pg.locator(T % "nav-makes").is_visible()
    assert pg.locator(T % "nav-makes").get_attribute("href") == "makes.html"
    assert pg.locator(T % "nav-explorar").get_attribute("aria-current") == "page"
    assert pg.locator(T % "nav-makes").get_attribute("aria-current") is None
    assert pg.locator(T % "buscar").get_attribute("aria-describedby") == "tb-n-txt-largo"
    ctx.close()

    # En colecciones.html no existe #tb-n-txt-largo: aria-describedby no debe quedar colgado
    ctx, pg = abrir(browser, base_url, ancho=1366, alto=900)
    pg.goto(base_url + "colecciones.html")
    pg.wait_for_selector(T % "nav-makes")
    assert pg.locator(T % "nav-colecciones").get_attribute("aria-current") == "page"
    assert pg.locator(T % "buscar").get_attribute("aria-describedby") is None
    ctx.close()

    # Mobile 390x844 en ES y EN: 5 ítems en bottom bar >= 44px y sin overflow, más drawer-makes
    for idioma in ("es", "en"):
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            locale="en-US" if idioma == "en" else "es-AR",
            reduced_motion="reduce",
        )
        ctx.add_init_script(f'localStorage.setItem("tb-idioma", "{idioma}");'
                            "window.__EDEN_AUTH_MOCK = {role: 'usuario', email: 'u@ejemplo.test'};")   # WEB-046
        pg = ctx.new_page()
        pg.goto(base_url + "herramientas.html")
        pg.wait_for_selector(T % "bottom-makes")

        med = pg.evaluate("""() => {
            const ids = ["bottom-explorar", "bottom-colecciones", "bottom-makes", "bottom-planes", "bottom-ayuda"];
            const items = ids.map((id) => {
                const el = document.querySelector(`[data-testid=${id}]`);
                const r = el.getBoundingClientRect();
                return { id, w: Math.round(r.width), h: Math.round(r.height), left: r.left, right: r.right };
            });
            const bot = document.querySelector('[data-testid=shell-bottom]');
            return {
                items,
                docScroll: document.documentElement.scrollWidth,
                botScroll: bot.scrollWidth,
                botClient: bot.clientWidth,
            };
        }""")
        assert med["docScroll"] <= 390, (idioma, med)
        assert med["botScroll"] <= med["botClient"], (idioma, med)
        assert all(it["w"] >= 44 and it["h"] >= 44 and it["left"] >= 0 and it["right"] <= 390 for it in med["items"]), (idioma, med["items"])
        assert pg.locator(T % "bottom-explorar").get_attribute("aria-current") == "page"
        assert pg.locator(T % "bottom-makes").get_attribute("href") == "makes.html"

        pg.locator(T % "btn-menu").click()
        assert pg.locator(T % "drawer-makes").is_visible()
        assert pg.locator(T % "drawer-makes").get_attribute("href") == "makes.html"
        assert pg.locator(T % "drawer-explorar").get_attribute("aria-current") == "page"
        ctx.close()


@pytest.mark.spec("WEB-039")
def test_shell_resuelve_rutas_desde_subcarpeta(browser, base_url):
    ctx, pg = abrir(browser, base_url, ancho=1366, alto=900, rol="admin")
    res = pg.evaluate("""async () => {
        const mod = await import('/shell.js');
        const casos = {
            raizDot: mod.resolverHrefShell('./', ''),
            raizLogo: mod.resolverHrefShell('logo.html', ''),
            subDot: mod.resolverHrefShell('./', '../'),
            subCol: mod.resolverHrefShell('colecciones.html', '../'),
            subMakes: mod.resolverHrefShell('makes.html', '../'),
            subCalidad: mod.resolverHrefShell('calidad/', '../'),
            subLic: mod.resolverHrefShell('licencia.html', '../'),
            subHashRoot: mod.resolverHrefShell('./#herramientas', '../'),
            hashSolo: mod.resolverHrefShell('#subir', '../'),
            ext: mod.resolverHrefShell('https://example.com', '../'),
        };
        document.getElementById('modal-planes')?.remove();
        document.getElementById('modal-ayuda')?.remove();
        mod.montarShell({ paginaActiva: 'calidad', base: '../' });
        const links = {
            explorar: document.querySelector('[data-testid=nav-explorar]').getAttribute('href'),
            colecciones: document.querySelector('[data-testid=nav-colecciones]').getAttribute('href'),
            makes: document.querySelector('[data-testid=nav-makes]').getAttribute('href'),
            calidad: document.querySelector('[data-testid=link-calidad]').getAttribute('href'),
            calidadCurrent: document.querySelector('[data-testid=link-calidad]').getAttribute('aria-current'),
            cta: document.querySelector('[data-testid=cta-nuevo]').getAttribute('href'),
            planGratis: document.querySelector('[data-testid=plan-gratis-cta]').getAttribute('href'),
            licPlanes: [...document.querySelectorAll('#modal-planes a[href$="licencia.html"]')].map(a => a.getAttribute('href')),
            licAyuda: [...document.querySelectorAll('#modal-ayuda a[href$="licencia.html"]')].map(a => a.getAttribute('href')),
        };
        return { casos, links };
    }""")
    c = res["casos"]
    assert c["raizDot"] == "./"
    assert c["raizLogo"] == "logo.html"
    assert c["subDot"] == "../"
    assert c["subCol"] == "../colecciones.html"
    assert c["subMakes"] == "../makes.html"
    assert c["subCalidad"] == "../calidad/"
    assert c["subLic"] == "../licencia.html"
    assert c["subHashRoot"] == "../#herramientas"
    assert c["hashSolo"] == "#subir"
    assert c["ext"] == "https://example.com"

    l = res["links"]
    assert l["explorar"] == "../herramientas.html"
    assert l["colecciones"] == "../colecciones.html"
    assert l["makes"] == "../makes.html"
    assert l["calidad"] == "../calidad/"
    assert l["calidadCurrent"] == "page"
    assert l["cta"] == "../logo.html"
    assert l["planGratis"] == "../herramientas.html#herramientas"
    assert l["licPlanes"] == ["../licencia.html"]
    assert l["licAyuda"] == ["../licencia.html", "../licencia.html"]

    # Cambiar idioma en caliente (applyI18n + onLang) vuelve a reescribir licencia.html en los modales
    pg.locator(T % "btn-idioma").click()
    lic_post = pg.evaluate("""() => ({
        licPlanes: [...document.querySelectorAll('#modal-planes a[href$="licencia.html"]')].map(a => a.getAttribute('href')),
        licAyuda: [...document.querySelectorAll('#modal-ayuda a[href$="licencia.html"]')].map(a => a.getAttribute('href')),
    })""")
    assert lic_post["licPlanes"] == ["../licencia.html"]
    assert lic_post["licAyuda"] == ["../licencia.html", "../licencia.html"]
    ctx.close()


@pytest.mark.spec("IDV-018")
@pytest.mark.parametrize("ancho", [1727, 1280, 390])
def test_tarjetas_parejas(browser, base_url, ancho):
    ctx, page = abrir(browser, base_url, ancho)
    page.wait_for_selector("[data-testid=card-mate]")
    tarjetas = page.evaluate("""() => [...document.querySelectorAll('.tb-card:not([hidden])')].map(c => {
      const R = (e) => e.getBoundingClientRect(), chips = [...c.querySelectorAll('.tb-card-pers span:not(.tb-sr)')];
      return { id: c.dataset.id, fila: Math.round(R(c).top), chips: chips.length,
               cortada: chips.some(s => s.scrollWidth > s.clientWidth + 1 || R(s).right > R(c).right),
               accion: R(c.querySelector('.tb-card-accion')).top, det: R(c.querySelector('.tb-card-det')).top,
               accionAbajo: R(c.querySelector('.tb-card-accion')).bottom }; })""")
    assert len(tarjetas) == 10
    filas = {}
    for t in tarjetas:
        assert t["chips"] <= 4 and not t["cortada"], t
        assert t["det"] >= t["accionAbajo"] - 1, t               # "Ver detalles" abajo del botón
        filas.setdefault(t["fila"], []).append(t)
    for fila in filas.values():
        a = [t["accion"] for t in fila]
        d = [t["det"] for t in fila]
        assert max(a) - min(a) <= 1 and max(d) - min(d) <= 1, fila
    ctx.close()
