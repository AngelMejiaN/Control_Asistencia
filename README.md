# Botzinho4 - Sistema de Asistencia por Telegram Bot

Bot de Telegram para gestión y consulta de registros de asistencia de empleados.

## Descripción

Botzinho4 es un bot de Telegram que permite a los empleados consultar sus registros de asistencia (marcaciones de entrada y salida) de manera rápida e intuitiva. El sistema se conecta a una base de datos SQL Server y proporciona reportes personalizados sobre faltas y salidas no registradas.

## Características

- **Autenticación de Usuarios**: Sistema de login seguro con validación de credenciales
- **Selección de Sede**: Sistema multi-sede con 8 ubicaciones disponibles:
  - San Eugenio
  - Callao
  - Lima
  - Cañete
  - Pisco
  - Ica
  - Trujillo
  - Huancayo
- **Consulta de Asistencia**: Visualización de marcaciones de entrada y salida por fecha
- **Calendario Interactivo**: Selector de fechas con navegación mes a mes
- **Reportes Personalizados**:
  - Reportes mensuales y semanales por sede
  - Filtrado por empleado específico o todos los empleados
  - Estadísticas de faltas y salidas no registradas
- **Gestión de Sesiones**: Sistema de sesiones con timeout de 3 minutos por inactividad
- **Reinicio Automático**: Recuperación automática ante errores con límite de reintentos
- **Logging Completo**: Registro detallado de todas las operaciones

## Estructura del Proyecto

```
botzinho4/
├── main.py                 # Punto de entrada principal
├── credenciales.env        # Variables de entorno (NO subir a Git)
├── bot_history.log         # Archivo de logs
├── requirements.txt        # Dependencias del proyecto
└── src/
    ├── __init__.py
    ├── config.py           # Configuración y variables de entorno
    ├── telegram_bot.py     # Lógica principal del bot
    ├── data_manager.py     # Gestión de base de datos
    └── stats_engine.py     # Motor de estadísticas
```

## Requisitos Previos

- Python 3.8 o superior
- SQL Server 2019 o superior
- Acceso a la base de datos BDBusservice
- Token de bot de Telegram (obtenido de @BotFather)

## Instalación

1. Clonar el repositorio:
```bash
git clone <url-del-repositorio>
cd botzinho4
```

2. Crear un entorno virtual (recomendado):
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. Instalar las dependencias:
```bash
pip install -r requirements.txt
```

4. Configurar las credenciales:
   - Copiar el archivo `credenciales.env.example` a `credenciales.env`
   - Editar `credenciales.env` con las credenciales correctas:

```env
TELEGRAM_TOKEN=tu_token_de_telegram
BOT_USUARIO=tu_usuario
BOT_PASSWORD=tu_contraseña
DB_SERVER=servidor_sql
DB_NAME=BDBusservice
DB_USER=usuario_db
DB_PASS=contraseña_db
```

5. Verificar la conexión a la base de datos:
   - Asegurar que el servidor SQL Server sea accesible
   - Verificar que existen los siguientes procedimientos almacenados:
     - `bsapwa_ListarAsistenciaPorFechaSede`
     - `bsapwa_ListarxMarcar`
     - `bsapwa_ValidarUsuario`

## Uso

### Iniciar el Bot

```bash
python main.py
```

El bot se iniciará y quedará a la espera de comandos. Los logs se mostrarán en consola y se guardarán en `bot_history.log`.

### Comandos del Bot

En Telegram, interactúa con el bot de la siguiente manera:

1. `/start` - Iniciar el bot y mostrar opciones de login
2. Hacer clic en "🔐 Iniciar Sesión"
3. Ingresar usuario y contraseña
4. Seleccionar sede (San Eugenio, Callao, Lima, Cañete, Pisco, Ica, Trujillo, Huancayo)
5. Navegar por el menú:
   - **📋 Marcación**: Consultar asistencia por fecha
   - **📊 Reportes**: Generar reportes de faltas y salidas
   - **👋 Salir**: Cerrar sesión

### Flujo de Uso

```
Usuario → /start
    ↓
Login (usuario/contraseña)
    ↓
Selección de Sede (8 opciones)
    ↓
Menú Principal
    ├── Marcación
    │   ├── Hoy
    │   └── Seleccionar fecha (calendario)
    ├── Reportes
    │   ├── Mensual / Semanal
    │   └── Todos / Por empleado
    └── Salir
```

## Tecnologías Utilizadas

- **Python 3.x**: Lenguaje principal
- **pyTelegramBotAPI (Telebot)**: Framework para bot de Telegram
- **SQLAlchemy**: ORM para gestión de base de datos
- **Pandas**: Análisis y manipulación de datos
- **python-dotenv**: Gestión de variables de entorno
- **pyodbc**: Conectividad con SQL Server

## Configuración Avanzada

### Timeout de Sesión

Por defecto, las sesiones expiran después de 3 minutos de inactividad. Para cambiar esto, editar en [telegram_bot.py](src/telegram_bot.py):

```python
SESSION_TIMEOUT = 180  # Cambiar a los segundos deseados
```

### Formato de Nombres

El sistema normaliza los nombres eliminando sufijos comunes. Para modificar la lista, editar en [data_manager.py](src/data_manager.py):

```python
def normalize_name(self, nombre):
    # Modificar esta función según necesidades
```

## Seguridad

- Las contraseñas nunca se almacenan en logs
- Se utilizan consultas parametrizadas para prevenir inyección SQL
- Las sesiones tienen timeout automático
- El archivo `credenciales.env` debe estar en `.gitignore`
- Los mensajes de contraseña se eliminan del chat

## Logging

El sistema registra:
- Inicios y cierres de sesión
- Consultas a la base de datos
- Errores y excepciones
- Reinicios del bot

Los logs se guardan en `bot_history.log` con formato:
```
2026-01-27 10:30:45,123 - telegram_bot - INFO - Usuario admin inició sesión
```

## Solución de Problemas

### El bot no responde
- Verificar que el token de Telegram sea válido
- Comprobar la conexión a Internet
- Revisar los logs en `bot_history.log`

### Error de conexión a la base de datos
- Verificar credenciales en `credenciales.env`
- Comprobar que el servidor SQL Server sea accesible
- Verificar el driver ODBC instalado: `SQL Server`

### Error "Session not found"
- La sesión expiró por inactividad (3 minutos)
- Hacer login nuevamente con `/start`

### Datos incorrectos o mezclados de diferentes sedes
- El bot ahora incluye filtrado adicional de seguridad
- Revisar `bot_history.log` para ver advertencias sobre filtrado
- Si aparece el warning "FILTRADO ADICIONAL APLICADO", significa que el stored procedure SQL no está filtrando correctamente
- Contactar al administrador de base de datos para revisar el SP `bsapwa_ListarAsistenciaPorFechaSede`

### Necesito cambiar de sede
- Usa el botón "🔄 Cambiar Sede" en el menú principal
- O usa el botón "🏢 Cambiar Sede" en el menú de continuación
- No es necesario cerrar sesión para cambiar de sede

## Compilación a Ejecutable

El proyecto puede compilarse a un ejecutable standalone que incluye todas las dependencias.

### Requisitos para Compilar

- Python 3.8 o superior instalado
- PyInstaller instalado (`pip install pyinstaller`)
- Todas las dependencias del proyecto instaladas

### Compilar en Windows

1. **Opción 1: Script automático** (Recomendado)
```cmd
compilar.bat
```

2. **Opción 2: Manual**
```cmd
pip install pyinstaller
pyinstaller botzinho4.spec --clean --noconfirm
```

### Compilar en Linux/Mac

1. **Dar permisos al script**:
```bash
chmod +x compilar.sh
```

2. **Ejecutar**:
```bash
./compilar.sh
```

### Resultado de la Compilación

Después de compilar, encontrarás en la carpeta `dist/`:
- `Botzinho4.exe` (Windows) o `Botzinho4` (Linux/Mac)
- `credenciales.env.example`
- `LEEME.txt` con instrucciones

### Usar el Ejecutable

1. Copiar el ejecutable a la ubicación deseada
2. Renombrar `credenciales.env.example` a `credenciales.env`
3. Editar `credenciales.env` con tus credenciales
4. Ejecutar `Botzinho4.exe`

**Notas Importantes:**
- El ejecutable pesa aprox. 150-200 MB (incluye Python y todas las librerías)
- No requiere Python instalado en la máquina destino
- Requiere SQL Server ODBC Driver instalado
- El archivo `credenciales.env` debe estar en la misma carpeta que el ejecutable
- Los logs se generan en `bot_history.log` en la misma carpeta

### Distribución

Para distribuir el bot:

1. Compilar el proyecto
2. Crear una carpeta con:
   - `Botzinho4.exe`
   - `credenciales.env.example`
   - `LEEME.txt`
3. Comprimir en ZIP
4. Distribuir

**NO incluir** `credenciales.env` con credenciales reales en la distribución.

## Mantenimiento

### Reinicio del Bot

El bot se reinicia automáticamente en caso de error. Para reinicio manual:

```bash
# Detener el bot
Ctrl + C

# Iniciar nuevamente
python main.py
```

### Actualización de Dependencias

```bash
pip install --upgrade -r requirements.txt
```

## Contribución

Para contribuir al proyecto:

1. Fork el repositorio
2. Crear una rama para tu feature (`git checkout -b feature/NuevaCaracteristica`)
3. Commit tus cambios (`git commit -m 'Agregar nueva característica'`)
4. Push a la rama (`git push origin feature/NuevaCaracteristica`)
5. Crear un Pull Request

## Licencia

Este proyecto es de uso interno para BSA - Busservice.

## Contacto

Para soporte o consultas, contactar al equipo de desarrollo.

## Notas de Versión

### v4.1.3 (Actual)
- **NUEVO**: Soporte para compilación a ejecutable standalone
- **NUEVO**: Scripts de compilación automática (compilar.bat / compilar.sh)
- **NUEVO**: Archivo .spec de PyInstaller configurado
- **NUEVO**: Documentación completa de compilación y distribución
- **MEJORA**: .gitignore actualizado para archivos de build

### v4.1.2
- **CORREGIDO**: Los empleados que no marcaron (🚫 Sin marcar) ahora se muestran correctamente
- **CORREGIDO**: Filtrado de seguridad ahora preserva registros sin sede (df_missing)
- **MEJORA**: Mensajes más descriptivos cuando no hay datos o todos están de vacaciones
- **MEJORA**: Soporte para mensajes largos (división automática si hay muchos empleados)
- **MEJORA**: Logging detallado de registros procesados y filtrados
- **MEJORA**: Los mensajes ahora incluyen el nombre de la sede en el encabezado

### v4.1.1
- **CORREGIDO**: Filtrado de datos por sede ahora funciona correctamente
- **CORREGIDO**: Prevención de concatenación de datos entre sedes diferentes
- **NUEVO**: Botón "Cambiar Sede" en menú principal y menú de continuación
- **NUEVO**: Cambio de sede sin necesidad de cerrar sesión
- **MEJORA**: Logging detallado para debug de consultas por sede
- **MEJORA**: Filtrado adicional de seguridad en Python por si el SP falla
- **MEJORA**: Menú principal ahora muestra la sede actual

### v4.1
- **NUEVO**: Sistema multi-sede (8 ubicaciones)
- **NUEVO**: Límite de reintentos con backoff exponencial
- **NUEVO**: Documentación mejorada con docstrings
- **MEJORA**: Consultas parametrizadas por sede
- Sistema de calendario interactivo
- Reportes personalizados por empleado
- Gestión de sesiones con timeout
- Reinicio automático inteligente
- Sistema de logging mejorado

### v4.0
- Sistema de calendario interactivo
- Reportes personalizados por empleado
- Gestión de sesiones con timeout
- Reinicio automático
- Sistema de logging básico

---

Desarrollado para BSA - Busservice
