# Guion del video de sustentación (12–15 min)

Estructura pedida: cuatro bloques de unos 3 minutos, cada uno a cargo de un integrante.
Si el grupo tiene menos de cuatro integrantes, repartan los bloques, pero **todos deben hablar**.
Tengan abiertos `Proyecto.mzn`, `Informe.pdf` y la interfaz (`python ProyectoGUIFuentes/interfaz.py`).

## Bloque 1 — Parámetros y variables (integrante 1, ~3 min)
- Presentar el problema en una frase: mover personas entre opiniones, con presupuesto `ct` y límite `maxM`, para minimizar la suma de distancias a la mediana.
- **Parámetros** (Informe §3.1, `Proyecto.mzn`, sección «Parámetros»): `n, m, p, v, c, ce, ct, maxM`.
- Parámetros derivados:
  - costo unitario `ĉ[i,j] = c[i,j](1+p_i/n) + ce_j·[p_j=0]`;
  - el conversor lo calcula con fracciones exactas y lo escala a enteros (`escala_costos`): no hay errores de redondeo;
  - `orden` (`sort_by`) y `separacion`.
- **Variables:**
  - `x[i,j]` es la decisión;
  - `poblacion_final`, `acumulado`, `lado_menor` y `elegir_izquierda` son auxiliares que dependen de `x`.
- Mostrar `DatosProyecto.dzn` generado para el ejemplo del enunciado.

## Bloque 2 — Restricciones y función objetivo (integrante 2, ~3 min)
- **R1–R5** en `Proyecto.mzn`:
  - R1: `x[i,i]=0`;
  - R2: salidas ≤ `p[i]`;
  - R3: conservación;
  - R4: costo ≤ `ct`;
  - R5: movimientos ≤ `maxM`.
- **Función objetivo:** explicar en el tablero la idea de los cortes. Cada persona cruza los cortes que hay entre su valor y la mediana, así que `Pol = Σ separacion[k]·min(A_k, n−A_k)`. Mencionar que vale con `n` par y con valores repetidos o desordenados (Proposición 1).
- **R6–R7:** el mínimo se linealiza con la binaria `elegir_izquierda` y `n` como «M grande».
- Clasificación: todo es lineal, `x` es entera y `b` binaria, así que es un **programa lineal entero**. Si `q`, `A` y `ℓ` se declaran continuas, es **entero mixto**.

## Bloque 3 — Pruebas y análisis (integrante 3, ~3 min)
- Batería de instancias:
  - ejemplos del enunciado;
  - Uniforme, Polarizada y Desordenada, hasta n = 5000 y m = 40;
  - las 5 propias.
- Validación de la formulación:
  - 150 instancias pequeñas comparadas con enumeración exhaustiva;
  - comparación con un solver independiente (HiGHS);
  - verificación de cada solución en la interfaz.
- Mostrar la tabla de MiniZinc (Informe §6.3) y la gráfica de tiempos, comparando Gecode con COIN-BC: dónde Gecode deja de probar la optimalidad.
- Mostrar la gráfica de reducción de la polarización:
  - las polarizadas bajan alrededor del 30 %, las uniformes entre el 15 y el 20 %;
  - el presupuesto casi siempre se agota;
  - en MiInstancia5 la restricción activa es `maxM`.
- Branch and Bound:
  - recorrer el árbol de 7 nodos (cota de la raíz = 0, ramas sobre `b_k`, podas);
  - mencionar el árbol de 23 nodos y la captura de Gist.

## Bloque 4 — Dos pruebas en la interfaz y conclusiones (integrante 4, ~3 min)
- **Prueba 1: ejemplo del enunciado.**
  - Abrir `EjemploEnunciado.mpl`, elegir Gecode y pulsar «Ejecutar modelo».
  - Mostrar: óptimo probado, polarización 4 → 0.5, costo 19.2/20, 14/18 movimientos, todas las restricciones en ✔, pestaña «Esfuerzos realizados» y gráfica.
  - Mostrar que se creó `DatosProyecto.dzn` (pestaña «Detalle de MiniZinc»).
- **Prueba 2: configuración distinta, editada en vivo.**
  - Partir del mismo ejemplo y subir `ct` de 20 a 24.
  - Ejecutar: ahora se logra consenso (polarización 0, costo 24 = ct).
  - Destacar que el costo es exactamente igual a `ct`: gracias a la aritmética exacta la solución no se descarta por redondeo.
  - Opcional: volver a `ct = 20` y bajar `maxM` a 10. La polarización óptima sube a 1.5 (costo 15.6, 10/10 movimientos): ahora la restricción activa es la de movimientos. También se puede cargar `MisInstancias/MiInstancia2_bipolar.mpl` con COIN-BC.
- **Conclusiones** (Informe §8):
  - el modelo es exacto y lineal;
  - la dificultad está en ubicar la mediana;
  - el tamaño del modelo depende de `m` y no de `n`;
  - la interfaz verifica las restricciones de forma independiente.

