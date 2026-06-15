#!/bin/bash
# Script de compilación para Botzinho4 (Linux/Mac)
# Genera un ejecutable standalone usando PyInstaller

echo "========================================"
echo "  COMPILADOR BOTZINHO4"
echo "  Sistema de Asistencia - Acme Corp"
echo "========================================"
echo

# Verificar si PyInstaller está instalado
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "[ERROR] PyInstaller no está instalado."
    echo "Instalando PyInstaller..."
    pip3 install pyinstaller
    if [ $? -ne 0 ]; then
        echo "[ERROR] No se pudo instalar PyInstaller"
        exit 1
    fi
fi

echo "[1/4] Limpiando archivos anteriores..."
rm -rf dist build

if [ ! -f "botzinho4.spec" ]; then
    echo "[ERROR] No se encontró botzinho4.spec"
    exit 1
fi

echo
echo "[2/4] Compilando con PyInstaller..."
echo "Este proceso puede tardar varios minutos..."
pyinstaller botzinho4.spec --clean --noconfirm

if [ $? -ne 0 ]; then
    echo
    echo "[ERROR] La compilación falló. Revise los errores arriba."
    exit 1
fi

echo
echo "[3/4] Copiando archivos necesarios..."
if [ -f "dist/Botzinho4" ]; then
    cp "credenciales.env.example" "dist/credenciales.env.example"
    echo "  - credenciales.env.example copiado"

    # Crear README para el ejecutable
    cat > "dist/LEEME.txt" << EOF
BOTZINHO4 - SISTEMA DE ASISTENCIA
================================

INSTRUCCIONES DE USO:

1. Renombrar 'credenciales.env.example' a 'credenciales.env'
2. Editar 'credenciales.env' con tus credenciales reales
3. Ejecutar './Botzinho4'

REQUISITOS:
- SQL Server ODBC Driver instalado
- Conexión a Internet
- Acceso a la base de datos AttendanceDB

SOPORTE:
Revisar la documentación completa en el repositorio
EOF
    echo "  - LEEME.txt creado"

    # Dar permisos de ejecución
    chmod +x "dist/Botzinho4"
    echo "  - Permisos de ejecución agregados"
else
    echo "[ERROR] No se generó el ejecutable"
    exit 1
fi

echo
echo "[4/4] Verificando ejecutable..."
if [ -f "dist/Botzinho4" ]; then
    echo
    echo "========================================"
    echo "  COMPILACIÓN EXITOSA!"
    echo "========================================"
    echo
    echo "Ejecutable creado en: dist/Botzinho4"
    ls -lh dist/Botzinho4
    echo
    echo "IMPORTANTE:"
    echo "- Copiar credenciales.env junto al ejecutable"
    echo "- El ejecutable incluye todas las dependencias"
    echo
else
    echo "[ERROR] No se encontró el ejecutable generado"
    exit 1
fi
