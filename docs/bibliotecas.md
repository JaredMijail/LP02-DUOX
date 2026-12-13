# Bibliotecas precompiladas de DUOS

## 1. La idea

Las bibliotecas escritas para el lenguaje de la máquina (`macros`, `fpu`,
`mate`, `memoria` y `estructuras`) **ya están compiladas**. Un programa no vuelve a
ensamblar su texto cada vez: el preprocesador le pasa al ensamblador la
biblioteca compilada y el ensamblador la une al programa.

Es lo mismo que hace C con `#include <math.h>` + `libm.a`: el encabezado dice
qué hay en la biblioteca y el código ya compilado se enlaza al final. En DUOS
las dos partes viajan en un solo archivo `.lib`:

| Parte | Qué contiene | Por qué |
| --- | --- | --- |
| **Interfaz** | constantes (`.EQU`), macros (como texto) y los símbolos que exporta | Las macros no se pueden precompilar: se expanden en el programa que las usa, con sus argumentos. |
| **Código** | código de máquina ya ensamblado, tabla de reubicación y referencias a otras bibliotecas | Las subrutinas (el FPU, las rutinas de `mate`) se ensamblan una sola vez. |

```
                     una vez                                       cada programa
bibliotecas/fuentes/fpu.asm ──ensamblador.py --bibliotecas──▶ bibliotecas/fpu.lib
                                                                   │
programa.asm:  #include <fpu> ──pp──▶ .BIBLIOTECA ".../fpu.lib" ──ensamblador──▶ programa + fpu (enlazados)
```

## 2. Qué hace cada módulo

**Preprocesador (`preprocesador/src/pp.l`, `incluir_biblioteca`).** Para
`#include <fpu>`, `#include "fpu.inc"` o `.INCLUDE "fpu.asm"` busca `fpu.lib`
(nombre base sin extensión + `.lib`) en el directorio de quien incluye (solo
con comillas) y en los `-I`. Si la encuentra, **no copia texto**: escribe una
línea `.BIBLIOTECA "ruta/real/fpu.lib"` una sola vez aunque se pida varias
veces. Si no hay `.lib`, incluye el archivo como texto, como siempre.

**Ensamblador (`src/lp02_duox/ensamblador.py`).**

1. Al encontrar `.BIBLIOTECA`, lee el `.lib` (`biblioteca.py`), carga primero
   las bibliotecas que requiere (`REQUIERE`) y registra sus constantes, macros y
   símbolos. Desde ese momento el programa puede usar las macros (`FADDV`,
   `IPRINTV`, ...) y nombrar sus etiquetas (`fpu_fadd`).
2. Hace el paso 1 del programa. Si una etiqueta, variable o `.EQU` del
   programa tiene el mismo nombre que algo de una biblioteca, es un error.
3. **Ubica** las bibliotecas una tras otra después del programa, en el orden en
   que se cargaron (dependencias primero), y calcula la dirección final de cada
   símbolo exportado.
4. Hace el paso 2 del programa (ya conoce esas direcciones).
5. **Enlaza** el código de cada biblioteca: le suma a cada campo de `REUBICA`
   la distancia entre 0x1000 (donde se compiló) y su dirección real, y a cada
   `EXTREF` la dirección del símbolo de otra biblioteca. El resultado se pega
   al final del código del programa.

**Cargador (`cargador.py`).** Recibe el código ya enlazado y lo copia desde
0x1000. No necesita saber nada de bibliotecas.

## 3. Formato DUOS-LIB

Texto, una declaración por línea; `;` inicia un comentario. Se lee con un
analizador léxico hecho con `lex.py` (PLY), igual que el ensamblador.

| Declaración | Significado |
| --- | --- |
| `BIBLIOTECA nombre` | Primera línea. |
| `REQUIERE otra` | Biblioteca que hay que cargar antes (`fpu` requiere `macros`). |
| `CONSTANTE nombre, valor` | Un `.EQU` exportado, ya evaluado. |
| `MACRO nombre p1, p2` / `CUERPO "línea"` ... / `FINMACRO` | Una macro exportada; cada línea del cuerpo es una cadena JSON. |
| `TAMANO n` | Bytes de código y datos. |
| `GLOBAL nombre, desplazamiento` | Etiqueta exportada, desde el inicio de la biblioteca. |
| `CODIGO #hex` | El código de máquina, en tramos de 32 bytes. |
| `REUBICA d1, d2, ...` | Campos de 8 bytes que contienen una dirección propia (compilada como si la biblioteca empezara en 0x1000). |
| `EXTREF d, símbolo` | Campo que debe valer la dirección de un símbolo de otra biblioteca (más lo que ya tiene). |
| `LINEA d, tam, "origen", "texto"` | De qué archivo y línea salió cada instrucción: el listado `.lst` y el visor muestran el código de la biblioteca con su fuente. |
| `FIN` | Última línea (si falta, el archivo está incompleto). |

Ejemplo (comienzo de `fpu.lib`):

```
BIBLIOTECA fpu
REQUIERE macros
CONSTANTE OFF, 4096
CONSTANTE HID, 4503599627370496
MACRO UNPACK x, s, e, f
CUERPO "    SHRI \\s, \\x, 63"
...
FINMACRO
TAMANO 13960
GLOBAL fpu_fadd, 0x0D85
CODIGO #100000000000000001150000000000004488140000...
REUBICA 0x000A, 0x0013, 0x001C, 0x0025, 0x0057, 0x0060, 0x0073, 0x007C
LINEA 0x0000, 9, "fpu.asm:76", "  PUSH 1"
FIN
```

`mate.lib` tiene 122 `EXTREF`: sus rutinas usan los registros del FPU (`FA`,
`FB`, `FR`) que están en `fpu.lib`.

## 4. Cómo se sabe qué reubicar

Al evaluar cada expresión, el ensamblador lleva un **coeficiente de
reubicación** (`Valor.r` en `ensamblador.py`, técnica de Beck, *System
Software*, §2.3): cuántas veces aparece "la base del programa" en el valor.

* `PUSH 5` → `r = 0`: constante, no se toca.
* `JMP ciclo`, `.WORD tabla + 8` → `r = 1`: dirección propia → `REUBICA`.
* `.WORD fin - inicio` → `r = 1 - 1 = 0`: diferencia de direcciones, constante.
* `LOAD FA` dentro de `mate` → símbolo de otra biblioteca → `EXTREF`.
* `etiqueta * 2` → no es reubicable: al compilar la biblioteca es un error.

## 5. Las bibliotecas del lenguaje

| Biblioteca | Fuente | Código | Contenido |
| --- | --- | --- | --- |
| `macros.lib` | `bibliotecas/fuentes/macros.inc` | 0 bytes | 47 macros (memoria a memoria, comparaciones, `CALL` por vector, interfaz del FPU) y 20 constantes |
| `fpu.lib` | `bibliotecas/fuentes/fpu.asm` | 13 960 bytes | el FPU IEEE 754 (FADD ... FHEX, PRINTU); requiere `macros` |
| `mate.lib` | `bibliotecas/fuentes/mate.inc` | 7 030 bytes | 40 instrucciones matemáticas (macros) y sus subrutinas; requiere `macros` y `fpu` |
| `memoria.lib` | `bibliotecas/fuentes/memoria.asm` | 4 112 bytes | `malloc`, `free`, lista libre, división y coalescencia del montículo |
| `estructuras.lib` | `tarea29/lib/estructuras.inc` | 0 bytes | listas y matrices (macros) de la Tarea 29; requiere `macros` |

Se recompilan todas, en orden, con:

```bash
cd src/lp02_duox
python3 ensamblador.py --bibliotecas
```

`pruebas/prueba_bibliotecas.py` falla si alguna `.lib` no está al día con su
fuente.

## 6. Garantía: enlazar = incluir el texto

Como el código de la biblioteca se coloca justo donde antes quedaba el
`.INCLUDE "fpu.asm"` (al final del programa), el binario es **idéntico byte a
byte** al de la versión 1 en `heron`, `demo_fpu`, `brun` y los cuatro
programas de la Tarea 29. `prueba_mate` tiene el mismo tamaño y la misma
salida; solo cambia el orden (ahora `fpu` va antes que `mate`, porque `mate`
la requiere). `pruebas/prueba_bibliotecas.py` comprueba la equivalencia con
`heron.asm`.

## 7. Límites

* Las macros viajan como texto: se expanden en el programa, como siempre.
* La configuración que una biblioteca toma de `#define` (por ejemplo
  `ED_ZONA` de `estructuras`) queda fija al compilarla. Para cambiarla hay que
  editar la fuente y recompilar.
* Un `#include` de la **fuente** de una biblioteca (`.INCLUDE "fpu.asm"`)
  también se resuelve a `fpu.lib` mientras exista: la versión compilada tiene
  prioridad.
* Todas las bibliotecas exportan todas sus etiquetas (no hay símbolos
  privados), igual que cuando se incluían como texto.
