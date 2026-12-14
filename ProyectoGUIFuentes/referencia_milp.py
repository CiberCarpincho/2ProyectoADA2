"""Solver de referencia independiente de MiniZinc (opcional, requiere scipy).

Resuelve la misma formulación de Proyecto.mzn con el solver MILP HiGHS que trae
scipy (scipy.optimize.milp). Se usó para obtener las salidas esperadas de
MisInstancias y validar los resultados de MiniZinc. Con --aleatorias compara
el óptimo del modelo contra una enumeración exhaustiva en instancias pequeñas,
calculando la polarización con la mediana directamente.

  python ProyectoGUIFuentes/referencia_milp.py DatosProyecto/EjemploEnunciado.mpl
  python ProyectoGUIFuentes/referencia_milp.py --aleatorias 150
"""
import sys, random, time
from pathlib import Path
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convertir_mpl import leer_mpl
from verificacion import costo_unitario as costo_unit, evaluar as _evaluar, formatear


def evaluar(ins, x):
    e = _evaluar(ins, x)
    return e.poblacion_final, e.costo, e.movimientos, e.polarizacion


def resolver_milp(ins, tiempo=120):
    n, m = ins.n, ins.m
    orden = sorted(range(m), key=lambda i: ins.valores[i])
    sep = [float(ins.valores[orden[k + 1]] - ins.valores[orden[k]]) for k in range(m - 1)]
    nx = m * m
    nl = m - 1
    N = nx + 2 * nl
    X = lambda i, j: i * m + j
    L = lambda k: nx + k
    B = lambda k: nx + nl + k
    c = np.zeros(N)
    for k in range(nl):
        c[L(k)] = sep[k]
    rows, lo, hi = [], [], []

    def add(coef, a, b):
        r = np.zeros(N)
        for idx, val in coef:
            r[idx] += val
        rows.append(r); lo.append(a); hi.append(b)

    for i in range(m):
        add([(X(i, j), 1) for j in range(m)], -np.inf, ins.poblacion[i])
    add([(X(i, j), float(costo_unit(ins, i, j))) for i in range(m) for j in range(m)], -np.inf, float(ins.presupuesto) + 1e-9)
    add([(X(i, j), abs(i - j)) for i in range(m) for j in range(m)], -np.inf, ins.max_movimientos)
    # acumulado_k = sum_{t<=k} q[orden[t]],  q_i = p_i - sum_j x_ij + sum_j x_ji
    for k in range(nl):
        base = sum(ins.poblacion[orden[t]] for t in range(k + 1))
        acc = []
        for t in range(k + 1):
            i = orden[t]
            for j in range(m):
                acc.append((X(i, j), -1)); acc.append((X(j, i), 1))
        # lado <= A  ->  lado - accvars <= base
        add([(L(k), 1)] + [(a, -v) for a, v in acc], -np.inf, base)
        # lado <= n - A -> lado + accvars <= n - base
        add([(L(k), 1)] + acc, -np.inf, n - base)
        # lado >= A - n(1-b) -> lado - acc - n b >= base - n
        add([(L(k), 1), (B(k), -n)] + [(a, -v) for a, v in acc], base - n, np.inf)
        # lado >= n - A - n b -> lado + acc + n b >= n - base
        add([(L(k), 1), (B(k), n)] + acc, n - base, np.inf)
    lb = np.zeros(N); ub = np.full(N, float(n))
    for i in range(m):
        ub[X(i, i)] = 0
    for k in range(nl):
        ub[L(k)] = n // 2; ub[B(k)] = 1
    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=np.ones(N),
               bounds=Bounds(lb, ub), options={"time_limit": tiempo, "mip_rel_gap": 0})
    dt = time.perf_counter() - t0
    if res.x is None:
        return None, dt, res
    x = [[int(round(res.x[X(i, j)])) for j in range(m)] for i in range(m)]
    return x, dt, res


def fuerza_bruta(ins):
    m = ins.m
    pares = [(i, j) for i in range(m) for j in range(m) if i != j]
    mejor = None

    def rec(k, x, salidas):
        nonlocal mejor
        if k == len(pares):
            q, costo, movs, pol = evaluar(ins, x)
            if costo <= ins.presupuesto and movs <= ins.max_movimientos:
                if mejor is None or pol < mejor:
                    mejor = pol
            return
        i, j = pares[k]
        for v in range(ins.poblacion[i] - salidas[i] + 1):
            x[i][j] = v; salidas[i] += v
            rec(k + 1, x, salidas)
            salidas[i] -= v
        x[i][j] = 0

    rec(0, [[0] * m for _ in range(m)], [0] * m)
    return mejor


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--aleatorias":
        total = int(args[1]) if len(args) > 1 else 150
        random.seed(7)
        for t in range(total):
            m = random.randint(2, 3)
            n = random.randint(1, 6)
            p = [0] * m
            for _ in range(n):
                p[random.randrange(m)] += 1
            if random.random() < .7:
                vals = sorted(random.sample([0, 0.1, 0.25, 0.3, 0.5, 0.75, 0.9, 1], m))
            else:
                vals = [random.choice([0, .25, .5, 1]) for _ in range(m)]
            txt = f"{n}\n{m}\n" + ",".join(map(str, p)) + "\n" + ",".join(map(str, vals)) + "\n" + \
                ",".join(str(random.randint(0, 3)) for _ in range(m)) + "\n" + \
                "\n".join(",".join("0" if i == j else str(random.randint(1, 6)) for j in range(m)) for i in range(m)) + \
                f"\n{random.randint(0, 20)}\n{random.randint(1, 8)}\n"
            ins = leer_mpl(txt)
            x, _, _ = resolver_milp(ins)
            pm = evaluar(ins, x)[3]
            pb = fuerza_bruta(ins)
            assert pm == pb, (txt, pm, pb)
        print(f"{total} instancias aleatorias: óptimo del modelo == óptimo por enumeración")
    else:
        for ruta in args:
            ins = leer_mpl(Path(ruta).read_text(encoding="utf-8-sig"))
            x, dt, res = resolver_milp(ins)
            if x is None:
                print(ruta, "sin solución:", res.message)
                continue
            q, costo, movs, pol = evaluar(ins, x)
            print(f"{Path(ruta).stem}: polarización {formatear(pol)}  costo {formatear(costo)}/{formatear(ins.presupuesto)}"
                  f"  movimientos {movs}/{ins.max_movimientos}  final {q}  {dt:.2f}s  ({res.message})")
