int: n;
int: m;
set of int: Opiniones = 1..m;
set of int: Cortes = 1..(m - 1);

array[Opiniones] of int: p;
array[Opiniones] of int: v_escalado;
int: escala_opiniones;
array[Opiniones, Opiniones] of int: costo_unitario_escalado;
int: presupuesto_escalado;
int: escala_costos;
int: max_movimientos;

% Se ordena por valor para medir polarización. Los movimientos usan los
% índices originales del archivo, aun si los valores llegan desordenados.
array[Opiniones] of int: orden = sort_by([i | i in Opiniones], v_escalado);
array[Cortes] of int: separacion =
    [v_escalado[orden[k + 1]] - v_escalado[orden[k]] | k in Cortes];

array[Opiniones, Opiniones] of var 0..n: x;
array[Opiniones] of var 0..n: poblacion_final;

constraint forall(i in Opiniones)(
    x[i, i] = 0 /\ sum(j in Opiniones)(x[i, j]) <= p[i]
);
constraint forall(i in Opiniones)(
    poblacion_final[i] = p[i] - sum(j in Opiniones)(x[i, j])
                              + sum(j in Opiniones)(x[j, i])
);

var 0..presupuesto_escalado: costo_total =
    sum(i, j in Opiniones)(costo_unitario_escalado[i, j] * x[i, j]);
var 0..max_movimientos: movimientos =
    sum(i, j in Opiniones)(abs(i - j) * x[i, j]);

% En cada corte, la distancia a la mediana atraviesa esa separación para
% tantas personas como haya en el lado menor. Esto también vale con n par.
array[0..m] of var 0..n: acumulado;
array[Cortes] of var 0..(n div 2): lado_menor;
array[Cortes] of var 0..1: elegir_izquierda;

constraint acumulado[0] = 0 /\ acumulado[m] = n;
constraint forall(k in Opiniones)(
    acumulado[k] = acumulado[k - 1] + poblacion_final[orden[k]]
);
constraint forall(k in Cortes)(
    lado_menor[k] <= acumulado[k] /\
    lado_menor[k] <= n - acumulado[k] /\
    lado_menor[k] >= acumulado[k] - n * (1 - elegir_izquierda[k]) /\
    lado_menor[k] >= n - acumulado[k] - n * elegir_izquierda[k]
);

var int: polarizacion_escalada = sum(k in Cortes)(separacion[k] * lado_menor[k]);
solve minimize polarizacion_escalada;

% Cada solución es un objeto JSON para integrarla con la interfaz.
output [
    "{\"x\": [", join(", ", [show([x[i, j] | j in Opiniones]) | i in Opiniones]),
    "], \"poblacion_final\": ", show(poblacion_final),
    ", \"movimientos\": ", show(movimientos),
    ", \"max_movimientos\": ", show(max_movimientos),
    ", \"costo_escalado\": ", show(costo_total),
    ", \"presupuesto_escalado\": ", show(presupuesto_escalado),
    ", \"escala_costos\": ", show(escala_costos),
    ", \"polarizacion_escalada\": ", show(polarizacion_escalada),
    ", \"escala_opiniones\": ", show(escala_opiniones), "}\n"
];
