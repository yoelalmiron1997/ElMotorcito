# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""
CHAPITAS PARA COLLARES (perros y gatos) — una placa con forma, argolla y el nombre
==================================================================================
Se imprime acostada. La forma (hueso, gato, corazón, círculo, óvalo, pescado, huella,
estrella, escudo, casita, nube o cara de perro) lleva
arriba una argolla con su agujero para la argollita del collar; el nombre (y una segunda
línea opcional, por ejemplo el teléfono) va en el centro, del tamaño más grande que entra
sin pisar el borde ni las patitas. Opcional: un texto en el dorso (el teléfono), que se lee
dado vuelta y se imprime en las primeras capas: de color con AMS, si no grabado.

    Letras en "relieve" (arriba de la base) o "grabado" (hundidas en la placa).
    Colores: "uno"; "doble" (relieve en dos alturas: pausa y cambio de filamento a mano);
    "ams" (misma altura: las letras de color en las últimas capas, para AMS / multicolor).

Usa la grilla, los contornos suaves y la extrusión del motor del topper.

    construir(opts) -> {"piezas": [(nombre, V, F)], "reporte": {...}}
"""
import math

import mate_fuentes
import topper_core as tc

TAU = 2.0 * math.pi
FORMAS = [("hueso", "Hueso"), ("gato", "Gato"), ("corazon", "Corazón"), ("circulo", "Círculo"),
          ("ovalo", "Óvalo"), ("pescado", "Pescado"), ("huella", "Huella"), ("estrella", "Estrella"),
          ("escudo", "Escudo"), ("casita", "Casita"), ("nube", "Nube"), ("perro", "Cara de perro")]
TEXTOS = [("relieve", "En relieve"), ("grabado", "Grabado")]
COLORES = [("uno", "Un color"), ("doble", "Dos colores · letras más altas (pausa y cambio a mano)"),
           ("ams", "Dos colores · todo plano, misma capa (AMS / A1 mini)")]
# impresora: tamaño de la cama (para centrar el 3MF) y si tiene multicolor
IMPRESORAS = [("a1mini", "Bambu Lab A1 mini (AMS lite)", 180.0), ("bambu", "Bambu Lab A1 / P1 / X1 (AMS)", 256.0),
              ("otra", "Otra impresora", 220.0)]
CON_PATITAS = ("hueso", "ovalo")
DEFECTO = {"forma": "hueso", "nombre": "Roma", "linea2": "", "dorso": "", "fuente": "lilita_one", "ancho": 45.0,
           "grosor": 3.0, "relieve": 1.0, "texto": "relieve", "colores": "uno", "borde": 1.4,
           "patitas": True, "agujero": 4.5, "calidad": "preview", "impresora": "a1mini"}
LIMITES = {"ancho": (28.0, 70.0), "grosor": (2.0, 5.0), "relieve": (0.6, 2.0), "borde": (0.0, 3.0),
           "agujero": (3.0, 7.0), "caracteres": 14, "caracteres2": 18, "caracteres_dorso": 18}
DORSO_MM = 0.6          # mm del texto del dorso (3 capas de 0,2): de color con AMS, si no hundido
DORSO_LETRA_MIN = 3.0   # mm: el dorso se lee de cerca (un teléfono), pero más chico no se lee
MARGEN = 1.2            # mm entre las letras y el borde o las patitas
LETRA_MIN = 4.0         # mm: más chica, la letra no se lee bien impresa


def _f(v, d, lo, hi):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    return max(lo, min(hi, v))


def opciones(o):
    o = dict(DEFECTO, **(o or {}))
    if o.get("forma") not in [k for k, _ in FORMAS]:
        raise ValueError("forma desconocida: %s" % o.get("forma"))
    if o.get("texto") not in [k for k, _ in TEXTOS]:
        raise ValueError("estilo de letra desconocido: %s" % o.get("texto"))
    if o.get("colores") not in [k for k, _ in COLORES]:
        raise ValueError("colores desconocidos: %s" % o.get("colores"))
    if o["texto"] == "grabado" and o["colores"] == "doble":
        o["colores"] = "ams"                     # grabado en dos colores = relleno al ras
    if o.get("fuente") not in tc.IDS:
        raise ValueError("Tipografía desconocida: %s" % o.get("fuente"))
    o["nombre"] = " ".join(str(o.get("nombre") or "").split())
    o["linea2"] = " ".join(str(o.get("linea2") or "").split())
    if not o["nombre"]:
        raise ValueError("Escribí el nombre de tu mascota")
    if len(o["nombre"]) > LIMITES["caracteres"]:
        raise ValueError("El nombre puede tener hasta %d letras" % LIMITES["caracteres"])
    if len(o["linea2"]) > LIMITES["caracteres2"]:
        raise ValueError("La segunda línea puede tener hasta %d caracteres" % LIMITES["caracteres2"])
    o["dorso"] = " ".join(str(o.get("dorso") or "").split())
    if len(o["dorso"]) > LIMITES["caracteres_dorso"]:
        raise ValueError("El texto de atrás puede tener hasta %d caracteres" % LIMITES["caracteres_dorso"])
    for k in ("ancho", "grosor", "relieve", "borde", "agujero"):
        o[k] = _f(o.get(k), DEFECTO[k], *LIMITES[k])
    # entre lo hundido de arriba y el texto de atrás queda al menos 0,8 mm de placa entera
    piso = 0.8 + (DORSO_MM if o["dorso"] else 0.0)
    o["relieve"] = min(o["relieve"], o["grosor"] - piso) if o["colores"] == "ams" or o["texto"] == "grabado" else o["relieve"]
    o["patitas"] = bool(o.get("patitas")) and o["forma"] in CON_PATITAS
    if o.get("impresora") not in [k for k, _, _ in IMPRESORAS]:
        o["impresora"] = DEFECTO["impresora"]
    o["calidad"] = o.get("calidad") if o.get("calidad") in ("preview", "normal") else "preview"
    return o


# ===========================================================================
# FORMAS (mm, centradas, antihorario) y dónde va el texto
# ===========================================================================
def _circ(cx, cy, r, n=96):
    return [(cx + r * math.cos(TAU * k / n), cy + r * math.sin(TAU * k / n)) for k in range(n)]


def _elipse(cx, cy, a, b, n=120):
    return [(cx + a * math.cos(TAU * k / n), cy + b * math.sin(TAU * k / n)) for k in range(n)]


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def forma(tipo, W):
    """-> (polígonos que se unen, centro del texto (x, y), patitas [(x, y, tamaño)]),
    escalado para que la chapita mida justo W de ancho."""
    polys, (tx, ty), pat = _forma(tipo, W)
    xs = [p[0] for Q in polys for p in Q]
    k = W / (max(xs) - min(xs))
    mx = (max(xs) + min(xs)) / 2.0
    polys = [[((x - mx) * k, y * k) for x, y in Q] for Q in polys]
    return polys, ((tx - mx) * k, ty * k), [((x - mx) * k, y * k, d * k) for x, y, d in pat]


def _forma(tipo, W):
    if tipo == "hueso":
        H = 0.54 * W
        r = 0.26 * H                        # radio de las cuatro bolitas
        cxs, cys = W / 2 - r, H / 2 - r
        polys = [_rect(-cxs, -0.27 * H, cxs, 0.27 * H)] + [_circ(sx * cxs, sy * cys, r) for sx in (-1, 1) for sy in (-1, 1)]
        return polys, (0.0, 0.0), [(cxs + 0.05 * r, cys + 0.02 * r, 1.25 * r), (-cxs - 0.05 * r, -cys - 0.02 * r, 1.25 * r)]
    if tipo == "gato":
        R = 0.4 * W
        oreja = 0.22 * W
        polys = [_circ(0, 0, R),
                 [(-0.40 * W, 0.05 * W), (-0.08 * W, 0.30 * W), (-0.34 * W, 0.30 * W + oreja)],
                 [(0.40 * W, 0.05 * W), (0.34 * W, 0.30 * W + oreja), (0.08 * W, 0.30 * W)]]
        return polys, (0.0, -0.02 * W), []
    if tipo == "corazon":
        k = W / 32.0
        pts = []
        for i in range(160):
            t = TAU * i / 160
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((x * k, y * k))
        return [pts], (0.0, -0.06 * W), []          # el centro del corazón, lejos del ojal
    if tipo == "circulo":
        return [_circ(0, 0, W / 2, 140)], (0.0, 0.0), []
    if tipo == "ovalo":
        H = 0.6 * W
        r = H / 2
        polys = [_rect(-W / 2 + r, -r, W / 2 - r, r), _circ(-W / 2 + r, 0, r), _circ(W / 2 - r, 0, r)]
        return polys, (0.0, 0.0), [(-W / 2 + 0.62 * r, 0.0, 0.62 * r), (W / 2 - 0.62 * r, 0.0, 0.62 * r)]
    if tipo == "pescado":
        cuerpo = _elipse(-0.08 * W, 0, 0.36 * W, 0.25 * W)
        cola = [(0.12 * W, -0.09 * W), (0.5 * W, -0.26 * W), (0.42 * W, 0.0), (0.5 * W, 0.26 * W), (0.12 * W, 0.09 * W)]
        return [cuerpo, cola], (-0.1 * W, 0.0), []
    if tipo == "huella":
        # almohadilla grande (lleva el nombre) y cuatro deditos que se tocan con ella
        # los deditos se meten un poco en la almohadilla pero no se tocan entre ellos: así no
        # quedan huequitos cerrados y se sigue leyendo la huella
        pad = _elipse(0.0, -0.12 * W, 0.34 * W, 0.3 * W)
        dedos = [_circ(-0.31 * W, 0.06 * W, 0.12 * W, 60), _circ(-0.125 * W, 0.24 * W, 0.11 * W, 60),
                 _circ(0.125 * W, 0.24 * W, 0.11 * W, 60), _circ(0.31 * W, 0.06 * W, 0.12 * W, 60)]
        return [pad] + dedos, (0.0, -0.13 * W), []
    if tipo == "estrella":
        R, r = 0.5 * W, 0.29 * W                    # estrella gordita: el nombre entra en el centro
        pts = []
        for k in range(10):
            a = math.pi / 2 + math.pi * k / 5
            rr = R if k % 2 == 0 else r
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        return [pts], (0.0, -0.03 * W), []
    if tipo == "escudo":
        # arriba recto, costados rectos y abajo dos curvas (Bézier) que terminan en punta
        pts = [(-0.5 * W, 0.42 * W), (0.5 * W, 0.42 * W)]
        for i in range(0, 31):
            t = i / 30.0
            x = (1 - t) ** 2 * 0.5 + 2 * (1 - t) * t * 0.5 + t * t * 0.0
            y = (1 - t) ** 2 * 0.0 + 2 * (1 - t) * t * (-0.4) + t * t * (-0.6)
            pts.append((x * W, y * W))
        for i in range(29, -1, -1):
            t = i / 30.0
            x = (1 - t) ** 2 * 0.5 + 2 * (1 - t) * t * 0.5
            y = 2 * (1 - t) * t * (-0.4) + t * t * (-0.6)
            pts.append((-x * W, y * W))
        return [pts], (0.0, 0.0), []
    if tipo == "casita":
        cuerpo = _rect(-0.4 * W, -0.42 * W, 0.4 * W, 0.12 * W)
        techo = [(-0.5 * W, 0.08 * W), (0.5 * W, 0.08 * W), (0.0, 0.5 * W)]
        chimenea = _rect(0.2 * W, 0.2 * W, 0.31 * W, 0.42 * W)
        return [cuerpo, techo, chimenea], (0.0, -0.14 * W), []
    if tipo == "nube":
        bolas = [_circ(-0.3 * W, -0.06 * W, 0.2 * W, 80), _circ(-0.08 * W, 0.1 * W, 0.26 * W, 90),
                 _circ(0.2 * W, 0.06 * W, 0.22 * W, 80), _circ(0.3 * W, -0.1 * W, 0.18 * W, 70)]
        base = _rect(-0.3 * W, -0.26 * W, 0.3 * W, -0.06 * W)
        return bolas + [base], (0.0, -0.06 * W), []
    if tipo == "perro":
        cara = _elipse(0.0, -0.04 * W, 0.34 * W, 0.36 * W, 120)
        orejas = [_elipse(-0.36 * W, -0.04 * W, 0.14 * W, 0.27 * W, 60), _elipse(0.36 * W, -0.04 * W, 0.14 * W, 0.27 * W, 60)]
        hocico = _elipse(0.0, -0.3 * W, 0.2 * W, 0.15 * W, 60)
        return [cara, hocico] + orejas, (0.0, -0.02 * W), []
    raise ValueError("forma desconocida: %s" % tipo)


def patita(cx, cy, d):
    """Huella de pata (almohadilla + 4 deditos) de diámetro d, un poco inclinada."""
    s = d / 2.0
    polys = [_elipse(cx, cy - 0.22 * s, 0.52 * s, 0.42 * s, 60)]
    for ang, rr in ((-58, 0.2), (-22, 0.22), (22, 0.22), (58, 0.2)):
        a = math.radians(90 + ang)
        polys.append(_elipse(cx + 0.62 * s * math.cos(a), cy + 0.62 * s * math.sin(a) - 0.05 * s, rr * s, rr * 1.2 * s, 36))
    return polys


def _texto(txt, fid):
    t, err = mate_fuentes.limpiar(txt, fid)
    if err:
        raise ValueError(err)
    P = mate_fuentes.contornos(t, fid)
    pts = [p for Q in P for p in Q]
    return P, (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _colocar(P, bb, s, cx, cy):
    x0, y0, x1, y1 = bb
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    return [[((x - mx) * s + cx, (y - my) * s + cy) for x, y in Q] for Q in P]


def _con_dorso(m, extra):
    """Suma a una malla (V, F) otra (las primeras capas del dorso), si hay."""
    if not extra:
        return m
    (V, F), (V2, F2) = m, extra
    off = len(V)
    return V + V2, F + [(a + off, b + off, c + off) for a, b, c in F2]


def _suavizar(f, pasadas=2):
    """Filtro [1 2 1]/4 en x e y sobre la distancia firmada: saca la escalerita de la grilla
    y el contorno sale liso (las paredes de la chapita no quedan rayadas)."""
    ny, nx = len(f), len(f[0])
    for _ in range(pasadas):
        # [1 2 1]/4 en x y después en y, con los vecinos corridos por listas (sin índices)
        f = [[(a + 2 * b + c) * 0.25 for a, b, c in zip([r[0]] + r[:-1], r, r[1:] + [r[-1]])] for r in f]
        f = [[(a + 2 * b + c) * 0.25 for a, b, c in zip(fa, fb, fc)]
             for fa, fb, fc in zip([f[0]] + f[:-1], f, f[1:] + [f[-1]])]
    return f


# ===========================================================================
# TODO JUNTO
# ===========================================================================
def construir(opts):
    o = opciones(opts)
    W = o["ancho"]
    polys, (tcx, tcy), lugares = forma(o["forma"], W)
    pts = [p for Q in polys for p in Q]
    ext = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    res = 0.12 if o["calidad"] == "preview" else 0.07
    # argolla arriba al centro: un ojal de 2,2 mm de pared alrededor del agujero
    ra = o["agujero"] / 2.0
    re = ra + 2.2
    g0 = tc.Grilla(ext[0] - 2, ext[1] - 2, ext[2] + 2, ext[3] + 2, res)
    F0 = g0.llenar(polys)
    i0 = int((0.0 - g0.x0) / res)
    techo = max(j for j in range(g0.ny) if F0[j][i0])
    y_techo = g0.y0 + (techo + 1) * res
    ay = y_techo + re - 0.8 * re                      # el ojal se encima con la forma
    ojal = _circ(0.0, ay, re)
    agujero = _circ(0.0, ay, ra, 60)
    ext[3] = max(ext[3], ay + re)
    pad = 2.0
    g = tc.Grilla(ext[0] - pad, ext[1] - pad, ext[2] + pad, ext[3] + pad, res)
    B = g.llenar(polys + [ojal])
    Hh = g.llenar([agujero])
    for j in range(g.ny):
        Bj, Hj = B[j], Hh[j]
        for i in range(g.nx):
            if Hj[i]:
                Bj[i] = 0
    # distancia de cada celda al afuera de la placa (para el borde y para que entre el texto)
    Din = tc.edt(B, g.nx, g.ny, 0)
    # el borde en relieve sigue el contorno (no en el grabado)
    borde = o["borde"] if o["texto"] == "relieve" else 0.0
    # patitas
    PAT = []
    for x, y, d in (lugares if o["patitas"] else []):
        PAT += patita(x, y, d)
    Pm = g.llenar(PAT) if PAT else [bytearray(g.nx) for _ in range(g.ny)]
    Dp = tc.edt(Pm, g.nx, g.ny, 1) if PAT else None
    # la zona del ojal no es para letras
    zona_ojal = g.llenar([_circ(0.0, ay, re + MARGEN)])
    lim_borde = ((borde + MARGEN) / res) ** 2
    lim_pat = (MARGEN / res) ** 2

    def entra(polys_txt):
        M = g.llenar(polys_txt)
        for j in range(g.ny):
            Mj = M[j]
            if not any(Mj):
                continue
            Dj, Zj = Din[j], zona_ojal[j]
            Dpj = Dp[j] if Dp else None
            for i in range(g.nx):
                if Mj[i] and (Dj[i] < lim_borde or Zj[i] or (Dpj is not None and Dpj[i] < lim_pat)):
                    return False
        return True

    # texto: el nombre lo más grande que entre (y la segunda línea, al 55 % de alto)
    P1, bb1 = _texto(o["nombre"], o["fuente"])
    h1 = bb1[3] - bb1[1]
    P2, bb2 = (_texto(o["linea2"], o["fuente"]) if o["linea2"] else (None, None))
    k2, sep = 0.55, 0.18

    def maquetar(alto):
        s1 = alto / h1
        if P2 is None:
            return _colocar(P1, bb1, s1, tcx, tcy)
        alto2 = k2 * alto
        s2 = alto2 / (bb2[3] - bb2[1])
        total = alto + sep * alto + alto2
        y1 = tcy + total / 2 - alto / 2
        y2 = tcy - total / 2 + alto2 / 2
        return _colocar(P1, bb1, s1, tcx, y1) + _colocar(P2, bb2, s2, tcx, y2)
    lo, hi = 1.0, (ext[3] - ext[1])
    for _ in range(18):
        mid = (lo + hi) / 2
        if entra(maquetar(mid)):
            lo = mid
        else:
            hi = mid
    alto = lo
    TXT = maquetar(alto)
    T = g.llenar(TXT + PAT)
    # el dorso: el texto lo más grande que entra (sin patitas atrás), espejado para que se lea dado vuelta
    alto_d, TB = None, None
    if o["dorso"]:
        PD, bbd = _texto(o["dorso"], o["fuente"])
        hd = bbd[3] - bbd[1]
        lim_dorso = (MARGEN / res) ** 2

        def entra_dorso(pl):
            M = g.llenar(pl)
            for j in range(g.ny):
                Mj = M[j]
                if not any(Mj):
                    continue
                Dj, Zj = Din[j], zona_ojal[j]
                for i in range(g.nx):
                    if Mj[i] and (Dj[i] < lim_dorso or Zj[i]):
                        return False
            return True
        espejo = lambda pl: [[(2 * tcx - x, y) for x, y in Q[::-1]] for Q in pl]
        lo, hi = 1.0, (ext[3] - ext[1])
        for _ in range(18):
            mid = (lo + hi) / 2
            if entra_dorso(espejo(_colocar(PD, bbd, mid / hd, tcx, tcy))):
                lo = mid
            else:
                hi = mid
        alto_d = lo
        TB = g.llenar(espejo(_colocar(PD, bbd, alto_d / hd, tcx, tcy)))
        for j in range(g.ny):
            TBj, Bj = TB[j], B[j]
            for i in range(g.nx):
                if TBj[i] and not Bj[i]:
                    TBj[i] = 0
    # lo que va de color / en relieve: letras, patitas y el borde
    if borde > 0:
        lim = (borde / res) ** 2
        for j in range(g.ny):
            Tj, Dj, Bj = T[j], Din[j], B[j]
            for i in range(g.nx):
                if Bj[i] and Dj[i] <= lim:
                    Tj[i] = 1
    for j in range(g.ny):                                   # nada fuera de la placa ni en el agujero
        Tj, Bj = T[j], B[j]
        for i in range(g.nx):
            if Tj[i] and not Bj[i]:
                Tj[i] = 0
    fB = _suavizar(tc.campo(B, g, tope=8))
    fT = _suavizar(tc.campo(T, g, tope=8))
    eps = 0.03 if o["calidad"] == "normal" else 0.05
    lazos = lambda f, amin: [P for P in (tc._simplificar(Q, eps) for Q in tc.lazos(f, g)) if abs(tc._area(P)) > amin]
    lB, lT = lazos(fB, 0.08), lazos(fT, 0.04)
    h, r = o["grosor"], o["relieve"]
    piezas = []
    # con dorso, las primeras capas son la placa sin las letras de atrás (y, con AMS, las letras de color)
    z0 = 0.0
    dorso_color = bool(TB) and o["colores"] == "ams"
    base_dorso = None
    if TB:
        fTB = _suavizar(tc.campo(TB, g, tope=8))
        lD = lazos([[min(a, -b) for a, b in zip(fa, fb)] for fa, fb in zip(fB, fTB)], 0.04)
        Vd, Fd = tc.extruir(lD, 0.0, DORSO_MM)
        base_dorso = (Vd, Fd)
        lTB = lazos(fTB, 0.04)
        z0 = DORSO_MM - 0.01
    if o["texto"] == "relieve" and o["colores"] != "ams":
        Vb, Fb = _con_dorso(tc.extruir(lB, z0, h), base_dorso)
        Vt, Ft = tc.extruir(lT, h - 0.01, h + r)
        if o["colores"] == "uno":
            off = len(Vb)
            piezas = [("CHAPITA", Vb + Vt, Fb + [(a + off, b + off, c + off) for a, b, c in Ft])]
        else:
            piezas = [("CHAPITA", Vb, Fb), ("LETRAS", Vt, Ft)]
    else:
        # al ras (AMS) o grabado: la base hasta h - r y, arriba, la placa sin las letras
        zc = h - r
        fr = [[min(a, -b) for a, b in zip(fa, fb)] for fa, fb in zip(fB, fT)]
        lR = lazos(fr, 0.04)
        Vb, Fb = _con_dorso(tc.extruir(lB, z0, zc), base_dorso)
        Vr, Fr = tc.extruir(lR, zc - 0.01, h)
        off = len(Vb)
        Vb, Fb = Vb + Vr, Fb + [(a + off, b + off, c + off) for a, b, c in Fr]
        if o["colores"] == "ams":
            Vt, Ft = tc.extruir(lT, zc, h)
            if dorso_color:                                    # las letras de atrás, del mismo color
                Vt, Ft = _con_dorso((Vt, Ft), tc.extruir(lTB, 0.0, DORSO_MM))
            piezas = [("CHAPITA", Vb, Fb), ("LETRAS", Vt, Ft)]
        else:
            piezas = [("CHAPITA", Vb, Fb)]
    xs = [v[0] for _, V, _ in piezas for v in V]
    ys = [v[1] for _, V, _ in piezas for v in V]
    zs = [v[2] for _, V, _ in piezas for v in V]
    avisos = []
    if alto_d is not None and alto_d < DORSO_LETRA_MIN:
        avisos.append("El texto de atrás queda de %.1f mm: con menos caracteres o una chapita más grande se lee mejor" % alto_d)
    if alto < LETRA_MIN:
        avisos.append("La letra queda de %.1f mm: con un nombre más corto, otra tipografía o una chapita más grande se lee mejor" % alto)
    rep = {"forma": o["forma"], "nombre": o["nombre"], "linea2": o["linea2"], "fuente": o["fuente"],
           "dorso": o["dorso"] or None, "dorso_letra_mm": round(alto_d, 1) if alto_d is not None else None,
           "dorso_modo": (("color" if dorso_color else "grabado") if o["dorso"] else None),
           "texto": o["texto"], "colores": o["colores"], "patitas": o["patitas"], "borde_mm": borde,
           "letra_mm": round(alto, 1), "agujero_mm": round(o["agujero"], 1),
           "grosor_mm": h, "relieve_mm": r,
           "cambio_mm": round(h, 2) if (o["texto"] == "relieve" and o["colores"] == "doble") else None,
           "capa_color_mm": round(r, 2) if o["colores"] == "ams" else None,
           "capas_color": int(round(r / 0.2)) if o["colores"] == "ams" else None,
           "impresora": o["impresora"],
           "medidas_mm": [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1), round(max(zs) - min(zs), 2)],
           "triangulos": sum(len(F) for _, _, F in piezas), "res_mm": res, "avisos": avisos,
           "ojal": {"x": 0.0, "y": round(ay, 3), "r_agujero": ra, "r_ojal": re}}
    return {"piezas": piezas, "reporte": rep, "grilla": g, "placa": B, "letras": T, "dorso": TB}
