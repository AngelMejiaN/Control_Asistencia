from io import BytesIO
from datetime import date

import pandas as pd
from openpyxl import load_workbook

from src.report_generator import generar_reporte_sede, generar_consolidado


def _resumen():
    return pd.DataFrame([
        {"Empleado": "Ana Perez", "Dias Esperados": 5, "Dias Asistidos": 5,
         "Faltas": 0, "Tardanzas": 1, "Min Tardanza": 25, "Sin Salida": 0,
         "% Puntualidad": 80.0, "% Ausentismo": 0.0},
    ])


def _detalle():
    return pd.DataFrame([
        {"Empleado": "Ana Perez", "Fecha": "08/06/2026", "Día": "Lun",
         "Entrada": "09:25:00", "Salida": "18:00:00", "Estado": "Tardanza (25 min)"},
    ])


def test_generar_reporte_sede_devuelve_bytesio():
    buf = generar_reporte_sede(_resumen(), _detalle(), "Puerto Norte",
                               date(2026, 6, 8), date(2026, 6, 12))
    assert isinstance(buf, BytesIO)
    assert buf.getbuffer().nbytes > 0


def test_generar_reporte_sede_tiene_dos_hojas():
    buf = generar_reporte_sede(_resumen(), _detalle(), "Puerto Norte",
                               date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    assert wb.sheetnames == ["Resumen", "Detalle"]


def test_generar_reporte_sede_resumen_tiene_datos():
    buf = generar_reporte_sede(_resumen(), _detalle(), "Puerto Norte",
                               date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    contenido = list(wb["Resumen"].iter_rows(values_only=True))
    plano = [str(c) for fila in contenido for c in fila if c is not None]
    assert any("Ana Perez" in c for c in plano)
    assert any("Puerto Norte" in c for c in plano)


def test_generar_consolidado_dos_hojas_y_una_fila_por_sede():
    metricas = {
        "Puerto Norte": _resumen(),
        "San Marcos": _resumen(),
    }
    buf = generar_consolidado(metricas, date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    assert wb.sheetnames == ["Consolidado", "Resumen por empleado"]
    filas = [f for f in wb["Consolidado"].iter_rows(values_only=True) if any(f)]
    plano = [str(c) for fila in filas for c in fila if c is not None]
    assert any("Puerto Norte" in c for c in plano)
    assert any("San Marcos" in c for c in plano)


def test_generar_consolidado_resumen_por_empleado_lleva_columna_sede():
    metricas = {"Puerto Norte": _resumen()}
    buf = generar_consolidado(metricas, date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    plano = [str(c) for fila in wb["Resumen por empleado"].iter_rows(values_only=True)
             for c in fila if c is not None]
    assert any("Sede" in c for c in plano)
