# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the Bot

```bash
python main.py
```

Logs are written to both stdout and `bot_history.log`.

## Compiling to Standalone Executable

```cmd
# Windows (recommended)
compilar.bat

# Manual
pyinstaller botzinho4.spec --clean --noconfirm
```

Output lands in `dist/`.

## Configuration

Copy `credenciales.env.example` to `credenciales.env` and fill in:

| Variable | Purpose |
|---|---|
| `DEMO_MODE` | `true` runs with in-memory fake data, no DB required |
| `TELEGRAM_TOKEN` | Bot token from @BotFather |
| `DB_SERVER` / `DB_NAME` / `DB_USER` / `DB_PASS` | SQL Server connection |

User credentials are validated against the database via the `sp_ValidarUsuario` stored procedure, not via env vars.

`src/config.py` loads these via `python-dotenv` and builds the SQLAlchemy connection string using the `SQL Server` ODBC driver (Windows standard).

## Architecture

```
main.py                 # Auto-restart loop (max 10 retries, exponential backoff)
└── src/
    ├── config.py       # Env vars + SQL stored procedure names + connection string
    ├── telegram_bot.py # AttendanceBot — all Telegram handlers, session state, UI flow
    ├── data_manager.py # DataManager — SQL queries, data cleaning, name formatting
    └── stats_engine.py # StatsEngine — faults/missing-exit calculations from a DataFrame
```

**Data flow:** `AttendanceBot` holds a `DataManager` and `StatsEngine`. Every user action goes through `AttendanceBot._sesion_valida()` before reaching business logic. `DataManager._ejecutar_consulta()` runs two stored procedures (attendance + missing-clock-ins), concatenates their results into a single DataFrame, then applies secondary Python-side sede filtering as a safety net in case the SP doesn't filter correctly.

**Session state** is an in-memory dict keyed by `chat_id`. Sessions expire after 3 minutes of inactivity (`SESSION_TIMEOUT = 180`).

## Database

Connects to SQL Server (`AttendanceDB`) via three stored procedures:

- `sp_ListarAsistenciaPorFechaSede` — attendance records by sede and date range
- `sp_ListarxMarcar` — employees who haven't clocked in on a given date
- `sp_ValidarUsuario` — credential validation

All queries use SQLAlchemy `text()` with named parameters (`:param`) to prevent SQL injection.

## Key Conventions

- Employee names from the DB are in `APELLIDO1 APELLIDO2, NOMBRES` format. `DataManager._formatear_nombre_corto()` converts them to `Nombre Apellido1` title-case for display.
- `ingreso`/`salida` values of `'xmarcar'` mean the employee has no clock record. `StatsEngine` treats anything that is not a real time (not `ds`, `v`, `falta`, `xmarcar`, `nan`) as a valid entry when counting missing-exit events.
- The 8 available sedes are defined as `SEDES_DISPONIBLES` in `telegram_bot.py`.
