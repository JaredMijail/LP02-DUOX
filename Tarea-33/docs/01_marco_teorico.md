---
title: "Marco teórico"
subtitle: "Librería DUOXDS de vectores y matrices para la máquina DUOS — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---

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
