# 🤖 Bot de Asistencia por Telegram · Telegram Attendance Bot

Bot de Telegram para consultar marcaciones de asistencia y generar reportes de
faltas, tardanzas y salidas no registradas, conectado a SQL Server.

> **English summary** — A Telegram bot that lets staff query attendance records
> (clock-in/clock-out) and generates per-branch Excel reports on absences,
> tardiness and missing clock-outs. Backend in Python, data in SQL Server,
> reports built with pandas + openpyxl. **A no-database demo mode is included:
> run `python demo.py` to try it instantly.**

[![Tests](https://github.com/AngelMejiaN/Control_Asistencia/actions/workflows/tests.yml/badge.svg)](https://github.com/AngelMejiaN/Control_Asistencia/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

> ⚠️ **Aviso / Disclaimer:** este es un **proyecto de portafolio**. Todos los
> nombres de empresa, base de datos, sedes y empleados que aparecen son
> **ficticios**. No se incluyen credenciales ni datos reales.

<p align="center">
  <img src="docs/screenshot-demo.svg" alt="Demo del bot en Telegram" width="320">
</p>

---

## ✨ Características / Features

- **Autenticación** de usuarios contra la base de datos (procedimiento almacenado).
- **Multi-sede**: 8 ubicaciones seleccionables.
- **Consulta de marcaciones** de entrada/salida por fecha, con calendario interactivo.
- **Reportes en Excel**: por sede o consolidado; mensual, semanal o rango personalizado.
- **Métricas**: faltas, tardanzas, minutos de tardanza, salidas sin marcar, % puntualidad y % ausentismo.
- **Modo demo** sin base de datos (datos ficticios en memoria).
- **Robustez**: reinicio automático con backoff exponencial, sesiones con timeout y logging completo.
- **Seguridad**: consultas SQL parametrizadas (anti inyección) y credenciales fuera del repositorio.

---

## 🏗️ Arquitectura / Architecture

```mermaid
flowchart TD
    U([Usuario en Telegram]) -->|/start, botones| BOT

    subgraph APP[Aplicacion Python]
        MAIN[main.py - loop de reinicio + backoff]
        BOT[telegram_bot.py - handlers, sesiones, UI]
        DM[data_manager.py - consultas SQL]
        DEMO[demo_data_manager.py - datos ficticios]
        STATS[stats_engine.py - metricas]
        REP[report_generator.py - reportes Excel]
        CFG[config.py - entorno + reglas]
    end

    MAIN --> BOT
    BOT --> CFG
    BOT -->|DEMO_MODE=false| DM
    BOT -->|DEMO_MODE=true| DEMO
    BOT --> STATS
    BOT --> REP
    DM -->|SQLAlchemy + SP parametrizados| DB[(SQL Server - AttendanceDB)]
    REP --> XLSX[/Reporte .xlsx/]
    XLSX --> U
```

**Flujo de datos:** `AttendanceBot` mantiene un `DataManager` (o `DemoDataManager`)
y los módulos `stats_engine` / `report_generator`. Cada acción del usuario pasa
por `_sesion_valida()` antes de llegar a la lógica de negocio. `stats_engine` y
`report_generator` son funciones puras sobre DataFrames: no conocen Telegram ni
la base de datos, lo que facilita las pruebas.

---

## 🚀 Inicio rápido — Modo demo / Quick start — Demo mode

Prueba el proyecto **sin SQL Server ni token de Telegram**:

```bash
pip install pandas openpyxl python-dateutil python-dotenv
python demo.py
```

Genera datos ficticios, calcula las métricas con el motor real y produce
`reporte_demo.xlsx`. Para ejecutar el **bot completo** en modo demo, pon
`DEMO_MODE=true` en `credenciales.env` y usa las credenciales `demo` / `demo`.

---

## ⚙️ Instalación completa (con base de datos) / Full setup

1. Clonar el repositorio e instalar dependencias:

   ```bash
   git clone https://github.com/AngelMejiaN/Control_Asistencia.git
   cd Control_Asistencia
   python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Crear la base de datos en SQL Server usando el esquema de ejemplo:

   ```sql
   -- Ver schema.sql: tablas (Sedes, Empleados, Asistencias, Usuarios)
   -- y procedimientos (sp_ValidarUsuario, sp_ListarAsistenciaPorFechaSede, sp_ListarxMarcar)
   ```

3. Configurar credenciales:

   ```bash
   cp credenciales.env.example credenciales.env
   ```

   ```env
   DEMO_MODE=false
   TELEGRAM_TOKEN=tu_token_de_telegram
   DB_SERVER=tu_servidor_sql
   DB_NAME=AttendanceDB
   DB_USER=usuario_db          # recomendado: usuario con permisos mínimos, NO 'sa'
   DB_PASS=contraseña_segura
   ```

4. Ejecutar:

   ```bash
   python main.py
   ```

> 🔐 **Seguridad:** `credenciales.env` está en `.gitignore` y **nunca** debe
> subirse. Usa un usuario de base de datos con permisos mínimos y no expongas
> SQL Server directamente a Internet.

---

## 🗂️ Estructura del proyecto / Project structure

```
main.py                      # Punto de entrada + loop de reinicio
demo.py                      # Demo ejecutable sin BD ni Telegram
schema.sql                   # Esquema SQL de ejemplo (ficticio)
src/
├── config.py                # Variables de entorno, reglas de negocio, conexión
├── telegram_bot.py          # AttendanceBot: handlers, sesiones, flujo de UI
├── data_manager.py          # DataManager: consultas a SQL Server
├── demo_data.py             # Generador de datos ficticios (modo demo)
├── demo_data_manager.py     # DemoDataManager: interfaz sin BD
├── stats_engine.py          # Cálculo de métricas (funciones puras)
└── report_generator.py      # Generación de reportes Excel
tests/                       # Pruebas con pytest (36 tests)
```

---

## 🧪 Pruebas / Tests

```bash
pytest -q
```

Las pruebas cubren el motor de métricas (`stats_engine`) y la generación de
reportes (`report_generator`) sin necesidad de base de datos. Se ejecutan
automáticamente en cada *push* mediante GitHub Actions (`.github/workflows/tests.yml`).

---

## 🛠️ Tecnologías / Tech stack

Python · pyTelegramBotAPI · SQLAlchemy · pyodbc · pandas · openpyxl ·
python-dotenv · pytest · PyInstaller.

---

## 📦 Compilación a ejecutable / Build standalone

```cmd
compilar.bat            # Windows
pyinstaller botzinho4.spec --clean --noconfirm   # manual
```

El ejecutable se genera en `dist/`. Ver `COMPILAR.md` para más detalle.

---

## 📄 Licencia / License

MIT — ver [LICENSE](LICENSE).
