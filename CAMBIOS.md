# Cambios de la versión 1.2

Tercera entrega: gestión manual de memoria dinámica en el compilador YACC.

* El lenguaje usa `malloc(bytes)` y `free(puntero)` como funciones
  predefinidas, al estilo de C. `new` y `free` dejan de ser palabras
  reservadas.
* `03_ensamblador/bibliotecas/fuentes/memoria.asm` implementa el montículo con
  lista libre, primer ajuste, cabecera/pie, división y coalescencia.
* El compilador enlaza `memoria.lib` y el visor Tkinter incorpora la pestaña
  **Montículo (heap)**.
* Documentación: `docs/memoria/01_diseno.md` y
  `docs/memoria/02_implementacion.md`.
* Pruebas: `05_emulador_duos/pruebas/prueba_memoria.py` y
  `02_compilador/04_yacc_generador/pruebas/ejecutar_pruebas.py`.

---

# Cambios de la versión 1.1

Cambios pedidos en la revisión del proyecto, hechos sobre la versión 1 del
repositorio. Todo se comprueba con `python3 probar_todo.py`.

## 1. Tabla de símbolos en el analizador léxico DUOXC

`AnalizadorLexico/duoxc.l` guarda los identificadores en un **arreglo**
`tabla_simbolos[512]` de registros `Simbolo` (nombre, categoría, tipo, ámbito,
línea de declaración, apariciones y líneas). La regla `{ID}` llama a
`tabla_registrar()`; la categoría y el tipo salen del contexto inmediato
(`int x`, `array int fib`, `func f(...) : int`, `struct Punto2D`, `Punto2D a`),
y el ámbito sigue las cabeceras de funciones y los `struct`. Al terminar se
imprime la tabla (80 entradas para `test_programa.dx`). Explicación en
[`AnalizadorLexico/README.md`](AnalizadorLexico/README.md), sección 6.

## 2. `#include` carga bibliotecas precompiladas

Las bibliotecas del lenguaje (`macros`, `fpu`, `mate`, `estructuras`) se
distribuyen **ya ensambladas** en `src/lp02_duox/bibliotecas/*.lib`.

* **Preprocesador:** si el `#include` pide una biblioteca que tiene `.lib`, no
  copia texto: emite `.BIBLIOTECA "…/x.lib"` (una vez) para el ensamblador.
  Nueva opción `-m` con marcas `#linea` para conservar archivo y línea.
* **Ensamblador:** carga cada `.lib` (y sus dependencias), usa sus macros,
  constantes y símbolos, coloca su código después del programa, lo reubica y
  resuelve las referencias entre bibliotecas.
* **Los programas** cambian `.INCLUDE "macros.inc"` + `.INCLUDE "fpu.asm"` al
  final por `#include <macros>` + `#include <fpu>` al inicio (y
  `#include <mate>` en lugar de `.INCLUDE "mate.inc"` + `MATE_RUTINAS`).
* El binario de `heron`, `demo_fpu`, `brun` y los programas de la Tarea 29 es
  **idéntico byte a byte** al de la versión 1.
* `python3 src/lp02_duox/ensamblador.py --bibliotecas` recompila las `.lib`.

Formato y funcionamiento: [`docs/bibliotecas.md`](docs/bibliotecas.md).

## 3. Un solo ensamblador, un solo cargador, un solo punto de entrada

| Antes (v1) | Ahora |
| --- | --- |
| `ensamblador.py` **y** `LexerAssembler.py` (otro ensamblador con PLY, sin usar) | `ensamblador.py`, con su léxico PLY en `lexico_asm.py` |
| `LinkerLoader.py` (otro enlazador-cargador, sin usar) | el enlace de bibliotecas lo hace `ensamblador.py` |
| `cargar_programa` en `cargador.py` **y** otra copia en `emuladorDuos.py` | `cargador.py`; el emulador hereda de `Cargador` |
| `tarea29/correr.py` llamaba al preprocesador a mano y guardaba un `.pp.asm` | el ensamblador llama al preprocesador siempre |
| `preprocesador/preprocesador.py` (bosquejo PLY sin usar) | `preprocesador/` (FLEX + C) |
| `asm/macros.inc`, `fpu.asm`, `mate.inc` mezclados con los programas | `bibliotecas/fuentes/` + `bibliotecas/*.lib` |

Lo reemplazado quedó en [`historico/`](historico/README.md) (no forma parte del
build). El informe del FPU pasó a `docs/informes/`. Los algoritmos de la
Tarea 9 (`Euclides.txt`, etc.) tienen versión actual en `asm/clasicos/`.

Cadena única:

```
programa.asm ─▶ pp -m ─▶ ensamblador.py ─▶ cargador.py ─▶ emuladorDuos.py ─▶ consola / visor
```

`ejecutar.py` es el punto de entrada (`main.py` y `tarea29/correr.py` lo usan).
El ensamblador escribe ahora también la tabla de símbolos `.sym` en texto.

## 4. Visor Tkinter del estado de la máquina

`src/lp02_duox/visor.py` (`python3 ejecutar.py programa.asm --visor`, o
`python3 main.py`):

* listado del programa con la próxima instrucción resaltada, el código de las
  bibliotecas en gris y puntos de parada (doble clic);
* registros `PC IR TOS NOS SP BP`, banderas `C Z N V I LOCK`, núcleo en curso;
* "última instrucción y su efecto": qué registro, bandera o palabra de memoria
  cambió (con el nombre de la variable) y si hubo salto;
* pila en memoria desde `SP`, variables del programa (entero y como double) y
  consola;
* Paso (F10), Ejecutar/Pausa (F5) con velocidad ajustable, Hasta HALT,
  Reiniciar e interrupción de teclado.

Si Tkinter no está instalado, `main.py` usa la interfaz de texto original.

![Visor con euclides.asm: acaba de ejecutarse STORE t](docs/visor.png)

## 5. Pruebas

* `src/lp02_duox/pruebas/prueba_bibliotecas.py` (nueva): formato `.lib`,
  bibliotecas al día, equivalencia biblioteca = texto, `REUBICA`/`EXTREF` con
  dos bibliotecas de prueba que se ejecutan, errores (biblioteca inexistente o
  dañada, choque de nombres, línea original del error) y el visor.
* `preprocesador/pruebas/ejecutar.py`: nueva prueba `bibliotecas()`.
* `probar_todo.py` (nuevo, en la raíz): analizador léxico + tabla de símbolos,
  preprocesador, ISA, bibliotecas, FPU y Tarea 29.
