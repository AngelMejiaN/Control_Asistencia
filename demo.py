"""Demo ejecutable del Sistema de Asistencia — SIN Telegram y SIN base de datos.

Genera datos de asistencia ficticios, calcula métricas con el mismo motor que
usa el bot (`stats_engine`) y produce un reporte Excel real
(`reporte_demo.xlsx`) con el mismo generador que el bot (`report_generator`).

Sirve para que cualquiera pueda probar la lógica del proyecto sin infraestructura:

    python demo.py

Todos los nombres de empleados y sedes son inventados.
"""
from datetime import date

from src import demo_data, stats_engine, report_generator

SEDE = "Villa Central"
ARCHIVO_SALIDA = "reporte_demo.xlsx"


def _imprimir_tabla(df):
    """Imprime un DataFrame de métricas de forma legible en consola."""
    if df.empty:
        print("  (sin datos)")
        return
    cols = ["Empleado", "Dias Esperados", "Faltas", "Tardanzas",
            "Sin Salida", "% Puntualidad", "% Ausentismo"]
    cols = [c for c in cols if c in df.columns]
    print(df[cols].to_string(index=False))


def main():
    hoy = date.today()
    inicio = hoy.replace(day=1)  # mes actual
    fin = hoy

    print("=" * 64)
    print("  DEMO — Sistema de Asistencia (datos ficticios, sin BD)")
    print("=" * 64)
    print(f"  Sede:    {SEDE}")
    print(f"  Periodo: {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}")
    print("-" * 64)

    # 1. Datos ficticios (lo que en producción vendría de SQL Server).
    df = demo_data.generar_marcaciones(SEDE, inicio, fin, hoy=hoy)
    print(f"  Marcaciones generadas: {len(df)}")
    print(f"  Empleados:             {df['nombre'].nunique()}")
    print("-" * 64)

    # 2. Métricas con el motor real del bot.
    resumen = stats_engine.calcular_metricas(df, inicio, fin, hoy=hoy)
    detalle = stats_engine.construir_detalle(df, inicio, fin, hoy=hoy)
    print("  Resumen por empleado:\n")
    _imprimir_tabla(resumen)
    print("-" * 64)

    # 3. Reporte Excel real con el generador del bot.
    buf = report_generator.generar_reporte_sede(resumen, detalle, SEDE, inicio, fin)
    with open(ARCHIVO_SALIDA, "wb") as fh:
        fh.write(buf.getvalue())
    print(f"  ✅ Reporte Excel generado: {ARCHIVO_SALIDA}")
    print("=" * 64)


if __name__ == "__main__":
    main()
