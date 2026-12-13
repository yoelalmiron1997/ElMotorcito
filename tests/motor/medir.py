# -*- coding: utf-8 -*-
# © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Tiempo normalizado a una máquina de referencia, para los tests de rendimiento.

Los runners de CI no son todos iguales: el mismo motor tarda hasta el doble según qué
máquina toca. El mejor de N saca el ruido de otro proceso, pero no esa diferencia de hardware.
Por eso se mide, intercalado y en el mismo proceso, una carga fija de Python puro (la
calibración, que no toca el motor) y la tarea; el tiempo de la tarea se lleva a la máquina de
referencia, definida por cuánto tarda ella en la calibración (``cal_ref``):

    normalizado = min(tareas) * cal_ref / min(calibraciones)

Si la calibración se aleja más de 3 veces de ``cal_ref`` la máquina no se parece a la de
referencia y el test falla avisando, en vez de escalar el límite sin control.
"""
import gc
import time

RANGO = 3.0          # la calibración tiene que caer en [cal_ref / RANGO, cal_ref * RANGO]


class MaquinaFueraDeRango(AssertionError):
    pass


def normalizar(tareas, calibraciones, cal_ref):
    """Devuelve (crudo, calibracion, normalizado) a partir de las muestras en segundos."""
    crudo, cal = min(tareas), min(calibraciones)
    if not (cal_ref / RANGO <= cal <= cal_ref * RANGO):
        raise MaquinaFueraDeRango(
            "máquina fuera de rango: la calibración tardó %.3f s y la de referencia %.3f s "
            "(se acepta de %.3f a %.3f s)" % (cal, cal_ref, cal_ref / RANGO, cal_ref * RANGO))
    return crudo, cal, crudo * cal_ref / cal


def _muestra(f, reloj):
    gc.collect()
    gc.disable()
    try:
        t = reloj()
        f()
        return reloj() - t
    finally:
        gc.enable()


def medir(tarea, calibrar, cal_ref, veces=5, preparar=None, reloj=time.perf_counter):
    """Mide ``veces`` calibraciones y ``veces`` tareas intercaladas (calibración, tarea,
    calibración, tarea…). ``preparar`` corre antes de cada tarea, fuera del tiempo medido
    (por ejemplo, vaciar cachés). Devuelve un dict con las muestras y lo normalizado."""
    tareas, calibraciones = [], []
    for _ in range(veces):
        calibraciones.append(_muestra(calibrar, reloj))
        if preparar:
            preparar()
        tareas.append(_muestra(tarea, reloj))
    crudo, cal, normalizado = normalizar(tareas, calibraciones, cal_ref)
    return {"crudo": crudo, "calibracion": cal, "normalizado": normalizado,
            "tareas": tareas, "calibraciones": calibraciones}
