# Guía de Compilación - Botzinho4

Esta guía te ayudará a compilar el bot de Telegram a un ejecutable standalone.

## Ventajas del Ejecutable

- No requiere Python instalado en el sistema destino
- Incluye todas las dependencias necesarias
- Fácil de distribuir y ejecutar
- Un solo archivo ejecutable

## Requisitos Previos

### En tu Máquina de Desarrollo

1. **Python 3.8+** instalado
2. **Todas las dependencias** instaladas:
```bash
pip install -r requirements.txt
```

3. **SQL Server ODBC Driver** (también necesario en máquina destino)
   - Windows: Generalmente ya está instalado
   - [Descargar si es necesario](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)

## Proceso de Compilación

### Windows

#### Método 1: Script Automático (Recomendado)

```cmd
compilar.bat
```

Este script hace todo automáticamente:
1. Verifica que PyInstaller esté instalado (lo instala si no está)
2. Limpia archivos de compilaciones anteriores
3. Compila el proyecto
4. Copia archivos necesarios
5. Crea archivo de instrucciones
6. Abre la carpeta de salida

#### Método 2: Manual

```cmd
# Instalar PyInstaller si no está
pip install pyinstaller

# Compilar
pyinstaller botzinho4.spec --clean --noconfirm

# Copiar archivos adicionales
copy credenciales.env.example dist\
```

### Linux/Mac

```bash
# Dar permisos de ejecución
chmod +x compilar.sh

# Ejecutar script
./compilar.sh
```

## Resultado de la Compilación

Después de compilar, en la carpeta `dist/` encontrarás:

```
dist/
├── Botzinho4.exe         # Ejecutable principal (Windows)
├── credenciales.env.example
└── LEEME.txt            # Instrucciones para el usuario final
```

### Tamaño del Ejecutable

- **Windows**: Aprox. 150-200 MB
- **Linux**: Aprox. 100-150 MB

El ejecutable es grande porque incluye:
- Python completo
- Pandas, SQLAlchemy
- Todas las librerías necesarias

## Configuración Post-Compilación

### Para Distribuir

1. **Crear paquete de distribución**:
```
Botzinho4-v4.1.3/
├── Botzinho4.exe
├── credenciales.env.example
├── LEEME.txt
└── README-INSTALACION.txt
```

2. **Comprimir a ZIP**
3. **Distribuir a usuarios finales**

### Instrucciones para Usuario Final

El usuario final debe:

1. **Extraer el ZIP** en una carpeta
2. **Renombrar** `credenciales.env.example` a `credenciales.env`
3. **Editar** `credenciales.env` con sus credenciales:
   - Token de Telegram
   - Credenciales de base de datos
4. **Ejecutar** `Botzinho4.exe`

## Solución de Problemas

### Error: "PyInstaller no encontrado"

```bash
pip install pyinstaller
```

### Error: "Failed to execute script"

- Verificar que `credenciales.env` exista y tenga credenciales válidas
- Verificar logs en `bot_history.log`
- Ejecutar desde CMD/Terminal para ver errores

### Error: "ODBC Driver not found"

Instalar SQL Server ODBC Driver:
- Windows: https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
- Linux: https://docs.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server

### El ejecutable es muy grande

Es normal. Para reducir tamaño:

1. **Editar botzinho4.spec**:
```python
excludes=[
    'matplotlib',
    'tkinter',
    'PyQt5',
    'IPython',
    # Agregar más librerías no usadas
]
```

2. **Recompilar**

### Error de Antivirus

Algunos antivirus marcan ejecutables de PyInstaller como sospechosos:

**Solución**:
- Agregar excepción en el antivirus
- Firmar digitalmente el ejecutable (requiere certificado)
- Distribuir código fuente en su lugar

## Optimización Avanzada

### Reducir Tiempo de Inicio

Editar `botzinho4.spec`:
```python
noarchive=True  # Cambiar a True
```

### Compilación UPX

UPX comprime el ejecutable (ya habilitado por defecto):
```python
upx=True
```

Para deshabilitarlo (ejecutable más grande pero más rápido):
```python
upx=False
```

### Agregar Icono

1. Crear/obtener un archivo `.ico`
2. Editar `botzinho4.spec`:
```python
icon='icono.ico'
```

## Testing del Ejecutable

Antes de distribuir, probar en una máquina limpia:

1. **Máquina virtual o PC de prueba**
2. **Sin Python instalado**
3. **Con SQL Server ODBC Driver**
4. **Probar todas las funcionalidades**:
   - Login
   - Selección de sede
   - Ver marcaciones
   - Generar reportes
   - Cambio de sede

## Distribución en Producción

### Checklist Pre-Distribución

- [ ] Ejecutable compilado y probado
- [ ] Versión actualizada en README
- [ ] Archivo LEEME.txt incluido
- [ ] credenciales.env.example sin credenciales reales
- [ ] Documentación de instalación clara
- [ ] Probado en máquina limpia

### Versionado

Actualizar versión en:
- `README.md` (Notas de Versión)
- `botzinho4.spec` (nombre del archivo)
- Nombre del ZIP de distribución

### Canal de Distribución

Opciones:
1. **Servidor interno** de la empresa
2. **Compartir por red** local
3. **USB/Pendrive** para instalación local
4. **GitHub Releases** (si el proyecto es público)

## Recursos Adicionales

- [Documentación PyInstaller](https://pyinstaller.org/en/stable/)
- [SQL Server ODBC Driver](https://docs.microsoft.com/en-us/sql/connect/odbc/)
- [Documentación del Proyecto](README.md)

---

**Versión del documento**: v4.1.3
**Última actualización**: 2026-01-28
