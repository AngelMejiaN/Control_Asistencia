@echo off
REM Script de compilación para Botzinho4
REM Genera un ejecutable standalone usando PyInstaller

echo ========================================
echo   COMPILADOR BOTZINHO4
echo   Sistema de Asistencia - Acme Corp
echo ========================================
echo.

REM Verificar si PyInstaller está instalado
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo [ERROR] PyInstaller no esta instalado.
    echo Instalando PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] No se pudo instalar PyInstaller
        pause
        exit /b 1
    )
)

echo [1/4] Limpiando archivos anteriores...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build
if exist "*.spec" (
    echo Usando archivo .spec existente
) else (
    echo [ERROR] No se encontro botzinho4.spec
    pause
    exit /b 1
)

echo.
echo [2/4] Compilando con PyInstaller...
echo Este proceso puede tardar varios minutos...
pyinstaller botzinho4.spec --clean --noconfirm

if errorlevel 1 (
    echo.
    echo [ERROR] La compilacion fallo. Revise los errores arriba.
    pause
    exit /b 1
)

echo.
echo [3/4] Copiando archivos necesarios...
if exist "dist\Botzinho4.exe" (
    copy "credenciales.env.example" "dist\credenciales.env.example" >nul
    echo   - credenciales.env.example copiado

    REM Crear README para el ejecutable
    (
        echo BOTZINHO4 - SISTEMA DE ASISTENCIA
        echo ================================
        echo.
        echo INSTRUCCIONES DE USO:
        echo.
        echo 1. Renombrar 'credenciales.env.example' a 'credenciales.env'
        echo 2. Editar 'credenciales.env' con tus credenciales reales
        echo 3. Ejecutar 'Botzinho4.exe'
        echo.
        echo REQUISITOS:
        echo - SQL Server ODBC Driver instalado
        echo - Conexion a Internet
        echo - Acceso a la base de datos AttendanceDB
        echo.
        echo SOPORTE:
        echo Revisar la documentacion completa en el repositorio
    ) > "dist\LEEME.txt"
    echo   - LEEME.txt creado
) else (
    echo [ERROR] No se genero el ejecutable
    pause
    exit /b 1
)

echo.
echo [4/4] Verificando ejecutable...
if exist "dist\Botzinho4.exe" (
    echo.
    echo ========================================
    echo   COMPILACION EXITOSA!
    echo ========================================
    echo.
    echo Ejecutable creado en: dist\Botzinho4.exe
    echo Tamano aproximado:
    dir "dist\Botzinho4.exe" | find "Botzinho4.exe"
    echo.
    echo IMPORTANTE:
    echo - Copiar credenciales.env junto al ejecutable
    echo - El ejecutable incluye todas las dependencias
    echo - El archivo pesa aprox. 150-200 MB
    echo.
    echo Presiona cualquier tecla para abrir la carpeta...
    pause >nul
    explorer dist
) else (
    echo [ERROR] No se encontro el ejecutable generado
    pause
    exit /b 1
)
