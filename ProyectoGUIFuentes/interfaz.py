"""Interfaz gráfica de MinPol (Tkinter).

Permite cargar un archivo .mpl o configurar la entrada a mano. El botón
«Ejecutar modelo» crea DatosProyecto.dzn, ejecuta Proyecto.mzn con MiniZinc
y despliega la solución junto con la verificación de cada restricción.

Uso:  python ProyectoGUIFuentes/interfaz.py [archivo.mpl]
"""

from __future__ import annotations

import sys
import threading
import tkinter as tk
from fractions import Fraction
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))

from convertir_mpl import Instancia, generar_dzn, leer_mpl  # noqa: E402
from ejecutor import DATOS, MODELO, RAIZ_PROYECTO, buscar_minizinc, ejecutar, listar_solvers  # noqa: E402
from verificacion import Chequeo, costo_unitario, evaluar, formatear  # noqa: E402

EJEMPLO = """20
5
12,4,0,4,0
0,0.25,0.5,0.75,1
1,2,1,1,3
0,2,4,5,7
1,0,3,4,6
3,2,0,2,4
4,2,1,0,2
8,5,3,2,0
20
18
"""

COLOR_INICIAL = "#9aa5b1"
COLOR_FINAL = "#2f6fdf"
COLOR_OK = "#1d7a3a"
COLOR_MAL = "#b42318"
COLOR_AVISO = "#a15c00"


class Desplazable(ttk.Frame):
    """Marco con barras de desplazamiento para tablas grandes."""

    def __init__(self, padre, **kw):
        super().__init__(padre, **kw)
        self.lienzo = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        barra_y = ttk.Scrollbar(self, orient="vertical", command=self.lienzo.yview)
        barra_x = ttk.Scrollbar(self, orient="horizontal", command=self.lienzo.xview)
        self.interior = ttk.Frame(self.lienzo)
        self.interior.bind("<Configure>", lambda _: self.lienzo.configure(scrollregion=self.lienzo.bbox("all")))
        self.lienzo.create_window((0, 0), window=self.interior, anchor="nw")
        self.lienzo.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        self.lienzo.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)


class Aplicacion(tk.Tk):
    def __init__(self, archivo_inicial: str | None = None):
        super().__init__()
        self.title("MinPol — Minimizar la polarización de una población")
        self.geometry("1360x820")
        self.minsize(1100, 680)
        estilo = ttk.Style(self)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("Titulo.TLabel", font=("Segoe UI", 11, "bold"))
        estilo.configure("Dato.TLabel", font=("Segoe UI", 16, "bold"))
        estilo.configure("Accion.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))
        estilo.configure("Treeview", rowheight=22)
        estilo.configure("Uso.Horizontal.TProgressbar", background=COLOR_FINAL, troughcolor="#e6e6e6",
                         bordercolor="#c8c8c8", lightcolor=COLOR_FINAL, darkcolor=COLOR_FINAL)

        self.minizinc = buscar_minizinc()
        self.solvers: list[tuple[str, str]] = []
        self.entradas_tabla: list[dict[str, ttk.Entry]] = []
        self.entradas_costos: list[list[ttk.Entry]] = []
        self.instancia: Instancia | None = None

        self._construir_barra()
        panel = ttk.PanedWindow(self, orient="horizontal")
        panel.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        izquierda = ttk.Frame(panel)
        derecha = ttk.Frame(panel)
        panel.add(izquierda, weight=2)
        panel.add(derecha, weight=3)
        self._construir_entrada(izquierda)
        self._construir_resultados(derecha)

        self._cargar_texto(EJEMPLO)
        if archivo_inicial:
            self._abrir_ruta(Path(archivo_inicial))
        self._actualizar_solvers()

    # ------------------------------------------------------------------ barra
    def _construir_barra(self):
        barra = ttk.Frame(self, padding=8)
        barra.pack(fill="x")
        ttk.Button(barra, text="Abrir .mpl…", command=self.abrir).pack(side="left")
        ttk.Button(barra, text="Guardar .mpl…", command=self.guardar).pack(side="left", padx=4)
        ttk.Button(barra, text="Ejemplo del enunciado", command=lambda: self._cargar_texto(EJEMPLO)).pack(side="left")
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=10)

        ttk.Label(barra, text="Solver:").pack(side="left")
        self.var_solver = tk.StringVar()
        self.combo_solver = ttk.Combobox(barra, textvariable=self.var_solver, width=26, state="readonly")
        self.combo_solver.pack(side="left", padx=(4, 10))
        ttk.Label(barra, text="Límite (s):").pack(side="left")
        self.var_limite = tk.StringVar(value="60")
        ttk.Spinbox(barra, from_=0, to=3600, textvariable=self.var_limite, width=6).pack(side="left", padx=4)
        self.boton_ejecutar = ttk.Button(
            barra, text="▶  Ejecutar modelo", style="Accion.TButton", command=self.ejecutar_modelo
        )
        self.boton_ejecutar.pack(side="left", padx=10)
        self.progreso = ttk.Progressbar(barra, mode="determinate", length=120)
        self.progreso.pack(side="left")

        ttk.Button(barra, text="Ubicar MiniZinc…", command=self.ubicar_minizinc).pack(side="right")
        self.var_mzn = tk.StringVar()
        ttk.Label(barra, textvariable=self.var_mzn, foreground="#555").pack(side="right", padx=6)

    def _actualizar_solvers(self):
        if self.minizinc:
            self.var_mzn.set(f"MiniZinc: {self.minizinc}")
            self.solvers = listar_solvers(self.minizinc)
        else:
            self.var_mzn.set("MiniZinc no encontrado")
            self.solvers = [("Gecode", "gecode")]
        self.combo_solver["values"] = [nombre for nombre, _ in self.solvers]
        preferido = next((k for k, (_, ident) in enumerate(self.solvers) if "gecode" in ident), 0)
        self.combo_solver.current(preferido)

    def ubicar_minizinc(self):
        ruta = filedialog.askopenfilename(title="Ejecutable de MiniZinc (minizinc / minizinc.exe)")
        if ruta:
            self.minizinc = ruta
            self._actualizar_solvers()

    # ---------------------------------------------------------------- entrada
    def _construir_entrada(self, padre):
        ttk.Label(padre, text="Entrada del problema", style="Titulo.TLabel").pack(anchor="w")
        generales = ttk.Frame(padre, padding=(0, 6))
        generales.pack(fill="x")
        self.var_n = tk.StringVar()
        self.var_m = tk.StringVar()
        self.var_ct = tk.StringVar()
        self.var_maxm = tk.StringVar()
        self.var_suma = tk.StringVar()
        campos = [
            ("n (personas)", self.var_n),
            ("ct (costo máximo)", self.var_ct),
            ("maxM (movimientos)", self.var_maxm),
        ]
        for k, (texto, var) in enumerate(campos):
            ttk.Label(generales, text=texto).grid(row=0, column=2 * k, sticky="w", padx=(0, 4))
            ttk.Entry(generales, textvariable=var, width=10).grid(row=0, column=2 * k + 1, padx=(0, 12))
        ttk.Label(generales, text="m (opiniones)").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Spinbox(generales, from_=1, to=200, textvariable=self.var_m, width=8).grid(
            row=1, column=1, sticky="w", pady=(6, 0)
        )
        ttk.Button(generales, text="Redimensionar tablas", command=self.redimensionar).grid(
            row=1, column=2, columnspan=2, sticky="w", pady=(6, 0)
        )
        ttk.Label(generales, textvariable=self.var_suma, foreground="#555").grid(
            row=1, column=4, columnspan=2, sticky="w", pady=(6, 0)
        )

        cuaderno = ttk.Notebook(padre)
        cuaderno.pack(fill="both", expand=True)
        self.marco_opiniones = Desplazable(cuaderno)
        self.marco_costos = Desplazable(cuaderno)
        cuaderno.add(self.marco_opiniones, text="Opiniones: p, v, ce")
        cuaderno.add(self.marco_costos, text="Matriz de costos c[i][j]")
        ttk.Label(
            padre,
            foreground="#555",
            wraplength=480,
            justify="left",
            text="Use punto decimal. La suma de p debe ser n, los valores v deben estar en [0, 1] "
            "y la diagonal de costos debe ser 0. Fila = opinión de origen, columna = destino.",
        ).pack(anchor="w", pady=(6, 0))

    def redimensionar(self):
        try:
            m = int(self.var_m.get())
            if m <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Dato inválido", "m debe ser un entero positivo.")
            return
        anterior = self._leer_tablas()
        self._crear_tablas(m)
        for i in range(min(m, len(anterior["p"]))):
            for clave in ("p", "v", "ce"):
                self._poner(self.entradas_tabla[i][clave], anterior[clave][i])
            for j in range(min(m, len(anterior["c"][i]))):
                self._poner(self.entradas_costos[i][j], anterior["c"][i][j])
        for i in range(m):
            for j in range(m):
                if i == j or not self.entradas_costos[i][j].get():
                    self._poner(self.entradas_costos[i][j], "0")
            for clave in ("p", "v", "ce"):
                if not self.entradas_tabla[i][clave].get():
                    self._poner(self.entradas_tabla[i][clave], "0")
        self._actualizar_suma()

    @staticmethod
    def _poner(entrada: ttk.Entry, texto: str):
        entrada.delete(0, "end")
        entrada.insert(0, texto)

    def _crear_tablas(self, m: int):
        for hijo in self.marco_opiniones.interior.winfo_children():
            hijo.destroy()
        for hijo in self.marco_costos.interior.winfo_children():
            hijo.destroy()
        tabla = self.marco_opiniones.interior
        for col, texto in enumerate(["Opinión", "p (personas)", "v (valor)", "ce (costo extra)"]):
            ttk.Label(tabla, text=texto, style="Titulo.TLabel").grid(row=0, column=col, padx=6, pady=4)
        self.entradas_tabla = []
        for i in range(m):
            ttk.Label(tabla, text=f"op {i + 1}").grid(row=i + 1, column=0, padx=6)
            fila = {}
            for col, clave in enumerate(("p", "v", "ce"), start=1):
                entrada = ttk.Entry(tabla, width=12, justify="right")
                entrada.grid(row=i + 1, column=col, padx=4, pady=1)
                if clave == "p":
                    entrada.bind("<KeyRelease>", lambda _e: self._actualizar_suma())
                fila[clave] = entrada
            self.entradas_tabla.append(fila)

        matriz = self.marco_costos.interior
        ttk.Label(matriz, text="origen \\ destino").grid(row=0, column=0, padx=4)
        for j in range(m):
            ttk.Label(matriz, text=f"op {j + 1}", style="Titulo.TLabel").grid(row=0, column=j + 1, padx=2)
        self.entradas_costos = []
        for i in range(m):
            ttk.Label(matriz, text=f"op {i + 1}", style="Titulo.TLabel").grid(row=i + 1, column=0, padx=4)
            fila = []
            for j in range(m):
                entrada = ttk.Entry(matriz, width=7, justify="right")
                entrada.grid(row=i + 1, column=j + 1, padx=1, pady=1)
                fila.append(entrada)
            self.entradas_costos.append(fila)

    def _leer_tablas(self) -> dict:
        return {
            "p": [f["p"].get().strip() for f in self.entradas_tabla],
            "v": [f["v"].get().strip() for f in self.entradas_tabla],
            "ce": [f["ce"].get().strip() for f in self.entradas_tabla],
            "c": [[e.get().strip() for e in fila] for fila in self.entradas_costos],
        }

    def _actualizar_suma(self):
        try:
            suma = sum(int(f["p"].get() or 0) for f in self.entradas_tabla)
            self.var_suma.set(f"Σp = {suma}")
        except ValueError:
            self.var_suma.set("Σp = ?")

    def texto_mpl(self) -> str:
        """Arma la entrada en el formato .mpl de la sección 3.1 del enunciado."""
        t = self._leer_tablas()
        lineas = [
            self.var_n.get().strip(),
            str(len(t["p"])),
            ",".join(t["p"]),
            ",".join(t["v"]),
            ",".join(t["ce"]),
            *(",".join(fila) for fila in t["c"]),
            self.var_ct.get().strip(),
            self.var_maxm.get().strip(),
        ]
        return "\n".join(lineas) + "\n"

    def _cargar_texto(self, texto: str):
        instancia = leer_mpl(texto)
        lineas = [linea.strip() for linea in texto.lstrip("﻿").strip().splitlines()]
        m = instancia.m
        self.var_n.set(lineas[0])
        self.var_m.set(str(m))
        self._crear_tablas(m)
        for clave, linea in zip(("p", "v", "ce"), lineas[2:5]):
            for i, valor in enumerate(linea.split(",")):
                self._poner(self.entradas_tabla[i][clave], valor.strip())
        for i, linea in enumerate(lineas[5:5 + m]):
            for j, valor in enumerate(linea.split(",")):
                self._poner(self.entradas_costos[i][j], valor.strip())
        self.var_ct.set(lineas[5 + m])
        self.var_maxm.set(lineas[6 + m])
        self._actualizar_suma()

    def abrir(self):
        ruta = filedialog.askopenfilename(
            title="Abrir instancia",
            initialdir=RAIZ_PROYECTO / "DatosProyecto",
            filetypes=[("Instancias MinPol", "*.mpl"), ("Todos los archivos", "*.*")],
        )
        if ruta:
            self._abrir_ruta(Path(ruta))

    def _abrir_ruta(self, ruta: Path):
        try:
            self._cargar_texto(ruta.read_text(encoding="utf-8-sig"))
            self.title(f"MinPol — {ruta.name}")
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo abrir", f"{ruta.name}: {error}")

    def guardar(self):
        try:
            texto = self.texto_mpl()
            leer_mpl(texto)
        except ValueError as error:
            messagebox.showerror("Entrada inválida", str(error))
            return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".mpl", filetypes=[("Instancias MinPol", "*.mpl")], initialdir=RAIZ_PROYECTO
        )
        if ruta:
            Path(ruta).write_text(texto, encoding="utf-8")

    # ------------------------------------------------------------- ejecución
    def ejecutar_modelo(self):
        if not self.minizinc:
            messagebox.showerror(
                "MiniZinc no encontrado",
                "Instale MiniZinc o use «Ubicar MiniZinc…» para indicar el ejecutable.",
            )
            return
        try:
            self.instancia = leer_mpl(self.texto_mpl())
        except ValueError as error:
            messagebox.showerror("Entrada inválida", str(error))
            return
        try:
            DATOS.write_text(generar_dzn(self.instancia), encoding="utf-8")
        except OSError as error:
            messagebox.showerror("No se pudo escribir DatosProyecto.dzn", str(error))
            return
        try:
            limite = int(float(self.var_limite.get()) * 1000)
        except ValueError:
            limite = 0
        solver = self.solvers[self.combo_solver.current()][1] if self.solvers else "gecode"

        self.boton_ejecutar.state(["disabled"])
        self.progreso.configure(mode="indeterminate")
        self.progreso.start(12)
        self._estado("Ejecutando Proyecto.mzn…", COLOR_AVISO)
        hilo = threading.Thread(
            target=self._trabajo, args=(solver, limite or None), daemon=True
        )
        hilo.start()

    def _trabajo(self, solver: str, limite: int | None):
        try:
            resultado = ejecutar(self.minizinc, solver, DATOS, MODELO, limite)
        except Exception as error:  # se muestra en la interfaz
            resultado = error
        self.after(0, self._mostrar, resultado)

    # ------------------------------------------------------------ resultados
    def _construir_resultados(self, padre):
        ttk.Label(padre, text="Resultados", style="Titulo.TLabel").pack(anchor="w")
        self.etiqueta_estado = tk.Label(
            padre, text="Configure la entrada y presione «Ejecutar modelo».", anchor="w",
            font=("Segoe UI", 11, "bold"), fg="white", bg="#555", padx=10, pady=6,
        )
        self.etiqueta_estado.pack(fill="x", pady=(4, 6))

        tarjetas = ttk.Frame(padre)
        tarjetas.pack(fill="x")
        self.var_pol = tk.StringVar(value="—")
        self.var_pol_det = tk.StringVar(value="")
        self.var_costo = tk.StringVar(value="—")
        self.var_movs = tk.StringVar(value="—")
        datos = [
            ("Polarización final", self.var_pol, self.var_pol_det, False),
            ("Costo usado / ct", self.var_costo, None, True),
            ("Movimientos / maxM", self.var_movs, None, True),
        ]
        barras = []
        for col, (titulo, var, detalle, con_barra) in enumerate(datos):
            marco = ttk.LabelFrame(tarjetas, text=titulo, padding=8)
            marco.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0))
            tarjetas.columnconfigure(col, weight=1)
            ttk.Label(marco, textvariable=var, style="Dato.TLabel").pack(anchor="w")
            if detalle is not None:
                ttk.Label(marco, textvariable=detalle, foreground="#555").pack(anchor="w")
            if con_barra:
                barra = ttk.Progressbar(marco, maximum=100, length=180, style="Uso.Horizontal.TProgressbar")
                barra.pack(anchor="w", fill="x", pady=(4, 0))
                barras.append(barra)
        self.barra_costo, self.barra_movs = barras

        marco_r = ttk.LabelFrame(padre, text="Cumplimiento de restricciones (verificación independiente)", padding=6)
        marco_r.pack(fill="x", pady=6)
        self.lista_restricciones = tk.Text(marco_r, height=8, wrap="word", relief="flat", font=("Segoe UI", 10))
        self.lista_restricciones.tag_configure("ok", foreground=COLOR_OK)
        self.lista_restricciones.tag_configure("mal", foreground=COLOR_MAL)
        self.lista_restricciones.tag_configure("gris", foreground="#555")
        self.lista_restricciones.pack(fill="x")
        self.lista_restricciones.configure(state="disabled")

        cuaderno = ttk.Notebook(padre)
        cuaderno.pack(fill="both", expand=True)
        self.grafico = tk.Canvas(cuaderno, background="white", highlightthickness=0)
        self.grafico.bind("<Configure>", lambda _e: self._dibujar_grafico())
        cuaderno.add(self.grafico, text="Distribución inicial vs final")

        marco_mov = ttk.Frame(cuaderno)
        columnas = ("origen", "destino", "personas", "unitario", "costo", "movs")
        self.tabla_mov = ttk.Treeview(marco_mov, columns=columnas, show="headings")
        for col, texto, ancho in zip(
            columnas,
            ("Desde", "Hacia", "Personas x[i][j]", "Costo unitario", "Costo", "Movimientos"),
            (90, 90, 120, 120, 100, 100),
        ):
            self.tabla_mov.heading(col, text=texto)
            self.tabla_mov.column(col, width=ancho, anchor="center")
        self.tabla_mov.pack(fill="both", expand=True)
        cuaderno.add(marco_mov, text="Esfuerzos realizados")

        self.marco_matriz = Desplazable(cuaderno)
        cuaderno.add(self.marco_matriz, text="Matriz x[i][j]")

        self.texto_crudo = tk.Text(cuaderno, wrap="none", font=("Consolas", 9))
        cuaderno.add(self.texto_crudo, text="Detalle de MiniZinc")
        self.ultima_evaluacion = None

    def _estado(self, texto: str, color: str):
        self.etiqueta_estado.configure(text=texto, bg=color)

    def _mostrar(self, resultado):
        self.progreso.stop()
        self.progreso.configure(mode="determinate", value=0)
        self.boton_ejecutar.state(["!disabled"])
        self.texto_crudo.delete("1.0", "end")
        if isinstance(resultado, Exception):
            self._estado(f"Error al ejecutar MiniZinc: {resultado}", COLOR_MAL)
            return

        detalle = [
            "Archivo de datos generado: " + str(DATOS),
            "Comando: " + " ".join(f'"{a}"' if " " in a else a for a in resultado.comando),
            f"Estado: {resultado.estado}",
            f"Tiempo total: {resultado.tiempo:.3f} s",
            f"Soluciones mejoradas encontradas: {resultado.soluciones_intermedias}",
            "",
            "Estadísticas del solver:",
            *(f"  {k}: {v}" for k, v in resultado.estadisticas.items()),
        ]
        if resultado.errores:
            detalle += ["", "Errores:", *resultado.errores]
        if resultado.solucion:
            detalle += ["", "Última solución (JSON):", str(resultado.solucion)]
        detalle += ["", "Contenido de DatosProyecto.dzn:", DATOS.read_text(encoding="utf-8")]
        self.texto_crudo.insert("1.0", "\n".join(detalle))

        if resultado.solucion is None:
            color = COLOR_MAL if resultado.estado in ("ERROR", "UNSATISFIABLE") else COLOR_AVISO
            mensaje = resultado.descripcion_estado
            if resultado.errores:
                mensaje += ": " + resultado.errores[0].splitlines()[0][:150]
            self._estado(mensaje, color)
            self._limpiar_resultados()
            return

        instancia = self.instancia
        x = resultado.x()
        ev = evaluar(instancia, x)
        self.ultima_evaluacion = ev
        pol_modelo = resultado.valor("polarizacion_escalada", "escala_opiniones")
        costo_modelo = resultado.valor("costo_escalado", "escala_costos")

        optimo = resultado.estado == "OPTIMAL_SOLUTION"
        color = COLOR_OK if optimo and ev.factible else COLOR_AVISO
        self._estado(
            f"{resultado.descripcion_estado} con {self.combo_solver.get()} en {resultado.tiempo:.2f} s",
            color,
        )
        self.var_pol.set(formatear(ev.polarizacion))
        self.var_pol_det.set(
            f"inicial {formatear(ev.polarizacion_inicial)} · mediana final {formatear(ev.mediana)}"
        )
        self.var_costo.set(f"{formatear(ev.costo)} / {formatear(instancia.presupuesto)}")
        self.var_movs.set(f"{ev.movimientos} / {instancia.max_movimientos}")
        self.barra_costo["value"] = 100 * float(ev.costo / instancia.presupuesto) if instancia.presupuesto else 0
        self.barra_movs["value"] = 100 * ev.movimientos / instancia.max_movimientos

        chequeos = list(ev.chequeos)
        chequeos.append(Chequeo(
            "Polarización del modelo = Σ p_i·|v_i − mediana| recalculada",
            pol_modelo == ev.polarizacion,
            f"{formatear(pol_modelo)} = {formatear(ev.polarizacion)}",
        ))
        chequeos.append(Chequeo(
            "Costo del modelo = costo recalculado",
            costo_modelo == ev.costo,
            f"{formatear(costo_modelo)} = {formatear(ev.costo)}",
        ))
        caja = self.lista_restricciones
        caja.configure(state="normal")
        caja.delete("1.0", "end")
        for chequeo in chequeos:
            caja.insert("end", "✔ " if chequeo.cumple else "✘ ", "ok" if chequeo.cumple else "mal")
            caja.insert("end", chequeo.descripcion)
            if chequeo.detalle:
                caja.insert("end", f"   ({chequeo.detalle})", "gris")
            caja.insert("end", "\n")
        caja.configure(height=len(chequeos), state="disabled")

        self.tabla_mov.delete(*self.tabla_mov.get_children())
        m = instancia.m
        for i in range(m):
            for j in range(m):
                if x[i][j]:
                    unitario = costo_unitario(instancia, i, j)
                    self.tabla_mov.insert("", "end", values=(
                        f"op {i + 1} (v={formatear(instancia.valores[i])})",
                        f"op {j + 1} (v={formatear(instancia.valores[j])})",
                        x[i][j],
                        formatear(unitario),
                        formatear(unitario * x[i][j]),
                        abs(i - j) * x[i][j],
                    ))
        if not self.tabla_mov.get_children():
            self.tabla_mov.insert("", "end", values=("—", "—", "Ningún cambio", "", "", ""))
        self._dibujar_matriz(x)
        self._dibujar_grafico()

    def _limpiar_resultados(self):
        self.ultima_evaluacion = None
        for var in (self.var_pol, self.var_costo, self.var_movs):
            var.set("—")
        self.var_pol_det.set("")
        self.barra_costo["value"] = 0
        self.barra_movs["value"] = 0
        self.tabla_mov.delete(*self.tabla_mov.get_children())
        self.lista_restricciones.configure(state="normal")
        self.lista_restricciones.delete("1.0", "end")
        self.lista_restricciones.configure(state="disabled")
        for hijo in self.marco_matriz.interior.winfo_children():
            hijo.destroy()
        self._dibujar_grafico()

    def _dibujar_matriz(self, x):
        interior = self.marco_matriz.interior
        for hijo in interior.winfo_children():
            hijo.destroy()
        m = len(x)
        tk.Label(interior, text="origen \\ destino", bg="white").grid(row=0, column=0, sticky="nsew")
        for j in range(m):
            tk.Label(interior, text=f"op {j + 1}", font=("Segoe UI", 9, "bold"), bg="#eef1f5", width=6).grid(
                row=0, column=j + 1, sticky="nsew", padx=1, pady=1)
        for i in range(m):
            tk.Label(interior, text=f"op {i + 1}", font=("Segoe UI", 9, "bold"), bg="#eef1f5").grid(
                row=i + 1, column=0, sticky="nsew", padx=1, pady=1)
            for j in range(m):
                valor = x[i][j]
                tk.Label(
                    interior, text=str(valor), width=6,
                    bg="#d6e4ff" if valor else "white",
                    font=("Segoe UI", 9, "bold" if valor else "normal"),
                    fg="#000" if valor else "#999",
                ).grid(row=i + 1, column=j + 1, sticky="nsew", padx=1, pady=1)

    def _dibujar_grafico(self):
        lienzo = self.grafico
        lienzo.delete("all")
        ev = self.ultima_evaluacion
        instancia = self.instancia
        if ev is None or instancia is None:
            lienzo.create_text(20, 20, anchor="nw", fill="#777",
                               text="Aquí se compara la distribución inicial con la final.")
            return
        ancho = max(lienzo.winfo_width(), 300)
        alto = max(lienzo.winfo_height(), 200)
        izq, der, arriba, abajo = 50, 20, 34, 46
        m = instancia.m
        mayor = max(max(instancia.poblacion), max(ev.poblacion_final), 1)
        marca = max(1, -(-mayor // 4))
        maximo = marca * 4
        paso = (ancho - izq - der) / m
        barra = max(min(paso * 0.38, 40), 2)
        base = alto - abajo
        escala = (alto - arriba - abajo) / maximo
        lienzo.create_line(izq, base, ancho - der, base, fill="#444")
        for k in range(5):
            valor = marca * k
            y = base - valor * escala
            lienzo.create_line(izq - 4, y, ancho - der, y, fill="#eee")
            lienzo.create_text(izq - 8, y, text=str(valor), anchor="e", fill="#555", font=("Segoe UI", 8))
        mostrar_etiquetas = paso >= 34
        for i in range(m):
            centro = izq + paso * (i + 0.5)
            for desplazamiento, valor, color in (
                (-barra / 2 - 1, instancia.poblacion[i], COLOR_INICIAL),
                (barra / 2 + 1, ev.poblacion_final[i], COLOR_FINAL),
            ):
                x0 = centro + desplazamiento - barra / 2
                lienzo.create_rectangle(x0, base - valor * escala, x0 + barra, base, fill=color, outline="")
                if mostrar_etiquetas and valor:
                    lienzo.create_text(x0 + barra / 2, base - valor * escala - 8, text=str(valor),
                                       font=("Segoe UI", 8), fill="#333")
            if mostrar_etiquetas or i % max(1, int(34 / paso)) == 0:
                lienzo.create_text(centro, base + 12, text=f"op {i + 1}", font=("Segoe UI", 8, "bold"))
                lienzo.create_text(centro, base + 26, text=f"v={formatear(instancia.valores[i], 3)}",
                                   font=("Segoe UI", 8), fill="#555")
        for k, (texto, color) in enumerate((("Inicial", COLOR_INICIAL), ("Final", COLOR_FINAL))):
            x0 = izq + k * 90
            lienzo.create_rectangle(x0, 10, x0 + 14, 24, fill=color, outline="")
            lienzo.create_text(x0 + 20, 17, text=texto, anchor="w", font=("Segoe UI", 9))
        lienzo.create_text(
            ancho - der, 17, anchor="e", font=("Segoe UI", 9), fill="#333",
            text=f"Mediana final = {formatear(ev.mediana)}   ·   Polarización "
                 f"{formatear(ev.polarizacion_inicial)} → {formatear(ev.polarizacion)}",
        )


def main():
    app = Aplicacion(sys.argv[1] if len(sys.argv) > 1 else None)
    app.mainloop()


if __name__ == "__main__":
    main()
