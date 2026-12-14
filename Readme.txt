MinPol — Minimizar la polarización de una población
Proyecto 2 de Análisis de Algoritmos II, Universidad del Valle

Contenido de la entrega

  Readme.txt                Este archivo.
  Informe.pdf               Informe: modelo formal, implementación, análisis de
                            Branch and Bound, pruebas, análisis y conclusiones.
                            Incluye el enlace al video.
  Proyecto.mzn              Modelo genérico en MiniZinc.
  DatosProyecto/            Instancias con que se probó el modelo (.mpl).
      EjemploEnunciado.mpl      Ejemplo de la sección 2.4 (óptimo 0.5).
      Ejemplo22_adaptado.mpl    Ejemplo de la sección 2.2 completado con v y ce.
      Uniforme_*, Polarizada_*, Desordenada_*   Batería de escalabilidad.
      Campus/                   Batería publicada en el Campus (MinPol1-30, Prueba31) en .mpl,
                                con referencias_campus.csv (valor publicado de cada una).
      referencias_highs.csv     Óptimo de referencia de cada instancia.
  MisInstancias/            Las 5 instancias propias para retar a otros grupos.
      MiInstanciaK_*.mpl        Entrada.
      MiInstanciaK_*.txt        Salida esperada: polarización óptima, costo,
                                movimientos y una matriz x óptima.
      referencias_highs.csv     Resumen de las salidas esperadas.
  ProyectoGUIFuentes/       Fuentes de la interfaz gráfica y herramientas:
      interfaz.py               Interfaz gráfica (Tkinter).
      convertir_mpl.py          Valida un .mpl y lo convierte a .dzn.
      ejecutor.py               Ejecuta MiniZinc y lee su salida JSON.
      verificacion.py           Verifica una solución con aritmética exacta.
      ejecutar_pruebas.py       Corre la batería de pruebas y genera tablas.
      generar_instancias.py     Genera las instancias (semillas fijas).
      dzn_a_mpl.py              Convierte los .dzn del Campus al formato .mpl.
      referencia_milp.py        Solver de referencia independiente (opcional).

Requisitos

  - Python 3.9 o posterior con Tkinter (incluido en el instalador oficial de
    Python para Windows y macOS; en Linux: paquete python3-tk).
  - MiniZinc 2.6 o posterior con el solver Gecode (incluido en el paquete
    "MiniZinc IDE bundle"). La interfaz busca el ejecutable en el PATH y en
    las carpetas de instalación habituales; si no lo encuentra, el botón
    "Ubicar MiniZinc…" permite indicarlo. También se puede definir la
    variable de entorno MINIZINC con la ruta del ejecutable.
  - Solo para referencia_milp.py: scipy y numpy (pip install scipy).

Ejecutar la interfaz gráfica (desde la carpeta del proyecto)

  python ProyectoGUIFuentes/interfaz.py
  python ProyectoGUIFuentes/interfaz.py DatosProyecto/EjemploEnunciado.mpl

  En Windows se puede usar py en lugar de python.

  1. Cargue un archivo con "Abrir .mpl…" o configure los datos en las
     tablas (cambie m y pulse "Redimensionar tablas").
  2. Elija el solver (Gecode por defecto; COIN-BC o HiGHS son solvers MIP)
     y el límite de tiempo en segundos (0 = sin límite).
  3. Pulse "Ejecutar modelo". La interfaz escribe DatosProyecto.dzn en la
     carpeta del proyecto, ejecuta Proyecto.mzn y muestra:
       - el estado (óptimo probado o solución sin probar optimalidad),
       - la polarización inicial y final, y la mediana final,
       - el costo usado frente a ct y los movimientos frente a maxM,
       - la verificación independiente de cada restricción (✔ / ✘),
       - la lista de esfuerzos, la matriz x y la gráfica de distribución.
     La pestaña "Detalle de MiniZinc" muestra el comando, las estadísticas
     del solver y el contenido de DatosProyecto.dzn.

Ejecutar el modelo por línea de comandos

  python ProyectoGUIFuentes/convertir_mpl.py DatosProyecto/EjemploEnunciado.mpl
  minizinc --solver gecode Proyecto.mzn DatosProyecto.dzn

  Para la instancia de ejemplo se obtiene polarización 0.5, costo 19.2 de 20
  y 14 movimientos de 18 (OPTIMAL_SOLUTION). Puede haber matrices óptimas
  distintas con la misma polarización.

  La salida es un objeto JSON: costo_escalado / escala_costos es el costo
  real y polarizacion_escalada / escala_opiniones es la polarización real.

Ejecutar la batería de pruebas

  python ProyectoGUIFuentes/ejecutar_pruebas.py DatosProyecto MisInstancias --solvers gecode cbc --limite 120 --referencias DatosProyecto/referencias_highs.csv MisInstancias/referencias_highs.csv
  python Informe/graficas.py        (requiere matplotlib)

  Escribe Resultados/resultados.csv, .md y .tex con el estado, la
  polarización, el costo, los movimientos, el tiempo, los nodos, si la
  solución pasó la verificación y si coincide con la salida esperada.
  Si un solver no respeta el límite de tiempo, el script lo detiene 15 s
  después del límite y conserva la mejor solución encontrada.

  Los resultados del informe se obtuvieron con un límite de 120 s, una
  carpeta por solver (--salida Resultados/gecode, ...) unidas con:

  python ProyectoGUIFuentes/ejecutar_pruebas.py Resultados/gecode Resultados/cp-sat Resultados/cbc Resultados/highs --unir --salida Resultados --referencias DatosProyecto/referencias_highs.csv MisInstancias/referencias_highs.csv

Decisiones del modelo (detalle en el informe)

  - x[i,j] cuenta cambios efectivos de i a j; x[i,i] = 0 y cada persona se
    mueve a lo sumo una vez.
  - Costo unitario: c[i,j]*(1 + p[i]/n), más ce[j] si p[j] era 0 al inicio.
    El conversor usa fracciones exactas y escala costos y valores de opinión
    a enteros, así que no hay errores de redondeo.
  - La polarización se calcula ordenando las opiniones por valor: cada corte
    k entre dos valores consecutivos aporta separacion[k] * min(A, n-A),
    donde A es el número de personas a su izquierda. Es igual a la suma de
    distancias a la mediana (n par o impar, valores repetidos o
    desordenados). El mínimo se linealiza con una binaria por corte, así que
    el modelo es un programa lineal entero.
  - Los movimientos se cuentan con los índices originales del archivo, |i-j|.
