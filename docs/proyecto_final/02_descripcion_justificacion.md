# Descripción y justificación del problema

## 1. Planteamiento

El enunciado del proyecto final pide implementar, en el computador que el
grupo diseñó en la Tarea 9 e implementó en la Tarea 10 (la máquina **DUOS**),
un prototipo de la funcionalidad esencial del tema asignado, como **una nueva
versión del compilador** construido en los Talleres 1 y 2.

El tema del Grupo F es la **gestión de memoria dinámica**. El problema
concreto es:

> Dotar al lenguaje DUOXC de reserva y liberación **manual** de memoria en
> tiempo de ejecución, con `malloc(bytes)` y `free(puntero)` al estilo de C,
> de forma que los programas puedan crear estructuras cuyo tamaño o duración
> no se conocen al compilar (arreglos de tamaño variable, listas enlazadas,
> nodos de árboles), y que la memoria liberada se pueda **reutilizar**.

## 2. Situación de partida (versión 1.1)

Al terminar el Taller 2 el compilador YACC (`02_compilador/04_yacc_generador/`)
ya tenía una idea de montículo, pero incompleta:

```asm
dx_rt_new:          ; "new": solo baja un puntero
    LOAD dx_HEAP
    LOAD dx_R1
    SUB
    STORE dx_HEAP
    STORE dx_RV
    RET
dx_rt_free:         ; "free": no hacía nada
    RET
```

| Limitación de la v1.1 | Consecuencia |
| --- | --- |
| `new` era un asignador de "puntero que avanza" (*bump allocator*) | Cada reserva consumía memoria nueva |
| `free` era un `RET` vacío | La memoria liberada **nunca** se reutilizaba |
| Sin metadatos por bloque | Imposible detectar doble `free` o punteros inválidos |
| Sin control de la frontera con la pila de marcos | Una recursión profunda podía pisar datos del montículo sin aviso |
| `new` y `free` eran palabras reservadas | Sintaxis distinta de la de C |
| Sin herramienta para observar el montículo | No se podía verificar ni enseñar el estado de la memoria |

Un programa que reserva y libera en un ciclo terminaba agotando los 64 KiB
aunque en cada momento usara muy poca memoria.

## 3. Requerimientos

### 3.1 Funcionales

| Id | Requerimiento |
| --- | --- |
| RF1 | `malloc(bytes)` reserva un bloque de al menos `bytes` bytes alineado a 8 y devuelve su dirección. |
| RF2 | `malloc` devuelve `null` cuando no hay espacio, sin dañar el montículo ni la pila. |
| RF3 | `free(p)` devuelve el bloque para que otra reserva lo pueda usar. |
| RF4 | `free(null)` no hace nada. |
| RF5 | Al liberar, los bloques libres vecinos se fusionan (coalescencia). |
| RF6 | Un bloque libre más grande que lo pedido se divide y el resto sigue disponible. |
| RF7 | Se detectan el doble `free` y el `free` de un puntero inválido; el programa se detiene con un mensaje. |
| RF8 | El montículo nunca invade la pila de marcos ni la pila invade el montículo. |
| RF9 | El compilador acepta `malloc`, `free`, `sizeof`, `null`, punteros a `struct` e indexación de punteros (`v[i]`). |
| RF10 | El estado del montículo se puede observar en el visor gráfico y en consola. |

### 3.2 No funcionales

| Id | Requerimiento |
| --- | --- |
| RNF1 | No se modifica la ISA de DUOS (48 instrucciones); todo se implementa en software. |
| RNF2 | Solo se usa la instalación estándar de Python y C más las herramientas de LEX/YACC permitidas. |
| RNF3 | El asignador se escribe una vez, como biblioteca precompilada (`memoria.lib`), y la enlaza el compilador. |
| RNF4 | `free` en tiempo constante; `malloc` lineal en el número de bloques libres. |
| RNF5 | Cada componente tiene pruebas automáticas reproducibles. |

## 4. Alcance

Incluido en el prototipo:

- `malloc`/`free` como funciones predefinidas del lenguaje.
- Asignador con lista libre explícita, primer ajuste, cabecera y pie,
  división y coalescencia inmediata.
- Control de colisión pila–montículo en cada `malloc` y en el prólogo de
  cada función.
- Lector del montículo (`monticulo.py`) y pestaña **Montículo (heap)** en el
  visor Tkinter.

Fuera del alcance (se discuten como trabajo futuro en el documento 05):
`realloc`/`calloc`, compactación, recolección de basura, asignación
concurrente entre los dos núcleos (`LOCK`) y detección de punteros colgantes.

## 5. Justificación de las decisiones

| Decisión | Alternativas consideradas | Por qué se eligió |
| --- | --- | --- |
| **Gestión manual** (`malloc`/`free`) | Recolector de basura, conteo de referencias | En DUOS una palabra no indica si es un puntero; un recolector exigiría etiquetar toda la memoria. La gestión manual es la que corresponde a un lenguaje tipo C. |
| **Lista libre explícita doblemente enlazada** | Lista implícita, listas segregadas, *buddy* | Solo recorre bloques libres; quitar un bloque de la lista es O(1); no gasta memoria extra. Las listas segregadas y el *buddy* son más complejos de lo que justifica un montículo de ~55 KiB. |
| **Primer ajuste** | Mejor ajuste, siguiente ajuste | Es determinista y fácil de seguir en una prueba de escritorio; el mejor ajuste siempre recorre toda la lista. |
| **Cabecera + pie** (etiquetas de frontera) | Solo cabecera | El pie permite fusionar con el vecino anterior en O(1). |
| **Tamaños en palabras de 64 bits** | Tamaños en bytes | La máquina direcciona palabras de 8 bytes; así el bit 0 queda libre para marcar "ocupado". |
| **`malloc` recibe bytes** | Recibir palabras o elementos | Es la convención de C y combina con `sizeof`. |
| **Montículo hacia abajo desde `0xF000`** | Zona fija, crecer hacia arriba | La pila de marcos crece hacia arriba desde el final de la imagen; crecer en sentidos opuestos aprovecha todo el espacio intermedio. |
| **Guarda de 256 bytes** | Sin guarda | Deja margen para el siguiente marco antes de declarar falta de memoria. |
| **Biblioteca `memoria.lib`** | Generar el asignador en cada programa | El algoritmo se escribe y prueba una sola vez; el compilador solo emite llamadas. |
| **`malloc` y `free` como identificadores** | Palabras reservadas (`new`) | La gramática no cambia: son llamadas a función comunes que el semántico reconoce. |
| **Lector del montículo separado del visor** | Leer la RAM dentro de Tkinter | Permite probar la lectura sin interfaz gráfica y usarla en consola (`--heap`). |
| **Cargador absoluto; la reubicación la hace el ensamblador al enlazar** | Ensamblador que emita código relativo y cargador reubicable | Ver §5.1. |

### 5.1 Cargador absoluto frente a cargador reubicable

En la versión actual el ensamblador entrega el programa **ya enlazado y con
direcciones absolutas** para la base fija `0x1000`, y `04_cargador/cargador.py`
es un **cargador absoluto**: copia los bytes en la RAM desde `0x1000` y pone
el `PC` en el inicio. La reubicación existe, pero ocurre **en tiempo de
enlace y dentro del ensamblador**. Cada biblioteca precompilada (`memoria.lib`,
`fpu.lib`, …) se genera con registros de reubicación (`REUBICA`, coeficiente
de reubicación según Beck, *System Software*, §2.3). Al enlazarla, el
ensamblador suma a esas direcciones el lugar donde quedó la biblioteca,
después del programa.

El diseño clásico separaría las dos tareas: el ensamblador emitiría código
**relativo** (desde 0) junto con su tabla de reubicación, y un **cargador
reubicable** sumaría la base real al montar el programa. Esto permitiría
cargar el programa en cualquier dirección.

Se mantuvo el cargador absoluto en esta entrega por tres razones:

1. **DUOS ejecuta un solo programa de usuario y siempre en `0x1000`.** El
   mini-SO no asigna particiones ni carga varios programas a la vez, así que
   un cargador reubicable no cambiaría ningún resultado.
2. **El montículo no depende de dónde se cargue el programa.** El asignador
   trabaja con `dx_MM_BASE`, que siempre parte de `0xF000`, y con la frontera
   `dx_SPS`, que el programa calcula en ejecución desde `__FIN_IMAGEN`.
3. **El mecanismo ya está implementado y probado** (los registros `REUBICA`
   de las bibliotecas). Pasar a un cargador reubicable consiste en mover la
   aplicación de esos registros del ensamblador al cargador y emitir también
   la tabla del programa de usuario. Queda como trabajo futuro (documento 05,
   §14), sin riesgo para la funcionalidad de memoria dinámica que se entrega.

## 6. Relación con los temas del curso

| Tema del curso | Dónde aparece en el proyecto |
| --- | --- |
| Análisis léxico (FLEX) | `duoxc.l`: `new`/`free` dejan de ser palabras reservadas |
| Gramáticas libres de contexto, YACC | `duoxc.y`: `malloc(...)` es una `postfixExpression` |
| Análisis semántico y tipos | `semantico.c`: tipos de los argumentos, `void*` → `T*`, `sizeof` |
| Generación de código | `generador.c`: llamadas al runtime y control pila/montículo |
| Preprocesador | `#include <memoria>` y `#DEFINE` en los programas de prueba |
| Ensamblador y enlazador | `memoria.lib` se enlaza y reubica como biblioteca precompilada |
| Arquitectura de la máquina | Mapa de memoria de DUOS, `LOAD_OFF`/`STORE_OFF`, palabras de 64 bits |
| Estructuras de datos | Lista doblemente enlazada, listas y arreglos dinámicos en las pruebas |
| Matemáticas discretas / análisis de algoritmos | Complejidad O(n) y O(1), medida de fragmentación |
