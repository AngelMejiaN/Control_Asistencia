# Diseño: Reestructuración del módulo de Reportes — botzinho5

**Fecha:** 2026-06-13
**Estado:** Aprobado (pendiente revisión final del usuario)
**Alcance:** Reemplazar el apartado de reportes (actualmente solo cuenta `Faltas` y `Sin Salida` en texto plano) por un sistema de reportes en Excel con métricas pertinentes, más mejoras de experiencia de usuario (UX).

---

## 1. Contexto y problema

El bot de asistencia (Telegram + SQL Server) tiene un módulo de reportes que solo entrega dos números por empleado —`Faltas` y `Sin Salida`— como texto en el chat, para "mes actual" o "semana actual". Gerencia y supervisores consideran que **esta información no es pertinente** para tomar decisiones.

**Audiencia objetivo:** Gerencia (comparar sedes, tendencias) y Supervisores de sede (control operativo).

**Reglas de negocio confirmadas:**
- Horario: Lunes–Viernes 09:00–18:00; Sábado 09:00–13:00.
- Días laborables: Lunes a Sábado.
- Tolerancia de ingreso: hasta las **09:10** (después de esa hora = tardanza).
- Minutos de tardanza: se cuentan desde la **hora oficial (09:00)**.
- Códigos de marcación:
  - `falta` = ausencia en un día **pasado**.
  - `xmarcar` = pendiente del **día de hoy**. Si aparece `xmarcar` en un día pasado → se cuenta como **falta**.
  - `V` = vacaciones, `DS` = descanso → **no cuentan** como día esperado ni como ausencia.
- El **día de hoy se excluye** de los cálculos (jornada en curso); el reporte lo indica con una nota.

---

## 2. Solución elegida (Opción B)

Motor de reportes con salida en archivo **XLSX**, separando responsabilidades en módulos aislados y testeables.

### Estructura de módulos

```
src/
├── config.py           # + horarios y reglas de negocio (constantes)
├── data_manager.py      # sin cambios de lógica; asegura traer fecha + hora crudas
├── stats_engine.py      # REESCRITO: calcula métricas (lógica pura, sin Telegram/Excel)
├── report_generator.py  # NUEVO: construye el .xlsx en memoria (BytesIO)
└── telegram_bot.py      # nuevo flujo de reportes + envío de documento
```

**Responsabilidades:**
- `stats_engine.py`: recibe DataFrame de marcaciones + rango de fechas → devuelve DataFrame de métricas. No conoce Excel ni Telegram. Testeable sin BD.
- `report_generator.py`: recibe DataFrames de métricas → devuelve `.xlsx` en `BytesIO`. No conoce Telegram. No escribe a disco (compatible con el ejecutable compilado, sin acumular archivos).
- `telegram_bot.py`: orquesta (datos → stats → generator → `send_document`).

### Constantes nuevas en `config.py`

```python
from datetime import time

HORA_ENTRADA = time(9, 0)         # hora oficial
TOLERANCIA_MIN = 10               # tope 09:10
HORA_SALIDA_LV = time(18, 0)
HORA_SALIDA_SAB = time(13, 0)
DIAS_LABORABLES = [0, 1, 2, 3, 4, 5]   # Lunes(0) a Sábado(5) — weekday()
CODIGOS_NO_LABORABLES = ['V', 'DS']
```

---

## 3. Métricas (por empleado, en un rango de fechas)

| Métrica | Definición |
|---|---|
| **Días esperados** | Días laborables (L–S) en el rango − días `V`/`DS` del empleado − hoy (si aplica) |
| **Días asistidos** | Días con marca de entrada válida (puntual + tardanza) |
| **Faltas** | Días esperados sin marca (`falta`, o `xmarcar` en día pasado) |
| **Tardanzas** | Días con entrada posterior a 09:10 |
| **Min. de tardanza** | Suma de minutos contados desde las 09:00 en los días con tardanza |
| **% Puntualidad** | Días puntuales ÷ días asistidos (0 si asistidos = 0) |
| **% Ausentismo** | Faltas ÷ días esperados (0 si esperados = 0) |
| **Sin salida** | Días pasados con entrada válida pero salida `xmarcar`/`falta` |

---

## 4. Lógica de cálculo (`StatsEngine` reescrito)

### Paso 1 — Clasificar cada día (fila = empleado × día)

```python
def clasificar_dia(ingreso, salida, fecha, hoy):
    cod = str(ingreso).strip().upper()
    if cod in ('V', 'DS'):                       return 'no_laborable'
    if fecha == hoy:                             return 'en_curso'      # excluido
    if cod in ('FALTA', 'XMARCAR', 'NAN', ''):   return 'falta'        # xmarcar pasado = falta
    hora_ing = parse_hora(ingreso)
    if hora_ing is None:                         return 'falta'        # dato corrupto
    return 'tardanza' if hora_ing > time(9, 10) else 'puntual'
```

La **salida** se evalúa aparte: entrada válida + salida `xmarcar`/`falta` en día pasado → cuenta como **"sin salida"**.

### Paso 2 — Minutos de tardanza (desde las 09:00)

```python
minutos_tarde = max(0, hora_ing_en_minutos - 9*60)   # solo si estado == 'tardanza'
```
El tope 09:10 decide *si* es tardanza; los minutos se cuentan desde las 09:00. Ej: 09:25 → tardanza → 25 min.

### Paso 3 — Días esperados (base calendario, no conteo de filas)

```python
dias_laborables_en_rango = [d for d in rango if d.weekday() in DIAS_LABORABLES and d != hoy]
dias_esperados(empleado) = len(dias_laborables_en_rango) − (días con V/DS de ese empleado)
```

Corrige un defecto de fondo del reporte actual: hoy, si un empleado no aparece en la consulta un día, ese día se ignora en lugar de contarse como falta. Con el calendario como base, una ausencia total sí se detecta.

> **A verificar en implementación (no bloquea el diseño):** se asume que el SP `bsapwa_ListarAsistenciaPorFechaSede` devuelve una fila por empleado por cada día del rango (incluyendo filas `falta`/`V`/`DS`). Si el SP solo devuelve los días con interacción, se debe construir la matriz completa empleado × día en código. El diseño contempla ambos casos; se confirmará contra datos reales antes de implementar.

### Paso 4 — Agregación final por empleado

Implementada **vectorizada con pandas** (`groupby`/`agg`), no con `iterrows()`.

```
dias_esperados   = (paso 3)
dias_asistidos   = #(puntual + tardanza)
faltas           = #(falta)
tardanzas        = #(tardanza)
min_tardanza     = Σ minutos_tarde
sin_salida       = #(sin salida)
pct_puntualidad  = puntual / dias_asistidos        (0 si asistidos = 0)
pct_ausentismo   = faltas / dias_esperados          (0 si esperados = 0)
```

### Casos borde manejados
- 0 días esperados (todo vacaciones) → porcentajes en 0, sin división por cero.
- Rango sin días laborables → reporte vacío con mensaje claro.
- Hora en formato inesperado → tratada como falta + log.

---

## 5. Flujo de UX de reportes

```
📊 Reportes
   ↓  ¿Qué alcance?
   ├── 🏢 Esta sede ({sede actual})      → Reporte por sede (2 hojas)
   └── 🌐 Consolidado (las 8 sedes)      → Reporte consolidado (2 hojas)
   ↓  ¿Qué periodo?
   ├── 📅 Mes actual
   ├── 🗓️ Semana actual
   └── 📆 Rango personalizado            → calendario: inicio y luego fin
   ↓  Confirmación de rango ("Del 01/06 al 15/06 — ¿generar?")
   ↓  "⏳ Generando reporte…" (chat_action: upload_document)
   ↓  📎 Bot envía  Reporte_{...}.xlsx
   ↓  Menú continuar
```

**Decisiones:**
- Se elimina el paso "Todos / Por empleado": el XLSX ya incluye a todos los empleados; Excel permite filtrar. Un paso menos.
- Rango personalizado reusa `CalendarHelper`: primer toque = inicio, segundo = fin; si fin < inicio se intercambian.
- Si el rango incluye hoy, se excluye del cálculo y el Excel lleva nota: *"No incluye {hoy} — jornada en curso."*
- El consolidado recorre las 8 sedes (con aviso de que puede tardar).
- "Marcación" (consulta diaria) **no cambia** su función; solo recibe mejoras cosméticas de la sección 7.

---

## 6. Estructura del XLSX (`report_generator.py`)

Salida en `BytesIO` con `pandas` + `openpyxl`. Reportes segmentados en dos tipos (decisión tomada por el volumen: ~400 empleados en total).

### Reporte 1 — Por sede (operativo, ~50 empleados)
- **Hoja "Resumen"**: una fila por empleado con todas las métricas, ordenada por % ausentismo descendente (lo crítico arriba). Encabezado con sede, rango y nota de "hoy excluido" si aplica.
- **Hoja "Detalle"**: día por día de la sede (Empleado, Fecha, Día, Entrada, Salida, Estado).

### Reporte 2 — Consolidado (gerencial, liviano)
- **Hoja "Consolidado"**: una fila por sede (8 filas): total empleados, % puntualidad prom., % ausentismo prom., total faltas, total tardanzas.
- **Hoja "Resumen por empleado"**: los ~400 empleados, una fila c/u, con columna **Sede**.
- *(Sin hoja de detalle día-a-día: con ~400 empleados serían >10.000 filas; si se necesita el detalle de una sede puntual, se usa el Reporte 1.)*

### Formato visual (`openpyxl`)
- Encabezados en negrita con fondo de color; freeze panes en la fila de encabezado.
- Columnas de % con formato porcentaje.
- Formato condicional: faltas y ausentismo alto resaltados en rojo claro.
- Ancho de columnas autoajustado.

### Nombres de archivo
- `Reporte_{Sede}_{ddMMyy}-{ddMMyy}.xlsx`
- `Reporte_Consolidado_{ddMMyy}-{ddMMyy}.xlsx`

---

## 7. Mejoras de UX generales

### A. Arreglos de bugs visibles
- **`answer_callback_query`**: el bot nunca lo llama → el botón queda con "relojito" de carga. Se agrega en `manejar_callbacks`.
- **Crash en login**: `/start` a mitad del login revienta con `KeyError` en `capturar_usuario`/`verificar_credenciales`. Se agregan guardas que devuelven al inicio.
- **Nombres que rompen Markdown**: nombres con `_` o `*` descuadran el texto. Se escapan antes de mostrar.

### B. Feedback y fluidez
- Mensaje de progreso al generar reportes (especialmente el consolidado) con `chat_action: upload_document`.
- Confirmación del rango personalizado antes de generar.
- Mensajes de "sin datos" explicativos (sede sin empleados, rango sin días laborables, etc.).

### Fuera de alcance de este ciclo (recomendaciones registradas)
Detectadas pero **no implementadas** aquí porque el foco es reportes + UX:
- Seguridad de BD: usuario `sa` con SQL Server expuesto a internet → crear usuario con permisos mínimos, cambiar contraseña, rotar token de Telegram.
- Thread-safety de `self.sessions` (acceso concurrente bajo `infinity_polling`).
- Limpieza proactiva de sesiones expiradas (crecimiento de memoria).

**Sí se incluye** en este ciclo: validación de `sede` contra la whitelist `SEDES_DISPONIBLES` (un callback fabricado mete una sede inválida y rompe el estado del bot).

---

## 8. Manejo de errores

- **BD caída / SP con error**: mensaje claro al usuario, log detallado, nunca stack trace al usuario.
- **Consolidado tolerante a fallos**: si una de las 8 sedes falla, el reporte se genera con las demás + nota "Sede X no disponible".
- **Rango inválido / sin días laborables**: detectado antes de consultar, con aviso.
- **Generación de Excel**: envuelta en try/except; ante fallo, aviso al usuario y retorno al menú sin caída del bot.

---

## 9. Testing

Posible gracias al aislamiento de la lógica.

- **`StatsEngine`** (unit tests con DataFrames sintéticos) — núcleo. Casos: día puntual, tardanza con minutos exactos, `falta`, `xmarcar` pasado→falta, `V`/`DS` no cuentan, hoy excluido, "sin salida", empleado con 0 días esperados.
- **`ReportGenerator`** — verifica que el `.xlsx` se genere con las hojas y columnas esperadas.
- **`data_manager` / `telegram_bot`** — sin tests automáticos (dependen de BD/API); validación manual.

Nuevas dependencias en `requirements.txt`: `pytest`, `openpyxl`.

---

## 10. Resumen de cambios por archivo

| Archivo | Cambio |
|---|---|
| `src/config.py` | + constantes de horario y reglas de negocio |
| `src/stats_engine.py` | Reescrito: cálculo vectorizado de las 8 métricas |
| `src/report_generator.py` | **Nuevo**: genera XLSX (por sede y consolidado) en `BytesIO` |
| `src/telegram_bot.py` | Nuevo flujo de reportes, `send_document`, fixes de UX, validación de sede |
| `requirements.txt` | + `openpyxl`, `pytest` |
| `tests/` | **Nuevo**: tests de `stats_engine` y `report_generator` |
