# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""
BOLITAS DE NAVIDAD — Motor (Python puro: corre igual en el navegador con Pyodide)
=================================================================================
Una bolita hueca partida en dos mitades que encastran a presión: el FRENTE, con el nombre,
el motivo y la argolla, y el DORSO, con el motivo grande. Cada mitad se imprime con la boca
en la cama y el polo arriba, sin soportes: la cavidad es un cono a 45°, no una cúpula.

El texto y los motivos se proyectan derecho desde adelante: cada punto (x, y) del contorno
sube hasta la esfera. El piso queda metido en la pared y el techo sobresale el relieve.

    opciones(o)        -> opciones validadas (o["lista"] = [(nombre, texto, cantidad)])
    frente(texto, o)   -> {"piezas": [(nombre, V, F)], "letra_mm", "renglones"}
    dorso(o)           -> {"piezas": [(nombre, V, F)]}
    armada(f, d, o)    -> las mismas piezas, encastradas y colgadas (z hacia arriba)
    plan_rapido(o)     -> placas con el lugar de cada mitad
"""
import math
from itertools import combinations

import llavero_core as lc
import mate_fuentes
import medalla_core as mc
import topper_core as tc
from eden_floor import earcut

VERSION = "1.0.0"

FUENTES = mc.FUENTES
IDS = mc.IDS
MOTIVOS = [("ninguno", "Sin motivo"), ("copo", "Copo de nieve"), ("estrella", "Estrella"), ("rayas", "Rayas")]
COLORES = [("uno", "Un color, con relieve"), ("dos", "Dos colores: el relieve de otro color")]
IMPRESORAS = lc.IMPRESORAS
DEFECTO = {"nombres": "Lucas x2\nSofía", "motivo": "copo", "fuente": "lilita_one", "diametro": 70.0, "relieve": 0.8,
           "holgura": 0.2, "separacion": 4.0, "colores": "dos", "impresora": "a1mini"}
LIMITES = {"diametro": (50.0, 100.0), "relieve": (0.4, 1.2), "holgura": (0.1, 0.4), "separacion": (2.0, 10.0),
           "nombres": 30, "caracteres": 24, "cantidad": 99, "bolitas": 60}
LISA = "Lisa"                   # cómo se llama la bolita sin texto (en la lista, un guion)
GUIONES = ("-", "–", "—")

# medidas en mm (diseño 040, 2.1)
ESPESOR = 2.0                   # pared mínima entre la cavidad y la esfera
APOYO = 1.2                     # ancho del canto del frente que toca la cama
CONO = 2.6                      # alto y ancho del cono a 45° de la boca
TRAMO = 3.0                     # parte cilíndrica que hace presión
FONDO = 0.4                     # aire entre la punta de la espiga y el fondo
H_CONO = 0.15                   # aire entre los conos, medido perpendicular
ESPIGA = 2.4                    # pared de la espiga
CHAFLAN = 0.5                   # en la punta de la espiga, contra la pata de elefante
EMBUTIDO = 0.6                  # lo que el relieve entra en la pared
CUERDA = 0.01                   # error máximo de las facetas de la esfera
ARG_ALTO, ARG_RADIO, ARG_ANILLO, ARG_CUELLO = 3.0, 2.5, 2.6, 11.0
ARG_AIRE = 1.6                  # del borde de la bolita al agujero
ARG_ENTRA = 0.9                 # lo que el cuello entra en el canto
LETRA_MIN = 6.0                 # alto de mayúscula mínimo que se lee e imprime bien
TRAZO_MIN = 1.2
R_RELIEVE = 0.78                # el relieve no pasa de acá (en radios)
CAPA = 0.2


# ------------------------------------------------------------------ opciones
def opciones(o):
    o = dict(DEFECTO, **(o or {}))
    for k, validos in (("fuente", IDS), ("motivo", [m for m, _ in MOTIVOS]), ("colores", [c for c, _ in COLORES]),
                       ("impresora", [i for i, _, _ in IMPRESORAS])):
        if o.get(k) not in validos:
            o[k] = DEFECTO[k]
    for k in ("diametro", "relieve", "holgura", "separacion"):
        o[k] = mc._f(o.get(k), DEFECTO[k], *LIMITES[k])
    glifos = mate_fuentes.cargar(o["fuente"])["glifos"]
    textos, cuantas = [], {}
    for n, c in lc.leer_nombres(o.get("nombres")):
        t = "" if n in GUIONES else n
        if len(t) > LIMITES["caracteres"]:
            raise ValueError("«%s» es muy largo: hasta %d caracteres por bolita." % (t, LIMITES["caracteres"]))
        malos = sorted({ch for ch in t if ch != " " and ch not in glifos})
        if malos:
            raise ValueError("«%s» tiene caracteres que la tipografía no trae: %s" % (t, " ".join(malos)))
        if t not in cuantas:                     # el mismo nombre dos veces: se suman
            textos.append(t)
        cuantas[t] = cuantas.get(t, 0) + c
        if not (1 <= c and cuantas[t] <= LIMITES["cantidad"]):
            raise ValueError("«%s»: la cantidad va entre 1 y %d." % (t or LISA, LIMITES["cantidad"]))
    if not textos:
        raise ValueError("Escribí al menos un nombre (p. ej. Lucas x2), o un guion para una bolita sin texto.")
    if len(textos) > LIMITES["nombres"]:
        raise ValueError("Hasta %d nombres distintos por tanda." % LIMITES["nombres"])
    total = sum(cuantas.values())
    if total > LIMITES["bolitas"]:
        raise ValueError("Hasta %d bolitas por tanda: la lista tiene %d." % (LIMITES["bolitas"], total))
    for t in textos:
        if t:
            _legible(t, o)
    o["lista"] = [(t or LISA, t, cuantas[t]) for t in textos]
    return o


def _letra(texto, o, motivo):
    """Alto de mayúscula (mm) con el que entra el texto."""
    return _maqueta(texto, o["fuente"], motivo != "ninguno")[0] * o["diametro"] / 2.0 * mate_fuentes.cargar(o["fuente"])["cap"]


def _legible(texto, o):
    """Si la letra queda de menos de 6 mm, avisa cuál es y qué hacer. La letra crece en
    proporción al diámetro: de ahí sale la medida que sí sirve."""
    letra = _letra(texto, o, o["motivo"])
    if letra >= LETRA_MIN - 1e-6:
        return
    con = {"copo": " con el copo", "estrella": " con la estrella", "rayas": " con las rayas"}.get(o["motivo"], "")
    salidas = ["acortalo"]
    if con and _letra(texto, o, "ninguno") >= LETRA_MIN:
        salidas.insert(0, "sacá el motivo")
    sirve = int(math.ceil(o["diametro"] * LETRA_MIN / letra - 1e-6))
    if sirve <= LIMITES["diametro"][1]:
        salidas.append("usá una de %d mm o más" % sirve)
    que = ", ".join(salidas[:-1]) + " o " + salidas[-1] if len(salidas) > 1 else salidas[0]
    raise ValueError("«%s» no entra legible en %s mm%s: %s." % (texto, ("%g" % o["diametro"]).replace(".", ","), con, que))


# ------------------------------------------------------------------ cuerpo (sólidos de revolución)
def medidas(o):
    """Radios y alturas de los dos perfiles (diseño 040, 2.1)."""
    R = o["diametro"] / 2.0
    rs = R - APOYO - CONO                                   # radio del encaje del frente
    zs = CONO + TRAMO + FONDO                               # su fondo
    c, e = zs + rs, R - ESPESOR
    rb = (c - math.sqrt(2 * e * e - c * c)) / 2.0           # el cono r + z = c corta la esfera de radio e
    rp = rs - o["holgura"]                                  # radio de la espiga del dorso
    return {"R": R, "rs": rs, "zs": zs, "rb": rb, "zt": c - rb, "rp": rp, "ri": rp - ESPIGA, "p": CONO + TRAMO,
            "y_top": R + ARG_AIRE + 2 * ARG_RADIO + ARG_ANILLO, "ancho": o["diametro"],
            "alto": o["diametro"] + ARG_AIRE + 2 * ARG_RADIO + ARG_ANILLO}


def _paso(R):
    """Largo de la cuerda que se separa CUERDA de la circunferencia."""
    return math.sqrt(8 * R * CUERDA)


def _arco(R, a1, zc):
    """Meridiano (r, z) de la esfera centrada en zc, desde el polo hasta el ángulo a1."""
    n = int(math.ceil(a1 * R / _paso(R)))
    return [(R * math.sin(a1 * k / n), zc + R * math.cos(a1 * k / n)) for k in range(n + 1)]


def torno(perfil, n):
    """Gira el perfil (r, z) alrededor del eje. Va de eje a eje, primero por afuera."""
    V, F, antes = [], [], None
    for r, z in perfil:
        if r < 1e-9:
            fila = [len(V)]
            V.append((0.0, 0.0, z))
        else:
            fila = list(range(len(V), len(V) + n))
            V.extend((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n))
        if antes:
            for k in range(n):
                q = (k + 1) % n
                if len(fila) > 1:
                    F.append((antes[k % len(antes)], fila[k], fila[q]))
                if len(antes) > 1:
                    F.append((antes[k], fila[q % len(fila)], antes[q]))
        antes = fila
    return V, F


def _vueltas(R):
    return int(math.ceil(2 * math.pi * R / _paso(R) / 4.0)) * 4


def _cuerpo_frente(m):
    R = m["R"]
    perfil = _arco(R, math.pi / 2, 0.0)[:-1] + [(R, 0.0), (R - APOYO, 0.0), (m["rs"], CONO), (m["rs"], m["zs"]),
                                                (m["rb"], m["zt"]), (0.0, m["zt"])]
    return torno(perfil, _vueltas(R))


def _cuerpo_dorso(m):
    """En su posición de impresión: z = p + lo que se aleja del plano de unión."""
    R, p, rp, ri = m["R"], m["p"], m["rp"], m["ri"]
    k = R - APOYO - H_CONO * math.sqrt(2)                   # el cuello, armado, es el cono r + z = k
    baja = (math.sqrt(2 * R * R - k * k) - k) / 2.0         # dónde corta la esfera, medido desde el ecuador
    techo = p + R - ESPESOR
    perfil = _arco(R, math.acos(baja / R), p)
    perfil += [(rp, p - (k - rp)), (rp, CHAFLAN), (rp - CHAFLAN, 0.0), (ri, 0.0), (ri, techo - ri), (0.0, techo)]
    return torno(perfil, _vueltas(R))


def _argolla(m):
    """Anillo plano apoyado en la cama, con un cuello metido en el canto del frente."""
    R, yc, ro = m["R"], m["R"] + ARG_AIRE + ARG_RADIO, ARG_RADIO + ARG_ANILLO
    r0 = R - ARG_ENTRA
    a = math.asin(ARG_CUELLO / 2.0 / r0)
    P = [(r0 * math.sin(a * k / 6.0), r0 * math.cos(a * k / 6.0)) for k in range(-6, 7)]       # izquierda → derecha
    for k in range(33):                                     # el anillo, de la derecha a la izquierda por arriba
        g = math.pi * (-0.12 + 1.24 * k / 32.0)
        P.append((ro * math.cos(g), yc + ro * math.sin(g)))
    H = [(ARG_RADIO * math.cos(-math.pi * k / 16.0), yc + ARG_RADIO * math.sin(-math.pi * k / 16.0)) for k in range(32)]
    return tc.extruir([P, H], 0.0, ARG_ALTO)


# ------------------------------------------------------------------ dibujos planos (texto y motivos)
_MAQUETAS = {}


def _maqueta(texto, fid, con_motivo):
    """(escala para una bolita de radio 1, contornos centrados en unidades de la tipografía,
    renglones). Prueba los cortes por espacios en 1, 2 o 3 renglones: gana la letra más grande."""
    clave = (texto, fid, con_motivo)
    if clave in _MAQUETAS:
        return _MAQUETAS[clave]
    cap = float(mate_fuentes.cargar(fid)["cap"])
    alto_max = 0.36 if con_motivo else 0.70
    palabras, hechos, mejor = texto.split(), {}, None

    def renglon(i, j):
        if (i, j) not in hechos:
            polys = mate_fuentes.contornos(" ".join(palabras[i:j]), fid)
            xs, ys = [x for P in polys for x, _ in P], [y for P in polys for _, y in P]
            hechos[(i, j)] = (polys, (min(xs) + max(xs)) / 2.0, min(ys), max(ys))
        return hechos[(i, j)]
    for cortes in range(min(3, len(palabras))):
        for c in combinations(range(1, len(palabras)), cortes):
            limites = (0,) + c + (len(palabras),)
            polys, y = [], 0.0
            for i, j in zip(limites, limites[1:]):
                P, cx, abajo, arriba = renglon(i, j)
                polys.extend([(a - cx, b - arriba + y) for a, b in Q] for Q in P)
                y -= arriba - abajo + 0.16 * cap
            medio = (y + 0.16 * cap) / 2.0
            polys = [[(a, b - medio) for a, b in Q] for Q in polys]
            lejos = max(math.hypot(a, b) for Q in polys for a, b in Q)
            escala = min(R_RELIEVE / lejos, alto_max / -medio, 0.62 / cap)
            if mejor is None or escala > mejor[0] * 1.02:   # otro renglón, solo si la letra crece de verdad
                mejor = (escala, polys, cortes + 1)
    if len(_MAQUETAS) > 200:
        _MAQUETAS.clear()
    _MAQUETAS[clave] = mejor
    return mejor


def contornos_texto(texto, fid, R, con_motivo):
    """Contornos (mm) del texto, orientados: afuera antihorario, agujeros horario. Las tipografías
    vienen al revés, y sin orientarlas las letras desaparecen con la malla cerrada igual."""
    escala, polys, _ = _maqueta(texto, fid, con_motivo)
    return mc._orientar([[(a * escala * R, b * escala * R) for a, b in P] for P in polys])


def _antihorario(P):
    return P if tc._area(P) > 0 else P[::-1]


def _copo(cx, cy, r, w):
    """Seis brazos con una V cada uno (dos si hay lugar), de trazo w. Es un solo contorno: si fueran
    barras sueltas se pisarían entre ellas."""
    ramas = [(0.62, 0.34)] if r < 9 else [(0.48, 0.28), (0.74, 0.24)]
    s, hw = math.sqrt(3) / 2.0, w / 2.0
    derecha = [(hw, hw * math.sqrt(3))]                     # medio brazo que apunta a +y, del nudo a la punta
    for y0, largo in ramas:                                 # cada rama sale a 60° del brazo, hacia afuera
        y, L = y0 * r, largo * r
        sale = y + hw / s / 2.0
        derecha += [(hw, sale - hw / s), (s * L + hw / 2.0, y + L / 2.0 - hw * s),
                    (s * L - hw / 2.0, y + L / 2.0 + hw * s), (hw, sale + hw / s)]
    derecha.append((hw, r))
    brazo = derecha[1:] + [(-x, y) for x, y in derecha[::-1]]         # el nudo lo comparte con el brazo vecino
    out = []
    for k in range(6):
        c, t = math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)
        out.extend((cx + x * c - y * t, cy + x * t + y * c) for x, y in brazo)
    return _antihorario(out)


def _raya(y, alto, r):
    """Franja horizontal que termina contra el círculo de radio r."""
    a0, a1 = math.asin((y - alto / 2.0) / r), math.asin((y + alto / 2.0) / r)
    lado = [(r * math.cos(a0 + (a1 - a0) * k / 6.0), r * math.sin(a0 + (a1 - a0) * k / 6.0)) for k in range(7)]
    return _antihorario(lado + [(-x, b) for x, b in lado[::-1]])


def motivo(tipo, R, con_texto):
    """Contornos del motivo: dos chicos (arriba y abajo del texto) o uno grande."""
    if tipo == "copo":
        if con_texto:
            return [_copo(0.0, s * 0.58 * R, 0.17 * R, max(TRAZO_MIN, 0.045 * R)) for s in (1, -1)]
        return [_copo(0.0, 0.0, 0.66 * R, max(TRAZO_MIN, 0.07 * R))]
    if tipo == "estrella":
        if con_texto:
            return [_antihorario(tc.estrella(0.0, s * 0.58 * R, 0.17 * R, 5, 0.5)) for s in (1, -1)]
        return [_antihorario(tc.estrella(0.0, -0.03 * R, 0.62 * R, 5, 0.5))]
    if tipo == "rayas":
        ys = (0.50, 0.66, -0.50, -0.66) if con_texto else (0.0, 0.28, -0.28, 0.56, -0.56)
        return [_raya(y * R, max(TRAZO_MIN, 0.07 * R), 0.76 * R) for y in ys]
    return []


def dibujo_frente(texto, o):
    R = o["diametro"] / 2.0
    letras = contornos_texto(texto, o["fuente"], R, o["motivo"] != "ninguno") if texto else []
    return letras + motivo(o["motivo"], R, bool(texto))


def dibujo_dorso(o):
    return motivo(o["motivo"], o["diametro"] / 2.0, False)


# ------------------------------------------------------------------ relieve sobre la esfera
def _limpiar(P):
    """Sin puntos repetidos seguidos."""
    return [p for k, p in enumerate(P) if abs(p[0] - P[k - 1][0]) + abs(p[1] - P[k - 1][1]) > 1e-6]


def _grupos(polys):
    """[[contorno, agujero, agujero…]]: cada agujero va con el contorno más chico que lo contiene."""
    polys = [P for P in map(_limpiar, polys) if len(P) >= 3 and abs(tc._area(P)) > 1e-3]
    grupos = sorted(([P] for P in polys if tc._area(P) > 0), key=lambda G: tc._area(G[0]))
    for H in (P for P in polys if tc._area(P) < 0):
        for G in grupos:
            if tc._area(G[0]) > -tc._area(H) and tc._dentro(H[0], G[0]):
                G.append(H)
                break
    return grupos


def _triangular(grupo, lado):
    """earcut y después se parte al medio toda arista de más de `lado`. El punto medio es el mismo
    para los dos triángulos vecinos, así que no quedan rendijas."""
    P, lazos = [], []
    for L in grupo:
        lazos.append((L, list(range(len(P), len(P) + len(L)))))
        P.extend(L)
    T = earcut(lazos[0][0], lazos[0][1], lazos[1:])
    medios = {}

    def medio(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in medios:
            (ax, ay), (bx, by) = P[a], P[b]
            if math.hypot(ax - bx, ay - by) <= lado:
                medios[k] = None
            else:
                medios[k] = len(P)
                P.append(((ax + bx) / 2.0, (ay + by) / 2.0))
        return medios[k]
    partio = True
    while partio:
        partio, N = False, []
        for a, b, c in T:
            x, y, z = medio(a, b), medio(b, c), medio(c, a)
            partidas = sum(q is not None for q in (x, y, z))
            if partidas == 0:
                N.append((a, b, c))
                continue
            partio = True
            if partidas == 3:
                N += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
                continue
            while x is None or (partidas == 2 and z is not None):      # girar hasta que las partidas sean ab (y bc)
                a, b, c, x, y, z = b, c, a, y, z, x
            N += [(a, x, c), (x, b, c)] if partidas == 1 else [(x, b, y), (a, x, y), (a, y, c)]
        T = N
    return P, T


def relieve(polys, R, alto, z0=0.0):
    """Los contornos con el piso en la esfera de radio R - EMBUTIDO y el techo en R + alto. Las
    paredes salen de las aristas que no tienen triángulo vecino."""
    V, F = [], []
    for G in _grupos(polys):
        P, T = _triangular(G, math.sqrt(0.24 * R))
        b, n = len(V), len(P)
        for r in (R - EMBUTIDO, R + alto):
            V.extend((x, y, z0 + math.sqrt(r * r - x * x - y * y)) for x, y in P)
        aristas = set()
        for i, j, k in T:
            F.append((b + i, b + k, b + j))
            F.append((b + n + i, b + n + j, b + n + k))
            aristas.update(((i, j), (j, k), (k, i)))
        for i, j in sorted(aristas):
            if (j, i) not in aristas:
                F.append((b + i, b + j, b + n + j))
                F.append((b + i, b + n + j, b + n + i))
    return V, F


def _capas(polys, R, alto, z0):
    """Las capas de 0,2 mm que tocan el relieve (sin armar la malla)."""
    out = set()
    for G in _grupos(polys):
        P = G[0]
        lejos = max(math.hypot(x, y) for x, y in P)
        cerca = 0.0
        if not tc._dentro((0.0, 0.0), P):
            cerca = min(_al_centro(a, b) for a, b in zip(P, P[1:] + P[:1]))
        abajo = z0 + math.sqrt((R - EMBUTIDO) ** 2 - lejos ** 2)
        arriba = z0 + math.sqrt((R + alto) ** 2 - cerca ** 2)
        out.update(range(int(math.floor(abajo / CAPA + 1e-6)), int(math.ceil(arriba / CAPA - 1e-6))))
    return out


def _al_centro(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = max(0.0, min(1.0, -(a[0] * dx + a[1] * dy) / L)) if L else 0.0
    return math.hypot(a[0] + t * dx, a[1] + t * dy)


def capas_color(o):
    """En cuántas capas conviven los dos colores si un frente de cada nombre y el dorso van en la
    misma placa. None en un color."""
    if o["colores"] == "uno":
        return None
    R = o["diametro"] / 2.0
    capas = _capas(dibujo_dorso(o), R, o["relieve"], medidas(o)["p"])
    for _, texto, _ in o["lista"]:
        capas |= _capas(dibujo_frente(texto, o), R, o["relieve"], 0.0)
    return len(capas)


# ------------------------------------------------------------------ las dos mitades
def _juntar(*mallas):
    V, F = [], []
    for v, f in mallas:
        n = len(V)
        V.extend(v)
        F.extend((a + n, b + n, c + n) for a, b, c in f)
    return V, F


def _piezas(nombre, cuerpo, rel, o):
    if not rel[1]:
        return [(nombre,) + cuerpo]
    if o["colores"] == "uno":
        return [(nombre,) + _juntar(cuerpo, rel)]
    return [(nombre,) + cuerpo, ("RELIEVE",) + rel]


_HECHAS = {}                    # mitades ya armadas (el worker vive entre pedidos)


def _memo(clave, armar):
    if clave not in _HECHAS:
        if len(_HECHAS) > LIMITES["nombres"] + 2:
            _HECHAS.clear()
        _HECHAS[clave] = armar()
    return _HECHAS[clave]


def frente(texto, o):
    """La mitad con el nombre, en posición de impresión. `o` ya pasó por opciones()."""
    def armar():
        m = medidas(o)
        rel = relieve(dibujo_frente(texto, o), m["R"], o["relieve"])
        con = o["motivo"] != "ninguno"
        return {"piezas": _piezas("FRENTE", _juntar(_cuerpo_frente(m), _argolla(m)), rel, o),
                "letra_mm": _letra(texto, o, o["motivo"]) if texto else None,
                "renglones": _maqueta(texto, o["fuente"], con)[2] if texto else 0}
    return _memo(("frente", texto, o["fuente"], o["motivo"], o["diametro"], o["relieve"], o["colores"]), armar)


def dorso(o):
    """La otra mitad, en posición de impresión: es igual para todos los nombres."""
    def armar():
        m = medidas(o)
        rel = relieve(dibujo_dorso(o), m["R"], o["relieve"], m["p"])
        return {"piezas": _piezas("DORSO", _cuerpo_dorso(m), rel, o)}
    return _memo(("dorso", o["motivo"], o["diametro"], o["relieve"], o["colores"], o["holgura"]), armar)


def armada(f, d, o):
    """La bolita encastrada y colgada: z hacia arriba (apoyada en 0) y el nombre mirando a -y.
    Con dos colores, un solo RELIEVE con los dos lados."""
    m = medidas(o)
    R, p = m["R"], m["p"]
    partes, rel = [], []
    for piezas, mover in ((f["piezas"], lambda v: (v[0], -v[2], v[1] + R)),
                          (d["piezas"], lambda v: (-v[0], v[2] - p, v[1] + R))):
        for nombre, V, F in piezas:
            malla = ([mover(v) for v in V], F)
            if nombre == "RELIEVE":
                rel.append(malla)
            else:
                partes.append((nombre,) + malla)
    if rel:
        partes.append(("RELIEVE",) + _juntar(*rel))
    return partes


# ------------------------------------------------------------------ la tanda en la cama
def plan_rapido(o):
    """Dónde va cada mitad: placas [[{k, nombre, pieza, x, y, w, h}]]. El dorso lleva k = cantidad
    de nombres distintos."""
    m = medidas(o)
    cama = dict((k, c) for k, _, c in IMPRESORAS)[o["impresora"]]
    quien = [(k, n, "frente", m["ancho"], m["alto"]) for k, (n, _, c) in enumerate(o["lista"]) for _ in range(c)]
    quien += [(len(o["lista"]), "Dorso", "dorso", m["ancho"], m["ancho"])] * len(quien)
    try:
        pos = lc.acomodar([(w, h) for _, _, _, w, h in quien], cama, o["separacion"])
    except ValueError:
        raise ValueError("La bolita mide %.0f × %.0f mm con la argolla y no entra en la cama de %.0f mm."
                         % (m["ancho"], m["alto"], cama))
    placas = [[] for _ in range(max(p for p, _, _ in pos) + 1)]
    for (k, n, pieza, w, h), (p, x, y) in zip(quien, pos):
        placas[p].append({"k": k, "nombre": n, "pieza": pieza, "x": round(x, 2), "y": round(y, 2),
                          "w": round(w, 2), "h": round(h, 2)})
    avisos = []
    if len(placas) > 1:
        avisos.append("La tanda ocupa %d placas de %.0f mm: el 3MF baja en un ZIP con una placa por archivo"
                      % (len(placas), cama))
    return {"placas": placas, "cama": cama, "avisos": avisos}
