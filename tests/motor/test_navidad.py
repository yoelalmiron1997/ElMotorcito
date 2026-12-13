# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Bolitas de Navidad: motor (NAV-001 a NAV-006; diseño 040, PR 1).

La geometría se mide sobre las mallas que devuelve el motor, no sobre sus fórmulas."""
import io
import math
import os
import re
import sys
import time
import zipfile

import numpy as np
import pytest

import cotizador
import eden_web as ew
import mate_fuentes
import navidad_core as nc
import navidad_web as nw
import topper_core as tc

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOTIVOS = [m for m, _ in nc.MOTIVOS]
CAPA = 0.2


# ------------------------------------------------------------------ medir mallas
def mitades(**o):
    """(opciones, {parte: (V, F)} del frente, {parte: (V, F)} del dorso), en posición de impresión."""
    o = nc.opciones(o)
    f = nc.frente(o["lista"][0][1], o)
    return o, {n: (V, F) for n, V, F in f["piezas"]}, {n: (V, F) for n, V, F in nc.dorso(o)["piezas"]}


def cascaras(V, F):
    """Las piezas conexas de una malla, cada una como (V, F)."""
    padre = list(range(len(V)))

    def raiz(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a
    for a, b, c in F:
        padre[raiz(a)] = raiz(b)
        padre[raiz(b)] = raiz(c)
    grupos = {}
    for f in F:
        grupos.setdefault(raiz(f[0]), []).append(f)
    out = []
    for fs in grupos.values():
        ids = {v: k for k, v in enumerate(sorted({i for f in fs for i in f}))}
        out.append(([V[i] for i in ids], [tuple(ids[i] for i in f) for f in fs]))
    return out


def volumen(V, F):
    """Con signo: negativo si la malla está dada vuelta."""
    A = np.array(V)[np.array(F)]
    return float(np.einsum("ij,ij->i", A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() / 6.0)


def perfil(V, F):
    """Segmentos (r, z) del sólido de revolución: las aristas de la malla sobre el semiplano y = 0, x ≥ 0."""
    plano = [abs(y) < 1e-9 and x > -1e-9 for x, y, _ in V]
    ar = {tuple(sorted(e)) for a, b, c in F for e in ((a, b), (b, c), (c, a)) if plano[e[0]] and plano[e[1]]}
    return [((V[a][0], V[a][2]), (V[b][0], V[b][2])) for a, b in ar]


def muestras(segs, paso=0.1):
    out = []
    for a, b in segs:
        n = max(1, int(math.ceil(math.dist(a, b) / paso)))
        out.extend((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1))
    return np.array(out)


def distancia(P, segs):
    """De cada punto al perfil."""
    A, B = np.array([s[0] for s in segs]), np.array([s[1] for s in segs])
    D = B - A
    t = np.clip(((P[:, None] - A) * D).sum(2) / (D ** 2).sum(1), 0, 1)
    return np.linalg.norm(P[:, None] - (A + t[..., None] * D), axis=2).min(1)


def adentro(P, segs):
    """Puntos adentro del sólido: cuántas veces sale del perfil yendo hacia afuera."""
    c = np.zeros(len(P), bool)
    for (ar, az), (br, bz) in segs:
        if az != bz:
            cruza = (az > P[:, 1]) != (bz > P[:, 1])
            c ^= cruza & (P[:, 0] < ar + (P[:, 1] - az) * (br - ar) / (bz - az))
    return c


def cuerpo_y_argolla(V, F):
    """El FRENTE trae dos cáscaras: la media bolita y la argolla (la de menos volumen)."""
    c = sorted(cascaras(V, F), key=lambda m: -volumen(*m))
    assert len(c) == 2
    return c


def grilla(polys, res):
    """Relleno de los contornos en celdas. El origen va corrido una fracción: con coordenadas enteras
    una arista horizontal justo en el centro de una fila la saltea."""
    xs, ys = [x for P in polys for x, _ in P], [y for P in polys for _, y in P]
    g = tc.Grilla(min(xs) - 20.013 * res, min(ys) - 20.017 * res, max(xs) + 20 * res, max(ys) + 20 * res, res)
    return np.array([np.frombuffer(bytes(f), np.uint8) for f in g.llenar(polys)], bool)


def abertura(M, r):
    """Lo que puede pintar un pincel redondo de radio r (en celdas) sin salirse de M."""
    n = int(r)
    disco = [(i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if i * i + j * j <= r * r]
    E = np.ones_like(M)
    for i, j in disco:
        E &= np.roll(M, (i, j), (0, 1))
    A = np.zeros_like(M)
    for i, j in disco:
        A |= np.roll(E, (i, j), (0, 1))
    return A


# ------------------------------------------------------------------ NAV-001
@pytest.mark.spec("NAV-001")
@pytest.mark.parametrize("texto", ["-", "Sofía"])
@pytest.mark.parametrize("motivo", MOTIVOS)
@pytest.mark.parametrize("diametro", [50, 63, 80, 100])
def test_mallas_cerradas_y_nada_suelto(diametro, motivo, texto):
    o, f, d = mitades(nombres=texto, motivo=motivo, diametro=diametro)
    R = diametro / 2.0
    assert ("RELIEVE" in f) == (motivo != "ninguno" or texto != "-")
    assert ("RELIEVE" in d) == (motivo != "ninguno")
    for piezas, z0, dibujo in ((f, 0.0, nc.dibujo_frente(o["lista"][0][1], o)), (d, nc.medidas(o)["p"], nc.dibujo_dorso(o))):
        for nombre, (V, F) in piezas.items():
            assert ew.mesh_check(F)["closed"], nombre
            for Vc, Fc in cascaras(V, F):
                assert ew.mesh_check(Fc)["closed"] and volumen(Vc, Fc) > 0, nombre
                if nombre != "RELIEVE":
                    assert min(v[2] for v in Vc) == pytest.approx(0, abs=1e-9)
                    continue
                # la mitad de los vértices es el piso, y está entero adentro de la pared
                radios = sorted(math.dist(v, (0, 0, z0)) for v in Vc)
                assert R - nc.ESPESOR < radios[0] and radios[len(radios) // 2 - 1] < R
                assert radios[len(radios) // 2] == pytest.approx(R + o["relieve"])
        if "RELIEVE" in piezas:
            A = np.array(piezas["RELIEVE"][0])[np.array(piezas["RELIEVE"][1])][..., :2]
            u, w = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]
            techo = np.clip(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0], 0, None).sum() / 2.0
            assert techo == pytest.approx(grilla(dibujo, 0.04).sum() * 0.0016, rel=0.02)


# ------------------------------------------------------------------ NAV-002
@pytest.mark.spec("NAV-002")
@pytest.mark.parametrize("diametro", range(50, 101, 5))
def test_las_mitades_encastran(diametro):
    for holgura in (0.1, 0.2, 0.4):
        o, f, d = mitades(nombres="-", motivo="ninguno", diametro=diametro, holgura=holgura)
        A = perfil(*cuerpo_y_argolla(*f["FRENTE"])[0])
        V, F = d["DORSO"]
        # se pasa el dorso a la posición armada: los dos polos a un diámetro de distancia
        p = max(v[2] for v in V) - diametro / 2.0
        assert p == pytest.approx(5.6)                      # lo que entra la espiga: cono 2,6 + tramo 3,0
        B = [((a[0], p - a[1]), (b[0], p - b[1])) for a, b in perfil(V, F)]
        a, b = muestras(A), muestras(B)
        assert not adentro(b[b[:, 0] > 1e-6], A).any() and not adentro(a[a[:, 0] > 1e-6], B).any(), (diametro, holgura)

        def del_dorso(hacia):
            """Muestras del medio de la cara de afuera de la espiga: la cilíndrica o la cónica."""
            for s, t in B:
                if s[1] > t[1]:
                    s, t = t, s
                largo, dr = math.dist(s, t), t[0] - s[0]
                if s[0] > diametro / 2.0 - 8 and t[1] > 0 and largo > 1.5 and (
                        abs(dr) < 1e-6 and s[0] > nc.medidas(o)["ri"] + 1 if hacia == "cilindro" else abs(dr + t[1] - s[1]) < 1e-6):
                    q = muestras([(s, t)])
                    return q[int(len(q) * .4):int(len(q) * .7)]
            raise AssertionError("no está la cara %s" % hacia)
        cil, cono = distancia(del_dorso("cilindro"), A), distancia(del_dorso("cono"), A)
        assert cil == pytest.approx(holgura, abs=0.03), diametro
        assert cono == pytest.approx(0.15, abs=0.03), diametro


# ------------------------------------------------------------------ NAV-003
@pytest.mark.spec("NAV-003")
@pytest.mark.parametrize("diametro", [50, 63, 80, 100])
def test_se_imprime_sin_soportes(diametro):
    _, f, d = mitades(nombres="Sofía", diametro=diametro)
    R = diametro / 2.0
    cuerpo, argolla = cuerpo_y_argolla(*f["FRENTE"])
    assert min(v[2] for v in argolla[0]) == 0.0 == min(v[2] for v in cuerpo[0])
    for V, F in (cuerpo, argolla, d["DORSO"]):
        T = np.array(V)[np.array(F)]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n = n[:, 2] / np.linalg.norm(n, axis=1)
        aire = T[:, :, 2].max(1) > 0.01                     # lo demás apoya en la cama
        plano = aire & (n < -0.999)
        assert np.degrees(np.arcsin(-n[aire & ~plano & (n < 0)])).max(initial=0) <= 45.5
        if plano.any():                                     # un solo puente redondo
            assert np.ptp(T[plano][:, :, 2]) < 1e-9
            assert 2 * np.linalg.norm(T[plano][:, :, :2], axis=2).max() <= 10.0
    # la pared: del interior (con el cono de la boca ya pasado) a la cara de afuera
    A = perfil(*cuerpo)
    a = muestras(A)
    es_hueco = np.hypot(a[:, 0], a[:, 1]) < R - 1.0
    hueco = a[es_hueco & (a[:, 1] >= nc.CONO)]
    afuera = [s for s in A if min(math.hypot(*s[0]), math.hypot(*s[1])) > R - 0.5]
    assert len(hueco) > 50 and distancia(hueco, afuera).min() >= 1.95
    B = perfil(*d["DORSO"])
    ri = min(q[0] for s in B for q in s if abs(q[1]) < 1e-9)                    # borde de adentro de la punta
    ecuador = max(q[1] for s in B for q in s) - R
    dentro = [s for s in B if max(s[0][0], s[1][0]) <= ri + 1e-6
              and math.hypot((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2 - ecuador) < R - 1.0]
    punta = [s for s in B if max(s[0][1], s[1][1]) < nc.CHAFLAN + 0.01]
    piel = [s for s in B if s not in dentro and s not in punta]
    hueco = muestras(dentro)
    assert len(hueco) > 50 and distancia(hueco[hueco[:, 1] > 1.0], piel).min() >= 1.95


# ------------------------------------------------------------------ NAV-004
@pytest.mark.spec("NAV-004")
@pytest.mark.parametrize("diametro", [50, 63, 80, 100])
def test_argolla_unida_al_frente(diametro):
    _, f, _ = mitades(nombres="Sofía", diametro=diametro)
    R = diametro / 2.0
    (Vc, _), (V, F) = cuerpo_y_argolla(*f["FRENTE"])
    # el agujero: el lazo de vértices alrededor de su centro
    yc = max(v[1] for v in V) - nc.ARG_ANILLO - nc.ARG_RADIO
    agujero = [v for v in V if math.hypot(v[0], v[1] - yc) < nc.ARG_RADIO + 0.5]
    assert len(agujero) == 64
    for eje in (0, 1):
        assert max(v[eje] for v in agujero) - min(v[eje] for v in agujero) == pytest.approx(5.0, abs=0.05)
    # corte del anillo por el centro del agujero, del lado derecho
    xs, zs = [], []
    for t in F:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            A, B = V[a], V[b]
            if (A[1] > yc + 1e-7) != (B[1] > yc + 1e-7):
                k = (yc + 1e-7 - A[1]) / (B[1] - A[1])
                if A[0] + (B[0] - A[0]) * k > 0:
                    xs.append(A[0] + (B[0] - A[0]) * k)
                    zs.append(A[2] + (B[2] - A[2]) * k)
    assert (max(xs) - min(xs)) * (max(zs) - min(zs)) >= 7.5
    # el cuello entra en el canto, sin asomar adentro
    radios = [math.hypot(v[0], v[1]) for v in V]
    metidos = [v for v, r in zip(V, radios) if r <= R - 0.8 + 1e-6]
    assert min(radios) >= R - 1.2
    assert len(metidos) >= 20 and max(v[0] for v in metidos) - min(v[0] for v in metidos) >= 10.0
    # y adentro del canto hay material en toda la altura de la argolla
    P = perfil(*cuerpo_y_argolla(*f["FRENTE"])[0])
    assert adentro(np.array([[R - 0.9, z] for z in (0.05, 1.5, 2.95)]), P).all()


# ------------------------------------------------------------------ NAV-005
@pytest.mark.spec("NAV-005")
@pytest.mark.parametrize("fuente", nc.IDS)
def test_las_tipografias_con_acentos(fuente):
    for texto in ("ÁÉÍÓ ÚÜÑ", "áéíóúüñ", "abcdefg hijklm", "nopqrst uvwxyz", "01234 56789"):
        for con in ("ninguno", "copo"):
            o, f, d = mitades(nombres=[texto], fuente=fuente, motivo=con, diametro=100)
            V, F = f["RELIEVE"]
            assert ew.mesh_check(F)["closed"] and volumen(V, F) > 0
            assert nc.frente(texto, o)["letra_mm"] >= 6.0
            for V in (V, d["RELIEVE"][0] if con == "copo" else []):
                assert all(math.hypot(x, y) <= 0.78 * 50 + 1e-6 for x, y, _ in V)


@pytest.mark.spec("NAV-005")
def test_si_no_entra_legible_dice_cual_y_que_hacer():
    largo = "María Ángeles Muñoz"
    s = nw.build({"nombres": "Sofía\n" + largo, "diametro": 50})["summary"]       # aunque no sea la que se ve
    assert not s["valid"]
    assert re.fullmatch(r"«María Ángeles Muñoz» no entra legible en 50 mm con el copo: "
                        r"sacá el motivo, acortalo o usá una de \d+ mm o más\.", s["errors"][0])
    sirve = int(re.search(r"una de (\d+) mm", s["errors"][0]).group(1))
    a = nw.build({"nombres": largo, "diametro": sirve})["summary"]
    assert a["valid"] and 6.0 <= a["actual"]["letra_mm"] < 6.2 and a["actual"]["renglones"] == 3
    assert not nw.build({"nombres": largo, "diametro": sirve - 1})["summary"]["valid"]
    assert nw.build({"nombres": largo, "diametro": 50, "motivo": "ninguno"})["summary"]["valid"]
    # ni la más grande alcanza: no se promete una medida que no sirve
    e = nw.build({"nombres": "MMMMMMMMMMMMMMMMMMMMMMMM", "diametro": 100})["summary"]["errors"][0]
    assert "no entra legible en 100 mm" in e and "acortalo" in e and "usá una" not in e and "sacá" not in e


@pytest.mark.spec("NAV-005")
@pytest.mark.parametrize("fuente", nc.IDS)
def test_trazo_imprimible_con_letra_de_6_mm(fuente):
    k = 6.0 / mate_fuentes.cargar(fuente)["cap"]
    res = 0.05
    total = queda = 0
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZÑÁÉÍÓÚÜabcdefghijklmnopqrstuvwxyzñáéíóúü0123456789":
        M = grilla([[(x * k, y * k) for x, y in P] for P in mate_fuentes.contornos(ch, fuente)], res)
        total += M.sum()
        queda += (abertura(M, 0.4 / res) & M).sum()
    assert queda / total >= 0.95


@pytest.mark.spec("NAV-005")
@pytest.mark.parametrize("motivo", ["copo", "rayas"])
@pytest.mark.parametrize("con_texto", [True, False])
def test_motivos_sin_trazos_finos(motivo, con_texto):
    M = grilla(nc.motivo(motivo, 25.0, con_texto), 0.03)
    assert (abertura(M, 19.5) & M).sum() / M.sum() >= 0.90               # pincel de 1,17 mm: solo pierde las esquinas


# ------------------------------------------------------------------ NAV-006
TANDA = {"nombres": "Lucas x2\nSofía", "diametro": 50}


@pytest.mark.spec("NAV-006")
def test_resumen_de_la_bolita():
    t = time.time()
    r = nw.build({"nombres": "Emma", "diametro": 100, "motivo": "rayas"})
    assert time.time() - t < 2.0
    r = nw.build(dict(TANDA, ver=1))
    s = r["summary"]
    assert s["valid"] and s["sku"] == "Bolitas-2-nombres-x3" and (s["total"], s["mitades"], s["distintos"]) == (3, 6, 2)
    assert s["actual"]["nombre"] == "Sofía" and s["actual"]["cantidad"] == 1 and s["actual"]["renglones"] == 1
    ancho, alto, fondo = s["actual"]["medidas_mm"]
    assert (ancho, alto) == (50.0, 59.2) and 51 <= fondo <= 51.6
    assert s["notas"] == ["El encastre se probó en una impresión con holgura de 0,20 mm. Cada impresora es distinta: hacé una antes de toda la tanda."]
    assert s["motivo"] == "copo" and s["diametro_mm"] == 50 and s["relieve_mm"] == 0.8 and s["holgura_mm"] == 0.2
    assert nw.build({"nombres": "Lucas x2"})["summary"]["sku"] == "Bolita-Lucas-x2"
    # armada y colgada: apoya en 0, la argolla arriba y el frente hacia -y
    P = {p["name"]: np.frombuffer(p["positions"], np.float32).reshape(-1, 3) for p in r["parts"]}
    assert list(P) == ["FRENTE", "DORSO", "RELIEVE"]
    assert P["FRENTE"][:, 2].min() == pytest.approx(0, abs=1e-4) and P["FRENTE"][:, 2].max() == pytest.approx(59.2, abs=1e-3)
    assert P["FRENTE"][:, 1].min() == pytest.approx(-25, abs=1e-3) and P["FRENTE"][:, 1].max() < 1e-4
    assert P["DORSO"][:, 1].max() == pytest.approx(25, abs=1e-3) and P["DORSO"][:, 1].min() == pytest.approx(-5.6, abs=1e-3)
    # la S de «Sofía» queda a la izquierda de quien mira el frente: ninguna pieza quedó espejada
    for p in r["parts"]:
        V = np.frombuffer(p["positions"], np.float32).reshape(-1, 3).astype(float)
        assert volumen(V, np.frombuffer(p["indices"], np.uint32).reshape(-1, 3)) > 0
    uno = nw.build(dict(TANDA, colores="uno"))
    assert [p["name"] for p in uno["parts"]] == ["FRENTE", "DORSO"] and uno["summary"]["capas_color"] is None


@pytest.mark.spec("NAV-006")
def test_capas_con_cambio_de_color():
    """Contra las mallas: las capas de 0,2 mm que toca el relieve de un frente y el dorso."""
    for motivo in MOTIVOS:
        o, f, d = mitades(nombres="Sofía", motivo=motivo, diametro=50)
        capas = set()
        for piezas in (f, d):
            for V, _ in cascaras(*piezas["RELIEVE"]) if "RELIEVE" in piezas else []:
                z = [v[2] for v in V]
                capas.update(range(int(min(z) / CAPA), int(math.ceil(max(z) / CAPA))))
        n = nw.build({"nombres": "Sofía", "motivo": motivo, "diametro": 50})["summary"]["capas_color"]
        assert isinstance(n, int) and abs(n - len(capas)) <= 1, motivo
    assert nw.build({"nombres": "-", "motivo": "ninguno"})["summary"]["capas_color"] == 0


@pytest.mark.spec("NAV-006")
@pytest.mark.parametrize("impresora,cama", [("a1mini", 180.0), ("bambu", 256.0), ("otra", 220.0)])
def test_acomodo_en_la_cama(impresora, cama):
    s = nw.build(dict(TANDA, impresora=impresora))["summary"]
    assert s["cama_mm"] == cama
    todas = [e for p in s["placas"] for e in p]
    assert [e["pieza"] for e in todas].count("frente") == 3 == [e["pieza"] for e in todas].count("dorso")
    assert {e["k"] for e in todas if e["pieza"] == "dorso"} == {2}
    assert [(d["nombre"], d["cantidad"], sum(d["placas"])) for d in s["por_nombre"]] == [("Lucas", 2, 2), ("Sofía", 1, 1)]
    for n, placa in enumerate(s["placas"]):
        cajas = [(e["x"] - e["w"] / 2, e["y"] - e["h"] / 2, e["x"] + e["w"] / 2, e["y"] + e["h"] / 2) for e in placa]
        for i, A in enumerate(cajas):
            assert min(A) >= 5.99 and max(A) <= cama - 5.99
            for B in cajas[:i]:
                assert max(B[0] - A[2], A[0] - B[2], B[1] - A[3], A[1] - B[3]) >= 3.98
        # la placa que se ve es la que baja, y cada pieza ocupa el lugar que dice el plan
        p = nw.build_placa(dict(TANDA, impresora=impresora, placa=n))
        assert p["summary"]["valid"] and p["summary"]["total"] == len(placa)
        assert [(e["k"], e["x"], e["y"]) for e in p["summary"]["instancias"]] == [(e["k"], e["x"], e["y"]) for e in placa]
        for parte in p["parts"]:
            e = next(e for e in placa if e["k"] == parte["k"])
            V = np.frombuffer(parte["positions"], np.float32).reshape(-1, 3)
            if parte["name"] != "RELIEVE":
                # el dorso termina un pelo antes del ecuador (la canaleta de la unión): mide 0,1 menos
                aire = 0.1 if parte["name"] == "DORSO" else 0.001
                assert 0 <= e["w"] - np.ptp(V[:, 0]) + 1e-4 <= aire and 0 <= e["h"] - np.ptp(V[:, 1]) + 1e-4 <= aire
                assert V[:, 2].min() == 0 and abs(V[:, 1].max() + V[:, 1].min()) < 1e-3
            assert np.abs(V[:, 0]).max() <= e["w"] / 2 + 1e-3 and np.abs(V[:, 1]).max() <= e["h"] / 2 + 1e-3


def _objetos(datos):
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        return z.read("3D/3dmodel.model").decode(), z.read("Metadata/model_settings.config").decode()


@pytest.mark.spec("NAV-006")
def test_3mf_un_objeto_por_mitad_y_el_relieve_en_el_filamento_2():
    nombre, datos = nw.export_3mf(dict(TANDA, impresora="bambu"))
    assert nombre == "Bolitas-2-nombres-x3.3mf"
    modelo, cfg = _objetos(datos)
    assert modelo.count("<item ") == 6 and cfg.count("<object ") == 6
    partes = re.findall(r'<part id="\d+" subtype="normal_part"><metadata key="name" value="(\w+)"/>.*?key="extruder" value="(\d)"', cfg)
    assert sorted(partes) == [("DORSO", "1")] * 3 + [("FRENTE", "1")] * 3 + [("RELIEVE", "2")] * 6
    assert '<metadata name="Designer">El Motorcito</metadata>' in modelo
    _, cfg = _objetos(nw.export_3mf(dict(TANDA, impresora="bambu", colores="uno"))[1])
    assert "RELIEVE" not in cfg and 'value="2"' not in cfg


@pytest.mark.spec("NAV-006")
def test_bolitas_grandes_van_en_varias_placas():
    o = {"nombres": "Lucas", "diametro": 100, "impresora": "a1mini"}
    s = nw.build(o)["summary"]
    assert len(s["placas"]) == 2 and "2 placas" in s["warnings"][0]
    nombre, datos = nw.export_3mf(o)
    assert nombre == "Bolita-Lucas_2-placas.zip"
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        assert z.namelist() == ["Bolita-Lucas_placa-%d-de-2.3mf" % n for n in (1, 2)]
        assert [_objetos(z.read(n))[0].count("<item ") for n in z.namelist()] == [1, 1]


def _stls(**o):
    nombre, datos = nw.export_stl(o)
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        return nombre, z.namelist()


@pytest.mark.spec("NAV-006")
def test_stl_con_la_cantidad_en_el_nombre():
    nombre, hay = _stls(**TANDA)
    assert nombre == "Bolitas-2-nombres-x3_stl.zip"
    assert sorted(hay) == sorted(["Bolita-Lucas_x2.stl", "Bolita-Lucas_relieve_x2.stl", "Bolita-Sofia.stl",
                                  "Bolita-Sofia_relieve.stl", "Bolita-dorso_x3.stl", "Bolita-dorso_relieve_x3.stl"])
    assert sorted(_stls(nombres="Ana", colores="uno")[1]) == ["Bolita-Ana.stl", "Bolita-dorso.stl"]
    # nombres que quedan iguales sin acentos, o que se llaman como la otra mitad, no se pisan
    hay = _stls(nombres="Sofía\nSofia\nDorso", colores="uno")[1]
    assert len({n.lower() for n in hay}) == 4 and "Bolita-dorso_x3.stl" in hay


@pytest.mark.spec("NAV-006")
def test_un_guion_es_una_bolita_sin_texto():
    o = nc.opciones({"nombres": "- x3\nLisa"})
    assert o["lista"] == [("Lisa", "", 3), ("Lisa", "Lisa", 1)]          # no se mezcla con quien se llama Lisa
    s = nw.build({"nombres": "- x3"})["summary"]
    assert s["sku"] == "Bolita-Lisa-x3" and s["actual"]["nombre"] == s["por_nombre"][0]["nombre"] == "Lisa"
    assert s["actual"]["letra_mm"] is None and s["actual"]["renglones"] == 0
    # con `nombres` la página vuelve a escribir la lista: tiene que dar lo mismo
    assert nc.opciones({"nombres": "%(nombre)s x%(cantidad)d" % s["nombres"][0]})["lista"] == [("Lisa", "", 3)]


@pytest.mark.spec("NAV-006")
@pytest.mark.parametrize("nombres,msg", [
    (" ", "al menos un nombre"), ("Ana ☃", "no trae: ☃"), ("A" * 25, "hasta 24 caracteres"), ("Ana x0", "entre 1 y 99"),
    ("Ana x100", "entre 1 y 99"), ("Ana x31\nBeto x30", "Hasta 60 bolitas"),
    ("\n".join("N%d" % n for n in range(31)), "Hasta 30 nombres")])
def test_rechazos_en_espanol(nombres, msg):
    for hacer in (nw.build, nw.build_placa):
        s = hacer({"nombres": nombres})["summary"]
        assert not s["valid"] and msg in s["errors"][0]
    for bajar in (nw.export_3mf, nw.export_stl, nw.cotizar):
        with pytest.raises(ValueError):
            bajar({"nombres": nombres})


@pytest.mark.spec("NAV-006")
def test_opciones_fuera_de_rango_y_limites_publicados():
    o = nc.opciones({"diametro": 500, "relieve": "x", "holgura": 0, "motivo": "reno", "fuente": "../x", "colores": "ams"})
    assert (o["diametro"], o["relieve"], o["holgura"], o["motivo"], o["fuente"], o["colores"]) == (
        100, 0.8, 0.1, "copo", "lilita_one", "dos")
    assert sum(c for _, _, c in nc.opciones({"nombres": "Ana x60"})["lista"]) == 60
    i = nw.info()
    assert [m["id"] for m in i["motivos"]] == ["ninguno", "copo", "estrella", "rayas"] and len(i["fuentes"]) == 9
    assert i["limites"]["diametro"] == [50, 100] and i["limites"]["bolitas"] == 60
    assert i["defecto"]["nombres"] == "Lucas x2\nSofía" and i["defecto"]["diametro"] == 70


@pytest.mark.spec("NAV-006")
def test_cotizador_cuenta_las_mitades():
    c = nw.cotizar(TANDA)
    assert {p["nombre"]: (p["cantidad"], p["color"]) for p in c["piezas"]} == {
        "Bolita Lucas · frente": (2, 1), "Bolita Lucas · frente · relieve": (2, 2), "Bolita Sofía · frente": (1, 1),
        "Bolita Sofía · frente · relieve": (1, 2), "Bolita · dorso": (3, 1), "Bolita · dorso · relieve": (3, 2)}
    assert c["colores"] == 2 and all(p["volumen_mm3"] > 0 for p in c["piezas"])
    V, F = mitades(**TANDA)[2]["DORSO"]
    assert next(p for p in c["piezas"] if p["nombre"] == "Bolita · dorso")["volumen_mm3"] == round(cotizador.medir(V, F)[0], 1)


@pytest.mark.spec("NAV-006")
def test_el_servidor_y_la_web_traen_el_motor():
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from server import api
    from tools import build_site
    assert api.generar("navidad", "3mf", {"nombres": "Ana"}, None, {})[0] == "Bolita-Ana.3mf"
    assert api.generar("navidad", "stl", {"nombres": "Ana"}, None, {})[0] == "Bolita-Ana_stl.zip"
    assert {"navidad_core.py", "navidad_web.py"} <= set(build_site.WEB_MODULES)
