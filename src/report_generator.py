"""Generación de reportes de asistencia en formato Excel (.xlsx).

Recibe DataFrames de métricas (de stats_engine) y devuelve un archivo en
memoria (BytesIO). No conoce Telegram ni la base de datos.
"""
from io import BytesIO

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

_FILL_ENCABEZADO = PatternFill("solid", fgColor="305496")
_FONT_ENCABEZADO = Font(color="FFFFFF", bold=True)
_FONT_TITULO = Font(bold=True, size=12)


def _escribir_hoja(writer, df, nombre_hoja, titulo, startrow):
    """Escribe un DataFrame en una hoja con una fila de título arriba."""
    df.to_excel(writer, sheet_name=nombre_hoja, index=False, startrow=startrow)
    ws = writer.sheets[nombre_hoja]
    ws.cell(row=1, column=1, value=titulo).font = _FONT_TITULO

    # Estilizar la fila de encabezado de la tabla (startrow+1 en base-1).
    fila_enc = startrow + 1
    for col_idx in range(1, len(df.columns) + 1):
        celda = ws.cell(row=fila_enc, column=col_idx)
        celda.fill = _FILL_ENCABEZADO
        celda.font = _FONT_ENCABEZADO
        celda.alignment = Alignment(horizontal="center")

    ws.freeze_panes = ws.cell(row=fila_enc + 1, column=1)
    _autoajustar_columnas(ws, df)


def _autoajustar_columnas(ws, df):
    for col_idx, col in enumerate(df.columns, start=1):
        ancho_datos = df[col].astype(str).map(len).max() if len(df) else 0
        ancho = max(len(str(col)), int(ancho_datos)) + 2
        ws.column_dimensions[get_column_letter(col_idx)].width = min(ancho, 40)


def generar_reporte_sede(df_resumen, df_detalle, sede, fecha_inicio, fecha_fin, nota_hoy=None):
    """Genera el reporte de una sede: hoja Resumen + hoja Detalle. Devuelve BytesIO."""
    rango = f"{fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')}"
    titulo = f"Reporte de Asistencia — {sede} — {rango}"
    if nota_hoy:
        titulo += f"  |  {nota_hoy}"

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        _escribir_hoja(writer, df_resumen, "Resumen", titulo, startrow=2)
        _escribir_hoja(writer, df_detalle, "Detalle", titulo, startrow=2)
    buf.seek(0)
    return buf


def _resumen_por_sede(metricas_por_sede):
    """Una fila por sede con totales agregados."""
    filas = []
    for sede, df in metricas_por_sede.items():
        if df is None or df.empty:
            filas.append({
                "Sede": sede, "Empleados": 0, "% Puntualidad Prom": 0.0,
                "% Ausentismo Prom": 0.0, "Total Faltas": 0, "Total Tardanzas": 0,
            })
            continue
        filas.append({
            "Sede": sede,
            "Empleados": len(df),
            "% Puntualidad Prom": round(df["% Puntualidad"].mean(), 1),
            "% Ausentismo Prom": round(df["% Ausentismo"].mean(), 1),
            "Total Faltas": int(df["Faltas"].sum()),
            "Total Tardanzas": int(df["Tardanzas"].sum()),
        })
    return pd.DataFrame(filas)


def _resumen_empleados_global(metricas_por_sede):
    """Todos los empleados de todas las sedes, con columna Sede."""
    partes = []
    for sede, df in metricas_por_sede.items():
        if df is None or df.empty:
            continue
        copia = df.copy()
        copia.insert(0, "Sede", sede)
        partes.append(copia)
    if not partes:
        return pd.DataFrame(columns=["Sede"])
    return pd.concat(partes, ignore_index=True)


def generar_consolidado(metricas_por_sede, fecha_inicio, fecha_fin, nota_hoy=None):
    """Genera el reporte consolidado de todas las sedes. Devuelve BytesIO."""
    rango = f"{fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')}"
    titulo = f"Consolidado de Asistencia — Todas las sedes — {rango}"
    if nota_hoy:
        titulo += f"  |  {nota_hoy}"

    df_sedes = _resumen_por_sede(metricas_por_sede)
    df_empleados = _resumen_empleados_global(metricas_por_sede)

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        _escribir_hoja(writer, df_sedes, "Consolidado", titulo, startrow=2)
        _escribir_hoja(writer, df_empleados, "Resumen por empleado", titulo, startrow=2)
    buf.seek(0)
    return buf
