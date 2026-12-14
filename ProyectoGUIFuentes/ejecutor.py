"""Ejecución de Proyecto.mzn con MiniZinc y lectura de su salida --json-stream."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
MODELO = RAIZ_PROYECTO / "Proyecto.mzn"
DATOS = RAIZ_PROYECTO / "DatosProyecto.dzn"

ESTADOS = {
    "OPTIMAL_SOLUTION": "Óptimo probado",
    "SATISFIED": "Solución factible (óptimo no probado)",
    "ALL_SOLUTIONS": "Todas las soluciones",
    "UNSATISFIABLE": "Instancia insatisfactible",
    "UNBOUNDED": "No acotado",
    "UNSAT_OR_UNBOUNDED": "Insatisfactible o no acotado",
    "UNKNOWN": "Sin solución en el tiempo dado",
    "ERROR": "Error",
}

RUTAS_TIPICAS = [
    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "MiniZinc" / "minizinc.exe",
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "MiniZinc" / "minizinc.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiniZinc" / "minizinc.exe",
    Path("/Applications/MiniZincIDE.app/Contents/Resources/minizinc"),
    Path("/usr/bin/minizinc"),
    Path("/usr/local/bin/minizinc"),
]


def buscar_minizinc() -> str | None:
    """Devuelve la ruta del ejecutable de MiniZinc o None si no se encuentra."""
    propio = os.environ.get("MINIZINC")
    if propio and Path(propio).is_file():
        return propio
    en_path = shutil.which("minizinc")
    if en_path:
        return en_path
    for ruta in RUTAS_TIPICAS:
        if ruta.is_file():
            return str(ruta)
    return None


def _sin_consola() -> dict:
    """Evita que se abra una ventana de consola en Windows al lanzar MiniZinc."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def _terminar_arbol(proceso: subprocess.Popen) -> None:
    """Detiene MiniZinc y el solver que lanzó (en Windows, kill() no alcanza a los hijos)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proceso.pid)],
                       capture_output=True, **_sin_consola())
    else:
        proceso.kill()


def listar_solvers(minizinc: str) -> list[tuple[str, str]]:
    """Lista (etiqueta, id) de los solvers instalados que sirven para el modelo."""
    try:
        salida = subprocess.run(
            [minizinc, "--solvers-json"], capture_output=True, text=True, timeout=30, **_sin_consola()
        ).stdout
        solvers = json.loads(salida)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return [("Gecode", "gecode")]
    utiles = []
    for solver in solvers:
        etiquetas = set(solver.get("tags", []))
        instalado = "unknown" not in str(solver.get("version", "")).lower()
        interactivo = "gist" in solver.get("id", "")  # Gist abre su propia ventana
        if {"cp", "mip", "lcg", "int"} & etiquetas and instalado and not interactivo:
            nombre = f"{solver.get('name', solver['id'])} {solver.get('version', '')}".strip()
            utiles.append((nombre, solver["id"]))
    return utiles or [("Gecode", "gecode")]


@dataclass
class ResultadoMiniZinc:
    estado: str = "UNKNOWN"
    solucion: dict | None = None
    soluciones_intermedias: int = 0
    estadisticas: dict = field(default_factory=dict)
    errores: list[str] = field(default_factory=list)
    tiempo: float = 0.0
    comando: list[str] = field(default_factory=list)

    @property
    def descripcion_estado(self) -> str:
        return ESTADOS.get(self.estado, self.estado)

    def x(self) -> list[list[int]] | None:
        return self.solucion["x"] if self.solucion else None

    def valor(self, clave_escalada: str, clave_escala: str) -> Fraction | None:
        if not self.solucion:
            return None
        return Fraction(self.solucion[clave_escalada], self.solucion[clave_escala])


def ejecutar(
    minizinc: str,
    solver: str = "gecode",
    datos: Path = DATOS,
    modelo: Path = MODELO,
    limite_ms: int | None = None,
    estadisticas: bool = True,
) -> ResultadoMiniZinc:
    """Corre el modelo y devuelve la última solución y el estado final."""
    comando = [minizinc, "--solver", solver, "--json-stream"]
    if estadisticas:
        comando.append("--statistics")
    if "cp-sat" in solver.lower():
        # CP-SAT no acepta -t, y con --time-limit de MiniZinc queda colgado en Windows: se le
        # da el límite con su propio parámetro y se piden las soluciones intermedias.
        comando.append("-i")
        if limite_ms:
            comando += ["--params", f"max_time_in_seconds:{limite_ms / 1000:g}"]
    elif limite_ms:
        comando += ["--time-limit", str(limite_ms)]
    comando += [str(modelo), str(datos)]
    resultado = ResultadoMiniZinc(comando=comando)

    inicio = time.perf_counter()
    proceso = subprocess.Popen(
        comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        cwd=modelo.parent, **_sin_consola()
    )
    # Algunos solvers (p. ej. CP-SAT en Windows) no reciben el límite de MiniZinc y
    # MiniZinc no logra detenerlos: pasado el límite más un margen, se corta todo el árbol.
    espera = limite_ms / 1000 + 15 if limite_ms else None
    cortado = False
    try:
        salida, errores = proceso.communicate(timeout=espera)
    except subprocess.TimeoutExpired:
        cortado = True
        _terminar_arbol(proceso)
        salida, errores = proceso.communicate()
    resultado.tiempo = time.perf_counter() - inicio
    if cortado:
        resultado.estado = "UNKNOWN"
        resultado.errores.append("Se alcanzó el límite de tiempo y se detuvo el solver.")

    for linea in salida.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        try:
            evento = json.loads(linea)
        except json.JSONDecodeError:
            continue
        tipo = evento.get("type")
        if tipo == "solution":
            texto = evento.get("output", {}).get("default", "")
            try:
                resultado.solucion = json.loads(texto)
                resultado.soluciones_intermedias += 1
                if resultado.estado == "UNKNOWN":
                    resultado.estado = "SATISFIED"
            except json.JSONDecodeError:
                resultado.errores.append("No se pudo leer la salida del modelo: " + texto[:200])
        elif tipo == "status":
            resultado.estado = evento.get("status", resultado.estado)
        elif tipo == "statistics":
            resultado.estadisticas.update(evento.get("statistics", {}))
        elif tipo == "error":
            resultado.estado = "ERROR"
            resultado.errores.append(evento.get("message", str(evento)))
        elif tipo == "warning":
            pass
    if proceso.returncode != 0 and not resultado.errores and resultado.solucion is None:
        resultado.estado = "ERROR"
        resultado.errores.append(errores.strip() or f"MiniZinc terminó con código {proceso.returncode}.")
    return resultado
