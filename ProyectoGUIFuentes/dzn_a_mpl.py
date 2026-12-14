"""Convierte los .dzn de la batería del Campus al formato de entrada .mpl.

  python ProyectoGUIFuentes/dzn_a_mpl.py CARPETA_DZN CARPETA_SALIDA

Los archivos del Campus no usan siempre los mismos nombres: la matriz de costos
aparece como costo, c o C, y el máximo de movimientos como MaxMovs o maxM. Los
números se copian tal como están escritos, así que la conversión es exacta.
Cada .mpl generado se valida con leer_mpl antes de guardarlo.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convertir_mpl import leer_mpl  # noqa: E402

NOMBRES = {
    "n": ["n"], "m": ["m"], "p": ["p"], "v": ["v"], "ce": ["ce"],
    "c": ["costo", "c", "C"], "ct": ["ct"], "maxM": ["MaxMovs", "maxM", "maxMovs"],
}


def leer_dzn(texto: str) -> dict[str, str]:
    texto = re.sub(r"%.*", "", texto)
    asignaciones = {}
    for sentencia in texto.split(";"):
        if "=" in sentencia:
            nombre, valor = sentencia.split("=", 1)
            asignaciones[nombre.strip()] = valor.strip()
    datos = {}
    for clave, alias in NOMBRES.items():
        encontrados = [a for a in alias if a in asignaciones]
        if not encontrados:
            raise ValueError(f"falta el parámetro {clave} (se buscó {', '.join(alias)})")
        datos[clave] = asignaciones[encontrados[0]]
    return datos


def numeros(valor: str) -> list[str]:
    return re.findall(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", valor)


def a_mpl(datos: dict[str, str]) -> str:
    n, m = int(datos["n"]), int(datos["m"])
    c = numeros(datos["c"])
    if len(c) != m * m:
        raise ValueError(f"la matriz de costos tiene {len(c)} valores y se esperaban {m * m}")
    lineas = [str(n), str(m)]
    for clave in ("p", "v", "ce"):
        lineas.append(",".join(numeros(datos[clave])))
    lineas += [",".join(c[i * m:(i + 1) * m]) for i in range(m)]
    lineas += [numeros(datos["ct"])[0], numeros(datos["maxM"])[0]]
    return "\n".join(lineas) + "\n"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    origen, destino = Path(sys.argv[1]), Path(sys.argv[2])
    destino.mkdir(parents=True, exist_ok=True)
    for ruta in sorted(origen.glob("*.dzn")):
        try:
            texto = a_mpl(leer_dzn(ruta.read_text(encoding="utf-8-sig")))
            leer_mpl(texto)
        except ValueError as error:
            print(f"{ruta.name}: no se convirtió: {error}")
            continue
        (destino / (ruta.stem + ".mpl")).write_text(texto, encoding="utf-8")
        print(f"{ruta.name} -> {ruta.stem}.mpl")


if __name__ == "__main__":
    main()
