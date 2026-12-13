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
    """Se escribe como la cuenta (rol authenticated y auth.uid() = UID), porque los triggers de feedback y makes
    anotan los envíos con auth.uid() y las políticas lo piden. La cuenta es Premium para poder guardar diseños."""
    pg = pg_viejo
    como = lambda sql: pg(sql, "authenticated", UID)
    pg("update perfiles set rol = 'pro' where id = '%s'" % UID)
    feedback = "insert into feedback (autor, nombre, herramienta, texto) values ('%s', 'Ana', '%s', 'una idea')"
    diseno = "insert into disenos (herramienta, nombre, datos) values ('%s', 'Diseño', '{\"c\": {}}')"
    make = ("insert into makes (nombre, herramienta, foto, miniatura) values ('Ana', '%s', '" + UID
            + "/%s.jpg', '" + UID + "/%s_t.jpg')")
    # antes del esquema nuevo, navidad no entra en ninguna de las cuatro
    assert pg("select herramienta_valida('navidad')") == "f"
    with pytest.raises(RuntimeError, match="check"):
        como(feedback % (UID, "navidad"))
    pg("delete from feedback_envios")                      # el envío de arriba no se anota (falló), por las dudas
    with pytest.raises(RuntimeError, match="check"):
        como(diseno % "navidad")
    with pytest.raises(RuntimeError, match="check"):
        como(make % ("navidad", "bolitas01", "bolitas01"))
    with pytest.raises(RuntimeError, match="herramienta_invalida"):
        como("select registrar_descarga('navidad')")
    # filas de siempre, con las listas viejas
    como(feedback % (UID, "medallas"))
    como(diseno % "medallas")
    como(make % ("medallas", "abcdefgh", "abcdefgh"))
    como("select registrar_descarga('medallas')")
    tablas = ("feedback", "disenos", "makes", "descargas")
    antes = {t: pg("select count(*) from %s" % t) for t in tablas}
    assert antes == {"feedback": "1", "disenos": "1", "makes": "1", "descargas": "1"}
    # el esquema nuevo, dos veces
    nuevo = _leer("supabase", "esquema.sql")
    pg(nuevo)
    pg(nuevo)
    assert {t: pg("select count(*) from %s" % t) for t in tablas} == antes, "correr el esquema de nuevo perdió filas"
    # y navidad entra en las cuatro (feedback tiene una espera de 15 s entre envíos: se borra el registro)
    pg("delete from feedback_envios")
    como(feedback % (UID, "navidad"))
    como(diseno % "navidad")
    como(make % ("navidad", "bolitas01", "bolitas01"))
    como("select registrar_descarga('navidad')")
    assert pg("select herramienta_valida('navidad')") == "t"
    assert {t: pg("select count(*) from %s where herramienta = 'navidad'" % t) for t in tablas} == \
        {"feedback": "1", "disenos": "1", "makes": "1", "descargas": "1"}
    assert {t: pg("select count(*) from %s" % t) for t in tablas} == {t: "2" for t in tablas}
