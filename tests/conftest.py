import sys
from pathlib import Path

# Permite importar el paquete `src` desde los tests sin instalación.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
