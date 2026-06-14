"""Motor de cálculo de métricas de asistencia.

Funciones puras sobre DataFrames de marcaciones. No depende de Telegram,
de Excel ni de la base de datos: recibe datos y devuelve datos.
"""
from datetime import datetime, time, timedelta

import pandas as pd

from .config import HORA_ENTRADA, TOLERANCIA_MIN, CODIGOS_NO_LABORABLES, DIAS_LABORABLES

# Valores que indican ausencia (no una hora de marcación real).
_CODIGOS_FALTA = ("FALTA", "XMARCAR", "NAN", "NONE", "")

# Columnas mínimas que debe traer el DataFrame de marcaciones para procesarlo.
_COLUMNAS_REQUERIDAS = ("nombre", "ingreso", "salida", "fecha_dt")

# Hora límite de tolerancia (09:10): después de esto es tardanza.
# Se calcula con timedelta para no romper si los minutos superan 59.
_TOPE_TARDANZA = (datetime.combine(datetime.min, HORA_ENTRADA) + timedelta(minutes=TOLERANCIA_MIN)).time()

COLUMNAS_METRICAS = [
    "Empleado", "Dias Esperados", "Dias Asistidos", "Faltas",
    "Tardanzas", "Min Tardanza", "Sin Salida", "% Puntualidad", "% Ausentismo",
]

COLUMNAS_DETALLE = ["Empleado", "Fecha", "Día", "Entrada", "Salida", "Estado"]
_NOMBRE_DIA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def parse_hora(valor):
    """Convierte un valor de marcación a `datetime.time`, o None si no es una hora.

    Acepta 'HH:MM:SS' y 'HH:MM'. Devuelve None para códigos (xmarcar, falta, V)
    o valores vacíos/inválidos.
    """
    if valor is None:
        return None
    s = str(valor).strip()
    if not s:
        return None
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            continue
    return None


def clasificar_dia(ingreso, fecha, hoy):
    """Clasifica el estado de un empleado en un día.

    Returns uno de: 'no_laborable', 'en_curso', 'falta', 'puntual', 'tardanza'.
    """
    cod = str(ingreso).strip().upper()
    if cod in CODIGOS_NO_LABORABLES:
        return "no_laborable"
    if fecha == hoy:
        return "en_curso"
    if cod in _CODIGOS_FALTA:
        return "falta"
    hora_ing = parse_hora(ingreso)
    if hora_ing is None:
        return "falta"
    return "tardanza" if hora_ing > _TOPE_TARDANZA else "puntual"


def minutos_tardanza(hora_ing):
    """Minutos de tardanza contados desde la hora oficial (09:00). Nunca negativo."""
    if hora_ing is None:
        return 0
    oficial_min = HORA_ENTRADA.hour * 60 + HORA_ENTRADA.minute
    ing_min = hora_ing.hour * 60 + hora_ing.minute
    return max(0, ing_min - oficial_min)


def es_sin_salida(ingreso, salida, fecha, hoy):
    """True si el empleado marcó entrada válida pero no marcó salida en un día pasado."""
    if clasificar_dia(ingreso, fecha, hoy) not in ("puntual", "tardanza"):
        return False
    sal = str(salida).strip().upper()
    return sal in _CODIGOS_FALTA


def dias_laborables(fecha_inicio, fecha_fin, hoy):
    """Lista de días laborables (L-S) entre inicio y fin inclusive, excluyendo hoy."""
    dias = []
    actual = fecha_inicio
    while actual <= fecha_fin:
        if actual.weekday() in DIAS_LABORABLES and actual != hoy:
            dias.append(actual)
        actual += timedelta(days=1)
    return dias


def _indexar_marcaciones(df):
    """Devuelve {(nombre, fecha): (ingreso, salida)} desde el DataFrame crudo."""
    registros = {}
    fechas = pd.to_datetime(df["fecha_dt"], errors="coerce").dt.date
    for (_, fila), fecha in zip(df.iterrows(), fechas):
        if fecha is None:
            continue
        registros[(fila["nombre"], fecha)] = (fila.get("ingreso"), fila.get("salida"))
    return registros


def calcular_metricas(df, fecha_inicio, fecha_fin, hoy=None):
    """Calcula métricas de asistencia por empleado para un rango de fechas.

    `df` debe tener columnas: nombre, ingreso, salida, fecha_dt.
    Construye la matriz completa empleado x día laborable; los días sin
    registro se tratan como falta. Devuelve un DataFrame con COLUMNAS_METRICAS.
    """
    from datetime import date as _date
    if hoy is None:
        hoy = _date.today()
    if df is None or df.empty or any(c not in df.columns for c in _COLUMNAS_REQUERIDAS):
        return pd.DataFrame(columns=COLUMNAS_METRICAS)

    empleados = sorted(df["nombre"].dropna().unique())
    laborables = dias_laborables(fecha_inicio, fecha_fin, hoy)
    registros = _indexar_marcaciones(df)

    filas = []
    for emp in empleados:
        esperados = asistidos = faltas = tardanzas = min_t = sin_sal = puntuales = 0
        for dia in laborables:
            ingreso, salida = registros.get((emp, dia), ("falta", "falta"))
            estado = clasificar_dia(ingreso, dia, hoy)
            if estado == "no_laborable":
                continue
            esperados += 1
            if estado == "falta":
                faltas += 1
            elif estado in ("puntual", "tardanza"):
                asistidos += 1
                if estado == "puntual":
                    puntuales += 1
                else:
                    tardanzas += 1
                    min_t += minutos_tardanza(parse_hora(ingreso))
                if es_sin_salida(ingreso, salida, dia, hoy):
                    sin_sal += 1

        pct_punt = round(puntuales / asistidos * 100, 1) if asistidos else 0.0
        pct_aus = round(faltas / esperados * 100, 1) if esperados else 0.0
        filas.append({
            "Empleado": emp,
            "Dias Esperados": esperados,
            "Dias Asistidos": asistidos,
            "Faltas": faltas,
            "Tardanzas": tardanzas,
            "Min Tardanza": min_t,
            "Sin Salida": sin_sal,
            "% Puntualidad": pct_punt,
            "% Ausentismo": pct_aus,
        })

    res = pd.DataFrame(filas, columns=COLUMNAS_METRICAS)
    return res.sort_values("% Ausentismo", ascending=False).reset_index(drop=True)


def _etiqueta_estado(estado, ingreso):
    if estado == "falta":
        return "Falta"
    if estado == "puntual":
        return "Puntual"
    if estado == "tardanza":
        mins = minutos_tardanza(parse_hora(ingreso))
        return f"Tardanza ({mins} min)"
    if estado == "no_laborable":
        return "Vacaciones/Descanso"
    return estado


def construir_detalle(df, fecha_inicio, fecha_fin, hoy=None):
    """DataFrame día por día (empleado x día laborable) para la hoja de Detalle."""
    from datetime import date as _date
    if hoy is None:
        hoy = _date.today()
    if df is None or df.empty or any(c not in df.columns for c in _COLUMNAS_REQUERIDAS):
        return pd.DataFrame(columns=COLUMNAS_DETALLE)

    empleados = sorted(df["nombre"].dropna().unique())
    laborables = dias_laborables(fecha_inicio, fecha_fin, hoy)
    registros = _indexar_marcaciones(df)

    filas = []
    for emp in empleados:
        for dia in laborables:
            ingreso, salida = registros.get((emp, dia), ("falta", "falta"))
            estado = clasificar_dia(ingreso, dia, hoy)
            if estado == "no_laborable":
                entrada_txt = salida_txt = "—"
            elif estado == "falta":
                entrada_txt = salida_txt = "—"
            else:
                entrada_txt = str(ingreso)
                salida_txt = str(salida) if str(salida).strip().upper() not in _CODIGOS_FALTA else "—"
            filas.append({
                "Empleado": emp,
                "Fecha": dia.strftime("%d/%m/%Y"),
                "Día": _NOMBRE_DIA[dia.weekday()],
                "Entrada": entrada_txt,
                "Salida": salida_txt,
                "Estado": _etiqueta_estado(estado, ingreso),
            })
    return pd.DataFrame(filas, columns=COLUMNAS_DETALLE)
