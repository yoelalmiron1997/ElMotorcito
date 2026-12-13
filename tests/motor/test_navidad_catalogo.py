# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Bolitas de Navidad en el catálogo y la base (NAV-009, CA10 del encargo 040): «navidad» está en todas las
listas del repo, y el esquema de Supabase se puede volver a correr sin perder datos."""
import os
import re
import shutil
import socket
import subprocess
import tempfile

import pytest

import test_planes_sql as base          # el mismo Postgres de mentira y los mismos ayudantes

REPO = base.REPO
WEB = os.path.join(REPO, "web")
LISTA_SQL = re.compile(r"\(([^()]*'logo'[^()]*)\)")


def _leer(*partes):
    with open(os.path.join(REPO, *partes), encoding="utf-8") as fh:
        return fh.read()


@pytest.mark.spec("NAV-009")
def test_navidad_esta_en_la_web_y_la_base():
    # web: cada lista de herramientas
    planes = re.search(r"export const HERRAMIENTAS = \[([^\]]*)\]", _leer("web", "planes.js")).group(1)
    assert "navidad" in re.findall(r'"(\w+)"', planes)
    feedback = re.search(r"export const HERRAMIENTAS = \{([^}]*)\}", _leer("web", "feedback.js")).group(1)
    assert "navidad" in re.findall(r"(\w+):", feedback)
    assert re.search(r'\bnavidad: "Bolitas de Navidad"', _leer("web", "colecciones.js"))
    assert re.search(r'\bnavidad: "las bolitas de Navidad"', _leer("web", "makes.js"))
    cat = _leer("web", "herramientas.js")
    assert re.search(r'id: "navidad", ruta: "navidad\.html", modal: "navidad-modal", categoria: "personalizacion"', cat)
    # base: los dos check de feedback y herramienta_valida
    sql = _leer("supabase", "esquema.sql")
    listas = [set(re.findall(r"'(\w+)'", m)) for m in LISTA_SQL.findall(sql)]
    assert len(listas) == 3, "tienen que estar los dos check de feedback y herramienta_valida"
    assert all("navidad" in l for l in listas), listas


@pytest.mark.spec("NAV-009")
def test_navidad_esta_en_el_servidor_y_en_el_armado_del_sitio():
    """Los trae el PR del motor: hasta que entre, este test queda en rojo."""
    assert re.search(r'"navidad":\s*"navidad_web"', _leer("server", "api.py"))
    armado = _leer("tools", "build_site.py")
    assert '"navidad_core.py"' in armado and '"navidad_web.py"' in armado


def _sin_navidad(sql):
    """El esquema como estaba antes: las tres listas sin navidad."""
    viejo = sql.replace("'medallas', 'navidad', 'logo'", "'medallas', 'logo'")
    assert viejo != sql and "navidad" not in viejo
    return viejo


@pytest.fixture()
def pg_viejo():
    """Un Postgres con el esquema anterior (sin navidad) y las cuentas de siempre."""
    if not os.path.exists(os.path.join(base.BIN, "initdb")):
        pytest.skip("sin Postgres local")
    d = tempfile.mkdtemp(prefix="tb_pg_nav_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    run = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True)
    usuario = None
    if os.geteuid() == 0:
        if not base._hay_usuario("postgres"):
            pytest.skip("sin usuario postgres")
        usuario = "postgres"
        shutil.chown(d, "postgres")
    como = (lambda *a: run("runuser", "-u", usuario, "--", *a)) if usuario else run
    como(os.path.join(base.BIN, "initdb"), "-D", d + "/data", "-A", "trust", "-U", "postgres")
    como(os.path.join(base.BIN, "pg_ctl"), "-D", d + "/data", "-l", d + "/log", "-o", "-p %d -k %s -h 127.0.0.1" % (port, d), "-w", "start")
    psql = lambda sql, rol=None, uid=None: base._psql(port, sql, rol, uid)
    try:
        psql(base.STUB)
        psql("insert into auth.users values ('%s', 'nav@x.com')" % UID)
        psql(_sin_navidad(_leer("supabase", "esquema.sql")))
        psql(base.GRANTS)
        yield psql
    finally:
        como(os.path.join(base.BIN, "pg_ctl"), "-D", d + "/data", "-m", "immediate", "stop")
        shutil.rmtree(d, ignore_errors=True)


UID = "00000000-0000-0000-0000-0000000000e4"      # distinto del de los otros tests


@pytest.mark.spec("NAV-009")
def test_correr_el_esquema_de_nuevo_no_pierde_datos_y_navidad_entra(pg_viejo):
    pg = pg_viejo
    # antes del esquema nuevo, navidad no entra
    assert pg("select herramienta_valida('navidad')") == "f"
    for sql in (
        "insert into feedback (autor, nombre, herramienta, texto) values ('%s', 'Ana', 'navidad', 'hola')" % UID,
        "insert into disenos (autor, herramienta, nombre, datos) values ('%s', 'navidad', 'X', '{}')" % UID,
        "insert into makes (autor, nombre, herramienta, foto, miniatura) values ('%s', 'Ana', 'navidad', '%s/abcdefgh.jpg', '%s/abcdefgh_t.jpg')" % (UID, UID, UID),
    ):
        with pytest.raises(RuntimeError, match="check"):
            pg(sql)
    # filas de siempre, con las listas viejas
    pg("insert into feedback (autor, nombre, herramienta, texto) values ('%s', 'Ana', 'medallas', 'sigue acá')" % UID)
    pg("insert into disenos (autor, herramienta, nombre, datos) values ('%s', 'medallas', 'Mi diseño', '{\"c\": {}}')" % UID)
    pg("insert into makes (autor, nombre, herramienta, foto, miniatura) values ('%s', 'Ana', 'medallas', '%s/abcdefgh.jpg', '%s/abcdefgh_t.jpg')" % (UID, UID, UID))
    pg("insert into descargas (autor, herramienta, dia) values ('%s', 'medallas', current_date)" % UID)
    antes = {t: pg("select count(*) from %s" % t) for t in ("feedback", "disenos", "makes", "descargas")}
    assert antes == {"feedback": "1", "disenos": "1", "makes": "1", "descargas": "1"}
    # el esquema nuevo, dos veces
    nuevo = _leer("supabase", "esquema.sql")
    pg(nuevo)
    pg(nuevo)
    despues = {t: pg("select count(*) from %s" % t) for t in antes}
    assert despues == antes, "correr el esquema de nuevo perdió filas"
    # y navidad entra en las cuatro
    pg("insert into feedback (autor, nombre, herramienta, texto) values ('%s', 'Ana', 'navidad', 'bolitas')" % UID)
    pg("insert into disenos (autor, herramienta, nombre, datos) values ('%s', 'navidad', 'Bolitas', '{\"c\": {}}')" % UID)
    pg("insert into makes (autor, nombre, herramienta, foto, miniatura) values ('%s', 'Ana', 'navidad', '%s/bolitas01.jpg', '%s/bolitas01_t.jpg')" % (UID, UID, UID))
    pg("insert into descargas (autor, herramienta, dia) values ('%s', 'navidad', current_date)" % UID)
    assert pg("select herramienta_valida('navidad')") == "t"
    assert {t: pg("select count(*) from %s where herramienta = 'navidad'" % t) for t in antes} == \
        {"feedback": "1", "disenos": "1", "makes": "1", "descargas": "1"}


@pytest.mark.spec("NAV-011")
def test_los_textos_de_la_tarjeta_y_el_pop_up_no_hacen_pasar_la_vista_3d_por_una_pieza_real():
    """La miniatura es una vista 3D del generador: el alt empieza con «Vista 3D» y ningún texto dice «foto»,
    «impresa» ni «probado» (en el alt, tampoco «impres»)."""
    cat = _leer("web", "herramientas.js")
    tarjeta = re.search(r'\{\s*id: "navidad".*?\n  \},', cat, re.S).group(0)
    alt = re.search(r'alt: "([^"]*)"', tarjeta).group(1)
    assert alt.startswith("Vista 3D") and "foto" not in alt.lower() and "impres" not in alt.lower(), alt
    index = _leer("web", "index.html")
    modal = re.search(r'<dialog class="modal" id="navidad-modal".*?</dialog>', index, re.S).group(0)
    assert 'data-testid="popup-navidad"' in modal and 'href="navidad.html" data-testid="abrir-navidad"' in modal
    descripcion = re.search(r'descripcion: "([^"]*)"', tarjeta).group(1)
    for texto in (descripcion, re.sub(r"<[^>]+>", " ", modal)):
        assert not re.search(r"\bfotos?\b|\bimpresas?\b|probad[oa]s?", texto.lower()), texto
