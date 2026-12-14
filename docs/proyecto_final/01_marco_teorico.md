# Marco teórico

Este documento reúne los conceptos en los que se apoya el proyecto final:
la gestión manual de memoria dinámica (`malloc` / `free`) en el lenguaje
DUOXC y su implementación en la máquina DUOS.

## 1. Organización de la memoria de un programa

Un programa compilado usa tres clases de almacenamiento [1, cap. 7]:

| Clase | Cuándo se decide el tamaño | Cuándo se libera | Ejemplo en DUOXC |
| --- | --- | --- | --- |
| **Estática** | Al compilar | Nunca (dura todo el programa) | cadenas, constantes `.DOUBLE`, variables `.VAR` |
| **Pila (automática)** | Al compilar, por función | Al salir de la función | parámetros y variables locales en el marco `dx_FP` |
| **Montículo (dinámica)** | Al ejecutar | Cuando el programa lo pide | `int* v = malloc(n * sizeof(int));` |

La pila es rápida y no necesita administración, pero solo sirve para datos
cuyo tamaño se conoce al compilar y cuya vida termina con la función. Cuando
el tamaño depende de la entrada (un arreglo de `n` elementos) o el dato debe
sobrevivir a la función que lo creó (un nodo de una lista), hace falta el
**montículo** (*heap*): una zona de memoria de la que el programa pide y
devuelve bloques en cualquier orden.

## 2. Gestión manual y gestión automática

| Enfoque | Quién libera | Ventajas | Desventajas |
| --- | --- | --- | --- |
| **Manual** (C: `malloc`/`free`) | El programador | Costo predecible, sin pausas, runtime pequeño | Fugas, doble liberación, punteros colgantes |
| **Conteo de referencias** | El runtime, al llegar a 0 | Liberación inmediata | No libera ciclos; costo en cada asignación de puntero |
| **Recolector de basura** (marcado y barrido, copia) | El runtime, por alcanzabilidad | Elimina fugas y punteros colgantes | Necesita conocer todos los punteros; pausas; más memoria |

DUOXC adopta la **gestión manual** porque es la que se puede implementar
sobre una máquina de pila sin información de tipos en tiempo de ejecución:
un recolector necesitaría saber qué palabras de la RAM son punteros, y en
DUOS una palabra de 64 bits es solo un número.

## 3. La interfaz `malloc` / `free`

La interfaz sigue la de C [2, §8.7]:

- `malloc(n)` reserva un bloque de **al menos `n` bytes** y devuelve la
  dirección de su primer byte útil, o `null` si no hay memoria.
- `free(p)` devuelve al asignador el bloque que empieza en `p`; `p` debe ser
  exactamente un valor devuelto antes por `malloc`. `free(null)` no hace nada.
- `sizeof(T)` calcula, al compilar, el tamaño de un tipo; por eso se escribe
  `malloc(n * sizeof(int))`.

El contenido del bloque no se inicializa y el programador es responsable de
llamar a `free` exactamente una vez por cada `malloc`.

## 4. Asignadores de memoria

Un **asignador** (*allocator*) administra el montículo. Debe cumplir dos metas
que compiten entre sí [3, §9.9]: **rapidez** (pocas instrucciones por
operación) y **buen aprovechamiento** (poca memoria desperdiciada).

### 4.1 Bloques, cabeceras y alineación

Cada bloque lleva metadatos junto a los datos del usuario. El esquema más
usado es una **cabecera** con el tamaño del bloque y un bit que dice si está
ocupado. Como los tamaños son múltiplos de la alineación (8 bytes en DUOS),
los bits bajos del tamaño siempre valen 0 y uno de ellos se reutiliza como
bit de "ocupado".

### 4.2 Etiquetas de frontera (*boundary tags*)

Knuth propuso copiar la cabecera al final del bloque como **pie** [4, §2.5].
Con el pie, desde cualquier bloque se puede saber dónde empieza el vecino
anterior en tiempo constante, lo que hace posible fusionar bloques libres
contiguos sin recorrer el montículo.

### 4.3 Listas de bloques libres

| Organización | Idea | Costo de `malloc` |
| --- | --- | --- |
| Lista implícita | Se recorren todos los bloques, libres y ocupados | O(bloques totales) |
| **Lista libre explícita** | Los bloques libres se enlazan entre sí usando su propio espacio (punteros `next`/`prev`) | O(bloques libres) |
| Listas segregadas | Una lista por clase de tamaño | Casi O(1) |
| Sistema *buddy* | Bloques de tamaño potencia de 2 que se dividen y fusionan por parejas | O(log n) |

Como un bloque libre no guarda datos del usuario, la lista explícita no
gasta memoria extra: los enlaces viven dentro del bloque libre.

### 4.4 Políticas de ubicación

| Política | Elige | Comportamiento conocido [5] |
| --- | --- | --- |
| **Primer ajuste** (*first fit*) | El primer bloque libre suficiente | Simple y rápida; tiende a fragmentar el inicio de la lista |
| Siguiente ajuste (*next fit*) | Igual, pero continúa donde quedó la última búsqueda | Más rápida, peor fragmentación |
| Mejor ajuste (*best fit*) | El bloque suficiente más pequeño | Buena utilización; recorre toda la lista |
| Peor ajuste (*worst fit*) | El bloque más grande | En general la peor utilización |

### 4.5 División y coalescencia

- **División** (*splitting*): si el bloque elegido es mucho mayor que lo
  pedido, se parte en un bloque ocupado del tamaño justo y un resto libre.
- **Coalescencia** (*coalescing*): al liberar un bloque se fusiona con sus
  vecinos libres. Puede ser **inmediata** (en cada `free`) o **diferida**.

### 4.6 Fragmentación

- **Interna**: memoria desperdiciada *dentro* de un bloque (por redondeo a la
  alineación o por el tamaño mínimo del bloque).
- **Externa**: hay suficiente memoria libre en total, pero repartida en huecos
  que por separado no alcanzan. Una medida usual es

  `fragmentación externa = 1 − (mayor hueco libre / total libre)`

  que vale 0 % cuando toda la memoria libre está en un solo bloque.

## 5. Errores clásicos de la memoria manual

| Error | Descripción | Cómo se puede detectar |
| --- | --- | --- |
| **Fuga** (*memory leak*) | Un bloque nunca se libera | Inspeccionando el montículo al terminar |
| **Doble liberación** | `free(p)` dos veces sobre el mismo bloque | Revisando el bit de ocupado del bloque |
| **Liberación inválida** | `free` de un puntero que no viene de `malloc` | Alineación, rango y coincidencia cabecera/pie |
| **Puntero colgante** | Usar `p` después de `free(p)` | No se detecta sin ayuda del runtime |
| **Agotamiento** | No queda espacio | `malloc` devuelve `null` |
| **Colisión pila–montículo** | La pila y el montículo crecen uno sobre el otro | Comparando sus fronteras con una zona de guarda |

## 6. Memoria dinámica y compiladores

La memoria dinámica toca todas las fases del compilador [1]:

- **Léxico y sintaxis**: `malloc` y `free` pueden ser palabras reservadas o
  funciones predefinidas; en DUOXC son identificadores comunes que se
  reconocen como llamadas a función.
- **Semántica**: se comprueba el número y el tipo de los argumentos, se
  calcula `sizeof` y se decide la compatibilidad de `void*` con `T*`.
- **Generación de código**: la llamada se traduce a una invocación de la
  **biblioteca de tiempo de ejecución** (*runtime*), que es la que contiene el
  asignador.
- **Enlace**: el ensamblador o enlazador incorpora la biblioteca precompilada
  y reubica sus direcciones.

## 7. La máquina DUOS

DUOS es la máquina diseñada por el grupo en las Tareas 9 y 10 (ver
`docs/ISA_CPU.md`):

- máquina de pila de 64 bits con dos registros de pila (TOS y NOS);
- 64 KiB de RAM, palabra de 8 bytes, *big-endian*;
- programas desde `0x1000`; `0xF000–0xFFFF` es la pila del sistema;
- 48 instrucciones; `LOAD`/`STORE` solo admiten dirección inmediata, y el
  acceso indirecto se hace con `LOAD_OFF`/`STORE_OFF` sobre `BP`.

Para el asignador esto significa que todo puntero es una dirección absoluta
de 16 bits dentro de una palabra de 64, que los tamaños se manejan en
palabras de 8 bytes y que cada acceso indirecto (leer una cabecera, seguir un
`next`) cuesta varias instrucciones.

## 8. Complejidad

Con `n` = número de bloques en la lista libre:

| Operación | Primer ajuste con lista explícita y etiquetas de frontera |
| --- | --- |
| `malloc` | O(n) en el peor caso (recorre la lista) |
| `free` con coalescencia | O(1) (pie del vecino + lista doblemente enlazada) |
| División | O(1) |

Esta predicción se verifica experimentalmente en el documento 06.

## Referencias

1. A. V. Aho, M. S. Lam, R. Sethi y J. D. Ullman. *Compilers: Principles,
   Techniques, and Tools*, 2.ª ed. Addison-Wesley, 2006. Cap. 7 (entornos de
   ejecución).
2. B. W. Kernighan y D. M. Ritchie. *The C Programming Language*, 2.ª ed.
   Prentice Hall, 1988. §8.7 (un asignador de memoria).
3. R. E. Bryant y D. R. O'Hallaron. *Computer Systems: A Programmer's
   Perspective*, 3.ª ed. Pearson, 2016. §9.9 (asignación dinámica).
4. D. E. Knuth. *The Art of Computer Programming*, vol. 1, 3.ª ed.
   Addison-Wesley, 1997. §2.5 (asignación dinámica de almacenamiento).
5. P. R. Wilson, M. S. Johnstone, M. Neely y D. Boles. "Dynamic Storage
   Allocation: A Survey and Critical Review". *International Workshop on
   Memory Management*, LNCS 986, 1995.
