# -*- coding: utf-8 -*-
# © 2026 Eden3D — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""
TOPPER PARA TORTAS — texto (una a tres líneas) con palitos, en UNA sola pieza
============================================================================
Se imprime acostado. Siempre sale todo unido:

  1. las líneas de texto (tipografías de engine/fuentes) se dibujan en una grilla fina;
  2. se engordan `contorno` mm (el borde que une las letras, como en los toppers de dos
     colores), se suma el marco (círculo, corazón, flor, rombo o sol) si lo hay;
  3. lo que quede suelto (una tilde, el punto de la i, una palabra aparte) se une a la
     pieza con un puente corto: la pieza final es UNA sola región;
  4. la región se vuelve a contornear (marching squares sobre la distancia firmada, así
     el borde sale suave), se simplifica y se extruye; los palitos (con punta) salen de
     abajo y se meten en la pieza.

Estilos: "simple" (una pieza de un color) o "doble" (base con contorno + letras en
relieve arriba, para imprimir en dos colores: dos objetos en el 3MF como partes de uno).

    construir(opts) -> {"piezas": [(nombre, V, F)], "reporte": {...}}
"""
import math

import mate_fuentes

TAU = 2.0 * math.pi
FUENTES = [
    ("great_vibes", "Great Vibes"), ("dancing_script", "Dancing Script"), ("lobster", "Lobster"),
    ("pacifico", "Pacifico"), ("satisfy", "Satisfy"), ("allura", "Allura"), ("cookie", "Cookie"),
    ("yellowtail", "Yellowtail"), ("kaushan_script", "Kaushan Script"), ("parisienne", "Parisienne"),
    ("alex_brush", "Alex Brush"), ("fredoka", "Fredoka (redondeada)"),
    ("lilita_one", "Lilita One (gruesa)"), ("luckiest_guy", "Luckiest Guy (cómic)"),
    ("archivo_black", "Archivo Black (bloque)"), ("bungee", "Bungee (cartel)"),
]
IDS = [f for f, _ in FUENTES]
MARCOS = [("ninguno", "Sin marco"), ("circulo", "Círculo"), ("corazon", "Corazón"),
          ("flor", "Flor"), ("rombo", "Rombo"), ("sol", "Sol")]
DEFECTO = {"lineas": [{"texto": "Feliz", "fuente": "great_vibes", "escala": 1.0},
                      {"texto": "Cumpleaños", "fuente": "great_vibes", "escala": 1.0}],
           "ancho": 140.0, "contorno": 0.4, "grosor": 3.0, "letras": 1.2, "estilo": "simple",
           "marco": "ninguno", "adorno": "ninguno", "palitos": 2, "largo": 90.0, "calidad": "preview"}
LIMITES = {"ancho": (60.0, 220.0), "contorno": (0.0, 6.0), "grosor": (2.0, 5.0),
           "letras": (0.6, 3.0), "palitos": (1, 2), "largo": (40.0, 140.0), "escala": (0.4, 1.6),
           "lineas": 3, "caracteres": 24}
ANCHO_PALITO = 5.0
PUENTE = 2.4            # mm de ancho de los puentes que unen lo que quedó suelto
SOLAPE = 0.30           # encimado de una línea con la de arriba si no hay perfil (de su alto)
ENCIMADO = 0.0          # fracción de las columnas comunes en las que las líneas se cruzan
PENETRA = 1.0           # mm extra que se enciman donde se tocan
CIERRE = 0.8            # mm: cierra las luces entre letras sin engordarlas
MARCO_ANCHO = 3.2
ADORNOS = [("ninguno", "Sin adorno"), ("estrellas", "Estrellas"), ("corazon", "Corazón"),
           ("globo", "Globo"), ("hojas", "Ramitas de hojas"), ("rayitos", "Rayitos"),
           ("filete", "Filete abajo")]
TRAZO = 2.0             # mm: lo más fino de un adorno (tallos, hilo del globo, filete)
RES_VISTA, RES_ARCHIVO = 0.24, 0.16  # mm de la grilla: la vista y el archivo (las letras se miden adentro de la celda)
ANCHO_MIN = 1.0         # mm: lo más angosto de la pieza (uniones entre letras, trazos finos)
REFUERZO = 0.3          # mm que se engorda hacia afuera lo que quedó más angosto que ANCHO_MIN


def _f(v, d, lo, hi):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    return max(lo, min(hi, v))


# ===========================================================================
# TEXTO → polígonos (mm, y hacia arriba)
# ===========================================================================
def _linea(texto, fid):
    t, err = mate_fuentes.limpiar(texto, fid)
    if err:
        raise ValueError(err)
    if not t:
        return None
    polys = mate_fuentes.contornos(t, fid)
    pts = [p for P in polys for p in P]
    if not pts:
        return None
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    return {"texto": t, "fuente": fid, "polys": polys, "bbox": (x0, y0, x1, y1)}


def maquetar(lineas, ancho, por_linea=False):
    """Apila las líneas centradas (algo encimadas, como los toppers), con la más ancha
    del `ancho` pedido. Devuelve (polígonos en mm, info por línea, caja)."""
    ls = []
    for L in lineas:
        r = _linea(L.get("texto", ""), L.get("fuente") or IDS[0])
        if r:
            r["escala"] = _f(L.get("escala", 1.0), 1.0, *LIMITES["escala"])
            ls.append(r)
    if not ls:
        raise ValueError("Escribí al menos una línea de texto")
    # 1 unidad de fuente = k mm: la línea más ancha (con su escala) mide `ancho`
    k = ancho / max((r["bbox"][2] - r["bbox"][0]) * r["escala"] for r in ls)
    y = 0.0
    out, info, grupos = [], [], []
    abajo_prev, alto_prev, prev = None, None, None
    for n, r in enumerate(ls):
        x0, y0, x1, y1 = r["bbox"]
        s = k * r["escala"]
        cx = (x0 + x1) / 2.0
        alto = (y1 - y0) * s
        dy = -y1 * s
        propios = [[((px - cx) * s, py * s + dy) for px, py in P] for P in r["polys"]]
        if n:
            # se apoya en la de arriba: se sube hasta que se enciman las letras que se
            # cruzan (las colas y los palos altos), no las panzas de las letras
            y = abajo_prev + _subir(prev, propios, abajo_prev, min(alto, alto_prev))
            propios = [[(px, py + y) for px, py in P] for P in propios]
            dy += y
        out.extend(propios)
        grupos.append(propios)
        info.append({"texto": r["texto"], "fuente": r["fuente"], "alto_mm": round(alto, 1),
                     "ancho_mm": round((x1 - x0) * s, 1)})
        abajo_prev, alto_prev, prev = y0 * s + dy, alto, propios
    pts = [p for P in out for p in P]
    ymid = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2.0
    out = [[(x, yy - ymid) for x, yy in P] for P in out]
    pts = [p for P in out for p in P]
    caja = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    if por_linea:
        grupos = [[[(x, yy - ymid) for x, yy in P] for P in G] for G in grupos]
        return out, info, caja, grupos
    return out, info, caja


def _perfiles(polys, r=0.5):
    """Por columna de r mm (alineadas en x = 0): (x de la columna, y más bajo, y más alto)."""
    xs = [p[0] for P in polys for p in P]
    ys = [p[1] for P in polys for p in P]
    i0 = int(math.floor(min(xs) / r)) - 1
    g = Grilla(i0 * r, min(ys) - r, max(xs) + r, max(ys) + r, r)
    M = g.llenar(polys)
    out = {}
    for i in range(g.nx):
        js = [j for j in range(g.ny) if M[j][i]]
        if js:
            out[i0 + i] = (g.y0 + js[0] * r, g.y0 + (js[-1] + 1) * r)
    return out


def _subir(arriba, abajo, y_tope, alto_min):
    """Cuánto subir la línea `abajo` (con su techo en y = 0) por encima de `y_tope` (el piso
    de la de arriba) para que se enciman sólo las letras que se cruzan: el ENCIMADO % de
    las columnas comunes se toca, más PENETRA mm; nunca más de la mitad del alto."""
    pa, pb = _perfiles(arriba), _perfiles(abajo)
    luces = sorted(pa[c][0] - (pb[c][1] + y_tope) for c in pa if c in pb)
    if not luces:
        return SOLAPE * alto_min
    k = luces[min(len(luces) - 1, int(ENCIMADO * len(luces)))]
    return max(0.4, min(0.5 * alto_min, k + PENETRA))


# ===========================================================================
# MARCOS (contorno de adentro; el marco es un anillo de MARCO_ANCHO por afuera)
# ===========================================================================
def marco(tipo, caja):
    x0, y0, x1, y1 = caja
    w, h = x1 - x0, y1 - y0
    n = 240
    if tipo == "ninguno":
        return None
    if tipo == "circulo":
        R = max(w / 2.0, h / 2.0 + 6.0)
        return [(R * math.cos(TAU * i / n), R * math.sin(TAU * i / n)) for i in range(n)]
    if tipo == "flor":
        R = max(w / 2.0, h / 2.0 + 6.0) * 0.97
        return [(R * (1 + 0.07 * math.cos(8 * TAU * i / n)) * math.cos(TAU * i / n),
                 R * (1 + 0.07 * math.cos(8 * TAU * i / n)) * math.sin(TAU * i / n)) for i in range(n)]
    if tipo == "sol":
        R = max(w / 2.0, h / 2.0 + 6.0)
        return [(R * (1 + 0.035 * math.cos(28 * TAU * i / n)) * math.cos(TAU * i / n),
                 R * (1 + 0.035 * math.cos(28 * TAU * i / n)) * math.sin(TAU * i / n)) for i in range(n)]
    if tipo == "rombo":
        a = w / 2.0 + h / 2.0
        return [(a, 0.0), (0.0, a), (-a, 0.0), (0.0, -a)]
    if tipo == "corazon":
        pts = []
        for i in range(n):
            t = TAU * i / n
            x = 16 * math.sin(t) ** 3
            yy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((x, yy))
        k = (w / 2.0) / 13.5                   # el texto toca los lados a media altura
        k = max(k, (h / 2.0 + 6.0) / 11.0)
        return [(x * k, (yy + 2.5) * k) for x, yy in pts]
    raise ValueError("marco desconocido: %s" % tipo)


# ===========================================================================
# ADORNOS (van con las letras: en dos colores salen del color de las letras)
# ===========================================================================
def _banda(pts, ancho):
    """Franja de `ancho` mm a lo largo de la polilínea pts (puntas redondeadas)."""
    a = ancho / 2.0
    izq, der = [], []
    for k, (x, y) in enumerate(pts):
        xa, ya = pts[max(0, k - 1)]
        xb, yb = pts[min(len(pts) - 1, k + 1)]
        dx, dy = xb - xa, yb - ya
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        izq.append((x + nx * a, y + ny * a))
        der.append((x - nx * a, y - ny * a))
    return [izq + der[::-1], circulo(pts[0][0], pts[0][1], a, 16), circulo(pts[-1][0], pts[-1][1], a, 16)]


def _hoja(cx, cy, ang, L, W, n=18):
    """Hoja en punta (dos arcos) que nace en (cx, cy) y apunta hacia `ang`."""
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for k in range(n + 1):
        t = k / n
        out.append((t * L, 0.5 * W * math.sin(math.pi * t) ** 0.8))
    for k in range(n - 1, 0, -1):
        t = k / n
        out.append((t * L, -0.5 * W * math.sin(math.pi * t) ** 0.8))
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in out]


def _pegar(bordes, x, y, R):
    """Corre el adorno hacia lo más cercano hasta que lo pise (no queda colgando)."""
    q = min(bordes, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    d = math.hypot(x - q[0], y - q[1])
    if d <= 0.55 * R:
        return x, y
    k = 0.55 * R / d
    return q[0] + (x - q[0]) * k, q[1] + (y - q[1]) * k


def adornos(tipo, polys, caja, mpoly):
    """Polígonos del adorno elegido, pegados al texto o al marco (en mm, como el texto)."""
    if tipo == "ninguno":
        return []
    x0, y0, x1, y1 = caja
    w, h = x1 - x0, y1 - y0
    u = max(8.0, min(h, 0.55 * w))                 # tamaño de referencia del adorno
    bordes = [p for P in polys for p in P]
    if mpoly:
        bordes = bordes + list(mpoly)
    if tipo == "estrellas":
        out = []
        if mpoly:
            # dos estrellas montadas sobre el anillo del marco (arriba a la derecha y abajo
            # a la izquierda), como los toppers de marco redondo
            R = max(math.hypot(px, py) for px, py in mpoly)
            Rc = R + MARCO_ANCHO / 2.0
            for ang, k, gi in ((math.radians(42), 0.19, 0.25), (math.radians(222), 0.17, -0.2)):
                x, y = Rc * math.cos(ang), Rc * math.sin(ang)
                if len(mpoly) < 10:                 # rombo: sobre el borde, no en la punta
                    x, y = _pegar(list(mpoly), x, y, 0.1)
                out.append(estrella(x, y, max(4.5, k * Rc), giro=gi))
            return out
        lugares = [(x1 + 0.06 * u, y1 - 0.05 * u, 0.30 * u, 0.15), (x0 - 0.05 * u, y1 - 0.3 * u, 0.2 * u, -0.2),
                   (x1 + 0.1 * u, y0 + 0.25 * u, 0.16 * u, 0.3)]
        for x, y, R, gi in lugares:
            R = max(4.0, R)
            x, y = _pegar(bordes, x, y, R)
            out.append(estrella(x, y, R, giro=gi))
        return out
    if tipo == "corazon":
        R = max(5.0, 0.28 * u)
        x, y = _pegar(bordes, x1 + 0.6 * R, y1 - 0.2 * R, R)
        return [corazoncito(x, y, R)]
    if tipo == "globo":
        rx, ry = max(6.0, 0.24 * u), max(7.5, 0.30 * u)
        cx, cy = x1 + 0.9 * rx, y1 + 0.1 * ry
        if mpoly:                                    # adentro del marco no entra: arriba a la derecha
            R = max(math.hypot(px, py) for px, py in mpoly) + MARCO_ANCHO
            cx, cy = 0.62 * R + 0.3 * rx, 0.62 * R + 0.3 * ry
        globo = [(cx + rx * math.cos(TAU * k / 64), cy + ry * math.sin(TAU * k / 64)) for k in range(64)]
        nudo = [(cx - 0.18 * rx, cy - ry + 0.05 * ry), (cx + 0.18 * rx, cy - ry + 0.05 * ry), (cx, cy - ry - 0.28 * rx)]
        # el hilo baja ondulado hasta tocar el texto (o el marco)
        tx, ty = min(bordes, key=lambda p: (p[0] - cx) ** 2 + (p[1] - (cy - ry)) ** 2 + 0.4 * (p[1] - cy + 2 * ry) ** 2)
        hilo = []
        sx, sy = cx, cy - ry - 0.25 * rx
        for k in range(25):
            t = k / 24.0
            x = sx + (tx - sx) * t + 0.12 * rx * math.sin(t * TAU * 1.2)
            y = sy + (ty - sy) * t
            hilo.append((x, y))
        return [globo, nudo] + _banda(hilo, TRAZO)
    if tipo == "hojas":
        # dos ramitas que abrazan el texto por abajo y se juntan al medio
        a = w / 2.0 + 0.32 * u
        b = h / 2.0 + 0.26 * u
        cy = (y0 + y1) / 2.0
        if mpoly:
            R = max(math.hypot(px, py) for px, py in mpoly) + MARCO_ANCHO + 0.15 * u
            a = b = R
            cy = 0.0
        L, W = max(5.0, 0.30 * u), max(2.6, 0.13 * u)
        out = []
        for lado in (1, -1):
            angs = [math.radians(268 - lado * 0 - lado * (10 + 105 * k / 30.0)) for k in range(31)]
            tallo = [(a * math.cos(t), cy + b * math.sin(t)) for t in angs]
            out += _banda(tallo, TRAZO)
            for k in range(3, 31, 4):
                px, py = tallo[k]
                qx, qy = tallo[k - 1]
                tang = math.atan2(py - qy, px - qx)
                for s in (1, -1):
                    out.append(_hoja(px, py, tang + s * math.radians(40), L * (1.0 if s > 0 else 0.85), W))
            ex, ey = tallo[-1]
            fx, fy = tallo[-2]
            out.append(_hoja(ex, ey, math.atan2(ey - fy, ex - fx), L * 0.9, W))
        out.append(corazoncito(0.0, cy - b - 0.05 * u, max(4.0, 0.16 * u)))
        return out
    if tipo == "rayitos":
        # tres rayitos que salen de la esquina de arriba a la izquierda (del anillo, si hay marco)
        if mpoly:
            R = max(math.hypot(px, py) for px, py in mpoly) + MARCO_ANCHO
            cx, cy = R * math.cos(math.radians(135)), R * math.sin(math.radians(135))
        else:
            cx, cy = _pegar(bordes, x0, y1 - 0.1 * u, 0.2)
        out = []
        for ang in (100, 135, 170):
            t = math.radians(ang)
            r1, r2 = 0.12 * u, 0.40 * u
            a1 = max(TRAZO + 0.6, 0.08 * u)
            # rayito en gota: ancho afuera, finito adentro
            px, py = -math.sin(t), math.cos(t)
            ax, ay = cx + r1 * math.cos(t), cy + r1 * math.sin(t)
            bx, by = cx + r2 * math.cos(t), cy + r2 * math.sin(t)
            out.append([(ax + px * TRAZO / 2, ay + py * TRAZO / 2), (bx + px * a1 / 2, by + py * a1 / 2),
                        (bx - px * a1 / 2, by - py * a1 / 2), (ax - px * TRAZO / 2, ay - py * TRAZO / 2)])
            out.append(circulo(bx, by, a1 / 2, 16))
            out += _banda([(cx, cy), (ax, ay)], TRAZO)      # cada rayito pegado a la esquina
        return out
    if tipo == "filete":
        # un filete ondulado abajo del texto, con rulos en las puntas y un corazón al medio
        yb = y0 - 0.16 * u
        xa, xb = x0 + 0.04 * w, x1 - 0.04 * w
        if mpoly:
            R = max(math.hypot(px, py) for px, py in mpoly)
            yb = -R - MARCO_ANCHO - 0.12 * u
            xa, xb = -0.75 * R, 0.75 * R
        pts = []
        for k in range(61):
            t = k / 60.0
            pts.append((xa + (xb - xa) * t, yb + 0.07 * u * math.sin(t * TAU * 2.0)))
        out = _banda(pts, TRAZO + 0.2)
        for xc, sg in ((xa, -1), (xb, 1)):         # rulos
            rr = 0.13 * u
            rulo = [(xc + sg * rr * math.sin(TAU * 0.85 * k / 20.0), yb + rr - rr * math.cos(TAU * 0.85 * k / 20.0))
                    for k in range(21)]
            out += _banda(rulo, TRAZO)
        out.append(corazoncito(0.5 * (xa + xb), yb - 0.04 * u, max(4.0, 0.2 * u)))
        # dos apoyos que lo cuelgan del texto (o del marco), para que no dependa de un puente
        for xr in (xa + 0.28 * (xb - xa), xb - 0.28 * (xb - xa)):
            q = min(bordes, key=lambda p: (p[0] - xr) ** 2 + 6 * (p[1] - yb) ** 2)
            out += _banda([(xr, yb), (q[0], q[1])], TRAZO)
        return out
    raise ValueError("adorno desconocido: %s" % tipo)


# ===========================================================================
# GRILLA
# ===========================================================================
class Grilla(object):
    def __init__(self, x0, y0, x1, y1, res):
        self.res = res
        self.x0, self.y0 = x0, y0
        self.nx = int(math.ceil((x1 - x0) / res)) + 1
        self.ny = int(math.ceil((y1 - y0) / res)) + 1

    def vacia(self):
        return [bytearray(self.nx) for _ in range(self.ny)]

    def cubetas(self, polys):
        """Los bordes de los polígonos repartidos por fila de la grilla (para spans)."""
        r, y0 = self.res, self.y0
        filas = {}
        for P in polys:
            for a, b in zip(P, P[1:] + P[:1]):
                if a[1] == b[1]:
                    continue
                j0 = int(math.floor((min(a[1], b[1]) - y0) / r))
                j1 = int(math.floor((max(a[1], b[1]) - y0) / r))
                for j in range(max(0, j0), min(self.ny - 1, j1) + 1):
                    filas.setdefault(j, []).append((a, b))
        return filas

    def spans(self, polys, ys, bordes=None):
        """Tramos (x0, x1) adentro (nonzero) de los polígonos en cada altura de `ys`."""
        if bordes is None:
            bordes = [(a, b) for P in polys for a, b in zip(P, P[1:] + P[:1]) if a[1] != b[1]]
        out = []
        for y in ys:
            cr = []
            for (ax, ay), (bx, by) in bordes:
                if (ay > y) != (by > y):
                    cr.append((ax + (y - ay) * (bx - ax) / (by - ay), 1 if by > ay else -1))
            cr.sort()
            w, tr = 0, []
            for k in range(len(cr) - 1):
                w += cr[k][1]
                if w != 0 and cr[k + 1][0] > cr[k][0]:
                    if tr and abs(tr[-1][1] - cr[k][0]) < 1e-12:
                        tr[-1] = (tr[-1][0], cr[k + 1][0])
                    else:
                        tr.append((cr[k][0], cr[k + 1][0]))
            out.append(tr)
        return out

    def llenar(self, polys, M=None):
        """Relleno nonzero de los polígonos (centros de celda)."""
        M = M if M is not None else self.vacia()
        r, x0, y0 = self.res, self.x0, self.y0
        bordes = []
        for P in polys:
            for a, b in zip(P, P[1:] + P[:1]):
                if a[1] != b[1]:
                    bordes.append((a, b))
        # cubetas por fila para no recorrer todos los bordes en cada fila
        filas = {}
        for e in bordes:
            (ax, ay), (bx, by) = e
            j0 = int(math.floor((min(ay, by) - y0) / r - 0.5)) + 1
            j1 = int(math.floor((max(ay, by) - y0) / r - 0.5))
            for j in range(max(0, j0), min(self.ny - 1, j1) + 1):
                filas.setdefault(j, []).append(e)
        for j, es in filas.items():
            y = y0 + (j + 0.5) * r
            cr = []
            for (ax, ay), (bx, by) in es:
                if (ay > y) != (by > y):
                    cr.append((ax + (y - ay) * (bx - ax) / (by - ay), 1 if by > ay else -1))
            cr.sort()
            w = 0
            fila = M[j]
            for k in range(len(cr) - 1):
                w += cr[k][1]
                if w != 0:
                    i0 = max(0, int(math.ceil((cr[k][0] - x0) / r - 0.5)))
                    i1 = min(self.nx, int(math.ceil((cr[k + 1][0] - x0) / r - 0.5)))
                    if i1 > i0:
                        fila[i0:i1] = b"\x01" * (i1 - i0)
        return M


def _edt1(f, n):
    """Transformada de distancia 1D (Felzenszwalb & Huttenlocher), cuadrados. Las celdas en
    infinito no pueden ganar: la envolvente se arma sólo con las finitas (mismo resultado)."""
    INF = 1e20
    fuentes = [q for q in range(n) if f[q] < INF]
    if not fuentes:
        return [INF] * n
    v = [0] * len(fuentes)
    z = [0.0] * (len(fuentes) + 1)
    k = 0
    v[0] = fuentes[0]
    z[0] = -INF
    z[1] = INF
    for q in fuentes[1:]:
        fq = f[q] + q * q
        while True:
            p = v[k]
            s = (fq - (f[p] + p * p)) / (2.0 * (q - p))
            if s <= z[k]:
                k -= 1
                if k < 0:
                    k = 0
                    v[0] = q
                    z[0] = -INF
                    z[1] = INF
                    break
                continue
            k += 1
            v[k] = q
            z[k] = s
            z[k + 1] = INF
            break
    if len(fuentes) * 6 > n:
        # muchas parábolas (casi una por celda): el barrido celda por celda
        d = [0.0] * n
        k = 0
        zk1 = z[1]
        p = v[0]
        fp = f[p]
        for q in range(n):
            while zk1 < q:
                k += 1
                zk1 = z[k + 1]
                p = v[k]
                fp = f[p]
            d[q] = (q - p) * (q - p) + fp
        return d
    # pocas: cada parábola gana en un tramo [z[k], z[k+1]] y se llena el tramo de una vez
    d = []
    q = 0
    for k in range(len(fuentes)):
        hasta = z[k + 1]
        b = n if hasta >= n else int(math.floor(hasta)) + 1
        if b > q:
            p = v[k]
            fp = f[p]
            d.extend([y * y + fp for y in range(q - p, b - p)])
            q = b
            if q >= n:
                break
    return d


def _edt1_bin(es, n, INF):
    """La primera pasada (0 en las celdas objetivo, infinito en el resto) es sólo la
    distancia al objetivo más cercano: dos barridos en vez de la envolvente de parábolas.
    Da exactamente los mismos valores que _edt1."""
    if not any(es):
        return [INF] * n
    d = [0.0] * n
    ult = None
    for q in range(n):
        if es[q]:
            ult = q
        d[q] = INF if ult is None else float((q - ult) * (q - ult))
    ult = None
    for q in range(n - 1, -1, -1):
        if es[q]:
            ult = q
        elif ult is not None:
            v = float((ult - q) * (ult - q))
            if v < d[q]:
                d[q] = v
    return d


def edt(M, nx, ny, objetivo=1, tope=None):
    """Distancia al cuadrado (en celdas) de cada celda a la celda más cercana con valor
    `objetivo`. Con `tope` (celdas) sólo es exacta hasta esa distancia: más lejos da un valor
    mayor que tope² (infinito), y sale mucho más rápido (casi todas las filas quedan vacías)."""
    INF = 1e20
    # primera pasada (por columnas) hecha fila por fila: la distancia vertical al objetivo
    # más cercano, con dos barridos (de arriba y de abajo). Mismos valores que _edt1_bin.
    GRANDE = 1 << 40
    arriba = []
    prev = [GRANDE] * nx
    for fila in M:
        prev = [0 if x == objetivo else p + 1 for x, p in zip(fila, prev)]
        arriba.append(prev)
    lim = float(tope) * tope if tope is not None else None
    D = [None] * ny
    prev = [GRANDE] * nx
    for j in range(ny - 1, -1, -1):
        fila, up = M[j], arriba[j]
        prev = [0 if x == objetivo else p + 1 for x, p in zip(fila, prev)]
        if lim is None:
            f = [INF if m >= GRANDE // 2 else float(m * m)
                 for m in [u if u < p else p for u, p in zip(up, prev)]]
        else:
            f = [INF if m * m > lim else float(m * m)
                 for m in [u if u < p else p for u, p in zip(up, prev)]]
        D[j] = _edt1(f, nx)
    return D


_UNO = bytes([0] + [1] * 255)


def componentes(M, nx, ny):
    """Etiquetas de las regiones conectadas (8 vecinos). -> (etiquetas, cantidad, tamaños).
    Por tramos de cada fila (unión de tramos que se tocan con la fila de arriba): mismas
    etiquetas, en el mismo orden (el de la primera celda de cada región), que el relleno."""
    tramos = []                       # (fila, desde, hasta)
    por_fila = []
    for j in range(ny):
        fila = M[j]
        b = bytes(fila).translate(_UNO) if isinstance(fila, (bytes, bytearray)) else \
            bytes(1 if x else 0 for x in fila)
        estos = []
        i = b.find(1)
        while i >= 0:
            e = b.find(0, i)
            if e < 0:
                e = nx
            estos.append(len(tramos))
            tramos.append((j, i, e))
            i = b.find(1, e)
        por_fila.append(estos)
    padre = list(range(len(tramos)))

    def raiz(t):
        while padre[t] != t:
            padre[t] = padre[padre[t]]
            t = padre[t]
        return t

    for j in range(1, ny):
        arriba, estos = por_fila[j - 1], por_fila[j]
        k = 0
        for t in estos:
            _, i0, i1 = tramos[t]
            while k < len(arriba) and tramos[arriba[k]][2] < i0:     # termina antes (sin tocar)
                k += 1
            m = k
            while m < len(arriba) and tramos[arriba[m]][1] <= i1:    # 8 vecinos: se tocan en diagonal
                a, b = raiz(arriba[m]), raiz(t)
                if a != b:
                    if a < b:
                        padre[b] = a
                    else:
                        padre[a] = b
                m += 1
    L = [[0] * nx for _ in range(ny)]
    etiqueta = {}
    tam = [0]
    for t, (j, i0, i1) in enumerate(tramos):
        r = raiz(t)
        lab = etiqueta.get(r)
        if lab is None:
            lab = etiqueta[r] = len(tam)
            tam.append(0)
        tam[lab] += i1 - i0
        L[j][i0:i1] = [lab] * (i1 - i0)
    return L, len(tam) - 1, tam


def capsula(M, g, a, b, ancho):
    """Pinta un puente (segmento grueso) entre los puntos a y b (mm)."""
    r = g.res
    h = ancho / 2.0
    xs, ys = (a[0], b[0]), (a[1], b[1])
    i0 = max(0, int((min(xs) - h - g.x0) / r) - 1)
    i1 = min(g.nx - 1, int((max(xs) + h - g.x0) / r) + 1)
    j0 = max(0, int((min(ys) - h - g.y0) / r) - 1)
    j1 = min(g.ny - 1, int((max(ys) + h - g.y0) / r) + 1)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy or 1e-12
    for j in range(j0, j1 + 1):
        y = g.y0 + (j + 0.5) * r
        fila = M[j]
        for i in range(i0, i1 + 1):
            x = g.x0 + (i + 0.5) * r
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
            ex, ey = a[0] + t * dx - x, a[1] + t * dy - y
            if ex * ex + ey * ey <= h * h:
                fila[i] = 1


APOYOS_MIN = 2           # puntos de apoyo entre una línea y la de abajo
APOYO_ANCHO = 3.0        # mm de cada pilar entre líneas


def _contactos(arriba, abajo, g, i0, i1):
    """Columnas (i0..i1) donde la línea de arriba toca a la de abajo, agrupadas en tramos;
    y por columna la luz (mm) entre las dos (0 si se tocan, None si alguna no tiene nada)."""
    luz = []
    for i in range(i0, i1 + 1):
        ja = next((j for j in range(g.ny) if arriba[j][i]), None)        # lo más bajo de arriba
        jb = next((j for j in range(g.ny - 1, -1, -1) if abajo[j][i]), None)  # lo más alto de abajo
        if ja is None or jb is None:
            luz.append(None)
        else:
            luz.append(max(0.0, (ja - jb - 1) * g.res))
    tramos, t0 = [], None
    for k, d in enumerate(luz + [None]):
        if d == 0.0 and t0 is None:
            t0 = k
        elif d != 0.0 and t0 is not None:
            tramos.append((i0 + t0, i0 + k - 1))
            t0 = None
    return tramos, luz


def reforzar_lineas(M, g, lineas):
    """Entre cada línea y la de abajo deja al menos APOYOS_MIN apoyos separados (tramos
    de contacto de 1 mm o más, o pilares nuevos en las columnas de menos luz)."""
    out = []
    minimo = max(1, int(round(1.0 / g.res)))
    for n in range(len(lineas) - 1):
        A, B = lineas[n], lineas[n + 1]
        colA = [i for i in range(g.nx) if any(A[j][i] for j in range(g.ny))]
        colB = [i for i in range(g.nx) if any(B[j][i] for j in range(g.ny))]
        if not colA or not colB:
            continue
        i0, i1 = max(colA[0], colB[0]), min(colA[-1], colB[-1])
        if i1 - i0 < 4:
            continue
        tramos, luz = _contactos(A, B, g, i0, i1)
        buenos = [t for t in tramos if t[1] - t[0] + 1 >= minimo]
        agregados = 0
        # se quiere un apoyo en cada tercio del ancho común; donde no hay, un pilar
        ancho = i1 - i0
        for frac in ((0.25, 0.75) if len(buenos) < APOYOS_MIN else ()):
            c = i0 + int(frac * ancho)
            if any(t[0] - 0.12 * ancho <= c <= t[1] + 0.12 * ancho for t in buenos):
                continue
            ventana = range(max(i0, c - int(0.15 * ancho)), min(i1, c + int(0.15 * ancho)) + 1)
            cand = [(luz[i - i0], abs(i - c), i) for i in ventana if luz[i - i0] is not None]
            if not cand:
                continue
            d, _, i = min(cand)
            if d > 0.0:
                ja = next(j for j in range(g.ny) if A[j][i])
                jb = next(j for j in range(g.ny - 1, -1, -1) if B[j][i])
                x = g.x0 + (i + 0.5) * g.res
                capsula(M, g, (x, g.y0 + (jb - 1.5) * g.res), (x, g.y0 + (ja + 2.5) * g.res), APOYO_ANCHO)
                agregados += 1
                buenos.append((i, i))
        comun_mm = (i1 - i0 + 1) * g.res
        ancho_max = max([(t[1] - t[0] + 1) * g.res for t in tramos if t[1] - t[0] + 1 >= minimo] or [0.0])
        out.append({"lineas": [n + 1, n + 2], "contactos": len([t for t in tramos if t[1] - t[0] + 1 >= minimo]),
                    "agregados": agregados, "apoyos": len(buenos), "contacto_max_mm": round(ancho_max, 1),
                    "ancho_comun_mm": round(comun_mm, 1)})
    return out


def reforzar_finos(S, A, g, ancho=ANCHO_MIN, crecer=REFUERZO):
    """Lo de la pieza más angosto que `ancho` (un trazo fino, la unión entre dos letras que apenas
    se tocan) se engorda `crecer` mm, solo hacia el fondo de afuera: no tapa los huecos de las
    letras. Devuelve cuántas celdas se sumaron."""
    nx, ny, r = g.nx, g.ny, g.res
    rad = ancho / 2 / r
    Din = edt(S, nx, ny, 0, rad + 2)
    nucleo = [bytearray(1 if v > rad * rad else 0 for v in fila) for fila in Din]
    Dn = edt(nucleo, nx, ny, 1, rad + 2)
    fino = [bytearray(1 if (S[j][i] and Dn[j][i] > (rad + 0.5) ** 2) else 0 for i in range(nx)) for j in range(ny)]
    if not any(any(f) for f in fino):
        return 0
    lim = (crecer / r + 0.5) ** 2
    Df = edt(fino, nx, ny, 1, crecer / r + 2)
    n = 0
    for j in range(ny):
        Sj, Aj, Dj = S[j], A[j], Df[j]
        for i in range(nx):
            if not Sj[i] and Aj[i] and Dj[i] <= lim:
                Sj[i] = 1
                n += 1
    return n


def unir(M, g):
    """Une todas las regiones a la más grande con puentes cortos. -> cantidad de puentes."""
    L, n, tam = componentes(M, g.nx, g.ny)
    if n <= 1:
        return 0
    principal = max(range(1, n + 1), key=lambda k: tam[k])
    puentes = 0
    hechas = {principal}
    for _ in range(n - 1):
        # distancia de cada celda a lo ya unido (EDT con la celda más cercana)
        Mu = [bytearray(1 if k in hechas else 0 for k in Lj) for Lj in L]
        # primero cerca (los puentes casi siempre son cortos: la distancia sólo hasta el tope,
        # mucho más rápido); si no hay nada a esa distancia, la distancia entera. Da la misma
        # celda: la más cercana está adentro del tope si alguna lo está.
        mejor = None
        for tope in (12.0 / g.res, None):
            D = edt(Mu, g.nx, g.ny, 1, tope)
            lim = tope * tope if tope else None
            for j in range(g.ny):
                # la primera celda (en orden de fila) con la menor distancia, como celda por celda
                if lim is None:
                    cand = [(d, i, k) for i, (k, d) in enumerate(zip(L[j], D[j])) if k and k not in hechas]
                else:
                    cand = [(d, i, k) for i, (k, d) in enumerate(zip(L[j], D[j])) if d <= lim and k and k not in hechas]
                if cand:
                    d, i, k = min(cand)
                    if mejor is None or d < mejor[0]:
                        mejor = (d, i, j, k)
            if mejor is not None:
                break
        if mejor is None:
            break
        _, i, j, k = mejor
        # la celda de lo unido más cercana a (i, j)
        rad = int(math.sqrt(mejor[0])) + 2
        destino = None
        for jj in range(max(0, j - rad), min(g.ny, j + rad + 1)):
            for ii in range(max(0, i - rad), min(g.nx, i + rad + 1)):
                if L[jj][ii] in hechas:
                    d = (ii - i) ** 2 + (jj - j) ** 2
                    if destino is None or d < destino[0]:
                        destino = (d, ii, jj)
        a = (g.x0 + (i + 0.5) * g.res, g.y0 + (j + 0.5) * g.res)
        b = (g.x0 + (destino[1] + 0.5) * g.res, g.y0 + (destino[2] + 0.5) * g.res)
        # el puente entra un poco en cada lado
        dx, dy = b[0] - a[0], b[1] - a[1]
        Ld = math.hypot(dx, dy) or 1.0
        a = (a[0] - dx / Ld * 1.0, a[1] - dy / Ld * 1.0)
        b = (b[0] + dx / Ld * 1.0, b[1] + dy / Ld * 1.0)
        capsula(M, g, a, b, PUENTE)
        puentes += 1
        # piezas de más de 6 mm: un segundo apoyo, lejos del primero
        celdas = [(ii, jj) for jj in range(g.ny) for ii, kk in enumerate(L[jj]) if kk == k]
        ext = max(max(c[0] for c in celdas) - min(c[0] for c in celdas),
                  max(c[1] for c in celdas) - min(c[1] for c in celdas)) * g.res
        if ext >= 6.0:
            sep = max(6.0, 0.35 * ext) / g.res
            otro = None
            for ii, jj in celdas:
                if (ii - i) ** 2 + (jj - j) ** 2 >= sep * sep:
                    d = D[jj][ii]
                    if otro is None or d < otro[0]:
                        otro = (d, ii, jj)
            if otro and math.sqrt(otro[0]) * g.res <= 3 * math.sqrt(mejor[0]) * g.res + 4.0:
                d2, ii, jj = otro
                rad = int(math.sqrt(d2)) + 2
                dest = None
                for y_ in range(max(0, jj - rad), min(g.ny, jj + rad + 1)):
                    for x_ in range(max(0, ii - rad), min(g.nx, ii + rad + 1)):
                        if L[y_][x_] in hechas:
                            dd = (x_ - ii) ** 2 + (y_ - jj) ** 2
                            if dest is None or dd < dest[0]:
                                dest = (dd, x_, y_)
                if dest:
                    a2 = (g.x0 + (ii + 0.5) * g.res, g.y0 + (jj + 0.5) * g.res)
                    b2 = (g.x0 + (dest[1] + 0.5) * g.res, g.y0 + (dest[2] + 0.5) * g.res)
                    dx, dy = b2[0] - a2[0], b2[1] - a2[1]
                    Ld = math.hypot(dx, dy) or 1.0
                    capsula(M, g, (a2[0] - dx / Ld, a2[1] - dy / Ld), (b2[0] + dx / Ld, b2[1] + dy / Ld), PUENTE)
                    puentes += 1
        hechas.add(k)
    return puentes


# ===========================================================================
# CONTORNOS → sólidos
# ===========================================================================
SUB = 4                 # sub-filas por celda para medir cuánto de cada celda del borde es letra


def _unir_tramos(listas):
    tr = sorted(t for L in listas for t in L)
    out = []
    for a, b in tr:
        if out and a <= out[-1][1]:
            if b > out[-1][1]:
                out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def campo_fino(polys, M, g, tope=8, aparte=()):
    """Como campo(M), pero en las celdas del borde la distancia sale de cuánto de la celda cubren
    los polígonos (medido en SUB sub-filas, con el largo exacto de cada tramo): el borde cae donde
    está la letra y no en la escalera de la grilla. Las letras salen con su curva y los huecos
    chicos (la panza de una "e") con su forma."""
    nx, ny, r = g.nx, g.ny, g.res
    x0 = g.x0
    import bisect
    # lejos del borde basta el signo (el contorno solo cruza entre celdas del borde)
    lejos = tope * r
    f = [[lejos if v else -lejos for v in fila] for fila in M]
    cub_p = g.cubetas(polys)
    cub_a = [g.cubetas([P]) for P in aparte]
    # bordes por fila: buscar tramos solo cerca de donde haya polígonos
    for j in range(ny):
        Mj = M[j]
        arriba = M[j + 1] if j + 1 < ny else None
        abajo = M[j - 1] if j > 0 else None
        borde = [i for i in range(nx)
                 if (i > 0 and Mj[i - 1] != Mj[i]) or (i + 1 < nx and Mj[i + 1] != Mj[i])
                 or (arriba is not None and arriba[i] != Mj[i]) or (abajo is not None and abajo[i] != Mj[i])]
        if not borde:
            continue
        yc = g.y0 + (j + 0.5) * r
        ys = [yc + ((k + 0.5) / SUB - 0.5) * r for k in range(SUB)]
        filas = g.spans(None, ys, cub_p.get(j, []))
        if aparte:                 # los adornos se suman cada uno solo (como en llenar)
            otras = [g.spans(None, ys, ca.get(j, [])) for ca in cub_a]
            filas = [_unir_tramos([fila] + [o_[k] for o_ in otras]) for k, fila in enumerate(filas)]
        inicios = [[a for a, _ in tr] for tr in filas]
        fj = f[j]
        for i in borde:
            ca = x0 + i * r
            cb = ca + r
            cub = 0.0
            for tr, ini in zip(filas, inicios):
                k = bisect.bisect_right(ini, cb) - 1
                while k >= 0:
                    a, b = tr[k]
                    if b <= ca:
                        break
                    cub += min(b, cb) - max(a, ca)
                    k -= 1
            c = cub / (r * SUB)
            v = (c - 0.5) * r
            # el signo lo manda la cobertura; el valor no se aleja de lo que dice la grilla
            fj[i] = v if v != 0 else -1e-6
    return f


def campo(M, g, tope=None):
    """Distancia firmada (mm) desde el borde de la región: + adentro. Con `tope` (celdas), la
    distancia sólo es exacta cerca del borde y lejos queda en ±tope (alcanza para sacar el
    contorno, que es donde vale cero), mucho más rápido."""
    Din = edt(M, g.nx, g.ny, 0, tope)       # adentro: distancia a lo de afuera
    Dout = edt(M, g.nx, g.ny, 1, tope)      # afuera: distancia a lo de adentro
    r = g.res
    raiz = math.sqrt
    if tope is None:
        return [[(raiz(a) - 0.5) * r if m else -(raiz(b) - 0.5) * r for m, a, b in zip(Mj, Ai, Bo)]
                for Mj, Ai, Bo in zip(M, Din, Dout)]
    t2 = float(tope) * tope
    return [[(raiz(a if a < t2 else t2) - 0.5) * r if m else -(raiz(b if b < t2 else t2) - 0.5) * r
             for m, a, b in zip(Mj, Ai, Bo)] for Mj, Ai, Bo in zip(M, Din, Dout)]


def lazos(f, g):
    """Marching squares sólo del borde: lazos cerrados con lo de adentro a la izquierda."""
    nx, ny, r = g.nx, g.ny, g.res
    x0, y0 = g.x0 + 0.5 * r, g.y0 + 0.5 * r
    pts = {}

    def P(key):
        if key not in pts:
            k, i, j = key
            if k == "h":
                a, b = f[j][i], f[j][i + 1]
                t = a / (a - b)
                pts[key] = (x0 + (i + t) * r, y0 + j * r)
            else:
                a, b = f[j][i], f[j + 1][i]
                t = a / (a - b)
                pts[key] = (x0 + i * r, y0 + (j + t) * r)
        return key
    sig = {}
    for j in range(ny - 1):
        fj, fj1 = f[j], f[j + 1]
        for i in range(nx - 1):
            fin = (fj[i] > 0, fj[i + 1] > 0, fj1[i + 1] > 0, fj1[i] > 0)
            if fin[0] == fin[1] == fin[2] == fin[3]:
                continue
            e = (("h", i, j), ("v", i + 1, j), ("h", i, j + 1), ("v", i, j))
            silla = fin == (True, False, True, False) or fin == (False, True, False, True)
            if silla and not (fj[i] + fj[i + 1] + fj1[i + 1] + fj1[i] > 0):
                for k in (0, 1, 2, 3):
                    if fin[k]:
                        sig[P(e[k])] = P(e[(k - 1) % 4])
                continue
            # recorre el borde de la celda (antihorario) y une las aristas cortadas
            poly = []
            for k in range(4):
                if fin[k]:
                    poly.append(None)
                if fin[k] != fin[(k + 1) % 4]:
                    poly.append(e[k])
            m = len(poly)
            for k in range(m):
                a_, b_ = poly[k], poly[(k + 1) % m]
                if a_ is not None and b_ is not None:
                    sig[P(a_)] = P(b_)
    out = []
    vistos = set()
    for k0 in list(sig):
        if k0 in vistos:
            continue
        lazo = []
        k = k0
        while k not in vistos and k in sig:
            vistos.add(k)
            lazo.append(pts[k])
            k = sig[k]
        if len(lazo) >= 3:
            out.append(lazo)
    return out


def _area(P):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))


def _suave(P, vueltas=2):
    """Suaviza un lazo sin achicarlo (Taubin: un paso hacia adentro y otro hacia afuera):
    saca el "escalón" de la grilla y las curvas de las letras quedan redondas."""
    n = len(P)
    if n < 8:
        return P
    for _ in range(vueltas):
        for k in (0.5, -0.53):
            P = [(x + k * ((P[i - 1][0] + P[(i + 1) % n][0]) * 0.5 - x),
                  y + k * ((P[i - 1][1] + P[(i + 1) % n][1]) * 0.5 - y)) for i, (x, y) in enumerate(P)]
    return P


def _simplificar(P, eps):
    """Douglas–Peucker en un lazo cerrado."""
    if len(P) < 8:
        return P
    # partir en el punto más lejano del primero
    far = max(range(len(P)), key=lambda i: (P[i][0] - P[0][0]) ** 2 + (P[i][1] - P[0][1]) ** 2)

    def dp(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-12
        imax, dmax = 0, -1.0
        for i in range(1, len(pts) - 1):
            d = abs(dy * (pts[i][0] - a[0]) - dx * (pts[i][1] - a[1])) / L
            if d > dmax:
                imax, dmax = i, d
        if dmax <= eps:
            return [a, b]
        return dp(pts[:imax + 1])[:-1] + dp(pts[imax:])
    A = dp(P[:far + 1])
    B = dp(P[far:] + [P[0]])
    out = A[:-1] + B[:-1]
    return out if len(out) >= 3 else P


def _dentro(p, P):
    x, y = p
    c = False
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            c = not c
    return c


def extruir(lazos_, z0, z1):
    """Lazos (afuera antihorario, agujeros horario) → sólidos cerrados entre z0 y z1."""
    from eden_floor import earcut
    afuera = [P for P in lazos_ if _area(P) > 0]
    agujeros = [P for P in lazos_ if _area(P) < 0]
    grupos = [[P, []] for P in sorted(afuera, key=_area)]
    for H in agujeros:
        for G in grupos:                       # el contorno más chico que lo contiene
            if _dentro(H[0], G[0]):
                G[1].append(H)
                break
    V, F = [], []
    for P, hs in grupos:
        idx0 = len(V)
        todos = [P] + hs
        base = []
        for L in todos:
            i0 = len(V)
            V.extend((x, y, z0) for x, y in L)
            V.extend((x, y, z1) for x, y in L)
            base.append((L, i0))
        n0 = len(P)
        tris = earcut(list(P), list(range(idx0, idx0 + n0)),
                      [(list(L), list(range(i0, i0 + len(L)))) for L, i0 in base[1:]])
        for a, b, c in tris:
            F.append((a, c, b))                                # abajo
            F.append((a + _desfase(base, a), b + _desfase(base, b), c + _desfase(base, c)))  # arriba
        for L, i0 in base:
            n = len(L)
            for k in range(n):
                q = (k + 1) % n
                a, b = i0 + k, i0 + q
                F.append((a, b, b + n))
                F.append((a, b + n, a + n))
    return V, F


def _desfase(base, idx):
    """Índice del vértice de arriba que corresponde al de abajo idx."""
    for L, i0 in base:
        if i0 <= idx < i0 + len(L):
            return len(L)
    raise IndexError(idx)


def palito(x, y_arriba, largo, ancho, z0, z1, punta=12.0):
    """Palito con punta (pentágono extruido), de y_arriba hacia abajo."""
    h = ancho / 2.0
    yb = y_arriba - largo
    P = [(x - h, y_arriba), (x - h, yb + punta), (x, yb), (x + h, yb + punta), (x + h, y_arriba)]
    if _area(P) < 0:
        P = P[::-1]
    return extruir([P], z0, z1)


# ===========================================================================
# HUECOS DE LAS LETRAS (la panza de la a, el ojo de la e): el contorno no los tapa
# ===========================================================================
def afuera(M, g):
    """1 en el fondo que llega al borde de la grilla (4 vecinos); el resto del fondo son
    huecos encerrados por las letras. Por tramos vacíos de cada fila (unidos con los de la
    fila de arriba que se tocan de costado): mismo resultado que rellenar celda por celda."""
    nx, ny = g.nx, g.ny
    tramos, por_fila = [], []
    for j in range(ny):
        fila = M[j]
        b = bytes(fila).translate(_UNO) if isinstance(fila, (bytes, bytearray)) else \
            bytes(1 if x else 0 for x in fila)
        estos = []
        i = b.find(0)
        while i >= 0:
            e = b.find(1, i)
            if e < 0:
                e = nx
            estos.append(len(tramos))
            tramos.append((j, i, e))
            i = b.find(0, e)
        por_fila.append(estos)
    padre = list(range(len(tramos)))

    def raiz(t):
        while padre[t] != t:
            padre[t] = padre[padre[t]]
            t = padre[t]
        return t

    for j in range(1, ny):
        arriba, estos = por_fila[j - 1], por_fila[j]
        k = 0
        for t in estos:
            _, i0, i1 = tramos[t]
            while k < len(arriba) and tramos[arriba[k]][2] <= i0:
                k += 1
            m = k
            while m < len(arriba) and tramos[arriba[m]][1] < i1:
                a, c = raiz(arriba[m]), raiz(t)
                if a != c:
                    padre[c] = a
                m += 1
    borde = set()
    for t, (j, i0, i1) in enumerate(tramos):
        if j == 0 or j == ny - 1 or i0 == 0 or i1 == nx:
            borde.add(raiz(t))
    A = [bytearray(nx) for _ in range(ny)]
    for t, (j, i0, i1) in enumerate(tramos):
        if raiz(t) in borde:
            A[j][i0:i1] = b"\x01" * (i1 - i0)
    return A


def engordar(T, g, c, cierre=CIERRE, A=None, H=None):
    """Contorno de c mm alrededor de las letras: cierra primero las luces entre letras
    (cierre morfológico) para unirlas sin engordarlas de más; los huecos de las letras
    quedan abiertos."""
    if c <= 0:
        return [bytearray(f) for f in T]
    r = g.res
    lim = ((c + cierre) / r + 0.5) ** 2
    D = edt(T, g.nx, g.ny, 1, math.sqrt(lim) + 2)
    G = [bytearray(1 if D[j][i] <= lim else 0 for i in range(g.nx)) for j in range(g.ny)]
    E = edt(G, g.nx, g.ny, 0, cierre / r + 2)   # se le saca el cierre de vuelta
    lim2 = (cierre / r) ** 2
    A = afuera(T, g) if A is None else A
    # las panzas casi cerradas de las letras (la "e", la "l" de las cursivas, que se abren por un
    # hilito) no se rellenan: se busca qué queda encerrado si se cierra esa boca y ahí no se engorda
    H = panzas(T, g) if H is None else H
    S = [bytearray(1 if (T[j][i] or (E[j][i] > lim2 and A[j][i] and not H[j][i])) else 0 for i in range(g.nx))
         for j in range(g.ny)]
    return S


BOCA = 0.6              # mm: la boca más ancha de una panza de letra que se considera "casi cerrada"
PANZA_MIN = 0.15        # mm²: lo más chico que se cuida como panza


def panzas(T, g, boca=BOCA):
    """Fondo que queda encerrado por las letras si se cierran las bocas de hasta `boca` mm (las
    panzas de una "e" cursiva): esas celdas, sin las bocas mismas."""
    nx, ny, r = g.nx, g.ny, g.res
    rad = boca / 2 / r
    D = edt(T, nx, ny, 1, rad + 2)
    G = [bytearray(1 if v <= (rad + 0.5) ** 2 else 0 for v in fila) for fila in D]
    E = edt(G, nx, ny, 0, rad + 2)
    C = [bytearray(1 if (T[j][i] or E[j][i] > (rad + 0.5) ** 2) else 0 for i in range(nx)) for j in range(ny)]
    Ac = afuera(C, g)
    H = [bytearray(1 if (not C[j][i] and not Ac[j][i]) else 0 for i in range(nx)) for j in range(ny)]
    L, n, tam = componentes(H, nx, ny)
    minimo = PANZA_MIN / (r * r)
    for j in range(ny):
        Hj, Lj = H[j], L[j]
        for i in range(nx):
            if Hj[i] and tam[Lj[i]] < minimo:
                Hj[i] = 0
    return H


def huecos_abiertos(T, S, g, A=None):
    """Cuántos huecos de las letras (de 0,5 mm² o más) siguen abiertos en la pieza S, y
    cuántos hay."""
    A = afuera(T, g) if A is None else A
    H = [bytearray(1 if (not T[j][i] and not A[j][i]) else 0 for i in range(g.nx)) for j in range(g.ny)]
    L, n, tam = componentes(H, g.nx, g.ny)
    minimo = 0.5 / (g.res * g.res)
    total = abiertos = 0
    vistos = set()
    for j in range(g.ny):
        for i in range(g.nx):
            k = L[j][i]
            if k and k not in vistos:
                vistos.add(k)
                if tam[k] >= minimo:
                    total += 1
    abiertos_k = set()
    for j in range(g.ny):
        for i in range(g.nx):
            k = L[j][i]
            if k and tam[k] >= minimo and not S[j][i]:
                abiertos_k.add(k)
    abiertos = len(abiertos_k)
    return abiertos, total


# ===========================================================================
# TODO JUNTO
# ===========================================================================
COLORES = [("simple", "Un color"),
           ("doble", "Dos colores · dos alturas (cambio de filamento a mano)"),
           ("ams", "Dos colores · misma altura (AMS / multicolor)")]
ESTILOS = COLORES
ESTILOS_NUM = [("lleno", "Solo el número"), ("estrellas", "Con estrellas"),
               ("corazones", "Con corazones"), ("corona", "Con corona"), ("anios", "Con «años»")]
DEFECTO_NUM = {"numero": "1", "fuente": "luckiest_guy", "estilo": "estrellas", "alto": 60.0,
               "palitos": 1}
LIMITES_NUM = {"alto": (30.0, 120.0), "cifras": 3}


def opciones(o):
    o = dict(DEFECTO, **(o or {}))
    ls = o.get("lineas") or []
    if not isinstance(ls, list) or not ls:
        raise ValueError("Escribí al menos una línea de texto")
    if len(ls) > LIMITES["lineas"]:
        raise ValueError("El topper puede tener hasta %d líneas" % LIMITES["lineas"])
    lineas = []
    for L in ls:
        L = dict(L) if isinstance(L, dict) else {"texto": str(L)}
        if L.get("fuente") and L["fuente"] not in IDS:
            raise ValueError("Tipografía desconocida: %s" % L["fuente"])
        if len(str(L.get("texto") or "").strip()) > LIMITES["caracteres"]:
            raise ValueError("Cada línea puede tener hasta %d letras" % LIMITES["caracteres"])
        lineas.append(L)
    o["lineas"] = lineas
    _comunes(o)
    if o.get("marco") not in [m for m, _ in MARCOS]:
        raise ValueError("marco desconocido: %s" % o.get("marco"))
    if o.get("adorno") not in [a for a, _ in ADORNOS]:
        raise ValueError("Adorno desconocido: %s" % o.get("adorno"))
    return o


def _comunes(o):
    for k in ("ancho", "contorno", "grosor", "letras", "largo"):
        o[k] = _f(o.get(k), DEFECTO[k], *LIMITES[k])
    o["palitos"] = int(_f(o.get("palitos"), 2, *LIMITES["palitos"]))
    if o.get("estilo") not in [e for e, _ in COLORES]:
        raise ValueError("estilo desconocido: %s" % o.get("estilo"))
    if o["estilo"] != "simple":
        o["contorno"] = max(o["contorno"], 2.0)     # la base tiene que asomar alrededor
    if o["estilo"] == "ams":                        # las letras de color: las últimas capas
        o["letras"] = min(o["letras"], o["grosor"] - 0.8)
    o["calidad"] = o.get("calidad") if o.get("calidad") in ("preview", "normal") else "preview"


def opciones_numero(opts):
    """El número de años: lo propio en opts["numero"]; contorno, grosor, colores y largo
    de los palitos, los del topper."""
    base = dict(DEFECTO, **(opts or {}))
    n = dict(DEFECTO_NUM, **(base.get("numero") or {}))
    o = {k: base.get(k) for k in ("contorno", "grosor", "letras", "largo", "estilo", "calidad", "ancho")}
    o["lineas"] = []
    txt = "".join(str(n.get("numero") or "").split())
    if not txt.isdigit() or not 1 <= len(txt) <= LIMITES_NUM["cifras"]:
        raise ValueError("Poné los años con números (1 a %d cifras)" % LIMITES_NUM["cifras"])
    o["numero"] = txt
    if n.get("fuente") not in IDS:
        raise ValueError("Tipografía desconocida: %s" % n.get("fuente"))
    o["fuente"] = n["fuente"]
    if n.get("estilo") not in [e for e, _ in ESTILOS_NUM]:
        raise ValueError("estilo de número desconocido: %s" % n.get("estilo"))
    o["deco"] = n["estilo"]
    o["alto"] = _f(n.get("alto"), DEFECTO_NUM["alto"], *LIMITES_NUM["alto"])
    o["palitos"] = n.get("palitos", 1)
    _comunes(o)
    return o


def _pieza(polys, grupos, mpoly, o, ext, nombres=("TOPPER", "LETRAS"), extra=()):
    """Lo común del topper y del número: grilla, contorno (sin tapar los huecos), marco,
    apoyos entre líneas, puentes, contornos suaves, palitos y las partes de color."""
    res = RES_VISTA if o["calidad"] == "preview" else RES_ARCHIVO
    pad = o["contorno"] + CIERRE + MARCO_ANCHO + 3.0
    g = Grilla(ext[0] - pad, ext[1] - pad, ext[2] + pad, ext[3] + pad, res)
    T = g.llenar(polys)
    for P in extra:            # cada adorno se suma solo: encimado a una letra no le abre un hueco
        g.llenar([P], T)
    fondo = afuera(T, g)
    H = panzas(T, g)
    S = engordar(T, g, o["contorno"], A=fondo, H=H)
    # el fondo donde se puede crecer: el de afuera sin las panzas de las letras
    libre = [bytearray(1 if (a and not h) else 0 for a, h in zip(fa, fh)) for fa, fh in zip(fondo, H)]
    if mpoly:
        A = g.llenar([mpoly])
        lim = (MARCO_ANCHO / res + 0.5) ** 2
        Da = edt(A, g.nx, g.ny, 1, math.sqrt(lim) + 2)
        for j in range(g.ny):
            Sj, Aj, Dj = S[j], A[j], Da[j]
            for i in range(g.nx):
                if not Aj[i] and Dj[i] <= lim:
                    Sj[i] = 1
    # cada línea con la de abajo: al menos dos apoyos separados (no un solo puntito)
    lineas_m = []
    if len(grupos) > 1:
        for G in grupos:
            Li = g.llenar(G)
            if o["contorno"] > 0:
                lim = (o["contorno"] / res + 0.5) ** 2
                Dl = edt(Li, g.nx, g.ny, 1, math.sqrt(lim) + 2)
                Li = [bytearray(1 if Dl[j][i] <= lim else 0 for i in range(g.nx)) for j in range(g.ny)]
            lineas_m.append(Li)
    apoyos = reforzar_lineas(S, g, lineas_m)
    puentes = unir(S, g)
    finos = reforzar_finos(S, libre, g)
    # lejos del borde alcanza el signo: todas las celdas del borde se miden abajo
    lejos = 8 * g.res
    f = [[lejos if v else -lejos for v in fila] for fila in S]
    # donde el borde de la pieza es el de las letras (los huecos de las letras, o sin contorno),
    # sale de la letra misma, medido adentro de cada celda: curva exacta y huecos chicos abiertos
    fl = campo_fino(polys, T, g, tope=8, aparte=extra)
    # el resto del borde (el contorno engordado) sale de la grilla: se le saca la escalera
    # promediando la pieza alrededor de cada celda del borde (gaussiana 5×5), y donde el borde es
    # el de las letras se usa la letra misma
    W5 = (1, 4, 6, 4, 1)
    for j in range(2, g.ny - 2):
        Sj, Tj = S[j], T[j]
        Sa, Sb = S[j - 1], S[j + 1]
        fj, flj = f[j], fl[j]
        filas5 = (S[j - 2], Sa, Sj, Sb, S[j + 2])
        filasT = (T[j - 2], T[j - 1], Tj, T[j + 1], T[j + 2])
        for i in range(2, g.nx - 2):
            v = Sj[i]
            if Sj[i - 1] == v and Sj[i + 1] == v and Sa[i] == v and Sb[i] == v:
                continue                                      # no es borde
            igual = all(Fs[i + d] == Ft[i + d] for Fs, Ft in zip(filas5[1:4], filasT[1:4]) for d in (-1, 0, 1))
            if igual:
                fj[i] = flj[i]
                continue
            acc = 0
            for wy, F_ in zip(W5, filas5):
                acc += wy * (F_[i - 2] + 4 * F_[i - 1] + 6 * F_[i] + 4 * F_[i + 1] + F_[i + 2])
            m = acc / 256.0 - 0.5
            # el signo no cambia (la pieza es la que es: no se abren ni cierran uniones), solo dónde cae el borde
            fj[i] = (m if (m > 0) == bool(v) else (1e-3 if v else -1e-3)) * g.res * 2.2
    eps = 0.02 if o["calidad"] == "normal" else 0.03
    # el suavizado solo en lo que sale de la grilla (el contorno engordado); las letras ya son exactas
    lz = [_simplificar(P, eps) for P in lazos(f, g)]
    # afuera: lo de menos de 0,3 mm² (polvo); huecos: se quedan desde 0,08 mm² (la panza de una "e")
    lz = [P for P in lz if (_area(P) > 0.3 if _area(P) > 0 else -_area(P) > 0.08)]
    huecos_pieza = sum(1 for P in lz if _area(P) < 0)
    z1 = o["grosor"]
    ams = o["estilo"] == "ams"
    zc = z1 - o["letras"] if ams else z1           # hasta dónde va la base entera
    Vb, Fb = extruir(lz, 0.0, zc)
    palos = _palitos(S, g, o, ext)
    for p in palos:
        V, F = palito(p["x"], p["arriba"], p["arriba"] - p["punta"], ANCHO_PALITO, 0.0, z1)
        p.pop("_", None)
        off = len(Vb)
        Vb.extend(V)
        Fb.extend((a + off, b + off, c + off) for a, b, c in F)
    piezas = []
    if o["estilo"] != "simple":
        # al ras (AMS) las letras y el anillo que las rodea comparten el borde: sin suavizar,
        # así calzan justo (y el anillo, que puede ser finito entre letras, no se cruza)
        ll = [_simplificar(P, eps) for P in lazos(fl, g)]
        ll = [P for P in ll if (_area(P) > 0.2 if _area(P) > 0 else -_area(P) > 0.08)]
        if ams:
            # el borde (la base sin las letras) completa las últimas capas, al ras de las
            # letras: su distancia firmada es min(adentro de la pieza, afuera de las letras),
            # así el borde de cada letra cae justo donde el de la parte de las letras
            fr = [[min(a, -b) for a, b in zip(fa, fb)] for fa, fb in zip(f, fl)]
            lr = [_simplificar(P, eps) for P in lazos(fr, g)]
            lr = [P for P in lr if (_area(P) > 0.2 if _area(P) > 0 else -_area(P) > 0.08)]
            Vr, Fr = extruir(lr, zc - 0.01, z1)
            off = len(Vb)
            Vb.extend(Vr)
            Fb.extend((a + off, b + off, c + off) for a, b, c in Fr)
            Vl, Fl = extruir(ll, zc, z1)
        else:
            Vl, Fl = extruir(ll, z1 - 0.01, z1 + o["letras"])
        piezas = [(nombres[0], Vb, Fb), (nombres[1], Vl, Fl)]
    else:
        piezas = [(nombres[0], Vb, Fb)]
    xs_ = [v[0] for _, V, _ in piezas for v in V]
    ys_ = [v[1] for _, V, _ in piezas for v in V]
    zs_ = [v[2] for _, V, _ in piezas for v in V]
    abiertos, huecos = huecos_abiertos(T, S, g, fondo)
    rep = {"estilo": o["estilo"], "palitos": len(palos),
           "puentes": puentes + sum(a["agregados"] for a in apoyos),
           "apoyos": apoyos, "contorno_mm": o["contorno"], "grosor_mm": z1,
           "letras_mm": o["letras"] if o["estilo"] != "simple" else 0.0,
           "cambio_mm": round(z1, 2) if o["estilo"] == "doble" else None,
           "capa_color_mm": round(o["letras"], 2) if ams else None,
           "huecos": huecos, "huecos_abiertos": abiertos, "reforzados_mm2": round(finos * res * res, 1), "huecos_pieza": huecos_pieza,
           "medidas_mm": [round(max(xs_) - min(xs_), 1), round(max(ys_) - min(ys_), 1),
                          round(max(zs_) - min(zs_), 2)],
           "triangulos": sum(len(F) for _, _, F in piezas), "res_mm": res, "palos": palos}
    return {"piezas": piezas, "reporte": rep, "grilla": g, "region": S, "letras": T}


def _palitos(S, g, o, ext):
    """Los palitos bajan todos hasta la misma punta: `largo` mm por debajo de lo más bajo
    de la pieza. Se clavan en material macizo cerca de abajo (en un corazón, cerca de la
    punta; no en los costados, que quedan altos)."""
    res = g.res
    jmin = next(j for j in range(g.ny) if any(S[j]))
    jmax = max(j for j in range(g.ny) if any(S[j]))
    ymin = g.y0 + jmin * res
    tope = max(8.0, 0.2 * (jmax - jmin) * res)       # cuánto más arriba puede arrancar uno
    cols = [i for i in range(g.nx) if any(S[j][i] for j in range(g.ny))]
    W = (cols[-1] - cols[0]) * res
    centro = g.x0 + (cols[0] + cols[-1] + 1) * 0.5 * res
    n = int(o["palitos"])
    xs = [centro] if n == 1 else [centro - 0.3 * W, centro + 0.3 * W]
    out = []
    for x in xs:
        elegido = None
        for _ in range(14):
            i0 = int((x - g.x0) / res)
            mejor = None
            for i in range(max(0, i0 - int(8 / res)), min(g.nx, i0 + int(8 / res) + 1)):
                j = next((jj for jj in range(jmin, g.ny) if S[jj][i]), None)
                if j is None or (j - jmin) * res > tope:
                    continue
                run = 0
                while j + run < g.ny and S[j + run][i]:
                    run += 1
                maciza = min(run * res, 6.0)
                clave = (-round(maciza, 1), abs(i - i0))
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, i, j, maciza)
            if mejor and mejor[3] >= 1.6:
                elegido = mejor
                break
            elegido = elegido or mejor
            x = centro + (x - centro) * 0.82        # más cerca del centro (la punta del corazón)
        if elegido is None:
            # letras cursivas con la parte de abajo lejos del centro: el punto más bajo que
            # haya en cualquier columna (el palito igual baja hasta la misma punta)
            for i in range(g.nx):
                xi = g.x0 + (i + 0.5) * res
                if n == 2 and (xi - centro) * (x - centro) < 0:
                    continue                          # con dos palitos, cada uno de su lado
                j = next((jj for jj in range(jmin, g.ny) if S[jj][i]), None)
                if j is None:
                    continue
                run = 0
                while j + run < g.ny and S[j + run][i]:
                    run += 1
                maciza = min(run * res, 6.0)
                clave = (j, -round(maciza, 1), abs(xi - x))
                if elegido is None or clave < elegido[0]:
                    elegido = (clave, i, j, maciza)
        if elegido is None:
            raise ValueError("No encontré dónde clavar el palito")
        _, i, j, maciza = elegido
        x = g.x0 + (i + 0.5) * res
        y_low = g.y0 + j * res + 0.1
        meter = max(1.0, maciza - 0.4)
        out.append({"x": round(x, 3), "arriba": round(y_low + meter, 3),
                    "punta": round(ymin - o["largo"], 3), "adentro_mm": round(meter, 2),
                    "desde_abajo_mm": round(y_low - ymin, 2)})
    return out


def construir(opts):
    o = opciones(opts)

    def armar(ancho_txt):
        polys, info_lineas, caja, grupos = maquetar(o["lineas"], ancho_txt, True)
        mpoly = marco(o["marco"], caja)
        deco = adornos(o["adorno"], polys, caja, mpoly)
        pts = [p for P in polys + deco for p in P] + (list(mpoly) if mpoly else [])
        ext = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
        return polys, info_lineas, caja, grupos, mpoly, deco, ext

    ancho_txt = o["ancho"]
    polys, info_lineas, caja, grupos, mpoly, deco, ext = armar(ancho_txt)
    for _ in range(6):                         # con marco o adorno, el ancho pedido es el de todo
        if not mpoly and not deco:
            break
        wf = ext[2] - ext[0] + (2 * MARCO_ANCHO if mpoly else 0.0) + 1.0
        if wf <= o["ancho"]:
            break
        ancho_txt *= o["ancho"] / wf
        polys, info_lineas, caja, grupos, mpoly, deco, ext = armar(ancho_txt)
    # el adorno va con las letras (en dos colores sale de su color); si queda suelto, lo
    # une un puente como a una tilde
    r = _pieza(polys, grupos, mpoly, o, ext, extra=deco)
    r["reporte"].update({"lineas": info_lineas, "marco": o["marco"], "adorno": o["adorno"],
                         "adorno_polys": len(deco)})
    r["adorno"] = deco
    return r


# ----------------------------------------------------------------- número de años
def estrella(cx, cy, R, puntas=5, adentro=0.45, giro=0.0):
    out = []
    for k in range(2 * puntas):
        a = math.pi / 2 + giro + k * math.pi / puntas
        r = R if k % 2 == 0 else R * adentro
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def corazoncito(cx, cy, R, n=72):
    out = []
    for k in range(n):
        t = TAU * k / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        out.append((cx + x * R / 16.0, cy + (y + 2.5) * R / 16.0))
    return out


def circulo(cx, cy, R, n=40):
    return [(cx + R * math.cos(TAU * k / n), cy + R * math.sin(TAU * k / n)) for k in range(n)]


def corona(cx, yb, w, h):
    """Corona de tres puntas con bolitas, apoyada en yb."""
    a = w / 2.0
    P = [(cx - a, yb), (cx + a, yb), (cx + a, yb + h), (cx + a * 0.5, yb + 0.5 * h),
         (cx, yb + h * 1.05), (cx - a * 0.5, yb + 0.5 * h), (cx - a, yb + h)]
    bol = [circulo(cx - a, yb + h, 0.13 * h), circulo(cx, yb + h * 1.05, 0.15 * h),
           circulo(cx + a, yb + h, 0.13 * h)]
    return [P] + bol


def construir_numero(opts):
    o = opciones_numero(opts)
    t, err = mate_fuentes.limpiar(o["numero"], o["fuente"])
    if err:
        raise ValueError(err)
    P = mate_fuentes.contornos(t, o["fuente"])
    pts = [p for Q in P for p in Q]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    s = o["alto"] / (y1 - y0)
    cx = (x0 + x1) / 2.0
    dig = [[((x - cx) * s, (y - y0) * s) for x, y in Q] for Q in P]
    w, h = (x1 - x0) * s, o["alto"]
    X0, X1 = -w / 2.0, w / 2.0
    deco, grupos = [], None
    bordes = [p for Q in dig for p in Q]

    def pegar(x, y, R):
        """Corre el adorno hacia el número hasta que lo pise (no queda colgando)."""
        q = min(bordes, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
        d = math.hypot(x - q[0], y - q[1])
        if d <= 0.55 * R:
            return x, y
        k = 0.55 * R / d
        return q[0] + (x - q[0]) * k, q[1] + (y - q[1]) * k
    lugares = [(X1 + 0.05 * h, 0.9 * h, 0.2 * h, 0.15), (X0 - 0.05 * h, 0.62 * h, 0.14 * h, -0.2),
               (X1 + 0.08 * h, 0.28 * h, 0.11 * h, 0.3)]
    if o["deco"] == "estrellas":
        for x, y, R, gi in lugares:
            x, y = pegar(x, y, R)
            deco.append(estrella(x, y, R, giro=gi))
    elif o["deco"] == "corazones":
        for x, y, R, _ in lugares:
            x, y = pegar(x, y, R)
            deco.append(corazoncito(x, y, R))
    elif o["deco"] == "corona":
        cw = max(0.78 * w, 0.6 * h)
        deco = corona(0.0, 0.97 * h, cw, 0.36 * h)
    polys = dig + deco
    if o["deco"] == "anios":
        A = mate_fuentes.contornos("años", "great_vibes")
        apts = [p for Q in A for p in Q]
        ax0, ax1 = min(p[0] for p in apts), max(p[0] for p in apts)
        ay0, ay1 = min(p[1] for p in apts), max(p[1] for p in apts)
        sa = max(1.15 * w, 1.1 * h) / (ax1 - ax0)
        acx = (ax0 + ax1) / 2.0
        anios = [[((x - acx) * sa, (y - ay1) * sa) for x, y in Q] for Q in A]
        sube = _subir(polys, anios, 0.0, min(h, (ay1 - ay0) * sa))
        anios = [[(x, y + sube) for x, y in Q] for Q in anios]
        grupos = [polys, anios]
        polys = polys + anios
    allp = [p for Q in polys for p in Q]
    ext = [min(p[0] for p in allp), min(p[1] for p in allp), max(p[0] for p in allp), max(p[1] for p in allp)]
    r = _pieza(polys, grupos or [polys], None, o, ext, ("NUMERO", "NUMERO_LETRAS"))
    r["reporte"].update({"numero": o["numero"], "fuente": o["fuente"], "deco": o["deco"],
                         "alto_mm": round(h, 1)})
    return r
