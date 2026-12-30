# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Reglas de las cuentas: el esquema de Supabase (RLS) y que el repo no guarde claves."""
import json
import os
import re
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SQL_TODO = open(os.path.join(REPO, "supabase", "esquema.sql"), encoding="utf-8").read().lower()
SQL, SQL_FB = SQL_TODO.split("-- feedback de la comunidad", 1)        # cuentas y roles | feedback
SQL_FB = SQL_FB.split("-- makes:", 1)[0]   # los makes (fotos públicas) tienen sus propias pruebas
AUTH_JS = open(os.path.join(REPO, "web", "auth.js"), encoding="utf-8").read()


@pytest.mark.spec("CUE-003")
def test_rls_y_roles():
    assert "alter table public.perfiles enable row level security" in SQL
    assert "default 'usuario'" in SQL
    assert re.search(r"check \(rol in \('usuario', 'pro', 'admin'\)\)", SQL)
    # sólo un admin actualiza roles; no hay política de insert/delete para usuarios
    upd = re.search(r'create policy "admin cambia roles" on public.perfiles\s+for update using \(public.es_admin\(\)\) '
                    r'with check \(public.es_admin\(\)\)', SQL)
    assert upd, "falta la política de update sólo para admin"
    assert "for insert" not in SQL and "for delete" not in SQL and "for all" not in SQL
    assert "after insert on auth.users" in SQL and "nuevo_perfil" in SQL
    assert "no podés quitarte el rol de administrador" in SQL


@pytest.mark.spec("CUE-003")
def test_los_roles_de_la_web_coinciden_con_la_base():
    roles_js = set(re.findall(r"^\s{2}(\w+): \{ label:", AUTH_JS, re.M))
    assert roles_js == {"visitante", "usuario", "pro", "admin"}
    assert set(re.findall(r"'(usuario|pro|admin)'", SQL)) == roles_js - {"visitante"}
    assert "service_role" not in AUTH_JS


@pytest.mark.spec("CUE-003")
def test_el_repo_no_guarda_claves_secretas():
    """La clave de la web es la 'anon' (pública): nunca la service_role."""
    import base64
    cfg = open(os.path.join(REPO, "web", "config.js"), encoding="utf-8").read()
    for tok in re.findall(r"eyJ[\w-]+\.([\w-]+)\.[\w-]+", cfg):
        payload = json.loads(base64.urlsafe_b64decode(tok + "=" * (-len(tok) % 4)))
        assert payload["role"] == "anon", payload
    assert "service_role" not in cfg.replace("NUNCA poner acá la clave service_role", "")


@pytest.mark.spec("CUE-001", "WEB-036")
def test_la_config_sale_de_las_variables(tmp_path):
    nm = os.path.join(REPO, "node_modules")
    if not os.path.isdir(nm):
        pytest.skip("sin node_modules")
    env = dict(os.environ, SUPABASE_URL="https://ejemplo.supabase.co", SUPABASE_ANON_KEY="clave-publica")
    out = tmp_path / "site"
    subprocess.check_call([sys.executable, os.path.join(REPO, "tools", "build_site.py"), "--out", str(out)],
                          env=env, stdout=subprocess.DEVNULL)
    cfg = (out / "config.js").read_text(encoding="utf-8")
    data = json.loads(cfg.split("SUPABASE = ")[1].split("\n")[0].rstrip().rstrip(";"))
    # config.js tiene que exportar todo lo que importan auth.js, captcha.js y servidor.js
    for nombre in ("SUPABASE", "CAPTCHA", "API"):
        assert "export const %s = " % nombre in cfg
    assert data == {"url": "https://ejemplo.supabase.co", "anonKey": "clave-publica"}
    assert (out / "vendor" / "supabase" / "supabase.js").is_file()
    tw = out / "tailwind.css"
    assert tw.is_file() and tw.stat().st_size > 0
    tw_txt = tw.read_text(encoding="utf-8")
    assert not re.search(r"(?:https?:)?//|@import|cdn\.tailwindcss", tw_txt, re.I)
    for page in ("index.html", "herramientas.html", "colecciones.html", "makes.html", "macetas.html", "admin.html", "calidad/index.html"):
        assert (out / page).is_file()


@pytest.mark.spec("WEB-036")
def test_compilar_tailwind_falla_si_falta_node_modules(tmp_path):
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import build_site
    with pytest.raises(RuntimeError, match="tailwindcss"):
        build_site.compilar_tailwind(str(tmp_path / "out"), str(tmp_path / "sin_nm"))


@pytest.mark.spec("WEB-036")
def test_build_site_con_out_relativo_desde_otro_cwd(tmp_path):
    import shutil
    nm = os.path.join(REPO, "node_modules")
    if not os.path.isdir(nm):
        pytest.skip("sin node_modules")
    rel = "sitio_rel_%d" % os.getpid()
    en_root = os.path.join(REPO, rel)
    assert not os.path.exists(en_root)
    try:
        subprocess.check_call(
            [sys.executable, os.path.join(REPO, "tools", "build_site.py"), "--out", rel],
            cwd=str(tmp_path),
            stdout=subprocess.DEVNULL,
        )
        assert (tmp_path / rel / "tailwind.css").is_file(), "falta tailwind.css en <cwd>/%s" % rel
        assert (tmp_path / rel / "tailwind.css").stat().st_size > 0
        assert not os.path.exists(en_root), "tailwind.css se escribió bajo REPO en vez de cwd"
    finally:
        if os.path.exists(en_root):
            shutil.rmtree(en_root)


@pytest.mark.spec("CUE-009")
def test_feedback_con_rls():
    for t in ("feedback", "feedback_respuestas", "feedback_votos"):
        assert "create table if not exists public.%s" % t in SQL_FB
        assert "alter table public.%s enable row level security" % t in SQL_FB
        pols = re.findall(r'create policy "[^"]+" on public\.%s\s+for (\w+) to authenticated (using|with check) \(([^;]*)\);' % t, SQL_FB)
        por = {}
        for accion, _, cond in pols:
            por.setdefault(accion, []).append(cond)
        assert por["select"] == ["true"], t
        assert por["insert"] and all("autor = auth.uid()" in c for c in por["insert"]), t
        assert por["delete"] and all(c.startswith("autor = auth.uid()") for c in por["delete"]), t
        # nada "for all" ni políticas para anónimos
        assert "for all" not in SQL_FB and " to anon" not in SQL_FB
    # el estado sólo lo cambia el admin; nadie más actualiza
    upd = re.findall(r'on public\.(\w+)\s+for update to authenticated using \(([^)]*\))\) with check \(([^)]*\))\)', SQL_FB)
    assert upd == [("feedback", "public.es_admin()", "public.es_admin()")], upd
    assert "estado = 'abierto'" in SQL_FB                      # se crea siempre abierto
    assert "check (tipo in ('idea', 'error', 'comentario'))" in SQL_FB
    assert "char_length(texto) between 3 and 1000" in SQL_FB
    assert "on delete cascade" in SQL_FB and "primary key (feedback_id, autor)" in SQL_FB


@pytest.mark.spec("CUE-009", "CUE-015")
def test_las_herramientas_del_feedback_coinciden():
    js = open(os.path.join(REPO, "web", "feedback.js"), encoding="utf-8").read()
    m = re.search(r"export const HERRAMIENTAS = \{([^}]*)\}", js)
    web = set(re.findall(r"(\w+):", m.group(1)))
    # los dos check de public.feedback (el de la tabla y el del alter) tienen la misma lista
    checks = re.findall(r"check \(herramienta in \(([^)]*)\)\)", SQL_FB)
    assert len(checks) == 2, "tienen que estar los dos check (create table y alter table)"
    listas = [set(re.findall(r"'(\w+)'", c)) for c in checks]
    assert listas[0] == listas[1], "los dos check de la base difieren entre sí"
    base = listas[0]
    # los generadores publicados: cada id de web/herramientas.js
    cat = open(os.path.join(REPO, "web", "herramientas.js"), encoding="utf-8").read()
    publicadas = set(re.findall(r'^\s+id: "(\w+)", ruta: "\w+\.html"', cat, re.M))
    assert len(publicadas) >= 10, "no se leyó bien web/herramientas.js"
    assert web == base == publicadas | {"general"}, (
        "web sin base: %s; base sin web: %s; publicadas sin feedback: %s"
        % (sorted(web - base), sorted(base - web), sorted(publicadas - web - base)))