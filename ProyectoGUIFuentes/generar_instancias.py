"""Genera de forma reproducible las instancias de prueba de MinPol.

  python ProyectoGUIFuentes/generar_instancias.py

Crea la batería de escalabilidad en DatosProyecto/ y las 5 instancias de reto
en MisInstancias/. Usa semillas fijas, así que siempre produce los mismos
archivos.
"""

from __future__ import annotations

import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def numero(valor: float, decimales: int = 2) -> str:
    texto = f"{valor:.{decimales}f}".rstrip("0").rstrip(".")
    return texto or "0"


def escribir(ruta: Path, n, p, v, ce, c, ct, maxm):
    m = len(p)
    assert sum(p) == n and len(v) == m and len(ce) == m and all(len(f) == m for f in c)
    lineas = [str(n), str(m), ",".join(map(str, p)), ",".join(numero(x, 4) for x in v),
              ",".join(numero(x) for x in ce)]
    lineas += [",".join(numero(x) for x in fila) for fila in c]
    lineas += [numero(ct), str(maxm)]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def costos_por_distancia(rng, m, base=1.0, ruido=1.0, decimales=1):
    """c[i][j] crece con |i-j| (cambiar a una opinión lejana cuesta más)."""
    return [[0 if i == j else round(base * abs(i - j) + rng.uniform(0, ruido), decimales)
             for j in range(m)] for i in range(m)]


def repartir(rng, n, pesos):
    total = sum(pesos)
    p = [int(n * w / total) for w in pesos]
    for _ in range(n - sum(p)):
        p[rng.choices(range(len(pesos)), weights=[w + 1e-9 for w in pesos])[0]] += 1
    return p


def valores_uniformes(m):
    return [k / (m - 1) for k in range(m)] if m > 1 else [0.5]


def bateria():
    """Instancias de tamaño creciente y de distinta naturaleza para el análisis."""
    salida = RAIZ / "DatosProyecto"
    # Ejemplo de la sección 2.2 adaptado (el enunciado no da v ni ce).
    escribir(salida / "Ejemplo22_adaptado.mpl", 10, [8, 0, 2], [0, 0.5, 1], [0, 0, 0],
             [[0, 3, 5], [2, 0, 3], [4, 3, 0]], 9, 4)

    tamanos = [(20, 3), (50, 5), (100, 7), (200, 10), (500, 15), (1000, 20), (2000, 30), (5000, 40)]
    for k, (n, m) in enumerate(tamanos):
        # Uniforme: personas repartidas al azar.
        rng = random.Random(100 + k)
        p = repartir(rng, n, [rng.random() for _ in range(m)])
        c = costos_por_distancia(rng, m, 1.0, 1.5)
        ce = [round(rng.uniform(0, 2), 1) for _ in range(m)]
        escribir(salida / f"Uniforme_n{n}_m{m}.mpl", n, p, valores_uniformes(m), ce, c,
                 round(0.15 * n * m / 3, 1), max(1, n * m // 6))

        # Polarizada: dos bandos casi iguales en los extremos.
        rng = random.Random(200 + k)
        pesos = [0.0] * m
        pesos[0], pesos[-1] = 1.0, 0.95
        if m > 4:
            pesos[1], pesos[-2] = 0.15, 0.12
        p = repartir(rng, n, pesos)
        c = costos_por_distancia(rng, m, 1.0, 1.0)
        ce = [round(rng.uniform(0.5, 3), 1) for _ in range(m)]
        escribir(salida / f"Polarizada_n{n}_m{m}.mpl", n, p, valores_uniformes(m), ce, c,
                 round(0.4 * n * (m - 1) / 2, 1), max(1, n * (m - 1) // 4))

    # Opiniones con valores desordenados y repetidos, varias vacías.
    for k, (n, m) in enumerate([(30, 6), (300, 12), (3000, 25)]):
        rng = random.Random(300 + k)
        v = [round(rng.choice([0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1]), 2) for _ in range(m)]
        pesos = [rng.random() if rng.random() < 0.6 else 0 for _ in range(m)]
        pesos[0] = max(pesos[0], 0.3)
        p = repartir(rng, n, pesos)
        c = costos_por_distancia(rng, m, 0.5, 3.0, 2)
        ce = [round(rng.uniform(0, 4), 2) for _ in range(m)]
        escribir(salida / f"Desordenada_n{n}_m{m}.mpl", n, p, v, ce, c, round(0.2 * n * 3, 2), n * 2)


def mis_instancias():
    """Cinco instancias diseñadas para retar a otros proyectos."""
    salida = RAIZ / "MisInstancias"

    # 1. Valores desordenados y repetidos: obliga a ordenar por valor y no por índice.
    rng = random.Random(1)
    v = [0.75, 0.0, 1.0, 0.25, 0.5, 0.25, 0.9, 0.1]
    p = [9, 14, 11, 0, 7, 3, 16, 0]
    c = [[0 if i == j else round(1 + 4 * abs(v[i] - v[j]) + rng.uniform(0, 1), 1) for j in range(8)] for i in range(8)]
    escribir(salida / "MiInstancia1_desordenada.mpl", 60, p, v, [0.5, 1, 1, 2.5, 1, 0.5, 2, 3], c, 75, 90)

    # 2. Población bipolar con un centro vacío y caro de ocupar.
    rng = random.Random(2)
    m = 11
    p = [62, 30, 8, 0, 0, 0, 0, 0, 9, 29, 62]
    c = costos_por_distancia(rng, m, 0.8, 0.6, 2)
    ce = [0, 0, 0, 4.5, 4, 3.5, 4, 4.5, 0, 0, 0]
    escribir(salida / "MiInstancia2_bipolar.mpl", 200, p, valores_uniformes(m), ce, c, 260, 420)

    # 3. Muchas opiniones vacías y costos con dos decimales.
    rng = random.Random(3)
    m = 14
    p = [0, 31, 0, 0, 22, 0, 40, 0, 0, 0, 25, 0, 32, 0]
    v = [round(k / (m - 1), 4) for k in range(m)]
    c = costos_por_distancia(rng, m, 0.65, 2.5, 2)
    ce = [round(rng.uniform(0.5, 3), 2) for _ in range(m)]
    escribir(salida / "MiInstancia3_vacios.mpl", 150, p, v, ce, c, 140.75, 260)

    # 4. Instancia grande con costos asimétricos.
    rng = random.Random(4)
    m, n = 30, 1500
    p = repartir(rng, n, [rng.random() ** 2 for _ in range(m)])
    c = [[0 if i == j else round((1.3 if j > i else 0.7) * abs(i - j) + rng.uniform(0, 2), 1) for j in range(m)]
         for i in range(m)]
    ce = [round(rng.uniform(0, 3), 1) for _ in range(m)]
    escribir(salida / "MiInstancia4_grande.mpl", n, p, valores_uniformes(m), ce, c, 2400, 3000)

    # 5. Presupuesto holgado pero pocos movimientos: maxM es la restricción activa.
    rng = random.Random(5)
    m, n = 16, 400
    p = repartir(rng, n, [1 if k in (0, 1, 2, 13, 14, 15) else 0.2 for k in range(m)])
    c = costos_por_distancia(rng, m, 0.3, 0.5, 2)
    ce = [round(rng.uniform(0, 1), 2) for _ in range(m)]
    escribir(salida / "MiInstancia5_movimientos.mpl", n, p, valores_uniformes(m), ce, c, 5000, 350)


if __name__ == "__main__":
    bateria()
    mis_instancias()
    print("Instancias generadas en DatosProyecto/ y MisInstancias/")
