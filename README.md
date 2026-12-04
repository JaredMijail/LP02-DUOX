# Sistema de Procesamiento del Lenguaje (SPL) — Máquina DUOX / DUOS
## Taller #01 — Compiladores y Lenguajes de Programación
### Grupo F — LP02-DUOX

**Integrantes:**
* Sara Isabel Ospina Valderrama
* Sebastian Steeven Rodríguez Ortiz
* Juan Manuel Cristancho Álvarez
* Jared Mijail Ramírez Escalante
* Gonzalo Rodríguez Bohórquez
* David Felipe Lancheros Ramírez
* Jorge Andrés Hernández García

---

## 1. Descripción General del Proyecto

Este repositorio contiene la implementación integral del **Sistema de Procesamiento del Lenguaje (SPL)** para la computadora académica basada en pila **DUOX / DUOS** (diseñada y construida por el Grupo F en las Tareas #09 y #10).

El objetivo del SPL es proporcionar una cadena completa de herramientas de software que permita traducir programas desde un lenguaje estructurado de alto nivel con Tipos Abstractos de Datos (TDA) o desde lenguaje ensamblador, hasta su ejecución en el procesador virtual con aritmética entera y de punto flotante de 64 bits (IEEE 754).

> **Versión 1.1.** Cambios pedidos en la revisión: tabla de símbolos en el
> analizador léxico DUOXC, `#include` de **bibliotecas precompiladas** (`.lib`)
> que el ensamblador enlaza, **un solo** ensamblador / cargador / punto de
> entrada, y un **visor Tkinter** del estado de la máquina. Detalle en
> [`CAMBIOS.md`](CAMBIOS.md) y [`docs/bibliotecas.md`](docs/bibliotecas.md).
> Todas las pruebas: `python3 probar_todo.py`.

---

## 2. Arquitectura del Pipeline del SPL (Flujo de Datos)

El procesamiento de un programa en el sistema sigue una cadena secuencial de transformación:

```
[ Código Fuente DUOXC (.dx) ]             [ Código Ensamblador (.asm) ]
             |                                          |
             +--------------------+---------------------+
                                  |
                                  v
                    +---------------------------+
                    |     1. PREPROCESADOR      |  (FLEX + C)
                    |     (preprocesador/)      |
                    |  - Inclusión de archivos  |  #include, .INCLUDE
                    |  - Bibliotecas: x.lib --> |  .BIBLIOTECA "x.lib" (no copia texto)
                    |  - Expansión de macros    |  #define, #undef
                    |  - Compilación condic.    |  #ifdef, #ifndef
                    |  - Marcas #linea (-m)     |  archivo y línea originales
                    +---------------------------+
                                  |
                                  v  [Texto limpio / sin directivas]
                    +---------------------------+
                    |  2. COMPILADOR DUOXC      |
                    |  (AnalizadorLexico/)      |
                    |  - Análisis Léxico (FLEX) |  --> 760+ tokens y TABLA DE SÍMBOLOS [d]
                    |  - Análisis Sintáctico    |  --> Árbol Sintaxis AST [Taller 2]
                    |  - Generador de Código    |  --> Emite código ensamblador DUOX
                    +---------------------------+
                                  |
                                  v  [Código Ensamblador .asm]
                    +---------------------------+
                    |      3. ENSAMBLADOR       |  (Python / PLY) — el ÚNICO
                    | (src/lp02_duox/ensambl.)  |  - Léxico con lex.py, macros, 2 pasos
                    |                           |  - Enlaza bibliotecas .lib: las ubica
                    |                           |    tras el programa y las reubica
                    +---------------------------+  - Emite .hex, .lst y .sym
                                  |
                                  v  [Código Máquina Hexadecimal .hex]
                    +---------------------------+
                    |       4. CARGADOR         |  (Python)
                    |  (src/lp02_duox/cargador) |  - Monta el binario en RAM (0x1000)
                    |                           |  - PC = 0x1000, núcleos listos
                    +---------------------------+
                                  |
                                  v  [RAM inicializada en 0x1000]
                    +---------------------------+
                    | 5. EMULADOR HARDWARE CPU  |  (Python)
                    | (src/lp02_duox/emulador)  |  - Ciclo Fetch-Decode-Execute
                    |                           |  - Registros: PC, TOS, NOS, SP, BP, PSW
                    |  - FPU IEEE 754 (fpu.asm) |  - 2 Núcleos concurrentes
                    |  - E/S y Red Loopback     |  - 48 Instrucciones nativas
                    +---------------------------+
                                  |
                                  v
          [ Salida por Consola ]  y  [ Visor Tkinter (visor.py) ]
```

---

## 3. Estructura de Directorios del Repositorio

El proyecto se encuentra modularizado de acuerdo con las especificaciones del Taller:

```
LP02-DUOX/
├── docs/
│   ├── ISA_CPU.md               # Especificación formal del hardware y de las 48 instrucciones nativas
│   ├── mapeo_ensamblador.md     # Mapeo de la librería mate (40 operaciones) a nativas y al FPU
│   ├── bibliotecas.md           # Bibliotecas precompiladas: formato .lib y cómo se enlazan
│   ├── gramatica_duoxc.md       # [TALLER #02a] Gramática libre de contexto en E-BNF
│   ├── pruebas_gramatica/       # Pruebas de completitud, aceptación y rechazo de la gramática
│   ├── semantica_duoxc.md       # [TALLER #02d] Interpretación semántica y acciones en UML de cada producción
│   ├── semantica/               # Especificación por producción, generador y diagramas UML (.mmd, .svg, .png)
│   └── informes/                # Informe del FPU IEEE 754 (.docx)
│
├── CAMBIOS.md                   # Cambios de la versión 1.1
├── probar_todo.py               # Corre todas las pruebas del proyecto
├── historico/                   # Prototipos reemplazados (no se usan): ensamblador PLY viejo, etc.
│
├── Enunciados/
│   └── Taller 1.md              # Requerimientos formales del proyecto
│
├── preprocesador/               # [PUNTO A] Módulo de Preprocesamiento
│   ├── src/
│   │   ├── pp.l                 # Especificación FLEX del preprocesador
│   │   ├── macros.c             # Tabla de símbolos y expansión de macros
│   │   ├── main.c               # Interfaz de línea de comandos (-o, -I, -D, -m)
│   │   └── pp.h                 # Encabezados y definiciones comunes
│   ├── pruebas/                 # Batería automatizada de pruebas y casos de prueba
│   ├── Makefile                 # Automatización de compilación con GCC + Flex
│   └── README.md                # Documentación del módulo preprocesador
│
├── AnalizadorLexico/            # [PUNTO D] Módulo de Análisis Léxico del Compilador DUOXC
│   ├── duoxc.l                  # Especificación FLEX del analizador léxico + tabla de símbolos (arreglo)
│   ├── test_programa.dx         # Programa de prueba exhaustivo (274 líneas, todos los tokens)
│   ├── comparar_con_gramatica.py # Taller #02b: los tokens coinciden con la gramática E-BNF
│   ├── Makefile                 # Automatización (make, make test, make clean)
│   └── README.md                # Informe técnico académico con vocabulario y expresiones regulares
│
├── tarea29/                     # [TAREA 29] Librería de estructuras de datos (listas y matrices)
│   ├── lib/estructuras.inc      # Fuente de la biblioteca precompilada estructuras.lib
│   ├── pruebas/                 # mezclas.asm, matrices.asm, busqueda.asm, error_rango.asm
│   ├── resultados/              # Salida de referencia de cada programa de prueba
│   ├── correr.py                # Cadena completa: preprocesador -> ensamblador -> emulador (--visor)
│   └── Tarea29_Documento.pdf    # Documento de la entrega
│
└── src/lp02_duox/               # [PUNTOS B, C y EMULADOR] Entorno de Ejecución DUOX
    ├── config.py                # Constantes globales: RAM (64KB), pilas, vectores de interrupción
    ├── instrucciones.py         # Mapeo de microinstrucciones y semántica por opcode
    ├── emuladorDuos.py          # Emulador de CPU (dos núcleos, registros, memoria, interrupciones)
    ├── ensamblador.py           # [PUNTO B] EL ensamblador: pp -> léxico -> macros/bibliotecas -> 2 pasos
    ├── lexico_asm.py            # Léxico del ensamblador con lex.py (PLY)
    ├── biblioteca.py            # Formato DUOS-LIB de las bibliotecas precompiladas (lector/escritor)
    ├── cargador.py              # [PUNTO C] EL cargador: monta el programa en RAM a partir de 0x1000
    ├── ejecutar.py              # Punto de entrada: ensambla, carga y ejecuta (--visor, --consola)
    ├── visor.py                 # Visor Tkinter: registros, PSW, pila, variables y listado en vivo
    ├── main.py                  # Arranque: abre el visor (o la consola de texto si no hay Tkinter)
    ├── bibliotecas/
    │   ├── macros.lib  fpu.lib  mate.lib  estructuras.lib   # bibliotecas PRECOMPILADAS
    │   └── fuentes/             # sus fuentes: macros.inc, fpu.asm (FPU IEEE 754), mate.inc (40 op.)
    ├── asm/
    │   ├── heron.asm            # Algoritmo de raíz cuadrada de Herón sobre el FPU
    │   ├── brun.asm             # Estimación de la constante de Brun (primos gemelos y FPU)
    │   ├── demo_fpu.asm         # Demostración de operaciones flotantes
    │   ├── prueba_mate.asm      # Prueba de las 40 operaciones de mate
    │   └── clasicos/            # Euclides, factorial y Fibonacci (Tarea 9), buenos para el visor
    ├── bin/                     # Programas ensamblados: .hex, .lst (listado) y .sym (símbolos)
    └── pruebas/                 # Pruebas de la ISA, del FPU, de las bibliotecas y contra Python
```

---

## 4. Descripción de los Componentes (Taller #01)

### 4.1 Preprocesador (`preprocesador/`) — Inciso a
* **Herramientas:** FLEX + Lenguaje C (C99).
* **Propósito:** Primer filtro de la cadena de compilación. Resuelve directivas textuales ancladas a inicio de línea:
  * Inclusión de archivos: `#include "archivo"` o `.INCLUDE "archivo"`.
  * Definición y sustitución de macros de objeto y con parámetros: `#define SUMA(x, y) ((x) + (y))`.
  * Compilación condicional anidable: `#ifdef`, `#ifndef`, `#else`, `#endif`.
  * **Bibliotecas precompiladas:** si el `#include` pide `x` y existe `x.lib` en la ruta de búsqueda, no se copia texto: se emite `.BIBLIOTECA "x.lib"` (una sola vez) y el ensamblador la enlaza.
  * Con `-m` deja marcas `#linea N "archivo"` para que los errores del ensamblador digan el archivo y la línea originales.
  * Eliminación de directivas e inserción limpia de texto para el siguiente módulo.
* **Documentación detallada:** arquitectura, pila de fuentes, resolución de includes, explicación archivo por archivo y pruebas en [`preprocesador/README.md`](preprocesador/README.md).

### 4.2 Analizador Léxico del Compilador (`AnalizadorLexico/`) — Inciso d
* **Herramientas:** FLEX + Lenguaje C (C99).
* **Propósito:** Puerta de entrada del compilador para el lenguaje estructurado de alto nivel **DUOXC**.
* **Capacidades Léxicas:**
  * **35 Palabras Reservadas:** Control de flujo (`if-elif-else-fi`, `while-do-done`, `for-in`), tipos de datos (`int`, `float`, `char`, `bool`, `string`, `void`, `struct`, `array`, `matrix`), funciones (`func`, `proc`, `interrupt`), gestión de memoria (`new`, `free`, `sizeof`) y control de CPU (`asm`, `halt`).
  * **Literales Multibase:** Decimales (`42`), hexadecimales (`0x1000`), binarios (`0b1010`), flotantes estándar y científicos (`3.14`, `2.5e-10`), caracteres con escape (`'\n'`, `'\x41'`) y cadenas.
  * **Operadores:** Aritméticos con potencia (`+`, `-`, `*`, `/`, `%`, `**`), relacionales, lógicos en cortocircuito (`&&`, `||`, `!`), operaciones a nivel de bits (`&`, `|`, `^`, `~`, `<<`, `>>`) y asignación compuesta (`+=`, `-=`, etc.).
  * **48 Mnemónicos Inline de DUOX:** Permite insertar microinstrucciones de hardware en bloques `asm { @asm_LOAD_IMM ... }`.
  * **Tabla de símbolos en un arreglo:** cada identificador se guarda una vez por ámbito en `tabla_simbolos[]` (arreglo estático de 512 `Simbolo`) con categoría (variable, parámetro, campo, función, procedimiento, struct), tipo, ámbito, línea de declaración, apariciones y líneas de uso; se imprime al final del análisis.
  * **Compatibilidad Futura:** Códigos numéricos de tokens iniciados en `258` para engranar de forma directa con el analizador sintáctico de Bison/Yacc en el Taller #02.
  * **Ajuste del Taller #02 (inciso b):** los nombres ya declarados con `struct` salen como `TOKEN_ID_TIPO` (307), el terminal `ID_TIPO` que pide la gramática para distinguir `T * x;` (declaración) de una multiplicación. `make gramatica` comprueba que los tokens coinciden con los terminales de la gramática ([`AnalizadorLexico/README.md`](AnalizadorLexico/README.md), sección 7).

### 4.3 Ensamblador (`src/lp02_duox/ensamblador.py`) — Inciso b
* **Propósito:** Traduce programas escritos en lenguaje ensamblador con mnemónicos hacia las palabras binarias/hexadecimales de la máquina DUOX. Es el **único** ensamblador del proyecto (el prototipo `LexerAssembler.py` se movió a `historico/`).
* **Capacidades:**
  * Pasa el fuente por el preprocesador, lo tokeniza con `lex.py` (PLY, `lexico_asm.py`) y expande macros.
  * Carga las bibliotecas precompiladas (`.BIBLIOTECA`): sus constantes, macros y símbolos.
  * Resolución de etiquetas simbólicas a direcciones absolutas en memoria (dos pasos).
  * Expansión de directivas de definición de datos (`.WORD`, `.DOUBLE`, `.VAR`, `.EQU`).
  * Ubica el código de las bibliotecas después del programa, lo reubica (`REUBICA`) y resuelve las referencias entre bibliotecas (`EXTREF`).
  * Emite `.hex`, listado `.lst` (incluye el código de las bibliotecas) y tabla de símbolos `.sym`.
  * `python3 ensamblador.py --bibliotecas` recompila las bibliotecas del lenguaje.

### 4.4 Cargador (`src/lp02_duox/cargador.py`) — Inciso c
* **Propósito:** Toma el código máquina ya enlazado y lo sitúa en el espacio de direccionamiento de la RAM emulada. Es el **único** cargador: `EmuladorDUOS` hereda de `Cargador` (antes había otra copia dentro del emulador y un `LinkerLoader.py` sin usar).
* **Comportamiento:**
  * Escribe el código en la memoria a partir de `0x1000` (`Global.PROGRAMA_BASE`); acepta bytes o el texto de un `.hex`.
  * Inicializa el puntero de instrucción `PC = 0x1000` y deja los núcleos listos.

### 4.5 Emulador Hardware DUOX (`src/lp02_duox/emuladorDuos.py`)
* **Arquitectura:** Máquina de pila (stack-based) con palabras de 64 bits y memoria direccionable de 64 KB.
* **Registros Principales:**
  * `TOS` (Top of Stack) y `NOS` (Next on Stack): Registros rápidos de trabajo para operaciones aritmético-lógicas.
  * `PC` (Program Counter) y `SP` (Stack Pointer).
  * `BP` (Base Pointer): Registro base para marcos de pila locales (`LOAD_OFF` / `STORE_OFF`).
  * `PSW` (Program Status Word): Banderas de estado `C` (acarreo), `Z` (cero), `N` (negativo), `V` (overflow), `I` (interrupciones), `LOCK` (bus) y `CORE_ID` (núcleo 0 o 1).
* **FPU IEEE 754:** Procesador matemático emulado en software mediante vectores de interrupción (vectores 16 a 29) con soporte para sumas, restas, productos, cocientes, conversiones entero-flotante e impresiones decimales. Se distribuye como la biblioteca precompilada `fpu.lib`.
* **Visor (`visor.py`):** ventana Tkinter con el listado del programa (la próxima instrucción resaltada, el código de bibliotecas en gris, puntos de parada con doble clic), los registros `PC IR TOS NOS SP BP`, las banderas del PSW, el núcleo en curso, la pila en memoria, las variables del programa y la consola. Cada paso resalta lo que cambió y describe el efecto de la instrucción.

### 4.6 Librería de estructuras de datos (`tarea29/`) — Tarea 29
* **Propósito:** Listas (vectores) y matrices para programas en ensamblador DUOS. El programa la incluye con `#include <estructuras.inc>` (o `<estructuras>`); es una biblioteca precompilada (`src/lp02_duox/bibliotecas/estructuras.lib`), así que el preprocesador deja `.BIBLIOTECA` y el ensamblador carga sus macros. Su configuración (`ED_ZONA`, `ED_HEAP_FIN`) quedó fija al compilarla.
* **Diseño:** Las estructuras se reservan en un montículo (desde `ED_ZONA + 0x100`). Lista: `[capacidad | longitud | e0 ...]`. Matriz: `[filas | columnas | a00 ...]` por filas. Como DUOS no tiene direccionamiento indexado, cada acceso escribe la dirección calculada en el operando del `LOAD`/`STORE` siguiente (código automodificable). Los índices se verifican: un índice fuera de rango, una lista llena o un montículo agotado detienen la máquina con un mensaje.
* **Operaciones:** `ED_INICIAR`, `VEC_NUEVO(I)`, `VEC_DESDE`, `VEC_LONG`, `VEC_CAP`, `VEC_FIJARLONG`, `VEC_LEER`, `VEC_ESCRIBIR`, `VEC_AGREGAR(I)`, `VEC_INTERCAMBIAR`, `VEC_IMPRIMIR`, `MAT_NUEVA(I)`, `MAT_FILAS`, `MAT_COLS`, `MAT_LEER`, `MAT_ESCRIBIR`, `MAT_IMPRIMIR`, `ED_IMPRIMIR_ENTERO`. Los valores son enteros sin signo menores que 2^63.
* **Pruebas:** ordenamiento por mezclas, producto de matrices, búsqueda binaria y verificación de límites. Detalle en [`tarea29/Tarea29_Documento.pdf`](tarea29/Tarea29_Documento.pdf).

---

## 5. Guía Rápida de Compilación y Ejecución

### 5.1 Probar el Analizador Léxico (Inciso d)
```bash
# Entrar a la carpeta del analizador léxico
cd AnalizadorLexico

# Compilar con make
make

# Ejecutar la prueba automática (analiza test_programa.dx)
make test

# Taller #02: comparar los tokens con los terminales de la gramática E-BNF
make gramatica

# Limpiar archivos temporales
make clean
```

### 5.2 Probar el Preprocesador (Inciso a)
```bash
# Entrar a la carpeta del preprocesador
cd preprocesador

# Compilar con make
make

# Ejecutar casos de prueba automatizados
make test
```

### 5.3 Ejecutar Programas Ensamblador en el Emulador DUOX (Incisos b y c)
```bash
# Situarse en la raíz del repositorio
cd src/lp02_duox

# 1. Ejecutar las pruebas completas de la ISA (48 instrucciones)
python3 pruebas/prueba_isa.py

# 2. Ensamblar y correr una demo del FPU
python3 ejecutar.py asm/demo_fpu.asm

# 3. Ensamblar y correr el cálculo de la constante de Brun
python3 ejecutar.py asm/brun.asm

# 4. Probar la librería matemática mate (40 de 40 operaciones correctas)
python3 ejecutar.py asm/prueba_mate.asm

# 5. Recompilar las bibliotecas precompiladas (solo si se cambian sus fuentes)
python3 ensamblador.py --bibliotecas
```

### 5.3.1 Ver la máquina por dentro (visor Tkinter)
```bash
cd src/lp02_duox
python3 ejecutar.py asm/clasicos/euclides.asm --visor   # ciclo corto: ideal para ir paso a paso
python3 ejecutar.py asm/heron.asm --visor
python3 main.py                                          # programa demo ("hola")
```
Necesita Tkinter (`sudo apt install python3-tk` en Linux; viene con Python en Windows y macOS).
F10 = un paso, F5 = ejecutar/pausa, doble clic en una fila = punto de parada.

### 5.4 Probar la librería de estructuras de datos (Tarea 29)
Necesita el preprocesador compilado (flex + gcc); el ensamblador ejecuta `make` si falta.
```bash
# Desde la raíz del repositorio
python3 tarea29/correr.py tarea29/pruebas/mezclas.asm
python3 tarea29/correr.py tarea29/pruebas/matrices.asm
python3 tarea29/correr.py tarea29/pruebas/busqueda.asm
python3 tarea29/correr.py tarea29/pruebas/error_rango.asm
# La salida debe coincidir con tarea29/resultados/*.txt.
# El .hex, .lst y .sym quedan en tarea29/bin/ (no se versiona). Con --visor se abre el visor.
```

### 5.5 Todas las pruebas
El entorno reproducible está en `.venv` (Python 3.12 administrado por `uv`, con
Tcl/Tk incluido). Se crea o sincroniza una sola vez:

```bash
uv sync
source .venv/bin/activate
```

Y luego:

```bash
python probar_todo.py          # gramática, analizador léxico, preprocesador, ISA, bibliotecas, FPU y Tarea 29
python probar_todo.py --largo  # además Herón y Brun contra Python
```

También se puede ejecutar sin activar el entorno:
`.venv/bin/python probar_todo.py` o `uv run python probar_todo.py`.

### 5.6 Gramática del compilador (Taller #02, inciso a)
La gramática E-BNF está en [`docs/gramatica_duoxc.md`](docs/gramatica_duoxc.md)
y sus pruebas de completitud, aceptación y rechazo en
[`docs/pruebas_gramatica/`](docs/pruebas_gramatica/README.md):
```bash
python3 docs/pruebas_gramatica/validar_gramatica.py
```

---

### 5.7 Interpretación semántica (Taller #02, inciso d)
La interpretación semántica de las 69 producciones, con el diseño de cada
acción semántica en UML (diagramas de actividad), el modelo de clases del
analizador semántico, la convención de llamada y la aritmética IEEE 754, está
en [`docs/semantica_duoxc.md`](docs/semantica_duoxc.md). El documento y los
diagramas se regeneran con:
```bash
python3 docs/semantica/generar_semantica.py --render   # --render requiere mmdc (mermaid-cli)
```

## 6. Hoja de Ruta hacia el Taller #02

1. **Analizador Sintáctico (Parser Bison):** Creación de `duoxc.y` para procesar el flujo de tokens provisto por `duoxc.l` y validar la gramática libre de contexto (GLC).
2. **Generación del AST:** Construcción del árbol de sintaxis abstracta para representar expresiones, declaraciones de funciones y Tipos Abstractos de Datos.
3. **Generación de Código Intermedio / Ensamblador:** Traducción del AST hacia instrucciones ensamblador DUOX (`.asm`), cerrando el ciclo completo desde el lenguaje de alto nivel hasta la CPU de 64 bits.
