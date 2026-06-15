"""Generador de datos ficticios para el modo demo.

Produce marcaciones de asistencia realistas pero completamente inventadas, sin
ninguna conexión a base de datos. Es determinista: la misma sede y el mismo
rango de fechas generan siempre los mismos datos (semilla derivada del nombre
de la sede), de modo que el demo es reproducible.

El DataFrame resultante tiene las mismas columnas que produce
`DataManager._ejecutar_consulta`, por lo que `stats_engine` y `report_generator`
funcionan sin cambios: nombre, ingreso, salida, fecha, fecha_dt.
"""
from datetime import date, datetime, timedelta
import random

import pandas as pd

from .config import DIAS_LABORABLES

# Plantillas de nombres ficticios (no corresponden a personas reales).
_NOMBRES = [
    "Juan", "María", "Carlos", "Lucía", "Pedro", "Ana", "Diego", "Sofía",
    "Jorge", "Valentina", "Luis", "Camila", "Andrés", "Daniela", "Miguel",
    "Paula", "Fernando", "Rosa", "Ricardo", "Elena", "Gabriel", "Carmen",
]
_APELLIDOS = [
    "Pérez", "Gómez", "Rodríguez", "López", "Torres", "Ramírez", "Flores",
    "Díaz", "Castro", "Romero", "Vargas", "Mendoza", "Rojas", "Cruz",
    "Ortiz", "Silva", "Núñez", "Reyes", "Aguilar", "Medina",
]

# Sedes ficticias disponibles en el demo.
SEDES_DEMO = [
    "Villa Central", "Puerto Norte", "San Marcos", "Valle Verde",
    "Costa Azul", "Monteverde", "Las Lomas", "Ciudad Jardín",
]


def _semilla(sede):
    """Semilla estable a partir del nombre de la sede."""
    return sum(ord(c) for c in sede)


def empleados_de_sede(sede, cantidad=8):
    """Lista determinista de nombres ficticios para una sede."""
    rnd = random.Random(_semilla(sede))
    nombres = set()
    while len(nombres) < cantidad:
        nombre = f"{rnd.choice(_NOMBRES)} {rnd.choice(_APELLIDOS)}"
        nombres.add(nombre)
    return sorted(nombres)


def _marca_del_dia(rnd, dia):
    """Devuelve (ingreso, salida) ficticios para un empleado en un día.

    Distribución aproximada: ~70% puntual, ~12% tardanza, ~10% falta,
    ~5% vacaciones/descanso, ~3% sin marcar salida.
    """
    es_sabado = dia.weekday() == 5
    r = rnd.random()

    if r < 0.05:
        return ("V", "V")          # vacaciones
    if r < 0.07 and es_sabado:
        return ("DS", "DS")        # descanso (sábado)
    if r < 0.17:
        return ("falta", "falta")  # falta

    # Asistió: calcular hora de ingreso.
    if r < 0.29:                                   # tardanza
        ingreso = datetime.combine(dia, datetime.min.time()) + timedelta(
            hours=9, minutes=rnd.randint(11, 45))
    else:                                          # puntual
        ingreso = datetime.combine(dia, datetime.min.time()) + timedelta(
            hours=8, minutes=rnd.randint(45, 70))  # 08:45 - 09:10

    ingreso_str = ingreso.strftime("%H:%M:%S")

    # ~3% no marca salida.
    if rnd.random() < 0.04:
        return (ingreso_str, "xmarcar")

    if es_sabado:
        salida = datetime.combine(dia, datetime.min.time()) + timedelta(
            hours=13, minutes=rnd.randint(0, 25))
    else:
        salida = datetime.combine(dia, datetime.min.time()) + timedelta(
            hours=18, minutes=rnd.randint(0, 40))
    return (ingreso_str, salida.strftime("%H:%M:%S"))


def _dias_del_rango(fecha_inicio, fecha_fin, hoy):
    """Días laborables (L-S) entre inicio y fin inclusive, sin pasar de hoy."""
    dias = []
    actual = fecha_inicio
    while actual <= fecha_fin:
        if actual.weekday() in DIAS_LABORABLES and actual <= hoy:
            dias.append(actual)
        actual += timedelta(days=1)
    return dias


def generar_marcaciones(sede, fecha_inicio, fecha_fin, hoy=None):
    """DataFrame de marcaciones ficticias para una sede y rango de fechas.

    Columnas: nombre, ingreso, salida, fecha, fecha_dt.
    """
    if hoy is None:
        hoy = date.today()
    empleados = empleados_de_sede(sede)
    dias = _dias_del_rango(fecha_inicio, fecha_fin, hoy)

    filas = []
    for emp in empleados:
        # Semilla por empleado+sede para reproducibilidad estable.
        rnd = random.Random(_semilla(sede) ^ _semilla(emp))
        for dia in dias:
            ingreso, salida = _marca_del_dia(rnd, dia)
            filas.append({
                "nombre": emp,
                "ingreso": ingreso,
                "salida": salida,
                "fecha": dia.strftime("%d-%m-%Y"),
                "fecha_dt": pd.Timestamp(dia),
            })

    return pd.DataFrame(filas, columns=["nombre", "ingreso", "salida", "fecha", "fecha_dt"])
