# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Taller 3D: las pruebas de aceptación del encargo, con el motor real de los llaveros y del
llavero con logo. Cuentas simuladas (__EDEN_AUTH_MOCK): ninguna cuenta ni cupo real."""
import io
import json
import re
import zipfile

import pytest

import taller_fixtures as F
from web_helpers import READY_MS

T = "[data-testid=%s]"
W = "window.__taller"


def contexto(browser, ancho=1366, alto=860, auth=None, init=""):
    ctx = browser.new_context(viewport={"width": ancho, "height": alto}, locale="es-AR", accept_downloads=True,
                              has_touch=ancho < 800, is_mobile=ancho < 800)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;%s" % (json.dumps(auth or {"role": "sin-cuentas"}), init))
    return ctx


def errores_de(pg):
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    return errores


def abrir_taller(ctx, base_url, ruta="taller.html"):
    pg = ctx.new_page()
    err = errores_de(pg)
    pg.goto(base_url + ruta)
    pg.wait_for_function(W + " && " + W + ".listo", timeout=READY_MS)
    return pg, err


def llavero_luna(ctx, base_url, nombre="LUNA"):
    """El generador de llaveros con un nombre, listo para mandar al taller."""
    gen = ctx.new_page()
    gen.goto(base_url + "llaveros.html")
    gen.wait_for_function("window.__llaveros && window.__llaveros.ready && window.__llaveros.summary", timeout=READY_MS)
    gen.fill(T % "inp-nombres", nombre)
    gen.wait_for_function("(n) => window.__llaveros.summary.actual && window.__llaveros.summary.actual.nombre === n && !window.__llaveros.busy", arg=nombre, timeout=READY_MS)
    gen.wait_for_timeout(400)
    return gen


def mandar(gen, ctx, base_url):
    url = gen.evaluate("window.__historial.abrirEnTaller(false)")
    pg, err = abrir_taller(ctx, base_url, url)
    pg.wait_for_function(W + ".previa", timeout=READY_MS)
    return pg, err


def objetos(pg):
    return pg.evaluate(W + ".p.objetos.map((o) => ({ id: o.id, nombre: o.nombre, tipo: o.tipo, grupo: o.grupo, tam: " + W + ".cajaMundo(o).tam }))")


def tam(pg, i):
    return [round(x, 2) for x in pg.evaluate("(i) => %s.cajaMundo(%s.p.objetos[i]).tam" % (W, W), i)]


def elegir(pg, i):
    pg.locator("[data-testid=tl-lista] li").nth(i).locator("[data-elegir]").click()


def escribir(pg, testid, valor):
    pg.fill(T % testid, str(valor).replace(".", ","))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(120)


def importar(pg, ruta, ok=True):
    pg.set_input_files(T % "tl-archivo", ruta)
    if ok:
        pg.wait_for_selector(T % "tl-import-ficha")


# ------------------------------------------------------------------ entrega 1
@pytest.mark.spec("TAL-001")
def test_luna_a_mora_sin_tocar_el_original(browser, base_url):
    """Abrí el diseño, cambiale el nombre a MORA; el generador sigue diciendo LUNA y la copia, reabierta, MORA."""
    ctx = contexto(browser)
    gen = llavero_luna(ctx, base_url)
    descargas_antes = gen.evaluate("JSON.stringify(window.__EDEN_AUTH_MOCK.descargas || {})")
    pg, err = mandar(gen, ctx, base_url)
    # la mesa recibe la base y el texto como piezas separadas (vista previa en celeste, después agregar)
    assert pg.evaluate(W + ".previa.items.map((i) => i.nombre)") == ["Base", "Texto LUNA"]
    pg.click(T % "tl-previa-agregar")
    obs = objetos(pg)
    assert [o["tipo"] for o in obs] == ["generador", "generador"] and not any(o["grupo"] for o in obs)
    # mover el texto a la derecha (lugar para el zorro) y cambiarle el nombre
    elegir(pg, 1)
    assert pg.locator(T % "tl-texto-gen").is_visible()
    escribir(pg, "tl-c-x", 40)
    pos = pg.evaluate(W + ".p.objetos.map((o) => o.pos)")
    pg.fill(T % "tl-texto-valor", "MORA")
    pg.click(T % "tl-texto-aplicar")
    pg.wait_for_function(W + ".p.objetos.some((o) => o.nombre === 'Texto MORA')", timeout=READY_MS)
    assert pg.evaluate(W + ".p.objetos.map((o) => o.pos)") == pos            # nada se movió
    assert pg.evaluate(W + ".p.objetos.every((o) => o.origen.opts.nombres === 'MORA')")
    # el original sigue igual y no se gastó ninguna descarga
    assert gen.locator(T % "inp-nombres").input_value() == "LUNA"
    assert gen.evaluate("window.__llaveros.summary.actual.nombre") == "LUNA"
    assert gen.evaluate("JSON.stringify(window.__EDEN_AUTH_MOCK.descargas || {})") == descargas_antes
    # deshacer vuelve a LUNA y rehacer a MORA
    pg.click(T % "tl-deshacer")
    assert pg.evaluate(W + ".p.objetos[1].nombre") == "Texto LUNA"
    pg.click(T % "tl-rehacer")
    assert pg.evaluate(W + ".p.objetos[1].nombre") == "Texto MORA"
    # reabrir la copia
    pg.wait_for_function(W + ".guardado.estado === 'ok'")
    pg.wait_for_timeout(700)
    pg.reload()
    pg.wait_for_function(W + " && " + W + ".listo", timeout=READY_MS)
    assert pg.evaluate(W + ".p.objetos.map((o) => o.nombre)") == ["Base", "Texto MORA"]
    assert pg.evaluate(W + ".p.objetos.map((o) => o.pos)") == pos
    assert "Guardado en este dispositivo" in pg.locator(T % "tl-guardado").inner_text()
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-001")
def test_mover_girar_escalar_con_medidas_y_teclado(browser, base_url, tmp_path):
    """Escalá el zorro de 40 × 32 × 52 a 50 de ancho con el candado: 50 × 40 × 65. Vistas, deshacer y rehacer."""
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    ruta = tmp_path / "zorro.stl"
    ruta.write_bytes(F.stl_bin(F.zorro_tris()))
    pg.click(T % "tl-importar")
    importar(pg, str(ruta))
    pg.click(T % "tl-import-ok")
    pg.click(T % "tl-previa-agregar")
    assert tam(pg, 0) == [40, 32, 52]
    assert pg.locator(T % "tl-candado").get_attribute("aria-pressed") == "true"
    escribir(pg, "tl-c-ancho", 50)
    assert tam(pg, 0) == [50, 40, 65]
    assert pg.evaluate(W + ".cajaMundo(" + W + ".p.objetos[0]).min[2]") == pytest.approx(0, abs=1e-3)   # sigue apoyado
    for v in ("frente", "arriba", "lado", "libre"):
        pg.click(T % ("tl-vista-" + v))
    assert tam(pg, 0) == [50, 40, 65]
    pg.click(T % "tl-deshacer")
    assert tam(pg, 0) == [40, 32, 52]
    pg.click(T % "tl-rehacer")
    assert tam(pg, 0) == [50, 40, 65]
    # sin candado: solo el ancho
    pg.click(T % "tl-candado")
    escribir(pg, "tl-c-ancho", 60)
    assert tam(pg, 0) == [60, 40, 65]
    pg.keyboard.press("Control+z")
    # girar 90° (con un valor exacto) y mover con el teclado
    escribir(pg, "tl-c-rz", 90)
    assert tam(pg, 0) == [40, 50, 65]
    x0 = pg.evaluate(W + ".p.objetos[0].pos[0]")
    pg.locator(T % "tl-vista").click(position={"x": 5, "y": 300})          # el foco fuera de los campos (deselecciona)
    elegir(pg, 0)
    pg.locator("[data-testid=tl-pieza-0]").focus()
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Shift+ArrowRight")
    assert pg.evaluate(W + ".p.objetos[0].pos[0]") == pytest.approx(x0 + 11)
    # en un campo de texto, Ctrl+Z es del texto (no deshace la mesa)
    pasos = pg.evaluate(W + ".hist.pos")
    pg.click(T % "tl-sel-nombre")
    pg.keyboard.press("Control+z")
    assert pg.evaluate(W + ".hist.pos") == pasos
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-001")
def test_arrastrar_en_la_mesa_es_un_paso_y_escape_cancela(browser, base_url):
    """El arrastre normal corre la pieza en el plano; uno confirmado es un deshacer; Escape lo cancela."""
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.click(T % "tl-cajon-cerrar")
    pg.click(T % "tl-vista-arriba")
    pg.wait_for_timeout(300)
    c = pg.evaluate("(() => { const o = %s.p.objetos[0]; const b = %s.cajaMundo(o); return %s.mesa.aPantalla([(b.min[0]+b.max[0])/2, (b.min[1]+b.max[1])/2, b.max[2]]); })()" % (W, W, W))
    pos0 = pg.evaluate(W + ".p.objetos[0].pos")
    pasos0 = pg.evaluate(W + ".hist.pos")
    pg.mouse.move(c["x"], c["y"])
    pg.mouse.down()
    for k in range(1, 9):
        pg.mouse.move(c["x"] + k * 25, c["y"], steps=2)
    pg.mouse.up()
    pos1 = pg.evaluate(W + ".p.objetos[0].pos")
    assert pos1[0] > pos0[0] + 5 and pos1[2] == pos0[2]
    assert pg.evaluate(W + ".hist.pos") == pasos0 + 1                         # un solo paso
    assert pos1[0] == round(pos1[0])                                          # ajuste de 1 mm
    # Escape durante el arrastre: vuelve a su lugar y no crea paso
    c = pg.evaluate("(() => { const o = %s.p.objetos[0]; const b = %s.cajaMundo(o); return %s.mesa.aPantalla([(b.min[0]+b.max[0])/2, (b.min[1]+b.max[1])/2, b.max[2]]); })()" % (W, W, W))
    pg.mouse.move(c["x"], c["y"])
    pg.mouse.down()
    pg.mouse.move(c["x"] - 60, c["y"] + 30, steps=5)
    pg.keyboard.press("Escape")
    pg.mouse.up()
    assert pg.evaluate(W + ".p.objetos[0].pos") == pos1
    assert pg.evaluate(W + ".hist.pos") == pasos0 + 1
    pg.click(T % "tl-deshacer")
    assert pg.evaluate(W + ".p.objetos[0].pos") == pos0
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-002")
def test_agregar_a_esta_mesa_o_empezar_otra_conserva_el_borrador(browser, base_url):
    ctx = contexto(browser)
    gen = llavero_luna(ctx, base_url)
    pg, err = mandar(gen, ctx, base_url)
    pg.click(T % "tl-previa-agregar")
    id1 = pg.evaluate(W + ".p.id")
    pg.wait_for_function(W + ".guardado.estado === 'ok'")
    # segunda llegada con la mesa abierta: pregunta
    url = gen.evaluate("window.__historial.abrirEnTaller(false)")
    pg.goto(base_url + url)
    pg.wait_for_function(W + " && " + W + ".listo")
    pg.wait_for_selector(T % "tl-otra-mesa")
    pg.click(T % "tl-otra-mesa")
    pg.click(T % "tl-previa-agregar")
    assert pg.evaluate(W + ".p.id") != id1 and len(objetos(pg)) == 2
    # la anterior sigue en Mesas
    pg.click(T % "tl-mesas")
    pg.wait_for_selector("[data-abrir-mesa='%s']" % id1)
    pg.click("[data-abrir-mesa='%s']" % id1)
    pg.wait_for_function("(id) => %s.p.id === id" % W, arg=id1)
    assert len(objetos(pg)) == 2
    # una mesa vacía
    pg.click(T % "tl-mesas")
    pg.click(T % "tl-mesa-nueva")
    assert objetos(pg) == [] and pg.locator(T % "tl-vacia").is_visible()
    assert not err, err
    ctx.close()


# ------------------------------------------------------------------ entrega 2
@pytest.mark.spec("TAL-003")
def test_zorro_solo_o_conjunto_de_dos_desde_la_coleccion(browser, base_url, tmp_path):
    """Con base y texto: el zorro solo deja 3 objetos; el conjunto Bosque (zorro y estrella), 4.
    Cancelar la vista previa deja los dos originales."""
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    # armar la colección: zorro (pieza) y Bosque (conjunto de zorro + estrella), en este dispositivo
    ruta = tmp_path / "bosque.3mf"
    ruta.write_bytes(F.tmf([("Zorro", F.zorro_tris(), "#FF6A13", (0, 0, 0)), ("Estrella", F.caja(0, 0, 0, 20, 20, 6), "#FEC600", (50, 0, 0))]))
    pg.click(T % "tl-importar")
    importar(pg, str(ruta))
    assert "2 ·" in pg.locator(T % "tl-import-piezas").inner_text()
    pg.click(T % "tl-import-ok")
    pg.click(T % "tl-previa-agregar")
    ids = pg.evaluate(W + ".p.objetos.map((o) => o.id)")
    pg.evaluate("(ids) => %s.seleccionar(ids)" % W, ids)
    pg.evaluate("() => %s.guardarCopia({ nombre: 'Bosque', carpeta: 'Clientes', tipo: 'conjunto' })" % W)
    pg.evaluate("(id) => %s.seleccionar([id])" % W, ids[0])
    pg.evaluate("() => %s.guardarCopia({ nombre: 'Zorro', carpeta: 'General', tipo: 'pieza' })" % W)
    # la mesa del cartel: base y texto LUNA
    gen = llavero_luna(ctx, base_url)
    url = gen.evaluate("window.__historial.abrirEnTaller(false)")
    pg.goto(base_url + url)
    pg.wait_for_function(W + " && " + W + ".listo")
    pg.click(T % "tl-otra-mesa")
    pg.click(T % "tl-previa-agregar")
    assert len(objetos(pg)) == 2
    pg.click(T % "tl-coleccion")
    pg.wait_for_selector(T % "tl-col-lista")
    # cancelar la vista previa: siguen los dos
    pg.check(T % "tl-col-chk-Zorro")
    pg.click(T % "tl-col-agregar")
    pg.wait_for_function(W + ".previa")
    assert pg.locator(T % "tl-previa").is_visible() and pg.evaluate(W + ".previa.items.length") == 1
    pg.click(T % "tl-previa-cancelar")
    assert len(objetos(pg)) == 2
    # el zorro solo: una sola copia, elegida
    pg.click(T % "tl-col-agregar")
    pg.wait_for_function(W + ".previa")
    pg.click(T % "tl-previa-agregar")
    obs = objetos(pg)
    assert len(obs) == 3 and pg.evaluate(W + ".sel.length") == 1 and obs[2]["nombre"] == "Zorro"
    assert [round(x) for x in obs[2]["tam"]] == [40, 32, 52]
    pg.click(T % "tl-deshacer")
    assert len(objetos(pg)) == 2
    # el conjunto Bosque: dos vistas previas, se agregan juntas y quedan separadas
    pg.click(T % "tl-coleccion")
    pg.click(T % "tl-coleccion")
    pg.wait_for_selector(T % "tl-col-lista")
    pg.check(T % "tl-col-chk-Bosque")
    pg.click(T % "tl-col-agregar")
    pg.wait_for_function(W + ".previa")
    assert pg.evaluate(W + ".previa.items.length") == 2
    assert pg.locator(".tl-previa-lista li").count() == 2
    assert pg.locator(T % "tl-separadas").is_checked()
    pg.click(T % "tl-previa-agregar")
    obs = objetos(pg)
    assert len(obs) == 4 and not obs[2]["grupo"] and not obs[3]["grupo"]
    # se mueven por separado
    p3 = pg.evaluate(W + ".p.objetos[3].pos")
    elegir(pg, 2)
    escribir(pg, "tl-c-x", 0)
    assert pg.evaluate(W + ".p.objetos[3].pos") == p3
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-004")
def test_importar_danado_y_valido_malla_sin_texto(browser, base_url, tmp_path):
    """Un archivo dañado no cambia el proyecto; un STL válido pide confirmar unidades, explica que es
    una malla y sigue disponible Agregar texto."""
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    antes = pg.evaluate("JSON.stringify(%s.p)" % W)
    roto = tmp_path / "roto.3mf"
    roto.write_bytes(b"PK\x03\x04 esto no es un 3mf")
    pg.click(T % "tl-importar")
    importar(pg, str(roto), ok=False)
    pg.wait_for_selector(T % "tl-import-error")
    assert "dañado" in pg.locator(T % "tl-import-error").inner_text()
    pg.click(T % "tl-dlg-ok")
    assert pg.evaluate("JSON.stringify(%s.p)" % W) == antes
    cortado = tmp_path / "cortado.stl"
    cortado.write_bytes(F.stl_bin(F.zorro_tris())[:-20])
    importar(pg, str(cortado), ok=False)
    pg.wait_for_selector(T % "tl-import-error")
    pg.click(T % "tl-dlg-ok")
    # un STL de texto en centímetros: hay que confirmar la unidad (el tamaño cambia al elegirla)
    ok = tmp_path / "zorro.stl"
    ok.write_bytes(F.stl_ascii([tuple(tuple(c / 10 for c in p) for p in t) for t in F.zorro_tris()]))
    importar(pg, str(ok))
    assert pg.locator(T % "tl-import-confirmar-u").is_visible()
    pg.select_option(T % "tl-import-u", "cm")
    assert pg.locator(T % "tl-import-tam").inner_text().startswith("40 × 32 × 52")
    pg.click(T % "tl-import-ok")
    pg.click(T % "tl-previa-agregar")
    assert [round(x) for x in tam(pg, 1)] == [40, 32, 52]
    assert pg.locator(T % "tl-nota-malla").is_visible()
    assert pg.locator(T % "tl-sel-tipo").inner_text() == "Malla importada"
    assert pg.locator(T % "tl-texto-gen").count() == 0 and pg.locator(T % "tl-texto-propio").count() == 0
    pg.click(T % "tl-texto")
    pg.fill(T % "tl-nt-valor", "ZORRO")
    pg.click(T % "tl-nt-agregar")
    pg.click(T % "tl-previa-agregar")
    assert objetos(pg)[-1]["tipo"] == "texto"
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-005")
def test_liviano_cambia_solo_la_vista_y_conserva_medidas(browser, base_url, tmp_path):
    """Liviano usa menos triángulos en pantalla con las mismas medidas; exportar desde Liviano u
    Original da el mismo archivo."""
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-esfera")
    pg.click(T % "tl-previa-agregar")
    escribir(pg, "tl-f-diametro", 60)
    o = pg.evaluate(W + ".p.objetos[0].id")
    tris = lambda: pg.evaluate("(id) => { const o = %s.objeto(id); return [%s.mallaFinal(o).t.length / 3, %s.mallaVista(o).t.length / 3]; }" % (W, W, W), o)
    t0 = tris()
    assert t0[0] == t0[1] and t0[0] > 6000
    medidas = tam(pg, 0)
    pg.check(T % "tl-liviano")
    t1 = tris()
    assert t1[0] == t0[0] and t1[1] < t0[0] * 0.75
    caja_vista = pg.evaluate("(id) => { const o = %s.objeto(id); return %s.G.caja(%s.mallaVista(o)).tam; }" % (W, W, W), o)
    assert [round(x, 2) for x in caja_vista] == [round(x, 2) for x in medidas]
    assert tam(pg, 0) == medidas
    # un objeto simple no se toca
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    assert pg.evaluate("(() => { const o = %s.p.objetos[1]; return %s.mallaFinal(o) === %s.mallaVista(o); })()" % (W, W, W))
    archivos = []
    for liv in (True, False):
        pg.set_checked(T % "tl-liviano", liv)
        pg.click(T % "tl-exportar")
        with pg.expect_download() as dl:
            pg.click(T % "tl-exp-descargar")
        archivos.append(open(dl.value.path(), "rb").read())
        pg.click("#tl-dialogo [data-cerrar]")
    modelos = [zipfile.ZipFile(io.BytesIO(a)).read("3D/3dmodel.model") for a in archivos]
    assert modelos[0] == modelos[1]
    assert not err, err
    ctx.close()


# ------------------------------------------------------------------ entrega 3
@pytest.mark.spec("TAL-006")
def test_apoyar_la_estrella_encima_del_texto_con_contacto(browser, base_url):
    ctx = contexto(browser)
    gen = llavero_luna(ctx, base_url)
    pg, err = mandar(gen, ctx, base_url)
    pg.click(T % "tl-previa-agregar")
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-estrella")
    pg.click(T % "tl-previa-agregar")
    # sin estar encima: avisa y no se mueve
    estrella = 2
    z0 = pg.evaluate(W + ".p.objetos[2].pos[2]")
    pg.click(T % "tl-alinear")
    pg.click(T % "tl-apoyar-encima")
    pg.check("input[name=tl-base][value='%s']" % pg.evaluate(W + ".p.objetos[1].id"))
    pg.click(T % "tl-dlg-ok")
    assert "no está sobre" in pg.locator(T % "tl-guardado").inner_text()
    assert pg.evaluate(W + ".p.objetos[2].pos[2]") == z0
    # sobre el texto: la persona elige la superficie y se comprueba el contacto
    texto = pg.evaluate("%s.cajaMundo(%s.p.objetos[1])" % (W, W))
    escribir(pg, "tl-c-x", (texto["min"][0] + texto["max"][0]) / 2)
    escribir(pg, "tl-c-y", (texto["min"][1] + texto["max"][1]) / 2)
    pg.click(T % "tl-alinear")
    pg.click(T % "tl-apoyar-encima")
    pg.check("input[name=tl-base][value='%s']" % pg.evaluate(W + ".p.objetos[1].id"))
    pg.click(T % "tl-dlg-ok")
    assert "se comprobó el contacto" in pg.locator(T % "tl-guardado").inner_text()
    b = pg.evaluate("%s.cajaMundo(%s.p.objetos[2])" % (W, W))
    assert b["min"][2] == pytest.approx(texto["max"][2], abs=0.05)
    assert pg.evaluate("%s.hayContacto(%s.p.objetos[2], %s.p.objetos[1])" % (W, W, W))
    # apoyar en la mesa
    pg.click(T % "tl-alinear")
    pg.click(T % "tl-apoyar-base")
    assert pg.evaluate("%s.cajaMundo(%s.p.objetos[2]).min[2]" % (W, W)) == pytest.approx(0, abs=1e-3)
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-007")
def test_agrupar_unir_y_deshacer(browser, base_url):
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.click(T % "tl-forma-cilindro")
    pg.click(T % "tl-previa-agregar")
    ids = pg.evaluate(W + ".p.objetos.map((o) => o.id)")
    pg.evaluate("(ids) => %s.seleccionar(ids)" % W, ids)
    pg.click(T % "tl-agrupar")
    assert len(set(o["grupo"] for o in objetos(pg))) == 1 and objetos(pg)[0]["grupo"]
    # elegir una pieza elige el grupo; moverlo mueve las dos
    pg.evaluate("%s.seleccionar([])" % W)
    elegir(pg, 0)
    assert pg.evaluate(W + ".sel.length") == 2
    pg.locator("[data-testid=tl-pieza-0]").focus()
    p = pg.evaluate(W + ".p.objetos.map((o) => o.pos[0])")
    pg.keyboard.press("ArrowLeft")
    assert pg.evaluate(W + ".p.objetos.map((o) => o.pos[0])") == [x - 1 for x in p]
    assert pg.locator(T % "tl-agrupar").inner_text().strip().endswith("Desagrupar")
    pg.click(T % "tl-agrupar")
    assert not any(o["grupo"] for o in objetos(pg))
    # unir: una sola pieza; se puede deshacer
    pg.evaluate("(ids) => %s.seleccionar(ids)" % W, ids)
    pg.click(T % "tl-unir")
    assert len(objetos(pg)) == 1 and objetos(pg)[0]["tipo"] == "malla"
    assert "Revisá la unión" in pg.locator(T % "tl-guardado").inner_text()
    pg.click(T % "tl-deshacer")
    assert len(objetos(pg)) == 2
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-008")
def test_perforar_el_llavero_de_costa_acuatica_y_recuperar(browser, base_url):
    """Un cilindro que no cruza avisa; uno de 4 mm que atraviesa deja un orificio pasante solo en el
    llavero; deshacer recupera la pieza; el corte se puede editar y se guarda con sus valores."""
    ctx = contexto(browser)
    gen = ctx.new_page()
    gen.goto(base_url + "logo.html")
    gen.wait_for_function("window.__logo && window.__logo.builds >= 1 && !window.__logo.busy", timeout=READY_MS)
    gen.click(T % "paso-personaliza")
    gen.click(T % "ajustes" + " > summary")
    gen.uncheck(T % "chk-agujero")
    gen.wait_for_timeout(300)
    gen.wait_for_function("!window.__logo.busy && window.__logo.builtRev === window.__logo.rev", timeout=READY_MS)
    gen.click(T % "paso-descarga")
    gen.click(T % "lg-taller")
    gen.wait_for_url("**/taller.html*")
    pg = gen
    err = errores_de(pg)
    pg.wait_for_function(W + " && " + W + ".listo && " + W + ".previa", timeout=READY_MS)
    assert not pg.locator(T % "tl-separadas").is_checked()                   # el llavero llega como un grupo
    pg.click(T % "tl-previa-agregar")
    n = len(objetos(pg))
    vol0 = pg.evaluate("%s.p.objetos.map((o) => Math.abs(%s.G.volumen(%s.mallaFinal(o))))" % (W, W, W))
    B = pg.evaluate("(() => { const T = %s; const cs = T.p.objetos.map((o) => T.cajaMundo(o)); return { x0: Math.min(...cs.map((c) => c.min[0])), y0: Math.min(...cs.map((c) => c.min[1])), y1: Math.max(...cs.map((c) => c.max[1])) }; })()" % W)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cilindro")
    pg.click(T % "tl-previa-agregar")
    escribir(pg, "tl-f-diametro", 4)
    escribir(pg, "tl-f-alto", 8)
    pg.click(T % "tl-hueco")
    assert pg.locator(T % "tl-panel-hueco").is_visible()
    assert pg.locator(T % "tl-destino").input_value().startswith("g:")
    # 1) no cruza: avisa y no cambia nada
    pg.click(T % "tl-aplicar-corte")
    assert "no toca" in pg.locator(T % "tl-aviso-corte").inner_text()
    assert len(objetos(pg)) == n + 1
    # 2) atraviesa el borde del llavero
    escribir(pg, "tl-c-x", B["x0"] + 4)
    escribir(pg, "tl-c-y", (B["y0"] + B["y1"]) / 2)
    escribir(pg, "tl-c-z", -1)
    pg.click(T % "tl-aplicar-corte")
    pg.wait_for_function("(n) => %s.p.objetos.length === n" % W, arg=n)
    assert "Corte aplicado" in pg.locator(T % "tl-guardado").inner_text()
    vol1 = pg.evaluate("%s.p.objetos.map((o) => Math.abs(%s.G.volumen(%s.mallaFinal(o))))" % (W, W, W))
    cambiadas = [i for i in range(n) if abs(vol1[i] - vol0[i]) > 0.5]
    assert cambiadas and all(vol1[i] < vol0[i] for i in cambiadas)
    # orificio pasante: ninguna pieza tiene material en el eje del cilindro; al lado, sí
    eje = [B["x0"] + 4, (B["y0"] + B["y1"]) / 2]
    hay = "(p) => %s.p.objetos.some((o) => { const m = %s.G.aplicar(%s.mallaFinal(o), %s.G.matriz(o.pos, o.rot, o.esc)); return %s.G.alturaEn(m, p[0], p[1]) !== null; })" % (W, W, W, W, W)
    assert not pg.evaluate(hay, eje)
    assert pg.evaluate(hay, [eje[0] + 4, eje[1]])
    # el corte queda en el proyecto con sus valores, y se puede editar
    op = pg.evaluate("%s.p.objetos.find((o) => o.ops.length).ops[0]" % W)
    assert op["forma"] == "cilindro" and op["medidas"]["diametro"] == 4 and op["medidas"]["alto"] == 8
    # 3) deshacer recupera la pieza anterior (y el cilindro)
    pg.click(T % "tl-deshacer")
    assert len(objetos(pg)) == n + 1
    vol2 = pg.evaluate("%s.p.objetos.slice(0, %d).map((o) => Math.abs(%s.G.volumen(%s.mallaFinal(o))))" % (W, n, W, W))
    assert vol2 == pytest.approx(vol0, rel=1e-6)
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-009")
def test_exportar_cuatro_piezas_colores_y_medidas(browser, base_url, tmp_path):
    """El cartel con cuatro objetos y cinco colores: con cuatro bobinas sugiere usar el naranja del
    zorro en la estrella (antes y después, con confirmación). El archivo lleva las piezas y medidas."""
    ctx = contexto(browser)
    gen = llavero_luna(ctx, base_url)
    pg, err = mandar(gen, ctx, base_url)
    pg.click(T % "tl-previa-agregar")
    ruta = tmp_path / "zorro.stl"
    ruta.write_bytes(F.stl_bin(F.zorro_tris()))
    pg.click(T % "tl-importar")
    importar(pg, str(ruta))
    pg.click(T % "tl-import-ok")
    pg.click(T % "tl-previa-agregar")
    pg.click("[data-testid=tl-color-ff6a13]")                       # zorro naranja
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-estrella")
    pg.click(T % "tl-previa-agregar")
    pg.click("[data-testid=tl-color-fec600]")                       # estrella amarilla
    # base y texto: dos colores más; y uno distinto para tener cinco
    pg.evaluate("(() => { %s.p.objetos[0].color = '#0056b8'; %s.p.objetos[1].color = '#f7e6de'; %s.confirmar('color'); })()" % (W, W, W))
    pg.click(T % "tl-cajon-cerrar")
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.evaluate("(() => { const o = %s.p.objetos[4]; o.color = '#000000'; %s.confirmar('color'); })()" % (W, W))
    assert len(set(pg.evaluate(W + ".p.objetos.map((o) => o.color)"))) == 5
    pg.click(T % "tl-exportar")
    pg.select_option(T % "tl-exp-ams", "4")
    assert pg.locator(T % "tl-exp-total").inner_text().startswith("5 objetos · 5 colores")
    sug = pg.locator(T % "tl-sugerencia")
    assert sug.is_visible()
    assert pg.evaluate(W + ".p.objetos.map((o) => o.color)").count("#000000") == 1       # sin confirmar no cambia nada
    pg.click(T % "tl-sug-aplicar")
    assert len(set(pg.evaluate(W + ".p.objetos.map((o) => o.color)"))) == 4
    assert pg.locator(T % "tl-sugerencia").count() == 0
    with pg.expect_download() as dl:
        pg.click(T % "tl-exp-descargar")
    z = zipfile.ZipFile(dl.value.path())
    modelo = z.read("3D/3dmodel.model").decode()
    assert modelo.count("<object ") == 5 and modelo.count("<item ") == 5
    cfg = z.read("Metadata/model_settings.config").decode()
    assert sorted(set(re.findall(r'key="extruder" value="(\d)"', cfg))) == ["1", "2", "3", "4"]
    # las medidas del zorro dentro del archivo
    obj = re.search(r'<object id="3" name="zorro" type="model"><mesh><vertices>(.*?)</vertices>', modelo).group(1)
    xs = [float(x) for x in re.findall(r'x="([-\d.]+)"', obj)]
    zs = [float(x) for x in re.findall(r'z="([-\d.]+)"', obj)]
    assert max(xs) - min(xs) == pytest.approx(40, abs=0.01) and max(zs) - min(zs) == pytest.approx(52, abs=0.01)
    # el STL: un archivo por color
    pg.check(T % "tl-fmt-stl")
    with pg.expect_download() as dl:
        pg.click(T % "tl-exp-descargar")
    assert len(zipfile.ZipFile(dl.value.path()).namelist()) == 4
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-009")
def test_descarga_pide_ingreso_y_conserva_la_mesa_y_el_fallo_no_la_pierde(browser, base_url):
    ctx = contexto(browser, auth={"role": "visitante", "loginRole": "usuario"})
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.click(T % "tl-exportar")
    pg.click(T % "tl-exp-descargar")
    pg.wait_for_selector("dialog[open] [data-testid=login-email]")
    pg.reload()
    pg.wait_for_function(W + " && " + W + ".listo", timeout=READY_MS)
    assert len(objetos(pg)) == 1
    ctx.close()
    # cuenta con el cupo agotado: no sale el archivo, se explica y la mesa queda
    ctx = contexto(browser, auth={"role": "usuario", "descargas": {"taller": 5}})
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    bajadas = []
    pg.on("download", lambda d: bajadas.append(d))
    pg.click(T % "tl-exportar")
    pg.click(T % "tl-exp-descargar")
    pg.wait_for_function("() => document.querySelector('[data-testid=tl-exp-aviso]').dataset.estado === 'err'")
    assert "descargas de hoy" in pg.locator(T % "tl-exp-aviso").inner_text() and not bajadas
    assert len(objetos(pg)) == 1
    ctx.close()


@pytest.mark.spec("TAL-010")
def test_guardar_una_copia_en_clientes_proyecto_y_pieza(browser, base_url):
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.click(T % "tl-forma-cilindro")
    pg.click(T % "tl-previa-agregar")
    escribir(pg, "tl-f-diametro", 4)
    escribir(pg, "tl-f-alto", 30)
    escribir(pg, "tl-c-z", -2)
    pg.click(T % "tl-hueco")
    pg.select_option(T % "tl-destino", pg.evaluate(W + ".p.objetos[0].id"))
    escribir(pg, "tl-c-x", pg.evaluate("(() => { const b = %s.cajaMundo(%s.p.objetos[0]); return (b.min[0] + b.max[0]) / 2; })()" % (W, W)))
    escribir(pg, "tl-c-y", 0)
    pg.click(T % "tl-aplicar-corte")
    pg.wait_for_function(W + ".p.objetos.length === 1")
    pg.click(T % "tl-coleccion")
    pg.click(T % "tl-guardar-coleccion")
    pg.fill(T % "tl-g-nombre", "Cubo perforado")
    pg.fill(T % "tl-g-carpeta", "Clientes")
    pg.click(T % "tl-g-ok")
    pg.wait_for_selector(T % "tl-col-lista")
    pg.click(T % "tl-guardar-coleccion")
    pg.fill(T % "tl-g-nombre", "Cubo listo")
    pg.fill(T % "tl-g-carpeta", "Clientes")
    pg.check(T % "tl-g-pieza")
    pg.click(T % "tl-g-ok")
    pg.wait_for_timeout(300)
    col = pg.evaluate("(async () => (await (await import('./taller-almacen.js')).todos('piezas')).map((x) => x.valor))()")
    proy = next(x for x in col if x["nombre"] == "Cubo perforado")
    pieza = next(x for x in col if x["nombre"] == "Cubo listo")
    assert proy["carpeta"] == "Clientes" and proy["tipo"] == "proyecto"
    assert proy["proyecto"]["objetos"][0]["ops"][0]["medidas"]["diametro"] == 4   # el corte sigue editable
    assert pieza["tipo"] == "pieza" and len(pieza["objetos"]) == 1
    # la pieza 3D en otra mesa: con el corte ya hecho
    pg.click(T % "tl-mesas")
    pg.click(T % "tl-mesa-nueva")
    pg.click(T % "tl-coleccion")
    pg.wait_for_selector(T % "tl-col-lista")
    pg.check('[data-testid="tl-col-chk-Cubo listo"]')
    pg.click(T % "tl-col-agregar")
    pg.wait_for_function(W + ".previa")
    pg.click(T % "tl-previa-agregar")
    v = pg.evaluate("Math.abs(%s.G.volumen(%s.mallaFinal(%s.p.objetos[0])))" % (W, W, W))
    assert v == pytest.approx(8000 - 3.14159 * 4 * 20, rel=0.02)
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-011")
@pytest.mark.parametrize("ancho", [360, 390, 768, 1366])
def test_seleccion_campos_y_panel_en_cada_ancho(browser, base_url, ancho):
    """Una sola barra (en el celular, abajo); la pieza sigue visible mientras se escribe."""
    ctx = contexto(browser, ancho=ancho, alto=800 if ancho > 400 else 760)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    if pg.locator(T % "tl-cajon-cerrar").is_visible():
        pg.click(T % "tl-cajon-cerrar")
    assert pg.locator(T % "tl-barra").count() == 1
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    assert pg.evaluate("innerWidth") == ancho                                 # sin achicar la página para que entre
    if ancho <= 860:
        assert pg.evaluate("() => document.getElementById('tl-barra').closest('.tl-props') !== null")
        assert not pg.locator(T % "tl-rail").is_visible()                    # con algo elegido, el panel es el contextual
    campo = pg.locator(T % "tl-c-ancho")
    campo.scroll_into_view_if_needed()
    campo.focus()
    vista = pg.locator(T % "tl-vista").bounding_box()
    assert vista["height"] > 200 and vista["y"] + vista["height"] > 0
    escribir(pg, "tl-c-ancho", 30)
    assert tam(pg, 0)[0] == 30
    # objetivos de 44 px en el celular
    if ancho <= 860:
        chicos = pg.evaluate("""() => [...document.querySelectorAll('.tl-props button, .tl-props input, .tl-props select, .tl-rail button')]
          .filter((e) => e.offsetParent && e.getBoundingClientRect().height < 39.5).map((e) => (e.dataset.testid || e.textContent.trim()) + ':' + Math.round(e.getBoundingClientRect().height))""")
        assert not chicos, chicos
    pg.keyboard.press("Escape")
    pg.locator("body").click(position={"x": 2, "y": 2})
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-011")
def test_sin_visor_la_mesa_se_conserva_y_se_recupera(browser, base_url):
    ctx = contexto(browser, init="window.__EDEN_SIN_WEBGL = true;")
    pg, err = abrir_taller(ctx, base_url)
    assert pg.locator(T % "visor-falla").is_visible()
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    assert len(objetos(pg)) == 1                                            # se puede seguir trabajando
    ctx.close()
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.evaluate("() => %s.mesa.renderer.getContext().getExtension('WEBGL_lose_context').loseContext()" % W)
    pg.wait_for_selector(T % "visor-falla", state="visible")
    pg.click(T % "visor-reintentar")
    assert pg.locator("[data-testid=tl-vista] canvas").count() == 1
    assert len(objetos(pg)) == 1
    assert not err, err
    ctx.close()


@pytest.mark.spec("TAL-012")
def test_el_guardado_fallido_se_avisa_y_se_reintenta(browser, base_url):
    ctx = contexto(browser)
    pg, err = abrir_taller(ctx, base_url)
    pg.evaluate("window.__TALLER_FALLAR_GUARDADO = true")
    pg.click(T % "tl-formas")
    pg.click(T % "tl-forma-cubo")
    pg.click(T % "tl-previa-agregar")
    pg.wait_for_function(W + ".guardado.estado === 'error'")
    assert pg.locator(T % "tl-reintentar-guardar").is_visible()
    pg.evaluate("window.__TALLER_FALLAR_GUARDADO = false")
    pg.click(T % "tl-reintentar-guardar")
    pg.wait_for_function(W + ".guardado.estado === 'ok'")
    assert "Guardado en este dispositivo" in pg.locator(T % "tl-guardado").inner_text()
    ctx.close()


@pytest.mark.spec("TAL-013")
def test_el_taller_no_manda_nada_afuera(browser, base_url, tmp_path):
    """Abrir, importar y editar no hace pedidos a otros sitios ni sube el archivo."""
    ctx = contexto(browser)
    pg = ctx.new_page()
    pedidos = []
    pg.on("request", lambda r: pedidos.append((r.method, r.url)))
    pg.goto(base_url + "taller.html")
    pg.wait_for_function(W + " && " + W + ".listo", timeout=READY_MS)
    ruta = tmp_path / "zorro.stl"
    ruta.write_bytes(F.stl_bin(F.zorro_tris()))
    pg.click(T % "tl-importar")
    importar(pg, str(ruta))
    pg.click(T % "tl-import-ok")
    pg.click(T % "tl-previa-agregar")
    from urllib.parse import urlparse
    local = urlparse(base_url).hostname
    assert not [u for m, u in pedidos if urlparse(u).hostname not in (local, None) and not u.startswith(("data:", "blob:"))]
    assert not [m for m, u in pedidos if m not in ("GET", "HEAD")]
    ctx.close()


@pytest.mark.spec("TAL-002")
def test_anadir_al_taller_desde_la_coleccion_del_generador(browser, base_url):
    """«Añadir al taller» en un diseño guardado: se abre ese diseño y llega al taller (no lo que se ve)."""
    ctx = contexto(browser, auth={"role": "pro"})
    gen = llavero_luna(ctx, base_url)
    gen.click(T % "btn-coleccion")
    gen.fill(T % "col-nombre", "Cartel de Luna")
    gen.click(T % "col-guardar")
    gen.wait_for_selector(T % "col-taller-0")
    gen.click("dialog[open] [data-close]")
    gen.fill(T % "inp-nombres", "SOL")
    gen.wait_for_function("() => window.__llaveros.summary.actual.nombre === 'SOL' && !window.__llaveros.busy", timeout=READY_MS)
    gen.click(T % "btn-coleccion")
    gen.click(T % "col-taller-0")
    gen.wait_for_url("**/taller.html*", timeout=READY_MS)
    gen.wait_for_function(W + " && " + W + ".listo && " + W + ".previa", timeout=READY_MS)
    assert gen.evaluate(W + ".previa.items.map((i) => i.nombre)") == ["Base", "Texto LUNA"]
    ctx.close()


@pytest.mark.spec("TAL-014")
def test_taller_en_el_menu(browser, base_url):
    for ancho, tid in ((1360, "nav-taller"), (390, "drawer-taller")):
        ctx = browser.new_context(viewport={"width": ancho, "height": 900})
        ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps({"role": "sin-cuentas"}))
        pg = ctx.new_page()
        pg.goto(base_url + "herramientas.html")
        if ancho < 600:
            pg.locator("[data-testid=btn-menu]").first.click()
        link = pg.locator("[data-testid=%s]" % tid)
        link.wait_for(state="visible", timeout=10_000)
        assert link.get_attribute("href").endswith("taller.html")
        link.click()
        pg.wait_for_url(re.compile(r"taller\.html"))
        pg.wait_for_function("window.__taller && window.__taller.listo", timeout=READY_MS)
        ctx.close()
