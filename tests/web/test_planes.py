# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Planes en la web: 5 descargas por día con la cuenta gratis, Premium sin límite y la
colección de diseños (PLN-001, PLN-002). La base está simulada con el modo de prueba
(window.__EDEN_AUTH_MOCK), que cuenta igual que las funciones de supabase/esquema.sql."""
import json

import pytest

from web_helpers import READY_MS

T = "[data-testid=%s]"


def abrir(browser, base_url, mock, pagina="llaveros.html"):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.__EDEN_AUTH_MOCK = %s;" % json.dumps(mock))
    pg = ctx.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(base_url + pagina)
    return ctx, pg, errores


def listo(pg, estado="__llaveros"):
    pg.wait_for_function("(e) => window[e] && window[e].builds >= 1 && !window[e].busy", arg=estado, timeout=READY_MS)


@pytest.mark.spec("PLN-001")
def test_cinco_descargas_por_dia_con_la_cuenta_gratis(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "descargas": {"llaveros": 3, "mate": 5}})
    listo(pg)
    cupo = pg.locator(T % "cupo")
    pg.wait_for_function("document.querySelector('[data-testid=cupo]').textContent.includes('2 de 5')")
    for nombre in ("btn-3mf", "btn-stl"):                       # la 4.ª y la 5.ª
        with pg.expect_download(timeout=READY_MS):
            pg.locator(T % nombre).click()
    pg.wait_for_function("document.querySelector('[data-testid=cupo]').textContent.includes('Usaste las 5')")
    assert "agotado" in cupo.get_attribute("class")
    # la sexta no baja: aviso de Premium
    pg.locator(T % "btn-3mf").click()
    pg.wait_for_selector("[data-testid=premium][open]")
    assert "5 descargas de hoy" in pg.locator(T % "premium").inner_text()
    assert pg.evaluate("window.__EDEN_AUTH_MOCK.descargas.llaveros") == 5
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-001")
def test_premium_descarga_sin_limite(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "pro", "descargas": {"llaveros": 9}})
    listo(pg)
    pg.wait_for_function("document.querySelector('[data-testid=cupo]').textContent.includes('sin límite')")
    with pg.expect_download(timeout=READY_MS) as dl:
        pg.locator(T % "btn-3mf").click()
    assert dl.value.suggested_filename.endswith(".3mf")
    assert pg.evaluate("window.__EDEN_AUTH_MOCK.descargas.llaveros") == 10
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-001")
def test_cupo_en_todas_las_herramientas(browser, base_url):
    estados = {"macetas.html": "__eden", "mate.html": "__mate", "sopa.html": "__sopa", "topper.html": "__topper",
               "chapita.html": "__chapita", "trofeo.html": "__trofeo", "banda.html": "__banda",
               "medallas.html": "__medallas"}
    for pagina, estado in estados.items():
        h = pagina[:-5]
        ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "descargas": {h: 1}}, pagina)
        listo(pg, estado)
        pg.wait_for_function("document.querySelector('[data-testid=cupo]')?.textContent.includes('4 de 5')")
        assert pg.locator(T % "btn-coleccion").is_visible(), pagina
        assert not errores, (pagina, errores)
        ctx.close()


@pytest.mark.spec("PLN-002")
def test_coleccion_es_premium(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"})
    listo(pg)
    b = pg.locator(T % "btn-coleccion")
    assert b.locator(".badge-pro").is_visible()
    b.click()
    pg.wait_for_selector("[data-testid=premium][open]")
    assert "hasta 5 diseños por herramienta" in pg.locator(T % "premium").inner_text()
    assert not pg.locator("[data-testid=coleccion][open]").count()
    ctx.close()


@pytest.mark.spec("PLN-002")
def test_coleccion_guardar_abrir_y_borrar(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "pro"})
    listo(pg)
    W = "window.__llaveros"

    def nombres(txt):
        n = pg.evaluate(W + ".builds")
        pg.locator(T % "inp-nombres").fill(txt)
        pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)

    nombres("Lucas x3\nSofia x2")
    assert not pg.locator(T % "btn-coleccion" + " .badge-pro").is_visible()
    pg.locator(T % "btn-coleccion").click()
    pg.wait_for_selector("[data-testid=coleccion][open]")
    assert "0 de 5" in pg.locator(T % "col-conteo").inner_text()
    pg.locator(T % "col-nombre").fill("Pedido Lucas y Sofía")
    pg.locator(T % "col-guardar").click()
    pg.wait_for_function("document.querySelector('[data-testid=col-conteo]').textContent.includes('1 de 5')")
    assert "Pedido Lucas y Sofía" in pg.locator(T % "col-item-0").inner_text()
    assert pg.locator(T % "col-item-0" + " img").get_attribute("src").startswith("data:image/jpeg")
    # 4 más: llega a 5 y no deja guardar otro
    for i in range(4):
        pg.locator(T % "col-nombre").fill("Diseño %d" % i)
        pg.locator(T % "col-guardar").click()
        pg.wait_for_function("(n) => document.querySelector('[data-testid=col-conteo]').textContent.includes(n + ' de 5')", arg=i + 2)
    assert pg.locator(T % "col-guardar").is_disabled()
    pg.keyboard.press("Escape")
    # otro diseño en la página; abrir el guardado lo vuelve a poner (y se puede deshacer)
    nombres("Mateo")
    # el historial mira cada 250 ms: si el armado de «abrir» cae en el mismo tic que el de «Mateo», ese
    # paso no se anota nunca. Esperar a que «Mateo» sea el último paso registrado antes de abrir.
    pg.wait_for_function("JSON.parse(window.__historial.claves.at(-1) ?? 'null')?.[0]?.nombres === 'Mateo'")
    pg.locator(T % "btn-coleccion").click()
    pg.wait_for_selector("[data-testid=coleccion][open]")
    i = [pg.locator(T % ("col-item-%d" % k)).inner_text() for k in range(5)].index(
        next(t for t in [pg.locator(T % ("col-item-%d" % k)).inner_text() for k in range(5)] if "Pedido" in t))
    n = pg.evaluate(W + ".builds")
    pg.locator(T % ("col-abrir-%d" % i)).click()
    pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)
    assert pg.locator(T % "inp-nombres").input_value() == "Lucas x3\nSofia x2"
    assert pg.evaluate(W + ".summary.total") == 5
    # el historial anota el paso al terminar el armado (cada 250 ms)
    pg.wait_for_function("window.__historial.posicion === window.__historial.pasos - 1 && "
                         "JSON.parse(window.__historial.claves.at(-2) ?? 'null')?.[0]?.nombres === 'Mateo'")
    pg.wait_for_timeout(400)
    n = pg.evaluate(W + ".builds")
    pg.keyboard.press("Control+z")
    pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)
    assert pg.locator(T % "inp-nombres").input_value() == "Mateo"
    # borrar libera lugar
    pg.locator(T % "btn-coleccion").click()
    pg.wait_for_selector("[data-testid=coleccion][open]")
    pg.locator(T % "col-borrar-0").click()
    pg.wait_for_function("document.querySelector('[data-testid=col-conteo]').textContent.includes('4 de 5')")
    assert pg.locator(T % "col-guardar").is_enabled()
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-001")
def test_cupos_de_hoy_por_herramienta(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "descargas": {"llaveros": 3, "mate": 5}}, "licencia.html")
    res = pg.evaluate("""async () => {
      const auth = await import("./auth.js");
      const planes = await import("./planes.js");
      await auth.initAuth();
      const cupos = await planes.cuposDeHoy();
      cupos.llaveros = 99;
      return {
        herramientas: planes.HERRAMIENTAS_CON_COLECCION,
        maxTotal: planes.MAX_DISENOS_TOTAL,
        cuposAntesMutacion: { ...window.__EDEN_AUTH_MOCK.descargas },
        cuposLeidos: await planes.cuposDeHoy(),
      };
    }""")
    assert len(res["herramientas"]) == 9 and "logo" not in res["herramientas"]
    assert res["maxTotal"] == 45
    assert res["cuposAntesMutacion"] == {"llaveros": 3, "mate": 5}
    assert res["cuposLeidos"] == {"llaveros": 3, "mate": 5}
    assert not errores, errores
    ctx.close()

    # visitante y sin-cuentas: devuelve {}
    for role in ("visitante", "sin-cuentas"):
        ctx, pg, errores = abrir(browser, base_url, {"role": role, "descargas": {"llaveros": 2}}, "licencia.html")
        res = pg.evaluate("""async () => {
          const auth = await import("./auth.js");
          const planes = await import("./planes.js");
          await auth.initAuth();
          return await planes.cuposDeHoy();
        }""")
        assert res == {}, role
        assert not errores, (role, errores)
        ctx.close()

    # timeout: no queda colgado si la base no contesta
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "colgar": "cupo"}, "licencia.html")
    pg.add_init_script("window.__EDEN_ESPERA_BASE_MS = 250;")
    pg.reload()
    res = pg.evaluate("""async () => {
      const auth = await import("./auth.js");
      const planes = await import("./planes.js");
      await auth.initAuth();
      try {
        await planes.cuposDeHoy();
        return { ok: true };
      } catch (e) {
        return { ok: false, sinRespuesta: !!e.sinRespuesta };
      }
    }""")
    assert res == {"ok": False, "sinRespuesta": True}
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("PLN-002")
def test_listar_todos_los_disenos_multiherramienta(browser, base_url):
    semilla = [
        {"id": 1, "herramienta": "llaveros", "nombre": "Viejo", "datos": {"c": {}, "x": None},
         "miniatura": "", "creado": "2026-01-01T10:00:00.000Z"},
        {"id": 2, "herramienta": "mate", "nombre": "Nuevo", "datos": {"c": {}, "x": None},
         "miniatura": "", "creado": "2026-03-01T10:00:00.000Z"},
        {"id": 3, "herramienta": "chapita", "nombre": "Medio", "datos": {"c": {}, "x": None},
         "miniatura": "", "creado": "2026-02-01T10:00:00.000Z"},
    ]
    ctx, pg, errores = abrir(browser, base_url, {"role": "pro", "disenos": semilla}, "licencia.html")
    res = pg.evaluate("""async () => {
      const auth = await import("./auth.js");
      const planes = await import("./planes.js");
      await auth.initAuth();
      const ordenInicial = window.__EDEN_AUTH_MOCK.disenos.map((d) => d.id);
      const todos = await planes.listarTodosLosDisenos();
      const ordenMockDespues = window.__EDEN_AUTH_MOCK.disenos.map((d) => d.id);
      const guardado = await planes.guardarDiseno("banda", "Recibida", { c: { texto: "ANA" }, x: null }, "");
      const conNuevo = await planes.listarTodosLosDisenos();
      await planes.borrarDiseno(2);
      const trasBorrar = await planes.listarTodosLosDisenos();
      return {
        ordenInicial,
        ordenMockDespues,
        todos: todos.map((d) => [d.id, d.herramienta, d.nombre]),
        guardadoHerr: guardado.herramienta,
        conNuevoLen: conNuevo.length,
        trasBorrarIds: trasBorrar.map((d) => d.id),
      };
    }""")
    assert res["todos"] == [[2, "mate", "Nuevo"], [3, "chapita", "Medio"], [1, "llaveros", "Viejo"]]
    assert res["ordenMockDespues"] == res["ordenInicial"] == [1, 2, 3]
    assert res["guardadoHerr"] == "banda" and res["conNuevoLen"] == 4
    assert 2 not in res["trasBorrarIds"] and len(res["trasBorrarIds"]) == 3
    assert not errores, errores
    ctx.close()

    # ex-Pro (usuario) sigue viendo los diseños guardados previamente
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario", "disenos": semilla[:2]}, "licencia.html")
    ids = pg.evaluate("""async () => {
      const auth = await import("./auth.js");
      const planes = await import("./planes.js");
      await auth.initAuth();
      return (await planes.listarTodosLosDisenos()).map((d) => d.id);
    }""")
    assert ids == [2, 1]
    assert not errores, errores
    ctx.close()

    # visitante y sin-cuentas: devuelve []
    for role in ("visitante", "sin-cuentas"):
        ctx, pg, errores = abrir(browser, base_url, {"role": role, "disenos": semilla}, "licencia.html")
        res = pg.evaluate("""async () => {
          const auth = await import("./auth.js");
          const planes = await import("./planes.js");
          await auth.initAuth();
          return await planes.listarTodosLosDisenos();
        }""")
        assert res == [], role
        assert not errores, (role, errores)
        ctx.close()


@pytest.mark.spec("PLN-002")
def test_handoff_diseno_restaura_limpia_y_permite_deshacer(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "pro"}, "llaveros.html")
    listo(pg)
    W = "window.__llaveros"
    valor_inicial = pg.locator(T % "inp-nombres").input_value()
    n = pg.evaluate(W + ".builds")
    pg.locator(T % "inp-nombres").fill("Lucas x3\nSofia x2")
    pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)
    datos = pg.evaluate("() => { const p = window.__historial.capturar(); return { c: p.c, x: p.x }; }")

    # abrir sin ?diseno=1 NO consume ni aplica el diseño pendiente
    pg.evaluate("""async ([datos]) => {
      const { prepararAperturaDiseno } = await import("./planes.js");
      prepararAperturaDiseno("llaveros", datos, "Pedido Lucas");
    }""", [datos])
    pg.goto(base_url + "llaveros.html")
    listo(pg)
    pg.wait_for_timeout(600)
    assert pg.locator(T % "inp-nombres").input_value() == valor_inicial
    assert pg.evaluate("sessionStorage.getItem('motorcito-abrir-diseno')") is not None

    # abrir con ?diseno=1 aplica el diseño, limpia URL/sessionStorage y permite Ctrl+Z
    pg.goto(base_url + "llaveros.html?diseno=1")
    pg.wait_for_function("() => document.querySelector('[data-testid=inp-nombres]')?.value === 'Lucas x3\\nSofia x2'"
                         " && window.__llaveros && window.__llaveros.summary?.total === 5 && !window.__llaveros.busy",
                         timeout=READY_MS)
    assert "diseno=1" not in pg.url
    assert pg.evaluate("sessionStorage.getItem('motorcito-abrir-diseno')") is None
    pg.wait_for_function("window.__historial.pasos >= 2 && window.__historial.posicion === window.__historial.pasos - 1")
    pg.wait_for_timeout(400)
    n = pg.evaluate(W + ".builds")
    pg.keyboard.press("Control+z")
    pg.wait_for_function("(n) => window.__llaveros.builds > n && !window.__llaveros.busy", arg=n, timeout=READY_MS)
    assert pg.locator(T % "inp-nombres").input_value() == valor_inicial

    # recargar no vuelve a aplicar el diseño
    pg.reload()
    listo(pg)
    pg.wait_for_timeout(600)
    assert pg.locator(T % "inp-nombres").input_value() == valor_inicial

    # si la herramienta del payload no coincide, se descarta y se limpia igual
    pg.evaluate("""async ([datos]) => {
      const { prepararAperturaDiseno } = await import("./planes.js");
      prepararAperturaDiseno("mate", datos, "Otro");
    }""", [datos])
    pg.goto(base_url + "llaveros.html?diseno=1")
    listo(pg)
    pg.wait_for_timeout(600)
    assert pg.locator(T % "inp-nombres").input_value() == valor_inicial
    assert "diseno=1" not in pg.url
    assert pg.evaluate("sessionStorage.getItem('motorcito-abrir-diseno')") is None
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("CUE-008")
def test_mount_account_con_theme_host_y_sin_feedback_flotante(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "usuario"}, "licencia.html")
    res = pg.evaluate("""async () => {
      const tHost = document.createElement("div");
      tHost.id = "test-theme-host";
      const aHost = document.createElement("div");
      aHost.id = "test-account-host";
      document.body.append(tHost, aHost);
      const { mountAccount, openLogin } = await import("./auth-ui.js");
      const { mountFeedback, abrirFeedback } = await import("./feedback.js");
      mountAccount(aHost, { themeHost: tHost, sinBotonFeedbackFlotante: true });
      mountFeedback(openLogin, { sinFlotante: true });
      await new Promise((r) => setTimeout(r, 150));
      const temaEnHost = !!tHost.querySelector("[data-testid=btn-tema]");
      const temaEnCuenta = !!aHost.querySelector("[data-testid=btn-tema]");
      const flotantes = document.querySelectorAll(".fb-flotante").length;
      const botonesFb = document.querySelectorAll("[data-testid=btn-feedback]").length;
      abrirFeedback();
      const dlgAbierto = !!document.querySelector("[data-testid=feedback][open]");
      const formVisible = !document.querySelector("[data-testid=fb-form]").hidden;
      return { temaEnHost, temaEnCuenta, flotantes, botonesFb, dlgAbierto, formVisible };
    }""")
    assert res == {
        "temaEnHost": True,
        "temaEnCuenta": False,
        "flotantes": 0,
        "botonesFb": 0,
        "dlgAbierto": True,
        "formVisible": True,
    }
    assert not errores, errores
    ctx.close()


@pytest.mark.spec("CUE-007")
def test_impresoras_local_y_recientes(browser, base_url):
    ctx, pg, errores = abrir(browser, base_url, {"role": "sin-cuentas"}, "licencia.html")
    res = pg.evaluate("""async () => {
      const { IMPRESORAS, leerImpresoraLocal, guardarImpresoraLocal, leerRecientes, registrarReciente } = await import("./impresoras.js");
      localStorage.removeItem("tb-impresora");
      localStorage.removeItem("tb-recientes");
      const inicial = leerImpresoraLocal();
      const larga = "   Bambu   Lab  " + "X".repeat(60);
      guardarImpresoraLocal(larga);
      const guardada = leerImpresoraLocal();
      const cruda = localStorage.getItem("tb-impresora");
      guardarImpresoraLocal("   ");
      const borrada = localStorage.getItem("tb-impresora");
      localStorage.setItem("tb-recientes", "{{basura");
      const basura = leerRecientes();
      localStorage.setItem("tb-recientes", JSON.stringify([
        { id: "invalida", ts: 1 },
        { id: "mate", ts: 2 },
        { id: "mate", ts: 3 },
        { id: "sopa", ts: 4 },
        { id: "banda", ts: 5 },
        { id: "trofeo", ts: 6 },
      ]));
      const filtrados = leerRecientes().map((r) => r.id);
      localStorage.removeItem("tb-recientes");
      registrarReciente("llaveros");
      registrarReciente("mate");
      registrarReciente("macetas");
      registrarReciente("llaveros");
      registrarReciente("no-existe");
      registrarReciente("topper");
      const finales = leerRecientes().map((r) => r.id);
      return {
        tieneA1Mini: IMPRESORAS.includes("Bambu Lab A1 mini"),
        cantidad: IMPRESORAS.length,
        inicial,
        guardadaLen: guardada.length,
        guardadaEmpieza: guardada.startsWith("Bambu Lab X"),
        crudaLen: cruda.length,
        borrada,
        basura,
        filtrados,
        finales,
      };
    }""")
    assert res["tieneA1Mini"] and res["cantidad"] >= 10
    assert res["inicial"] == ""
    assert res["guardadaLen"] == 50 and res["crudaLen"] == 50 and res["guardadaEmpieza"]
    assert res["borrada"] is None
    assert res["basura"] == []
    assert res["filtrados"] == ["mate", "sopa", "banda"]
    assert res["finales"] == ["topper", "llaveros", "macetas"]
    assert not errores, errores
    ctx.close()
