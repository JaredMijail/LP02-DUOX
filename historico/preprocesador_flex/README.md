# Preprocesador del SPL de DUOS (Taller 1, inciso a)

## 1. Qué es y dónde encaja

El preprocesador es el **primer filtro** de la cadena de compilación. Recibe un
fuente de texto (`.spl` o `.asm`) y devuelve ese mismo texto **sin directivas y
con las macros expandidas**. No valida sintaxis ni genera código: su trabajo es
puramente textual.

```
fuente.spl/.asm  ->  [ preprocesador ]  ->  fuente limpia  ->  analizador léxico / ensamblador
```

Su utilidad es la habitual de un preprocesador:

* evitar repetir constantes y expresiones (`#define`);
* reutilizar fragmentos entre programas (`#include`);
* activar o desactivar bloques completos según la configuración (`#ifdef`);
* entregar al siguiente módulo un flujo sin ruido, con las directivas ya resueltas.

La implementación usa **FLEX + C (C99)**. FLEX genera el analizador a partir de
`src/pp.l`; el resto del estado (tabla de macros, pila de fuentes) es C normal.

---

## 2. Modelo de funcionamiento

El procesador no construye un AST ni interpreta el programa. Se apoya en cuatro
estructuras:

| Estructura | Para qué sirve |
| --- | --- |
| **Reglas FLEX** | Distinguen una directiva (anclada a inicio de línea) del texto normal. |
| **Tabla de macros** (`Macro`) | Lista enlazada con nombre, número de parámetros, nombres de parámetros y cuerpo. |
| **Pila de fuentes** (`Fuente`) | Un *frame* por archivo incluido o por macro en expansión. Guarda el buffer de FLEX, el archivo, el directorio, la línea y el estado condicional. |
| **Pila de condicionales** (`cond`) | Bloques `#ifdef`/`#ifndef` anidados con su rama activa. |

### 2.1 Directivas frente a texto

Las directivas se reconocen solo al **inicio de línea** (con blancos delante) y
se consumen sin emitirse. Todo lo demás se copia a la salida. Las macros se
expanden cuando aparece un identificador que coincide con una macro **objeto**
o una llamada a una macro **con parámetros**.

Dentro de cadenas, caracteres y comentarios no se expande nada: esas reglas
emiten el lexema tal cual.

### 2.2 La pila de fuentes

`#include` y la expansión de una macro no se resuelven recursivamente en C;
se resuelven **cambiando de buffer de FLEX**:

1. `empujar()` crea un frame y llama a `yy_switch_to_buffer()`.
2. El lexer sigue leyendo del buffer nuevo (el archivo incluido o el cuerpo de
   la macro).
3. Al llegar a `<<EOF>>`, `desempujar()` cierra/libera el frame y vuelve al
   buffer anterior.

Así se soportan includes anidados y expansiones dentro de expansiones sin
recursión de funciones.

### 2.3 Control de recursión

Una macro que ya está en expansión no se vuelve a expandir (`#define A A`
deja `A`). Para ello se mantiene el arreglo `activas` con los nombres en curso.
Los límites son 32 includes encadenados, 64 expansiones activas y 256 frames.

### 2.4 Condicionales

Cada bloque guarda:

* `padre`: si el bloque que lo contiene estaba activo al abrirlo;
* `rama`: el valor de la condición propia (`#ifdef` o su negación);
* `visto_else`: evita un segundo `#else`;
* `linea`: para reportar bloques sin cerrar.

El texto inactivo **no se emite ni se expande**, pero sus directivas se siguen
leyendo para respetar el anidamiento.

---

## 3. Estructura de archivos

```
preprocesador/
├── Makefile              compilación (flex + cc) y objetivos make test / make clean
├── README.md             este documento
├── src/
│   ├── pp.l              especificación FLEX: reglas y lógica de expansión
│   ├── pp.h              interfaz común: struct Macro y API de macros/arranque
│   ├── macros.c          tabla de macros: buscar, definir, borrar, liberar
│   └── main.c            línea de comandos (-o, -I, -D, -m) y punto de entrada
└── pruebas/
    ├── ejecutar.py       arnés de pruebas: casos, integración y compatibilidad
    └── casos/            entradas .asm, salidas .out, diagnósticos .err y .inc
        └── inc/          cabeceras usadas por los casos de #include
```

### 3.1 `src/pp.l` — el núcleo

Especificación FLEX. Se divide en las tres secciones habituales:

* **Prólogo `%{ ... %}`**: includes, constantes (`MAX_PILA`, `MAX_COND`,
  `MAX_ANIDAR`, `MAX_ACTIVAS`), el `struct Fuente`, el estado global y los
  prototipos.
* **Definiciones**: expresiones regulares con nombre (`NOMBRE`, `CADENA`,
  `CUERPO`, `PARAMS`, ...). Las palabras clave se escriben con clases como
  `[Ii][Nn][Cc][Ll][Uu][Dd][Ee]` para aceptarlas en mayúsculas o minúsculas.
* **Reglas y acciones**: una regla por directiva y reglas para el texto normal
  (identificadores, cadenas, caracteres, comentarios, saltos y comodín).

Funciones principales (después del segundo `%%`):

| Función | Responsabilidad |
| --- | --- |
| `contar()` | Suma las líneas nuevas del lexema al frame actual. |
| `emitir()` | Copia `yytext` a `yyout` solo si el bloque está activo. |
| `errorf()` / `aviso()` | Diagnóstico con `archivo:línea` del frame en curso. |
| `empujar()` / `desempujar()` | Entran y salen de un buffer, guardando/restaurando el estado. |
| `incluir()` / `dir_include()` | Resuelven y abren un archivo incluido. |
| `dir_define()` / `dir_undef()` | Crean o eliminan entradas en la tabla de macros. |
| `dir_cond()` / `dir_else()` / `dir_endif()` | Gestionan la pila de condicionales. |
| `dir_error()` | Emite un error definido por el usuario. |
| `identificador()` | Expande macros objeto; si no aplica, emite el texto. |
| `llamada()` | Detecta `NOMBRE(`, lee argumentos y expande macros con parámetros. |
| `leer_argumentos()` | Consume el flujo con `input()` contando paréntesis y respetando cadenas. |
| `separar_args()` | Divide por comas de nivel 1 y recorta cada argumento. |
| `sustituir()` | Reemplaza parámetros por argumentos en el cuerpo de la macro. |
| `recortar()` / `sin_continuaciones()` | Utilidades de limpieza de texto y de `\` + salto de línea. |
| `pp_agregar_ruta()` / `pp_definir_cli()` / `pp_iniciar()` | Configuración desde `main.c`. |

Flujo de una expansión con parámetros:

```
AREA(ANCHO, 3)
  -> llamada() detecta el nombre y el '('
  -> leer_argumentos() extrae "ANCHO, 3" (respeta paréntesis y cadenas)
  -> separar_args() obtiene ["ANCHO", "3"]
  -> sustituir() reemplaza a y b en el cuerpo ((a) * (b))
  -> expandir() apila "((ANCHO) * (3))" como buffer nuevo
  -> al reescanearlo, ANCHO se expande a 4
```

Los argumentos **no se pre-expanden**: se insertan tal cual y el cuerpo
completo se reescanea. Por eso las macros del cuerpo y de los argumentos
terminan expandiéndose solas.

### 3.2 `src/macros.c` — tabla de macros

Implementa una lista enlazada simple (`Macro *tabla`) con las operaciones:

* `macro_buscar()`: búsqueda lineal por nombre.
* `macro_definir()`: inserta una macro nueva o reemplaza una existente.
  Devuelve `0` (nueva), `1` (redefinición idéntica), `2` (redefinición con
  otro cuerpo) o `-1` (sin memoria). La redefinición reutiliza el nodo para no
  invalidar punteros.
* `macro_borrar()`: desenlaza y libera el nodo (`#undef`).
* `macro_liberar()`: vacía la tabla completa al terminar.

Se eligió una lista por simplicidad: para los fuentes del taller la búsqueda
lineal es suficiente y evita depender de una tabla hash.

### 3.3 `src/pp.h` — interfaz común

Declara:

* las constantes de capacidad (`PP_MAX_PARAMS`, `PP_MAX_TEXTO`);
* `struct Macro`, que es el contrato entre `pp.l` y `macros.c`;
* la variable global `pp_fallos`, contador de diagnósticos;
* la API de macros y la de arranque (`pp_agregar_ruta`, `pp_definir_cli`,
  `pp_iniciar`).

Mantener el `struct` en el encabezado permite que el código generado por FLEX
y `macros.c` compartan exactamente el mismo tipo.

### 3.4 `src/main.c` — línea de comandos

Punto de entrada. Recorre `argv`, configura el preprocesador y arranca el
lexer:

1. `-o archivo` redirige la salida (por defecto `stdout`).
2. `-I dir` agrega un directorio a la búsqueda de `#include <...>`.
3. `-D NOMBRE[=valor]` define una macro antes de procesar (sin `=`, vale `1`).
4. `-m` activa las marcas `#linea N "archivo"` (sección 5.2); el ensamblador
   siempre llama a `pp` con `-m`.
5. Exactamente un archivo de entrada.
6. Asigna `yyout`, llama a `pp_iniciar()` y luego a `yylex()`.

Códigos de salida: `0` sin errores, `1` con diagnósticos, `2` uso incorrecto.

### 3.5 `Makefile`

* `make`: genera `build/lex.yy.c` con `flex` y enlaza `pp` con `src/macros.c`
  y `src/main.c`.
* `make test`: ejecuta `python3 pruebas/ejecutar.py`.
* `make clean`: elimina `build/` y el ejecutable.

### 3.6 `pruebas/ejecutar.py`

Arnés de pruebas escrito en Python:

* recorre `pruebas/casos/*.asm`;
* para `X.asm` compara la salida exacta con `X.out`;
* para `error_X.asm` exige código distinto de cero y que `stderr` contenga el
  texto de `error_X.err`;
* `X.warn` es opcional y exige un aviso concreto;
* comprueba `-o` (que no se escriba nada en `stdout`);
* `integracion()` encadena preprocesador -> ensamblador -> emulador y verifica
  que el programa imprima `ABC\n`;
* `compatibilidad()` preprocesa `src/lp02_duox/asm/heron.asm` y comprueba que
  ensamblar ese texto da el mismo binario que ensamblar el original;
* `bibliotecas()` comprueba que `#include <x>`, `.INCLUDE "x.asm"` y
  `#include "x.inc"` den una sola línea `.BIBLIOTECA` cuando existe `x.lib`,
  que un archivo sin `.lib` se siga incluyendo como texto y que las marcas
  `#linea` de `-m` apunten al archivo y la línea correctos.

Casos representativos: `basico` (macros objeto y con parámetros), `anidado`
(expansión en cadena), `recursiva` (corte de recursión), `condicionales`,
`include_local`/`include_angulo`/`include_anidado`/`include_guardas`,
`dot_include` (`.INCLUDE`), `continuacion` (`\`), `argumentos_multilinea`,
`cadenas` (no expande dentro de literales ni comentarios), `vacio`, `undef`,
`redefine` y los `error_*` (directiva, aridad, `#else`, `#endif`, include,
línea).

### 3.7 Material heredado

El bosquejo con PLY (`preprocesador.py` y su entrada `programa.txt`) se movió a
[`historico/preprocesador_ply/`](../historico/README.md): no formaba parte del
build. La versión vigente es la de FLEX + C.

---

## 4. Directivas reconocidas

| Directiva | Efecto |
| --- | --- |
| `#include "archivo"` / `.INCLUDE "archivo"` | Inserta el archivo (relativo al que incluye y luego a los `-I`). |
| `#include <archivo>` | Busca solo en los directorios `-I`. |
| `#include` de una biblioteca | Si existe `nombre.lib`, emite `.BIBLIOTECA "ruta/nombre.lib"` en vez del texto (sección 5.1). |
| `#define NOMBRE cuerpo` | Macro objeto; el cuerpo llega hasta el fin de línea (`\` continúa). |
| `#define NOMBRE(a, b) cuerpo` | Macro con parámetros; el `(` debe seguir al nombre. |
| `#undef NOMBRE` | Elimina la macro. |
| `#ifdef` / `#ifndef` / `#else` / `#endif` | Compilación condicional anidable. |
| `#error mensaje` | Error con el mensaje indicado. |

Las directivas se reconocen al inicio de línea (con blancos delante) y no se
emiten. Las macros se expanden en el texto, pero no dentro de cadenas,
caracteres ni comentarios (`;`, `//`, `/* */`), que se copian tal cual.

---

## 5. Resolución de `#include`

Orden de búsqueda para `"archivo"`:

1. ruta absoluta, si empieza por `/`;
2. directorio del archivo que incluye;
3. directorios de `-I`;
4. ruta relativa al directorio de trabajo.

Para `<archivo>` solo se consultan los directorios de `-I`. Cada inclusión
apila un frame con su propio directorio, de modo que los includes anidados se
resuelven respecto de quien los incluye.

### 5.1 Bibliotecas precompiladas

Las bibliotecas del lenguaje (`macros`, `fpu`, `mate`, `estructuras`) ya están
ensambladas en archivos `.lib` (`src/lp02_duox/bibliotecas/`, formato en
[`docs/bibliotecas.md`](../docs/bibliotecas.md)). Antes de buscar el texto,
`incluir()` llama a `incluir_biblioteca()`:

1. toma el nombre base del pedido sin extensión y le pone `.lib`
   (`<fpu>`, `"fpu.asm"` y `"../asm/fpu.asm"` piden todos `fpu.lib`);
2. lo busca en el directorio de quien incluye (solo con comillas) y luego en
   los `-I`;
3. si lo encuentra, **no copia texto**: escribe una única línea
   `.BIBLIOTECA "ruta/real/fpu.lib"` (una vez por biblioteca, aunque se pida
   varias veces) y el ensamblador es quien la carga y la une al programa;
4. si no hay `.lib`, sigue la inclusión de texto normal.

Así el preprocesador no pega fuentes de bibliotecas en el programa: le pasa
al ensamblador la biblioteca ya compilada, como un compilador de C pasa
`libm.a` al enlazador.

### 5.2 Marcas de línea (`-m`)

Las directivas consumen líneas sin emitirlas y los `#include` mezclan
archivos, así que la línea N de la salida no es la línea N del fuente. Con
`-m`, `marca()` escribe `#linea N "archivo"` después de cada directiva, al
entrar y al salir de un `#include` y tras una expansión que se tragó saltos
de línea. El ensamblador lee esas marcas y reporta los errores, el listado y
el visor con el archivo y la línea originales.

---

## 6. Diagnósticos y códigos de salida

Formato: `archivo:línea: error: mensaje` (o `aviso:`) por `stderr`. La línea
corresponde al frame en curso, es decir, al archivo incluido y no al que lo
incluye.

| Código | Significado |
| --- | --- |
| `0` | Sin errores. |
| `1` | Se emitieron uno o más diagnósticos. |
| `2` | Uso incorrecto de la línea de comandos. |

---

## 7. Uso

```bash
make                      # genera build/lex.yy.c y el ejecutable pp
./pp fuente.spl           # resultado por stdout
./pp fuente.spl -o fuente.i
./pp fuente.spl -I include -D DEPURA=1
./pp -m -I ../src/lp02_duox/bibliotecas ../src/lp02_duox/asm/heron.asm   # con bibliotecas y marcas
make test                 # ejecuta pruebas/ejecutar.py
```

---

## 8. Limitaciones

* No hay `#if`/`#elif` con expresiones (solo `#ifdef`/`#ifndef`), ni `#`, `##`,
  ni macros variádicas.
* La sustitución es perezosa: los argumentos se insertan sin pre-expandir y el
  cuerpo completo se reescanea. Basta para el ensamblador, pero no reproduce la
  precedencia exacta de C en expresiones con efectos laterales.
* No se expande una macro usada como nombre de `#include`.
* `dir_de()` reconoce el separador `/`; las rutas Windows con `\` deben
  normalizarse o ejecutarse desde FLEX/GCC en un entorno POSIX.
* La tabla de macros es una lista enlazada: búsqueda lineal, suficiente para el
  tamaño de estos fuentes.
