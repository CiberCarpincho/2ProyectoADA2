MinPol — base del Proyecto 2 de Análisis de Algoritmos II

Archivos de esta base

  Proyecto.mzn                         Modelo genérico de optimización.
  ProyectoGUIFuentes/convertir_mpl.py   Valida la entrada y genera un archivo .dzn.
  DatosProyecto/EjemploEnunciado.mpl     Ejemplo de 20 personas de la sección 2.4.

Ejecución desde la carpeta del proyecto

  Requisitos: Python 3.9 o posterior y MiniZinc con Gecode disponibles en PATH.
  En Windows se puede usar py en lugar de python si se instaló ese lanzador.

  python ProyectoGUIFuentes/convertir_mpl.py DatosProyecto/EjemploEnunciado.mpl
  minizinc --solver gecode --json-stream Proyecto.mzn DatosProyecto.dzn

  El conversor escribe DatosProyecto.dzn por defecto. Con -o se puede indicar
  otra ruta para conservar varias instancias. MiniZinc muestra el estado
  OPTIMAL_SOLUTION cuando ha probado que la solución es óptima.

  Para el ejemplo se obtiene polarización 0.5, costo 19.2 sobre 20 y
  14 movimientos sobre 18. Puede haber matrices óptimas distintas.

Decisiones del modelo

  x[i,j] cuenta cambios efectivamente realizados. Las personas que permanecen
  en su opinión se deducen de la población inicial menos las salidas, y
  x[i,i] es cero. No se vuelven a mover las personas que llegan de otra opinión.

  El costo unitario es c[i,j]*(1 + p[i]/n) y, si p[j] era cero, se suma
  el recargo ce[j] por persona. El conversor usa fracciones exactas y guarda
  costos y valores de opinión con dos escalas enteras independientes. En
  instancias de mucha precisión, los límites enteros dependen del solver.

  Ordenando las opiniones por su valor, cada corte k separa dos valores
  consecutivos por una distancia delta. Si A personas quedan a la izquierda
  del corte, su aporte a la polarización es delta*min(A, n-A). Se suman
  todos los cortes. Esto equivale a sumar las distancias a la mediana,
  incluso con una población par o con valores de opinión repetidos.
  El modelo expresa el mínimo de cada corte con una variable binaria y
  restricciones lineales. Para contar movimientos se usan los índices del
  archivo original, según |i-j|.

Integración con la interfaz gráfica

  convertir_mpl.leer_mpl(texto) devuelve la instancia validada o lanza
  ValueError. convertir_mpl.generar_dzn(instancia) devuelve el texto que se
  debe escribir en DatosProyecto.dzn.

  Con --json-stream, MiniZinc emite un objeto JSON por línea. En un evento
  de tipo solution, output.default contiene el JSON de la solución. Ese
  objeto contiene x, población final, movimientos y su límite. Dividir
  costo_escalado y presupuesto_escalado por escala_costos, y dividir
  polarizacion_escalada por escala_opiniones. Revisar el evento de estado
  para distinguir un óptimo probado de una solución obtenida con límite
  de tiempo.

Pendientes para completar el proyecto

  [ ] Interfaz gráfica en ProyectoGUIFuentes. Permitir cargar un .mpl o
      configurar los datos. El botón de ejecución debe generar
      DatosProyecto.dzn, ejecutar Proyecto.mzn y mostrar la matriz de
      cambios, la distribución final, la polarización y el cumplimiento
      de los límites de presupuesto y movimientos.

  [ ] Pruebas oficiales. Conseguir del Campus los 30 archivos MinPol*.mpl,
      ejecutarlos y comparar sus resultados con los valores de referencia.
      Guardar en DatosProyecto los datos usados para las pruebas.

  [ ] Instancias propias. Crear las 5 entradas en MisInstancias e incluir
      para cada una su óptimo o el valor de la mejor solución encontrada.

  [ ] Informe.pdf. Formalizar parámetros, variables, restricciones y
      función objetivo. Mostrar tres soluciones factibles del ejemplo
      de la sección 2.4 y justificar el óptimo. Explicar Branch and Bound
      con un caso pequeño paso a paso y con un árbol de una instancia mayor
      en el visualizador de MiniZinc. Incluir la tabla de pruebas, analizar
      eficiencia, optimalidad y limitaciones, y añadir conclusiones.

  [ ] Video y sustentación. Grabar un video de hasta 15 minutos con ambos
      integrantes, explicar el modelo y las decisiones de implementación,
      y mostrar dos configuraciones desde la interfaz. Añadir el enlace
      al informe y preparar la sustentación.

  [ ] Empaquetado final. Actualizar este Readme.txt con los pasos para
      ejecutar la interfaz y preparar el ZIP de entrega con los códigos
      de los integrantes y la estructura que pide el enunciado.
