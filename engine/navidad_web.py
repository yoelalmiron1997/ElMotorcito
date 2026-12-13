# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""
BOLITAS DE NAVIDAD — Puente entre el motor y la página web (navidad.html)
=========================================================================
    info()                  -> tipografías, motivos, colores, impresoras y límites
    build(opts)             -> la bolita de opts["ver"], armada y colgada, + el plan de la tanda
    build_placa(opts)       -> la placa opts["placa"] entera, en posición de impresión
    export_3mf(opts)        -> (nombre, bytes)  un objeto por mitad; varias placas → ZIP
    export_stl(opts)        -> (nombre, bytes)  ZIP con un STL por pieza distinta (y el relieve aparte)
    cotizar(opts)           -> piezas medidas para el cotizador
"""
import io
import time
import zipfile

import cotizador
import llavero_web as lw
import navidad_core as nc

VERSION = nc.VERSION
LICENSE_NOTE = lw.LICENSE_NOTE
_pack, _stl, _3mf, _limpio = lw._pack, lw._stl, lw._3mf, lw._limpio
NOTA_ENCASTRE = ("El encastre se probó en una impresión con holgura de 0,20 mm. "
                 "Cada impresora es distinta: hacé una antes de toda la tanda.")


def info():
    return {"motor": VERSION,
            "fuentes": [{"id": f, "nombre": n} for f, n in nc.FUENTES],
            "motivos": [{"id": k, "nombre": n} for k, n in nc.MOTIVOS],
            "colores": [{"id": k, "nombre": n} for k, n in nc.COLORES],
            "impresoras": [{"id": k, "nombre": n, "cama": c} for k, n, c in nc.IMPRESORAS],
            "defecto": dict(nc.DEFECTO),
            "limites": {k: (list(v) if isinstance(v, tuple) else v) for k, v in nc.LIMITES.items()},
            "license": LICENSE_NOTE}


def _total(o):
    return sum(c for _, _, c in o["lista"])


def _sku(o):
    lista, total = o["lista"], _total(o)
    if len(lista) == 1:
        return "Bolita-%s%s" % (_limpio(lista[0][0]), "-x%d" % total if total > 1 else "")
    return "Bolitas-%d-nombres-x%d" % (len(lista), total)


def _indice(opts, clave, largo):
    try:
        k = int((opts or {}).get(clave) or 0)
    except (TypeError, ValueError):
        k = 0
    return max(0, min(largo - 1, k))


def _por_nombre(lista, placas):
    """Cuántas bolitas (frentes) de cada nombre van y en qué placa."""
    out = [{"nombre": n, "cantidad": c, "placas": [0] * len(placas)} for n, _, c in lista]
    for i, placa in enumerate(placas):
        for e in placa:
            if e["pieza"] == "frente":
                out[e["k"]]["placas"][i] += 1
    return out


def _invalido(e, t0):
    return {"summary": {"valid": False, "errors": [str(e)], "warnings": [], "sku": "—",
                        "seconds": round(time.time() - t0, 2)}, "parts": []}


def build(opts):
    t0 = time.time()
    try:
        o = nc.opciones(opts)
        plan = nc.plan_rapido(o)
    except ValueError as e:
        return _invalido(e, t0)
    k = _indice(opts, "ver", len(o["lista"]))
    nombre, texto, cantidad = o["lista"][k]
    f = nc.frente(texto, o)
    piezas = nc.armada(f, nc.dorso(o), o)
    parts = []
    for parte, V, F in piezas:
        pos, idx = _pack(V, F)
        parts.append({"name": parte, "positions": pos, "indices": idx, "vertices": len(V), "triangles": len(F)})
    ejes = [[v[i] for _, V, _ in piezas for v in V] for i in (0, 2, 1)]          # ancho, alto, fondo
    return {"summary": {
        "valid": True, "errors": [], "warnings": plan["avisos"], "sku": _sku(o), "motor": VERSION, "ver": k,
        "total": _total(o), "mitades": 2 * _total(o), "distintos": len(o["lista"]),
        # acá la bolita sin texto va como se escribe (un guion): la página rearma la lista con esto
        "nombres": [{"nombre": t or nc.GUIONES[0], "cantidad": c} for _, t, c in o["lista"]],
        "por_nombre": _por_nombre(o["lista"], plan["placas"]), "placas": plan["placas"], "cama_mm": plan["cama"],
        "fuente": o["fuente"], "impresora": o["impresora"], "motivo": o["motivo"], "colores": o["colores"],
        "diametro_mm": o["diametro"], "relieve_mm": o["relieve"], "holgura_mm": o["holgura"],
        "capas_color": nc.capas_color(o), "notas": [NOTA_ENCASTRE],
        "triangulos": sum(len(F) for _, _, F in piezas),
        "actual": {"nombre": nombre, "cantidad": cantidad, "letra_mm": f["letra_mm"] and round(f["letra_mm"], 1),
                   "renglones": f["renglones"], "medidas_mm": [round(max(e) - min(e), 1) for e in ejes]},
        "seconds": round(time.time() - t0, 2)}, "parts": parts}


def _mitad(e, o):
    """La mitad que va en un lugar de la placa."""
    return nc.dorso(o) if e["pieza"] == "dorso" else nc.frente(o["lista"][e["k"]][1], o)


def build_placa(opts):
    """La placa n (opts.placa) como queda en la impresora: cada mitad distinta una vez, centrada, y
    dónde va cada copia."""
    t0 = time.time()
    try:
        o = nc.opciones(opts)
        plan = nc.plan_rapido(o)
    except ValueError as e:
        return _invalido(e, t0)
    n = _indice(opts, "placa", len(plan["placas"]))
    placa = plan["placas"][n]
    parts, conteo = [], {}
    for e in placa:
        if e["k"] not in conteo:
            conteo[e["k"]] = {"nombre": e["nombre"], "pieza": e["pieza"], "cantidad": 0}
            piezas = _mitad(e, o)["piezas"]
            ys = [v[1] for _, V, _ in piezas for v in V]
            cy = (min(ys) + max(ys)) / 2.0                  # en x ya está centrada
            for parte, V, F in piezas:
                pos, idx = _pack([(a, b - cy, c) for a, b, c in V], F)
                parts.append({"k": e["k"], "name": parte, "positions": pos, "indices": idx, "triangles": len(F)})
        conteo[e["k"]]["cantidad"] += 1
    return {"summary": {"valid": True, "errors": [], "placa": n, "placas": len(plan["placas"]), "cama_mm": plan["cama"],
                        "impresora": o["impresora"], "total": len(placa), "conteo": list(conteo.values()),
                        "instancias": [{c: e[c] for c in ("k", "nombre", "pieza", "x", "y")} for e in placa],
                        "seconds": round(time.time() - t0, 2)},
            "parts": parts}


def _zip(archivos, modo):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", modo) as z:
        for nombre, data in archivos:
            z.writestr(nombre, data)
    return buf.getvalue()


def export_3mf(opts):
    o = nc.opciones(opts)
    plan = nc.plan_rapido(o)
    placas, sku = plan["placas"], _sku(o)
    cuantas = [c for _, _, c in o["lista"]] + [_total(o)]
    archivos, copia = [], {}
    for n, placa in enumerate(placas):
        objetos = []
        for e in placa:
            k = e["k"]
            copia[k] = copia.get(k, 0) + 1
            nombre = "Bolita · dorso" if e["pieza"] == "dorso" else "Bolita %s · frente" % e["nombre"]
            objetos.append((nombre + (" %d" % copia[k] if cuantas[k] > 1 else ""), _mitad(e, o)["piezas"], e["x"], e["y"]))
        varias = len(placas) > 1
        meta = {"Title": sku + (" · placa %d de %d" % (n + 1, len(placas)) if varias else ""),
                "Designer": "El Motorcito", "Copyright": "© El Motorcito — Yoel Almirón.", "LicenseTerms": LICENSE_NOTE,
                "Application": "El Motorcito Navidad %s" % VERSION, "CreationDate": time.strftime("%Y-%m-%d")}
        archivos.append((sku + ("_placa-%d-de-%d" % (n + 1, len(placas)) if varias else "") + ".3mf",
                         _3mf(objetos, meta, plan["cama"])))
    if len(archivos) == 1:
        return archivos[0]
    return sku + "_%d-placas.zip" % len(archivos), _zip(archivos, zipfile.ZIP_STORED)


def export_stl(opts, pieza=None):
    """ZIP con un STL por mitad distinta, con su cantidad (en dos colores, el relieve aparte)."""
    o = nc.opciones(opts)
    mitades = [("dorso", _total(o), nc.dorso(o))] + [(n, c, nc.frente(t, o)) for n, t, c in o["lista"]]
    archivos, usadas = [], set()
    for nombre, cant, h in mitades:
        base = raiz = "Bolita-%s" % _limpio(nombre)
        n = 1
        while base.lower() in usadas:                       # «Sofía» y «Sofia» no se pisan en el ZIP
            n += 1
            base = "%s-%d" % (raiz, n)
        usadas.add(base.lower())
        for parte, V, F in h["piezas"]:
            archivos.append(("%s%s%s.stl" % (base, "_relieve" if parte == "RELIEVE" else "", "_x%d" % cant if cant > 1 else ""),
                             _stl(V, F, "Bolita " + _limpio(nombre))))
    return _sku(o) + "_stl.zip", _zip(archivos, zipfile.ZIP_DEFLATED)


def cotizar(opts):
    """Cada mitad distinta (con su cantidad) medida para el cotizador."""
    o = nc.opciones(opts)
    mitades = [("Bolita %s · frente" % n, c, nc.frente(t, o)) for n, t, c in o["lista"]]
    mitades.append(("Bolita · dorso", _total(o), nc.dorso(o)))
    piezas = []
    for nombre, cant, h in mitades:
        for parte, V, F in h["piezas"]:
            rel = parte == "RELIEVE"
            piezas.append(cotizador.pieza(nombre + (" · relieve" if rel else ""), V, F, cantidad=cant,
                                          color=2 if rel else 1, grupo=nombre))
    return cotizador.resultado(piezas, _sku(o), ["El hilo o el gancho para colgarla no se imprime."])
