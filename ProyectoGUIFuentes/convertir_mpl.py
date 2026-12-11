"""Lectura de instancias MinPol y conversión exacta a datos de MiniZinc."""

import argparse
import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import lcm
from pathlib import Path


@dataclass(frozen=True)
class Instancia:
    n: int
    m: int
    poblacion: tuple[int, ...]
    valores: tuple[Fraction, ...]
    extras: tuple[Fraction, ...]
    costos: tuple[tuple[Fraction, ...], ...]
    presupuesto: Fraction
    max_movimientos: int


def leer_entero(texto: str) -> int:
    if not re.fullmatch(r"[+-]?[0-9]+", texto):
        raise ValueError(f"Se esperaba un entero, se recibió {texto!r}.")
    return int(texto)


def leer_real(texto: str) -> Fraction:
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", texto):
        raise ValueError(f"Se esperaba un número con punto decimal, se recibió {texto!r}.")
    return Fraction(Decimal(texto))


def leer_lista(linea, cantidad, convertir, nombre):
    elementos = linea.split(",")
    if len(elementos) != cantidad:
        raise ValueError(f"{nombre}: se esperaban {cantidad} valores separados por comas.")
    try:
        return tuple(convertir(elemento.strip()) for elemento in elementos)
    except ValueError as error:
        raise ValueError(f"{nombre}: {error}") from error


def leer_mpl(texto: str) -> Instancia:
    """Valida el contenido textual de un archivo o formulario y devuelve sus datos."""
    lineas = [linea.strip() for linea in texto.lstrip("\ufeff").strip().splitlines()]
    if len(lineas) < 2:
        raise ValueError("Faltan las líneas de número de personas y de opiniones.")
    n, m = map(leer_entero, lineas[:2])
    if n <= 0 or m <= 0:
        raise ValueError("El número de personas y de opiniones debe ser positivo.")
    if len(lineas) != m + 7:
        raise ValueError(f"Para {m} opiniones se esperan {m + 7} líneas de datos.")

    poblacion = leer_lista(lineas[2], m, leer_entero, "Población inicial")
    valores = leer_lista(lineas[3], m, leer_real, "Valores de opinión")
    extras = leer_lista(lineas[4], m, leer_real, "Costos extra")
    costos = tuple(
        leer_lista(linea, m, leer_real, f"Fila de costos {i}")
        for i, linea in enumerate(lineas[5:5 + m], 1)
    )
    presupuesto = leer_real(lineas[5 + m])
    max_movimientos = leer_entero(lineas[6 + m])

    if any(personas < 0 for personas in poblacion) or sum(poblacion) != n:
        raise ValueError("La población inicial debe ser no negativa y sumar n.")
    if any(not 0 <= valor <= 1 for valor in valores):
        raise ValueError("Los valores de opinión deben estar entre 0 y 1.")
    if presupuesto < 0 or any(costo < 0 for costo in extras) or any(
        costo < 0 for fila in costos for costo in fila
    ):
        raise ValueError("Los costos y el presupuesto deben ser no negativos.")
    if any(costos[i][i] != 0 for i in range(m)):
        raise ValueError("La diagonal de la matriz de costos debe ser cero.")
    if max_movimientos <= 0:
        raise ValueError("MaxMovs debe ser un entero positivo.")

    return Instancia(n, m, poblacion, valores, extras, costos, presupuesto, max_movimientos)


def generar_dzn(instancia: Instancia) -> str:
    """Serializa los datos al contrato de Proyecto.mzn."""
    escala_opiniones = lcm(*(valor.denominator for valor in instancia.valores))
    valores = [int(valor * escala_opiniones) for valor in instancia.valores]

    # El recargo se determina por la distribución inicial del destino.
    costos_unitarios = []
    for i, fila in enumerate(instancia.costos):
        factor = 1 + Fraction(instancia.poblacion[i], instancia.n)
        for j, costo in enumerate(fila):
            extra = instancia.extras[j] if instancia.poblacion[j] == 0 else 0
            costos_unitarios.append(0 if i == j else costo * factor + extra)

    escala_costos = lcm(
        instancia.presupuesto.denominator, *(costo.denominator for costo in costos_unitarios)
    )
    costos = [int(costo * escala_costos) for costo in costos_unitarios]
    presupuesto = int(instancia.presupuesto * escala_costos)
    return (
        f"n = {instancia.n};\n"
        f"m = {instancia.m};\n"
        f"p = {list(instancia.poblacion)};\n"
        f"v_escalado = {valores};\n"
        f"escala_opiniones = {escala_opiniones};\n"
        f"costo_unitario_escalado = array2d(1..m, 1..m, {costos});\n"
        f"presupuesto_escalado = {presupuesto};\n"
        f"escala_costos = {escala_costos};\n"
        f"max_movimientos = {instancia.max_movimientos};\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="Ruta del archivo .mpl")
    parser.add_argument("-o", "--salida", type=Path, default=Path("DatosProyecto.dzn"))
    args = parser.parse_args()
    try:
        instancia = leer_mpl(args.entrada.read_text(encoding="utf-8-sig"))
        args.salida.write_text(generar_dzn(instancia), encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
