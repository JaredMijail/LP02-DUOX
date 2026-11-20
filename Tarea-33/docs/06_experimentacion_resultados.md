---
title: "Documentación de la experimentación y análisis de resultados"
subtitle: "Cuatro escenarios de prueba — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---

# 1. Metodología

## 1.1. Objetivo

Comprobar que la librería DUOXDS:

1. produce resultados correctos en vectores y matrices;
2. mantiene la complejidad esperada de los algoritmos;
3. detecta errores de uso sin corromper memoria;
4. permite medir el costo de la seguridad.

## 1.2. Entorno

| Componente | Versión / detalle |
| --- | --- |
| Máquina anfitriona | Linux x86_64 |
| Emulador | `src/lp02_duox/emuladorDuos.py` (Python 3.14) |
| Ensamblador | `src/lp02_duox/ensamblador.py` |
| Preprocesador | FLEX 2.6.4 + GCC |
| RAM emulada | 64 KB |
| Palabra | 64 bits |
| Reloj | `time.perf_counter()` de Python |

Cada caso se ejecuta en una **máquina limpia**: se crea una RAM nueva, se carga
el mini-SO, se carga el programa en `0x1000` y se corre hasta `HALT`. El número
de instrucciones es determinista; el tiempo de pared depende del anfitrión y se
reporta solo como referencia.

## 1.3. Métricas

* **Instrucciones ejecutadas:** contador del emulador. Mide el trabajo real.
* **Tiempo de pared:** segundos del emulador. Mide la velocidad de la
  implementación en Python.
* **Bytes:** tamaño del programa y sus datos.
* **Comparaciones:** contador interno de la mezcla.
* **Corrección:** comparación contra un modelo de referencia independiente en
  Python (`scripts/referencia.py`).

## 1.4. Reproducción

```bash
cd Tarea-33
make experimentos
```

El comando deja:

* `pruebas/resultados/<caso>.txt`: salida completa y metadatos;
* `pruebas/resultados/resumen.csv`: tabla de métricas;
* `pruebas/resultados/verificacion.txt`: detalle de cada comprobación.

Los 14 casos terminaron con `verificación = OK`. La tabla siguiente resume los
resultados. Los tiempos se redondean a tres decimales y pueden variar entre
ejecuciones; el número de instrucciones es determinista.

| Caso | Instrucciones | Tiempo (s) | Bytes |
| --- | ---: | ---: | ---: |
| Mezclas N=8 | 33 450 | 0.059 | 23 112 |
| Mezclas N=16 | 79 058 | 0.138 | 23 112 |
| Mezclas N=32 | 185 575 | 0.325 | 23 112 |
| Mezclas N=32 (rápido) | 168 878 | 0.294 | 22 556 |
| Matrices 3×3 | 52 765 | 0.088 | 24 526 |
| Matrices 4×4 | 97 449 | 0.164 | 24 526 |
| Matrices 6×6 | 248 665 | 0.426 | 24 526 |
| Matrices 2×3 · 3×4 | 46 537 | 0.079 | 24 526 |
| Determinante 3×3 | 23 985 | 0.042 | 27 627 |
| Determinante 4×4 | 38 190 | 0.066 | 27 683 |
| Determinante 5×5 | 65 718 | 0.114 | 27 755 |
| Determinante pivote | 23 880 | 0.041 | 27 627 |
| Determinante singular | 28 064 | 0.049 | 27 627 |
| Errores de rango | 7 164 | 0.012 | 24 366 |

Las aplicaciones y los `-D` de cada caso se indican en las secciones 2 a 5 y en
`pruebas/resultados/resumen.csv`.

# 2. Escenario 1: ordenamiento por mezclas

## 2.1. Datos de entrada

Los datos se generan con el LCG

```
semilla <- semilla * 1103515245 + 12345   (mod 2^64)
semilla <- semilla mod 2^31
x       <- semilla mod 1000
```

con semilla inicial 12 345. Para `N = 8` la entrada es

```
[606, 775, 924, 573, 178, 459, 192, 793]
```

y la salida

```
[178, 192, 459, 573, 606, 775, 793, 924]
```

## 2.2. Resultados

| N | Comparaciones | Instrucciones | Tiempo (s) | Instrucciones / elemento |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 17 | 33 450 | 0.059 | 4 181.3 |
| 16 | 46 | 79 058 | 0.138 | 4 941.1 |
| 32 | 122 | 185 575 | 0.325 | 5 799.2 |

En los tres casos la entrada se generó con el LCG y la salida coincide con la
lista ordenada del modelo de referencia.

Salida de `N = 32`:

```
ENTRADA: [606, 775, 924, 573, 178, 459, 192, 793, 310, 167, 244, 197, 82, 571, 928, 585, ...]
SALIDA:  [0, 75, 75, 82, 167, 178, 192, 197, 244, 304, 310, 354, 459, 527, 562, 571, ...]
COMPARACIONES=122
ORDENADO=SI
ESTADO=0
```

## 2.3. Análisis

**Corrección.** La verificación recorre el vector ordenado y comprueba
`A[i-1] ≤ A[i]` para todo `i`. El programa imprime `ORDENADO=SI` y el modelo de
referencia reproduce exactamente la misma lista y el mismo número de
comparaciones. Los 3 casos son correctos.

**Complejidad.** El número de comparaciones crece así:

| N | N log₂ N | Comparaciones | Comparaciones / (N log₂ N) |
| ---: | ---: | ---: | ---: |
| 8 | 24 | 17 | 0.71 |
| 16 | 64 | 46 | 0.72 |
| 32 | 160 | 122 | 0.76 |

La proporción es estable, como corresponde a `O(n log n)`; el valor absoluto es
menor que `n log₂ n` porque la mezcla se detiene cuando una mitad se agota y no
necesita comparar los elementos restantes. El máximo teórico de comparaciones
para `n = 32` es 160 y se observaron 122.

**Instrucciones.** Al duplicar `N`, las instrucciones se multiplican por 2.36
(8→16) y por 2.35 (16→32). Para una función `n log n`, el cociente teórico
`(2n log 2n)/(n log n)` tiende a 2 y se acerca a 2.2–2.4 en tamaños pequeños por
el costo fijo de los ciclos externos. Las instrucciones por elemento suben de
4 181 a 5 799 porque cada pasada adicional de mezcla recorre el vector completo;
ese es exactamente el término `log n`.

**Tiempo.** El tiempo sigue la misma tendencia (0.059 → 0.138 → 0.325 s).
No se usa como medida principal porque depende del intérprete de Python; sirve
para confirmar que no hay un crecimiento explosivo.

## 2.4. Comparación seguro vs. rápido

| Modo | Instrucciones | Tiempo (s) | Bytes |
| --- | ---: | ---: | ---: |
| Seguro (por defecto) | 185 575 | 0.325 | 23 112 |
| Rápido (`DS_SIN_COMPROBACION`) | 168 878 | 0.294 | 22 556 |
| Diferencia | 16 697 (9.0 %) | — | 556 (2.4 %) |

Las comprobaciones de handle, longitud y capacidad cuestan cerca del 9 % de las
instrucciones en este algoritmo, que hace muchas llamadas cortas a `VEC_GET` y
`VEC_SET`. El modo rápido produce la misma salida porque el programa es
correcto; no se recomienda para programas que pueden equivocarse.

# 3. Escenario 2: producto de matrices

## 3.1. Datos y resultados

La aplicación genera

```
A[i][j] = (3i + 5j + 20) mod 10
B[i][j] = (7i + 3j + 19) mod 10
x[j]    = j + 1
```

y calcula `C = A·B`, `r = A·x` y la suma de filas de `A`. Para `3×3`:

```
A=[[0, 5, 0]; [3, 8, 3]; [6, 1, 6]]
B=[[9, 2, 5]; [6, 9, 2]; [3, 6, 9]]
C=A*B=[[30, 45, 10]; [84, 96, 58]; [78, 57, 86]]
x=[1, 2, 3]
r=A*x=[10, 28, 26]
filas(A)=[5, 14, 13]
ESTADO=0
```

Para `2×3` por `3×4` (no cuadradas):

```
A=[[0, 5, 0]; [3, 8, 3]]
B=[[9, 2, 5, 8]; [6, 9, 2, 5]; [3, 6, 9, 2]]
C=A*B=[[30, 45, 10, 25]; [84, 96, 58, 70]]
x=[1, 2, 3]
r=A*x=[10, 28]
filas(A)=[5, 14]
```

| Caso | Dimensiones | Instrucciones | Tiempo (s) | Bytes | Verificación |
| --- | --- | ---: | ---: | ---: | --- |
| 3×3 | 3×3 · 3×3 | 52 765 | 0.088 | 24 526 | OK |
| 4×4 | 4×4 · 4×4 | 97 449 | 0.164 | 24 526 | OK |
| 6×6 | 6×6 · 6×6 | 248 665 | 0.426 | 24 526 | OK |
| 2×3×4 | 2×3 · 3×4 | 46 537 | 0.079 | 24 526 | OK |

## 3.2. Análisis

**Corrección.** El modelo de referencia calcula las tres matrices y los dos
vectores con la misma fórmula y compara las líneas completas. En los cuatro
casos la salida coincide carácter por carácter. El caso no cuadrado demuestra
que la biblioteca no asume matrices cuadradas y que valida `A.columnas =
B.filas` y las dimensiones de `C`.

**Complejidad.** El producto tiene `m·k·n` multiplicaciones. Para matrices
cuadradas:

| n | Operaciones m·k·n | Instrucciones | Instrucciones / n³ |
| ---: | ---: | ---: | ---: |
| 3 | 27 | 52 765 | 1 954 |
| 4 | 64 | 97 449 | 1 523 |
| 6 | 216 | 248 665 | 1 151 |

El costo por operación disminuye al crecer `n` porque los ciclos externos y la
inicialización se reparten entre más trabajo. La tendencia es consistente con
`O(n³)`: al pasar de 3 a 6, el número de operaciones se multiplica por 8 y las
instrucciones por 4.71; el factor menor se explica porque el costo fijo (crear
matrices, imprimir, generar datos) pesa más en `3×3`.

**Costo de la seguridad.** Cada elemento de `C` hace `k` pares de `MAT_GET` y
una `MAT_SET`, cada uno con validación de handle, fila y columna. Es el precio
de una interfaz segura y genérica. Una versión optimizada podría acceder
directamente a la base y ahorrar las llamadas, a cambio de duplicar la lógica.

# 4. Escenario 3: determinante por Bareiss

## 4.1. Casos

| Caso | Matriz | Determinante esperado | Observación |
| --- | --- | ---: | --- |
| `CASO3` | `[[2,1,3],[1,4,2],[3,2,5]]` | 3 | Requiere intercambiar filas (pivote 3 en la fila 3). |
| `CASO4` | `[[4,1,2,3],[1,5,3,2],[2,3,6,1],[3,2,1,7]]` | 284 | Sin intercambios. |
| `CASO5` | matriz 5×5 diagonal dominante | 24 518 | Sin intercambios. |
| `PIVOTE` | `[[0,2,1],[1,3,2],[2,1,4]]` | −5 | `A[0][0] = 0`: el pivoteo es obligatorio. |
| `SINGULAR` | `[[1,2,3],[2,4,6],[1,1,1]]` | 0 | Fila 2 = 2 × fila 1. |

El determinante esperado se calculó con la definición por permutaciones en
Python, no con el mismo algoritmo de la aplicación. Para `n = 5` son 120
permutaciones, perfectamente verificables.

## 4.2. Resultados

| Caso | N | Instrucciones | Tiempo (s) | DET | Singular |
| --- | ---: | ---: | ---: | ---: | --- |
| `CASO3` | 3 | 23 985 | 0.042 | 3 | NO |
| `CASO4` | 4 | 38 190 | 0.066 | 284 | NO |
| `CASO5` | 5 | 65 718 | 0.114 | 24 518 | NO |
| `PIVOTE` | 3 | 23 880 | 0.041 | −5 | NO |
| `SINGULAR` | 3 | 28 064 | 0.049 | 0 | SI |

Los cinco casos verificaron correctamente; los bytes de cada programa aparecen en
la tabla resumen de la sección 1.4.

Salida de `PIVOTE`:

```
N=3
MATRIZ=[[0, 2, 1]; [1, 3, 2]; [2, 1, 4]]
DET=-5
PERMUTACION=[2, 1, 0]
SINGULAR=NO
ESTADO=0
```

Salida de `SINGULAR`:

```
N=3
MATRIZ=[[1, 2, 3]; [2, 4, 6]; [1, 1, 1]]
DET=0
PERMUTACION=[1, 2, 0]
SINGULAR=SI
ESTADO=0
```

## 4.3. Análisis

**Corrección exacta.** Los cinco determinantes coinciden con la definición por
permutaciones. El caso `PIVOTE` demuestra que el algoritmo no divide por cero
cuando `A[0][0] = 0`: busca la fila 3, intercambia y continúa. La permutación
`[2,1,0]` tiene una inversión (2 > 1, 2 > 0) y por eso el signo es negativo.

**Signo.** El vector de permutación no es un adorno: se inicializa en `[0..n-1]`,
se intercambia junto con las filas y al final se cuentan las inversiones. En
`CASO3` la permutación es `[2,1,0]`, con 3 inversiones (impar), y el determinante
de la matriz triangular es −3; el signo lo convierte en +3. En `PIVOTE` la
permutación también es `[2,1,0]` y el valor triangular es +5; el signo lo
convierte en −5.

**Aritmética con signo.** Bareiss genera valores negativos intermedios. La
memoria de DUOS no distingue signo, así que la aplicación usa `DS_SMUL` y
`DS_SDIV`. Sin esas macros, la división de `-9 / 3` se interpretaría como
`(2^64−9) / 3` y produciría un valor enorme; ese fue un error detectado durante
el desarrollo y corregido con la capa de signo. La prueba `CASO3` es justamente
la que lo expone.

**Complejidad.** El algoritmo hace `O(n³)` operaciones. Las instrucciones por
`n³` son 888 (n=3), 597 (n=4) y 526 (n=5): el costo fijo (carga, impresión,
pivoteo) se diluye al crecer `n`. El crecimiento de 3 a 5 es 2.74×, menor que el
factor 5³/3³ = 4.63, porque en tamaños pequeños dominan los ciclos de
inicialización y la impresión.

**Caso singular.** La matriz tiene una fila dependiente. El algoritmo detecta
un pivote nulo en algún paso o termina con diagonal 0; en ambos casos el
resultado es 0 y la aplicación lo reporta como `SINGULAR=SI`. El número de
instrucciones es mayor que en `CASO3` porque el pivoteo recorre más filas antes
de encontrar el cero.

# 5. Escenario 4: comprobaciones y errores

## 5.1. Casos provocados

| Etiqueta | Operación | Error esperado | Código |
| --- | --- | --- | ---: |
| `E1_INDICE` | `VEC_GET` con índice 9 en vector de longitud 4 | `DS_E_INDICE` | 2 |
| `E2_SET` | `VEC_SET` con índice 9 | `DS_E_INDICE` | 2 |
| `E3_VALIDO` | `VEC_GET` con índice 0 | `DS_OK` | 0 |
| `E4_HANDLE` | `VEC_GET` con handle 9 | `DS_E_HANDLE` | 1 |
| `E5_CAPACIDAD` | `VEC_PUSH` en vector de 32/32 | `DS_E_CAPACIDAD` | 3 |
| `E6_FILA` | `MAT_GET` con fila 3 en matriz 3×3 | `DS_E_RANGO` | 6 |
| `E7_VALIDO` | `MAT_GET` con (0,0) | `DS_OK` | 0 |
| `E8_DIMENSION` | `MAT_MUL` 3×3 por 2×2 | `DS_E_DIMENSION` | 4 |

Salida:

```
E1_INDICE=2
E2_SET=2
E3_VALIDO=0
E4_HANDLE=1
E5_CAPACIDAD=3
E6_FILA=6
E7_VALIDO=0
E8_DIMENSION=4
```

## 5.2. Análisis

* La biblioteca **no escribe** fuera de rango: la comprobación ocurre antes del
  cálculo de la dirección efectiva.
* Después de un error, una operación válida vuelve a dejar `DS_ERR = 0`
  (`E3`, `E7`), de modo que el estado es recuperable.
* El error de dimensiones se detecta antes de tocar `C`, lo que evita dejar una
  matriz a medio escribir.
* El costo de las comprobaciones se midió en el escenario 1: 9 % de las
  instrucciones en el caso de mezclas. Es un precio razonable para una
  biblioteca de desarrollo y puede eliminarse con `DS_SIN_COMPROBACION` cuando
  el programa ya está probado.

# 6. Verificación global

`pruebas/resultados/verificacion.txt` contiene el detalle. Un extracto:

```
== mezclas_n32 ==
  [OK] N: N=32
  [OK] ENTRADA: ENTRADA: [...]
  [OK] SALIDA: SALIDA:  [...]
  [OK] COMPARACIONES: COMPARACIONES=122
  [OK] ORDENADO: ORDENADO=SI
  [OK] ESTADO: ESTADO=0
```

Resumen:

| Escenario | Casos | Correctos | Fallos |
| --- | ---: | ---: | ---: |
| Mezclas | 4 | 4 | 0 |
| Producto de matrices | 4 | 4 | 0 |
| Determinante | 5 | 5 | 0 |
| Errores | 1 | 1 | 0 |
| **Total** | **14** | **14** | **0** |

# 7. Amenazas a la validez

1. **Tiempo dependiente del anfitrión.** El tiempo de pared cambia entre
   computadores; por eso la métrica principal es el número de instrucciones.
2. **Tamaños pequeños.** Los casos van hasta 32 elementos y 6×6. La tendencia es
   consistente con la complejidad, pero no se pretende extrapolar a tamaños
   industriales.
3. **Una sola semilla.** Los datos de mezclas usan una semilla fija para que la
   salida sea reproducible. Otra semilla cambiaría el número exacto de
   comparaciones, no la complejidad.
4. **Modelo de referencia independiente.** Se usó Python con la definición por
   permutaciones y fórmulas directas; no se reutilizó el código de la
   aplicación. Esto reduce el riesgo de que un error se repita en ambos lados.
5. **Modo rápido.** Solo se probó con programas correctos; no se usa para
   validar errores.

# 8. Conclusiones de la experimentación

1. La librería produce resultados correctos en los 14 casos, incluidos los no
   cuadrados, el pivoteo y la matriz singular.
2. El algoritmo de mezclas muestra el comportamiento `O(n log n)` esperado:
   comparaciones y instrucciones crecen de forma consistente con `n log n`.
3. El producto de matrices muestra el comportamiento `O(n³)`; el costo por
   operación disminuye al crecer `n` por el peso del costo fijo.
4. El determinante por Bareiss es exacto en enteros y maneja correctamente el
   signo, el pivoteo y la singularidad.
5. Las comprobaciones de rango funcionan y cuestan alrededor del 9 % en el caso
   medido; el modo rápido las elimina cuando el programa ya está validado.
6. La separación entre biblioteca, aplicaciones, referencia y resultados hace
   que cualquier persona pueda reproducir la experimentación con un comando.

# 9. Anexo: archivos de resultados

| Archivo | Contenido |
| --- | --- |
| `pruebas/resultados/mezclas_n8.txt` | Salida completa de mezclas con 8 elementos. |
| `pruebas/resultados/mezclas_n16.txt` | Salida con 16 elementos. |
| `pruebas/resultados/mezclas_n32.txt` | Salida con 32 elementos. |
| `pruebas/resultados/mezclas_n32_rapido.txt` | Modo rápido. |
| `pruebas/resultados/matrices_*.txt` | Productos de matrices. |
| `pruebas/resultados/det_*.txt` | Determinantes. |
| `pruebas/resultados/errores_rango.txt` | Códigos de error. |
| `pruebas/resultados/resumen.csv` | Tabla de métricas. |
| `pruebas/resultados/verificacion.txt` | Comprobaciones detalladas. |
