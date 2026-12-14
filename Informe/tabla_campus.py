"""Genera Informe/tabla_campus.tex con los resultados de la batería del Campus.

  python Informe/tabla_campus.py

Lee Resultados/campus/resultados.csv (todas las ejecuciones, un solver por fila)
y escribe una fila por instancia: n, m, valor del profesor, óptimo obtenido y el
tiempo de cada solver. Si un solver no probó el óptimo se marca con un daga.
"""

import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SOLVERS = ["gecode", "cp-sat", "cbc", "highs"]


def clave(nombre: str):
    numero = "".join(ch for ch in nombre if ch.isdigit())
    return (not nombre.startswith("MinPol"), int(numero or 0))


def main() -> None:
    filas = defaultdict(dict)
    with (RAIZ / "Resultados/campus/resultados.csv").open(encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            filas[fila["instancia"]][fila["solver"]] = fila

    lineas = []
    for nombre in sorted(filas, key=clave):
        por_solver = filas[nombre]
        probados = [f for f in por_solver.values() if f["estado"] == "OPTIMAL_SOLUTION"]
        base = probados[0] if probados else next(iter(por_solver.values()))
        optimo = base["polarizacion"] if probados else ""
        referencia = base["referencia"]
        if not referencia:
            nota = "sin ref."
        elif all(f["coincide"] == "sí" for f in probados):
            nota = "igual"
        elif optimo and Fraction(optimo) < Fraction(referencia) - Fraction(1, 100):
            nota = r"\textbf{menor}"
        else:
            nota = r"$\pm0.001$"
        celdas = [nombre.replace("_", r"\_"), base["n"], base["m"], referencia or "--", optimo or "--", nota]
        for solver in SOLVERS:
            f = por_solver.get(solver)
            if f is None or not f["polarizacion"]:
                celdas.append("--")
            elif f["estado"] == "OPTIMAL_SOLUTION":
                celdas.append(f"{float(f['tiempo_s']):.2f}")
            else:
                celdas.append(f"{f['polarizacion']}$^\\dagger$")
        lineas.append(" & ".join(celdas) + r" \\")
    (RAIZ / "Informe/tabla_campus.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Informe/tabla_campus.tex: {len(lineas)} filas")


if __name__ == "__main__":
    main()
