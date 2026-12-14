"""Arma el ZIP de entrega con la estructura que pide el enunciado.

  python empaquetar.py CODIGO1 CODIGO2 [CODIGO3 CODIGO4]

Crea CODIGO1-CODIGO2-...-Proyecto2-AdaII.zip con Readme.txt, Informe.pdf,
Proyecto.mzn, DatosProyecto/, ProyectoGUIFuentes/ y MisInstancias/.
"""

import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ARCHIVOS = {"Readme.txt": RAIZ / "Readme.txt", "Informe.pdf": RAIZ / "Informe" / "Informe.pdf",
            "Proyecto.mzn": RAIZ / "Proyecto.mzn"}
CARPETAS = ["DatosProyecto", "ProyectoGUIFuentes", "MisInstancias"]

if len(sys.argv) < 2:
    sys.exit(__doc__)
destino = RAIZ / ("-".join(sys.argv[1:]) + "-Proyecto2-AdaII.zip")
faltan = [str(ruta) for ruta in ARCHIVOS.values() if not ruta.is_file()]
if faltan:
    sys.exit("Faltan archivos: " + ", ".join(faltan))
with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zipf:
    for nombre, ruta in ARCHIVOS.items():
        zipf.write(ruta, nombre)
    for carpeta in CARPETAS:
        for ruta in sorted((RAIZ / carpeta).rglob("*")):
            if ruta.is_file() and "__pycache__" not in ruta.parts and ruta.suffix not in (".pyc", ".dzn"):
                zipf.write(ruta, ruta.relative_to(RAIZ).as_posix())
print("Creado", destino)
