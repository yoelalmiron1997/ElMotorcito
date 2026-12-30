# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Makes y comentarios en cada generador (MAK-001..005). La base está simulada con el modo de
prueba (window.__EDEN_AUTH_MOCK / __EDEN_MAKES_MOCK), que sigue las reglas de supabase/esquema.sql."""
import base64
import io
import json

import pytest
from PIL import Image

from web_helpers import READY_MS

T = "[data-testid=%s]"
PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=="


def foto_con_gps(ancho=3000, alto=2000):
    """Una foto JPG grande con datos EXIF (incluida una ubicación GPS), como la de un celular."""
    im = Image.new("RGB", (ancho, alto), (40, 120, 200))
    exif = Image.Exif()
    exif[0x010F] = "MarcaDeCelular"                     # Make
    exif[0x8825] = {1: "S", 2: (34.0, 36.0, 0.0), 3: "W", 4: (58.0, 22.0, 0.0)}   # GPS (Buenos Aires)
    buf = io.BytesIO()
    im.save(buf, "JPEG", exif=exif, quality=90)
    return buf.getvalue()


def abrir(browser, base_url, mock, makes=(), pagina="medallas.html", comentarios=()):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s; window.__EDEN_MAKES_MOCK = %s; window.__EDEN_COMENTARIOS_MOCK = %s;"
                        % (json.dumps(mock), json.dumps(list(makes)), json.dumps(list(comentarios))))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    pg.wait_for_selector("[data-testid=makes]:not([hidden])", timeout=READY_MS)
    return ctx, pg, errores


AJENAS = [{"herramienta": "medallas", "nombre": "Sofía Pérez", "foto": PIXEL, "miniatura": PIXEL, "texto": "Para el club, en PLA seda",
           "impresora": "Bambu Lab A1 mini"},
          {"herramienta": "medallas", "nombre": "Juan", "foto": PIXEL, "miniatura": PIXEL},
          {"herramienta": "llaveros", "nombre": "Otra herramienta", "foto": PIXEL, "miniatura": PIXEL}]


@pytest.mark.spec("MAK-001", "MAK-003")
def test_galeria_sin_cuenta_y_subir_pide_ingresar(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, AJENAS)
    sec = pg.locator(T % "makes")
    assert "Makes y comentarios" in sec.text_content() and "las medallas" in sec.text_content()
    pg.wait_for_selector("[data-testid=make-1]")
    assert pg.locator(".make").count() == 2                       # sólo las de esta herramienta
    pg.locator(T % "make-0").click()
    ver = pg.locator(T % "makes-ver")
    assert ver.is_visible() and "Sofía Pérez" in ver.inner_text() and "PLA seda" in ver.inner_text()
    assert "Bambu Lab A1 mini" in ver.inner_text()
    assert not pg.locator(T % "makes-denunciar").count() and not pg.locator(T % "makes-borrar").count()
    pg.keyboard.press("Escape")
    pg.locator(T % "makes-subir").click()
    pg.wait_for_selector("[data-testid=login][open]")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-001", "MAK-003")
def test_subir_borrar_y_denunciar(browser, base_url, tmp_path):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"}, AJENAS[:1])
    pg.wait_for_selector("[data-testid=make-0]")
    archivo = tmp_path / "pieza.jpg"
    archivo.write_bytes(foto_con_gps())
    pg.locator(T % "makes-subir").click()
    assert pg.locator(T % "makes-publicar").is_disabled()
    pg.locator(T % "makes-archivo").set_input_files(str(archivo))
    pg.wait_for_selector("[data-testid=makes-previa] img")
    pg.locator(T % "makes-texto").fill("Me salió perfecta en PETG")
    pg.locator(T % "makes-impresora").fill("Bambu Lab P1S")
    pg.locator(T % "makes-publicar").click()
    pg.wait_for_function("!document.querySelector('[data-testid=makes-dialogo]').open", timeout=READY_MS)
    pg.wait_for_function("document.querySelectorAll('.make').length === 2")
    # la nueva va primera, con el nombre de la cuenta y la impresora
    assert "Bambu Lab P1S" in pg.locator(T % "make-0").inner_text()
    datos = pg.evaluate("""async () => { const m = await import('./makes.js'); return (await m.datos.listar('medallas'))[0]; }""")
    assert datos["autor"] == "mock" and datos["texto"] == "Me salió perfecta en PETG"
    jpg = base64.b64decode(datos["foto"].split(",")[1])
    im = Image.open(io.BytesIO(jpg))
    assert im.format == "JPEG" and max(im.size) == 1600 and im.size == (1600, 1067)
    assert not im.getexif() and b"Exif" not in jpg[:2000] and b"MarcaDeCelular" not in jpg   # sin EXIF ni GPS
    mini = Image.open(io.BytesIO(base64.b64decode(datos["miniatura"].split(",")[1])))
    assert max(mini.size) == 480
    # la propia se borra (dos toques); la ajena se denuncia
    pg.locator(T % "make-0").click()
    assert not pg.locator(T % "makes-denunciar").count()
    pg.locator(T % "makes-borrar").click()
    assert "Seguro" in pg.locator(T % "makes-borrar").inner_text()
    pg.locator(T % "makes-borrar").click()
    pg.wait_for_function("document.querySelectorAll('.make').length === 1")
    pg.locator(T % "make-0").click()
    assert not pg.locator(T % "makes-borrar").count()
    pg.locator(T % "makes-denunciar").click()
    pg.locator(T % "makes-denunciar").click()
    pg.wait_for_selector("text=Gracias, la vamos a revisar.")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-001")
def test_seis_por_dia_avisa(browser, base_url, tmp_path):
    mias = [{"herramienta": "mate", "autor": "mock", "nombre": "Yo", "foto": PIXEL, "miniatura": PIXEL,
             "creado": "2999-01-01T00:00:00Z"} for _ in range(5)]
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"}, mias)
    archivo = tmp_path / "otra.jpg"
    archivo.write_bytes(foto_con_gps(800, 600))
    pg.locator(T % "makes-subir").click()
    pg.locator(T % "makes-archivo").set_input_files(str(archivo))
    pg.wait_for_selector("[data-testid=makes-previa] img")
    pg.locator(T % "makes-publicar").click()
    pg.wait_for_selector("[data-testid=makes-error]:not([hidden])")
    assert "5 fotos hoy" in pg.locator(T % "makes-error").inner_text()
    ctx.close()


@pytest.mark.spec("MAK-002", "MAK-003")
def test_ocultas_las_ve_el_admin_y_las_vuelve_a_mostrar(browser, base_url):
    oculta = [{"herramienta": "medallas", "nombre": "Denunciada", "foto": PIXEL, "miniatura": PIXEL, "oculto": True, "denuncias": 3},
              {"herramienta": "medallas", "nombre": "Normal", "foto": PIXEL, "miniatura": PIXEL}]
    ctx, pg, _ = abrir(browser, base_url, {"role": "usuario"}, oculta)
    pg.wait_for_selector("[data-testid=make-0]")
    assert pg.locator(".make").count() == 1 and "Normal" in pg.locator(T % "makes-lista").inner_text()
    ctx.close()
    ctx, pg, errores = abrir(browser, base_url, {"role": "admin"}, oculta)
    pg.wait_for_selector("[data-testid=make-1]")
    assert pg.locator(".make.oculto").count() == 1
    pg.locator(".make.oculto button").click()
    assert pg.locator(T % "makes-oculto").is_visible()
    pg.locator(T % "makes-mostrar").click()
    pg.wait_for_function("document.querySelectorAll('.make.oculto').length === 0")
    assert pg.locator(".make").count() == 2
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-003")
@pytest.mark.parametrize("pagina", ["macetas.html", "llaveros.html", "logo.html", "trofeo.html"])
def test_makes_en_cada_generador(browser, base_url, pagina):
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, [], pagina)
    assert pg.locator(T % "makes-vacia").is_visible()
    # va pegada al generador: dentro de la columna del visor, debajo del visor
    assert pg.evaluate("""() => { const s = document.querySelector('[data-testid=makes]');
      return s.parentElement.matches('main .column') && !!(s.compareDocumentPosition(document.querySelector('[data-testid=visor]'))
        & Node.DOCUMENT_POSITION_PRECEDING); }""")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-003")
def test_sin_cuentas_no_aparece(browser, base_url):
    ctx = browser.new_context()
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = {role: 'sin-cuentas'};")
    pg = ctx.new_page()
    pg.goto(base_url + "chapita.html")
    pg.wait_for_function("window.__chapita && window.__chapita.builds >= 1", timeout=READY_MS)
    assert pg.locator(T % "makes").is_hidden()
    ctx.close()


# ----------------------------------------------------------------- MAK-005
COMS = [{"herramienta": "medallas", "nombre": "Lucía", "texto": "Salieron perfectas en PLA seda", "estrellas": 5, "likes": 1},
        {"herramienta": "medallas", "nombre": "Martín", "texto": "El texto de atrás quedó finito", "estrellas": 3, "likes": 4},
        {"herramienta": "topper", "nombre": "De otra herramienta", "texto": "no va"}]
CON_ESTRELLAS = [{"herramienta": "medallas", "nombre": "Sofía", "foto": PIXEL, "miniatura": PIXEL, "texto": "Para el club",
                  "estrellas": 4, "likes": 2}]


@pytest.mark.spec("MAK-005")
def test_comentarios_sin_cuenta_piden_ingresar(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, CON_ESTRELLAS, comentarios=COMS)
    pg.wait_for_selector("[data-testid=com-0]")
    sec = pg.locator(T % "makes")
    assert "(3)" in pg.locator(T % "makes-n").inner_text()            # 1 make + 2 comentarios de las medallas
    assert "4,0" in pg.locator(T % "makes-promedio").inner_text() and "3 opiniones" in pg.locator(T % "makes-promedio").inner_text()
    assert pg.locator(".com").count() == 3 and "no va" not in sec.inner_text()
    assert "👍 2" in pg.locator(T % "make-0").inner_text()
    pg.locator(T % "com-texto").fill("Hola")
    pg.locator(T % "com-publicar").click()
    pg.wait_for_selector("[data-testid=login][open]")
    pg.keyboard.press("Escape")
    pg.locator("[data-testid=com-0] [data-testid=voto-like]").click()
    pg.wait_for_selector("[data-testid=login][open]")
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-005")
def test_comentar_votar_ordenar_y_filtrar(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"}, CON_ESTRELLAS, comentarios=COMS)
    pg.wait_for_selector("[data-testid=com-0]")
    # comentar con 4 estrellas: va primero, con sus estrellas, y el promedio se actualiza
    pg.locator(T % "com-estrellas-4").click()
    pg.locator(T % "com-texto").fill("Me encantó, la imprimí en dorado")
    pg.locator(T % "com-publicar").click()
    pg.wait_for_function("document.querySelectorAll('.com').length === 4")
    primero = pg.locator(T % "com-0")
    assert "dorado" in primero.inner_text() and primero.locator(".estrellas").get_attribute("aria-label") == "4 de 5 estrellas"
    assert "4 opiniones" in pg.locator(T % "makes-promedio").inner_text()
    assert primero.locator("[data-testid=voto-like]").is_disabled()   # lo propio no se vota
    assert pg.locator(T % "com-texto").input_value() == ""
    # 👍 a uno ajeno: suma y queda marcado; de nuevo lo saca; 👎 lo cambia
    lucia = pg.locator(".com", has_text="Lucía")
    like, dislike = lucia.locator("[data-testid=voto-like]"), lucia.locator("[data-testid=voto-dislike]")
    like.click()
    pg.wait_for_function("document.querySelector('.com[data-tipo=comentario] .voto.activo') !== null")
    lucia = pg.locator(".com", has_text="Lucía")
    assert lucia.locator("[data-testid=voto-like]").get_attribute("aria-pressed") == "true"
    assert "2" in lucia.locator("[data-testid=voto-like]").inner_text()
    lucia.locator("[data-testid=voto-dislike]").click()
    pg.wait_for_function("""() => { const l = [...document.querySelectorAll('.com')].find((x) => x.innerText.includes('Lucía'));
      return l.querySelector('[data-testid=voto-dislike]').getAttribute('aria-pressed') === 'true'; }""")
    lucia = pg.locator(".com", has_text="Lucía")
    assert "1" in lucia.locator("[data-testid=voto-like]").inner_text() and "1" in lucia.locator("[data-testid=voto-dislike]").inner_text()
    lucia.locator("[data-testid=voto-dislike]").click()
    pg.wait_for_function("""() => { const l = [...document.querySelectorAll('.com')].find((x) => x.innerText.includes('Lucía'));
      return !l.querySelector('.voto.activo'); }""")
    # 👍 al make en la vista grande
    pg.locator(T % "make-0").click()
    pg.locator("[data-testid=makes-ver] [data-testid=voto-like]").click()
    pg.wait_for_function("document.querySelector('[data-testid=makes-ver] [data-testid=voto-like]').getAttribute('aria-pressed') === 'true'")
    assert "3" in pg.locator("[data-testid=makes-ver] [data-testid=voto-like]").inner_text()
    pg.keyboard.press("Escape")
    # ordenar por más votados: Martín (4) primero; sólo makes: la foto
    pg.locator(T % "com-orden").select_option("votados")
    assert "Martín" in pg.locator(T % "com-0").inner_text()
    pg.locator(T % "com-solo-makes").check()
    assert pg.locator(".com").count() == 1 and pg.locator(".com .com-foto").count() == 1
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-005")
def test_mas_de_ocho_fotos_ver_mas(browser, base_url):
    muchas = [{"herramienta": "medallas", "nombre": "N%d" % i, "foto": PIXEL, "miniatura": PIXEL} for i in range(11)]
    ctx, pg, errores = abrir(browser, base_url, {"role": "visitante"}, muchas)
    pg.wait_for_selector("[data-testid=make-7]")
    assert pg.locator(".make").count() == 8 and pg.locator(T % "makes-mas").is_visible()
    pg.locator(T % "makes-mas").click()
    assert pg.locator(".make").count() == 11 and pg.locator(T % "makes-mas").is_hidden()
    assert "(11 fotos)" in pg.locator(T % "makes-fotos-n").inner_text()
    assert not errores, errores
    ctx.close()


# ----------------------------------------------------------------- Etapa 2 PR 2: helpers reutilizables
def _abrir_pagina(browser, base_url, mock, makes=(), pagina="herramientas.html"):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script(
        "try { localStorage.setItem('tb-idioma', 'es'); localStorage.removeItem('tb-recientes'); } catch (e) {}"
        "window.__EDEN_AUTH_MOCK = %s; window.__EDEN_MAKES_MOCK = %s;"
        % (json.dumps(mock), json.dumps(list(makes)))
    )
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    return ctx, pg, errores


@pytest.mark.spec("MAK-001", "MAK-002")
def test_listar_todos_multi_herramienta_y_ocultos_por_rol(browser, base_url):
    semilla = [
        {"id": 10, "herramienta": "medallas", "autor": "otro", "nombre": "Ana", "foto": PIXEL, "miniatura": PIXEL,
         "creado": "2026-01-01T10:00:00Z"},
        {"id": 11, "herramienta": "llaveros", "autor": "otro", "nombre": "Beto", "foto": PIXEL, "miniatura": PIXEL,
         "creado": "2026-01-02T10:00:00Z"},
        {"id": 12, "herramienta": "mate", "autor": "mock", "nombre": "Yo oculto", "foto": PIXEL, "miniatura": PIXEL,
         "oculto": True, "denuncias": 3, "creado": "2026-01-03T10:00:00Z"},
        {"id": 13, "herramienta": "sopa", "autor": "otro", "nombre": "Otro oculto", "foto": PIXEL, "miniatura": PIXEL,
         "oculto": True, "denuncias": 3, "creado": "2026-01-04T10:00:00Z"},
        {"id": 14, "herramienta": "topper", "autor": None, "nombre": "Nulo oculto", "foto": PIXEL, "miniatura": PIXEL,
         "oculto": True, "denuncias": 3, "creado": "2026-01-05T10:00:00Z"},
    ]
    # visitante: sólo públicos, ordenados desc y con límite respetado
    ctx, pg, errores = _abrir_pagina(browser, base_url, {"role": "visitante"}, semilla)
    res_vis = pg.evaluate("""async () => {
      const m = await import('./makes.js');
      const todos = await m.datos.listarTodos();
      const uno = await m.datos.listarTodos({ limite: 1 });
      return { ids: todos.map((x) => x.id), tools: todos.map((x) => x.herramienta),
               urls: todos.every((x) => !!x.fotoUrl && !!x.miniUrl), uno: uno.map((x) => x.id) };
    }""")
    assert res_vis["ids"] == [11, 10]
    assert res_vis["tools"] == ["llaveros", "medallas"]
    assert res_vis["urls"] is True and res_vis["uno"] == [11]
    assert not errores, errores
    ctx.close()

    # usuario: públicos + oculto propio (no los ajenos ni autor nulo)
    ctx, pg, errores = _abrir_pagina(browser, base_url, {"role": "usuario"}, semilla)
    ids_usr = pg.evaluate("""async () => {
      const m = await import('./makes.js');
      return (await m.datos.listarTodos()).map((x) => x.id);
    }""")
    assert ids_usr == [12, 11, 10]
    assert not errores, errores
    ctx.close()

    # admin: ve todos, incluidos los ocultos de otros y autor nulo
    ctx, pg, errores = _abrir_pagina(browser, base_url, {"role": "admin"}, semilla)
    ids_adm = pg.evaluate("""async () => {
      const m = await import('./makes.js');
      return (await m.datos.listarTodos()).map((x) => x.id);
    }""")
    assert ids_adm == [14, 13, 12, 11, 10]
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("MAK-001", "MAK-003")
def test_dialogo_subir_make_selector_herramienta_y_visor_link(browser, base_url, tmp_path):
    # en un generador no aparece el selector de herramienta ni el link al generador
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"}, AJENAS[:1])
    pg.wait_for_selector("[data-testid=make-0]")
    pg.locator(T % "makes-subir").click()
    assert pg.locator(T % "makes-herramienta").count() == 0
    pg.keyboard.press("Escape")
    pg.locator(T % "make-0").click()
    assert pg.locator("[data-abrir-generador]").count() == 0
    assert not errores, errores
    ctx.close()

    # visitante: crearDialogoSubirMake.abrir() pide ingresar
    ctx, pg, errores = _abrir_pagina(browser, base_url, {"role": "visitante"}, [])
    pg.evaluate("""async () => {
      const m = await import('./makes.js');
      window.__subir = m.crearDialogoSubirMake({ selectorHerramienta: true });
      window.__subir.abrir({ herramienta: 'mate' });
    }""")
    pg.wait_for_selector("[data-testid=login][open]")
    assert not errores, errores
    ctx.close()

    # usuario: elige herramienta, sube sin EXIF, cambia idioma, respeta tope 5/día y abre generador desde visor
    semilla_4 = [{"herramienta": "mate", "autor": "mock", "nombre": "Yo", "foto": PIXEL, "miniatura": PIXEL,
                  "creado": "2999-01-01T00:00:00Z"} for _ in range(4)]
    ctx, pg, errores = _abrir_pagina(browser, base_url, {"role": "usuario"}, semilla_4)
    archivo = tmp_path / "pieza_selector.jpg"
    archivo.write_bytes(foto_con_gps())
    res_init = pg.evaluate("""async () => {
      const m = await import('./makes.js');
      window.__subidos = [];
      window.__subir = m.crearDialogoSubirMake({
        selectorHerramienta: true,
        obtenerImpresoraDefault: () => 'Prusa MK4S',
        onSubido: (creado, h) => window.__subidos.push({ h, id: creado.id }),
      });
      window.__visor = m.crearVisorMake({ mostrarLinkGenerador: true });
      window.__subir.abrir({ herramienta: 'mate', texto: 'Probando selector', estrellasIniciales: 4 });
      const sel = document.querySelector('[data-testid=makes-herramienta]');
      return {
        exportsOk: [m.iniciales, m.estrellasHTML, m.votosHTML, m.confirmar].every((f) => typeof f === 'function'),
        opciones: sel.options.length,
        valor: sel.value,
        impresora: document.querySelector('[data-testid=makes-impresora]').value,
        texto: document.querySelector('[data-testid=makes-texto]').value,
        estrella4: document.querySelector('[data-testid=makes-estrellas-4]').getAttribute('aria-checked'),
      };
    }""")
    assert res_init["exportsOk"] is True
    assert res_init["opciones"] == 10 and res_init["valor"] == "mate"
    assert res_init["impresora"] == "Prusa MK4S" and res_init["texto"] == "Probando selector"
    assert res_init["estrella4"] == "true"

    # al cambiar idioma se traducen las opciones del select
    etiqueta_en = pg.evaluate("""async () => {
      const i = await import('./i18n.js');
      i.setLang('en', { save: false });
      const opt = [...document.querySelector('[data-testid=makes-herramienta]').options].find((o) => o.value === 'medallas');
      const txt = opt.textContent;
      i.setLang('es', { save: false });
      return txt;
    }""")
    assert etiqueta_en == "Medals"

    # cambia la herramienta a trofeo y sube la foto con GPS
    pg.locator(T % "makes-herramienta").select_option("trofeo")
    pg.locator(T % "makes-archivo").set_input_files(str(archivo))
    pg.wait_for_selector("[data-testid=makes-previa] img")
    pg.locator(T % "makes-publicar").click()
    pg.wait_for_function("!document.querySelector('[data-testid=makes-dialogo]').open", timeout=READY_MS)
    subido = pg.evaluate("""async () => {
      const m = await import('./makes.js');
      const todos = await m.datos.listarTodos();
      const nuevo = todos.find((x) => x.herramienta === 'trofeo');
      return { cb: window.__subidos, nuevo };
    }""")
    assert len(subido["cb"]) == 1 and subido["cb"][0]["h"] == "trofeo"
    nuevo = subido["nuevo"]
    assert nuevo["estrellas"] == 4 and nuevo["impresora"] == "Prusa MK4S"
    jpg = base64.b64decode(nuevo["foto"].split(",")[1])
    im = Image.open(io.BytesIO(jpg))
    assert im.format == "JPEG" and max(im.size) == 1600
    assert not im.getexif() and b"Exif" not in jpg[:2000] and b"MarcaDeCelular" not in jpg
    mini = Image.open(io.BytesIO(base64.b64decode(nuevo["miniatura"].split(",")[1])))
    assert max(mini.size) == 480

    # sexta foto global en 24 h (4 mate + 1 trofeo ya subidas) avisa el límite
    pg.evaluate("window.__subir.abrir({ herramienta: 'logo' });")
    pg.locator(T % "makes-archivo").set_input_files(str(archivo))
    pg.wait_for_selector("[data-testid=makes-previa] img")
    pg.locator(T % "makes-publicar").click()
    pg.wait_for_selector("[data-testid=makes-error]:not([hidden])")
    assert "5 fotos hoy" in pg.locator(T % "makes-error").inner_text()
    pg.keyboard.press("Escape")

    # visor con mostrarLinkGenerador muestra enlace y registra reciente sin navegar
    pg.evaluate("""async () => {
      const m = await import('./makes.js');
      const nuevo = (await m.datos.listarTodos()).find((x) => x.herramienta === 'trofeo');
      window.__visor.abrir(nuevo, new Map());
      const a = document.querySelector('[data-abrir-generador]');
      a.addEventListener('click', (e) => e.preventDefault());
    }""")
    link = pg.locator("[data-abrir-generador='trofeo']")
    assert link.is_visible() and link.get_attribute("href") == "trofeo.html"
    link.click()
    recientes = pg.evaluate("JSON.parse(localStorage.getItem('tb-recientes') || '[]').map((r) => r.id)")
    assert recientes[0] == "trofeo"
    assert not errores, errores
    ctx.close()
