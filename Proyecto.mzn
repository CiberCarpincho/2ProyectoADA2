% =====================================================================
%  MinPol: minimizar la polarización de una población
%  Análisis de Algoritmos II — Proyecto 2
%
%  Los datos (DatosProyecto.dzn) los produce ProyectoGUIFuentes/convertir_mpl.py
%  a partir de un archivo .mpl. Los números reales de la entrada se pasan
%  como enteros exactos multiplicados por una escala común:
%    valor real de opinión  = v_escalado[i] / escala_opiniones
%    costo real             = costo_unitario_escalado[i,j] / escala_costos
% =====================================================================

% ----------------------------- Parámetros ----------------------------
int: n;                                   % número de personas
int: m;                                   % número de opiniones
set of int: Opiniones = 1..m;
set of int: Cortes = 1..(m - 1);          % separaciones entre opiniones consecutivas (por valor)

array[Opiniones] of int: p;               % p[i]: personas con opinión inicial i
array[Opiniones] of int: v_escalado;      % v[i] * escala_opiniones
int: escala_opiniones;

% Costo de mover UNA persona de i a j, ya con el factor y el recargo:
%   c[i,j] * (1 + p[i]/n)  +  ce[j]  si p[j] = 0   (y 0 si i = j)
array[Opiniones, Opiniones] of int: costo_unitario_escalado;
int: presupuesto_escalado;                % ct * escala_costos
int: escala_costos;
int: max_movimientos;                     % maxM

constraint assert(sum(p) = n /\ forall(i in Opiniones)(p[i] >= 0),
                  "La población inicial debe ser no negativa y sumar n");
constraint assert(forall(i in Opiniones)(costo_unitario_escalado[i, i] = 0),
                  "Mover a la misma opinión debe costar 0");

% Parámetros derivados. Para medir la polarización se recorren las
% opiniones ordenadas por valor: orden[k] es la k-ésima opinión de menor
% valor y separacion[k] la distancia entre los valores k y k+1 del orden.
% Los movimientos sí usan los índices originales del archivo (|i - j|).
array[Opiniones] of int: orden = sort_by([i | i in Opiniones], v_escalado);
array[Cortes] of int: separacion =
    [v_escalado[orden[k + 1]] - v_escalado[orden[k]] | k in Cortes];

% --------------------------- Variables de decisión -------------------
% x[i,j]: número de personas que pasan de la opinión i a la opinión j.
array[Opiniones, Opiniones] of var 0..n: x;

% Variables auxiliares (quedan determinadas por x):
array[Opiniones] of var 0..n: poblacion_final;   % personas en cada opinión al final
array[0..m] of var 0..n: acumulado;              % personas en las k opiniones de menor valor
array[Cortes] of var 0..(n div 2): lado_menor;   % min(acumulado[k], n - acumulado[k])
array[Cortes] of var 0..1: elegir_izquierda;     % 1 si el lado izquierdo del corte k es el menor

% ------------------------------ Restricciones ------------------------
% R1. Nadie "se mueve" a su misma opinión.
constraint forall(i in Opiniones)(x[i, i] = 0);

% R2. De cada opinión no salen más personas de las que había al inicio.
constraint forall(i in Opiniones)(sum(j in Opiniones)(x[i, j]) <= p[i]);

% R3. Conservación: cada persona termina con exactamente una opinión.
constraint forall(i in Opiniones)(
    poblacion_final[i] = p[i] - sum(j in Opiniones)(x[i, j])
                              + sum(j in Opiniones)(x[j, i])
);

% R4. El costo total no supera el costo máximo permitido ct.
var int: costo_total =
    sum(i, j in Opiniones)(costo_unitario_escalado[i, j] * x[i, j]);
constraint costo_total <= presupuesto_escalado;

% R5. Mover una persona de i a j cuenta |j - i| movimientos; total <= maxM.
var int: movimientos = sum(i, j in Opiniones)(abs(i - j) * x[i, j]);
constraint movimientos <= max_movimientos;

% R6. Personas acumuladas a la izquierda de cada corte (orden por valor).
constraint acumulado[0] = 0 /\ acumulado[m] = n;
constraint forall(k in Opiniones)(
    acumulado[k] = acumulado[k - 1] + poblacion_final[orden[k]]
);

% R7. lado_menor[k] = min(acumulado[k], n - acumulado[k]), linealizado con
% la binaria elegir_izquierda[k] y la constante n como "M grande".
constraint forall(k in Cortes)(
    lado_menor[k] <= acumulado[k] /\
    lado_menor[k] <= n - acumulado[k] /\
    lado_menor[k] >= acumulado[k] - n * (1 - elegir_izquierda[k]) /\
    lado_menor[k] >= n - acumulado[k] - n * elegir_izquierda[k]
);

% ---------------------------- Función objetivo -----------------------
% Pol = sum_i poblacion_final[i] * |v[i] - mediana|. La distancia de cada
% persona a la mediana atraviesa el corte k (de longitud separacion[k])
% exactamente para las personas del lado menor de ese corte, así que
%   Pol = sum_k separacion[k] * min(acumulado[k], n - acumulado[k]).
% Vale con n par o impar y con valores de opinión repetidos.
var int: polarizacion_escalada = sum(k in Cortes)(separacion[k] * lado_menor[k]);

solve minimize polarizacion_escalada;

% -------------------------------- Salida -----------------------------
% Cada solución es un objeto JSON que lee la interfaz gráfica.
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
