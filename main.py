import time
import sys
import logging
from src.telegram_bot import AttendanceBot

# La consola de Windows usa cp1252 y no puede imprimir emojis; forzamos UTF-8
# para que el StreamHandler no lance UnicodeEncodeError en cada log con emoji.
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except (AttributeError, ValueError):
    pass

# --- CONFIGURACIÓN DE LOGS (OPCIÓN 4) ---
# Esto creará un archivo 'bot_history.log' que guardará todo lo que pase
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot_history.log", encoding='utf-8'), # Guardar en archivo
        logging.StreamHandler(sys.stdout)     # Mostrar en consola también
    ]
)
logger = logging.getLogger("Main")

if __name__ == "__main__":
    """
    Punto de entrada principal del bot.

    Implementa reinicio automático con límite de reintentos y backoff exponencial.
    - Máximo de reintentos consecutivos: 10
    - Tiempo de espera base: 5 segundos (aumenta exponencialmente)
    - Reset del contador después de 1 hora de funcionamiento estable
    """
    logger.info("🚀 SISTEMA DE ASISTENCIA INICIADO")

    MAX_REINTENTOS = 10
    TIEMPO_BASE_ESPERA = 5  # segundos
    TIEMPO_ESTABLE_RESET = 3600  # 1 hora en segundos

    reintentos_consecutivos = 0

    try:
        while True:
            inicio_ejecucion = time.time()

            try:
                logger.info(f"🤖 Conectando Bot... (Intento {reintentos_consecutivos + 1}/{MAX_REINTENTOS})")
                bot_app = AttendanceBot()
                bot_app.run()

            except KeyboardInterrupt:
                raise  # Re-lanzar para manejar en el except exterior

            except Exception as e:
                reintentos_consecutivos += 1
                logger.critical(f"⚠️ Error crítico en Main Loop: {e}", exc_info=True)

                # Verificar límite de reintentos
                if reintentos_consecutivos >= MAX_REINTENTOS:
                    logger.error(f"❌ Se alcanzó el límite de {MAX_REINTENTOS} reintentos consecutivos.")
                    logger.error("💀 El bot se detendrá. Revise los logs y verifique:")
                    logger.error("   - Conexión a Internet")
                    logger.error("   - Token de Telegram válido")
                    logger.error("   - Conexión a base de datos")
                    sys.exit(1)

                # Calcular tiempo de espera con backoff exponencial
                tiempo_espera = min(TIEMPO_BASE_ESPERA * (2 ** (reintentos_consecutivos - 1)), 300)
                logger.info(f"🔄 Reiniciando en {tiempo_espera} segundos...")
                time.sleep(tiempo_espera)

            else:
                # Si el bot se detuvo normalmente (no por error), resetear contador
                tiempo_ejecucion = time.time() - inicio_ejecucion
                if tiempo_ejecucion > TIEMPO_ESTABLE_RESET:
                    reintentos_consecutivos = 0
                    logger.info("✅ Bot funcionó establemente. Contador de reintentos reseteado.")

    except KeyboardInterrupt:
        logger.warning("🛑 SISTEMA DETENIDO MANUALMENTE POR EL USUARIO.")
        sys.exit(0)