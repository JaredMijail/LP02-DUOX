# Implementación detallada del gestor de memoria

## 1. Archivos de la solución

| Archivo | Papel |
| --- | --- |
| `03_ensamblador/bibliotecas/fuentes/memoria.asm` | Fuente del asignador. |
| `03_ensamblador/bibliotecas/memoria.lib` | Biblioteca precompilada que enlaza el compilador. |
| `02_compilador/04_yacc_generador/duoxc.l` | Elimina `new`/`free` de las palabras reservadas. |
| `02_compilador/04_yacc_generador/duoxc.y` | `malloc(...)` y `free(...)` son llamadas normales. |
| `02_compilador/04_yacc_generador/semantico.c` | Valida las funciones predefinidas y el tipo `void*`. |
| `02_compilador/04_yacc_generador/generador.c` | Genera las llamadas al runtime y el control pila/heap. |
| `05_emulador_duos/monticulo.py` | Reconstruye los bloques para el visor y las pruebas. |
| `05_emulador_duos/visor.py` | Pestaña gráfica del montículo. |
| `05_emulador_duos/pruebas/prueba_memoria.py` | Pruebas del asignador y del lector. |

## 2. Formato binario de un bloque

Todas las cantidades se manejan en **palabras de 64 bits** dentro del
asignador. `malloc` recibe bytes y los redondea hacia arriba a palabras.

```text
dirección B:
    +0    cabecera = (tamaño_palabras << 1) | usado
    +8    payload[0]
    +16   payload[1]
    ...
    +8*(t-1)  pie = copia exacta de la cabecera
```

- `t = tamaño_palabras` incluye cabecera, payload y pie.
- bit 0 de la cabecera: `1` = ocupado, `0` = libre.
- `t >= 4` siempre.
- payload útil = `t - 2` palabras.
- bloque mínimo: 4 palabras = 32 bytes; payload mínimo = 2 palabras = 16 bytes.
- Un bloque libre usa las dos primeras palabras del payload:

```text
B+8    next  (siguiente bloque libre o 0)
B+16   prev  (bloque libre anterior o 0)
```

### Por qué cabecera y pie

El pie permite encontrar el tamaño del bloque anterior sin recorrer todo el
heap:

```text
tamaño_anterior = MEM[B-8] >> 1
inicio_anterior = B - 8 * tamaño_anterior
```

Eso hace que `free` pueda coalescer con el vecino izquierdo en tiempo
constante.

## 3. Estado global

`memoria.lib` exporta estas palabras:

| Símbolo | Uso |
| --- | --- |
| `dx_MM_BASE` | Dirección más baja del tramo gestionado. Inicialmente `0xF000`. |
| `dx_MM_LIBRE` | Cabeza de la lista de bloques libres; `0` = lista vacía. |
| `dx_MM_SIZE` | Entrada de `malloc`: bytes pedidos. |
| `dx_MM_STACK` | Entrada de `malloc`: valor actual de `dx_SPS`. |
| `dx_MM_RES` | Salida de `malloc`: puntero o `0`. |
| `dx_MM_ARG` | Entrada de `free`: puntero a liberar. |
| `dx_MM_STATUS` | Resultado: 0 OK, 1 sin memoria, 2 inválido, 3 doble free. |
| `dx_MM_OP` | Última operación: 1 = malloc, 2 = free. |
| `dx_MM_OP_DIR` | Dirección del último bloque operado. |
| `dx_MM_OP_PAL` | Palabras de payload del último bloque operado. |

Además hay temporales internos (`dx_MM_T0` … `dx_MM_NB`) que no deben usarse
desde el programa.

## 4. API

### `malloc(bytes)`

```asm
LOAD valor            ; bytes
STORE dx_MM_SIZE
LOAD dx_SPS
STORE dx_MM_STACK
CALL dx_mm_malloc
LOAD dx_MM_RES        ; puntero o 0
```

### `free(puntero)`

```asm
LOAD puntero
STORE dx_MM_ARG
CALL dx_mm_free
```

`free(null)` termina con estado 0 sin modificar el heap.

## 5. Algoritmo de `malloc`

```text
malloc(bytes):
    status = 0; res = 0
    si bytes < 0: status = 1; return 0
    palabras = (bytes + 7) >> 3
    total = palabras + 2
    si total < 4: total = 4

    para cada bloque libre B de la lista:
        t = cabecera(B) >> 1
        si t >= total:
            quitar B de la lista
            si t - total >= 4:
                dividir:
                    bloque ocupado B de tamaño total
                    bloque libre R = B + 8*total de tamaño t-total
                    insertar R en la lista
                    res = B + 8
                    payload = total - 2
            si no:
                marcar B ocupado con tamaño t
                res = B + 8
                payload = t - 2
            return res

    extender:
        bytes_bloque = 8 * total
        nueva_base = dx_MM_BASE - bytes_bloque
        si nueva_base < dx_MM_STACK + 256:
            status = 1
            return 0
        dx_MM_BASE = nueva_base
        escribir bloque ocupado de tamaño total en nueva_base
        res = nueva_base + 8
        payload = total - 2
        return res
```

La división deja la parte ocupada en la dirección más baja del bloque libre y
el resto libre en la parte alta. El resto se inserta al inicio de la lista.

## 6. Algoritmo de `free`

```text
free(p):
    status = 0
    si p == 0: return
    si p no está alineado a 8: status = 2; return
    B = p - 8
    si B < dx_MM_BASE: status = 2; return
    t = cabecera(B) >> 1
    usado = cabecera(B) & 1
    si t < 4: status = 2; return
    si B + 8*t > 0xF000: status = 2; return
    si pie(B) != cabecera(B): status = 2; return
    si usado == 0: status = 3; return

    marcar B libre
    si B > dx_MM_BASE y el vecino izquierdo está libre:
        quitar el vecino de la lista
        B = inicio_del_vecino
        t = t + tamaño_del_vecino
    si B + 8*t < 0xF000 y el vecino derecho está libre:
        quitar el vecino de la lista
        t = t + tamaño_del_vecino
    escribir cabecera/pie del bloque fusionado

    si B == dx_MM_BASE:
        dx_MM_BASE = B + 8*t      ; se devuelve el tramo inferior
        no insertar en la lista
    si no:
        insertar B al inicio de la lista libre
```

### Lista libre doblemente enlazada

`insertar_libre(Q)`:

```text
next = dx_MM_LIBRE
MEM[Q+8]  = next
MEM[Q+16] = 0
si next != 0: MEM[next+16] = Q
dx_MM_LIBRE = Q
```

`quitar_libre(Q)`:

```text
next = MEM[Q+8]
prev = MEM[Q+16]
si prev == 0: dx_MM_LIBRE = next
si no:        MEM[prev+8] = next
si next != 0: MEM[next+16] = prev
```

## 7. Control pila/montículo

El montículo no puede bajar más allá de la pila de marcos:

```text
nueva_base >= dx_SPS + 256
```

El compilador pasa `dx_SPS` antes de cada `malloc`. Además, en el prólogo de
cada función con heap se comprueba:

```text
dx_SPS <= dx_MM_BASE - 256
```

Si no se cumple, el programa imprime un diagnóstico y se detiene. Esto cubre
el caso de una recursión que crece después de haber reservado memoria.

## 8. Integración con el compilador YACC

### Léxico y gramática

`new` y `free` ya no se reconocen como palabras reservadas. `malloc` y `free`
son identificadores normales seguidos de una lista de argumentos:

```text
postfixExpression: postfixExpression '(' optArgumentList ')'
```

### Semántica

- `malloc(expr)`:
  - exige exactamente un argumento entero;
  - devuelve `void*`;
  - activa `usa_heap`.
- `free(expr)`:
  - exige exactamente un argumento puntero;
  - devuelve `void`;
  - activa `usa_heap`.
- `void*` se puede asignar a cualquier `T*`.
- La indexación de punteros permite usar `malloc` como arreglo dinámico.

### Generación

`malloc`:

```asm
<evaluar bytes>
STORE dx_MM_SIZE
LOAD dx_SPS
STORE dx_MM_STACK
CALL dx_mm_malloc
LOAD dx_MM_RES
```

`free`:

```asm
<evaluar puntero>
STORE dx_MM_ARG
CALL dx_mm_free
LOAD dx_MM_STATUS
; si es 2 o 3: imprimir diagnóstico y HALT
```

`malloc` devuelve `null` si no hay memoria; el programa puede comprobarlo con
`if p == null`. Un `free` inválido o un doble `free` detiene la ejecución con
un mensaje de error.

Al final del `.asm` se emite `#include <memoria>` cuando el programa usa heap.
El ensamblador enlaza `memoria.lib`, reubica sus etiquetas y resuelve las
referencias internas.

## 9. Traza con direcciones reales

### Reserva de 24 bytes

`malloc(24)` pide 3 palabras de payload:

```text
total = 3 + 2 = 5 palabras = 40 bytes
base  = 0xF000 - 40 = 0xEFD8
```

| Dirección | Contenido |
| --- | --- |
| `0xEFD8` | cabecera `(5 << 1) | 1 = 0x0B` |
| `0xEFE0` | payload[0] |
| `0xEFE8` | payload[1] |
| `0xEFF0` | payload[2] |
| `0xEFF8` | pie `0x0B` |
| `0xF000` | fin del bloque / tope |

El puntero devuelto es `0xEFE0`.

### Segunda reserva de 16 bytes

```text
total = 2 + 2 = 4 palabras = 32 bytes
base  = 0xEFD8 - 32 = 0xEFB8
puntero = 0xEFC0
cabecera = (4 << 1) | 1 = 0x09
```

### Liberar la primera y luego la segunda

1. `free(0xEFE0)` marca el bloque `0xEFD8` como libre:
   cabecera/pie `0x0A`, `next` y `prev` en `0xEFE0`/`0xEFE8`.
2. `free(0xEFC0)` marca `0xEFB8` libre y coalesce con el vecino derecho
   (`0xEFD8`). El bloque fusionado mide 9 palabras.
3. Como el bloque fusionado empieza en `dx_MM_BASE`, se devuelve el tramo:
   `dx_MM_BASE = 0xF000` y el bloque no se inserta en la lista.

### División real de una prueba

Antes:

```text
0xEF90  bloque p3 de 4 palabras (ocupado)
0xEFB0  bloque p2 de 10 palabras (ocupado, 64 bytes)
0xEFE0  bloque p1 de 4 palabras (ocupado)
```

Después de `free(p2)` y `malloc(16)`:

```text
0xEFB0  bloque p4 de 4 palabras (ocupado)
0xEFD0  bloque libre de 6 palabras
0xEFE0  bloque p1 de 4 palabras (ocupado)
```

El resto libre conserva el `next`/`prev` de la lista.

## 10. Complejidad

| Operación | Coste |
| --- | --- |
| `malloc` con bloque libre | O(n) por el primer ajuste en la lista. |
| División | O(1). |
| `free` | O(1) para coalescer y quitar de la lista doblemente enlazada. |
| Extender el heap | O(1). |
| Lectura del visor | O(n) sobre los bloques del tramo gestionado. |

## 11. Errores y límites

| Código | Significado | Efecto |
| --- | --- | --- |
| 0 | OK | Operación realizada. |
| 1 | Sin memoria o tamaño inválido | `malloc` devuelve `null`; no mueve la base. |
| 2 | Puntero inválido | `free` no modifica el heap. |
| 3 | Doble `free` | `free` no modifica el heap. |

Límites conocidos:

- No hay `realloc` ni `calloc`.
- No hay compactación: no se mueven bloques ocupados.
- La fragmentación externa se reduce con coalescencia, pero puede persistir.
- `free` exige el puntero exacto devuelto por `malloc`.
- El asignador es para un solo núcleo; no usa `LOCK`.

## 12. Pruebas

`05_emulador_duos/pruebas/prueba_memoria.py` comprueba:

1. dos reservas distintas y alineadas;
2. formato de cabecera/pie y tamaños;
3. reutilización de un bloque liberado;
4. división de un bloque con resto libre;
5. coalescencia izquierda/derecha;
6. `free(null)`;
7. doble `free`;
8. puntero inválido;
9. agotamiento sin invadir la pila;
10. lectura del heap con `monticulo.py`.

El compilador se prueba con
`02_compilador/04_yacc_generador/pruebas/ejecutar_pruebas.py`, que compila y
ejecuta los seis programas de `pruebas/`, incluido
`prueba6_memoria_dinamica.dx`.
