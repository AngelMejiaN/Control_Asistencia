import os
import urllib.parse
from datetime import time
from dotenv import load_dotenv

load_dotenv('credenciales.env')

# --- REGLAS DE NEGOCIO (HORARIOS DE ASISTENCIA) ---
HORA_ENTRADA = time(9, 0)          # hora oficial de ingreso
TOLERANCIA_MIN = 10                # tolerancia: hasta 09:10 no es tardanza
HORA_SALIDA_LV = time(18, 0)       # salida Lunes-Viernes
HORA_SALIDA_SAB = time(13, 0)      # salida Sábado
DIAS_LABORABLES = [0, 1, 2, 3, 4, 5]   # Lunes(0) a Sábado(5) — date.weekday()
CODIGOS_NO_LABORABLES = ['V', 'DS']    # vacaciones / descanso: no cuentan como esperado

class Config:
    TOKEN = os.getenv("TELEGRAM_TOKEN")
    
    # --- CONFIGURACIÓN SQL (PROCEDIMIENTOS) ---
    SQL_SP_ASISTENCIA = "bsapwa_ListarAsistenciaPorFechaSede"
    SQL_SP_FALTANTES  = "bsapwa_ListarxMarcar"
    SQL_SP_LOGIN      = "bsapwa_ValidarUsuario"
    
    # --- CONEXIÓN SQL ---
    _server = os.getenv("DB_SERVER")
    _db = os.getenv("DB_NAME")
    _user = os.getenv("DB_USER")
    _pass = os.getenv("DB_PASS")
    
    # Usamos el driver 'SQL Server' (el estándar de Windows)
    if _pass:
        _pass_encoded = urllib.parse.quote_plus(_pass)
        SQL_CONN_STRING = f"mssql+pyodbc://{_user}:{_pass_encoded}@{_server}/{_db}?driver=SQL+Server"
    else:
        SQL_CONN_STRING = f"mssql+pyodbc://{_server}/{_db}?driver=SQL+Server&trusted_connection=yes"