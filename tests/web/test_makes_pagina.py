# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Makes de la comunidad (makes.html): feed público multi-herramienta, filtros reales,
orden, búsqueda, Ver más, Abrir base -> recientes, subida con selector de herramienta,
borrado EXIF/GPS, límite 5/día, error + Reintentar + onLang y ergonomía móvil/escritorio (MAK-006)."""
import base64
import json
import struct

import pytest

T = "[data-testid=%s]"


def inyectar_exif_en_jpeg(jpg_bytes):
    """Inserta un segmento APP1 Exif con MarcaDeCelular justo después del marcador SOI (FFD8)."""
    assert jpg_bytes[:2] == b"\xff\xd8"
    payload = b"Exif\x00\x00II*\x00\x08\x00\x00\x00\x01\x00\x0f\x01\x02\x00\x0f\x00\x00\x00\x1a\x00\x00\x00\x00\x00\x00\x00MarcaDeCelular\x00"
    app1 = b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload
    return b"\xff\xd8" + app1 + jpg_bytes[2:]


SVG_MINI = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='90'><rect width='120' height='90' fill='%230284c7'/></svg>"


def hacer_makes_demo():
    herrs = ["macetas", "mate", "trofeo", "llaveros", "chapita", "medallas", "topper", "sopa", "banda", "logo"]
    impresoras = ["Bambu A1", "Prusa MK4", "Ender 3 V3", ""]
    items = []
    for i in range(1, 15):
        items.append({
            "id": i,
            "autor": "otro" if i != 2 else "yo",
            "nombre": f"Maker {i}",
            "avatar": "",
            "herramienta": herrs[(i - 1) % len(herrs)],
            "foto": SVG_MINI,
            "miniatura": SVG_MINI,
            "texto": f"Pieza de prueba número {i}",
            "impresora": impresoras[(i - 1) % len(impresoras)],
            "estrellas": ((i - 1) % 5) + 1,
            "likes": 20 - i if i != 5 else 99,
            "dislikes": 0,
            "oculto": False,
            "creado": f"2026-12-{20 - (i // 2):02d}T{10 + (i % 12):02d}:00:00Z",
        })
    return items


def abrir(browser, base_url, auth_mock, makes_mock=None, ancho=1280, alto=800, script_extra=""):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto})
    init = f"window.__EDEN_AUTH_MOCK = {json.dumps(auth_mock)};"
    if makes_mock is not None:
        init += f"window.__EDEN_MAKES_MOCK = {json.dumps(makes_mock)};"
    if script_extra:
        init += script_extra
    ctx.add_init_script(init)
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + "makes.html")
    pg.wait_for_selector(T % "makes-page-root")
    return ctx, pg, errores


@pytest.mark.spec("MAK-006")
def test_sin_cuentas_y_visitante_oculta_privados(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "sin-cuentas"}, [])
    pg.wait_for_selector(f"{T % 'makes-page-sin-cuentas'}:not([hidden])")
    assert not pg.locator(T % "makes-page-lista").is_visible()
    assert not pg.locator(T % "makes-page-subir").is_visible()
    assert not errores, errores
    ctx.close()

    # Visitante ve públicos de varias herramientas, pero NO el oculto de otro usuario
    makes = [
        {"id": 1, "autor": "a1", "nombre": "Ana", "herramienta": "macetas", "foto": SVG_MINI, "miniatura": SVG_MINI,
         "texto": "Pública maceta", "impresora": "Bambu A1", "estrellas": 5, "likes": 2, "dislikes": 0, "oculto": False, "creado": "2026-12-20T10:00:00Z"},
        {"id": 2, "autor": "a2", "nombre": "Beto", "herramienta": "mate", "foto": SVG_MINI, "miniatura": SVG_MINI,
         "texto": "Oculta mate", "impresora": "Prusa MK4", "estrellas": 4, "likes": 0, "dislikes": 0, "oculto": True, "creado": "2026-12-20T09:00:00Z"},
    ]
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, makes)
    pg.wait_for_selector(T % "makes-page-card-1")
    assert pg.locator(T % "makes-page-card-2").count() == 0
    # Nota de privacidad visible
    assert "EXIF" in pg.locator(T % "makes-page-nota-privacidad").inner_text()
    # Votar sin cuenta abre login
    pg.locator(f"{T % 'makes-page-card-1'} {T % 'voto-like'}").click()
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-006")
def test_filtros_orden_busqueda_ver_mas_voto_y_abrir_base(browser, base_url):
    makes = hacer_makes_demo()
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "id": "yo-test", "email": "u@ejemplo.test"}, makes)
    pg.wait_for_selector(T % "makes-page-card-1")

    # Paginación inicial de 12 y botón Ver más
    assert pg.locator("#makes-lista > li").count() == 12
    assert pg.locator(T % "makes-page-mas").is_visible()
    pg.locator(T % "makes-page-mas").click()
    assert pg.locator("#makes-lista > li").count() == 14
    assert not pg.locator(T % "makes-page-mas").is_visible()

    # Ordenar por más votados (id=5 tiene 99 likes)
    pg.locator(T % "makes-orden").select_option("votados")
    primera = pg.locator("#makes-lista > li").first.get_attribute("data-testid")
    assert primera == "makes-page-card-5", primera

    # Votar un make ajeno actualiza contador y aria-pressed
    btn_like = pg.locator(f"{T % 'makes-page-card-1'} {T % 'voto-like'}")
    antes_txt = btn_like.inner_text()
    btn_like.click()
    pg.wait_for_function("() => document.querySelector('[data-testid=makes-page-card-1] [data-testid=voto-like]').getAttribute('aria-pressed') === 'true'")
    assert btn_like.inner_text() != antes_txt

    # Filtro por herramienta (macetas: ids 1 y 11)
    pg.locator(T % "makes-filtro-macetas").click()
    assert pg.locator("#makes-lista > li").count() == 2

    # Filtro por impresora (Bambu A1: id 1)
    pg.locator(T % "makes-filtro-impresora").select_option("Bambu A1")
    assert pg.locator("#makes-lista > li").count() == 1
    assert pg.locator(T % "makes-page-card-1").is_visible()

    # Búsqueda sin resultados + limpiar filtros
    pg.locator(T % "buscar").fill("zzzz-inexistente")
    pg.wait_for_selector(f"{T % 'makes-page-vacia'}:not([hidden])")
    pg.locator(T % "makes-page-limpiar").click()
    assert pg.locator("#makes-lista > li").count() == 12

    # Lightbox con enlace al generador
    pg.locator(T % "makes-page-ver-1").click()
    pg.wait_for_selector(f"{T % 'makes-ver'}[open]")
    assert pg.locator(f"{T % 'makes-ver'} [data-abrir-generador='macetas']").is_visible()
    pg.locator(f"{T % 'makes-ver'} [data-close]").click()

    # Abrir base -> registra reciente y navega
    pg.locator(T % "make-abrir-base-1").click()
    pg.wait_for_url("**/macetas.html")
    rec = pg.evaluate("() => JSON.parse(localStorage.getItem('tb-recientes') || '[]')")
    assert any(r.get("id") == "macetas" for r in rec), rec
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-006")
def test_subir_make_elige_herramienta_borra_exif_y_tope_5(browser, base_url, tmp_path):
    # 4 makes propios hoy -> el 5.º sube OK, el 6.º avisa el límite
    ahora = "2099-01-01T10:00:00Z"
    previos = [
        {"id": 100 + i, "autor": "mock", "nombre": "Yo", "herramienta": "mate", "foto": SVG_MINI, "miniatura": SVG_MINI,
         "texto": f"Previo {i}", "impresora": "", "estrellas": 5, "likes": 0, "dislikes": 0, "oculto": False, "creado": ahora}
        for i in range(4)
    ]
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "id": "u-1", "email": "yo@ejemplo.test"}, previos)
    pg.wait_for_selector(T % "makes-page-card-100")

    # Generar JPEG real 1800x1200 en canvas e inyectarle EXIF
    b64_raw = pg.evaluate("""() => {
      const c = document.createElement('canvas');
      c.width = 1800; c.height = 1200;
      const g = c.getContext('2d');
      g.fillStyle = '#2a6eb4';
      g.fillRect(0, 0, 1800, 1200);
      return c.toDataURL('image/jpeg', 0.9).split(',')[1];
    }""")
    jpg_con_exif = inyectar_exif_en_jpeg(base64.b64decode(b64_raw))
    assert b"Exif" in jpg_con_exif[:2000] and b"MarcaDeCelular" in jpg_con_exif
    foto = tmp_path / "celular.jpg"
    foto.write_bytes(jpg_con_exif)

    # Abrir diálogo de subida y verificar selector de herramienta
    pg.locator(T % "makes-page-subir").click()
    pg.wait_for_selector(f"{T % 'makes-dialogo'}[open]")
    sel_h = pg.locator(T % "makes-herramienta")
    assert sel_h.is_visible()
    sel_h.select_option("trofeo")
    pg.locator(T % "makes-archivo").set_input_files(str(foto))
    pg.wait_for_selector(f"{T % 'makes-previa'} img")
    pg.locator(T % "makes-estrellas-5").click()
    pg.locator(T % "makes-texto").fill("Trofeo dorado PLA")
    pg.locator(T % "makes-impresora").fill("Bambu P1S")
    pg.locator(T % "makes-publicar").click()

    pg.wait_for_selector(f"{T % 'toast'}:not([hidden])")
    # Verificar foto guardada sin EXIF ni GPS
    data_url = pg.evaluate("""() => {
      const imgs = [...document.querySelectorAll('[data-testid=makes-page-lista] img')];
      return imgs.map(i => i.src).find(s => s.startsWith('data:image/jpeg')) || '';
    }""")
    assert data_url.startswith("data:image/jpeg;base64,"), data_url[:60]
    jpg = base64.b64decode(data_url.split(",", 1)[1])
    assert jpg[:2] == b"\xff\xd8" and b"Exif" not in jpg[:2000] and b"MarcaDeCelular" not in jpg

    # 6.º intento del día -> avisa límite
    pg.locator(T % "makes-page-subir").click()
    pg.wait_for_selector(f"{T % 'makes-dialogo'}[open]")
    pg.locator(T % "makes-archivo").set_input_files(str(foto))
    pg.wait_for_selector(f"{T % 'makes-previa'} img")
    pg.locator(T % "makes-publicar").click()
    pg.wait_for_selector(f"{T % 'makes-error'}:not([hidden])")
    assert "5" in pg.locator(T % "makes-error").inner_text()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-006", "WEB-037")
def test_error_reintentar_onlang_y_ergonomia_responsive(browser, base_url):
    makes = hacer_makes_demo()[:3]
    script_fail = f"""
      window.__FAIL_MAKES = true;
      window.__MAKES_DATA = {json.dumps(makes)};
      Object.defineProperty(window, '__EDEN_MAKES_MOCK', {{
        configurable: true,
        get() {{
          if (window.__FAIL_MAKES) throw new Error('Error de red simulado');
          return window.__MAKES_DATA;
        }}
      }});
    """
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, None, ancho=390, alto=844, script_extra=script_fail)
    pg.wait_for_selector(f"{T % 'makes-page-error'}:not([hidden])")
    assert "No pudimos cargar los makes" in pg.locator("#makes-error-msg").inner_text()

    # Cambiar idioma a EN mantiene estado error y traduce el mensaje
    pg.evaluate("import('./i18n.js').then(m => m.setLang('en'))")
    pg.wait_for_function("document.querySelector('#makes-error-msg').textContent.includes(\"We couldn't load makes\")")
    assert not pg.locator(T % "makes-page-error").evaluate("el => el.hidden")

    # Reintentar recupera el feed en EN
    pg.evaluate("window.__FAIL_MAKES = false;")
    pg.locator(T % "makes-page-reintentar").click()
    pg.wait_for_selector(T % "makes-page-card-1")
    assert "Open base" in pg.locator(T % "make-abrir-base-1").inner_text()

    # Ergonomía 390x844: controles >= 44 px y sin desborde horizontal en 390/768/1280
    # Card <li> no recorta el focus-ring de makes-page-ver-<id>
    overflow_card = pg.locator(T % "makes-page-card-1").evaluate("el => getComputedStyle(el).overflow")
    assert overflow_card != "hidden", f"Card <li> recorta focus-ring: overflow={overflow_card}"

    bajos = pg.evaluate("""() => {
      const mal = [];
      const sels = '[data-testid=makes-page-subir], #makes-filtros button, [data-testid=makes-filtro-impresora], [data-testid=makes-orden], [data-testid^=make-abrir-base-], [data-testid=voto-like], [data-testid=voto-dislike]';
      for (const el of document.querySelectorAll(sels)) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) continue;
        if (r.height < 43.5) mal.push((el.dataset.testid || el.tagName) + ':' + Math.round(r.height));
      }
      return mal;
    }""")
    assert not bajos, f"Controles < 44 px en 390x844: {bajos}"

    # DEBE 1: CTA móvil del drawer (#shell-drawer a[href="#subir"]) cierra drawer y llama onNuevo (visitante -> login)
    pg.locator(T % "btn-menu").click()
    pg.wait_for_selector("#shell-drawer:not([hidden])")
    pg.locator('#shell-drawer a[href="#subir"]').click()
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    assert pg.locator("#shell-drawer").evaluate("el => el.hidden")
    pg.locator("dialog[open] [data-close]").click()

    # DEBE 1 + DEBE 4: usuario logueado en 390x844 abre makes-dialogo desde el drawer y todos los controles >= 44 px
    ctx.close()
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "id": "yo-test", "email": "u@ejemplo.test"}, makes, ancho=390, alto=844)
    pg.wait_for_selector(T % "makes-page-card-1")
    pg.locator(T % "btn-menu").click()
    pg.wait_for_selector("#shell-drawer:not([hidden])")
    pg.locator('#shell-drawer a[href="#subir"]').click()
    pg.wait_for_selector(f"{T % 'makes-dialogo'}[open]")
    assert pg.locator("#shell-drawer").evaluate("el => el.hidden")

    bajos_dlg = pg.evaluate("""() => {
      const mal = [];
      const dlg = document.querySelector('[data-testid=makes-dialogo]');
      const sels = '.modal-x, [data-testid=makes-herramienta], .elegir-estrellas button, [data-testid=makes-impresora], [data-testid=makes-publicar]';
      for (const el of dlg.querySelectorAll(sels)) {
        const r = el.getBoundingClientRect();
        if (r.width < 43.5 || r.height < 43.5) {
          mal.push((el.dataset.testid || el.className || el.tagName) + ':' + Math.round(r.width) + 'x' + Math.round(r.height));
        }
      }
      return mal;
    }""")
    assert not bajos_dlg, f"Controles < 44 px en makes-dialogo (390x844): {bajos_dlg}"
    pg.locator(f"{T % 'makes-dialogo'} [data-close]").click()

    # DEBE 4: controles dentro de makes-ver >= 44 px en 390x844 (incluye makes-denunciar)
    pg.locator(T % "makes-page-ver-1").click()
    pg.wait_for_selector(f"{T % 'makes-ver'}[open]")
    bajos_ver = pg.evaluate("""() => {
      const mal = [];
      const vis = document.querySelector('[data-testid=makes-ver]');
      const sels = '.modal-x, .voto, .makes-abrir-gen, [data-testid=makes-denunciar]';
      for (const el of vis.querySelectorAll(sels)) {
        const r = el.getBoundingClientRect();
        if (r.width < 43.5 || r.height < 43.5) {
          mal.push((el.dataset.testid || el.className || el.tagName) + ':' + Math.round(r.width) + 'x' + Math.round(r.height));
        }
      }
      return mal;
    }""")
    assert not bajos_ver, f"Controles < 44 px en makes-ver (390x844): {bajos_ver}"
    pg.locator(f"{T % 'makes-ver'} [data-close]").click()

    for w, h in ((390, 844), (768, 1024), (1280, 800)):
        pg.set_viewport_size({"width": w, "height": h})
        pg.wait_for_timeout(50)
        assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (w, h)

    assert not errores, errores
    ctx.close()


def abrir_con_feedback(browser, base_url, auth_mock, fb_mock=None, ancho=1280, alto=800, script_extra=""):
    makes = hacer_makes_demo()[:2]
    extra = script_extra
    if fb_mock is not None:
        extra = f"window.__EDEN_FEEDBACK_MOCK = {json.dumps(fb_mock)};" + extra
    return abrir(browser, base_url, auth_mock, makes, ancho=ancho, alto=alto, script_extra=extra)


def hacer_feedback_demo():
    tipos = ["idea", "error", "comentario"]
    herrs = ["macetas", "mate", "general", "trofeo", "llaveros", "chapita", "medallas", "topper"]
    items = []
    for i in range(1, 9):
        items.append({
            "id": i,
            "autor": "otro",
            "nombre": f"Persona {i}",
            "tipo": tipos[(i - 1) % len(tipos)],
            "herramienta": herrs[(i - 1) % len(herrs)],
            "estado": "resuelto" if i == 7 else "abierto",
            "texto": f"Sugerencia número {i} para mejorar el generador",
            "creado": f"2026-12-{10 + i:02d}T12:00:00Z",
        })
    return items


@pytest.mark.spec("CUE-018")
def test_feedback_rail_sin_cuentas_y_visitante_rls(browser, base_url):
    ctx, pg, errores = abrir_con_feedback(browser, base_url, {"role": "sin-cuentas"}, hacer_feedback_demo())
    pg.wait_for_selector(f"{T % 'makes-page-sin-cuentas'}:not([hidden])")
    assert not pg.locator(T % "fb-rail").is_visible()
    assert not errores, errores
    ctx.close()

    # Visitante: ve fb-rail-ingresar y NO dispara consulta a feedback (RLS D9)
    ctx, pg, errores = abrir_con_feedback(
        browser,
        base_url,
        {"role": "visitante"},
        hacer_feedback_demo(),
        script_extra="window.__EDEN_FEEDBACK_COLGADO = true;",
    )
    pg.wait_for_selector(T % "fb-rail-ingresar")
    assert pg.locator(T % "fb-rail-lista").count() == 0
    assert pg.evaluate("() => window.__EDEN_FEEDBACK_COLGADO === true")
    pg.locator(T % "fb-rail-btn-ingresar").click()
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("CUE-018")
def test_feedback_rail_lista_orden_voto_y_sync_modal(browser, base_url):
    ctx, pg, errores = abrir_con_feedback(
        browser,
        base_url,
        {"role": "usuario", "id": "yo-fb", "email": "fb@ejemplo.test"},
        hacer_feedback_demo(),
    )
    pg.wait_for_selector(T % "fb-rail-lista")

    # Hasta 6 ítems reales con tags tipo, herramienta y estado abierto/resuelto
    assert pg.locator(f"{T % 'fb-rail-lista'} > li").count() == 6
    item7_txt = pg.locator(T % "fb-rail-item-7").inner_text()
    assert "Resuelto" in item7_txt
    assert "Idea" in item7_txt
    assert "Medallas" in item7_txt
    item8_txt = pg.locator(T % "fb-rail-item-8").inner_text()
    assert "Abierto" in item8_txt
    assert "Algo no anda" in item8_txt

    # Votar "Me sumo" en ítem 3 (estaba último entre los 6 visibles) -> pasa a primero en "votadas"
    btn_voto = pg.locator(T % "fb-rail-votar-3")
    assert btn_voto.get_attribute("aria-pressed") == "false"
    btn_voto.click()
    pg.wait_for_function(
        "() => document.querySelector('[data-testid=fb-rail-votar-3]')?.getAttribute('aria-pressed') === 'true'"
    )
    assert "1" in btn_voto.inner_text()

    # Ordenar por más votadas (ítem 3 primero) vs más recientes (ítem 8 primero)
    primero_votadas = pg.locator(f"{T % 'fb-rail-lista'} > li").first.get_attribute("data-testid")
    assert primero_votadas == "fb-rail-item-3", primero_votadas

    pg.locator(T % "fb-rail-orden").select_option("recientes")
    primero_recientes = pg.locator(f"{T % 'fb-rail-lista'} > li").first.get_attribute("data-testid")
    assert primero_recientes == "fb-rail-item-8", primero_recientes

    # Publicar desde el modal completo sincroniza al instante vía motorcito:feedback-cambio
    pg.locator(T % "fb-rail-publicar").click()
    pg.wait_for_selector(f"{T % 'feedback'}[open]")
    pg.locator(T % "fb-texto").fill("Nueva idea sincronizada desde el modal")
    pg.locator(T % "fb-enviar").click()
    pg.wait_for_function(
        "() => document.querySelector('[data-testid=fb-rail-lista]')?.innerText.includes('Nueva idea sincronizada desde el modal')"
    )
    pg.locator(f"{T % 'feedback'} [data-close]").click()

    # Ver todo también abre el modal
    pg.locator(T % "fb-rail-ver-todo").click()
    pg.wait_for_selector(f"{T % 'feedback'}[open]")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("CUE-018")
def test_feedback_rail_timeout_reintentar_onlang_y_ergonomia(browser, base_url):
    ctx, pg, errores = abrir_con_feedback(
        browser,
        base_url,
        {"role": "usuario", "id": "yo-fb", "email": "fb@ejemplo.test"},
        hacer_feedback_demo(),
        ancho=390,
        alto=844,
        script_extra="window.__EDEN_ESPERA_BASE_MS = 120; window.__EDEN_FEEDBACK_COLGADO = true;",
    )
    pg.wait_for_selector(T % "fb-rail-reintentar")

    # Cambio a EN re-traduce el aviso de timeout y el botón Reintentar
    pg.locator(T % "btn-idioma").click()
    pg.wait_for_function("() => document.querySelector('[data-testid=fb-rail-reintentar]')?.textContent.includes('Retry')")
    assert "connection timed out" in pg.locator(T % "fb-rail").inner_text()

    # Reintentar recupera la lista en EN
    pg.locator(T % "fb-rail-reintentar").click()
    pg.wait_for_selector(T % "fb-rail-lista")
    assert "Upvote" in pg.locator(T % "fb-rail-votar-8").inner_text()
    assert "Post idea" in pg.locator(T % "fb-rail-publicar").inner_text()

    # Ergonomía 390x844: botones y select >= 44 px y sin desborde horizontal
    bajos = pg.evaluate("""() => {
      const mal = [];
      const sels = '[data-testid=fb-rail-orden], [data-testid^=fb-rail-votar-], [data-testid=fb-rail-publicar], [data-testid=fb-rail-ver-todo]';
      for (const el of document.querySelectorAll(sels)) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) continue;
        if (r.height < 43.5 || r.width < 43.5) {
          mal.push((el.dataset.testid || el.tagName) + ':' + Math.round(r.width) + 'x' + Math.round(r.height));
        }
      }
      return mal;
    }""")
    assert not bajos, f"Controles < 44 px en fb-rail (390x844): {bajos}"
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert not errores, errores
    ctx.close()
