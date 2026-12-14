"""Genera las gráficas del informe a partir de los CSV de resultados.

  python Informe/graficas.py

Lee DatosProyecto/referencias_highs.csv, MisInstancias/referencias_highs.csv y,
si existe, Resultados/resultados.csv (salida de ejecutar_pruebas.py).
Requiere matplotlib.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
FIG = Path(__file__).resolve().parent / "figuras"
SERIES = {"gecode": "#257de0", "cp-sat": "#f47230", "cbc": "#6a4ce2", "coinbc": "#6a4ce2", "highs": "#00b894",
          "chuffed": "#c2417a"}
NOMBRES = {"gecode": "Gecode", "cp-sat": "OR-Tools CP-SAT", "cbc": "COIN-BC", "coinbc": "COIN-BC", "highs": "HiGHS",
           "chuffed": "Chuffed"}
LIMITE_S = 120  # límite por ejecución usado en la batería del informe
TEXTO, TEXTO2, REJILLA = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": TEXTO2, "axes.labelcolor": TEXTO, "xtick.color": TEXTO2,
    "ytick.color": TEXTO2, "axes.spines.top": False, "axes.spines.right": False,
})


def leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def reduccion():
    filas = leer(RAIZ / "DatosProyecto/referencias_highs.csv") + leer(RAIZ / "MisInstancias/referencias_highs.csv")
    datos = []
    for f in filas:
        inicial, final = float(f["polarizacion_inicial"]), float(f["polarizacion_optima"])
        datos.append((f["instancia"], 100 * (inicial - final) / inicial if inicial else 0))
    datos.sort(key=lambda t: t[1])
    fig, ax = plt.subplots(figsize=(6.4, 6.2))
    y = range(len(datos))
    ax.barh(list(y), [d[1] for d in datos], color="#257de0", height=0.62)
    for k, (_, valor) in enumerate(datos):
        ax.text(valor + 1, k, f"{valor:.1f} %", va="center", fontsize=7.5, color=TEXTO)
    ax.set_yticks(list(y), [d[0].replace("_", " ") for d in datos], fontsize=7.5)
    ax.set_xlabel("Reducción de la polarización en el óptimo (%)")
    ax.set_xlim(0, 105)
    ax.xaxis.grid(True, color=REJILLA)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(FIG / "reduccion_polarizacion.png", dpi=200)
    plt.close(fig)


def tiempos():
    ruta = RAIZ / "Resultados/resultados.csv"
    if not ruta.exists():
        return
    filas = leer(ruta)
    solvers = [s for s in ORDEN if any(f["solver"] == s for f in filas)]
    solvers += [s for s in dict.fromkeys(f["solver"] for f in filas) if s not in solvers]
    # Un panel por solver (mismos ejes): así los puntos no se tapan entre sí.
    fig, ejes = plt.subplots(1, len(solvers), figsize=(6.6, 2.5), sharex=True, sharey=True, squeeze=False)
    limite = LIMITE_S
    for ax, solver in zip(ejes[0], solvers):
        puntos = [(int(f["n"]) * int(f["m"]) ** 2, float(f["tiempo_s"]), f["estado"] == "OPTIMAL_SOLUTION")
                  for f in filas if f["solver"] == solver]
        color = SERIES.get(solver, "#6a4ce2")
        ax.axhline(limite, color=TEXTO2, lw=0.8, ls=(0, (3, 3)), zorder=1)
        ax.scatter([p[0] for p in puntos if p[2]], [p[1] for p in puntos if p[2]], color=color, s=16,
                   edgecolor="white", linewidth=0.6, zorder=3)
        ax.scatter([p[0] for p in puntos if not p[2]], [p[1] for p in puntos if not p[2]], facecolor="white",
                   edgecolor=color, linewidth=1.2, s=16, zorder=3)
        probados = sum(p[2] for p in puntos)
        ax.set_title(f"{NOMBRES.get(solver, solver)}\n{probados}/{len(puntos)} óptimos probados", fontsize=8,
                     color=TEXTO)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.grid(True, color=REJILLA, which="major", lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=7)
    ejes[0][0].set_ylabel("Tiempo (s)")
    ejes[0][0].text(ejes[0][0].get_xlim()[0] * 1.3, limite * 0.62, "límite", fontsize=6.5, color=TEXTO2)
    fig.supxlabel("Tamaño n·m² (escala log)   ·   marcador vacío: se alcanzó el límite sin probar el óptimo",
                  fontsize=7.5, color=TEXTO)
    fig.tight_layout()
    fig.savefig(FIG / "tiempos_solvers.png", dpi=200)
    plt.close(fig)


ORDEN = ["gecode", "chuffed", "cp-sat", "cbc", "coinbc", "highs"]


def tabla_solvers():
    """Tabla LaTeX compacta: una fila por instancia, polarización y tiempo por solver."""
    ruta = RAIZ / "Resultados/resultados.csv"
    if not ruta.exists():
        return
    filas = leer(ruta)
    solvers = [s for s in ORDEN if any(f["solver"] == s for f in filas)]
    solvers += [s for s in dict.fromkeys(f["solver"] for f in filas) if s not in solvers]
    por_instancia = {}
    for f in filas:
        por_instancia.setdefault(f["instancia"], {})[f["solver"]] = f
    lineas, grupo = [], None
    for instancia, celdas in por_instancia.items():
        base = next(iter(celdas.values()))
        nuevo = instancia.startswith("MiInstancia")
        if grupo is not None and nuevo != grupo:
            lineas.append(r"\midrule")
        grupo = nuevo
        fila = [instancia.replace("_", r"\_"), base["n"], base["m"], base["referencia"] or "--"]
        for s in solvers:
            f = celdas.get(s)
            if not f or not f["polarizacion"]:
                fila += ["--", f"{float(f['tiempo_s']):.1f}" if f else "--"]
                continue
            valor = f["polarizacion"]
            if f["estado"] != "OPTIMAL_SOLUTION":
                valor += r"$^\dagger$"
            if f["coincide"] == "NO":
                valor = r"\textbf{" + valor + "}"
            fila += [valor, f"{float(f['tiempo_s']):.2f}" if float(f["tiempo_s"]) < 100 else f"{float(f['tiempo_s']):.0f}"]
        lineas.append(" & ".join(fila) + r" \\")
    encabezado = " & ".join(r"\multicolumn{2}{c}{" + NOMBRES.get(s, s).replace("OR-Tools ", "") + "}" for s in solvers)
    reglas = "".join(rf"\cmidrule(lr){{{5 + 2 * k}-{6 + 2 * k}}}" for k in range(len(solvers)))
    sub = " & ".join([r"$\Pol$ & $t$ (s)"] * len(solvers))
    destino = Path(__file__).resolve().parent
    (destino / "tabla_solvers.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    (destino / "tabla_solvers_cab.tex").write_text(

        f"\\newcommand{{\\cabeceraSolvers}}{{ & & & & {encabezado}\\\\ {reglas}\n"
        f"Instancia & $n$ & $m$ & Óptimo & {sub}\\\\}}\n", encoding="utf-8")


def tabla_referencia():
    """Tabla LaTeX con los óptimos de referencia (HiGHS) de todas las instancias."""
    import sys
    sys.path.insert(0, str(RAIZ / "ProyectoGUIFuentes"))
    from convertir_mpl import leer_mpl

    lineas = []
    for carpeta in ("DatosProyecto", "MisInstancias"):
        for f in leer(RAIZ / carpeta / "referencias_highs.csv"):
            ins = leer_mpl((RAIZ / carpeta / (f["instancia"] + ".mpl")).read_text(encoding="utf-8-sig"))
            inicial, final = float(f["polarizacion_inicial"]), float(f["polarizacion_optima"])
            red = 100 * (inicial - final) / inicial if inicial else 0
            nombre = f["instancia"].replace("_", r"\_")
            lineas.append(f"{nombre} & {ins.n} & {ins.m} & {f['polarizacion_inicial']} & {f['polarizacion_optima']} & "
                          f"{red:.1f} & {float(f['costo']):.2f}/{f['ct']} & {f['movimientos']}/{f['maxM']} & "
                          f"{float(f['tiempo_highs_s']):.2f} \\\\")
        lineas.append(r"\midrule")
    (Path(__file__).resolve().parent / "tabla_referencia.tex").write_text("\n".join(lineas[:-1]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    tabla_referencia()
    reduccion()
    tiempos()
    tabla_solvers()
    print("Gráficas generadas en", FIG)
