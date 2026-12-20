# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Muestras de las tipografías del topper: un SVG por fuente con la palabra «Feliz», dibujada con
los mismos contornos que usa el motor (engine/mate_fuentes.py). Las usa el selector visual de
tipografías de topper.html. Uso: python tools/muestras_fuentes.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "engine"))

import mate_fuentes  # noqa: E402
import topper_core  # noqa: E402

PALABRA = "Feliz"
DESTINO = os.path.join(RAIZ, "web", "assets", "toppers", "fuentes")


def simplificar(pts, tol):
    """Douglas-Peucker: saca los puntos que se apartan menos de `tol` de la recta."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    dx, dy = bx - ax, by - ay
    n = (dx * dx + dy * dy) ** 0.5 or 1e-9
    peor, i = 0.0, 0
    for k in range(1, len(pts) - 1):
        d = abs(dy * (pts[k][0] - ax) - dx * (pts[k][1] - ay)) / n
        if d > peor:
            peor, i = d, k
    if peor <= tol:
        return [pts[0], pts[-1]]
    return simplificar(pts[:i + 1], tol)[:-1] + simplificar(pts[i:], tol)


def svg(fid):
    polys = mate_fuentes.contornos(PALABRA, fid)
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    m = 0.06 * (y1 - y0)
    w, h = x1 - x0 + 2 * m, y1 - y0 + 2 * m
    k = 60.0 / h                                     # 60 unidades de alto alcanzan para una muestra
    caminos = []
    for p in polys:
        pts, ult = [], None
        for x, y in p:
            q = (round((x - x0 + m) * k, 1), round((y1 - y + m) * k, 1))
            if ult is None or abs(q[0] - ult[0]) + abs(q[1] - ult[1]) >= 0.5:
                pts.append(q)
                ult = q
        mitad = len(pts) // 2                         # en dos tramos: el contorno es cerrado
        pts = simplificar(pts[:mitad + 1], 0.12)[:-1] + simplificar(pts[mitad:], 0.12)
        if len(pts) >= 3:
            caminos.append("M" + " ".join("%g %g" % q for q in pts) + "Z")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g"><path fill="#1b1b1b" d="%s"/></svg>\n'
            % (round(w * k, 1), round(h * k, 1), "".join(caminos)))


def main():
    os.makedirs(DESTINO, exist_ok=True)
    for fid, _ in topper_core.FUENTES:
        with open(os.path.join(DESTINO, fid + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg(fid))
    print("%d muestras en %s" % (len(topper_core.FUENTES), DESTINO))


if __name__ == "__main__":
    main()
