---
title: "Tarea 33 — Librería DUOXDS"
subtitle: "Documento completo: marco teórico, justificación, diseño, código, manuales y experimentación"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---


# Presentación

Este documento reúne los entregables de la Tarea 33 en el orden solicitado:
marco teórico, descripción y justificación, diseño, código fuente, manual de
usuario y técnico, y experimentación. Cada sección también existe como PDF
independiente en `docs/pdf/`.

**Integrantes:** Ramirez Escalante Jared Mijail, Ospina Valderrama Sara Isabel,
Lancheros Ramirez David Felipe, Rodriguez Bohorquez Gonzalo, Cristancho Alvarez
Juan Manual, Hernandez Garcia Jorge Andres.




<!-- 01_marco_teorico.md -->



# 1. Introducción

Un **Sistema de Procesamiento del Lenguaje (SPL)** es el conjunto de herramientas
que transforma un programa escrito por una persona en una forma que el hardware
puede ejecutar. En el proyecto DUOX/DUOS ese sistema está formado por un
preprocesador, un compilador, un ensamblador y un enlazador-cargador. La Tarea 33
se ubica en la primera etapa: el **preprocesador**, y aprovecha sus directivas
para construir una pequeña biblioteca de estructuras de datos básicas —listas
(vectores) y matrices— que el programador incluye en sus aplicaciones.

La biblioteca se denomina **DUOXDS** (*DUOX Data Structures*). Está escrita para
la máquina DUOS, una arquitectura académica de pila, con palabras de 64 bits y
una RAM emulada de 64 KB. El reto no es solamente declarar arreglos: la
biblioteca debe ofrecer operaciones seguras, reutilizables y documentadas sobre
una máquina cuyo repertorio nativo carece de direccionamiento indirecto. Esa
restricción obliga a estudiar a fondo el modelo de memoria y a usar técnicas de
bajo nivel, como el parcheo de operandos (automodificación), para implementar
handles, índices calculados en tiempo de ejecución y algoritmos genéricos.

El documento presenta el marco teórico en diez secciones: el papel del
preprocesador, el concepto de tipo abstracto de datos (TAD), los vectores y las
matrices, los tres algoritmos usados como prueba (mezclas, producto de matrices
y determinante por Bareiss), la arquitectura DUOS, la representación de enteros
con signo, la medición de complejidad y las conclusiones.

# 2. El preprocesador y las bibliotecas

## 2.1. Fases del procesamiento

De forma clásica, un compilador se organiza en fases: análisis léxico, análisis
sintáctico, análisis semántico, generación de código intermedio, optimización y
generación de código. El **preprocesador** es un filtro textual que se ejecuta
antes del analizador léxico. Su entrada es un texto con directivas y macros; su
salida es otro texto, sin directivas y con las macros expandidas, que el resto
de la cadena puede consumir.

El preprocesador de DUOS (`preprocesador/src/pp.l`, implementado con FLEX y C)
reconoce, entre otras, estas directivas:

| Directiva | Efecto |
| --- | --- |
| `#include "archivo"` / `.INCLUDE "archivo"` | Inserta el contenido de otro archivo. |
| `#define NOMBRE cuerpo` | Define una macro objeto. |
| `#define NOMBRE(a,b) cuerpo` | Define una macro con parámetros. |
| `#undef NOMBRE` | Elimina una macro. |
| `#ifdef` / `#ifndef` / `#else` / `#endif` | Compilación condicional. |
| `#error mensaje` | Detiene la compilación con un diagnóstico. |

Las directivas solo se reconocen al comienzo de una línea, con blancos
opcionales delante. Las macros se expanden cuando aparece un identificador que
coincide con una macro objeto o una llamada con paréntesis. Dentro de cadenas,
caracteres y comentarios no se expande nada. El procesador mantiene una **tabla
de macros** y una **pila de fuentes**: cada archivo incluido o cuerpo de macro en
expansión es un *frame* con su propio buffer de FLEX, su archivo, su línea y su
estado condicional. Al llegar al final de un buffer se desapila y se continúa en
el anterior, lo que permite includes y expansiones anidadas sin recursión de
funciones en C.

## 2.2. Por qué una biblioteca se apoya en el preprocesador

Una biblioteca de estructuras de datos necesita tres cosas: **declaraciones**
(constantes, tamaños, códigos de error), **código reutilizable** (las rutinas) y
**puntos de configuración** (capacidades, modo seguro o rápido). El
preprocesador resuelve las tres:

1. **Inclusión.** El programador escribe `#include "vector.inc"` y el
   preprocesador inserta la interfaz y la implementación. No hay que copiar
   código entre aplicaciones ni enlazar objetos separados.
2. **Configuración.** Las capacidades `VEC_MAX`, `VEC_CAP`, `MAT_MAX`,
   `MAT_FIL` y `MAT_COL` se definen con `#define`. El programador puede
   cambiarlas antes de incluir la biblioteca y el código se adapta en la
   siguiente expansión.
3. **Compilación condicional.** La macro `DS_SIN_COMPROBACION` elimina las
   comprobaciones de rango. Así se obtiene una versión segura para desarrollo y
   una versión rápida para producción, sin mantener dos bibliotecas.

Las **guardas de inclusión** (`#ifndef DS_H`, `#define DS_H`, `#endif`) evitan
que un mismo archivo se procese dos veces, algo importante cuando una cabecera
incluye a otra. Este mecanismo es el mismo que usan las bibliotecas estándar de
C.

## 2.3. Macros objeto, macros con parámetros y macros del ensamblador

El preprocesador de DUOS distingue dos clases de macro:

* **Macro objeto:** `#define VEC_CAP 32`. El identificador se sustituye por su
  cuerpo.
* **Macro con parámetros:** `#define AREA(a,b) ((a)*(b))`. Los argumentos se
  separan por comas de nivel 1, se recortan y se sustituyen en el cuerpo; el
  resultado se vuelve a escanear para expandir las macros que contenga.

La biblioteca usa el preprocesador para las constantes, las guardas, los
tamaños y la selección de modo. Las operaciones que generan **varias líneas de
ensamblador** se implementan con macros del ensamblador (`.MACRO` / `.ENDM`),
porque el cuerpo de un `#define` es una sola línea lógica y el ensamblador es
orientado a líneas. Así, `VEC_GET h, i, d` es una macro del ensamblador que
emite varias instrucciones (`SET`, `MOV`, `CALL`) y el preprocesador se encarga
de incluirla y de resolver la configuración. Esta división de responsabilidades
es explícita y se documenta en el manual técnico.

# 3. Tipos abstractos de datos

Un **Tipo Abstracto de Datos (TAD)** es una especificación matemática de un
conjunto de valores y de las operaciones permitidas, independiente de la
representación. El usuario del TAD conoce el **contrato** (qué hace cada
operación y cuáles son sus precondiciones), pero no la representación interna.
La biblioteca DUOXDS define dos TAD:

* **Vector** (lista indexada de enteros de 64 bits).
* **Matriz** (arreglo bidimensional de enteros de 64 bits, almacenado por
  filas).

El contrato del vector incluye: crear, consultar longitud, leer, escribir,
agregar al final, eliminar del final, buscar linealmente, ordenar e imprimir. El
de la matriz incluye: crear, consultar dimensiones, leer, escribir, cargar desde
una tabla, multiplicar por otra matriz, multiplicar por un vector, construir la
identidad, trasponer e imprimir.

## 3.1. Encapsulamiento mediante handles

En un lenguaje con punteros, el usuario recibiría la dirección de la estructura.
En DUOS no hay punteros ni direccionamiento indirecto, así que la biblioteca
usa **handles**: números enteros pequeños (1, 2, 3, ...) que identifican una
estructura creada. El handle es la única información que el usuario guarda; la
biblioteca traduce handle → descriptor → dirección real.

Esta idea tiene ventajas didácticas y prácticas:

* El usuario no puede corromper accidentalmente la dirección base.
* La biblioteca puede validar el handle y detectar usos de estructuras no
  creadas.
* El día que se cambie la representación (por ejemplo, a memoria dinámica), la
  interfaz no cambia.

El costo es una indirección adicional en cada acceso: hay que leer el descriptor
para obtener la base. Ese costo se mide en la experimentación.

## 3.2. Representación con descriptores

Un descriptor es un bloque de palabras contiguas. Para el vector se usan cuatro
palabras:

| Desplazamiento | Campo | Significado |
| --- | --- | --- |
| `+0` | `base` | Dirección del primer elemento en la zona de datos. |
| `+8` | `len` | Número de elementos usados. |
| `+16` | `cap` | Capacidad máxima. |
| `+24` | `usado` | 0 si el handle está libre; 1 si fue creado. |

Los descriptores se guardan en una tabla estática `DS_VEC_TAB`; los elementos,
en `DS_VEC_DAT`. La dirección del descriptor de un handle `h` es:

```
dir_desc(h) = DS_VEC_TAB + (h - 1) * 32
```

y la dirección del elemento `i` es:

```
dir_elem(h, i) = base(h) + i * 8
```

Para la matriz se usan los mismos cuatro campos, pero `fil` y `col` sustituyen a
`len` y `cap`:

```
dir_elem(A, i, j) = base(A) + (i * col(A) + j) * 8
```

El almacenamiento **por filas** (row-major) es el habitual en C y facilita
recorrer una matriz con dos ciclos anidados. La figura siguiente resume la
organización.

```
DS_VEC_TAB                         DS_VEC_DAT
+---------+---------+-----+-----+   +----+----+----+----+----+
| base    | len     | cap | usd |   | v1 | v1 | v1 | .. |    |
+---------+---------+-----+-----+   +----+----+----+----+----+
| base    | len     | cap | usd |   | v2 | v2 | .. |    |    |
+---------+---------+-----+-----+   +----+----+----+----+----+
| ...                               | ...
```

# 4. Vectores

Un **vector** o **lista indexada** es una secuencia de elementos del mismo tipo
en la que cada elemento se identifica por su posición. Las operaciones básicas
tienen estos costos:

| Operación | Costo |
| --- | --- |
| Leer o escribir por índice | O(1) |
| Consultar longitud | O(1) |
| Agregar al final (`push`) | O(1) amortizado |
| Eliminar del final (`pop`) | O(1) |
| Buscar un valor | O(n) |
| Ordenar | O(n log n) con mezclas |

La biblioteca usa una **capacidad fija** por vector (`VEC_CAP`, por defecto 32).
No hay realocación dinámica: `push` falla con el código `DS_E_CAPACIDAD` si el
vector está lleno. Esta decisión simplifica la memoria y hace que el costo sea
predecible; en un entorno académico con 64 KB de RAM es además realista.

## 4.1. Comprobación de rangos

Toda lectura o escritura valida:

1. que el handle esté entre 1 y `VEC_MAX`;
2. que el descriptor esté marcado como usado;
3. que el índice sea menor que la longitud actual.

Si alguna condición falla, la operación **no accede a memoria**, deja un código
en `DS_ERR` y devuelve 0. El programa puede consultar el estado con
`VEC_ESTADO`. En modo rápido (`DS_SIN_COMPROBACION`) las tres comprobaciones se
omiten; el programador asume la responsabilidad. La experimentación cuantifica
el ahorro.

# 5. Matrices

Una **matriz** de `m × n` es un arreglo bidimensional de `m` filas y `n`
columnas. Las operaciones y sus costos son:

| Operación | Costo |
| --- | --- |
| Leer o escribir `A[i][j]` | O(1) |
| Sumar o restar matrices | O(m·n) |
| Multiplicar por un escalar | O(m·n) |
| Multiplicar `A(m×k)` por `B(k×n)` | O(m·k·n) |
| Trasponer | O(m·n) |
| Determinante (eliminación) | O(n³) |

## 5.1. Producto de matrices

Si `A` es de `m × k` y `B` de `k × n`, el producto `C = A·B` es de `m × n` y

$$
c_{ij} = \sum_{t=1}^{k} a_{it}\, b_{tj}.
$$

La implementación directa usa tres ciclos:

```
para i = 0 .. m-1
    para j = 0 .. n-1
        s = 0
        para t = 0 .. k-1
            s = s + A[i][t] * B[t][j]
        C[i][j] = s
```

El costo es `m·k·n` multiplicaciones y sumas. Para matrices cuadradas de tamaño
`n`, es `O(n³)`. El producto matriz-vector es el caso particular `n = 1` y
cuesta `O(m·k)`.

## 5.2. Determinante y eliminación

El determinante es una función escalar que caracteriza la invertibilidad de una
matriz cuadrada. Su definición por permutaciones es:

$$
\det(A) = \sum_{\sigma \in S_n} \operatorname{sgn}(\sigma)
\prod_{i=1}^{n} a_{i,\sigma(i)}.
$$

Calcularlo directamente requiere `n!` términos, inviable para `n` mediano. La
eliminación gaussiana lo obtiene en `O(n³)`: se transforma la matriz en una
triangular superior y se multiplica la diagonal, recordando el signo de los
intercambios de fila.

La eliminación clásica introduce fracciones. El algoritmo de **Bareiss**
(*fraction-free Gaussian elimination*) las evita con una división exacta en cada
paso:

$$
a_{ij}^{(k)} =
\frac{a_{kk}^{(k-1)}\, a_{ij}^{(k-1)} -
      a_{ik}^{(k-1)}\, a_{kj}^{(k-1)}}
     {a_{k-1,k-1}^{(k-2)}} .
$$

El divisor es el pivote del paso anterior (1 en el primero). Para matrices de
enteros, todas las divisiones son exactas: el resultado intermedio es un menor
de la matriz original. Al final, `det(A) = ± a_{n-1,n-1}`; el signo depende de
la paridad de las permutaciones de fila. El **pivoteo parcial** elige como pivote
la fila con mayor valor absoluto en la columna, lo que mejora la estabilidad y
evita dividir por cero cuando la matriz es no singular. Si toda la columna es
cero, la matriz es singular y el determinante es 0.

# 6. Algoritmos de prueba

## 6.1. Ordenamiento por mezclas (merge sort)

El algoritmo de mezclas es un ejemplo clásico de **divide y vencerás**:

1. Dividir la lista en dos mitades.
2. Ordenar cada mitad recursivamente.
3. Mezclar las dos mitades ordenadas en una lista ordenada.

La versión de la biblioteca es **iterativa** (*bottom-up*): empieza con bloques
de tamaño 1 y duplica el ancho en cada pasada. Para cada par de bloques
adyacentes, mezcla en un arreglo auxiliar y copia el resultado de vuelta.

```
para ancho = 1, 2, 4, ... < n
    para cada bloque [l, r) de tamaño 2*ancho
        mid = min(l + ancho, n)
        r   = min(l + 2*ancho, n)
        mezclar A[l..mid) y A[mid..r) en AUX[l..r)
        copiar AUX[l..r) a A[l..r)
```

La mezcla compara el primer elemento de cada mitad y copia el menor. Es
**estable** (conserva el orden relativo de elementos iguales). El costo es
`O(n log n)` comparaciones y el espacio auxiliar es `O(n)`. Para `n = 32`, el
máximo teórico de comparaciones es 160; la implementación mide 122 con los datos
de prueba, un valor coherente con el comportamiento promedio.

La versión iterativa evita la recursión, que en DUOS exigiría una pila de
marcos y un manejo cuidadoso de `SP`. El estado del algoritmo cabe en variables
globales porque la máquina es de un solo hilo y la biblioteca no es reentrante.

## 6.2. Producto de matrices

Ya se describió en la sección 5.1. Es el problema de prueba natural para la TDA
matriz: ejercita creación, lectura, escritura, recorrido por filas y por
columnas, y validación de dimensiones. La biblioteca comprueba que
`A.columnas = B.filas` y que `C` tenga las dimensiones `A.filas × B.columnas`;
si no, deja `DS_E_DIMENSION` y no escribe.

## 6.3. Determinante por Bareiss

El tercer problema combina la matriz (coeficientes) con un vector (permutación
de filas). El algoritmo implementado es:

```
prev = 1
para k = 0 .. n-2
    elegir pivote p en [k, n) con |A[p][k]| máximo
    si |A[p][k]| = 0: det = 0; terminar
    si p != k: intercambiar filas p y k; intercambiar P[p] y P[k]
    pv = A[k][k]
    para i = k+1 .. n-1
        x = A[i][k]
        para j = k+1 .. n-1
            A[i][j] = (A[i][j]*pv - x*A[k][j]) / prev
    prev = pv
det = A[n-1][n-1]
si la permutación P tiene un número impar de inversiones: det = -det
```

El vector `P` no es decorativo: materializa la permutación de filas y permite
calcular el signo contando inversiones, en lugar de mantener una variable de
signo que se puede olvidar. Es un uso genuino de las dos estructuras en un mismo
algoritmo.

# 7. La máquina DUOS

## 7.1. Modelo de ejecución

DUOS es una máquina de pila de 64 bits. La RAM emulada tiene 64 KB y las
direcciones son de 16 bits. Los registros principales son:

| Registro | Función |
| --- | --- |
| `PC` | Apunta a la siguiente instrucción. |
| `SP` | Tope de la pila de memoria; crece hacia direcciones menores. |
| `BP` | Base de marco; la usan `LOAD_OFF` / `STORE_OFF`. |
| `TOS` / `NOS` | Tope y siguiente de la pila de registros. |
| `PSW` | Banderas `C`, `Z`, `N`, `V`, `I`, `LOCK`, `CORE_ID`. |

Las instrucciones son de tres formatos: tipo 0 (1 byte, sin operando), tipo 1
(9 bytes: opcode + operando de 64 bits) y tipo 2 (17 bytes: opcode + dos
direcciones). Los operandos son palabras de 64 bits en **big-endian**. Los
saltos usan direcciones absolutas.

El repertorio incluye aritmética (`ADD`, `SUB`, `MUL`, `DIV`, `MOD`, `AND`,
`OR`, `XOR`, `NOT`, `SHL`, `SHR`), pila y memoria (`PUSH`, `POP`, `DUP`, `SWAP`,
`LOAD`, `STORE`, `LOAD_OFF`, `STORE_OFF`, `LOAD_IMM`), control (`JMP`, `JZ`,
`JNZ`, `JGT`, `JLT`, `CALL`, `RET`, `HALT`), concurrencia (`CORE_START`,
`CORE_YIELD`, `LOCK`, `UNLOCK`), E/S (`IN_PORT`, `OUT_PORT`, `OUT`, red) y
sistema (`INT`, `IRET`, `EI`, `DI`, `MEM_COPY`).

## 7.2. La limitación clave: no hay direccionamiento indirecto

`LOAD` y `STORE` reciben una **dirección inmediata** de 64 bits, no un registro
que contenga una dirección. `LOAD_OFF` y `STORE_OFF` suman un desplazamiento a
`BP`, pero `BP` solo se inicializa al arrancar y no existe una instrucción para
cambiar `BP` en tiempo de ejecución. Por lo tanto, un programa no puede escribir
`A[i]` con `i` calculado usando solamente `LOAD A+i`.

Para una biblioteca genérica esto es un obstáculo serio: la base de un vector y
el índice cambian en tiempo de ejecución. DUOXDS resuelve el problema con
**automodificación**: la rutina calcula la dirección efectiva en una variable,
la escribe sobre el campo de operando de una instrucción `LOAD` o `STORE`
ubicada en una dirección fija y ejecuta esa instrucción. El esquema es:

```
; dir = base + i*8  (calculado en tiempo de ejecución)
LOAD dir
STORE sitio_lectura + 1      ; parchea el operando de 8 bytes
sitio_lectura:
LOAD 0                       ; ahora lee MEM[dir]
```

El operando comienza en `sitio + 1` porque el opcode ocupa un byte. `STORE`
escribe una palabra completa de 8 bytes, aunque la dirección no esté alineada;
el emulador lo permite. La técnica se usa en todos los accesos indexados y en la
impresión de enteros. Es el equivalente de un puntero en una máquina que no
tiene punteros, y es una de las decisiones de diseño más importantes del
proyecto.

## 7.3. Llamadas por vector de interrupción

El ensamblador incluye la macro `CALL n`, que en realidad emite `PUSH n` seguido
de `INT`. `INT` guarda `PC+1` y la bandera `I` en la pila de memoria y salta a
`MEM[n*8]`. La rutina termina con `IRET`, que restaura ambos. La biblioteca
instala sus servicios en los vectores 8 a 13, que el mapa de memoria deja libres
para el usuario. Las llamadas anidadas funcionan porque cada `INT` apila su
propio marco.

Esta convención permite que las aplicaciones llamen a la biblioteca sin conocer
su dirección: solo usan el número de vector. Es una forma temprana de **enlace
dinámico** y imita el mecanismo de interrupciones del hardware.

## 7.4. Ensamblador y macros

El ensamblador de DUOX traduce mnemónicos a código máquina y ofrece directivas
`.EQU`, `.WORD`, `.DOUBLE`, `.VAR`, `.INCLUDE`, `.MACRO` / `.ENDM`. Las macros
del ensamblador permiten escribir la interfaz de la biblioteca en forma legible
(`VEC_GET v, i, x`) y expanden a instrucciones nativas. `%%etiqueta` genera
etiquetas locales únicas en cada expansión, lo que evita colisiones cuando una
macro se usa muchas veces.

# 8. Enteros con signo en una máquina sin signo

La memoria de DUOS almacena 64 bits sin interpretación. Un entero negativo se
representa en **complemento a dos**: `-x` se guarda como `2^64 - x`. Al leerlo,
el emulador devuelve un valor grande positivo, no un negativo de Python. Las
operaciones `ADD`, `SUB`, `MUL` y `DIV` trabajan con esos patrones de bits; la
suma y la resta modular son correctas, pero la división y la comparación no:

* `DIV` calcula `TOS // NOS` con los valores sin signo. Si el dividendo tiene el
  bit 63 encendido, lo trata como un número enorme.
* `JLT` / `JGT` comparan sin signo.

Para el determinante, que produce valores negativos intermedios, la biblioteca
define `DS_ABS`, `DS_SMUL` y `DS_SDIV`. Estas macros separan el signo (bit 63) y
la magnitud, operan con magnitudes sin signo y vuelven a aplicar el signo. La
división de Bareiss es exacta, así que el truncamiento hacia cero no introduce
error. Esta capa es un ejemplo de que una biblioteca de alto nivel debe conocer
la representación de la máquina subyacente.

# 9. Complejidad y medición

La complejidad asintótica describe el crecimiento, pero no el costo constante.
En esta tarea se usan dos métricas complementarias:

* **Número de instrucciones ejecutadas**, que el emulador cuenta de forma
  determinista. Es independiente de la velocidad del computador anfitrión.
* **Tiempo de pared** en el emulador de Python, que depende del intérprete y del
  hardware, pero permite comparar órdenes de magnitud.

También se cuentan las **comparaciones** del algoritmo de mezclas, una métrica
clásica para ordenamiento. Para el determinante se verifica el valor exacto
contra un modelo de referencia en Python que usa la definición por
permutaciones. Para las matrices se comparan todas las filas del producto, el
producto matriz-vector y la suma de filas.

El modelo de referencia no comparte código con la implementación en ensamblador:
es una especificación independiente. Que las 14 pruebas coincidan es evidencia
de que la biblioteca implementa el contrato y no solamente "parece funcionar".

# 10. Conclusiones del marco teórico

1. El preprocesador no es un simple adorno: permite que una biblioteca se
   incluya, se configure y se adapte sin duplicar código. Las guardas y la
   compilación condicional son herramientas de ingeniería, no solo de sintaxis.
2. Un TAD se beneficia de una representación explícita y de un contrato claro.
   Los handles y descriptores permiten validar el uso y aislar al programador de
   la dirección real.
3. La ausencia de direccionamiento indirecto en DUOS obliga a resolver los
   accesos indexados con automodificación. Es una técnica de bajo nivel, pero
   queda encapsulada en la biblioteca: la aplicación sigue escribiendo
   `VEC_GET v, i, x`.
4. Los tres algoritmos elegidos cubren vectores, matrices y la interacción entre
   ambos. Mezclas ejercita el acceso secuencial y el ordenamiento; el producto
   de matrices ejercita el recorrido bidimensional; Bareiss ejercita la
   aritmética exacta con signo, el pivoteo y el uso de un vector auxiliar.
5. La medición con instrucciones y con un modelo de referencia independiente
   permite afirmar no solo que el programa termina, sino que produce el
   resultado correcto y con la complejidad esperada.



<!-- 02_descripcion_justificacion.md -->



# 1. El problema

La Tarea 33 pide analizar, diseñar e implementar una **pequeña librería de
gestión de estructuras de datos básicas**: listas (vectores) y matrices. La
librería debe poder ser **importada o incluida por el programador** en sus
aplicaciones, de modo que el **preprocesador** del sistema de procesamiento del
lenguaje la añada y la gestione. Además, se debe probar su funcionamiento con el
**algoritmo de las mezclas** para ordenar datos de una lista y con **otros dos
problemas computacionales** que empleen vectores y matrices.

En el contexto del proyecto DUOX/DUOS, esto significa que la librería no puede
ser una colección de funciones de un lenguaje de alto nivel: debe producir código
para la máquina DUOS, ser incluida mediante las directivas del preprocesador
FLEX/C del repositorio y ejecutarse en el emulador. El programador de una
aplicación debe poder escribir algo como

```
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

VEC_NUEVO v, n
VEC_SET   v, i, x
VEC_MEZCLA v
```

sin conocer los descriptores, las direcciones, los vectores de interrupción ni
las técnicas de acceso indirecto que usa la biblioteca por dentro.

# 2. Objetivos

## 2.1. Objetivo general

Construir una librería de vectores y matrices para la máquina DUOS que se integre
al SPL mediante el preprocesador, con una interfaz clara, comprobación de errores
y algoritmos de prueba, y validarla con un conjunto reproducible de experimentos.

## 2.2. Objetivos específicos

1. Definir el TAD vector y el TAD matriz, su representación en memoria y su
   contrato de operaciones.
2. Implementar la librería en archivos `.inc` incluibles con `#include`, usando
   las directivas del preprocesador para configuración, guardas y modo seguro.
3. Implementar las operaciones básicas de vectores: crear, leer, escribir,
   longitud, push, pop, búsqueda lineal y estado de error.
4. Implementar el algoritmo de mezclas (merge sort) iterativo, estable y con
   contador de comparaciones.
5. Implementar las operaciones básicas de matrices y los productos
   matriz-matriz y matriz-vector.
6. Implementar el determinante por el algoritmo fraccionario de Bareiss con
   pivoteo parcial, usando un vector de permutación para el signo.
7. Escribir tres aplicaciones de prueba que usen la librería sin acceder a su
   representación interna.
8. Diseñar y ejecutar al menos tres escenarios de experimentación, con métricas
   de instrucciones, tiempo y verificación contra un modelo de referencia.
9. Documentar el marco teórico, el diseño, el código, el manual de usuario y
   técnico, y los resultados.

# 3. Alcance y limitaciones

## 3.1. Alcance

La librería cubre:

* Vectores de enteros de 64 bits con capacidad fija y handles.
* Matrices de enteros de 64 bits con dimensiones máximas configurables.
* Operaciones de creación, acceso, modificación, longitud, búsqueda, push/pop.
* Ordenamiento por mezclas.
* Producto matriz-matriz, producto matriz-vector, identidad y traspuesta.
* Determinante por Bareiss (implementado en la aplicación de prueba con las
  operaciones de la librería).
* Impresión de enteros, vectores y matrices sin depender del FPU.
* Detección de errores de handle, índice, capacidad, rango y dimensiones.

## 3.2. Limitaciones deliberadas

| Limitación | Motivo | Consecuencia |
| --- | --- | --- |
| Capacidad fija (`VEC_CAP`) | RAM de 64 KB y ausencia de `malloc` | `push` puede fallar si el vector está lleno. |
| Handles acotados (`VEC_MAX`, `MAT_MAX`) | Tablas estáticas y direcciones conocidas | No se crean estructuras ilimitadas. |
| Una sola hebra | La máquina tiene dos núcleos, pero la librería no es reentrante | Las variables de estado son globales. |
| Enteros de 64 bits | ISA de DUOS | No hay números reales en la biblioteca. |
| Sin recolector de basura | No hay memoria dinámica | El programador reutiliza handles. |
| Bareiss en la aplicación | Es un algoritmo de aplicación, no una operación primitiva | Se demuestra la composición de la librería. |

Estas limitaciones son coherentes con el objetivo académico: se prioriza
entender la representación, el acceso y el costo, no construir una biblioteca
industrial con memoria dinámica.

# 4. Justificación

## 4.1. ¿Por qué una librería y no código repetido en cada aplicación?

Sin la librería, cada aplicación tendría que declarar sus arreglos, calcular
direcciones, validar índices y escribir sus propios ciclos de impresión. Eso
duplica código, multiplica los errores y hace que las aplicaciones sean difíciles
de leer. La librería concentra esas tareas en un solo lugar y ofrece un contrato
estable. Es la misma motivación por la que existen las bibliotecas estándar en
cualquier lenguaje.

## 4.2. ¿Por qué incluirla con el preprocesador?

El preprocesador es la primera etapa del SPL y es el mecanismo natural para
**componer** texto. Al usar `#include`, el programador no necesita enlazar
objetos ni conocer la ruta de las rutinas: el preprocesador inserta la interfaz
y la implementación. Las guardas evitan duplicados y las macros de configuración
permiten adaptar la capacidad y el modo de seguridad. Además, el preprocesador
permite seleccionar el escenario de la aplicación con `-D` (por ejemplo,
`-D N=32` o `-D CASO4`), lo que hace que un mismo fuente genere varias pruebas.

## 4.3. ¿Por qué vectores y matrices?

Son las estructuras básicas de la programación imperativa y aparecen en
prácticamente todos los algoritmos numéricos y de gestión. Los vectores
ejercitan el acceso secuencial y el ordenamiento; las matrices ejercitan el
recorrido bidimensional, el almacenamiento por filas y las dimensiones. Juntas
permiten mostrar la composición de estructuras y el paso de una a otra, como en
el producto matriz-vector y en el vector de permutación de Bareiss.

## 4.4. ¿Por qué el algoritmo de mezclas?

Porque es el algoritmo solicitado explícitamente, es estable, tiene complejidad
`O(n log n)` y se presta para contar comparaciones. La versión iterativa evita la
recursión y demuestra que se puede implementar un algoritmo no trivial usando
solamente las operaciones de la librería y un arreglo auxiliar.

## 4.5. ¿Por qué producto de matrices y determinante?

El producto de matrices es el problema canónico de las matrices: valida
dimensiones, recorre filas y columnas, y produce un resultado fácil de verificar
contra un modelo de referencia. El determinante por Bareiss añade valor porque:

* usa aritmética entera exacta, sin punto flotante;
* requiere pivoteo y, por tanto, comparaciones y intercambios;
* produce valores negativos, lo que obliga a manejar el signo en una máquina
  que almacena 64 bits sin signo;
* usa un vector de permutación, integrando las dos estructuras en un solo
  algoritmo;
* permite probar un caso singular (determinante 0) y un caso que obliga a
  intercambiar filas.

Es, en otras palabras, un problema que no se resuelve con una sola operación
primitiva y que demuestra que la librería sirve para construir algoritmos.

## 4.6. ¿Por qué la máquina DUOS?

Porque es el computador del proyecto y porque sus restricciones son
pedagógicamente valiosas: 64 KB de RAM, palabras de 64 bits, pila de registros y
ausencia de direccionamiento indirecto. Resolver la librería en DUOS obliga a
entender la representación binaria, el formato de instrucciones, la pila de
memoria, las interrupciones y el ensamblador. Una solución en Python o C sería
más corta, pero no demostraría el funcionamiento del SPL ni del hardware.

# 5. Requisitos y trazabilidad

La tabla siguiente relaciona los entregables solicitados con los archivos del
repositorio.

| Entregable | Contenido | Archivo(s) |
| --- | --- | --- |
| a. Marco teórico | Preprocesador, TAD, vectores, matrices, algoritmos, DUOS | `docs/01_marco_teorico.md` y `.pdf` |
| b. Descripción y justificación | Problema, objetivos, alcance, justificación | `docs/02_descripcion_justificacion.md` y `.pdf` |
| c. Diseño | Diagrama de bloques y pseudocódigo concreto | `docs/03_diseno_pseudocodigo.md` y `.pdf` |
| d. Código fuente | Librería, aplicaciones, scripts y pruebas | `src/lib/`, `src/apps/`, `scripts/`, `pruebas/` |
| e. Manual de usuario y técnico | Instalación, API, internos, diagnóstico | `docs/05_manual_usuario_tecnico.md` y `.pdf` |
| f. Experimentación | Cuatro escenarios, tablas, verificación | `docs/06_experimentacion_resultados.md` y `.pdf` |

Requisitos funcionales:

| Código | Requisito | Dónde se cumple |
| --- | --- | --- |
| RF-01 | Incluir la librería con el preprocesador | `#include "ds.h"`, `vector.inc`, `matriz.inc` |
| RF-02 | Crear y gestionar vectores | `VEC_NUEVO`, `VEC_GET`, `VEC_SET`, `VEC_PUSH`, `VEC_POP` |
| RF-03 | Crear y gestionar matrices | `MAT_NUEVO`, `MAT_GET`, `MAT_SET`, `MAT_DIM` |
| RF-04 | Ordenar con mezclas | `VEC_MEZCLA`, `src/apps/mezclas.asm` |
| RF-05 | Producto de matrices y matriz-vector | `MAT_MUL`, `MAT_MULV`, `src/apps/matrices.asm` |
| RF-06 | Determinante con pivoteo | `src/apps/determinante.asm` |
| RF-07 | Detectar errores de uso | `DS_ERR`, `errores.asm`, códigos 1–8 |
| RF-08 | Configurar capacidades y modo | `#define`, `#ifdef DS_SIN_COMPROBACION` |

Requisitos no funcionales:

| Código | Requisito | Evidencia |
| --- | --- | --- |
| RNF-01 | Código legible y comentado | Comentarios en cada archivo |
| RNF-02 | Resultados reproducibles | Generador LCG y tablas fijas |
| RNF-03 | Verificación independiente | `scripts/referencia.py` |
| RNF-04 | Bajo acoplamiento | Aplicaciones usan solo la API pública |
| RNF-05 | Portabilidad del build | `make`, `flex`, `cc`, Python 3 |

# 6. Usuarios y casos de uso

## 6.1. Usuarios

* **Programador de aplicaciones DUOX:** incluye la librería y usa la API.
* **Desarrollador de la biblioteca:** mantiene las rutinas, añade operaciones y
  ejecuta las pruebas.
* **Evaluador académico:** revisa el diseño, el código, los manuales y los
  resultados.

## 6.2. Casos de uso

1. **Ordenar una lista de enteros.** El usuario crea un vector, lo llena, llama
   a `VEC_MEZCLA` y verifica que quedó ordenado.
2. **Multiplicar matrices.** El usuario crea `A`, `B` y `C`, llama a `MAT_MUL`
   y consulta las dimensiones y los elementos de `C`.
3. **Resolver un determinante.** El usuario crea una matriz, la carga desde una
   tabla y ejecuta el algoritmo de Bareiss usando `MAT_GET`, `MAT_SET` y un
   vector de permutación.
4. **Manejar errores.** El usuario intenta acceder a un índice fuera de rango;
   la librería deja `DS_E_INDICE` y no corrompe memoria.

# 7. Metodología de trabajo

El desarrollo se organizó en iteraciones cortas:

1. **Estudio del ISA y del emulador.** Se revisaron `docs/ISA_CPU.md`, el
   ensamblador y los ejemplos existentes (`brun.asm`, `heron.asm`).
2. **Prueba de concepto de acceso indirecto.** Se verificó que el parcheo de un
   operando `LOAD` funciona y que `STORE` escribe 8 bytes en direcciones no
   alineadas.
3. **Núcleo de la biblioteca.** Se implementaron los servicios de validación,
   lectura/escritura y los TAD vector y matriz.
4. **Algoritmos.** Se agregaron mezclas, producto de matrices y la aplicación de
   determinante.
5. **Pruebas.** Se creó un arnés que preprocesa, ensambla, ejecuta y captura
   instrucciones y salida. Cada caso se contrasta con Python.
6. **Documentación.** Se redactaron los seis documentos y se generaron los PDF.

La regla de oro fue **no confiar en la inspección visual**: cada resultado se
compara con un modelo independiente. Cuando una salida no coincide, se revisa el
diseño antes de tocar el código.

# 8. Criterios de aceptación

Se considera que la tarea está cumplida si:

1. La librería se incluye únicamente con directivas del preprocesador.
2. Las tres aplicaciones se ensamblan y ejecutan en el emulador DUOS.
3. La salida de mezclas está ordenada y el contador de comparaciones es
   coherente con `O(n log n)`.
4. El producto de matrices coincide con el modelo de referencia en los cuatro
   escenarios (incluido el no cuadrado).
5. El determinante coincide en los cinco escenarios, incluidos el pivoteo y la
   matriz singular.
6. Los errores de uso se detectan con el código correcto.
7. Los 14 casos de la batería terminan con `verificación = OK`.
8. Los documentos a–f existen y son coherentes entre sí.

# 9. Organización de la entrega

```
Tarea-33/
├── README.md
├── Makefile
├── docs/                     documentos y PDF
├── src/
│   ├── lib/                  ds.h, chk.inc, io.inc, vector.inc, matriz.inc
│   └── apps/                 mezclas, matrices, determinante, errores, humo
│       └── datos/            tablas de matrices para determinante
├── scripts/                  correr.py, experimentos.py, referencia.py
├── pruebas/resultados/       salidas, CSV y verificación
└── build/                    artefactos generados (no se versiona)
```

La entrega separa **fuentes**, **pruebas**, **resultados** y **documentos**. Esa
separación permite reproducir cualquier resultado con un comando y localizar
rápidamente un archivo.



<!-- 03_diseno_pseudocodigo.md -->



# 1. Diagrama de bloques

```
                         APLICACIÓN (.asm)
                                |
                    #include "ds.h"
                    #include "vector.inc"
                    #include "matriz.inc"
                                |
                                v
                 +------------------------------+
                 |       PREPROCESADOR          |
                 |  FLEX + C  (pp)              |
                 |  - resuelve #include         |
                 |  - aplica #define / #ifdef   |
                 |  - deja texto sin directivas |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 |       ENSAMBLADOR DUOX       |
                 |  - expande .MACRO            |
                 |  - resuelve etiquetas        |
                 |  - genera .hex y .lst        |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 |      EMULADOR DUOS           |
                 |  RAM 64 KB, TOS/NOS/SP/BP    |
                 |  INT/IRET, dos núcleos       |
                 +------------------------------+
                                |
                                v
                         SALIDA POR CONSOLA
```

Dentro de la librería:

```
                         DS_INSTALAR
                              |
        +---------------------+---------------------+
        |                     |                     |
   V_DS_CHK              V_DS_VEC / VALG      V_DS_MAT / MALG
   validación            vectores             matrices
   lectura/escritura     mezcla, impresión    producto, traspuesta
        |                     |                     |
        +---------------------+---------------------+
                              |
                         V_DS_IO
                    impresión de enteros
```

# 2. Mapa de memoria

| Zona | Rango | Uso |
| --- | --- | --- |
| Vectores del sistema | `0x0000–0x0078` | teclado, print, FPU, librería mate |
| Servicios DUOXDS | `0x0040–0x0068` | vectores 8–13: `INT` |
| Programa | `0x1000–0xEFFF` | código, tablas y datos de DUOXDS |
| Pilas | `0xF000–0xFFFF` | pila del núcleo 0 y del núcleo 1 |

Distribución interna de DUOXDS (valores por defecto):

| Símbolo | Palabras | Bytes | Contenido |
| --- | --- | --- | --- |
| `DS_VEC_TAB` | 32 | 256 | 8 descriptores × 4 palabras |
| `DS_VEC_DAT` | 256 | 2048 | 8 vectores × 32 elementos |
| `DS_MAT_TAB` | 16 | 128 | 4 descriptores × 4 palabras |
| `DS_MAT_DAT` | 256 | 2048 | 4 matrices × 8 × 8 |
| `DS_IO_BUF` | 32 | 256 | dígitos de impresión |
| variables | ~60 | 480 | estado de los servicios |

# 3. Interfaz pública

## 3.1. Vectores

```
VEC_NUEVO    (h, n)          crea el vector h con n elementos en cero
VEC_LEN      (h, d)          d <- longitud
VEC_GET      (h, i, d)       d <- h[i]
VEC_SET      (h, i, x)       h[i] <- x
VEC_PUSH     (h, x)          agrega x al final
VEC_POP      (h, d)          d <- último; longitud--
VEC_BUSCAR   (h, x, d)       d <- índice de x, o -1
VEC_ESTADO   (d)             d <- último código de error
VEC_COMPARACIONES (d)        d <- comparaciones de la última mezcla
VEC_MEZCLA   (h)             ordena con mezclas
VEC_IMPRIMIR (h)             imprime [a, b, ...]
```

## 3.2. Matrices

```
MAT_NUEVO    (h, f, c)       crea la matriz h de f × c en cero
MAT_GET      (h, i, j, d)    d <- h[i][j]
MAT_SET      (h, i, j, x)    h[i][j] <- x
MAT_DIM      (h, df, dc)     df, dc <- filas y columnas
MAT_CARGA    (h, src)        copia f*c palabras desde src
MAT_ESTADO   (d)             d <- último código de error
MAT_MUL      (a, b, c)       c <- a * b
MAT_MULV     (a, v, r)       r <- a * v
MAT_IDENT    (h)             h <- identidad
MAT_TRASP    (a, b)          b <- a^T
MAT_IMPRIMIR (h)             imprime [[...]; [...]]
```

## 3.3. Servicios e impresión

```
DS_INSTALAR                  instala los vectores 8–13
DS_RUTINAS                   emite código y datos (una vez, tras HALT)
DS_PRINTI    (x)             imprime entero con signo
DS_PRINTU    (x)             imprime entero sin signo
DS_NL                        salto de línea
DS_PUTC      (x)             imprime un carácter
DS_PRINTS    ("texto")       imprime una cadena
```

# 4. Pseudocódigo concreto

## 4.1. Validación de un handle de vector

```
funcion prep_vector(h):
    si h < 1 o h > VEC_MAX:
        DS_ERR <- DS_E_HANDLE
        retornar falso
    dir0 <- DS_VEC_TAB + (h - 1) * 32
    si MEM[dir0 + 24] = 0:
        DS_ERR <- DS_E_HANDLE
        retornar falso
    DS_ERR <- DS_OK
    retornar verdadero
```

## 4.2. Crear un vector

```
funcion vector_nuevo(h, n):
    si no prep_rango_vector(h):
        retornar
    si n > VEC_CAP:
        DS_ERR <- DS_E_CAPACIDAD
        retornar
    dir0  <- DS_VEC_TAB + (h - 1) * 32
    base  <- DS_VEC_DAT + (h - 1) * VEC_CAP * 8
    MEM[dir0 + 0]  <- base
    MEM[dir0 + 8]  <- n
    MEM[dir0 + 16] <- VEC_CAP
    MEM[dir0 + 24] <- 1
    para i = 0 .. n-1:
        MEM[base + i*8] <- 0
    DS_ERR <- DS_OK
```

## 4.3. Leer y escribir un elemento

```
funcion vector_get(h, i):
    si no prep_vector(h):
        retornar 0
    len  <- MEM[dir0(h) + 8]
    si i >= len:
        DS_ERR <- DS_E_INDICE
        retornar 0
    base <- MEM[dir0(h) + 0]
    dir  <- base + i * 8
    DS_ERR <- DS_OK
    retornar MEM[dir]          // con automodificación: LOAD parcheado

funcion vector_set(h, i, x):
    si no prep_vector(h):
        retornar
    len <- MEM[dir0(h) + 8]
    si i >= len:
        DS_ERR <- DS_E_INDICE
        retornar
    base <- MEM[dir0(h) + 0]
    dir  <- base + i * 8
    MEM[dir] <- x              // STORE parcheado
    DS_ERR <- DS_OK
```

## 4.4. Push y pop

```
funcion vector_push(h, x):
    si no prep_vector(h):
        retornar
    len <- MEM[dir0 + 8]
    cap <- MEM[dir0 + 16]
    si len >= cap:
        DS_ERR <- DS_E_CAPACIDAD
        retornar
    base <- MEM[dir0 + 0]
    MEM[base + len*8] <- x
    MEM[dir0 + 8] <- len + 1
    DS_ERR <- DS_OK

funcion vector_pop(h):
    si no prep_vector(h):
        retornar 0
    len <- MEM[dir0 + 8]
    si len = 0:
        DS_ERR <- DS_E_VACIO
        retornar 0
    base <- MEM[dir0 + 0]
    valor <- MEM[base + (len-1)*8]
    MEM[dir0 + 8] <- len - 1
    DS_ERR <- DS_OK
    retornar valor
```

## 4.5. Búsqueda lineal

```
funcion vector_buscar(h, x):
    si no prep_vector(h):
        retornar -1
    n    <- MEM[dir0 + 8]
    base <- MEM[dir0 + 0]
    para i = 0 .. n-1:
        si MEM[base + i*8] = x:
            DS_ERR <- DS_OK
            retornar i
    DS_ERR <- DS_OK
    retornar -1
```

## 4.6. Mezclas iterativo

```
funcion vector_mezcla(h):
    si no prep_vector(h):
        retornar
    n <- MEM[dir0 + 8]
    si n < 2:
        retornar
    DS_CMP <- 0
    ancho <- 1
    mientras ancho < n:
        l <- 0
        mientras l < n:
            mid <- min(l + ancho, n)
            r   <- min(l + 2*ancho, n)
            i <- l; j <- mid; k <- l
            mientras k < r:
                si i >= mid:
                    AUX[k] <- A[j]; j <- j + 1
                sino si j >= r:
                    AUX[k] <- A[i]; i <- i + 1
                sino:
                    DS_CMP <- DS_CMP + 1
                    si A[i] <= A[j]:
                        AUX[k] <- A[i]; i <- i + 1
                    sino:
                        AUX[k] <- A[j]; j <- j + 1
                k <- k + 1
            para t = l .. r-1:
                A[t] <- AUX[t]
            l <- l + 2*ancho
        ancho <- ancho * 2
```

## 4.7. Crear una matriz y acceder a un elemento

```
funcion matriz_nuevo(h, f, c):
    si no prep_rango_matriz(h):
        retornar
    si f > MAT_FIL o c > MAT_COL:
        DS_ERR <- DS_E_DIMENSION
        retornar
    dir0 <- DS_MAT_TAB + (h - 1) * 32
    base <- DS_MAT_DAT + (h - 1) * MAT_FIL * MAT_COL * 8
    MEM[dir0 + 0]  <- base
    MEM[dir0 + 8]  <- f
    MEM[dir0 + 16] <- c
    MEM[dir0 + 24] <- 1
    para i = 0 .. f*c-1:
        MEM[base + i*8] <- 0
    DS_ERR <- DS_OK

funcion matriz_get(h, i, j):
    si no prep_matriz(h):
        retornar 0
    f <- MEM[dir0 + 8]
    c <- MEM[dir0 + 16]
    si i >= f o j >= c:
        DS_ERR <- DS_E_RANGO
        retornar 0
    base <- MEM[dir0 + 0]
    dir  <- base + (i*c + j) * 8
    DS_ERR <- DS_OK
    retornar MEM[dir]

funcion matriz_set(h, i, j, x):
    si no prep_matriz(h):
        retornar
    f <- MEM[dir0 + 8]
    c <- MEM[dir0 + 16]
    si i >= f o j >= c:
        DS_ERR <- DS_E_RANGO
        retornar
    base <- MEM[dir0 + 0]
    MEM[base + (i*c + j)*8] <- x
    DS_ERR <- DS_OK
```

## 4.8. Producto de matrices

```
funcion matriz_mul(A, B, C):
    (m, k) <- dimensiones(A)
    (k2, n) <- dimensiones(B)
    (m2, n2) <- dimensiones(C)
    si k != k2 o m != m2 o n != n2:
        DS_ERR <- DS_E_DIMENSION
        retornar
    para i = 0 .. m-1:
        para j = 0 .. n-1:
            s <- 0
            para t = 0 .. k-1:
                s <- s + A[i][t] * B[t][j]
            C[i][j] <- s
    DS_ERR <- DS_OK
```

## 4.9. Producto matriz-vector

```
funcion matriz_mulv(A, v, r):
    (m, k) <- dimensiones(A)
    nv <- longitud(v)
    nr <- longitud(r)
    si k != nv o m != nr:
        DS_ERR <- DS_E_DIMENSION
        retornar
    para i = 0 .. m-1:
        s <- 0
        para t = 0 .. k-1:
            s <- s + A[i][t] * v[t]
        r[i] <- s
    DS_ERR <- DS_OK
```

## 4.10. Determinante por Bareiss con pivoteo

```
funcion determinante(A, P):
    n <- filas(A)
    prev <- 1
    para k = 0 .. n-2:
        // pivoteo parcial
        piv  <- k
        maxv <- |A[k][k]|
        para i = k+1 .. n-1:
            si |A[i][k]| > maxv:
                maxv <- |A[i][k]|
                piv  <- i
        si maxv = 0:
            retornar 0
        si piv != k:
            intercambiar filas k y piv de A
            intercambiar P[k] y P[piv]
        pv <- A[k][k]
        para i = k+1 .. n-1:
            x <- A[i][k]
            para j = k+1 .. n-1:
                A[i][j] <- (A[i][j]*pv - x*A[k][j]) / prev
        prev <- pv
    det <- A[n-1][n-1]
    inv <- 0
    para i = 0 .. n-1:
        para j = i+1 .. n-1:
            si P[i] > P[j]:
                inv <- inv + 1
    si inv es impar:
        det <- -det
    retornar det
```

## 4.11. Impresión de un entero sin signo

```
funcion imprimir_entero(x):
    si x = 0:
        emitir '0'
        retornar
    i <- 0
    mientras x > 0:
        d <- x mod 10
        BUF[i] <- '0' + d
        x <- x div 10
        i <- i + 1
    mientras i > 0:
        i <- i - 1
        emitir BUF[i]
```

## 4.12. Impresión con signo

```
funcion imprimir_entero_con_signo(x):
    si bit63(x) = 1:
        emitir '-'
        x <- 2^64 - x
    imprimir_entero(x)
```

## 4.13. Instalación

```
procedimiento DS_INSTALAR:
    MEM[8*8]  <- direccion(ds_vec_servicio)
    MEM[9*8]  <- direccion(ds_valg_servicio)
    MEM[10*8] <- direccion(ds_mat_servicio)
    MEM[11*8] <- direccion(ds_malg_servicio)
    MEM[12*8] <- direccion(ds_io_servicio)
    MEM[13*8] <- direccion(ds_chk_servicio)
    DS_ERR <- 0
    DS_CMP <- 0
```

# 5. Convención de llamada

| Elemento | Convención |
| --- | --- |
| Servicio | `CALL n` = `PUSH n; INT`; retorno con `IRET`. |
| Argumentos | Variables globales `DVI_*`, `DVA_*`, `DMA_*`, `DSI_*`, `DSC_*`. |
| Resultados | `DVI_R`, `DMA_R`, `DMA_RF`, `DMA_RC`, `DSU_VAL`. |
| Error | `DS_ERR` con los códigos de la tabla siguiente. |
| Temporales | `DSU_*` para direcciones; `MS_*`, `MM_*`, `MV_*`, `MT_*` para algoritmos. |

| Código | Nombre | Significado |
| --- | --- | --- |
| 0 | `DS_OK` | Sin error. |
| 1 | `DS_E_HANDLE` | Handle fuera de rango o no creado. |
| 2 | `DS_E_INDICE` | Índice fuera de `[0, len)`. |
| 3 | `DS_E_CAPACIDAD` | El vector no admite más elementos. |
| 4 | `DS_E_DIMENSION` | Dimensiones incompatibles. |
| 5 | `DS_E_VACIO` | `pop` sobre un vector vacío. |
| 6 | `DS_E_RANGO` | Fila o columna fuera de la matriz. |
| 7 | `DS_E_OP` | Operación desconocida. |
| 8 | `DS_E_RUTINA` | Rutina no instalada (reservado). |

# 6. Máquina de estados de un handle

```
        VEC_NUEVO
  LIBRE ----------> USADO
    ^                 |
    |   (reutilización)|
    +-----------------+
         VEC_NUEVO
```

No hay operación `destruir` en la interfaz: un handle se reutiliza llamando de
nuevo a `VEC_NUEVO`, que reinicializa el descriptor y los elementos. Esto evita
fragmentación y mantiene el contrato simple. Si se necesitara liberar, bastaría
poner `usado = 0` y dejar que las comprobaciones rechacen el handle.

# 7. Decisiones de diseño

1. **Handles en lugar de direcciones.** El usuario no manipula punteros.
2. **Descriptores separados de los datos.** Permiten validar y cambiar la
   representación sin tocar la interfaz.
3. **Un vector de servicio por familia.** Menos vectores de interrupción y
   despacho por código de operación.
4. **Automodificación encapsulada.** Solo las rutinas de acceso la usan; la
   aplicación no la ve.
5. **Variables globales de estado.** La máquina es de un solo hilo y las rutinas
   no son reentrantes; se documenta la limitación.
6. **Enteros de 64 bits.** La biblioteca no depende del FPU; la impresión usa
   `DIV` y `MOD`.
7. **Modo seguro por defecto.** El programador puede pedir el modo rápido con
   `DS_SIN_COMPROBACION`.



<!-- 04_codigo_fuente.md -->




# 1. Contenido

Este documento reproduce el código fuente completo de la entrega. Los archivos
también están disponibles, sin formato, en `src/` y `scripts/`. La versión de
cada archivo es la que se compiló para generar los resultados del documento de
experimentación.

| Archivo | Líneas | Descripción |
| --- | ---: | --- |

| `src/lib/ds.h` | 277 | Configuración, API común e instalación |
| `src/lib/chk.inc` | 127 | Servicios internos de validación y acceso |
| `src/lib/io.inc` | 88 | Impresión de enteros |
| `src/lib/vector.inc` | 472 | TAD vector y mezclas |
| `src/lib/matriz.inc` | 478 | TAD matriz y productos |
| `src/apps/humo.asm` | 38 | Prueba mínima |
| `src/apps/mezclas.asm` | 95 | Aplicación de mezclas |
| `src/apps/matrices.asm` | 153 | Aplicación de matrices |
| `src/apps/determinante.asm` | 216 | Aplicación de determinante |
| `src/apps/errores.asm` | 92 | Prueba de errores |
| `src/apps/datos/det3.inc` | 6 | Datos 3×3 |
| `src/apps/datos/det4.inc` | 7 | Datos 4×4 |
| `src/apps/datos/det5.inc` | 8 | Datos 5×5 |
| `src/apps/datos/pivote.inc` | 6 | Datos con pivoteo |
| `src/apps/datos/singular.inc` | 6 | Datos singulares |
| `scripts/correr.py` | 90 | Preprocesa, ensambla y ejecuta |
| `scripts/referencia.py` | 100 | Modelos de referencia |
| `scripts/experimentos.py` | 171 | Batería de experimentos |
| `Makefile` | 32 | Automatización |
| `README.md` | 122 | Guía rápida de la entrega |

# 2. Listados


## `src/lib/ds.h`

Configuración, API común e instalación.

````asm
; =====================================================================
;  ds.h  -  Configuracion comun de la libreria DUOXDS
;           (estructuras de datos basicas para la maquina DUOS)
;
;  La libreria se incorpora con el preprocesador:
;
;      #include "ds.h"
;      #include "vector.inc"
;      #include "matriz.inc"
;
;  El preprocesador resuelve los #include, aplica las guardas y elige
;  la configuracion (#define / #ifdef).  El ensamblador solo ve el
;  texto ya limpio y expande las macros .MACRO de la libreria.
;
;  Configuracion que el programador puede cambiar antes de incluir:
;
;      #define VEC_MAX 8       numero de vectores simultaneos
;      #define VEC_CAP 32      capacidad maxima de cada vector
;      #define MAT_MAX 4       numero de matrices simultaneas
;      #define MAT_FIL 8       filas maximas por matriz
;      #define MAT_COL 8       columnas maximas por matriz
;      #define DS_SIN_COMPROBACION   modo rapido (sin cotas)
;
;  Si DS_SIN_COMPROBACION esta definido, las rutinas se ahorran las
;  comprobaciones de rango.  Es util para medir el costo de la
;  seguridad, pero el programa queda a cargo de no salirse.
; =====================================================================

#ifndef DS_H
#define DS_H

#include "macros.inc"

; ---------------------------------------------------- configuracion
#ifndef VEC_MAX
#define VEC_MAX 8
#endif

#ifndef VEC_CAP
#define VEC_CAP 32
#endif

#ifndef MAT_MAX
#define MAT_MAX 4
#endif

#ifndef MAT_FIL
#define MAT_FIL 8
#endif

#ifndef MAT_COL
#define MAT_COL 8
#endif

; ---------------------------------------------------- codigos de error
.EQU DS_OK,            0
.EQU DS_E_HANDLE,      1     ; handle inexistente o no creado
.EQU DS_E_INDICE,      2     ; indice fuera de [0, longitud)
.EQU DS_E_CAPACIDAD,   3     ; no cabe en la capacidad del vector
.EQU DS_E_DIMENSION,   4     ; dimensiones incompatibles
.EQU DS_E_VACIO,       5     ; operacion sobre estructura vacia
.EQU DS_E_RANGO,       6     ; fila/columna fuera de la matriz
.EQU DS_E_OP,          7     ; operacion desconocida en el servicio
.EQU DS_E_RUTINA,      8     ; rutina de servicio no instalada

; ---------------------------------------------------- vectores de servicio
; 8-15 y 30-31 estan libres para el usuario (docs/ISA_CPU.md).
.EQU V_DS_VEC,   8       ; operaciones de vector
.EQU V_DS_VALG,  9       ; algoritmos de vector (mezcla, impresion)
.EQU V_DS_MAT,  10       ; operaciones de matriz
.EQU V_DS_MALG, 11       ; algoritmos de matriz (producto, etc.)
.EQU V_DS_IO,   12       ; impresion de enteros y cadenas
.EQU V_DS_CHK,  13       ; servicios internos de memoria y validacion

; ---------------------------------------------------- operaciones
; Servicio V_DS_VEC
.EQU DSV_NUEVO,   1
.EQU DSV_GET,     2
.EQU DSV_SET,     3
.EQU DSV_LEN,     4
.EQU DSV_PUSH,    5
.EQU DSV_POP,     6
.EQU DSV_ESTADO,  7
.EQU DSV_BUSCAR,  8
.EQU DSV_CMP,     9

; Servicio V_DS_VALG
.EQU DSA_MEZCLA,  1
.EQU DSA_IMPRIMIR, 2

; Servicio V_DS_MAT
.EQU DSM_NUEVO,   1
.EQU DSM_GET,     2
.EQU DSM_SET,     3
.EQU DSM_DIM,     4
.EQU DSM_CARGA,   5
.EQU DSM_ESTADO,  6

; Servicio V_DS_MALG
.EQU DMA_MUL,     1
.EQU DMA_MULV,    2
.EQU DMA_IDENT,   3
.EQU DMA_TRASP,   4
.EQU DMA_IMPRIMIR, 5

; Servicio V_DS_IO
.EQU DSI_PRINTI,  1
.EQU DSI_PRINTU,  2
.EQU DSI_NL,      3
.EQU DSI_CHAR,    4

; Servicio interno V_DS_CHK
.EQU DSC_PREP_V,  1
.EQU DSC_PREP_M,  2
.EQU DSC_RANGO_V, 3
.EQU DSC_RANGO_M, 4
.EQU DSC_LEE,     5
.EQU DSC_ESCRIBE, 6

; ---------------------------------------------------- instalacion
;  DS_INSTALAR debe ejecutarse una vez al comienzo del programa.
.MACRO DS_INSTALAR
    VECTOR V_DS_VEC,  ds_vec_servicio
    VECTOR V_DS_VALG, ds_valg_servicio
    VECTOR V_DS_MAT,  ds_mat_servicio
    VECTOR V_DS_MALG, ds_malg_servicio
    VECTOR V_DS_IO,   ds_io_servicio
    VECTOR V_DS_CHK,  ds_chk_servicio
    SET DS_ERR, DS_OK
    SET DS_CMP, 0
.ENDM

; ---------------------------------------------------- llamadas internas
;  Las macros CALL de macros.inc usan la tabla de vectores.  Estas
;  ayudas dejan el codigo de las rutinas mas legible.
.MACRO DS_PREP_V
    SET DSC_OP, DSC_PREP_V
    CALL V_DS_CHK
.ENDM

.MACRO DS_PREP_M
    SET DSC_OP, DSC_PREP_M
    CALL V_DS_CHK
.ENDM

.MACRO DS_RANGO_V
    SET DSC_OP, DSC_RANGO_V
    CALL V_DS_CHK
.ENDM

.MACRO DS_RANGO_M
    SET DSC_OP, DSC_RANGO_M
    CALL V_DS_CHK
.ENDM

.MACRO DS_LEE
    SET DSC_OP, DSC_LEE
    CALL V_DS_CHK
.ENDM

.MACRO DS_ESCRIBE
    SET DSC_OP, DSC_ESCRIBE
    CALL V_DS_CHK
.ENDM

; ---------------------------------------------------- impresion
.MACRO DS_PRINTI x
    SET DSI_OP, DSI_PRINTI
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_PRINTU x
    SET DSI_OP, DSI_PRINTU
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_NL
    SET DSI_OP, DSI_NL
    CALL V_DS_IO
.ENDM

.MACRO DS_PUTC x
    SET DSI_OP, DSI_CHAR
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_PRINTS texto
    PRINTS \texto
.ENDM

; ---------------------------------------------------- valor absoluto
;  d <- |a| para enteros de 64 bits en complemento a dos.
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

; ---------------------------------------------------- producto con signo
;  La memoria de DUOS guarda 64 bits sin signo; para operar con enteros
;  con signo hay que separar signo y magnitud.  d <- a * b.
.MACRO DS_SMUL d, a, b
    SHRI DSI_S1, \a, 63
    SHRI DSI_S2, \b, 63
    LOAD DSI_S1
    LOAD DSI_S2
    XOR
    STORE DSI_SS
    DS_ABS DSI_AA, \a
    DS_ABS DSI_BB, \b
    MULM DSI_QQ, DSI_AA, DSI_BB
    JEQI DSI_SS, 0, %%positivo
    RSUBI DSI_QQ, 0, DSI_QQ
%%positivo:
    MOV \d, DSI_QQ
.ENDM

; ---------------------------------------------------- division con signo
;  d <- a / b (truncada hacia cero; b != 0).  Las divisiones de Bareiss
;  son exactas, asi que el truncamiento no altera el resultado.
.MACRO DS_SDIV d, a, b
    SHRI DSI_S1, \a, 63
    SHRI DSI_S2, \b, 63
    LOAD DSI_S1
    LOAD DSI_S2
    XOR
    STORE DSI_SS
    DS_ABS DSI_AA, \a
    DS_ABS DSI_BB, \b
    DIVM DSI_QQ, DSI_AA, DSI_BB
    JEQI DSI_SS, 0, %%positivo
    RSUBI DSI_QQ, 0, DSI_QQ
%%positivo:
    MOV \d, DSI_QQ
.ENDM

; ---------------------------------------------------- datos comunes
.MACRO DS_DATOS
    .VAR DS_ERR, DS_CMP
    ; vector
    .VAR DVI_OP, DVI_H, DVI_I, DVI_N, DVI_X, DVI_R
    ; vector: algoritmos
    .VAR DVA_OP, DVA_H, DVA_I, DVA_R
    ; matriz
    .VAR DMA_OP, DMA_H, DMA_F, DMA_C, DMA_I, DMA_J, DMA_X, DMA_R
    .VAR DMA_HA, DMA_HB, DMA_HC, DMA_HV, DMA_HR
    .VAR DMA_RF, DMA_RC, DMA_SRC
    ; IO
    .VAR DSI_OP, DSI_VAL, DSI_I, DSI_DIG, DSI_DIR, DSI_TMP, DSI_SIG, DSI_ABS_S
    .VAR DSI_S1, DSI_S2, DSI_SS, DSI_AA, DSI_BB, DSI_QQ
    ; servicios internos
    .VAR DSC_OP, DSC_DIR, DSC_VAL
    .VAR DSU_DIR0, DSU_DIR, DSU_VAL, DSU_BASE, DSU_I, DSU_J
.ENDM

;  DS_RUTINAS emite UNA vez, despues del HALT, el codigo y los datos
;  de la biblioteca.  Debe ir despues de DS_INSTALAR en el programa.
.MACRO DS_RUTINAS
    VEC_RUTINAS
    MAT_RUTINAS
    CHK_RUTINAS
    IO_RUTINAS
    DS_DATOS
.ENDM

#include "chk.inc"
#include "io.inc"

#endif

````


## `src/lib/chk.inc`

Servicios internos de validación y acceso.

````asm
; =====================================================================
;  chk.inc  -  Servicios internos de la libreria DUOXDS
;
;  Un solo vector (V_DS_CHK) concentra las operaciones de bajo nivel:
;
;      DSC_PREP_V    valida handle de vector y deja DSU_DIR0
;      DSC_PREP_M    valida handle de matriz y deja DSU_DIR0
;      DSC_RANGO_V   valida solo el rango del handle de vector
;      DSC_RANGO_M   valida solo el rango del handle de matriz
;      DSC_LEE       DSU_VAL <- MEM[DSU_DIR]
;      DSC_ESCRIBE   MEM[DSU_DIR] <- DSU_VAL
;
;  La lectura/escritura indirecta se hace parcheando el operando de una
;  instruccion LOAD/STORE (el ISA de DUOS no tiene modo indirecto).
; =====================================================================

#ifndef CHK_INC
#define CHK_INC

#include "ds.h"

.MACRO CHK_RUTINAS

ds_chk_servicio:
    JEQI DSC_OP, DSC_PREP_V,  dsc_prep_v
    JEQI DSC_OP, DSC_PREP_M,  dsc_prep_m
    JEQI DSC_OP, DSC_RANGO_V, dsc_rango_v
    JEQI DSC_OP, DSC_RANGO_M, dsc_rango_m
    JEQI DSC_OP, DSC_LEE,     dsc_lee
    JEQI DSC_OP, DSC_ESCRIBE, dsc_escribe
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- validar vector
dsc_rango_v:
#ifndef DS_SIN_COMPROBACION
    JGEI DVI_H, 1, dsc_rv_alto
    JMP dsc_err_handle
dsc_rv_alto:
    JGTI DVI_H, VEC_MAX, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

dsc_prep_v:
    ; rango del handle
    JGEI DVI_H, 1, dsc_pv_alto
    JMP dsc_err_handle
dsc_pv_alto:
#ifndef DS_SIN_COMPROBACION
    JGTI DVI_H, VEC_MAX, dsc_err_handle
#endif
    SUBI DSU_DIR0, DVI_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_VEC_TAB
#ifndef DS_SIN_COMPROBACION
    ADDI DSU_DIR, DSU_DIR0, 24      ; campo usado
    LOAD DSU_DIR
    STORE dsc_pv_ld+1
dsc_pv_ld:
    LOAD 0
    STORE DSU_VAL
    JEQI DSU_VAL, 0, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- validar matriz
dsc_rango_m:
#ifndef DS_SIN_COMPROBACION
    JGEI DMA_H, 1, dsc_rm_alto
    JMP dsc_err_handle
dsc_rm_alto:
    JGTI DMA_H, MAT_MAX, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

dsc_prep_m:
    JGEI DMA_H, 1, dsc_pm_alto
    JMP dsc_err_handle
dsc_pm_alto:
#ifndef DS_SIN_COMPROBACION
    JGTI DMA_H, MAT_MAX, dsc_err_handle
#endif
    SUBI DSU_DIR0, DMA_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_MAT_TAB
#ifndef DS_SIN_COMPROBACION
    ADDI DSU_DIR, DSU_DIR0, 24
    LOAD DSU_DIR
    STORE dsc_pm_ld+1
dsc_pm_ld:
    LOAD 0
    STORE DSU_VAL
    JEQI DSU_VAL, 0, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- leer palabra
dsc_lee:
    LOAD DSU_DIR
    STORE dsc_lee_sitio+1
dsc_lee_sitio:
    LOAD 0
    STORE DSU_VAL
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- escribir palabra
dsc_escribe:
    LOAD DSU_DIR
    STORE dsc_esc_sitio+1
    LOAD DSU_VAL
dsc_esc_sitio:
    STORE 0
    SET DS_ERR, DS_OK
    IRET

dsc_err_handle:
    SET DS_ERR, DS_E_HANDLE
    IRET

.ENDM

#endif

````


## `src/lib/io.inc`

Impresión de enteros.

````asm
; =====================================================================
;  io.inc  -  Impresion de enteros para DUOXDS
;
;  Se evita depender del FPU: los digitos se obtienen con DIV/MOD y se
;  guardan en una pequena zona de memoria; luego se emiten en orden
;  inverso con OUT.  La lectura del buffer usa el mismo mecanismo de
;  parcheo de operandos que el resto de la libreria.
; =====================================================================

#ifndef IO_INC
#define IO_INC

#include "ds.h"

.MACRO IO_RUTINAS

ds_io_servicio:
    JEQI DSI_OP, DSI_PRINTI, dsio_printi
    JEQI DSI_OP, DSI_PRINTU, dsio_printu
    JEQI DSI_OP, DSI_NL,     dsio_nl
    JEQI DSI_OP, DSI_CHAR,   dsio_char
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- entero con signo
dsio_printi:
    SHRI DSI_SIG, DSI_VAL, 63
    JEQI DSI_SIG, 0, dsio_printu
    PUSH 45                       ; '-'
    OUT
    RSUBI DSI_VAL, UNOS64, DSI_VAL
    ADDI DSI_VAL, DSI_VAL, 1
    JMP dsio_printu

; ---------------------------------------------------- entero sin signo
dsio_printu:
    JEQI DSI_VAL, 0, dsio_cero
    SET DSI_I, 0
dsio_digito:
    MODI DSI_DIG, DSI_VAL, 10
    ADDI DSI_DIG, DSI_DIG, 48
    MULI DSI_DIR, DSI_I, 8
    ADDI DSI_DIR, DSI_DIR, DS_IO_BUF
    LOAD DSI_DIR
    STORE dsio_st+1
    LOAD DSI_DIG
dsio_st:
    STORE 0
    DIVI DSI_VAL, DSI_VAL, 10
    ADDI DSI_I, DSI_I, 1
    JNEI DSI_VAL, 0, dsio_digito
dsio_emite:
    JEQI DSI_I, 0, dsio_fin
    SUBI DSI_I, DSI_I, 1
    MULI DSI_DIR, DSI_I, 8
    ADDI DSI_DIR, DSI_DIR, DS_IO_BUF
    LOAD DSI_DIR
    STORE dsio_ld+1
dsio_ld:
    LOAD 0
    OUT
    JMP dsio_emite
dsio_cero:
    PUSH 48
    OUT
dsio_fin:
    IRET

; ---------------------------------------------------- salto de linea
dsio_nl:
    PUSH 10
    OUT
    IRET

; ---------------------------------------------------- un caracter
dsio_char:
    LOAD DSI_VAL
    OUT
    IRET

; ---------------------------------------------------- datos
DS_IO_BUF:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

.ENDM

#endif

````


## `src/lib/vector.inc`

TAD vector y mezclas.

````asm
; =====================================================================
;  vector.inc  -  Vectores (listas) de enteros de 64 bits para DUOS
;
;  Modelo: handles (1..VEC_MAX).  Cada handle tiene un descriptor en
;  DS_VEC_TAB con cuatro palabras:
;
;      +0  base    direccion del primer elemento en DS_VEC_DAT
;      +8  len     numero de elementos usados
;      +16 cap     capacidad (VEC_CAP)
;      +24 usado   0 = libre, 1 = creado
;
;  Los elementos viven en una zona estatica, uno por palabra de 64
;  bits.  Como el ISA no tiene direccionamiento indirecto, las rutinas
;  que calculan una direccion en tiempo de ejecucion parchean el
;  operando de una instruccion LOAD/STORE (automodificacion).  Es el
;  mismo recurso que usan los ensambladores para los punteros.
;
;  API (todas las variables son etiquetas .VAR, no literales):
;
;      VEC_NUEVO    h, n          crea el vector h con n elementos en 0
;      VEC_LEN      h, d          d <- longitud
;      VEC_GET      h, i, d       d <- h[i]
;      VEC_SET      h, i, x       h[i] <- x
;      VEC_PUSH     h, x          agrega x al final
;      VEC_POP      h, d          d <- ultimo y lo elimina
;      VEC_BUSCAR   h, x, d       d <- indice de x, o -1
;      VEC_ESTADO   d             d <- ultimo codigo de error
;      VEC_COMPARACIONES d        d <- comparaciones de la ultima mezcla
;      VEC_MEZCLA   h             ordena con el algoritmo de mezclas
;      VEC_IMPRIMIR h             imprime [a, b, ...]
; =====================================================================

#ifndef VECTOR_INC
#define VECTOR_INC

#include "ds.h"

; ---------------------------------------------------- API publica
.MACRO VEC_NUEVO h, n
    SET DVI_OP, DSV_NUEVO
    MOV DVI_H, \h
    MOV DVI_N, \n
    CALL V_DS_VEC
.ENDM

.MACRO VEC_LEN h, d
    SET DVI_OP, DSV_LEN
    MOV DVI_H, \h
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_GET h, i, d
    SET DVI_OP, DSV_GET
    MOV DVI_H, \h
    MOV DVI_I, \i
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_SET h, i, x
    SET DVI_OP, DSV_SET
    MOV DVI_H, \h
    MOV DVI_I, \i
    MOV DVI_X, \x
    CALL V_DS_VEC
.ENDM

.MACRO VEC_PUSH h, x
    SET DVI_OP, DSV_PUSH
    MOV DVI_H, \h
    MOV DVI_X, \x
    CALL V_DS_VEC
.ENDM

.MACRO VEC_POP h, d
    SET DVI_OP, DSV_POP
    MOV DVI_H, \h
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_BUSCAR h, x, d
    SET DVI_OP, DSV_BUSCAR
    MOV DVI_H, \h
    MOV DVI_X, \x
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_ESTADO d
    SET DVI_OP, DSV_ESTADO
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_COMPARACIONES d
    SET DVI_OP, DSV_CMP
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_MEZCLA h
    SET DVA_OP, DSA_MEZCLA
    MOV DVA_H, \h
    CALL V_DS_VALG
.ENDM

.MACRO VEC_IMPRIMIR h
    SET DVA_OP, DSA_IMPRIMIR
    MOV DVA_H, \h
    CALL V_DS_VALG
.ENDM

; ---------------------------------------------------- implementacion
;  VEC_RUTINAS se expande una sola vez, despues del HALT.
.MACRO VEC_RUTINAS

; ============================ servicio de vectores (V_DS_VEC)
ds_vec_servicio:
    JEQI DVI_OP, DSV_NUEVO,   dsv_nuevo
    JEQI DVI_OP, DSV_GET,     dsv_get
    JEQI DVI_OP, DSV_SET,     dsv_set
    JEQI DVI_OP, DSV_LEN,     dsv_len
    JEQI DVI_OP, DSV_PUSH,    dsv_push
    JEQI DVI_OP, DSV_POP,     dsv_pop
    JEQI DVI_OP, DSV_ESTADO,  dsv_estado
    JEQI DVI_OP, DSV_BUSCAR,  dsv_buscar
    JEQI DVI_OP, DSV_CMP,     dsv_cmp
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- crear
;  DVI_H = handle, DVI_N = longitud inicial
dsv_nuevo:
    DS_RANGO_V                    ; valida 1 <= h <= VEC_MAX
    JEQI DS_ERR, DS_OK, dsv_nuevo_rango
    JMP dsv_fin
dsv_nuevo_rango:
    JGTI DVI_N, VEC_CAP, dsv_err_cap
    ; descriptor: dir0 = DS_VEC_TAB + (h-1)*32
    SUBI DSU_DIR0, DVI_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_VEC_TAB
    ; base = DS_VEC_DAT + (h-1)*VEC_CAP*8
    SUBI DSU_BASE, DVI_H, 1
    MULI DSU_BASE, DSU_BASE, VEC_CAP*8
    ADDI DSU_BASE, DSU_BASE, DS_VEC_DAT
    ; campo base
    MOV DSU_DIR, DSU_DIR0
    MOV DSU_VAL, DSU_BASE
    DS_ESCRIBE
    ; campo len
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DVI_N
    DS_ESCRIBE
    ; campo cap
    ADDI DSU_DIR, DSU_DIR0, 16
    SET DSU_VAL, VEC_CAP
    DS_ESCRIBE
    ; campo usado
    ADDI DSU_DIR, DSU_DIR0, 24
    SET DSU_VAL, 1
    DS_ESCRIBE
    ; elementos a cero
    SET DSU_I, 0
dsv_nuevo_cero:
    JGE DSU_I, DVI_N, dsv_nuevo_listo
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    SET DSU_VAL, 0
    DS_ESCRIBE
    ADDI DSU_I, DSU_I, 1
    JMP dsv_nuevo_cero
dsv_nuevo_listo:
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- leer h[i]
dsv_get:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; len
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_indice
    MOV DSU_DIR, DSU_DIR0          ; base
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- escribir h[i]
dsv_set:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_indice
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DVI_X
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- longitud
dsv_len:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- push
dsv_push:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; len
    DS_LEE
    MOV DVI_I, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16     ; cap
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_cap
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; h[len] = x
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DVI_X
    DS_ESCRIBE
    ; len = len + 1
    ADDI DSU_DIR, DSU_DIR0, 8
    ADDI DSU_VAL, DVI_I, 1
    DS_ESCRIBE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- pop
dsv_pop:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JEQI DSU_VAL, 0, dsv_err_vacio
    MOV DVI_I, DSU_VAL
    SUBI DVI_I, DVI_I, 1
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; leer h[len-1]
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DVI_R, DSU_VAL
    ; len = len - 1
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DVI_I
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- estado
dsv_estado:
    MOV DVI_R, DS_ERR
    JMP dsv_fin

; ---------------------------------------------------- busqueda lineal
dsv_buscar:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DVI_N, DSU_VAL
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    SET DSU_I, 0
dsv_buscar_ciclo:
    JGE DSU_I, DVI_N, dsv_buscar_no
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    JEQ DSU_VAL, DVI_X, dsv_buscar_si
    ADDI DSU_I, DSU_I, 1
    JMP dsv_buscar_ciclo
dsv_buscar_si:
    MOV DVI_R, DSU_I
    SET DS_ERR, DS_OK
    JMP dsv_fin
dsv_buscar_no:
    SET DVI_R, -1
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- comparaciones
dsv_cmp:
    MOV DVI_R, DS_CMP
    JMP dsv_fin

; ---------------------------------------------------- errores
dsv_err_handle:
    SET DS_ERR, DS_E_HANDLE
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_indice:
    SET DS_ERR, DS_E_INDICE
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_cap:
    SET DS_ERR, DS_E_CAPACIDAD
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_vacio:
    SET DS_ERR, DS_E_VACIO
    SET DVI_R, 0
    JMP dsv_fin
dsv_fin:
    IRET

; ============================ algoritmos de vector (V_DS_VALG)
ds_valg_servicio:
    JEQI DVA_OP, DSA_MEZCLA,   dsv_mezcla
    JEQI DVA_OP, DSA_IMPRIMIR, dsv_imprimir
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- mezcla (merge sort)
;  Ordenamiento estable iterativo (bottom-up):
;    para ancho = 1, 2, 4, ... < n
;      para cada bloque [l, r) de 2*ancho
;        mezclar [l, mid) y [mid, r) en MS_AUX
;        copiar MS_AUX[l..r) de vuelta al vector
;  Las comparaciones se cuentan en DS_CMP.
dsv_mezcla:
    VEC_LEN DVA_H, MS_N
    SET DS_CMP, 0
    JLTI MS_N, 2, dsv_mezcla_fin
    SET MS_W, 1
dsv_ms_ancho:
    JGE MS_W, MS_N, dsv_mezcla_fin
    SET MS_L, 0
dsv_ms_bloque:
    JGE MS_L, MS_N, dsv_ms_sig_ancho
    ; mid = min(l + w, n)
    ADDM MS_MID, MS_L, MS_W
    JLE MS_MID, MS_N, dsv_ms_mid_ok
    MOV MS_MID, MS_N
dsv_ms_mid_ok:
    ; r = min(l + 2w, n)
    MULI MS_TMP, MS_W, 2
    ADDM MS_R, MS_L, MS_TMP
    JLE MS_R, MS_N, dsv_ms_r_ok
    MOV MS_R, MS_N
dsv_ms_r_ok:
    MOV MS_I, MS_L
    MOV MS_J, MS_MID
    MOV MS_K, MS_L
dsv_ms_mezcla:
    JGE MS_K, MS_R, dsv_ms_copia
    JGE MS_I, MS_MID, dsv_ms_toma_j
    JGE MS_J, MS_R, dsv_ms_toma_i
    VEC_GET DVA_H, MS_I, MS_A
    VEC_GET DVA_H, MS_J, MS_B
    ADDI DS_CMP, DS_CMP, 1
    JLE MS_A, MS_B, dsv_ms_toma_i
    JMP dsv_ms_toma_j
dsv_ms_toma_i:
    VEC_GET DVA_H, MS_I, MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_ms_guarda
dsv_ms_toma_j:
    VEC_GET DVA_H, MS_J, MS_TMPVAL
    ADDI MS_J, MS_J, 1
dsv_ms_guarda:
    ; MS_AUX[k] = valor
    MULI MS_TMP, MS_K, 8
    ADDI MS_TMP, MS_TMP, MS_AUX
    LOAD MS_TMP
    STORE dsv_ms_aux_st+1
    LOAD MS_TMPVAL
dsv_ms_aux_st:
    STORE 0
    ADDI MS_K, MS_K, 1
    JMP dsv_ms_mezcla
dsv_ms_copia:
    ; copiar MS_AUX[l..r) al vector
    MOV MS_I, MS_L
dsv_ms_copia_ciclo:
    JGE MS_I, MS_R, dsv_ms_copia_fin
    MULI MS_TMP, MS_I, 8
    ADDI MS_TMP, MS_TMP, MS_AUX
    LOAD MS_TMP
    STORE dsv_ms_aux_ld+1
dsv_ms_aux_ld:
    LOAD 0
    STORE MS_TMPVAL
    VEC_SET DVA_H, MS_I, MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_ms_copia_ciclo
dsv_ms_copia_fin:
    MULI MS_TMP, MS_W, 2
    ADDM MS_L, MS_L, MS_TMP
    JMP dsv_ms_bloque
dsv_ms_sig_ancho:
    MULI MS_W, MS_W, 2
    JMP dsv_ms_ancho
dsv_mezcla_fin:
    IRET

; ---------------------------------------------------- imprimir vector
dsv_imprimir:
    MOV MS_H, DVA_H
    VEC_LEN MS_H, MS_N
    PRINTS "["
    SET MS_I, 0
dsv_imp_ciclo:
    JGE MS_I, MS_N, dsv_imp_fin
    JEQI MS_I, 0, dsv_imp_sin_coma
    PRINTS ", "
dsv_imp_sin_coma:
    VEC_GET MS_H, MS_I, MS_TMPVAL
    DS_PRINTI MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_imp_ciclo
dsv_imp_fin:
    PRINTS "]"
    IRET

; ---------------------------------------------------- datos
DS_VEC_TAB:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
DS_VEC_DAT:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

; estado del algoritmo de mezcla
.VAR MS_H, MS_N, MS_W, MS_L, MS_MID, MS_R, MS_I, MS_J, MS_K
.VAR MS_A, MS_B, MS_TMPVAL, MS_TMP
MS_AUX:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

.ENDM

#endif

````


## `src/lib/matriz.inc`

TAD matriz y productos.

````asm
; =====================================================================
;  matriz.inc  -  Matrices de enteros de 64 bits para DUOS
;
;  Descriptor (DS_MAT_TAB), cuatro palabras por handle:
;
;      +0  base    direccion de la matriz en DS_MAT_DAT (fila mayor)
;      +8  fil     numero de filas
;      +16 col     numero de columnas
;      +24 usado   0 = libre, 1 = creada
;
;  Los elementos se guardan por filas: A[i][j] esta en
;  base + (i*col + j)*8.
;
;  API (los argumentos son variables .VAR):
;
;      MAT_NUEVO    h, f, c       crea h como matriz f x c en cero
;      MAT_GET      h, i, j, d    d <- h[i][j]
;      MAT_SET      h, i, j, x    h[i][j] <- x
;      MAT_DIM      h, df, dc     df, dc <- filas y columnas
;      MAT_CARGA    h, src        copia fil*col palabras desde src
;      MAT_ESTADO   d             d <- ultimo codigo de error
;      MAT_MUL      a, b, c       c <- a * b   (c ya creada)
;      MAT_MULV     a, v, r       r <- a * v   (r ya creado)
;      MAT_IDENT    h             h <- identidad
;      MAT_TRASP    a, b          b <- a^T     (b ya creada)
;      MAT_IMPRIMIR h             imprime la matriz
; =====================================================================

#ifndef MATRIZ_INC
#define MATRIZ_INC

#include "vector.inc"

; ---------------------------------------------------- API publica
.MACRO MAT_NUEVO h, f, c
    SET DMA_OP, DSM_NUEVO
    MOV DMA_H, \h
    MOV DMA_F, \f
    MOV DMA_C, \c
    CALL V_DS_MAT
.ENDM

.MACRO MAT_GET h, i, j, d
    SET DMA_OP, DSM_GET
    MOV DMA_H, \h
    MOV DMA_I, \i
    MOV DMA_J, \j
    CALL V_DS_MAT
    MOV \d, DMA_R
.ENDM

.MACRO MAT_SET h, i, j, x
    SET DMA_OP, DSM_SET
    MOV DMA_H, \h
    MOV DMA_I, \i
    MOV DMA_J, \j
    MOV DMA_X, \x
    CALL V_DS_MAT
.ENDM

.MACRO MAT_DIM h, df, dc
    SET DMA_OP, DSM_DIM
    MOV DMA_H, \h
    CALL V_DS_MAT
    MOV \df, DMA_RF
    MOV \dc, DMA_RC
.ENDM

.MACRO MAT_CARGA h, src
    SET DMA_OP, DSM_CARGA
    MOV DMA_H, \h
    MOV DMA_SRC, \src
    CALL V_DS_MAT
.ENDM

.MACRO MAT_ESTADO d
    SET DMA_OP, DSM_ESTADO
    CALL V_DS_MAT
    MOV \d, DMA_R
.ENDM

.MACRO MAT_MUL a, b, c
    SET DMA_OP, DMA_MUL
    MOV DMA_HA, \a
    MOV DMA_HB, \b
    MOV DMA_HC, \c
    CALL V_DS_MALG
.ENDM

.MACRO MAT_MULV a, v, r
    SET DMA_OP, DMA_MULV
    MOV DMA_HA, \a
    MOV DMA_HV, \v
    MOV DMA_HR, \r
    CALL V_DS_MALG
.ENDM

.MACRO MAT_IDENT h
    SET DMA_OP, DMA_IDENT
    MOV DMA_H, \h
    CALL V_DS_MALG
.ENDM

.MACRO MAT_TRASP a, b
    SET DMA_OP, DMA_TRASP
    MOV DMA_HA, \a
    MOV DMA_HB, \b
    CALL V_DS_MALG
.ENDM

.MACRO MAT_IMPRIMIR h
    SET DMA_OP, DMA_IMPRIMIR
    MOV DMA_H, \h
    CALL V_DS_MALG
.ENDM

; ---------------------------------------------------- implementacion
.MACRO MAT_RUTINAS

; ============================ servicio de matrices (V_DS_MAT)
ds_mat_servicio:
    JEQI DMA_OP, DSM_NUEVO,  dsm_nuevo
    JEQI DMA_OP, DSM_GET,    dsm_get
    JEQI DMA_OP, DSM_SET,    dsm_set
    JEQI DMA_OP, DSM_DIM,    dsm_dim
    JEQI DMA_OP, DSM_CARGA,  dsm_carga
    JEQI DMA_OP, DSM_ESTADO, dsm_estado
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- crear
dsm_nuevo:
    DS_RANGO_M
    JEQI DS_ERR, DS_OK, dsm_nuevo_rango
    JMP dsm_fin
dsm_nuevo_rango:
    JGTI DMA_F, MAT_FIL, dsm_err_dim
    JGTI DMA_C, MAT_COL, dsm_err_dim
    SUBI DSU_DIR0, DMA_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_MAT_TAB
    ; base
    SUBI DSU_BASE, DMA_H, 1
    MULI DSU_BASE, DSU_BASE, MAT_FIL*MAT_COL*8
    ADDI DSU_BASE, DSU_BASE, DS_MAT_DAT
    MOV DSU_DIR, DSU_DIR0
    MOV DSU_VAL, DSU_BASE
    DS_ESCRIBE
    ; filas
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DMA_F
    DS_ESCRIBE
    ; columnas
    ADDI DSU_DIR, DSU_DIR0, 16
    MOV DSU_VAL, DMA_C
    DS_ESCRIBE
    ; usado
    ADDI DSU_DIR, DSU_DIR0, 24
    SET DSU_VAL, 1
    DS_ESCRIBE
    ; ceros
    MULM DSU_J, DMA_F, DMA_C
    SET DSU_I, 0
dsm_nuevo_cero:
    JGE DSU_I, DSU_J, dsm_nuevo_listo
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    SET DSU_VAL, 0
    DS_ESCRIBE
    ADDI DSU_I, DSU_I, 1
    JMP dsm_nuevo_cero
dsm_nuevo_listo:
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- leer A[i][j]
dsm_get:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; filas
    DS_LEE
    JGE DMA_I, DSU_VAL, dsm_err_rango
    ADDI DSU_DIR, DSU_DIR0, 16     ; columnas
    DS_LEE
    JGE DMA_J, DSU_VAL, dsm_err_rango
    MOV DMA_C, DSU_VAL             ; columnas
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; dir = base + (i*col + j)*8
    MULM DSU_DIR, DMA_I, DMA_C
    ADDM DSU_DIR, DSU_DIR, DMA_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DMA_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- escribir A[i][j]
dsm_set:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JGE DMA_I, DSU_VAL, dsm_err_rango
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    JGE DMA_J, DSU_VAL, dsm_err_rango
    MOV DMA_C, DSU_VAL
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULM DSU_DIR, DMA_I, DMA_C
    ADDM DSU_DIR, DSU_DIR, DMA_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DMA_X
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- dimensiones
dsm_dim:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DMA_RF, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    MOV DMA_RC, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- cargar desde tabla
;  DMA_SRC contiene la direccion de la tabla (fila mayor).
dsm_carga:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV MC_F, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    MOV MC_C, DSU_VAL
    SET MC_I, 0
dsm_carga_i:
    JGE MC_I, MC_F, dsm_carga_fin
    SET MC_J, 0
dsm_carga_j:
    JGE MC_J, MC_C, dsm_carga_sig_i
    ; dir = DMA_SRC + (i*col + j)*8
    MULM DSU_DIR, MC_I, MC_C
    ADDM DSU_DIR, DSU_DIR, MC_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DMA_SRC
    LOAD DSU_DIR
    STORE dsm_carga_ld+1
dsm_carga_ld:
    LOAD 0
    STORE MC_VAL
    MAT_SET DMA_H, MC_I, MC_J, MC_VAL
    ADDI MC_J, MC_J, 1
    JMP dsm_carga_j
dsm_carga_sig_i:
    ADDI MC_I, MC_I, 1
    JMP dsm_carga_i
dsm_carga_fin:
    SET DS_ERR, DS_OK
    JMP dsm_fin

dsm_estado:
    MOV DMA_R, DS_ERR
    JMP dsm_fin

dsm_err_dim:
    SET DS_ERR, DS_E_DIMENSION
    SET DMA_R, 0
    JMP dsm_fin
dsm_err_rango:
    SET DS_ERR, DS_E_RANGO
    SET DMA_R, 0
    JMP dsm_fin
dsm_fin:
    IRET

; ============================ algoritmos de matriz (V_DS_MALG)
ds_malg_servicio:
    JEQI DMA_OP, DMA_MUL,      dsm_mul
    JEQI DMA_OP, DMA_MULV,     dsm_mulv
    JEQI DMA_OP, DMA_IDENT,    dsm_ident
    JEQI DMA_OP, DMA_TRASP,    dsm_trasp
    JEQI DMA_OP, DMA_IMPRIMIR, dsm_imprimir
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- C = A * B
dsm_mul:
    MAT_DIM DMA_HA, MM_AF, MM_AC
    MAT_DIM DMA_HB, MM_BF, MM_BC
    MAT_DIM DMA_HC, MM_CF, MM_CC
    JNE MM_AC, MM_BF, dsm_mul_err
    JNE MM_AF, MM_CF, dsm_mul_err
    JNE MM_BC, MM_CC, dsm_mul_err
    SET MM_I, 0
dsm_mul_i:
    JGE MM_I, MM_AF, dsm_mul_fin
    SET MM_J, 0
dsm_mul_j:
    JGE MM_J, MM_BC, dsm_mul_sig_i
    SET MM_S, 0
    SET MM_K, 0
dsm_mul_k:
    JGE MM_K, MM_AC, dsm_mul_guarda
    MAT_GET DMA_HA, MM_I, MM_K, MM_X
    MAT_GET DMA_HB, MM_K, MM_J, MM_Y
    MULM MM_T, MM_X, MM_Y
    ADDM MM_S, MM_S, MM_T
    ADDI MM_K, MM_K, 1
    JMP dsm_mul_k
dsm_mul_guarda:
    MAT_SET DMA_HC, MM_I, MM_J, MM_S
    ADDI MM_J, MM_J, 1
    JMP dsm_mul_j
dsm_mul_sig_i:
    ADDI MM_I, MM_I, 1
    JMP dsm_mul_i
dsm_mul_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_mul_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- r = A * v
dsm_mulv:
    MAT_DIM DMA_HA, MV_AF, MV_AC
    VEC_LEN DMA_HV, MV_N
    VEC_LEN DMA_HR, MV_M
    JNE MV_AC, MV_N, dsm_mulv_err
    JNE MV_AF, MV_M, dsm_mulv_err
    SET MV_I, 0
dsm_mulv_i:
    JGE MV_I, MV_AF, dsm_mulv_fin
    SET MV_S, 0
    SET MV_K, 0
dsm_mulv_k:
    JGE MV_K, MV_AC, dsm_mulv_guarda
    MAT_GET DMA_HA, MV_I, MV_K, MV_X
    VEC_GET DMA_HV, MV_K, MV_Y
    MULM MV_T, MV_X, MV_Y
    ADDM MV_S, MV_S, MV_T
    ADDI MV_K, MV_K, 1
    JMP dsm_mulv_k
dsm_mulv_guarda:
    ; r[i] <- suma
    VEC_SET DMA_HR, MV_I, MV_S
    ADDI MV_I, MV_I, 1
    JMP dsm_mulv_i
dsm_mulv_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_mulv_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- identidad
dsm_ident:
    MAT_DIM DMA_H, MI_F, MI_C
    SET MI_I, 0
dsm_ident_i:
    JGE MI_I, MI_F, dsm_ident_fin
    SET MI_J, 0
dsm_ident_j:
    JGE MI_J, MI_C, dsm_ident_sig_i
    SET MI_V, 0
    JNE MI_I, MI_J, dsm_ident_set
    SET MI_V, 1
dsm_ident_set:
    MAT_SET DMA_H, MI_I, MI_J, MI_V
    ADDI MI_J, MI_J, 1
    JMP dsm_ident_j
dsm_ident_sig_i:
    ADDI MI_I, MI_I, 1
    JMP dsm_ident_i
dsm_ident_fin:
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- B = A^T
dsm_trasp:
    MAT_DIM DMA_HA, MT_AF, MT_AC
    MAT_DIM DMA_HB, MT_BF, MT_BC
    JNE MT_AC, MT_BF, dsm_trasp_err
    JNE MT_AF, MT_BC, dsm_trasp_err
    SET MT_I, 0
dsm_trasp_i:
    JGE MT_I, MT_AF, dsm_trasp_fin
    SET MT_J, 0
dsm_trasp_j:
    JGE MT_J, MT_AC, dsm_trasp_sig_i
    MAT_GET DMA_HA, MT_I, MT_J, MT_X
    MAT_SET DMA_HB, MT_J, MT_I, MT_X
    ADDI MT_J, MT_J, 1
    JMP dsm_trasp_j
dsm_trasp_sig_i:
    ADDI MT_I, MT_I, 1
    JMP dsm_trasp_i
dsm_trasp_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_trasp_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- imprimir
dsm_imprimir:
    MAT_DIM DMA_H, MI_F, MI_C
    PRINTS "["
    SET MI_I, 0
dsm_imp_i:
    JGE MI_I, MI_F, dsm_imp_fin
    JEQI MI_I, 0, dsm_imp_sin_coma
    PRINTS "; "
dsm_imp_sin_coma:
    PRINTS "["
    SET MI_J, 0
dsm_imp_j:
    JGE MI_J, MI_C, dsm_imp_fin_fila
    JEQI MI_J, 0, dsm_imp_sin_coma2
    PRINTS ", "
dsm_imp_sin_coma2:
    MAT_GET DMA_H, MI_I, MI_J, MT_X
    DS_PRINTI MT_X
    ADDI MI_J, MI_J, 1
    JMP dsm_imp_j
dsm_imp_fin_fila:
    PRINTS "]"
    ADDI MI_I, MI_I, 1
    JMP dsm_imp_i
dsm_imp_fin:
    PRINTS "]"
    IRET

; ---------------------------------------------------- datos
DS_MAT_TAB:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
DS_MAT_DAT:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

; estado de los algoritmos
.VAR MC_I, MC_J, MC_F, MC_C, MC_VAL
.VAR MM_I, MM_J, MM_K, MM_S, MM_T, MM_X, MM_Y
.VAR MM_AF, MM_AC, MM_BF, MM_BC, MM_CF, MM_CC
.VAR MV_I, MV_K, MV_S, MV_T, MV_X, MV_Y, MV_N, MV_M, MV_AF, MV_AC
.VAR MI_I, MI_J, MI_F, MI_C, MI_V
.VAR MT_I, MT_J, MT_AF, MT_AC, MT_BF, MT_BC, MT_X

.ENDM

#endif

````


## `src/apps/humo.asm`

Prueba mínima.

````asm
; =====================================================================
;  humo.asm - prueba minima de la libreria DUOXDS
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    SET h, 1
    SET n, 5
    VEC_NUEVO h, n

    SET i, 0
    SET x, 10
llenar:
    JGE i, n, listo
    VEC_SET h, i, x
    ADDI x, x, 10
    ADDI i, i, 1
    JMP llenar
listo:
    VEC_LEN h, n2
    DS_PRINTS "len="
    DS_PRINTI n2
    DS_NL
    VEC_IMPRIMIR h
    DS_NL

    VEC_GET h, i, y
    DS_PRINTI y
    DS_NL
    HALT

.VAR h, n, n2, i, x, y

DS_RUTINAS

````


## `src/apps/mezclas.asm`

Aplicación de mezclas.

````asm
; =====================================================================
;  mezclas.asm  -  Problema 1: ordenar un vector con el algoritmo de
;                  mezclas (merge sort) de la libreria DUOXDS.
;
;  El tamano N se elige con el preprocesador:
;      pp -DN=8  ...
;      pp -DN=16 ...
;      pp -DN=32 ...
;
;  Los datos se generan con un generador congruencial lineal para que
;  la salida sea reproducible y no dependa de una tabla externa:
;
;      semilla <- (semilla * 1103515245 + 12345) mod 2^64
;      semilla <- semilla mod 2^31
;      x       <- semilla mod 1000
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef N
#define N 16
#endif

inicio:
    DS_INSTALAR

    SET v, 1
    SET n, N
    VEC_NUEVO v, n

    ; ---------------------------------------------- datos de entrada
    SET semilla, 12345
    SET i, 0
gen_ciclo:
    JGE i, n, gen_fin
    MULI semilla, semilla, 1103515245
    ADDI semilla, semilla, 12345
    LOWI semilla, semilla, 31
    MODI x, semilla, 1000
    VEC_SET v, i, x
    ADDI i, i, 1
    JMP gen_ciclo
gen_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "ENTRADA: "
    VEC_IMPRIMIR v
    DS_NL

    ; ---------------------------------------------- ordenamiento
    VEC_MEZCLA v

    DS_PRINTS "SALIDA:  "
    VEC_IMPRIMIR v
    DS_NL

    VEC_COMPARACIONES c
    DS_PRINTS "COMPARACIONES="
    DS_PRINTI c
    DS_NL

    ; ---------------------------------------------- verificacion
    SET ok, 1
    SET i, 1
ver_ciclo:
    JGE i, n, ver_fin
    SUBI j, i, 1
    VEC_GET v, j, a
    VEC_GET v, i, b
    JLE a, b, ver_sigue
    SET ok, 0
ver_sigue:
    ADDI i, i, 1
    JMP ver_ciclo
ver_fin:
    DS_PRINTS "ORDENADO="
    JEQI ok, 0, ver_no
    DS_PRINTS "SI"
    JMP ver_listo
ver_no:
    DS_PRINTS "NO"
ver_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR v, n, i, j, x, a, b, ok, c, e, semilla

DS_RUTINAS

````


## `src/apps/matrices.asm`

Aplicación de matrices.

````asm
; =====================================================================
;  matrices.asm  -  Problema 2: producto de matrices y producto
;                    matriz-vector con la libreria DUOXDS.
;
;  Dimensiones configurables con el preprocesador:
;      A: MF x MC      B: MC x NC      C = A*B: MF x NC
;
;      pp -D MF=3 -D MC=3 -D NC=3 ...
;      pp -D MF=4 -D MC=4 -D NC=4 ...
;      pp -D MF=2 -D MC=3 -D NC=4 ...   (no cuadradas)
;
;  Datos deterministas:
;      A[i][j] = ((i+1)*3 + (j+2)*5 + 7) mod 10
;      B[i][j] = (7*i + 3*j + 19) mod 10
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef MF
#define MF 3
#endif
#ifndef MC
#define MC 3
#endif
#ifndef NC
#define NC 3
#endif

inicio:
    DS_INSTALAR

    SET a, 1
    SET b, 2
    SET c, 3
    SET vr, 4
    SET vx, 5
    SET mf, MF
    SET mc, MC
    SET nc, NC

    MAT_NUEVO a, mf, mc
    MAT_NUEVO b, mc, nc
    MAT_NUEVO c, mf, nc
    VEC_NUEVO vr, mf
    VEC_NUEVO vx, mc

    ; ---------------------------------------------- A
    SET i, 0
a_i:
    JGE i, mf, a_fin
    SET j, 0
a_j:
    JGE j, mc, a_sig_i
    MULI t1, i, 3
    ADDI t1, t1, 3
    MULI t2, j, 5
    ADDI t2, t2, 10
    ADDM t3, t1, t2
    ADDI t3, t3, 7
    MODI val, t3, 10
    MAT_SET a, i, j, val
    ADDI j, j, 1
    JMP a_j
a_sig_i:
    ADDI i, i, 1
    JMP a_i
a_fin:

    ; ---------------------------------------------- B
    SET i, 0
b_i:
    JGE i, mc, b_fin
    SET j, 0
b_j:
    JGE j, nc, b_sig_i
    MULI t1, i, 7
    ADDI t1, t1, 14
    MULI t2, j, 3
    ADDI t2, t2, 4
    ADDM t3, t1, t2
    ADDI t3, t3, 1
    MODI val, t3, 10
    MAT_SET b, i, j, val
    ADDI j, j, 1
    JMP b_j
b_sig_i:
    ADDI i, i, 1
    JMP b_i
b_fin:

    ; ---------------------------------------------- C = A*B
    MAT_MUL a, b, c

    DS_PRINTS "A="
    MAT_IMPRIMIR a
    DS_NL
    DS_PRINTS "B="
    MAT_IMPRIMIR b
    DS_NL
    DS_PRINTS "C=A*B="
    MAT_IMPRIMIR c
    DS_NL

    ; ---------------------------------------------- vector x = [1..mc]
    SET j, 0
x_ciclo:
    JGE j, mc, x_fin
    ADDI val, j, 1
    VEC_SET vx, j, val
    ADDI j, j, 1
    JMP x_ciclo
x_fin:

    ; ---------------------------------------------- r = A*x
    MAT_MULV a, vx, vr
    DS_PRINTS "x="
    VEC_IMPRIMIR vx
    DS_NL
    DS_PRINTS "r=A*x="
    VEC_IMPRIMIR vr
    DS_NL

    ; ---------------------------------------------- suma de filas de A
    SET i, 0
sum_i:
    JGE i, mf, sum_fin
    SET s, 0
    SET j, 0
sum_j:
    JGE j, mc, sum_guarda
    MAT_GET a, i, j, val
    ADDM s, s, val
    ADDI j, j, 1
    JMP sum_j
sum_guarda:
    VEC_SET vr, i, s
    ADDI i, i, 1
    JMP sum_i
sum_fin:
    DS_PRINTS "filas(A)="
    VEC_IMPRIMIR vr
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR a, b, c, vr, vx, mf, mc, nc
.VAR i, j, val, t1, t2, t3, s, e

DS_RUTINAS

````


## `src/apps/determinante.asm`

Aplicación de determinante.

````asm
; =====================================================================
;  determinante.asm  -  Problema 3: determinante de una matriz con el
;                        algoritmo fraccionario de Bareiss y pivoteo
;                        parcial.
;
;  La matriz se elige con el preprocesador:
;      -D CASO3      3x3
;      -D CASO4      4x4
;      -D CASO5      5x5
;      -D PIVOTE     3x3 con A[0][0] = 0 (prueba el pivoteo)
;      -D SINGULAR   3x3 singular (determinante 0)
;
;  Bareiss evita las fracciones: cada division es exacta.
;      a_ij <- (a_ij * a_kk - a_ik * a_kj) / a_(k-1)(k-1)
;  Al final, det = signo * a_(n-1)(n-1).  El signo se obtiene de la
;  paridad de la permutacion de filas guardada en un vector.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

; La tabla de datos se emite antes del codigo; este salto la evita.
    JMP inicio

#ifdef CASO3
#include "datos/det3.inc"
#endif
#ifdef CASO4
#include "datos/det4.inc"
#endif
#ifdef CASO5
#include "datos/det5.inc"
#endif
#ifdef PIVOTE
#include "datos/pivote.inc"
#endif
#ifdef SINGULAR
#include "datos/singular.inc"
#endif

#ifndef N
#include "datos/det3.inc"
#endif

inicio:
    DS_INSTALAR

    SET sing, 0
    SET n, N
    SET a, 1
    SET p, 2
    SET src, MATRIZ

    MAT_NUEVO a, n, n
    VEC_NUEVO p, n
    MAT_CARGA a, src

    ; permutacion inicial [0, 1, ..., n-1]
    SET i, 0
perm_ciclo:
    JGE i, n, perm_fin
    VEC_SET p, i, i
    ADDI i, i, 1
    JMP perm_ciclo
perm_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "MATRIZ="
    MAT_IMPRIMIR a
    DS_NL

    ; ---------------------------------------------- eliminacion de Bareiss
    SET prev, 1
    SET k, 0
bareiss:
    SUBI t3, n, 1
    JGE k, t3, bareiss_fin

    ; --- pivote: mayor valor absoluto en la columna k, filas k..n-1
    MAT_GET a, k, k, val
    DS_ABS maxv, val
    MOV piv, k
    ADDI i, k, 1
piv_ciclo:
    JGE i, n, piv_fin
    MAT_GET a, i, k, val
    DS_ABS av, val
    JGT av, maxv, piv_mejor
    JMP piv_sig
piv_mejor:
    MOV maxv, av
    MOV piv, i
piv_sig:
    ADDI i, i, 1
    JMP piv_ciclo
piv_fin:
    JEQI maxv, 0, singular

    ; --- intercambiar filas k y piv (si hace falta)
    JEQ piv, k, sin_swap
    SET j, 0
swap_ciclo:
    JGE j, n, swap_fin
    MAT_GET a, k, j, x
    MAT_GET a, piv, j, y
    MAT_SET a, k, j, y
    MAT_SET a, piv, j, x
    ADDI j, j, 1
    JMP swap_ciclo
swap_fin:
    ; intercambiar p[k] y p[piv]
    VEC_GET p, k, x
    VEC_GET p, piv, y
    VEC_SET p, k, y
    VEC_SET p, piv, x
sin_swap:

    ; --- pivote actual
    MAT_GET a, k, k, pv

    ; --- eliminar filas i > k
    ADDI i, k, 1
elim_i:
    JGE i, n, elim_fin
    MAT_GET a, i, k, x            ; x = a_ik
    ADDI j, k, 1
elim_j:
    JGE j, n, elim_sig_i
    MAT_GET a, i, j, d1           ; d1 = a_ij
    DS_SMUL d1, d1, pv
    MAT_GET a, k, j, d2           ; d2 = a_kj
    DS_SMUL d2, d2, x
    SUBM d3, d1, d2
    DS_SDIV d3, d3, prev             ; division exacta
    MAT_SET a, i, j, d3
    ADDI j, j, 1
    JMP elim_j
elim_sig_i:
    ADDI i, i, 1
    JMP elim_i
elim_fin:
    MOV prev, pv
    ADDI k, k, 1
    JMP bareiss

; ---------------------------------------------- determinante
bareiss_fin:
    JEQI sing, 0, calcular_det
    SET det, 0
    JMP det_listo
calcular_det:
    SUBI t3, n, 1
    MAT_GET a, t3, t3, det

    ; paridad de la permutacion: numero de inversiones
    SET inv, 0
    SET i, 0
inv_i:
    JGE i, n, inv_fin
    ADDI j, i, 1
inv_j:
    JGE j, n, inv_sig_i
    VEC_GET p, i, x
    VEC_GET p, j, y
    JGT x, y, inv_inc
    JMP inv_sig_j
inv_inc:
    ADDI inv, inv, 1
inv_sig_j:
    ADDI j, j, 1
    JMP inv_j
inv_sig_i:
    ADDI i, i, 1
    JMP inv_i
inv_fin:
    LOWI t3, inv, 1
    JEQI t3, 0, det_positivo
    RSUBI det, 0, det              ; det <- 0 - det
det_positivo:
det_listo:
    ; un determinante nulo tambien es una matriz singular
    JNEI det, 0, det_no_cero
    SET sing, 1
det_no_cero:

    DS_PRINTS "DET="
    DS_PRINTI det
    DS_NL
    DS_PRINTS "PERMUTACION="
    VEC_IMPRIMIR p
    DS_NL
    DS_PRINTS "SINGULAR="
    JEQI sing, 0, no_singular
    DS_PRINTS "SI"
    JMP singular_listo
no_singular:
    DS_PRINTS "NO"
singular_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

singular:
    SET sing, 1
    SET det, 0
    JMP bareiss_fin

.VAR n, a, p, src, i, j, k, val, av, maxv, piv, pv, x, y
.VAR d1, d2, d3, det, prev, inv, t3, sing, e

DS_RUTINAS

````


## `src/apps/errores.asm`

Prueba de errores.

````asm
; =====================================================================
;  errores.asm  -  Prueba de las comprobaciones de rango de DUOXDS
;
;  Cada operacion invalida deja un codigo en DS_ERR; la aplicacion lo
;  guarda antes de la siguiente operacion.  En el modo rapido
;  (-D DS_SIN_COMPROBACION) las comprobaciones desaparecen: el programa
;  sigue, pero los resultados ya no estan protegidos.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    ; vector de 4 elementos y matriz de 3x3
    SET v, 1
    SET m, 2
    SET v2, 3
    SET n, 4
    SET n32, 32
    SET f, 3
    SET c, 3
    VEC_NUEVO v, n
    MAT_NUEVO m, f, c
    VEC_NUEVO v2, n32

    SET x, 7
    VEC_SET v, i, x             ; i = 0 (variable sin inicializar: vale 0)
    SET i, 9
    VEC_GET v, i, y             ; indice fuera de rango
    VEC_ESTADO e1

    SET i, 9
    VEC_SET v, i, x
    VEC_ESTADO e2

    VEC_GET v, cero, y          ; indice valido
    VEC_ESTADO e3

    SET i, 9
    VEC_GET i, cero, y          ; handle invalido
    VEC_ESTADO e4

    VEC_PUSH v2, x              ; vector lleno
    VEC_ESTADO e5

    SET i, 3
    MAT_GET m, i, cero, y       ; fila fuera de rango
    MAT_ESTADO e6

    SET i, 0
    MAT_GET m, i, i, y          ; acceso valido
    MAT_ESTADO e7

    SET b, 4
    SET f2, 2
    SET c2, 2
    MAT_NUEVO b, f2, c2
    MAT_MUL m, b, m             ; 3x3 por 2x2: dimensiones incompatibles
    MAT_ESTADO e8

    DS_PRINTS "E1_INDICE="
    DS_PRINTI e1
    DS_NL
    DS_PRINTS "E2_SET="
    DS_PRINTI e2
    DS_NL
    DS_PRINTS "E3_VALIDO="
    DS_PRINTI e3
    DS_NL
    DS_PRINTS "E4_HANDLE="
    DS_PRINTI e4
    DS_NL
    DS_PRINTS "E5_CAPACIDAD="
    DS_PRINTI e5
    DS_NL
    DS_PRINTS "E6_FILA="
    DS_PRINTI e6
    DS_NL
    DS_PRINTS "E7_VALIDO="
    DS_PRINTI e7
    DS_NL
    DS_PRINTS "E8_DIMENSION="
    DS_PRINTI e8
    DS_NL
    HALT

.VAR v, m, v2, n, n32, f, c, i, x, y, cero, b, f2, c2
.VAR e1, e2, e3, e4, e5, e6, e7, e8

DS_RUTINAS

````


## `src/apps/datos/det3.inc`

Datos 3×3.

````asm
; Matriz 3x3 de prueba: det = 3
#define N 3
MATRIZ:
    .WORD 2, 1, 3
    .WORD 1, 4, 2
    .WORD 3, 2, 5

````


## `src/apps/datos/det4.inc`

Datos 4×4.

````asm
; Matriz 4x4 de prueba
#define N 4
MATRIZ:
    .WORD 4, 1, 2, 3
    .WORD 1, 5, 3, 2
    .WORD 2, 3, 6, 1
    .WORD 3, 2, 1, 7

````


## `src/apps/datos/det5.inc`

Datos 5×5.

````asm
; Matriz 5x5 de prueba (diagonal dominante)
#define N 5
MATRIZ:
    .WORD 6, 1, 1, 2, 1
    .WORD 1, 7, 2, 1, 2
    .WORD 2, 1, 8, 1, 1
    .WORD 1, 2, 1, 9, 2
    .WORD 1, 1, 2, 1, 10

````


## `src/apps/datos/pivote.inc`

Datos con pivoteo.

````asm
; Matriz 3x3 con A[0][0] = 0: obliga a intercambiar filas. det = -5
#define N 3
MATRIZ:
    .WORD 0, 2, 1
    .WORD 1, 3, 2
    .WORD 2, 1, 4

````


## `src/apps/datos/singular.inc`

Datos singulares.

````asm
; Matriz 3x3 singular: la fila 2 es el doble de la fila 1. det = 0
#define N 3
MATRIZ:
    .WORD 1, 2, 3
    .WORD 2, 4, 6
    .WORD 1, 1, 1

````


## `scripts/correr.py`

Preprocesa, ensambla y ejecuta.

````python
#!/usr/bin/env python3
"""Preprocesa, ensambla y ejecuta una aplicacion de la Tarea 33.

Ejemplo:
    python3 scripts/correr.py src/apps/mezclas.asm -D N=16 --nombre mezclas16
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REPO = os.path.dirname(RAIZ)
DUOX = os.path.join(REPO, "src", "lp02_duox")
PP = os.path.join(REPO, "preprocesador", "pp")

sys.path.insert(0, DUOX)
import ejecutar as ej                      # noqa: E402
from ensamblador import ensamblar_archivo, a_hex   # noqa: E402


def preprocesar(app: str, salida: str, defines: list[str]) -> None:
    if not os.path.exists(PP):
        subprocess.run(["make", "-C", os.path.join(REPO, "preprocesador")], check=True)
    cmd = [PP,
           "-I", os.path.join(RAIZ, "src", "lib"),
           "-I", os.path.join(REPO, "src", "lp02_duox", "asm"),
           "-I", os.path.join(RAIZ, "src", "apps"),
           "-o", salida]
    for d in defines:
        cmd += ["-D", d]
    cmd.append(app)
    subprocess.run(cmd, check=True)


def ejecutar_asm(ruta_asm: str, directorio: str, nombre: str) -> dict:
    codigo, _simbolos, ens = ensamblar_archivo(ruta_asm)
    os.makedirs(directorio, exist_ok=True)
    with open(os.path.join(directorio, nombre + ".hex"), "w") as f:
        f.write(a_hex(codigo))
    with open(os.path.join(directorio, nombre + ".lst"), "w", encoding="utf-8") as f:
        f.write(ens.listado(codigo) + "\n")

    emu = ej.nueva_maquina(bytes(codigo), silencio=True)
    t0 = time.perf_counter()
    pasos = ej.correr(emu)
    segundos = time.perf_counter() - t0
    return {
        "salida": emu.salida,
        "pasos": pasos,
        "segundos": segundos,
        "bytes": len(codigo),
        "inicio": "0x1000",
        "fin": f"0x{0x1000 + len(codigo) - 1:04X}",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--nombre", default=None)
    ap.add_argument("--build", default=os.path.join(RAIZ, "build"))
    ap.add_argument("-D", dest="defines", action="append", default=[])
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    nombre = args.nombre or os.path.splitext(os.path.basename(args.app))[0]
    os.makedirs(args.build, exist_ok=True)
    plano = os.path.join(args.build, nombre + ".asm")
    preprocesar(args.app, plano, args.defines)
    r = ejecutar_asm(plano, args.build, nombre)
    r["nombre"] = nombre
    r["app"] = args.app
    r["defines"] = args.defines

    print(r["salida"], end="" if r["salida"].endswith("\n") else "\n")
    print(f"[Tarea33] {nombre}: {r['pasos']:,} instrucciones, "
          f"{r['segundos']:.3f} s, {r['bytes']} bytes ({r['inicio']}-{r['fin']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()

````


## `scripts/referencia.py`

Modelos de referencia.

````python
#!/usr/bin/env python3
"""Modelos de referencia en Python para validar las salidas de DUOXDS."""
from __future__ import annotations


def lcg(n: int, semilla: int = 12345) -> list[int]:
    xs = []
    for _ in range(n):
        semilla = (semilla * 1103515245 + 12345) & ((1 << 64) - 1)
        semilla &= (1 << 31) - 1
        xs.append(semilla % 1000)
    return xs


def merge_sort_contado(a: list[int]) -> tuple[list[int], int]:
    """Misma mezcla bottom-up de dsv_mezcla; devuelve (ordenado, comparaciones)."""
    a = a[:]
    n = len(a)
    tmp = [0] * n
    comp = 0
    w = 1
    while w < n:
        l = 0
        while l < n:
            mid = min(l + w, n)
            r = min(l + 2 * w, n)
            i, j, k = l, mid, l
            while k < r:
                if i >= mid:
                    tmp[k] = a[j]; j += 1
                elif j >= r:
                    tmp[k] = a[i]; i += 1
                else:
                    comp += 1
                    if a[i] <= a[j]:
                        tmp[k] = a[i]; i += 1
                    else:
                        tmp[k] = a[j]; j += 1
                k += 1
            for t in range(l, r):
                a[t] = tmp[t]
            l += 2 * w
        w *= 2
    return a, comp


def vec(xs) -> str:
    return "[" + ", ".join(str(x) for x in xs) + "]"


def mat(ms) -> str:
    return "[" + "; ".join(vec(f) for f in ms) + "]"


def matriz_producto(mf: int, mc: int, nc: int) -> dict:
    A = [[((i + 1) * 3 + (j + 2) * 5 + 7) % 10 for j in range(mc)] for i in range(mf)]
    B = [[(7 * i + 3 * j + 19) % 10 for j in range(nc)] for i in range(mc)]
    C = [[sum(A[i][k] * B[k][j] for k in range(mc)) for j in range(nc)] for i in range(mf)]
    x = list(range(1, mc + 1))
    r = [sum(A[i][k] * x[k] for k in range(mc)) for i in range(mf)]
    filas = [sum(f) for f in A]
    return {
        "A": f"A={mat(A)}",
        "B": f"B={mat(B)}",
        "C": f"C=A*B={mat(C)}",
        "x": f"x={vec(x)}",
        "r": f"r=A*x={vec(r)}",
        "filas": f"filas(A)={vec(filas)}",
    }


def det_bareiss(M: list[list[int]]) -> int:
    """Determinante exacto con pivoteo parcial (sin el signo de las permutaciones)."""
    A = [f[:] for f in M]
    n = len(A)
    if n == 1:
        return A[0][0]
    prev = 1
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))
        if A[p][k] == 0:
            return 0
        if p != k:
            A[k], A[p] = A[p], A[k]
        pv = A[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * pv - A[i][k] * A[k][j]) // prev
        prev = pv
    return A[n - 1][n - 1]


MATRICES = {
    "CASO3": [[2, 1, 3], [1, 4, 2], [3, 2, 5]],
    "CASO4": [[4, 1, 2, 3], [1, 5, 3, 2], [2, 3, 6, 1], [3, 2, 1, 7]],
    "CASO5": [[6, 1, 1, 2, 1], [1, 7, 2, 1, 2], [2, 1, 8, 1, 1],
              [1, 2, 1, 9, 2], [1, 1, 2, 1, 10]],
    "PIVOTE": [[0, 2, 1], [1, 3, 2], [2, 1, 4]],
    "SINGULAR": [[1, 2, 3], [2, 4, 6], [1, 1, 1]],
}

````


## `scripts/experimentos.py`

Batería de experimentos.

````python
#!/usr/bin/env python3
"""Bateria de experimentos de la Tarea 33.

Ejecuta las tres aplicaciones en varios escenarios, guarda las salidas en
pruebas/resultados/ y contrasta cada resultado con un modelo de referencia
en Python.  Genera resumen.csv y verificacion.txt.
"""
from __future__ import annotations

import csv
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

import correr                 # noqa: E402
import referencia as ref      # noqa: E402

BUILD = os.path.join(RAIZ, "build", "experimentos")
RES = os.path.join(RAIZ, "pruebas", "resultados")
APP = os.path.join(RAIZ, "src", "apps")

CASOS = [
    # nombre, app, defines, tipo
    ("mezclas_n8", "mezclas.asm", ["N=8"], "mezclas", 8),
    ("mezclas_n16", "mezclas.asm", ["N=16"], "mezclas", 16),
    ("mezclas_n32", "mezclas.asm", ["N=32"], "mezclas", 32),
    ("mezclas_n32_rapido", "mezclas.asm", ["N=32", "DS_SIN_COMPROBACION"],
     "mezclas", 32),
    ("matrices_3x3", "matrices.asm", [], "matrices", (3, 3, 3)),
    ("matrices_4x4", "matrices.asm", ["MF=4", "MC=4", "NC=4"], "matrices", (4, 4, 4)),
    ("matrices_6x6", "matrices.asm", ["MF=6", "MC=6", "NC=6"], "matrices", (6, 6, 6)),
    ("matrices_2x3x4", "matrices.asm", ["MF=2", "MC=3", "NC=4"], "matrices", (2, 3, 4)),
    ("det_3x3", "determinante.asm", ["CASO3"], "det", "CASO3"),
    ("det_4x4", "determinante.asm", ["CASO4"], "det", "CASO4"),
    ("det_5x5", "determinante.asm", ["CASO5"], "det", "CASO5"),
    ("det_pivote", "determinante.asm", ["PIVOTE"], "det", "PIVOTE"),
    ("det_singular", "determinante.asm", ["SINGULAR"], "det", "SINGULAR"),
    ("errores_rango", "errores.asm", [], "errores", None),
]


def lineas(salida: str) -> list[str]:
    return [l for l in salida.splitlines() if l.strip()]


def verificar(tipo: str, dato, salida: str) -> list[tuple[str, bool, str]]:
    ls = lineas(salida)
    res: list[tuple[str, bool, str]] = []

    def check(nombre: str, ok: bool, detalle: str = "") -> None:
        res.append((nombre, ok, detalle))

    if tipo == "mezclas":
        n = dato
        xs = ref.lcg(n)
        ordenado, comp = ref.merge_sort_contado(xs)
        esperado = {
            "N": f"N={n}",
            "ENTRADA": f"ENTRADA: {ref.vec(xs)}",
            "SALIDA": f"SALIDA:  {ref.vec(ordenado)}",
            "COMPARACIONES": f"COMPARACIONES={comp}",
            "ORDENADO": "ORDENADO=SI",
            "ESTADO": "ESTADO=0",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    elif tipo == "matrices":
        mf, mc, nc = dato
        e = ref.matriz_producto(mf, mc, nc)
        for k, v in e.items():
            check(k, v in ls, v)
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "det":
        M = ref.MATRICES[dato]
        d = ref.det_bareiss(M)
        # El signo de las permutaciones se calcula con la paridad de la
        # permutacion de filas; el modelo de referencia lo obtiene con la
        # definicion por permutaciones.
        import itertools
        n = len(M)
        exacto = 0
        for p in itertools.permutations(range(n)):
            inv = sum(1 for i in range(n) for j in range(i + 1, n) if p[i] > p[j])
            prod = 1
            for i in range(n):
                prod *= M[i][p[i]]
            exacto += (-1 if inv % 2 else 1) * prod
        check("N", f"N={n}" in ls, f"N={n}")
        check("DET", f"DET={exacto}" in ls, f"DET={exacto}")
        sing = "SI" if exacto == 0 else "NO"
        check("SINGULAR", f"SINGULAR={sing}" in ls, f"SINGULAR={sing}")
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "errores":
        esperado = {
            "E1_INDICE": "E1_INDICE=2",
            "E2_SET": "E2_SET=2",
            "E3_VALIDO": "E3_VALIDO=0",
            "E4_HANDLE": "E4_HANDLE=1",
            "E5_CAPACIDAD": "E5_CAPACIDAD=3",
            "E6_FILA": "E6_FILA=6",
            "E7_VALIDO": "E7_VALIDO=0",
            "E8_DIMENSION": "E8_DIMENSION=4",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    return res


def main() -> int:
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    filas = []
    fallos = 0
    detalle_verif: list[str] = []

    for nombre, app, defines, tipo, dato in CASOS:
        plano = os.path.join(BUILD, nombre + ".asm")
        correr.preprocesar(os.path.join(APP, app), plano, defines)
        r = correr.ejecutar_asm(plano, BUILD, nombre)
        ruta_txt = os.path.join(RES, nombre + ".txt")
        with open(ruta_txt, "w", encoding="utf-8") as f:
            f.write(f"# caso: {nombre}\n")
            f.write(f"# app: {app}\n")
            f.write(f"# defines: {' '.join(defines) if defines else '(ninguno)'}\n")
            f.write(f"# instrucciones: {r['pasos']}\n")
            f.write(f"# tiempo_s: {r['segundos']:.6f}\n")
            f.write(f"# bytes: {r['bytes']} ({r['inicio']}-{r['fin']})\n\n")
            f.write(r["salida"])

        checks = verificar(tipo, dato, r["salida"])
        ok = all(c[1] for c in checks) and r["salida"].strip() != ""
        if not ok:
            fallos += 1
        detalle_verif.append(f"== {nombre} ==")
        for cnombre, cok, cdet in checks:
            detalle_verif.append(f"  [{'OK' if cok else 'FALLA'}] {cnombre}: {cdet}")
            if not cok:
                detalle_verif.append(f"    salida real:\n{r['salida']}")
        detalle_verif.append("")

        filas.append({
            "caso": nombre,
            "app": app,
            "defines": " ".join(defines),
            "instrucciones": r["pasos"],
            "tiempo_s": f"{r['segundos']:.6f}",
            "bytes": r["bytes"],
            "verificacion": "OK" if ok else "FALLA",
        })

    with open(os.path.join(RES, "resumen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    with open(os.path.join(RES, "verificacion.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(detalle_verif))

    print("\n".join(f"{x['caso']:22s} {str(x["instrucciones"]):>10s} instr  "
                    f"{x['tiempo_s']:>9s} s  {x['verificacion']}"
                    for x in filas))
    print(f"\nCasos: {len(filas)}   Fallos: {fallos}")
    print(f"Resultados en {RES}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())

````


## `Makefile`

Automatización.

````make
# Makefile - Tarea 33: libreria DUOXDS
#
#   make pp            compila el preprocesador del repositorio
#   make humo          prueba minima de la libreria
#   make experimentos  ejecuta los 14 casos y verifica contra Python
#   make pdf           genera el documento de codigo, el completo y los PDF
#   make todo          pp + experimentos + pdf
#   make limpiar       borra artefactos generados

PYTHON ?= python3
PP     := ../preprocesador/pp

.PHONY: todo pp humo experimentos pdf limpiar

todo: pp experimentos pdf

pp:
	$(MAKE) -C ../preprocesador

humo: pp
	$(PYTHON) scripts/correr.py src/apps/humo.asm --nombre humo

experimentos: pp
	$(PYTHON) scripts/experimentos.py

pdf:
	$(PYTHON) scripts/generar_documentos.py

limpiar:
	rm -rf build/experimentos build/*.asm build/*.hex build/*.lst
	rm -rf ../src/lp02_duox/bin/humo.* ../src/lp02_duox/bin/prueba_mezclas8.*
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +

````


## `README.md`

Guía rápida de la entrega.

````markdown
# Tarea 33 — Librería DUOXDS

Librería de **vectores y matrices** para la máquina DUOS, incluida mediante el
**preprocesador** del SPL de DUOX. Incluye el algoritmo de **mezclas** (merge
sort) y dos aplicaciones adicionales: **producto de matrices** y **determinante
por Bareiss**.

**Integrantes**

* Ramirez Escalante Jared Mijail
* Ospina Valderrama Sara Isabel
* Lancheros Ramirez David Felipe
* Rodriguez Bohorquez Gonzalo
* Cristancho Alvarez Juan Manual
* Hernandez Garcia Jorge Andres

## Inicio rápido

```bash
cd Tarea-33
make pp            # compila el preprocesador (flex + cc)
make humo          # prueba mínima
make experimentos  # 14 casos, resultados y verificación
make pdf           # documentos en docs/pdf/
```

Si ya existe `../preprocesador/pp`, se puede omitir `make pp`.

## Estructura

```
Tarea-33/
├── docs/
│   ├── 01_marco_teorico.md
│   ├── 02_descripcion_justificacion.md
│   ├── 03_diseno_pseudocodigo.md
│   ├── 04_codigo_fuente.md          (generado)
│   ├── 05_manual_usuario_tecnico.md
│   ├── 06_experimentacion_resultados.md
│   ├── Tarea33_completo.md          (generado)
│   └── pdf/                         (PDF de cada entregable)
├── src/
│   ├── lib/
│   │   ├── ds.h                     configuración e interfaz común
│   │   ├── chk.inc                  validación y acceso indirecto
│   │   ├── io.inc                   impresión de enteros
│   │   ├── vector.inc               TAD vector y mezclas
│   │   └── matriz.inc               TAD matriz y productos
│   └── apps/
│       ├── mezclas.asm              problema 1
│       ├── matrices.asm             problema 2
│       ├── determinante.asm         problema 3 (Bareiss)
│       ├── errores.asm              pruebas de rango
│       ├── humo.asm                 prueba mínima
│       └── datos/                   tablas para determinante
├── scripts/
│   ├── correr.py                    preprocesa + ensambla + ejecuta
│   ├── referencia.py                modelos independientes en Python
│   ├── experimentos.py              14 casos y verificación
│   └── generar_documentos.py        Markdown -> PDF
├── pruebas/resultados/              salidas, CSV y verificación
└── build/                           artefactos generados
```

## Ejemplo de uso

```asm
#include "ds.h"
#include "vector.inc"

inicio:
    DS_INSTALAR
    SET v, 1
    SET n, 8
    VEC_NUEVO v, n
    ; ... llenar con VEC_SET ...
    VEC_MEZCLA v
    VEC_IMPRIMIR v
    DS_NL
    HALT

.VAR v, n
DS_RUTINAS
```

Compilación manual:

```bash
../preprocesador/pp -I src/lib -I ../src/lp02_duox/asm \
  -D N=16 src/apps/mezclas.asm -o build/mezclas16.asm
python3 ../src/lp02_duox/ejecutar.py build/mezclas16.asm
```

## Documentos

| Entregable | PDF |
| --- | --- |
| a. Marco teórico | `docs/pdf/01_marco_teorico.pdf` |
| b. Descripción y justificación | `docs/pdf/02_descripcion_justificacion.pdf` |
| c. Diseño y pseudocódigo | `docs/pdf/03_diseno_pseudocodigo.pdf` |
| d. Código fuente | `docs/pdf/04_codigo_fuente.pdf` |
| e. Manual de usuario y técnico | `docs/pdf/05_manual_usuario_tecnico.pdf` |
| f. Experimentación | `docs/pdf/06_experimentacion_resultados.pdf` |
| Documento completo | `docs/pdf/Tarea33_completo.pdf` |

## Resultados

Los 14 casos de `make experimentos` terminan con `verificación = OK`. El resumen
está en `pruebas/resultados/resumen.csv` y el detalle en
`pruebas/resultados/verificacion.txt`.

## Requisitos

* FLEX 2.6.4 y GCC para el preprocesador.
* Python 3.10+ para el ensamblador, el emulador y los experimentos.
* Pandoc 3.x y Typst 0.15+ solo para regenerar los PDF.

> Nota de compatibilidad: en `preprocesador/src/pp.l` los comentarios que
> estaban al final de las definiciones se movieron a la línea anterior. FLEX
> 2.6.4 interpreta un `/* ... */` en línea como parte del patrón y rechaza las
> reglas; el cambio no altera el comportamiento del preprocesador (la batería
> `make -C preprocesador test` pasa completa).

````



<!-- 05_manual_usuario_tecnico.md -->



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



<!-- 06_experimentacion_resultados.md -->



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
