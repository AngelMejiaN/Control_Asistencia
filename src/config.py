import os
import urllib.parse 
from dotenv import load_dotenv

load_dotenv('credenciales.env')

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