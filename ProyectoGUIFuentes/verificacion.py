"""Verificación independiente de una solución MinPol con aritmética exacta.

No depende de MiniZinc: recalcula la población final, el costo, los
movimientos y la polarización con la definición del enunciado (distancia a
la mediana), para comprobar lo que reporta el modelo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from statistics import median

from convertir_mpl import Instancia


@dataclass
class Chequeo:
    descripcion: str
    cumple: bool
    detalle: str = ""


@dataclass
class Evaluacion:
    poblacion_final: list[int]
    costo: Fraction
    movimientos: int
    mediana: Fraction
    polarizacion: Fraction
    polarizacion_inicial: Fraction
    mediana_inicial: Fraction
    chequeos: list[Chequeo] = field(default_factory=list)

    @property
    def factible(self) -> bool:
        return all(chequeo.cumple for chequeo in self.chequeos)


def costo_unitario(instancia: Instancia, i: int, j: int) -> Fraction:
    """Costo de mover una persona de la opinión i a la j (índices desde 0)."""
    if i == j:
        return Fraction(0)
    costo = instancia.costos[i][j] * (1 + Fraction(instancia.poblacion[i], instancia.n))
    if instancia.poblacion[j] == 0:
        costo += instancia.extras[j]
    return costo


def mediana_y_polarizacion(instancia: Instancia, poblacion) -> tuple[Fraction, Fraction]:
    """Pol(p, v) = sum_i p_i |v_i - mediana(p, v)|."""
    opiniones = []
    for i, personas in enumerate(poblacion):
        opiniones.extend([instancia.valores[i]] * personas)
    if not opiniones:
        return Fraction(0), Fraction(0)
    med = Fraction(median(opiniones))
    pol = sum(
        (personas * abs(instancia.valores[i] - med) for i, personas in enumerate(poblacion)),
        Fraction(0),
    )
    return med, pol


def evaluar(instancia: Instancia, x) -> Evaluacion:
    """Evalúa la matriz x[i][j] (personas que pasan de i a j)."""
    m = instancia.m
    p = instancia.poblacion
    salidas = [sum(x[i]) for i in range(m)]
    llegadas = [sum(x[j][i] for j in range(m)) for i in range(m)]
    final = [p[i] - salidas[i] + llegadas[i] for i in range(m)]
    costo = sum(
        (costo_unitario(instancia, i, j) * x[i][j] for i in range(m) for j in range(m)),
        Fraction(0),
    )
    movimientos = sum(abs(i - j) * x[i][j] for i in range(m) for j in range(m))
    mediana, polarizacion = mediana_y_polarizacion(instancia, final)
    mediana_ini, pol_ini = mediana_y_polarizacion(instancia, p)

    chequeos = [
        Chequeo(
            "x[i][j] son enteros no negativos",
            all(isinstance(x[i][j], int) and x[i][j] >= 0 for i in range(m) for j in range(m)),
        ),
        Chequeo(
            "Nadie se mueve a su misma opinión (x[i][i] = 0)",
            all(x[i][i] == 0 for i in range(m)),
        ),
        Chequeo(
            "Salidas de cada opinión ≤ personas iniciales",
            all(salidas[i] <= p[i] for i in range(m)),
            "; ".join(f"op{i + 1}: {salidas[i]} ≤ {p[i]}" for i in range(m) if salidas[i]),
        ),
        Chequeo(
            "Cada persona tiene una sola opinión (Σ final = n)",
            sum(final) == instancia.n and all(q >= 0 for q in final),
            f"{sum(final)} = {instancia.n}",
        ),
        Chequeo(
            "Costo total ≤ costo máximo ct",
            costo <= instancia.presupuesto,
            f"{formatear(costo)} ≤ {formatear(instancia.presupuesto)}",
        ),
        Chequeo(
            "Movimientos Σ|j−i|·x[i][j] ≤ maxM",
            movimientos <= instancia.max_movimientos,
            f"{movimientos} ≤ {instancia.max_movimientos}",
        ),
    ]
    return Evaluacion(final, costo, movimientos, mediana, polarizacion, pol_ini, mediana_ini, chequeos)


def formatear(valor, decimales: int = 6) -> str:
    """Muestra un número exacto sin ceros sobrantes."""
    texto = f"{float(valor):.{decimales}f}".rstrip("0").rstrip(".")
    return "0" if texto in ("-0", "") else texto
