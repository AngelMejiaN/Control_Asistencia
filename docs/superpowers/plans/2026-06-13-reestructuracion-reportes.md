# Reestructuración del Módulo de Reportes — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar el módulo de reportes del bot (que solo cuenta `Faltas` y `Sin Salida` en texto) por un sistema que genera archivos Excel con métricas pertinentes (tardanzas, días esperados vs. asistidos, % puntualidad/ausentismo), con un reporte por sede y uno consolidado de las 8 sedes.

**Architecture:** Tres capas aisladas y testeables: `stats_engine.py` (funciones puras de cálculo sobre DataFrames), `report_generator.py` (construye `.xlsx` en memoria con `BytesIO`), y `telegram_bot.py` (orquesta y envía el archivo). `StatsEngine` construye la matriz completa empleado × día laborable desde el calendario, por lo que no depende de qué devuelva exactamente el stored procedure.

**Tech Stack:** Python 3.14, pandas, openpyxl (ya instalado), pyTelegramBotAPI, pytest (a instalar).

**Spec de referencia:** `docs/superpowers/specs/2026-06-13-reestructuracion-reportes-design.md`

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `src/config.py` | + constantes de horario y reglas de negocio (módulo-level) |
| `src/stats_engine.py` | **Reescrito** — funciones puras: parseo de hora, clasificación de día, cálculo de métricas y detalle |
| `src/report_generator.py` | **Nuevo** — genera XLSX (por sede y consolidado) en `BytesIO` |
| `src/telegram_bot.py` | Nuevo flujo de reportes, `send_document`, fixes de UX, validación de sede |
| `requirements.txt` | + `pytest` (openpyxl ya listado) |
| `tests/test_stats_engine.py` | **Nuevo** — tests de la lógica de cálculo |
| `tests/test_report_generator.py` | **Nuevo** — tests de generación de XLSX |
| `tests/conftest.py` | **Nuevo** — asegura que `src` sea importable |

**Nota sobre git:** el proyecto no es un repositorio git. La Tarea 0 lo inicializa para poder commitear por tarea.

**Nota sobre commits:** cada mensaje de commit termina con el trailer:
```
Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>
```

---

## Tarea 0: Setup del entorno de desarrollo

**Files:**
- Create: `tests/conftest.py`
- Create: `.gitignore` ya existe (no tocar)
- Modify: `requirements.txt`

- [ ] **Step 1: Inicializar git**

Run:
```bash
git init
git add -A
git commit -m "chore: snapshot inicial antes de reestructurar reportes

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```
Expected: repo creado, commit inicial con el estado actual.

- [ ] **Step 2: Instalar pytest**

Run: `pip install pytest`
Expected: pytest instalado correctamente.

- [ ] **Step 3: Agregar pytest a requirements.txt**

En `requirements.txt`, bajo la sección de compilación, agregar:
```
# Testing
pytest>=8.0.0
```

- [ ] **Step 4: Crear conftest.py para que `src` sea importable**

Create `tests/conftest.py`:
```python
import sys
from pathlib import Path

# Permite importar el paquete `src` desde los tests sin instalación.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
```

- [ ] **Step 5: Verificar que pytest corre (sin tests aún)**

Run: `python -m pytest tests/ -v`
Expected: "no tests ran" (exit code 5), sin errores de import.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt tests/conftest.py
git commit -m "chore: agregar pytest y scaffolding de tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 1: Constantes de negocio en config.py

**Files:**
- Modify: `src/config.py`

- [ ] **Step 1: Agregar el import de `time` y las constantes al inicio de config.py**

En `src/config.py`, después de la línea `import urllib.parse`, agregar:
```python
from datetime import time
```

Y después de `load_dotenv('credenciales.env')` (antes de `class Config:`), agregar:
```python
# --- REGLAS DE NEGOCIO (HORARIOS DE ASISTENCIA) ---
HORA_ENTRADA = time(9, 0)          # hora oficial de ingreso
TOLERANCIA_MIN = 10                # tolerancia: hasta 09:10 no es tardanza
HORA_SALIDA_LV = time(18, 0)       # salida Lunes-Viernes
HORA_SALIDA_SAB = time(13, 0)      # salida Sábado
DIAS_LABORABLES = [0, 1, 2, 3, 4, 5]   # Lunes(0) a Sábado(5) — date.weekday()
CODIGOS_NO_LABORABLES = ['V', 'DS']    # vacaciones / descanso: no cuentan como esperado
```

- [ ] **Step 2: Verificar que el módulo importa sin error**

Run: `python -c "from src.config import HORA_ENTRADA, TOLERANCIA_MIN, DIAS_LABORABLES; print(HORA_ENTRADA, TOLERANCIA_MIN, DIAS_LABORABLES)"`
Expected: `09:00:00 10 [0, 1, 2, 3, 4, 5]`

- [ ] **Step 3: Commit**

```bash
git add src/config.py
git commit -m "feat: agregar constantes de horario y reglas de negocio

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 2: Reescribir stats_engine.py — `parse_hora`

**Files:**
- Modify: `src/stats_engine.py` (reescritura completa, empieza aquí)
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Create `tests/test_stats_engine.py`:
```python
from datetime import time
from src.stats_engine import parse_hora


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
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -v`
Expected: FAIL con `ImportError: cannot import name 'parse_hora'`

- [ ] **Step 3: Reescribir stats_engine.py con `parse_hora`**

Reemplazar **todo** el contenido de `src/stats_engine.py` con:
```python
"""Motor de cálculo de métricas de asistencia.

Funciones puras sobre DataFrames de marcaciones. No depende de Telegram,
de Excel ni de la base de datos: recibe datos y devuelve datos.
"""
from datetime import datetime, time

# Valores que indican ausencia (no una hora de marcación real).
_CODIGOS_FALTA = ("FALTA", "XMARCAR", "NAN", "NONE", "")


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
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: parse_hora en stats_engine con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 3: `clasificar_dia`

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py` (al inicio, ampliar el import y añadir tests):
```python
from datetime import date
from src.stats_engine import clasificar_dia

HOY = date(2026, 6, 13)        # un sábado
AYER = date(2026, 6, 12)       # un viernes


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
    assert clasificar_dia("09:10:00", AYER, HOY) == "puntual"  # 09:10 exacto = dentro de tolerancia

def test_clasificar_tardanza():
    assert clasificar_dia("09:11:00", AYER, HOY) == "tardanza"
    assert clasificar_dia("09:25:00", AYER, HOY) == "tardanza"

def test_clasificar_hora_corrupta_es_falta():
    assert clasificar_dia("texto-raro", AYER, HOY) == "falta"
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k clasificar -v`
Expected: FAIL con `ImportError: cannot import name 'clasificar_dia'`

- [ ] **Step 3: Implementar `clasificar_dia`**

Agregar a `src/stats_engine.py` (después de `parse_hora`). Importar el tope desde config:
```python
from .config import HORA_ENTRADA, TOLERANCIA_MIN, CODIGOS_NO_LABORABLES

# Hora límite de tolerancia (09:10): después de esto es tardanza.
_TOPE_TARDANZA = time(HORA_ENTRADA.hour, HORA_ENTRADA.minute + TOLERANCIA_MIN)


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
```

Nota: `CODIGOS_NO_LABORABLES` en config son mayúsculas (`'V'`, `'DS'`) y `cod` se normaliza con `.upper()`, así que coinciden.

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -v`
Expected: PASS (todos).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: clasificar_dia con tests de todos los estados

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 4: `minutos_tardanza`

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py`:
```python
from src.stats_engine import minutos_tardanza


def test_minutos_tardanza_se_cuenta_desde_las_9():
    assert minutos_tardanza(time(9, 25)) == 25   # desde 09:00, no desde 09:10

def test_minutos_tardanza_puntual_es_cero():
    assert minutos_tardanza(time(9, 0)) == 0
    assert minutos_tardanza(time(8, 50)) == 0    # antes de las 9, nunca negativo

def test_minutos_tardanza_none_es_cero():
    assert minutos_tardanza(None) == 0
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k minutos -v`
Expected: FAIL con `ImportError: cannot import name 'minutos_tardanza'`

- [ ] **Step 3: Implementar `minutos_tardanza`**

Agregar a `src/stats_engine.py`:
```python
def minutos_tardanza(hora_ing):
    """Minutos de tardanza contados desde la hora oficial (09:00). Nunca negativo."""
    if hora_ing is None:
        return 0
    oficial_min = HORA_ENTRADA.hour * 60 + HORA_ENTRADA.minute
    ing_min = hora_ing.hour * 60 + hora_ing.minute
    return max(0, ing_min - oficial_min)
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -k minutos -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: minutos_tardanza con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 5: `es_sin_salida`

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py`:
```python
from src.stats_engine import es_sin_salida


def test_sin_salida_entro_pero_no_marco_salida():
    assert es_sin_salida("09:00:00", "xmarcar", AYER, HOY) is True

def test_con_salida_normal_no_es_sin_salida():
    assert es_sin_salida("09:00:00", "18:03:00", AYER, HOY) is False

def test_falta_no_es_sin_salida():
    assert es_sin_salida("falta", "falta", AYER, HOY) is False

def test_dia_de_hoy_nunca_es_sin_salida():
    assert es_sin_salida("09:00:00", "xmarcar", HOY, HOY) is False
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k sin_salida -v`
Expected: FAIL con `ImportError: cannot import name 'es_sin_salida'`

- [ ] **Step 3: Implementar `es_sin_salida`**

Agregar a `src/stats_engine.py`:
```python
def es_sin_salida(ingreso, salida, fecha, hoy):
    """True si el empleado marcó entrada válida pero no marcó salida en un día pasado."""
    if clasificar_dia(ingreso, fecha, hoy) not in ("puntual", "tardanza"):
        return False
    sal = str(salida).strip().upper()
    return sal in _CODIGOS_FALTA
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -k sin_salida -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: es_sin_salida con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 6: `dias_laborables`

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py`:
```python
from src.stats_engine import dias_laborables


def test_dias_laborables_excluye_domingo():
    # 2026-06-08 (Lun) a 2026-06-14 (Dom). hoy fuera del rango.
    dias = dias_laborables(date(2026, 6, 8), date(2026, 6, 14), date(2026, 6, 30))
    assert len(dias) == 6                      # Lun a Sáb
    assert date(2026, 6, 14) not in dias       # Domingo excluido

def test_dias_laborables_excluye_hoy():
    dias = dias_laborables(date(2026, 6, 8), date(2026, 6, 13), date(2026, 6, 13))
    assert date(2026, 6, 13) not in dias       # hoy (sábado) excluido
    assert len(dias) == 5                       # Lun a Vie

def test_dias_laborables_rango_de_un_dia():
    dias = dias_laborables(date(2026, 6, 10), date(2026, 6, 10), date(2026, 6, 30))
    assert dias == [date(2026, 6, 10)]
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k dias_laborables -v`
Expected: FAIL con `ImportError: cannot import name 'dias_laborables'`

- [ ] **Step 3: Implementar `dias_laborables`**

Agregar a `src/stats_engine.py`. Ampliar el import de datetime:
```python
from datetime import datetime, time, timedelta
```
Y añadir la función (importar `DIAS_LABORABLES` ampliando el import de config):
```python
from .config import HORA_ENTRADA, TOLERANCIA_MIN, CODIGOS_NO_LABORABLES, DIAS_LABORABLES


def dias_laborables(fecha_inicio, fecha_fin, hoy):
    """Lista de días laborables (L-S) entre inicio y fin inclusive, excluyendo hoy."""
    dias = []
    actual = fecha_inicio
    while actual <= fecha_fin:
        if actual.weekday() in DIAS_LABORABLES and actual != hoy:
            dias.append(actual)
        actual += timedelta(days=1)
    return dias
```
Nota: reemplaza el `from .config import ...` ya existente por esta línea ampliada (no dupliques el import).

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -k dias_laborables -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: dias_laborables con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 7: `calcular_metricas` (agregación por empleado)

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py`:
```python
import pandas as pd
from src.stats_engine import calcular_metricas, COLUMNAS_METRICAS


def _df(filas):
    """Construye un DataFrame de marcaciones como el que entrega data_manager."""
    return pd.DataFrame(filas, columns=["nombre", "ingreso", "salida", "fecha_dt"])


def test_calcular_metricas_df_vacio_devuelve_columnas():
    res = calcular_metricas(_df([]), date(2026, 6, 8), date(2026, 6, 12), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_METRICAS
    assert res.empty

def test_calcular_metricas_empleado_puntual_toda_la_semana():
    # Lun-Vie (2026-06-08 a 06-12), todos puntuales. hoy fuera del rango.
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
    # Solo registra Lun y Mar; Mié/Jue/Vie no aparecen -> 3 faltas.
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
    # Lun-Mar de vacaciones, Mié-Vie puntual -> esperados = 3, no 5.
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
    # Todo vacaciones -> esperados 0, sin crash.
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
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k calcular_metricas -v`
Expected: FAIL con `ImportError: cannot import name 'calcular_metricas'`

- [ ] **Step 3: Implementar `calcular_metricas`**

Agregar a `src/stats_engine.py`. Primero, al inicio del archivo, importar pandas:
```python
import pandas as pd
```
Luego definir las columnas y la función:
```python
COLUMNAS_METRICAS = [
    "Empleado", "Dias Esperados", "Dias Asistidos", "Faltas",
    "Tardanzas", "Min Tardanza", "Sin Salida", "% Puntualidad", "% Ausentismo",
]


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
    if df is None or df.empty:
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
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -v`
Expected: PASS (todos).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: calcular_metricas con matriz empleado x dia y tests de casos borde

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 8: `construir_detalle` (día por día para la hoja Detalle)

**Files:**
- Modify: `src/stats_engine.py`
- Test: `tests/test_stats_engine.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_stats_engine.py`:
```python
from src.stats_engine import construir_detalle, COLUMNAS_DETALLE


def test_construir_detalle_columnas_y_filas():
    filas = [
        ["Ana Perez", "09:25:00", "18:00:00", date(2026, 6, 8)],   # Lun tardanza
    ]
    res = construir_detalle(_df(filas), date(2026, 6, 8), date(2026, 6, 9), hoy=date(2026, 6, 30))
    assert list(res.columns) == COLUMNAS_DETALLE
    # Lun (registro) + Mar (sin registro = falta) = 2 filas
    assert len(res) == 2
    lun = res.iloc[0]
    assert lun["Empleado"] == "Ana Perez"
    assert lun["Día"] == "Lun"
    assert "Tardanza" in lun["Estado"]
    mar = res.iloc[1]
    assert mar["Estado"] == "Falta"
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_stats_engine.py -k construir_detalle -v`
Expected: FAIL con `ImportError: cannot import name 'construir_detalle'`

- [ ] **Step 3: Implementar `construir_detalle`**

Agregar a `src/stats_engine.py`:
```python
COLUMNAS_DETALLE = ["Empleado", "Fecha", "Día", "Entrada", "Salida", "Estado"]
_NOMBRE_DIA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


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
    if df is None or df.empty:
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
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_stats_engine.py -v`
Expected: PASS (todos).

- [ ] **Step 5: Commit**

```bash
git add src/stats_engine.py tests/test_stats_engine.py
git commit -m "feat: construir_detalle dia por dia con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 9: `report_generator.py` — reporte por sede

**Files:**
- Create: `src/report_generator.py`
- Test: `tests/test_report_generator.py`

- [ ] **Step 1: Escribir el test que falla**

Create `tests/test_report_generator.py`:
```python
from io import BytesIO
from datetime import date

import pandas as pd
from openpyxl import load_workbook

from src.report_generator import generar_reporte_sede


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
    buf = generar_reporte_sede(_resumen(), _detalle(), "Callao",
                               date(2026, 6, 8), date(2026, 6, 12))
    assert isinstance(buf, BytesIO)
    assert buf.getbuffer().nbytes > 0


def test_generar_reporte_sede_tiene_dos_hojas():
    buf = generar_reporte_sede(_resumen(), _detalle(), "Callao",
                               date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    assert wb.sheetnames == ["Resumen", "Detalle"]


def test_generar_reporte_sede_resumen_tiene_datos():
    buf = generar_reporte_sede(_resumen(), _detalle(), "Callao",
                               date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    contenido = list(wb["Resumen"].iter_rows(values_only=True))
    plano = [str(c) for fila in contenido for c in fila if c is not None]
    assert any("Ana Perez" in c for c in plano)
    assert any("Callao" in c for c in plano)
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_report_generator.py -v`
Expected: FAIL con `ModuleNotFoundError: No module named 'src.report_generator'`

- [ ] **Step 3: Implementar `generar_reporte_sede`**

Create `src/report_generator.py`:
```python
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
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_report_generator.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/report_generator.py tests/test_report_generator.py
git commit -m "feat: generar_reporte_sede (XLSX 2 hojas) con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 10: `report_generator.py` — reporte consolidado

**Files:**
- Modify: `src/report_generator.py`
- Test: `tests/test_report_generator.py`

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_report_generator.py`:
```python
from src.report_generator import generar_consolidado


def test_generar_consolidado_dos_hojas_y_una_fila_por_sede():
    metricas = {
        "Callao": _resumen(),
        "Lima": _resumen(),
    }
    buf = generar_consolidado(metricas, date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    assert wb.sheetnames == ["Consolidado", "Resumen por empleado"]
    # Hoja Consolidado: título + encabezado + 2 sedes
    filas = [f for f in wb["Consolidado"].iter_rows(values_only=True) if any(f)]
    plano = [str(c) for fila in filas for c in fila if c is not None]
    assert any("Callao" in c for c in plano)
    assert any("Lima" in c for c in plano)


def test_generar_consolidado_resumen_por_empleado_lleva_columna_sede():
    metricas = {"Callao": _resumen()}
    buf = generar_consolidado(metricas, date(2026, 6, 8), date(2026, 6, 12))
    wb = load_workbook(buf)
    plano = [str(c) for fila in wb["Resumen por empleado"].iter_rows(values_only=True)
             for c in fila if c is not None]
    assert any("Sede" in c for c in plano)
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python -m pytest tests/test_report_generator.py -k consolidado -v`
Expected: FAIL con `ImportError: cannot import name 'generar_consolidado'`

- [ ] **Step 3: Implementar `generar_consolidado`**

Agregar a `src/report_generator.py`:
```python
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
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python -m pytest tests/test_report_generator.py -v`
Expected: PASS (todos).

- [ ] **Step 5: Commit**

```bash
git add src/report_generator.py tests/test_report_generator.py
git commit -m "feat: generar_consolidado de todas las sedes con tests

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 11: Fixes de UX en telegram_bot (callback, login, sede)

**Files:**
- Modify: `src/telegram_bot.py`

Estos cambios son aislados y no rompen el flujo existente; se hacen antes de tocar reportes.

- [ ] **Step 1: Validar sede contra la whitelist**

En `src/telegram_bot.py`, en `manejar_callbacks`, dentro del bloque `if data.startswith("sede_"):` (alrededor de la línea 317), reemplazar:
```python
            sede_seleccionada = data.replace("sede_", "").replace("_", " ")
            self.sessions[cid]['sede'] = sede_seleccionada
```
por:
```python
            sede_seleccionada = data.replace("sede_", "").replace("_", " ")
            if sede_seleccionada not in SEDES_DISPONIBLES:
                logger.warning(f"Callback con sede inválida ignorado: '{sede_seleccionada}'")
                return
            self.sessions[cid]['sede'] = sede_seleccionada
```

- [ ] **Step 2: Responder cada callback (quitar el "relojito")**

En `manejar_callbacks`, justo después de las primeras líneas que extraen `cid`, `mid`, `data` (después de `data = call.data`), agregar:
```python
        try:
            self.bot.answer_callback_query(call.id)
        except Exception:
            pass
```

- [ ] **Step 3: Guardas anti-crash en el login**

En `capturar_usuario`, reemplazar el cuerpo:
```python
    def capturar_usuario(self, message):
        if not message.text: return
        self.sessions[message.chat.id]['user_tmp'] = message.text.strip()
        msg = self.bot.send_message(message.chat.id, "🔑 Ingrese su contraseña:")
        self.bot.register_next_step_handler(msg, self.verificar_credenciales)
```
por:
```python
    def capturar_usuario(self, message):
        if not message.text: return
        if message.chat.id not in self.sessions:
            self.mostrar_boton_inicio_obj(message.chat.id)
            return
        self.sessions[message.chat.id]['user_tmp'] = message.text.strip()
        msg = self.bot.send_message(message.chat.id, "🔑 Ingrese su contraseña:")
        self.bot.register_next_step_handler(msg, self.verificar_credenciales)
```

En `verificar_credenciales`, después de `if not message.text: return`, agregar:
```python
        if chat_id not in self.sessions or 'user_tmp' not in self.sessions[chat_id]:
            self.mostrar_boton_inicio_obj(chat_id)
            return
```

- [ ] **Step 4: Verificar que el bot importa sin error**

Run: `python -c "from src.telegram_bot import AttendanceBot; print('OK')"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add src/telegram_bot.py
git commit -m "fix: validar sede, responder callbacks y evitar crash en login

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 12: Nuevo flujo de reportes en telegram_bot (alcance → periodo → rango)

**Files:**
- Modify: `src/telegram_bot.py`

Reemplaza el flujo viejo (`mes/semana` → `todos/empleado`). Se introducen estados de sesión nuevos: `rep_alcance` ('sede' | 'consolidado'), `rep_fecha_inicio`, `rep_fecha_fin`.

- [ ] **Step 1: Importar los módulos nuevos y utilidades**

Al inicio de `src/telegram_bot.py`, junto a los imports existentes, agregar:
```python
from io import BytesIO
from . import report_generator
from . import stats_engine
```
(Ya existe `from .stats_engine import StatsEngine`; puedes dejarlo o quitarlo — usaremos las funciones de módulo `stats_engine.calcular_metricas`.)

- [ ] **Step 2: Reemplazar `mostrar_sub_reportes` por el menú de alcance**

Reemplazar el método `mostrar_sub_reportes` por:
```python
    def mostrar_sub_reportes(self, chat_id, message_id):
        """Primer paso de reportes: elegir alcance (sede actual o consolidado)."""
        sede = self.sessions[chat_id].get('sede', 'sede actual')
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton(f"🏢 Esta sede ({sede})", callback_data="rep_alcance_sede"),
            InlineKeyboardButton("🌐 Consolidado (8 sedes)", callback_data="rep_alcance_consolidado"),
            InlineKeyboardButton("🔙 Volver", callback_data="ir_inicio"),
        )
        try:
            self.bot.edit_message_text("📊 **¿Qué reporte desea?**", chat_id, message_id,
                                       reply_markup=markup, parse_mode="Markdown")
        except ApiTelegramException:
            pass

    def mostrar_menu_periodo(self, chat_id, message_id):
        """Segundo paso: elegir el periodo del reporte."""
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton("📅 Mes actual", callback_data="repper_mes"),
            InlineKeyboardButton("🗓️ Semana actual", callback_data="repper_semana"),
            InlineKeyboardButton("📆 Rango personalizado", callback_data="repper_rango"),
            InlineKeyboardButton("🔙 Volver", callback_data="menu_reportes"),
        )
        try:
            self.bot.edit_message_text("📆 **Seleccione el periodo:**", chat_id, message_id,
                                       reply_markup=markup, parse_mode="Markdown")
        except ApiTelegramException:
            pass
```

- [ ] **Step 3: Manejar los nuevos callbacks en `manejar_callbacks`**

En `manejar_callbacks`, reemplazar el bloque viejo de reportes:
```python
        elif data in ["rep_mes", "rep_semana"]:
            self.sessions[cid]['periodo'] = "mes" if data == "rep_mes" else "semana"
            self._mostrar_filtro_reporte(cid, mid)

        elif data == "filtro_todos":
            self.bot.send_chat_action(cid, 'typing') # UX
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_reporte_todos(cid)

        elif data == "filtro_empleado":
            self._mostrar_lista_empleados(cid, mid)

        elif data.startswith("calc_"):
            self.bot.send_chat_action(cid, 'typing') # UX
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_reporte_individual(cid, data.split("_")[1])
```
por:
```python
        elif data == "rep_alcance_sede":
            self.sessions[cid]['rep_alcance'] = "sede"
            self.mostrar_menu_periodo(cid, mid)

        elif data == "rep_alcance_consolidado":
            self.sessions[cid]['rep_alcance'] = "consolidado"
            self.mostrar_menu_periodo(cid, mid)

        elif data in ("repper_mes", "repper_semana"):
            hoy = datetime.now().date()
            if data == "repper_mes":
                inicio = hoy.replace(day=1)
            else:
                inicio = hoy - timedelta(days=hoy.weekday())
            self.sessions[cid]['rep_fecha_inicio'] = inicio
            self.sessions[cid]['rep_fecha_fin'] = hoy
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_y_enviar_reporte(cid)

        elif data == "repper_rango":
            self.sessions[cid]['rep_fecha_inicio'] = None
            self.sessions[cid]['rep_fecha_fin'] = None
            markup = CalendarHelper.create_calendar()
            self.bot.edit_message_text("📆 **Fecha de INICIO:**", cid, mid,
                                       reply_markup=markup, parse_mode="Markdown")

        elif data == "rep_confirmar_rango":
            try: self.bot.delete_message(cid, mid)
            except: pass
            self._generar_y_enviar_reporte(cid)
```

- [ ] **Step 4: Adaptar el handler del calendario para capturar inicio/fin de rango**

En `manejar_callbacks`, reemplazar el bloque `elif data.startswith("CAL_"):`:
```python
        elif data.startswith("CAL_"):
            _, year, month, day = data.split('_')
            self.sessions[cid]['fecha_ver'] = date(int(year), int(month), int(day))
            self.mostrar_sub_marcacion(cid, mid)
```
por:
```python
        elif data.startswith("CAL_"):
            _, year, month, day = data.split('_')
            elegida = date(int(year), int(month), int(day))
            # ¿Estamos eligiendo rango de reporte?
            if 'rep_alcance' in self.sessions[cid] and self.sessions[cid].get('rep_fecha_inicio') is None \
                    and 'rep_fecha_fin' in self.sessions[cid]:
                self.sessions[cid]['rep_fecha_inicio'] = elegida
                markup = CalendarHelper.create_calendar(elegida.year, elegida.month)
                self.bot.edit_message_text("📆 **Fecha de FIN:**", cid, mid,
                                           reply_markup=markup, parse_mode="Markdown")
            elif 'rep_alcance' in self.sessions[cid] and self.sessions[cid].get('rep_fecha_inicio') is not None \
                    and self.sessions[cid].get('rep_fecha_fin') is None:
                inicio = self.sessions[cid]['rep_fecha_inicio']
                fin = elegida
                if fin < inicio:
                    inicio, fin = fin, inicio
                self.sessions[cid]['rep_fecha_inicio'] = inicio
                self.sessions[cid]['rep_fecha_fin'] = fin
                markup = InlineKeyboardMarkup(row_width=1)
                markup.add(InlineKeyboardButton("✅ Generar", callback_data="rep_confirmar_rango"))
                markup.add(InlineKeyboardButton("🔙 Volver", callback_data="menu_reportes"))
                rango_txt = f"{inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
                self.bot.edit_message_text(f"📆 Rango: **{rango_txt}**\n¿Generar reporte?",
                                           cid, mid, reply_markup=markup, parse_mode="Markdown")
            else:
                # Calendario de la consulta diaria (Marcación)
                self.sessions[cid]['fecha_ver'] = elegida
                self.mostrar_sub_marcacion(cid, mid)
```

- [ ] **Step 5: Verificar que el bot importa sin error**

Run: `python -c "from src.telegram_bot import AttendanceBot; print('OK')"`
Expected: `OK`

- [ ] **Step 6: Commit**

```bash
git add src/telegram_bot.py
git commit -m "feat: nuevo flujo de reportes (alcance/periodo/rango personalizado)

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 13: Generar y enviar el reporte (sede y consolidado)

**Files:**
- Modify: `src/telegram_bot.py`

- [ ] **Step 1: Implementar `_generar_y_enviar_reporte` y helpers**

En `src/telegram_bot.py`, **eliminar** los métodos viejos `_mostrar_filtro_reporte`, `_mostrar_lista_empleados`, `_generar_reporte_todos` y `_generar_reporte_individual`. En su lugar agregar:
```python
    def _nota_hoy_si_aplica(self, fecha_inicio, fecha_fin):
        hoy = datetime.now().date()
        if fecha_inicio <= hoy <= fecha_fin:
            return f"No incluye {hoy.strftime('%d/%m/%Y')} (jornada en curso)"
        return None

    def _generar_y_enviar_reporte(self, cid):
        """Punto de entrada único: decide sede vs consolidado y envía el XLSX."""
        alcance = self.sessions[cid].get('rep_alcance', 'sede')
        inicio = self.sessions[cid].get('rep_fecha_inicio')
        fin = self.sessions[cid].get('rep_fecha_fin')

        if inicio is None or fin is None:
            self.bot.send_message(cid, "⚠️ No se definió el periodo. Intente de nuevo.")
            self.mostrar_menu_continuar(cid)
            return

        self.bot.send_chat_action(cid, 'upload_document')
        self.bot.send_message(cid, "⏳ Generando reporte… esto puede tardar unos segundos.")

        try:
            if alcance == "consolidado":
                self._enviar_reporte_consolidado(cid, inicio, fin)
            else:
                self._enviar_reporte_sede(cid, inicio, fin)
        except Exception as e:
            logger.error(f"❌ Error generando reporte: {e}", exc_info=True)
            self.bot.send_message(cid, "❌ Ocurrió un error generando el reporte. Intente más tarde.")

        self.mostrar_menu_continuar(cid)

    def _enviar_reporte_sede(self, cid, inicio, fin):
        sede = self.sessions[cid].get('sede', 'San Eugenio')
        df = self.data_manager.obtener_datos_periodo_rango(inicio, fin, sede)
        if df is None or df.empty:
            self.bot.send_message(cid, f"ℹ️ No hay datos de **{sede}** en ese periodo.",
                                  parse_mode="Markdown")
            return
        nota = self._nota_hoy_si_aplica(inicio, fin)
        resumen = stats_engine.calcular_metricas(df, inicio, fin)
        detalle = stats_engine.construir_detalle(df, inicio, fin)
        buf = report_generator.generar_reporte_sede(resumen, detalle, sede, inicio, fin, nota)
        nombre = f"Reporte_{sede.replace(' ', '')}_{inicio.strftime('%d%m%y')}-{fin.strftime('%d%m%y')}.xlsx"
        buf.name = nombre
        self.bot.send_document(cid, buf, visible_file_name=nombre,
                               caption=f"📊 {sede} — {inicio.strftime('%d/%m')} al {fin.strftime('%d/%m')}")

    def _enviar_reporte_consolidado(self, cid, inicio, fin):
        metricas = {}
        fallidas = []
        for sede in SEDES_DISPONIBLES:
            try:
                df = self.data_manager.obtener_datos_periodo_rango(inicio, fin, sede)
                metricas[sede] = stats_engine.calcular_metricas(df, inicio, fin)
            except Exception as e:
                logger.error(f"Sede '{sede}' falló en consolidado: {e}")
                fallidas.append(sede)
        nota = self._nota_hoy_si_aplica(inicio, fin)
        buf = report_generator.generar_consolidado(metricas, inicio, fin, nota)
        nombre = f"Reporte_Consolidado_{inicio.strftime('%d%m%y')}-{fin.strftime('%d%m%y')}.xlsx"
        buf.name = nombre
        caption = f"🌐 Consolidado — {inicio.strftime('%d/%m')} al {fin.strftime('%d/%m')}"
        if fallidas:
            caption += f"\n⚠️ Sin datos: {', '.join(fallidas)}"
        self.bot.send_document(cid, buf, visible_file_name=nombre, caption=caption)
```

- [ ] **Step 2: Agregar `obtener_datos_periodo_rango` a data_manager**

En `src/data_manager.py`, agregar dentro de la clase `DataManager` (junto a los otros métodos públicos):
```python
    def obtener_datos_periodo_rango(self, fecha_inicio, fecha_fin, sede="San Eugenio"):
        """Obtiene datos de asistencia para un rango de fechas arbitrario.

        Args:
            fecha_inicio: date de inicio
            fecha_fin: date de fin
            sede: sede a consultar
        Returns:
            DataFrame de marcaciones del periodo.
        """
        return self._ejecutar_consulta(fecha_inicio, fecha_fin, sede)
```

- [ ] **Step 3: Verificar que el bot importa sin error**

Run: `python -c "from src.telegram_bot import AttendanceBot; print('OK')"`
Expected: `OK`

- [ ] **Step 4: Verificar que toda la suite de tests sigue verde**

Run: `python -m pytest tests/ -v`
Expected: PASS (todos los tests de stats_engine y report_generator).

- [ ] **Step 5: Commit**

```bash
git add src/telegram_bot.py src/data_manager.py
git commit -m "feat: generar y enviar reporte por sede y consolidado como XLSX

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Tarea 14: Limpieza de código muerto y verificación end-to-end

**Files:**
- Modify: `src/telegram_bot.py`
- Modify: `src/stats_engine.py`

- [ ] **Step 1: Eliminar referencias a la clase `StatsEngine` vieja**

La clase `StatsEngine` ya no se usa (ahora se usan funciones de módulo). En `src/telegram_bot.py`:
- En `__init__`, eliminar la línea `self.stats = StatsEngine()`.
- En los imports, eliminar `from .stats_engine import StatsEngine` (se mantiene `from . import stats_engine`).

Verificar que no queden otras referencias:
Run: `grep -rn "self.stats\|StatsEngine\|_generar_reporte_todos\|_generar_reporte_individual\|_mostrar_lista_empleados\|_mostrar_filtro_reporte\|rep_mes\|filtro_todos\|filtro_empleado" src/`
Expected: sin resultados.

- [ ] **Step 2: Verificar importación y tests completos**

Run:
```bash
python -c "from src.telegram_bot import AttendanceBot; print('OK')"
python -m pytest tests/ -v
```
Expected: `OK` y todos los tests PASS.

- [ ] **Step 3: Verificación manual end-to-end (requiere credenciales reales)**

> Esto requiere conexión a la BD y token válido. Si no están disponibles, anotar como pendiente para QA manual.

1. Run: `python main.py`
2. En Telegram: `/start` → Iniciar Sesión → login → elegir sede.
3. 📊 Reportes → 🏢 Esta sede → 📅 Mes actual → confirmar que llega un `.xlsx` con hojas **Resumen** y **Detalle**.
4. Abrir el `.xlsx` y verificar: métricas coherentes, nota "No incluye hoy" si el mes incluye hoy.
5. 📊 Reportes → 🌐 Consolidado → 🗓️ Semana actual → confirmar `.xlsx` con hojas **Consolidado** y **Resumen por empleado**.
6. 📊 Reportes → cualquier alcance → 📆 Rango personalizado → elegir inicio y fin → confirmar generación.
7. Verificar que los botones ya no muestran el "relojito" de carga.

- [ ] **Step 4: Commit**

```bash
git add src/telegram_bot.py src/stats_engine.py
git commit -m "refactor: eliminar reportes viejos y codigo muerto de StatsEngine

Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>"
```

---

## Self-Review del plan (cobertura del spec)

- **Métricas (spec §3):** Tareas 2–8 (parse_hora, clasificar_dia, minutos_tardanza, es_sin_salida, dias_laborables, calcular_metricas, construir_detalle). ✅
- **Lógica de cálculo (spec §4):** Tarea 7 implementa la matriz empleado × día desde calendario, resolviendo la duda del SP. ✅
- **Flujo de UX (spec §5):** Tarea 12 (alcance → periodo → rango). ✅
- **Estructura XLSX por sede y consolidado (spec §6):** Tareas 9 y 10. ✅
- **Mejoras de UX (spec §7):** Tarea 11 (answer_callback_query, guardas de login, validación de sede). ✅
- **Manejo de errores (spec §8):** Tarea 13 (try/except en generación, consolidado tolerante a fallos, mensaje de "sin datos"). ✅
- **Testing (spec §9):** Tareas 2–10 con tests TDD; Tarea 0 instala pytest. ✅
- **Dependencias (spec §10):** Tarea 0 agrega pytest; openpyxl ya estaba. ✅

**Fuera de alcance (confirmado en spec §7):** seguridad de BD (`sa`), thread-safety de sesiones, limpieza proactiva de sesiones. No hay tareas para esto, intencionalmente.
