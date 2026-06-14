from datetime import time, date

import pandas as pd

from src.stats_engine import (
    parse_hora, clasificar_dia, minutos_tardanza, es_sin_salida,
    dias_laborables, calcular_metricas, construir_detalle,
    COLUMNAS_METRICAS, COLUMNAS_DETALLE,
)

HOY = date(2026, 6, 13)        # un sábado
AYER = date(2026, 6, 12)       # un viernes


def test_parse_hora_formato_hms():
    assert parse_hora("09:25:00") == time(9, 25)

def test_parse_hora_formato_hm():
    assert parse_hora("09:25") == time(9, 25)

def test_parse_hora_codigo_invalido_devuelve_none():
    assert parse_hora("xmarcar") is None
    assert parse_hora("falta") is None
    assert parse_hora("V") is None

def test_parse_hora_vacio_o_none_devuelve_none():
    assert parse_hora("") is None
    assert parse_hora(None) is None
    assert parse_hora("nan") is None


def test_clasificar_vacaciones():
    assert clasificar_dia("V", AYER, HOY) == "no_laborable"
    assert clasificar_dia("DS", AYER, HOY) == "no_laborable"

def test_clasificar_dia_de_hoy_es_en_curso():
    assert clasificar_dia("09:05:00", HOY, HOY) == "en_curso"

def test_clasificar_xmarcar_pasado_es_falta():
    assert clasificar_dia("xmarcar", AYER, HOY) == "falta"

def test_clasificar_falta_explicita():
    assert clasificar_dia("falta", AYER, HOY) == "falta"

def test_clasificar_puntual():
    assert clasificar_dia("09:00:00", AYER, HOY) == "puntual"
    assert clasificar_dia("09:10:00", AYER, HOY) == "puntual"

def test_clasificar_tardanza():
    assert clasificar_dia("09:11:00", AYER, HOY) == "tardanza"
    assert clasificar_dia("09:25:00", AYER, HOY) == "tardanza"

def test_clasificar_hora_corrupta_es_falta():
    assert clasificar_dia("texto-raro", AYER, HOY) == "falta"


def test_minutos_tardanza_se_cuenta_desde_las_9():
    assert minutos_tardanza(time(9, 25)) == 25

def test_minutos_tardanza_puntual_es_cero():
    assert minutos_tardanza(time(9, 0)) == 0
    assert minutos_tardanza(time(8, 50)) == 0

def test_minutos_tardanza_none_es_cero():
    assert minutos_tardanza(None) == 0


def test_sin_salida_entro_pero_no_marco_salida():
    assert es_sin_salida("09:00:00", "xmarcar", AYER, HOY) is True

def test_con_salida_normal_no_es_sin_salida():
    assert es_sin_salida("09:00:00", "18:03:00", AYER, HOY) is False

def test_falta_no_es_sin_salida():
    assert es_sin_salida("falta", "falta", AYER, HOY) is False

def test_dia_de_hoy_nunca_es_sin_salida():
    assert es_sin_salida("09:00:00", "xmarcar", HOY, HOY) is False


def test_dias_laborables_excluye_domingo():
    dias = dias_laborables(date(2026, 6, 8), date(2026, 6, 14), date(2026, 6, 30))
    assert len(dias) == 6
    assert date(2026, 6, 14) not in dias

def test_dias_laborables_excluye_hoy():
    dias = dias_laborables(date(2026, 6, 8), date(2026, 6, 13), date(2026, 6, 13))
    assert date(2026, 6, 13) not in dias
    assert len(dias) == 5

def test_dias_laborables_rango_de_un_dia():
    dias = dias_laborables(date(2026, 6, 10), date(2026, 6, 10), date(2026, 6, 30))
    assert dias == [date(2026, 6, 10)]


def _df(filas):
    return pd.DataFrame(filas, columns=["nombre", "ingreso", "salida", "fecha_dt"])


def test_calcular_metricas_df_vacio_devuelve_columnas():
    res = calcular_metricas(_df([]), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_METRICAS
    assert res.empty

def test_calcular_metricas_empleado_puntual_toda_la_semana():
    filas = [["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, d)] for d in range(8, 13)]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    fila = res.iloc[0]
    assert fila["Empleado"] == "Ana Perez"
    assert fila["Dias Esperados"] == 5
    assert fila["Dias Asistidos"] == 5
    assert fila["Faltas"] == 0
    assert fila["Tardanzas"] == 0
    assert fila["% Puntualidad"] == 100.0
    assert fila["% Ausentismo"] == 0.0

def test_calcular_metricas_dia_sin_registro_cuenta_como_falta():
    filas = [
        ["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, 8)],
        ["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, 9)],
    ]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    fila = res.iloc[0]
    assert fila["Dias Esperados"] == 5
    assert fila["Dias Asistidos"] == 2
    assert fila["Faltas"] == 3

def test_calcular_metricas_tardanza_y_minutos():
    filas = [["Ana Perez", "09:25:00", "18:00:00", date(2026, 6, 8)]]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 8), hoy=date(2026, 6, 30))
    fila = res.iloc[0]
    assert fila["Tardanzas"] == 1
    assert fila["Min Tardanza"] == 25

def test_calcular_metricas_vacaciones_no_cuenta_como_esperado():
    filas = [
        ["Ana Perez", "V", "V", date(2026, 6, 8)],
        ["Ana Perez", "V", "V", date(2026, 6, 9)],
        ["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, 10)],
        ["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, 11)],
        ["Ana Perez", "09:00:00", "18:00:00", date(2026, 6, 12)],
    ]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    fila = res.iloc[0]
    assert fila["Dias Esperados"] == 3
    assert fila["Faltas"] == 0

def test_calcular_metricas_sin_division_por_cero():
    filas = [["Ana Perez", "V", "V", date(2026, 6, d)] for d in range(8, 13)]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    fila = res.iloc[0]
    assert fila["Dias Esperados"] == 0
    assert fila["% Puntualidad"] == 0.0
    assert fila["% Ausentismo"] == 0.0

def test_calcular_metricas_sin_salida():
    filas = [["Ana Perez", "09:00:00", "xmarcar", date(2026, 6, 8)]]
    res = calcular_metricas(_df(filas), date(2026, 6, 8), date(2026, 6, 8), hoy=date(2026, 6, 30))
    assert res.iloc[0]["Sin Salida"] == 1


def test_construir_detalle_columnas_y_filas():
    filas = [["Ana Perez", "09:25:00", "18:00:00", date(2026, 6, 8)]]
    res = construir_detalle(_df(filas), date(2026, 6, 8), date(2026, 6, 9), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_DETALLE
    assert len(res) == 2
    lun = res.iloc[0]
    assert lun["Empleado"] == "Ana Perez"
    assert lun["Día"] == "Lun"
    assert "Tardanza" in lun["Estado"]
    mar = res.iloc[1]
    assert mar["Estado"] == "Falta"


def test_calcular_metricas_df_sin_columna_fecha_dt_no_crashea():
    # DataFrame no vacío pero sin la columna fecha_dt (SP devolvió esquema inesperado).
    df = pd.DataFrame([{"nombre": "Ana", "ingreso": "09:00:00", "salida": "18:00:00"}])
    res = calcular_metricas(df, date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_METRICAS
    assert res.empty


def test_construir_detalle_df_sin_columna_fecha_dt_no_crashea():
    df = pd.DataFrame([{"nombre": "Ana", "ingreso": "09:00:00", "salida": "18:00:00"}])
    res = construir_detalle(df, date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_DETALLE
    assert res.empty
