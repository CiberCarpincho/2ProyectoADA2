"""Ejecuta Proyecto.mzn sobre una batería de instancias .mpl y tabula los resultados.

Ejemplos (desde la carpeta del proyecto):
  python ProyectoGUIFuentes/ejecutar_pruebas.py DatosProyecto MisInstancias
  python ProyectoGUIFuentes/ejecutar_pruebas.py DatosProyecto --solvers gecode cbc --limite 300

Para cada instancia y solver se registra el estado (óptimo probado o no), la
polarización, el costo, los movimientos, el tiempo, los nodos del árbol de
búsqueda y si la verificación independiente (verificacion.py) aprueba la
solución. Si existe un archivo de referencia (CSV instancia,polarizacion o un
.txt con el mismo nombre de la instancia cuya primera línea es la polarización
esperada) se compara con él.

Salidas: resultados.csv, resultados.md y resultados.tex en la carpeta indicada
con --salida (por defecto Resultados/).
"""

from __future__ import annotations

import argparse
import csv
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from convertir_mpl import generar_dzn, leer_mpl  # noqa: E402
from ejecutor import MODELO, RAIZ_PROYECTO, buscar_minizinc, ejecutar  # noqa: E402
from verificacion import evaluar, formatear  # noqa: E402

CAMPOS = [
    "instancia", "n", "m", "solver", "estado", "polarizacion", "pol_inicial", "costo", "ct",
    "movimientos", "maxM", "tiempo_s", "nodos", "fallas", "soluciones", "verificada",
    "referencia", "coincide",
]


def leer_referencias(rutas: list[Path]) -> dict[str, str]:
    """Polarización esperada por instancia, tal como está escrita en el CSV."""
    referencias = {}
    for ruta in rutas:
        with ruta.open(encoding="utf-8-sig") as archivo:
            for fila in csv.reader(archivo):
                if len(fila) >= 2 and fila[1].strip():
                    try:
                        Fraction(fila[1].strip())
                    except ValueError:
                        continue
                    referencias[Path(fila[0].strip()).stem] = fila[1].strip()
    return referencias


def coincide(valor: Fraction, referencia: str) -> bool:
    """Compara con la referencia hasta los decimales con que esta fue escrita."""
    decimales = len(referencia.split(".")[1]) if "." in referencia else 0
    return abs(valor - Fraction(referencia)) <= Fraction(1, 2 * 10**decimales)


def referencia_txt(ruta_mpl: Path) -> str | None:
    """Busca Instancia.txt junto a Instancia.mpl (salida esperada)."""
    for candidato in (ruta_mpl.with_suffix(".txt"), ruta_mpl.with_name(ruta_mpl.stem + "_salida.txt")):
        if candidato.is_file():
            for linea in candidato.read_text(encoding="utf-8-sig").splitlines():
                texto = linea.split(":")[-1].strip().split()[0] if linea.strip() else ""
                try:
                    Fraction(texto)
                    return texto
                except (ValueError, IndexError):
                    continue
    return None


def escribir_tablas(filas: list[dict], salida: Path) -> None:
    salida.mkdir(parents=True, exist_ok=True)
    with (salida / "resultados.csv").open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(filas)
    encabezado = ["Instancia", "n", "m", "Solver", "Estado", "Pol. inicial", "Pol. final",
                  "Costo / ct", "Movs / maxM", "Tiempo (s)", "Nodos", "Verificada", "Esperado", "Coincide"]

    def celdas(f):
        return [f["instancia"], f["n"], f["m"], f["solver"], f["estado"], f["pol_inicial"], f["polarizacion"],
                f"{f['costo']} / {f['ct']}", f"{f['movimientos']} / {f['maxM']}", f["tiempo_s"], f["nodos"],
                f["verificada"], f["referencia"], f["coincide"]]

    with (salida / "resultados.md").open("w", encoding="utf-8") as archivo:
        archivo.write("| " + " | ".join(encabezado) + " |\n|" + "---|" * len(encabezado) + "\n")
        for f in filas:
            archivo.write("| " + " | ".join(str(c) for c in celdas(f)) + " |\n")
    estados = {"OPTIMAL_SOLUTION": "Óptimo", "SATISFIED": "Factible", "UNKNOWN": "Sin sol.",
               "UNSATISFIABLE": "Insat.", "ERROR": "Error"}
    with (salida / "resultados.tex").open("w", encoding="utf-8") as archivo:
        for f in filas:
            c = [f["instancia"].replace("_", r"\_"), f["n"], f["m"], f["solver"], estados.get(f["estado"], f["estado"]),
                 f["polarizacion"], f["referencia"], f"{f['costo']}/{f['ct']}", f"{f['movimientos']}/{f['maxM']}",
                 f["tiempo_s"], f["nodos"], f["verificada"]]
            archivo.write(" & ".join(str(x) for x in c) + r" \\" + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("carpetas", nargs="+", type=Path, help="Carpetas o archivos .mpl")
    parser.add_argument("--solvers", nargs="+", default=["gecode"], help="Ids de solver de MiniZinc")
    parser.add_argument("--limite", type=float, default=300, help="Límite de tiempo por ejecución (s)")
    parser.add_argument("--referencias", nargs="*", type=Path, default=[], help="CSV instancia,polarizacion")
    parser.add_argument("--salida", type=Path, default=RAIZ_PROYECTO / "Resultados")
    parser.add_argument("--minizinc", default=None, help="Ruta del ejecutable de MiniZinc")
    parser.add_argument("--unir", action="store_true",
                        help="No ejecuta nada: une los resultados.csv de las carpetas dadas en --salida")
    args = parser.parse_args()

    if args.unir:
        filas = []
        for carpeta in args.carpetas:
            with (carpeta / "resultados.csv").open(encoding="utf-8") as archivo:
                filas += list(csv.DictReader(archivo))
        referencias = leer_referencias(args.referencias)
        for fila in filas:
            if fila["instancia"] in referencias:
                fila["referencia"] = referencias[fila["instancia"]]
                if fila["polarizacion"]:
                    fila["coincide"] = "sí" if coincide(Fraction(fila["polarizacion"]), fila["referencia"]) else "NO"
        filas.sort(key=lambda f: (f["instancia"].startswith("MiInstancia"), f["instancia"], f["solver"]))
        escribir_tablas(filas, args.salida)
        return

    minizinc = args.minizinc or buscar_minizinc()
    if not minizinc:
        parser.exit(1, "Error: no se encontró MiniZinc. Use --minizinc o la variable MINIZINC.\n")

    archivos: list[Path] = []
    for ruta in args.carpetas:
        archivos += sorted(ruta.glob("*.mpl")) if ruta.is_dir() else [ruta]
    referencias = leer_referencias(args.referencias)
    args.salida.mkdir(parents=True, exist_ok=True)

    filas = []
    with tempfile.TemporaryDirectory() as temporal:
        for ruta in archivos:
            try:
                instancia = leer_mpl(ruta.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as error:
                print(f"{ruta.name}: entrada inválida: {error}")
                continue
            datos = Path(temporal) / (ruta.stem + ".dzn")
            datos.write_text(generar_dzn(instancia), encoding="utf-8")
            esperado = referencias.get(ruta.stem, referencia_txt(ruta))
            for solver in args.solvers:
                r = ejecutar(minizinc, solver, datos, MODELO, int(args.limite * 1000))
                fila = dict.fromkeys(CAMPOS, "")
                fila.update(
                    instancia=ruta.stem, n=instancia.n, m=instancia.m, solver=solver, estado=r.estado,
                    ct=formatear(instancia.presupuesto), maxM=instancia.max_movimientos,
                    tiempo_s=f"{r.tiempo:.3f}", soluciones=r.soluciones_intermedias,
                    nodos=r.estadisticas.get("nodes", r.estadisticas.get("nSolutions", "")),
                    fallas=r.estadisticas.get("failures", ""),
                    referencia=esperado or "",
                )
                if r.solucion:
                    ev = evaluar(instancia, r.x())
                    pol_modelo = r.valor("polarizacion_escalada", "escala_opiniones")
                    fila.update(
                        polarizacion=formatear(ev.polarizacion), pol_inicial=formatear(ev.polarizacion_inicial),
                        costo=formatear(ev.costo), movimientos=ev.movimientos,
                        verificada="sí" if ev.factible and pol_modelo == ev.polarizacion else "NO",
                    )
                    if esperado is not None:
                        fila["coincide"] = "sí" if coincide(ev.polarizacion, esperado) else "NO"
                elif r.errores:
                    print(f"   {r.errores[0][:200]}")
                filas.append(fila)
                print(
                    f"{ruta.stem:<28} {solver:<8} {r.estado:<17} pol={fila['polarizacion']:<10} "
                    f"t={r.tiempo:7.2f}s nodos={fila['nodos']} ref={fila['referencia']} {fila['coincide']}"
                )

    escribir_tablas(filas, args.salida)
    print(f"\nResultados guardados en {args.salida}")


if __name__ == "__main__":
    main()
