"""Gestor de datos para el modo demo.

Expone la misma interfaz pública que `DataManager` pero sin tocar la base de
datos: todos los datos provienen de `demo_data` (ficticios y deterministas).
Esto permite ejecutar el bot completo con `DEMO_MODE=true` sin SQL Server.
"""
import logging
from datetime import datetime

from . import demo_data

logger = logging.getLogger("DemoDataManager")

# Credenciales válidas únicas del modo demo.
_USUARIO_DEMO = "demo"
_CLAVE_DEMO = "demo"


class DemoDataManager:
    def __init__(self):
        logger.info("🧪 Modo DEMO activo: usando datos ficticios en memoria (sin BD).")

    def validar_credenciales(self, usuario, clave):
        """Acepta únicamente usuario 'demo' / contraseña 'demo'."""
        if usuario == _USUARIO_DEMO and clave == _CLAVE_DEMO:
            return True, "Usuario Demo"
        return False, "Credenciales inválidas (use demo / demo)."

    def obtener_datos_fecha(self, fecha_obj, sede="Villa Central"):
        return demo_data.generar_marcaciones(sede, fecha_obj, fecha_obj)

    def obtener_datos_periodo_rango(self, fecha_inicio, fecha_fin, sede="Villa Central"):
        return demo_data.generar_marcaciones(sede, fecha_inicio, fecha_fin)

    def obtener_lista_empleados(self, sede="Villa Central"):
        return demo_data.empleados_de_sede(sede)
