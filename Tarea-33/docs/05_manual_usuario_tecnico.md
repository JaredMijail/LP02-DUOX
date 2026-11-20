---
title: "Manual de usuario y manual técnico"
subtitle: "Librería DUOXDS para la máquina DUOS — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---

# Parte I. Manual de usuario

# 1. Requisitos

| Herramienta | Versión usada | Uso |
| --- | --- | --- |
| FLEX | 2.6.4 | Generar el preprocesador. |
| GCC / CC | 15.x | Compilar el preprocesador. |
| Python | 3.14 | Ensamblador, emulador y experimentos. |
| GNU Make | 4.x | Automatizar la compilación. |
| Pandoc | 3.11 | Generar los PDF (solo documentación). |
| Typst | 0.15.1 | Motor de PDF de Pandoc (solo documentación). |

El proyecto no requiere bibliotecas externas de Python: usa la biblioteca
estándar y los módulos del repositorio DUOX.

# 2. Instalación y compilación

Desde la raíz del repositorio:

```bash
cd Tarea-33
make pp                 # compila el preprocesador (flex + cc)
make humo               # compila y ejecuta la prueba mínima
```

`make pp` equivale a `make -C ../preprocesador`. El ejecutable queda en
`preprocesador/pp`. Si FLEX no está instalado, el preprocesador no se puede
regenerar; en ese caso se puede usar un `pp` ya compilado.

Para compilar una aplicación manualmente:

```bash
../preprocesador/pp \
  -I src/lib -I ../src/lp02_duox/asm -I src/apps \
  -D N=16 src/apps/mezclas.asm -o build/mezclas16.asm

python3 ../src/lp02_duox/ejecutar.py build/mezclas16.asm
```

O con el lanzador de la tarea:

```bash
python3 scripts/correr.py src/apps/mezclas.asm -D N=16 --nombre mezclas16
```

# 3. Estructura de la biblioteca

| Archivo | Contenido |
| --- | --- |
| `src/lib/ds.h` | Configuración, constantes, códigos de error, vectores de servicio, `DS_INSTALAR`, `DS_RUTINAS`, `DS_ABS`, `DS_SMUL`, `DS_SDIV`, impresión. |
| `src/lib/chk.inc` | Servicios internos de validación y acceso indirecto. |
| `src/lib/io.inc` | Impresión de enteros y caracteres. |
| `src/lib/vector.inc` | TAD vector, API y algoritmo de mezclas. |
| `src/lib/matriz.inc` | TAD matriz, API, producto, traspuesta e impresión. |

# 4. Uso básico

## 4.1. Esqueleto de una aplicación

```asm
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR
    ; ... código ...
    HALT

.VAR v, n, i, x
DS_RUTINAS
```

Reglas:

1. `#include` va al comienzo.
2. `DS_INSTALAR` se ejecuta una sola vez antes de usar la biblioteca.
3. `DS_RUTINAS` se escribe una sola vez, después del `HALT`, para que el
   procesador no ejecute las rutinas como código lineal.
4. Las variables se declaran con `.VAR`; las funciones reciben **nombres de
   variables**, no literales (con las excepciones indicadas).
5. El programa termina con `HALT`.

## 4.2. Ejemplo: vector y mezclas

```asm
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR
    SET v, 1
    SET n, 8
    VEC_NUEVO v, n

    SET i, 0
    SET x, 9
llenar:
    JGE i, n, ordenar
    VEC_SET v, i, x
    SUBI x, x, 1
    ADDI i, i, 1
    JMP llenar

ordenar:
    VEC_MEZCLA v
    VEC_IMPRIMIR v
    DS_NL
    HALT

.VAR v, n, i, x
DS_RUTINAS
```

Salida esperada:

```
[1, 2, 3, 4, 5, 6, 7, 8]
```

## 4.3. Ejemplo: matriz y producto

```asm
#include "ds.h"
#include "matriz.inc"

inicio:
    DS_INSTALAR
    SET a, 1
    SET b, 2
    SET c, 3
    SET f, 2
    SET k, 2
    SET n, 2
    MAT_NUEVO a, f, k
    MAT_NUEVO b, k, n
    MAT_NUEVO c, f, n
    MAT_IDENT a
    MAT_IDENT b
    MAT_MUL a, b, c
    MAT_IMPRIMIR c
    DS_NL
    HALT

.VAR a, b, c, f, k, n
DS_RUTINAS
```

# 5. Referencia de la API

## 5.1. Vectores

| Macro | Argumentos | Efecto | Error posible |
| --- | --- | --- | --- |
| `VEC_NUEVO h, n` | handle, longitud | Crea/reinicia el vector con `n` ceros. | 1, 3 |
| `VEC_LEN h, d` | handle, destino | `d <- len`. | 1 |
| `VEC_GET h, i, d` | handle, índice, destino | `d <- h[i]`. | 1, 2 |
| `VEC_SET h, i, x` | handle, índice, valor | `h[i] <- x`. | 1, 2 |
| `VEC_PUSH h, x` | handle, valor | Agrega al final. | 1, 3 |
| `VEC_POP h, d` | handle, destino | Extrae el último. | 1, 5 |
| `VEC_BUSCAR h, x, d` | handle, valor, destino | Índice o `-1`. | 1 |
| `VEC_ESTADO d` | destino | Último código. | — |
| `VEC_COMPARACIONES d` | destino | Comparaciones de la última mezcla. | — |
| `VEC_MEZCLA h` | handle | Ordena ascendentemente valores **sin signo** (0 a 2^63−1). | 1 |
| `VEC_IMPRIMIR h` | handle | Imprime `[a, b, ...]`. | 1 |

## 5.2. Matrices

| Macro | Argumentos | Efecto | Error posible |
| --- | --- | --- | --- |
| `MAT_NUEVO h, f, c` | handle, filas, columnas | Crea/reinicia en cero. | 1, 4 |
| `MAT_GET h, i, j, d` | handle, fila, columna, destino | `d <- h[i][j]`. | 1, 6 |
| `MAT_SET h, i, j, x` | handle, fila, columna, valor | `h[i][j] <- x`. | 1, 6 |
| `MAT_DIM h, df, dc` | handle, dos destinos | Filas y columnas. | 1 |
| `MAT_CARGA h, src` | handle, dirección | Copia `f*c` palabras desde `src`. | 1 |
| `MAT_ESTADO d` | destino | Último código. | — |
| `MAT_MUL a, b, c` | tres handles | `c <- a*b`. | 1, 4 |
| `MAT_MULV a, v, r` | matriz, vector, vector | `r <- a*v`. | 1, 4 |
| `MAT_IDENT h` | handle | Identidad. | 1 |
| `MAT_TRASP a, b` | dos handles | `b <- a^T`. | 1, 4 |
| `MAT_IMPRIMIR h` | handle | Imprime la matriz. | 1 |

## 5.3. Impresión

| Macro | Efecto |
| --- | --- |
| `DS_PRINTI x` | Imprime un entero con signo en decimal. |
| `DS_PRINTU x` | Imprime un entero sin signo. |
| `DS_NL` | Salto de línea. |
| `DS_PUTC x` | Imprime el carácter de código `x`. |
| `DS_PRINTS "texto"` | Imprime una cadena. |

# 6. Configuración

Antes de incluir la biblioteca se pueden definir:

```asm
#define VEC_MAX 4
#define VEC_CAP 16
#define MAT_MAX 2
#define MAT_FIL 4
#define MAT_COL 4
#define DS_SIN_COMPROBACION
```

| Macro | Valor por defecto | Efecto |
| --- | --- | --- |
| `VEC_MAX` | 8 | Número de vectores simultáneos. |
| `VEC_CAP` | 32 | Capacidad de cada vector. |
| `MAT_MAX` | 4 | Número de matrices simultáneas. |
| `MAT_FIL` | 8 | Filas máximas por matriz. |
| `MAT_COL` | 8 | Columnas máximas por matriz. |
| `DS_SIN_COMPROBACION` | no definida | Elimina las comprobaciones de rango. |

También se puede definir desde la línea de comandos del preprocesador:

```bash
pp -D N=32 -D DS_SIN_COMPROBACION ...
```

# 7. Códigos de error

| Código | Constante | Cuándo ocurre | Cómo corregir |
| --- | --- | --- | --- |
| 0 | `DS_OK` | Operación correcta. | — |
| 1 | `DS_E_HANDLE` | Handle 0, fuera de rango o no creado. | Crear con `VEC_NUEVO` / `MAT_NUEVO`. |
| 2 | `DS_E_INDICE` | Índice ≥ longitud. | Revisar el ciclo o la longitud. |
| 3 | `DS_E_CAPACIDAD` | `push` con el vector lleno. | Aumentar `VEC_CAP` o no excederla. |
| 4 | `DS_E_DIMENSION` | Producto incompatible o matriz demasiado grande. | Revisar filas/columnas. |
| 5 | `DS_E_VACIO` | `pop` sobre vector vacío. | Comprobar `VEC_LEN` antes. |
| 6 | `DS_E_RANGO` | Fila/columna fuera de la matriz. | Revisar índices. |
| 7 | `DS_E_OP` | Código de operación inválido. | No ocurre con la API pública. |
| 8 | `DS_E_RUTINA` | Servicio no instalado. | Ejecutar `DS_INSTALAR`. |

Patrón recomendado:

```asm
VEC_GET v, i, x
VEC_ESTADO e
JEQI e, 0, continuar
; tratar el error
continuar:
```

# 8. Diagnóstico de problemas frecuentes

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| No imprime nada | Falta `DS_INSTALAR` o el programa no llega al `HALT`. | Revisar el orden de instalación. |
| Imprime basura | Se ejecutó `DS_RUTINAS` antes del `HALT`. | Mover `DS_RUTINAS` al final. |
| `símbolo no definido` | Falta un `#include` o una variable `.VAR`. | Incluir `vector.inc` / `matriz.inc`; declarar la variable. |
| `etiqueta repetida` | La tabla de datos quedó antes del código y se ejecutó. | Poner `JMP inicio` antes de la tabla. |
| Error 1 en todas las operaciones | Handle sin crear o valor 0. | Asignar el handle con `SET h, 1`. |
| Error 2 inesperado | Se usa `i = len` en el ciclo. | El ciclo debe ser `i < len`. |
| Resultado negativo extraño | Se operó con signo usando `MUL`/`DIV` sin `DS_SMUL`/`DS_SDIV`. | Usar las macros con signo. |

# Parte II. Manual técnico

# 9. Arquitectura interna

## 9.1. Servicios y vectores

| Vector | Rutina | Operaciones |
| --- | --- | --- |
| 8 | `ds_vec_servicio` | crear, get, set, len, push, pop, estado, buscar, comparaciones |
| 9 | `ds_valg_servicio` | mezcla, imprimir vector |
| 10 | `ds_mat_servicio` | crear, get, set, dim, cargar, estado |
| 11 | `ds_malg_servicio` | producto, producto matriz-vector, identidad, traspuesta, imprimir |
| 12 | `ds_io_servicio` | entero con signo, entero sin signo, newline, carácter |
| 13 | `ds_chk_servicio` | validar, leer palabra, escribir palabra |

Cada servicio recibe un **código de operación** en su variable (`DVI_OP`,
`DVA_OP`, `DMA_OP`, `DSI_OP`, `DSC_OP`) y despacha con una cadena de
comparaciones. Esto reduce el número de vectores de interrupción y hace que
agregar una operación sea una modificación local.

## 9.2. Acceso indirecto por automodificación

El ISA no tiene `LOAD (registro)`. Las rutinas calculan la dirección efectiva y
parchean el operando de una instrucción fija:

```asm
    LOAD DSU_DIR
    STORE dsc_lee_sitio+1
dsc_lee_sitio:
    LOAD 0
    STORE DSU_VAL
```

El operando de `LOAD` está en `sitio+1`; `STORE` escribe 8 bytes. La escritura
no alineada funciona porque el emulador escribe byte a byte en `ram[]`. La
técnica se usa en:

* lectura/escritura de descriptores;
* lectura/escritura de elementos de vector y matriz;
* copia desde tablas (`MAT_CARGA`);
* impresión de enteros (buffer de dígitos);
* mezcla (buffer auxiliar).

Ventaja: una sola rutina sirve para cualquier handle e índice. Riesgo: el código
se modifica a sí mismo, por lo que la rutina no es reentrante. En DUOS no hay
interrupciones de usuario durante la biblioteca (las aplicaciones de prueba no
habilitan el teclado) y el programa es de un hilo, así que el riesgo está
controlado. Se documenta como limitación.

## 9.3. Aritmética con signo

`DS_ABS` separa el bit 63 y calcula la magnitud:

```asm
.MACRO DS_ABS d, a
    SHRI DSI_ABS_S, \a, 63
    JEQI DSI_ABS_S, 0, %%positivo
    RSUBI \d, UNOS64, \a
    ADDI \d, \d, 1
    JMP %%fin
%%positivo:
    MOV \d, \a
%%fin:
.ENDM
```

`DS_SMUL` y `DS_SDIV` calculan el signo con `XOR` de los bits 63, operan con las
magnitudes y aplican el signo al final. El determinante los usa en la fórmula de
Bareiss. La división es exacta, de modo que el truncamiento hacia cero no
introduce error. `DS_ABS` supone que la magnitud cabe en 63 bits; el valor
`−2^63` no se puede representar como magnitud positiva y queda fuera del
contrato. La mezcla usa comparaciones sin signo; para ordenar valores negativos
haría falta un comparador con signo.

## 9.4. Impresión sin FPU

Para no arrastrar el emulador de punto flotante, `dsio_printu` obtiene los
dígitos con `MOD 10` y `DIV 10`, los guarda en `DS_IO_BUF` y los emite al revés.
La lectura del buffer usa el mismo parcheo de operandos. `dsio_printi` detecta
el bit de signo, emite `-` y niega el valor antes de llamar a la versión sin
signo.

## 9.5. Mezcla

`dsv_mezcla` implementa la versión bottom-up descrita en el diseño. Usa
`MS_AUX` (una palabra por elemento) y variables `MS_*` para no interferir con
los argumentos `DVI_*` de las llamadas anidadas a `VEC_GET` / `VEC_SET`. Cada
comparación incrementa `DS_CMP`, que la aplicación puede consultar.

## 9.6. Producto de matrices

`dsm_mul` obtiene las dimensiones con `MAT_DIM`, valida y recorre con tres
ciclos. Cada acceso usa `MAT_GET` / `MAT_SET`, que a su vez validan. Esto hace
que el producto sea más lento que un acceso directo, pero seguro y fácil de
leer. La experimentación cuantifica ese costo.

## 9.7. Determinante

La aplicación `determinante.asm` implementa Bareiss con las operaciones de la
librería. El vector `p` guarda la permutación de filas; al final se cuentan las
inversiones para decidir el signo. La división usa `DS_SDIV`; la comparación de
pivotes usa `DS_ABS` y `JGT` (magnitudes sin signo).

# 10. Compilación y flujo de artefactos

```
src/apps/mezclas.asm
        |
        |  pp -I src/lib -I ../src/lp02_duox/asm -D N=16
        v
build/mezclas.asm          (texto plano, sin directivas)
        |
        |  ensamblador.py
        v
build/mezclas.hex  +  build/mezclas.lst
        |
        |  emuladorDuos.py
        v
salida de consola + número de instrucciones
```

`scripts/correr.py` automatiza los tres pasos y guarda `.hex`, `.lst` y un JSON
con la salida, el número de instrucciones, el tiempo y el tamaño.

# 11. Pruebas y reproducibilidad

```bash
make experimentos
```

Ejecuta `scripts/experimentos.py`, que:

1. preprocesa cada caso con sus `-D`;
2. ensambla y ejecuta en una máquina limpia;
3. guarda la salida en `pruebas/resultados/<caso>.txt`;
4. compara con `scripts/referencia.py`;
5. escribe `resumen.csv` y `verificacion.txt`.

Los 14 casos deben terminar en `OK`. El número de instrucciones es determinista;
el tiempo depende del anfitrión y se reporta como referencia.

# 12. Cómo extender la biblioteca

Para agregar una operación de vector:

1. Elegir un código `DSV_*` libre en `ds.h`.
2. Añadir la macro pública en `vector.inc`.
3. Añadir el caso en `ds_vec_servicio`.
4. Implementar la rutina con las variables `DVI_*` y `DS_*`.
5. Añadir una prueba en `src/apps` y un caso en `experimentos.py`.

Para una operación de matriz, el procedimiento es análogo con `DSM_*` / `DMA_*`.
Si la operación necesita acceso indexado, reutilizar `DS_LEE` / `DS_ESCRIBE` o
el patrón de parcheo local; no duplicar la lógica de validación.

# 13. Limitaciones y trabajo futuro

* Memoria dinámica: reemplazar las tablas estáticas por un asignador de bloques
  en RAM.
* Reentrancia: usar una pila de marcos en lugar de variables globales.
* Aritmética de punto flotante: integrar el FPU para matrices reales.
* Más algoritmos: quicksort, búsqueda binaria, inversa por Gauss-Jordan.
* Manejo de errores con excepciones: un vector de servicio que salte a un
  manejador configurable.
* Optimización: accesos directos dentro de los algoritmos para reducir el número
  de llamadas a los servicios.

# 14. Versiones y créditos

* Preprocesador: FLEX 2.6.4 + GCC, `preprocesador/`.
* Ensamblador y emulador: Python 3.14, `src/lp02_duox/`.
* Librería y aplicaciones: Tarea 33, grupo F.
* Documentación: Pandoc 3.11 + Typst 0.15.1.

Integrantes: Ramirez Escalante Jared Mijail, Ospina Valderrama Sara Isabel,
Lancheros Ramirez David Felipe, Rodriguez Bohorquez Gonzalo, Cristancho Alvarez
Juan Manual, Hernandez Garcia Jorge Andres.
