# Interpretación semántica del lenguaje DUOXC

**Taller #02, inciso d.** Para cada producción de la gramática
([`gramatica_duoxc.md`](gramatica_duoxc.md), inciso a) este documento
describe en lenguaje natural lo que hace el lenguaje al reconocer el patrón y
presenta el diseño detallado de su acción semántica en UML. Antes de las
producciones están el modelo de clases del compilador (sección 2), el modelo
de ejecución en la máquina DUOS (sección 3), la aritmética de punto flotante
IEEE 754 (sección 4) y las reglas de tipos (sección 5). Las acciones de las
producciones usan estos elementos.

Contenido:

1. [Arquitectura del compilador](#1-arquitectura-del-compilador)
2. [Modelo de clases del análisis semántico](#2-modelo-de-clases-del-análisis-semántico)
3. [Modelo de ejecución en DUOS](#3-modelo-de-ejecución-en-duos)
4. [Aritmética de punto flotante IEEE 754](#4-aritmética-de-punto-flotante-ieee-754)
5. [Sistema de tipos](#5-sistema-de-tipos)
6. [Errores y avisos semánticos](#6-errores-y-avisos-semánticos)
7. [Interpretación semántica de cada producción](#7-interpretación-semántica-de-cada-producción)
8. [Ejemplo completo: algoritmo de Euclides](#8-ejemplo-completo-algoritmo-de-euclides)

Todos los diagramas son UML: de secuencia (sección 1), de clases (sección 2) y
de actividad (secciones 3 y 7). Sus fuentes están en
[`semantica/uml/`](semantica/uml/) (formato Mermaid, `.mmd`) junto a las
imágenes `.svg` y `.png` que se insertan en el manual técnico. El documento y
los diagramas se generan con:

```bash
python3 docs/semantica/generar_semantica.py            # Markdown + fuentes .mmd
python3 docs/semantica/generar_semantica.py --render   # además .svg y .png (requiere mmdc)
```

`producciones.py` contiene la especificación de cada producción y el script
comprueba que cubra las 69 producciones de la gramática, ni una más ni
una menos.

---

## 1. Arquitectura del compilador

El compilador DUOXC es un eslabón de la cadena única del SPL, que la versión
1.1 dejó con un solo preprocesador, un solo ensamblador y un solo cargador:

```
programa.dx ─▶ preprocesador ─▶ COMPILADOR DUOXC ─▶ programa.asm ─▶ ensamblador ─▶ cargador ─▶ emulador / visor
                                │ léxico (duoxc.l, FLEX)       ← Taller 1 + inciso b (ID_TIPO, tabla de símbolos)
                                │ sintáctico (YACC)            ← inciso e, gramática del inciso a
                                │ semántico + generación       ← diseñado aquí (inciso d)
```

El analizador sintáctico construye un árbol de sintaxis abstracta (AST): cada
reducción de una producción crea un nodo con sus atributos. El análisis
semántico y la generación de código recorren el AST en dos pasadas (sección
7, `program`). La segunda pasada es necesaria porque una rutina o un `struct`
pueden usarse antes de declararse. Por lo demás, la definición es
L-atribuida: los atributos heredados, como el tipo de una declaración o las
etiquetas de un ciclo, solo dependen de lo que está a la izquierda.

![Diagrama de secuencia: compilación de un programa](semantica/uml/secuencia.svg)

*Figura: Diagrama de secuencia: compilación de un programa. Fuente: [`secuencia.mmd`](semantica/uml/secuencia.mmd).*

## 2. Modelo de clases del análisis semántico

![Diagrama de clases del análisis semántico](semantica/uml/clases.svg)

*Figura: Diagrama de clases del análisis semántico. Fuente: [`clases.mmd`](semantica/uml/clases.mmd).*

| Clase | Responsabilidad |
|:--|:--|
| `TablaSimbolos` | Guarda los símbolos en un **arreglo** (`Simbolo[]`), como pidió el profesor para el léxico, y mantiene una pila de ámbitos (global, struct, rutina, bloque, for). Resuelve nombres del ámbito más interno al global. Amplía la tabla del Taller 1 con el tipo completo, el desplazamiento, el tamaño, las anotaciones y la marca de uso. |
| `Simbolo` | Una entrada: nombre, categoría (`variable`, `parametro`, `campo`, `funcion`, `procedimiento`, `struct`, `constante`), tipo, ámbito, línea de declaración, desplazamiento (en el marco o en el `struct`) y la etiqueta de su celda. |
| `Ambito` | Un nivel de anidamiento: su clase, su padre y el rango del arreglo de símbolos que le pertenece. |
| `Tipo` y subclases | `TipoEscalar` (int, float, char, bool, string, void), `TipoArreglo` (elemento, capacidad), `TipoMatriz` (elemento, filas, columnas), `TipoStruct` (campos, tamaño, completo), `TipoPuntero` (apuntado) y `TipoRutina` (parámetros, retorno, `interrupt`). Cada tipo sabe su tamaño en bytes y si es asignable desde otro. |
| `NodoAST` | Nodo del árbol. Lleva los atributos sintetizados: `tipo`, `lugar`, `codigo`, `es_lvalue`, `termina` y `valor` (si es constante). |
| `Operando` | El **lugar** de un valor: `Constante(v)`, `Directo(etiqueta)` (una celda conocida) o `Indirecto(temporal)` (la dirección se calcula en ejecución y está en el temporal). |
| `Analizador` | Recorre el AST, aplica las verificaciones de la sección 7 y lleva la rutina actual y la pila de ciclos (para `break` y `continue`). |
| `GeneradorCodigo` | Emite el ensamblador DUOS: etiquetas nuevas, temporales, marcos de las rutinas, el área de datos (variables, `.DOUBLE`, cadenas) y la lista de bibliotecas que se incluyen. |
| `Marco` | Celdas de una rutina: parámetros, variables locales y temporales. Las celdas de un bloque se reusan al cerrarlo. |
| `Diagnosticos` | Junta errores y avisos con archivo y línea. El análisis sigue después de un error para informarlos todos. |

**Atributos de los nodos.** ↓ marca un atributo heredado y ↑ uno sintetizado.

| Atributo | Significado |
|:--|:--|
| `tipo` ↑ | `Tipo` de la expresión o de la declaración |
| `lugar` ↑ | `Operando` donde queda el valor |
| `codigo` ↑ | lista de líneas de ensamblador |
| `es_lvalue` ↑ | si designa una celda asignable |
| `valor` ↑ | valor en compilación, si la expresión es constante (plegado) |
| `termina` ↑ | si la sentencia nunca continúa con la siguiente |
| `tipo_heredado` ↓ | tipo base que `typeSpec` pasa a los declaradores |
| ciclo ↓ | etiquetas de salida y de continuación del ciclo más interno |
| rutina ↓ | rutina que se está compilando (para `return`) |

## 3. Modelo de ejecución en DUOS

### 3.1 Representación de los datos

Todo valor ocupa palabras de 64 bits (8 bytes, *big-endian*), que es la
unidad de `LOAD` y `STORE`.

| Tipo | Contenido | Tamaño |
|:--|:--|:--|
| `int` | complemento a dos | 8 |
| `float` | patrón IEEE 754 binario64 | 8 |
| `char` | código 0-255 | 8 |
| `bool` | 0 o 1 | 8 |
| `string` | dirección de `[largo \| c0 \| c1 \| ...]` | 8 |
| `T*` | dirección (`null` = 0) | 8 |
| `struct T` | campos contiguos en orden de declaración | suma de los campos |
| `array T v[n]` | `[capacidad \| longitud \| e0 ... e(n-1)]` | 16 + 8n |
| `matrix T m[f][c]` | `[filas \| columnas \| a00 a01 ...]` por filas | 16 + 8fc |

Los encabezados de arreglos y matrices tienen el formato de
`estructuras.lib` (Tarea 29), así que sus macros (`VEC_IMPRIMIR`,
`MAT_IMPRIMIR`, ...) sirven sobre los datos del compilador.

### 3.2 Uso de la memoria

| Zona | Contenido |
|:--|:--|
| `0x0000 - 0x0FFF` | vectores e interrupciones del mini-SO (sin cambios) |
| desde `0x1000` | código del programa, luego las bibliotecas enlazadas y el área de datos: variables globales, marcos de las rutinas, constantes `.DOUBLE` y cadenas |
| después de los datos | **pila de marcos** (`_rt_pila`), crece hacia arriba |
| hasta `0xEFFF` | **montículo** de `new` y `free`, crece hacia abajo; se verifica que no choque con la pila de marcos |
| `0xF000 - 0xFFFF` | pilas de hardware de los dos núcleos (direcciones de retorno de `CALLN` y de `INT`) |

### 3.3 Evaluación de expresiones

DUOS solo tiene dos registros de trabajo (`TOS` y `NOS`): un `PUSH` o `LOAD`
corre `TOS` a `NOS` y pierde el valor de `NOS`. Por eso una expresión anidada
no puede dejar sus valores intermedios en la pila de registros. El generador
produce **código de tres direcciones**: cada subexpresión deja su valor en un
temporal de memoria (`f_t1`, `f_t2`, ...). Cada operación carga a lo sumo dos
valores, opera y guarda el resultado, igual que las macros memoria a memoria
de `macros.lib` (`MOV`, `ADDM`, `SUBM`, ...). Los temporales son celdas del
marco de la rutina, así que una llamada recursiva los conserva.

Las condiciones se traducen con las macros de salto de `macros.lib`
(`JEQI x, 0, L` salta si `x` es falso y `JNEI x, 0, L` si es verdadero). Un
`LOAD` no actualiza las banderas: solo las operaciones aritméticas y lógicas
lo hacen, así que el salto necesita el `SUB` que esas macros incluyen.

### 3.4 Convención de llamada

Cada rutina `f` tiene un **marco estático** (`f_marco`, de `TAM_f` bytes) con
sus parámetros, variables locales y temporales. Las celdas tienen dirección
fija, así que el código las usa con `LOAD` y `STORE` directos. Para la
recursión, el análisis construye el grafo de llamadas. Si `f` está en un
ciclo del grafo (es recursiva, directa o mutuamente), el llamador guarda el
marco de `f` en la pila de marcos antes de la llamada y lo restaura después.
El valor de retorno viaja en la celda global `_rt_ret`, que no es parte de
ningún marco, para que la restauración no lo borre. La dirección de retorno
la guarda el hardware (`CALLN` / `RET`).

![Diagrama de actividad: convención de llamada](semantica/uml/llamada.svg)

*Figura: Diagrama de actividad: convención de llamada. Fuente: [`llamada.mmd`](semantica/uml/llamada.mmd).*

### 3.5 Acceso indirecto

El ISA solo tiene `LOAD` y `STORE` con dirección inmediata. Para leer o
escribir en una dirección calculada (un elemento `v[i]`, un campo `p->c`, `*p`),
el código escribe la dirección en el operando del `LOAD` o `STORE` siguiente y
lo ejecuta (código automodificable). Es la técnica de `estructuras.lib`,
encapsulada en las macros `RT_LEER d, dir` y `RT_ESCRIBIR dir, x`.

### 3.6 Ajuste que requiere el ensamblador

`macros.lib` redefine `CALL`, `JLT` y `JGT` como macros: `CALL n` llama por
vector, y `JLT a, b, L` y `JGT a, b, L` son comparaciones sin signo. Como
`fpu.lib` y `mate.lib` cargan `macros.lib`, el programa generado no puede usar
esos mnemónicos nativos. El inciso e debe agregar a la tabla `ISA` de
`ensamblador.py` tres alias, como el `LDI` que ya existe para `LOAD_IMM`:
`CALLN` (0x25), `JLTN` (0x24) y `JGTN` (0x23). Es un cambio de tres líneas y
no altera el código de máquina de los programas que ya existen.

### 3.7 Biblioteca de soporte `duoxc_rt`

El código generado usa la biblioteca de soporte en ejecución `duoxc_rt`. Como
las demás, se distribuye precompilada (`bibliotecas/duoxc_rt.lib`) y el
programa la incluye con `#include <duoxc_rt>`.

| Macro o rutina | Efecto |
|:--|:--|
| `RT_INICIAR` | inicializa la pila de marcos y el montículo |
| `RT_LEER d, dir` / `RT_ESCRIBIR dir, x` | acceso indirecto (sección 3.5) |
| `RT_INDICE t, v, i` / `RT_INDICE2 t, m, i, j` | `t ← &v[i]` o `&m[i][j]`; si el índice está fuera de rango, imprime el error y ejecuta `HALT` |
| `RT_GUARDAR marco, tam` / `RT_RESTAURAR marco, tam` | copian un marco a la pila de marcos y lo recuperan; si la pila se desborda, imprime el error y ejecuta `HALT` |
| `RT_NUEVO t, tam` / `RT_FREE p` | reservan y liberan bloques del montículo (lista de bloques libres) |
| `RT_PRINTS s` | imprime una cadena `[largo \| c0 ...]` |
| `RT_CMPS t, a, b` | `t ← 1` si las cadenas son iguales |
| `RT_DIVCERO b` | si `b = 0`, imprime "división entre cero" y ejecuta `HALT` |

Un error en tiempo de ejecución imprime `Error en ejecución: <motivo>` y
detiene la máquina, como hace `estructuras.lib`.

## 4. Aritmética de punto flotante IEEE 754

El enunciado exige que el compilador soporte la aritmética de punto flotante.
DUOS no tiene instrucciones de punto flotante: las implementa el FPU por
software de `fpu.lib` (vectores 16 a 29), verificado contra la aritmética
real de Python en `pruebas_fpu.py`. El compilador lo usa así:

* **Representación.** Un `float` es el patrón de 64 bits de un `double` IEEE
  754: 1 bit de signo, 11 de exponente (sesgo 1023) y 52 de fracción.
* **Literales.** El compilador convierte el lexema al `double` más cercano y
  lo guarda con `.DOUBLE` (sección 7, `floatLiteral`). La máquina nunca
  convierte texto a número.
* **Promoción.** En una operación entre `int` y `float`, el `int` se convierte
  con `I2FV` (vector 21, exacto hasta 2^53). Asignar un `float` a un `int`
  trunca hacia cero con `F2IV` (vector 22) y produce un aviso.
* **Operaciones.** Las operaciones se traducen así:

  | DUOXC | FPU / mate | Vector |
  |:--|:--|:--|
  | `+` `-` `*` `/` | `FADDV` `FSUBV` `FMULV` `FDIVV` | 16-19 |
  | `==` `!=` `<` `>` `<=` `>=` | `FCMPV` (0 =, 1 <, 2 >, 3 no ordenados) | 20 |
  | `-x` | `FNEGV` (invierte el bit de signo) | mate |
  | `x ** 0.5`, `x ** n`, `x ** y` | `FSQRTV`, `FPOTIV`, `FPOTV` | mate |
  | `print(x)` | `FPRINTV` (`FPREC` = 15 decimales) | 23 |

* **Redondeo.** Todas las operaciones redondean al par más cercano, el modo
  por defecto de IEEE 754.
* **Valores especiales.** `x / 0.0` da `±inf` y `0.0 / 0.0` da `NaN`, sin
  detener la máquina. Con `NaN`, `==`, `<`, `>`, `<=` y `>=` son falsos y `!=` es
  verdadero. `-0.0 == 0.0` es verdadero.
* **Bibliotecas.** El prólogo ejecuta `FPU_INSTALL` (o `MATE_INSTALL`, que
  también lo instala) antes de cualquier operación con `float`.

## 5. Sistema de tipos

**Tipo común numérico.** `tipo_comun(a, b)`: si alguno es `float`, el
resultado es `float`; si no, es `int`. `char` se trata como `int` en la
aritmética; `bool` no participa en ella (solo en condiciones y operaciones de
bits).

| Operador | Operandos | Resultado |
|:--|:--|:--|
| `+ - * /` | numéricos | tipo común |
| `%` | enteros | `int` |
| `**` | numéricos | ver `powerExpression` |
| `+ -` | `T*` y `int` | `T*` |
| `& \| ^ ~ << >>` | enteros | `int` |
| `< > <= >=` | numéricos | `bool` |
| `== !=` | iguales tras la promoción, `string` o puntero y `null` | `bool` |
| `&& \|\| !` (`and or not`) | de condición | `bool` |
| `&x` | *lvalue* de tipo `T` | `T*` |
| `*p` | `T*` | `T` (*lvalue*) |

**Asignabilidad** (asignación, inicialización, argumento y `return`): el tipo
es el mismo; o `int`, `char` y `bool` entre sí; o `int → float` (convierte);
o `float → int` (trunca y avisa); o `null` o `T*` hacia `void*`; o `null`
hacia cualquier puntero; o `string` desde un literal de cadena.

**Condiciones** (`if`, `while`, `for`, `!`, `&&`, `||`): `bool`, `int`,
`char` o puntero. Un valor distinto de 0 es verdadero.

## 6. Errores y avisos semánticos

Cada diagnóstico tiene el formato `archivo:línea: error: mensaje` o
`archivo:línea: aviso: mensaje`. La línea es la del fuente original, gracias
a las marcas `#linea` del preprocesador. Un **error** impide generar el
`.asm`, pero el análisis continúa para informar todos los errores. Un
**aviso** no impide generar código. Los diagramas de la sección 7 muestran
los errores en rojo y los avisos en amarillo.

Resumen de los errores principales: identificador no declarado, redeclaración
en el mismo ámbito, tipos incompatibles, lado izquierdo no asignable,
`break`/`continue` fuera de un ciclo, `return` con o sin valor según la
rutina, función que puede terminar sin `return`, número o tipo de argumentos,
campo inexistente, dimensión no constante o no positiva, índice no entero,
división entre la constante 0, operando no numérico, entero u booleano según
el operador, y operandos de `asm` que no coinciden con el formato del opcode.

> **Nota.** `AnalizadorLexico/test_programa.dx` es una prueba **léxica** del
> Taller 1. Tiene bloques `asm` sin operandos y un `for k in fib` que indexa
> con el elemento, así que el análisis semántico lo rechaza. Eso es lo
> esperado; los programas de prueba del inciso f se escriben para ser válidos.

## 7. Interpretación semántica de cada producción

Cada producción tiene:

* su **regla** E-BNF (copiada de la gramática);
* los **atributos** que usa;
* la **interpretación semántica** en lenguaje natural: qué hace el lenguaje
  al reconocer el patrón;
* las **verificaciones** semánticas;
* el **esquema de traducción** al ensamblador DUOS, cuando genera código;
* el **diagrama de actividad UML** de la acción semántica. El nodo inicial es
  el círculo negro, los rombos son decisiones y ciclos, el rojo es un error,
  el amarillo es un aviso y el círculo doble es el final.

### 7.1 Programa y unidades de nivel superior

#### 7.1.1 `program`

```ebnf
program            ::= { topLevelItem } ;
```

**Atributos:** ↑ program.codigo (programa .asm completo)

**Interpretación semántica.** Es la unidad de compilación: un archivo `.dx` ya preprocesado. Al
reconocerlo, el compilador crea el ámbito global y hace el análisis en dos
pasadas sobre el árbol sintáctico. La primera registra las firmas de todos los
`struct` y subprogramas, para que se puedan usar antes de su definición (y
para permitir la recursión mutua). La segunda verifica tipos y genera el
código. Las sentencias de nivel superior se ejecutan en el orden del texto,
antes de llamar al punto de entrada: la rutina marcada con `@entry` o, si no
hay ninguna, `proc main()`. Si no hay punto de entrada, el programa son solo
las sentencias de nivel superior. El resultado es un programa ensamblador DUOS
que incluye las bibliotecas precompiladas que necesita (`#include <macros>`,
`<fpu>`, `<duoxc_rt>` y, si se usa, `<mate>`) y que sigue la cadena única
pp → ensamblador → cargador → emulador.

**Verificaciones:**

* Hay a lo sumo un punto de entrada (`@entry` o `main`); dos son error.
* El punto de entrada es un `proc` sin parámetros.
* Toda rutina declarada se define; todo `struct` adelantado (`struct T;`) se completa si se usa por valor.
* Si hubo errores no se genera código (el compilador informa todos los errores, no solo el primero).

**Traducción a DUOS:**

```text
#include <macros>
#include <fpu>
#include <duoxc_rt>
#include <mate>              ; imprimir enteros con signo, **, / y % enteros
inicio:
    MATE_INSTALL             ; o FPU_INSTALL si no se usa mate
    RT_INICIAR               ; pila de marcos y montículo
    VECTOR n, isr            ; por cada rutina @vector(n)
    <código de las sentencias de nivel superior>
    CALLN main               ; si hay punto de entrada
    HALT
<código de cada rutina>
<datos: variables globales, marcos, literales .DOUBLE y cadenas>
```

![Acción semántica de program](semantica/uml/act_program.svg)

*Figura: Acción semántica de program. Fuente: [`act_program.mmd`](semantica/uml/act_program.mmd).*

#### 7.1.2 `topLevelItem`

```ebnf
topLevelItem       ::= annotation topLevelItem
                     | structDeclaration
                     | routineDefinition
                     | declaration
                     | statement ;
```

**Atributos:** ↓ anotaciones pendientes; ↑ item.codigo

**Interpretación semántica.** Clasifica cada unidad del archivo. Una anotación se acumula y se aplica a
la unidad que la sigue. Las declaraciones de `struct` y de rutinas no generan
código en el lugar donde aparecen: el `struct` solo crea un tipo y la rutina
va a la zona de subprogramas. Una declaración de nivel superior crea variables
globales, con almacenamiento estático. Una sentencia de nivel superior se
agrega al código de inicio del programa. Aquí entra también la definición de
constantes con nombre calificado (`DUOX::BASE = 0x1000;`).

**Verificaciones:**

* Las anotaciones se aplican solo a la unidad siguiente.
* `return`, `break` y `continue` no pueden aparecer en el nivel superior.

![Acción semántica de topLevelItem](semantica/uml/act_topLevelItem.svg)

*Figura: Acción semántica de topLevelItem. Fuente: [`act_topLevelItem.mmd`](semantica/uml/act_topLevelItem.mmd).*

#### 7.1.3 `annotation`

```ebnf
annotation         ::= '@' qualifiedName [ '(' [ argumentList ] ')' ] ;
```

**Atributos:** ↑ anotacion(nombre, args)

**Interpretación semántica.** Agrega metadatos a la unidad siguiente. El compilador reconoce estas
anotaciones:

* `@entry`: marca el punto de entrada.
* `@vector(n)`: instala una rutina `interrupt` en el vector `n` al iniciar.
* `@inline`: sugiere expandir una función pequeña en lugar de llamarla.
* `@deprecated("msg")`: cada uso del símbolo produce un aviso con `msg`.

Las demás (`@version`, `@local`, etc.) solo se guardan en la tabla de símbolos
como información y no cambian el código. Una anotación desconocida produce un
aviso, no un error.

**Verificaciones:**

* Los argumentos de una anotación son expresiones constantes.
* `@vector(n)`: `n` es 0 (reemplaza la rutina de teclado del mini-SO) o un vector libre (8-15, 30 o 31); 1 (impresión), 2-7 (`mate`) y 16-29 (FPU) están ocupados. Solo aplica a rutinas `interrupt`.
* `@entry` solo aplica a un `proc` sin parámetros.

![Acción semántica de annotation](semantica/uml/act_annotation.svg)

*Figura: Acción semántica de annotation. Fuente: [`act_annotation.mmd`](semantica/uml/act_annotation.mmd).*

### 7.2 Tipos

#### 7.2.1 `typeSpec`

```ebnf
typeSpec           ::= { 'array' | 'matrix' } baseType ;
```

**Atributos:** ↑ typeSpec.tipo, ↑ typeSpec.rango (número de array/matrix)

**Interpretación semántica.** Construye el tipo base y le aplica los prefijos `array` (rango 1) y
`matrix` (rango 2). Las dimensiones concretas las da el declarador
(`array int v[10]`). Se admite `array matrix T` (arreglo de matrices), pero
cada prefijo debe tener sus dimensiones en el declarador.

**Verificaciones:**

* `void` solo es válido como tipo de retorno o detrás de `*` (puntero genérico).
* El rango total (suma de prefijos) es a lo sumo 3.

![Acción semántica de typeSpec](semantica/uml/act_typeSpec.svg)

*Figura: Acción semántica de typeSpec. Fuente: [`act_typeSpec.mmd`](semantica/uml/act_typeSpec.mmd).*

#### 7.2.2 `typeRef`

```ebnf
typeRef            ::= typeSpec { '*' } ;
```

**Atributos:** ↑ typeRef.tipo

**Interpretación semántica.** Tipo de una referencia: el tipo de `typeSpec` con cero o más niveles de
puntero. Se usa en el tipo de retorno de `func` y en `sizeof`. Un puntero es
una dirección de 64 bits.

**Verificaciones:**

* Un tipo `struct T` incompleto solo se admite detrás de `*`.

![Acción semántica de typeRef](semantica/uml/act_typeRef.svg)

*Figura: Acción semántica de typeRef. Fuente: [`act_typeRef.mmd`](semantica/uml/act_typeRef.mmd).*

#### 7.2.3 `baseType`

```ebnf
baseType           ::= scalarType
                     | definedType
                     | 'struct' structName ;
```

**Atributos:** ↑ baseType.tipo

**Interpretación semántica.** Elige el tipo base: un escalar, un tipo definido por el usuario o
`struct Nombre`. Con `struct Nombre` el tipo se busca por su palabra clave,
así que puede ser un `struct` adelantado.

**Verificaciones:**

* El nombre debe ser un `struct` declarado (completo o adelantado).

![Acción semántica de baseType](semantica/uml/act_baseType.svg)

*Figura: Acción semántica de baseType. Fuente: [`act_baseType.mmd`](semantica/uml/act_baseType.mmd).*

#### 7.2.4 `scalarType`

```ebnf
scalarType         ::= 'int' | 'float' | 'char' | 'bool' | 'string' | 'void' ;
```

**Atributos:** ↑ scalarType.tipo

**Interpretación semántica.** Los tipos escalares ocupan una palabra de 64 bits:

| Tipo | Representación en DUOS |
|:--|:--|
| `int` | entero con signo en complemento a dos |
| `float` | binario de 64 bits IEEE 754 (doble precisión) |
| `char` | código del carácter (0-255) |
| `bool` | 0 (falso) o 1 (verdadero) |
| `string` | dirección de una cadena `[largo \| c0 \| c1 ...]` |
| `void` | sin valor |

![Acción semántica de scalarType](semantica/uml/act_scalarType.svg)

*Figura: Acción semántica de scalarType. Fuente: [`act_scalarType.mmd`](semantica/uml/act_scalarType.mmd).*

#### 7.2.5 `definedType`

```ebnf
definedType        ::= ID_TIPO { '::' identifier } ;
```

**Atributos:** ↑ definedType.tipo

**Interpretación semántica.** Un tipo con nombre (`Punto2D`, `Geo::Punto`). El analizador léxico ya lo
entregó como `ID_TIPO` porque el nombre está en la tabla de símbolos como
`struct`. Con `::` se busca el tipo dentro del espacio de nombres indicado.

**Verificaciones:**

* Cada parte calificada debe existir y la última debe ser un tipo.

![Acción semántica de definedType](semantica/uml/act_definedType.svg)

*Figura: Acción semántica de definedType. Fuente: [`act_definedType.mmd`](semantica/uml/act_definedType.mmd).*

#### 7.2.6 `structName`

```ebnf
structName         ::= ( identifier | ID_TIPO ) { '::' identifier } ;
```

**Atributos:** ↑ structName.nombre (calificado)

**Interpretación semántica.** Nombre de un `struct` en su declaración o en `struct T x;`. Puede ser un
`ID` (tipo nuevo) o un `ID_TIPO` (ya conocido, como al completar un `struct`
adelantado).

![Acción semántica de structName](semantica/uml/act_structName.svg)

*Figura: Acción semántica de structName. Fuente: [`act_structName.mmd`](semantica/uml/act_structName.mmd).*

#### 7.2.7 `qualifiedName`

```ebnf
qualifiedName      ::= identifier { '::' identifier } ;
```

**Atributos:** ↑ qualifiedName.texto, ↑ qualifiedName.simbolo

**Interpretación semántica.** Un nombre, posiblemente calificado (`DUOX::STACK_TOP`). En una expresión
se resuelve con las reglas de ámbito: primero el bloque actual, luego los
bloques que lo encierran, la rutina, y por último el ámbito global. `A::b`
busca `b` en el espacio de nombres `A`. Así queda ligado el uso de un nombre a
su declaración (y se marca el símbolo como usado).

**Verificaciones:**

* Un nombre usado debe estar declarado, salvo en una definición de constante calificada en el nivel superior (`DUOX::X = ...;`).
* Si el símbolo tiene `@deprecated`, se avisa.

![Acción semántica de qualifiedName](semantica/uml/act_qualifiedName.svg)

*Figura: Acción semántica de qualifiedName. Fuente: [`act_qualifiedName.mmd`](semantica/uml/act_qualifiedName.mmd).*

#### 7.2.8 `identifier`

```ebnf
identifier         ::= ID ;
```

**Atributos:** ↑ identifier.nombre, ↑ identifier.linea

**Interpretación semántica.** El lexema de un `ID`. Lleva la línea donde apareció, que el
preprocesador conserva con las marcas `#linea`, para que los mensajes
semánticos indiquen el archivo y la línea originales.

![Acción semántica de identifier](semantica/uml/act_identifier.svg)

*Figura: Acción semántica de identifier. Fuente: [`act_identifier.mmd`](semantica/uml/act_identifier.mmd).*

### 7.3 Tipos de datos abstractos y declaraciones

#### 7.3.1 `structDeclaration`

```ebnf
structDeclaration  ::= 'struct' structName ( structBody | ';' ) ;
```

**Atributos:** ↑ símbolo de tipo struct en ts

**Interpretación semántica.** Declara un tipo de dato abstracto. `struct T;` es una declaración
adelantada: crea un tipo incompleto, que sirve para declarar punteros
(`T* siguiente`). `struct T { ... }` lo define: le da a cada campo un
desplazamiento en palabras y calcula el tamaño. Un valor de tipo `struct`
ocupa palabras contiguas, con los campos en el orden en que se declaran.
Desde ese momento el nombre es un `ID_TIPO`.

**Verificaciones:**

* Un struct no se define dos veces.
* Un struct no se contiene a sí mismo por valor (sí por puntero).
* Los nombres de los campos no se repiten.

![Acción semántica de structDeclaration](semantica/uml/act_structDeclaration.svg)

*Figura: Acción semántica de structDeclaration. Fuente: [`act_structDeclaration.mmd`](semantica/uml/act_structDeclaration.mmd).*

#### 7.3.2 `structBody`

```ebnf
structBody         ::= '{' { fieldDeclaration } '}' [ ';' ] ;
```

**Atributos:** ↓ struct actual; ↑ lista de campos

**Interpretación semántica.** Abre el ámbito del `struct`, declara sus campos en orden y lo cierra. El
`;` final es opcional.

![Acción semántica de structBody](semantica/uml/act_structBody.svg)

*Figura: Acción semántica de structBody. Fuente: [`act_structBody.mmd`](semantica/uml/act_structBody.mmd).*

#### 7.3.3 `fieldDeclaration`

```ebnf
fieldDeclaration   ::= typeSpec declaratorList ';' ;
```

**Atributos:** ↓ desplazamiento; ↑ campos

**Interpretación semántica.** Declara uno o más campos del mismo tipo. Cada campo recibe el
desplazamiento siguiente dentro del `struct` (en bytes, múltiplo de 8). Un
campo arreglo con dimensiones constantes se guarda en línea, dentro del
`struct`.

**Verificaciones:**

* El tipo del campo es completo, o es un puntero.
* Un campo no tiene inicializador.
* Un campo no es del mismo tipo `struct` que lo contiene (solo por puntero).

![Acción semántica de fieldDeclaration](semantica/uml/act_fieldDeclaration.svg)

*Figura: Acción semántica de fieldDeclaration. Fuente: [`act_fieldDeclaration.mmd`](semantica/uml/act_fieldDeclaration.mmd).*

#### 7.3.4 `declaration`

```ebnf
declaration        ::= typeSpec declaratorList ';' ;
```

**Atributos:** ↓ ámbito actual; ↑ declaration.codigo

**Interpretación semántica.** Declara variables. `typeSpec` da el tipo base, que baja como atributo
heredado a cada declarador (definición L-atribuida). Una variable global
ocupa una celda estática; una local ocupa una celda del marco de su rutina.
El valor inicial lo da el inicializador; si no hay inicializador, la variable
empieza en 0 (`0.0`, `false`, `null`). Esto se repite cada vez que se ejecuta
la declaración, así que una variable local se reinicia en cada iteración y en
cada llamada.

**Verificaciones:**

* Ver `declarator`.

**Traducción a DUOS:**

```text
    ; int x = e;   (x global o celda del marco)
    <código de e>
    MOV x, e.lugar
    ; float y;     (sin inicializador)
    SET y, 0
```

![Acción semántica de declaration](semantica/uml/act_declaration.svg)

*Figura: Acción semántica de declaration. Fuente: [`act_declaration.mmd`](semantica/uml/act_declaration.mmd).*

#### 7.3.5 `declaratorList`

```ebnf
declaratorList     ::= declarator { ',' declarator } ;
```

**Atributos:** ↓ tipo heredado; ↑ codigo

**Interpretación semántica.** Aplica el mismo tipo base a cada declarador separado por comas. Las
variables se declaran de izquierda a derecha, así que un inicializador puede
usar una variable declarada antes en la misma lista (`int a = 1, b = a + 1;`).

![Acción semántica de declaratorList](semantica/uml/act_declaratorList.svg)

*Figura: Acción semántica de declaratorList. Fuente: [`act_declaratorList.mmd`](semantica/uml/act_declaratorList.mmd).*

#### 7.3.6 `declarator`

```ebnf
declarator         ::= { '*' } identifier
                       [ arrayDimensions ]
                       [ '=' initializer ] ;
```

**Atributos:** ↓ tipo heredado; ↑ simbolo, codigo

**Interpretación semántica.** Crea una variable. El tipo final se construye así: tipo heredado, luego
los `*` (punteros) y luego las dimensiones (`[n]`, `[f][c]`). Un arreglo
guarda un encabezado `[capacidad | longitud]` seguido de los elementos. Una
matriz guarda `[filas | columnas]` seguido de los elementos por filas. Es el
mismo formato de `estructuras.lib` (Tarea 29), así que sus rutinas sirven
para estos datos. Si hay inicializador, se evalúa y se asigna, con
conversión `int → float` cuando corresponde.

**Verificaciones:**

* El nombre no está declarado ya en el mismo ámbito (sí puede ocultar uno de un ámbito exterior; se avisa).
* Las dimensiones son expresiones constantes enteras mayores que 0.
* El número de dimensiones coincide con el rango de `typeSpec` (array = 1, matrix = 2), o define el rango si no hay prefijo.
* El inicializador es asignable al tipo (ver `initializer`).
* No se declaran variables de tipo `void` ni de un `struct` incompleto.

**Traducción a DUOS:**

```text
    ; array int v[3] = {1, 2, 3};
v:  .WORD 3, 3, 0, 0, 0        ; capacidad, longitud, elementos
    SET v+16, 1
    SET v+24, 2
    SET v+32, 3
```

![Acción semántica de declarator](semantica/uml/act_declarator.svg)

*Figura: Acción semántica de declarator. Fuente: [`act_declarator.mmd`](semantica/uml/act_declarator.mmd).*

#### 7.3.7 `arrayDimensions`

```ebnf
arrayDimensions    ::= '[' expression ']' { '[' expression ']' } ;
```

**Atributos:** ↑ lista de dimensiones constantes

**Interpretación semántica.** Da los tamaños de cada dimensión. El compilador las evalúa en tiempo de
compilación (plegado de constantes), porque el espacio de un arreglo
declarado se reserva estáticamente. Para un tamaño que solo se conoce al
ejecutar el programa se usa `new T[n]`.

**Verificaciones:**

* Cada dimensión es una expresión constante de tipo entero y mayor que 0.

![Acción semántica de arrayDimensions](semantica/uml/act_arrayDimensions.svg)

*Figura: Acción semántica de arrayDimensions. Fuente: [`act_arrayDimensions.mmd`](semantica/uml/act_arrayDimensions.mmd).*

#### 7.3.8 `initializer`

```ebnf
initializer        ::= expression
                     | '{' [ initializer { ',' initializer } ] '}' ;
```

**Atributos:** ↓ tipo esperado; ↑ lugar o lista de valores

**Interpretación semántica.** Da el valor inicial. Una expresión se convierte al tipo esperado. Una
lista entre llaves inicializa, en orden, los elementos de un arreglo, las
filas de una matriz (con listas anidadas) o los campos de un `struct`. Los
elementos que faltan quedan en cero.

**Verificaciones:**

* Una expresión debe ser asignable al tipo esperado (`int → float` se convierte; `float → int` trunca y avisa).
* Una lista solo inicializa arreglos, matrices o `struct`, y no tiene más elementos que el destino.
* Las listas anidadas tienen la misma forma que las dimensiones.

![Acción semántica de initializer](semantica/uml/act_initializer.svg)

*Figura: Acción semántica de initializer. Fuente: [`act_initializer.mmd`](semantica/uml/act_initializer.mmd).*

### 7.4 Subprogramas

#### 7.4.1 `routineDefinition`

```ebnf
routineDefinition  ::= [ 'interrupt' ]
                       ( functionDefinition | procedureDefinition ) ;
```

**Atributos:** ↑ símbolo de rutina

**Interpretación semántica.** Una rutina es una función (`func`, devuelve un valor) o un procedimiento
(`proc`, no devuelve). Con `interrupt` es una rutina de servicio de
interrupción: termina con `IRET` en vez de `RET`, guarda y restaura los
temporales que usa y puede instalarse en un vector con `@vector(n)`. Una
rutina `interrupt` no se llama desde el programa: la llama el hardware.

**Verificaciones:**

* Una rutina `interrupt` es un `proc` sin parámetros.
* Las rutinas `interrupt` no se llaman directamente.

![Acción semántica de routineDefinition](semantica/uml/act_routineDefinition.svg)

*Figura: Acción semántica de routineDefinition. Fuente: [`act_routineDefinition.mmd`](semantica/uml/act_routineDefinition.mmd).*

#### 7.4.2 `functionDefinition`

```ebnf
functionDefinition ::= 'func' identifier '(' [ parameterList ] ')'
                       ':' typeRef compoundStatement ;
```

**Atributos:** ↑ símbolo función, código de la rutina

**Interpretación semántica.** Define una función. En la primera pasada se registra su firma (nombre,
parámetros y tipo de retorno), así que puede llamarse a sí misma o llamarse
antes de definirse. Al reconocer el cuerpo:

1. Abre el ámbito de la rutina y declara los parámetros.
2. Asigna a la rutina un **marco** estático (`f_marco`) con parámetros,
   variables locales y temporales.
3. Analiza el cuerpo.
4. Genera la etiqueta de entrada, el cuerpo y un epílogo común al que saltan
   todos los `return`.

El valor de retorno se deja en la celda global `_rt_ret` (fuera del marco),
para que sobreviva a la restauración del marco en una llamada recursiva (ver
la convención de llamada en la sección 3.4).

**Verificaciones:**

* El nombre no está declarado en el ámbito global.
* El tipo de retorno no es `void` (para eso está `proc`).
* Todo camino del cuerpo termina en `return expresión`; si no, error "la función puede terminar sin devolver valor".

**Traducción a DUOS:**

```text
f:                          ; entrada (CALLN f)
    <cuerpo>
f_fin:                      ; epílogo común
    RET
```

![Acción semántica de functionDefinition](semantica/uml/act_functionDefinition.svg)

*Figura: Acción semántica de functionDefinition. Fuente: [`act_functionDefinition.mmd`](semantica/uml/act_functionDefinition.mmd).*

#### 7.4.3 `procedureDefinition`

```ebnf
procedureDefinition ::= 'proc' identifier '(' [ parameterList ] ')'
                        compoundStatement ;
```

**Atributos:** ↑ símbolo procedimiento, código de la rutina

**Interpretación semántica.** Igual que una función, pero sin valor de retorno: su tipo es `void` y un
`return` no lleva expresión. Si el control llega al final del cuerpo, la
rutina retorna. `proc main()` es el punto de entrada cuando no hay `@entry`.

**Verificaciones:**

* Los `return` del cuerpo no llevan expresión.

**Traducción a DUOS:**

```text
p:
    <cuerpo>
p_fin:
    RET                     ; IRET si es interrupt
```

![Acción semántica de procedureDefinition](semantica/uml/act_procedureDefinition.svg)

*Figura: Acción semántica de procedureDefinition. Fuente: [`act_procedureDefinition.mmd`](semantica/uml/act_procedureDefinition.mmd).*

#### 7.4.4 `parameterList`

```ebnf
parameterList      ::= parameter { ',' parameter } ;
```

**Atributos:** ↑ lista de parámetros (tipo, nombre, valor por defecto)

**Interpretación semántica.** Declara los parámetros en orden. Cada uno ocupa una celda del marco. Los
parámetros con valor por defecto van al final: una llamada puede omitirlos, y
entonces la llamada misma pone el valor por defecto.

**Verificaciones:**

* Los nombres de los parámetros no se repiten.
* Después de un parámetro con valor por defecto, todos tienen valor por defecto.

![Acción semántica de parameterList](semantica/uml/act_parameterList.svg)

*Figura: Acción semántica de parameterList. Fuente: [`act_parameterList.mmd`](semantica/uml/act_parameterList.mmd).*

#### 7.4.5 `parameter`

```ebnf
parameter          ::= typeSpec parameterDeclarator [ '=' expression ] ;
```

**Atributos:** ↑ parámetro(nombre, tipo, defecto)

**Interpretación semántica.** Declara un parámetro. Los escalares, punteros y `struct` se pasan por
valor: la llamada copia el argumento en la celda del parámetro (un `struct`
completo se copia con `MEM_COPY`). Los arreglos y matrices se pasan por
referencia: se copia la dirección del encabezado, así que la rutina conoce las
dimensiones reales leyendo el encabezado.

**Verificaciones:**

* El valor por defecto es una expresión constante, asignable al tipo del parámetro.
* El tipo no es `void`.

![Acción semántica de parameter](semantica/uml/act_parameter.svg)

*Figura: Acción semántica de parameter. Fuente: [`act_parameter.mmd`](semantica/uml/act_parameter.mmd).*

#### 7.4.6 `parameterDeclarator`

```ebnf
parameterDeclarator ::= { '*' } identifier
                        [ '[' [ expression ] ']'
                          { '[' [ expression ] ']' } ] ;
```

**Atributos:** ↑ nombre, punteros, dimensiones

**Interpretación semántica.** Nombre del parámetro con sus `*` y sus corchetes. En un parámetro la
dimensión puede omitirse (`int v[]`), porque el tamaño real viene en el
encabezado del arreglo que se pasa.

**Verificaciones:**

* Si una dimensión se da, es una constante positiva y debe coincidir con la del argumento.

![Acción semántica de parameterDeclarator](semantica/uml/act_parameterDeclarator.svg)

*Figura: Acción semántica de parameterDeclarator. Fuente: [`act_parameterDeclarator.mmd`](semantica/uml/act_parameterDeclarator.mmd).*

### 7.5 Sentencias

#### 7.5.1 `statement`

```ebnf
statement          ::= compoundStatement
                     | ifStatement
                     | whileStatement
                     | forStatement
                     | printStatement
                     | asmBlock
                     | 'break' ';'
                     | 'continue' ';'
                     | 'return' [ expression ] ';'
                     | 'halt' ';'
                     | expressionStatement
                     | emptyStatement ;
```

**Atributos:** ↓ etiquetas de ciclo (break/continue), rutina actual; ↑ codigo, termina

**Interpretación semántica.** Despacha a cada clase de sentencia. Las sentencias simples se
interpretan así:

* `break;` salta a la salida del ciclo más interno.
* `continue;` salta al punto de continuación del ciclo más interno (la
  condición en `while`, el incremento en `for`).
* `return [e];` deja el valor en `_rt_ret` y salta al epílogo de la rutina.
* `halt;` detiene el núcleo con `HALT`.

El atributo `termina` dice si la sentencia nunca sigue a la siguiente
(`return`, `break`, `continue`, `halt`). Con él se detecta código inalcanzable
y se comprueba que una función siempre devuelve valor.

**Verificaciones:**

* `break` y `continue` solo dentro de un ciclo.
* `return e` solo en `func`, con `e` asignable al tipo de retorno; `return;` solo en `proc`.
* `return` no aparece en el nivel superior.

**Traducción a DUOS:**

```text
    ; return e;              ; break;          ; continue;
    <código de e>            JMP L_fin         JMP L_cont
    MOV _rt_ret, e.lugar
    JMP f_fin
```

![Acción semántica de statement](semantica/uml/act_statement.svg)

*Figura: Acción semántica de statement. Fuente: [`act_statement.mmd`](semantica/uml/act_statement.mmd).*

#### 7.5.2 `statementList`

```ebnf
statementList      ::= { blockItem } ;
```

**Atributos:** ↑ codigo, termina

**Interpretación semántica.** Ejecuta las sentencias y declaraciones en secuencia: el código es la
concatenación del código de cada una. Si después de una sentencia que
`termina` hay más código, ese código es inalcanzable (aviso).

**Verificaciones:**

* Aviso de código inalcanzable.

![Acción semántica de statementList](semantica/uml/act_statementList.svg)

*Figura: Acción semántica de statementList. Fuente: [`act_statementList.mmd`](semantica/uml/act_statementList.mmd).*

#### 7.5.3 `blockItem`

```ebnf
blockItem          ::= annotation blockItem
                     | declaration
                     | statement ;
```

**Atributos:** ↑ codigo, termina

**Interpretación semántica.** Elemento de un bloque: una declaración local o una sentencia, con
anotaciones opcionales que se aplican a ese elemento.

![Acción semántica de blockItem](semantica/uml/act_blockItem.svg)

*Figura: Acción semántica de blockItem. Fuente: [`act_blockItem.mmd`](semantica/uml/act_blockItem.mmd).*

#### 7.5.4 `compoundStatement`

```ebnf
compoundStatement  ::= '{' statementList '}' ;
```

**Atributos:** ↑ codigo, termina

**Interpretación semántica.** Un bloque `{ ... }` abre un ámbito nuevo: los nombres que declara solo
existen hasta la llave de cierre y pueden ocultar a los de fuera. Sus
variables locales usan celdas del marco de la rutina; al cerrar el bloque,
esas celdas pueden reusarse para bloques hermanos.

![Acción semántica de compoundStatement](semantica/uml/act_compoundStatement.svg)

*Figura: Acción semántica de compoundStatement. Fuente: [`act_compoundStatement.mmd`](semantica/uml/act_compoundStatement.mmd).*

#### 7.5.5 `expressionStatement`

```ebnf
expressionStatement ::= expression ';' ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Evalúa la expresión por sus efectos (asignación, llamada, `free`) y
descarta el valor. Los temporales que usó se liberan al terminar la
sentencia.

**Verificaciones:**

* Si la expresión no tiene efectos (por ejemplo `a + 1;`), se avisa.

**Traducción a DUOS:**

```text
    <código de la expresión>   ; el lugar del resultado se descarta
```

![Acción semántica de expressionStatement](semantica/uml/act_expressionStatement.svg)

*Figura: Acción semántica de expressionStatement. Fuente: [`act_expressionStatement.mmd`](semantica/uml/act_expressionStatement.mmd).*

#### 7.5.6 `emptyStatement`

```ebnf
emptyStatement     ::= ';' ;
```

**Atributos:** ↑ codigo vacío

**Interpretación semántica.** La sentencia vacía `;` no hace nada y no genera código.

![Acción semántica de emptyStatement](semantica/uml/act_emptyStatement.svg)

*Figura: Acción semántica de emptyStatement. Fuente: [`act_emptyStatement.mmd`](semantica/uml/act_emptyStatement.mmd).*

#### 7.5.7 `ifStatement`

```ebnf
ifStatement        ::= 'if' expression 'do' statementList
                       { 'elif' expression 'do' statementList }
                       [ 'else' statementList ]
                       'fi' ;
```

**Atributos:** ↑ codigo, termina

**Interpretación semántica.** Selección múltiple. Se evalúan las condiciones en orden. La primera que
sea verdadera ejecuta su lista de sentencias y el control pasa después del
`fi`. Si ninguna es verdadera, se ejecuta el `else` si existe. Cada rama abre
su propio ámbito. La sentencia `termina` solo si tiene `else` y todas las
ramas terminan.

**Verificaciones:**

* Cada condición es de tipo `bool`, `int`, `char` o puntero (distinto de 0 o de `null` es verdadero); `float`, `string` y `struct` son error.

**Traducción a DUOS:**

```text
    <código de c1>
    JEQI c1.lugar, 0, L1    ; falsa: siguiente rama
    <rama 1>
    JMP L_fi
L1: <código de c2>          ; elif
    JEQI c2.lugar, 0, L2
    <rama 2>
    JMP L_fi
L2: <rama else>
L_fi:
```

![Acción semántica de ifStatement](semantica/uml/act_ifStatement.svg)

*Figura: Acción semántica de ifStatement. Fuente: [`act_ifStatement.mmd`](semantica/uml/act_ifStatement.mmd).*

#### 7.5.8 `whileStatement`

```ebnf
whileStatement     ::= 'while' expression 'do' statementList 'done' ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Iteración con condición al inicio. Mientras la condición sea verdadera se
ejecuta el cuerpo. Si es falsa la primera vez, el cuerpo no se ejecuta.
`break` sale del ciclo y `continue` vuelve a evaluar la condición.

**Verificaciones:**

* La condición es de tipo `bool`, `int`, `char` o puntero.

**Traducción a DUOS:**

```text
L_ini:
    <código de c>
    JEQI c.lugar, 0, L_fin
    <cuerpo>                ; continue -> JMP L_ini ; break -> JMP L_fin
    JMP L_ini
L_fin:
```

![Acción semántica de whileStatement](semantica/uml/act_whileStatement.svg)

*Figura: Acción semántica de whileStatement. Fuente: [`act_whileStatement.mmd`](semantica/uml/act_whileStatement.mmd).*

#### 7.5.9 `forStatement`

```ebnf
forStatement       ::= 'for' forHeader 'do' statementList 'done' ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Iteración controlada por un encabezado. Abre un ámbito que contiene las
variables del encabezado y el cuerpo. El encabezado define la inicialización,
la condición y el paso (ver `forHeader`). `continue` salta al paso y `break` a
la salida.

**Traducción a DUOS:**

```text
    <inicialización>
L_cond:
    <condición>   JEQI c, 0, L_fin
    <cuerpo>
L_cont:
    <paso>
    JMP L_cond
L_fin:
```

![Acción semántica de forStatement](semantica/uml/act_forStatement.svg)

*Figura: Acción semántica de forStatement. Fuente: [`act_forStatement.mmd`](semantica/uml/act_forStatement.mmd).*

#### 7.5.10 `forHeader`

```ebnf
forHeader          ::= identifier 'in' expression
                     | '(' [ forInit ] ';' [ expression ] ';'
                       [ expression ] ')' ;
```

**Atributos:** ↑ inicio, condicion, paso (código)

**Interpretación semántica.** Hay dos formas de encabezado.

* **`x in e`** recorre una colección. Si `e` es un arreglo, `x` toma cada
  elemento en orden. Si es una matriz, toma los elementos por filas. Si es un
  `string`, toma cada carácter. Si es un entero `n`, toma los valores 0, 1,
  ..., n−1. `x` es una variable nueva del ciclo, del tipo del elemento, que
  oculta otra del mismo nombre. `e` se evalúa una sola vez y se usa un índice
  oculto.
* **`(inicio; condición; paso)`** es el ciclo de C: el inicio se ejecuta una
  vez, la condición se evalúa antes de cada vuelta (si falta, es verdadera) y
  el paso se ejecuta después de cada vuelta.

**Verificaciones:**

* En `x in e`, `e` es un arreglo, una matriz, un `string` o un entero.
* La condición, si existe, es de tipo válido para condiciones.

**Traducción a DUOS:**

```text
    ; for x in v   (v arreglo)
    SET _i, 0
    MOV _n, v.longitud
L_cond:
    JGE _i, _n, L_fin
    RT_LEER x, v, _i        ; x <- v[_i]
    <cuerpo>
L_cont:
    ADDI _i, _i, 1
    JMP L_cond
```

![Acción semántica de forHeader](semantica/uml/act_forHeader.svg)

*Figura: Acción semántica de forHeader. Fuente: [`act_forHeader.mmd`](semantica/uml/act_forHeader.mmd).*

#### 7.5.11 `forInit`

```ebnf
forInit            ::= declarationWithoutSemi | expression ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Inicialización del `for` de C: una declaración (sus variables viven solo
dentro del `for`) o una expresión que se evalúa por sus efectos.

![Acción semántica de forInit](semantica/uml/act_forInit.svg)

*Figura: Acción semántica de forInit. Fuente: [`act_forInit.mmd`](semantica/uml/act_forInit.mmd).*

#### 7.5.12 `declarationWithoutSemi`

```ebnf
declarationWithoutSemi ::= typeSpec declaratorList ;
```

**Atributos:** ↓ ámbito del for; ↑ codigo

**Interpretación semántica.** Igual que `declaration`, sin el `;`. Las variables pertenecen al ámbito del `for`.

**Verificaciones:**

* Las de `declarator`.

![Acción semántica de declarationWithoutSemi](semantica/uml/act_declarationWithoutSemi.svg)

*Figura: Acción semántica de declarationWithoutSemi. Fuente: [`act_declarationWithoutSemi.mmd`](semantica/uml/act_declarationWithoutSemi.mmd).*

#### 7.5.13 `printStatement`

```ebnf
printStatement     ::= ( 'print' | 'println' )
                       '(' [ argumentList ] ')' ';' ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Escribe en la consola de la máquina los argumentos, de izquierda a
derecha y separados por un espacio. `println` agrega un salto de línea al
final; `println()` solo escribe el salto. Cada tipo se imprime así:

| Tipo | Rutina | Ejemplo |
|:--|:--|:--|
| `int` | `ISPRINTV` (mate, con signo) | `-42` |
| `float` | `FPRINTV` (FPU, IEEE 754, `FPREC` decimales) | `5.000000000000000` |
| `char` | `OUT` | `A` |
| `bool` | cadena | `true` / `false` |
| `string` | `RT_PRINTS` (recorre `[largo \| c0 ...]`) | `hola` |
| puntero | `IPRINTV` en hexadecimal | `0x9F10` |

**Verificaciones:**

* Cada argumento es de un tipo imprimible: un `struct`, un arreglo o `void` son error.

**Traducción a DUOS:**

```text
    <código de a1>
    ISPRINTV a1.lugar       ; o FPRINTV / RT_PRINTS / PUTC según el tipo
    PUTC 32
    ...
    NL                      ; solo println
```

![Acción semántica de printStatement](semantica/uml/act_printStatement.svg)

*Figura: Acción semántica de printStatement. Fuente: [`act_printStatement.mmd`](semantica/uml/act_printStatement.mmd).*

### 7.6 Ensamblador en línea

#### 7.6.1 `asmBlock`

```ebnf
asmBlock           ::= 'asm' '{' { asmInstruction } '}' [ ';' ] ;
```

**Atributos:** ↑ codigo

**Interpretación semántica.** Inserta instrucciones nativas de DUOS en el lugar del bloque, sin
cambios. El compilador no analiza su efecto sobre `TOS` y `NOS`: el
programador responde por él. Antes del bloque no queda ningún valor
pendiente en los registros, porque cada sentencia deja sus resultados en
memoria.

**Verificaciones:**

* Las de `asmInstruction`.

**Traducción a DUOS:**

```text
    <instrucciones tal como se escribieron>
```

![Acción semántica de asmBlock](semantica/uml/act_asmBlock.svg)

*Figura: Acción semántica de asmBlock. Fuente: [`act_asmBlock.mmd`](semantica/uml/act_asmBlock.mmd).*

#### 7.6.2 `asmInstruction`

```ebnf
asmInstruction     ::= asmOpcode [ asmOperandList ] [ ';' ] ;
```

**Atributos:** ↑ línea de ensamblador

**Interpretación semántica.** Una instrucción nativa con sus operandos. La cantidad de operandos debe
coincidir con el formato del opcode: Tipo 0 sin operandos, Tipo 1 con uno y
Tipo 2 (`MEM_COPY`) con dos. Un operando puede ser una expresión constante
(inmediato), el nombre de una variable global o de una rutina (su
dirección), o `&x` de una variable local (la dirección de su celda en el
marco).

**Verificaciones:**

* Número de operandos según el formato del opcode.
* Cada operando es constante o una dirección conocida en compilación.
* Aviso si el bloque usa `HALT`, `RET` o `IRET` (el compilador no puede seguir el flujo).

**Traducción a DUOS:**

```text
    MNEMONICO op1[, op2]
```

![Acción semántica de asmInstruction](semantica/uml/act_asmInstruction.svg)

*Figura: Acción semántica de asmInstruction. Fuente: [`act_asmInstruction.mmd`](semantica/uml/act_asmInstruction.mmd).*

#### 7.6.3 `asmOperandList`

```ebnf
asmOperandList     ::= expression { ',' expression } ;
```

**Atributos:** ↑ lista de operandos

**Interpretación semántica.** Lista de los operandos de una instrucción, en el orden del ensamblador.

![Acción semántica de asmOperandList](semantica/uml/act_asmOperandList.svg)

*Figura: Acción semántica de asmOperandList. Fuente: [`act_asmOperandList.mmd`](semantica/uml/act_asmOperandList.mmd).*

#### 7.6.4 `asmOpcode`

```ebnf
asmOpcode          ::= '@asm_NOP'   | '@asm_ADD'   | '@asm_SUB'   | '@asm_MUL'
                     | '@asm_DIV'   | '@asm_MOD'   | '@asm_AND'   | '@asm_OR'
                     | '@asm_XOR'   | '@asm_NOT'   | '@asm_SHL'   | '@asm_SHR'
                     | '@asm_PUSH'  | '@asm_POP'   | '@asm_DUP'   | '@asm_SWAP'
                     | '@asm_LOAD_OFF'   | '@asm_STORE_OFF'
                     | '@asm_LOAD_IMM'   | '@asm_LOAD' | '@asm_STORE'
                     | '@asm_JMP'   | '@asm_JZ'    | '@asm_JNZ'   | '@asm_JGT'
                     | '@asm_JLT'   | '@asm_CALL'  | '@asm_RET'   | '@asm_HALT'
                     | '@asm_CORE_START' | '@asm_CORE_YIELD'
                     | '@asm_GET_CORE'   | '@asm_LOCK' | '@asm_UNLOCK'
                     | '@asm_IN_PORT'    | '@asm_OUT_PORT'
                     | '@asm_NET_SEND'   | '@asm_NET_RECV'
                     | '@asm_NET_STAT'   | '@asm_OUT'
                     | '@asm_CACHE_FLUSH' | '@asm_MEM_COPY'
                     | '@asm_SET_FLAGS'   | '@asm_GET_FLAGS'
                     | '@asm_INT' | '@asm_IRET' | '@asm_EI' | '@asm_DI' ;
```

**Atributos:** ↑ mnemónico, formato

**Interpretación semántica.** Traduce `@asm_X` al mnemónico `X` del ensamblador y a su formato (de la
tabla ISA de `ensamblador.py`). Hay tres excepciones: `CALL`, `JLT` y `JGT`
están redefinidas como macros en `macros.lib` (la versión que despacha por
vector). Por eso `@asm_CALL`, `@asm_JLT` y `@asm_JGT` se emiten con los alias
nativos `CALLN`, `JLTN` y `JGTN` (ver la sección 3.6).

![Acción semántica de asmOpcode](semantica/uml/act_asmOpcode.svg)

*Figura: Acción semántica de asmOpcode. Fuente: [`act_asmOpcode.mmd`](semantica/uml/act_asmOpcode.mmd).*

### 7.7 Expresiones

#### 7.7.1 `expression`

```ebnf
expression         ::= assignmentExpression ;
```

**Atributos:** ↑ tipo, lugar, codigo, es_lvalue

**Interpretación semántica.** Una expresión es una asignación (el nivel de menor precedencia). Toda
expresión sintetiza su **tipo**, el **lugar** donde queda su valor y el
**código** que lo calcula (esquema de traducción dirigida por la sintaxis con
código de tres direcciones). Una expresión constante además se **pliega**: el
compilador calcula su valor y no genera código.

![Acción semántica de expression](semantica/uml/act_expression.svg)

*Figura: Acción semántica de expression. Fuente: [`act_expression.mmd`](semantica/uml/act_expression.mmd).*

#### 7.7.2 `assignmentExpression`

```ebnf
assignmentExpression ::= logicalOrExpression
                         [ assignmentOperator assignmentExpression ] ;
```

**Atributos:** ↑ tipo, lugar, codigo

**Interpretación semántica.** `a = e` guarda el valor de `e` en el *lvalue* `a`. La asignación es una
expresión: su valor es el valor asignado, así que `a = b = 0` funciona (se
asocia a la derecha). `a op= e` equivale a `a = a op e`, pero la dirección de
`a` se calcula una sola vez (`v[f(i)] += 1` llama a `f` una vez). Asignar
`int` a `float` convierte con `I2F`. Asignar `float` a `int` trunca con `F2I`
y avisa. Asignar un `struct` copia todas sus palabras con `MEM_COPY`.

**Verificaciones:**

* El lado izquierdo es un *lvalue*: variable, campo, elemento o `*p`. No puede ser una constante, una llamada, un literal ni un resultado.
* El valor es asignable al tipo del lado izquierdo.
* `%=` y los operadores de bits solo con enteros.

**Traducción a DUOS:**

```text
    ; x = e                  ; v[i] = e  (lvalue indirecto)
    <código de e>            <dirección de v[i] en t_dir>
    MOV x, e.lugar           <código de e>
                             RT_ESCRIBIR t_dir, e.lugar
    ; f = i  (float <- int)
    I2FV f, i
```

![Acción semántica de assignmentExpression](semantica/uml/act_assignmentExpression.svg)

*Figura: Acción semántica de assignmentExpression. Fuente: [`act_assignmentExpression.mmd`](semantica/uml/act_assignmentExpression.mmd).*

#### 7.7.3 `assignmentOperator`

```ebnf
assignmentOperator ::= '=' | '+=' | '-=' | '*=' | '/=' | '%=' ;
```

**Atributos:** ↑ operador

**Interpretación semántica.** Elige la operación: `=` asigna, y `+=`, `-=`, `*=`, `/=` y `%=` combinan
el valor actual con el nuevo usando `+`, `-`, `*`, `/` y `%`.

![Acción semántica de assignmentOperator](semantica/uml/act_assignmentOperator.svg)

*Figura: Acción semántica de assignmentOperator. Fuente: [`act_assignmentOperator.mmd`](semantica/uml/act_assignmentOperator.mmd).*

#### 7.7.4 `logicalOrExpression`

```ebnf
logicalOrExpression ::= logicalAndExpression
                        { ( '||' | 'or' ) logicalAndExpression } ;
```

**Atributos:** ↑ tipo = bool, lugar, codigo

**Interpretación semántica.** Disyunción con evaluación en cortocircuito: si el operando izquierdo es
verdadero, el derecho no se evalúa y el resultado es `true`. `or` y `||` son
equivalentes. El resultado es 0 o 1.

**Verificaciones:**

* Los operandos son de tipos válidos para condiciones (`bool`, `int`, `char`, puntero).

**Traducción a DUOS:**

```text
    SET t, 1
    <código de a>
    JNEI a.lugar, 0, L_fin  ; a verdadero: no evalúa b
    <código de b>
    JNEI b.lugar, 0, L_fin
    SET t, 0
L_fin:
```

![Acción semántica de logicalOrExpression](semantica/uml/act_logicalOrExpression.svg)

*Figura: Acción semántica de logicalOrExpression. Fuente: [`act_logicalOrExpression.mmd`](semantica/uml/act_logicalOrExpression.mmd).*

#### 7.7.5 `logicalAndExpression`

```ebnf
logicalAndExpression ::= bitwiseOrExpression
                         { ( '&&' | 'and' ) bitwiseOrExpression } ;
```

**Atributos:** ↑ tipo = bool, lugar, codigo

**Interpretación semántica.** Conjunción en cortocircuito: si el operando izquierdo es falso, el derecho
no se evalúa y el resultado es `false`. `and` y `&&` son equivalentes.

**Verificaciones:**

* Los operandos son de tipos válidos para condiciones.

**Traducción a DUOS:**

```text
    SET t, 0
    <código de a>
    JEQI a.lugar, 0, L_fin  ; a falso: no evalúa b
    <código de b>
    JEQI b.lugar, 0, L_fin
    SET t, 1
L_fin:
```

![Acción semántica de logicalAndExpression](semantica/uml/act_logicalAndExpression.svg)

*Figura: Acción semántica de logicalAndExpression. Fuente: [`act_logicalAndExpression.mmd`](semantica/uml/act_logicalAndExpression.mmd).*

#### 7.7.6 `bitwiseOrExpression`

```ebnf
bitwiseOrExpression ::= bitwiseXorExpression
                        { '|' bitwiseXorExpression } ;
```

**Atributos:** ↑ tipo = int, lugar, codigo

**Interpretación semántica.** Operación `|` bit a bit sobre los 64 bits de los operandos, con la
instrucción nativa `OR`. Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`.

**Verificaciones:**

* Los operandos son `int`, `char` o `bool`; con `float` es error (no se opera sobre la representación IEEE).

**Traducción a DUOS:**

```text
    LOAD a.lugar
    LOAD b.lugar
    OR
    STORE t
```

![Acción semántica de bitwiseOrExpression](semantica/uml/act_bitwiseOrExpression.svg)

*Figura: Acción semántica de bitwiseOrExpression. Fuente: [`act_bitwiseOrExpression.mmd`](semantica/uml/act_bitwiseOrExpression.mmd).*

#### 7.7.7 `bitwiseXorExpression`

```ebnf
bitwiseXorExpression ::= bitwiseAndExpression
                         { '^' bitwiseAndExpression } ;
```

**Atributos:** ↑ tipo = int, lugar, codigo

**Interpretación semántica.** Operación `^` bit a bit sobre los 64 bits de los operandos, con la
instrucción nativa `XOR`. Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`.

**Verificaciones:**

* Los operandos son `int`, `char` o `bool`; con `float` es error (no se opera sobre la representación IEEE).

**Traducción a DUOS:**

```text
    LOAD a.lugar
    LOAD b.lugar
    XOR
    STORE t
```

![Acción semántica de bitwiseXorExpression](semantica/uml/act_bitwiseXorExpression.svg)

*Figura: Acción semántica de bitwiseXorExpression. Fuente: [`act_bitwiseXorExpression.mmd`](semantica/uml/act_bitwiseXorExpression.mmd).*

#### 7.7.8 `bitwiseAndExpression`

```ebnf
bitwiseAndExpression ::= equalityExpression
                         { '&' equalityExpression } ;
```

**Atributos:** ↑ tipo = int, lugar, codigo

**Interpretación semántica.** Operación `&` bit a bit sobre los 64 bits de los operandos, con la
instrucción nativa `AND`. Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`.

**Verificaciones:**

* Los operandos son `int`, `char` o `bool`; con `float` es error (no se opera sobre la representación IEEE).

**Traducción a DUOS:**

```text
    LOAD a.lugar
    LOAD b.lugar
    AND
    STORE t
```

![Acción semántica de bitwiseAndExpression](semantica/uml/act_bitwiseAndExpression.svg)

*Figura: Acción semántica de bitwiseAndExpression. Fuente: [`act_bitwiseAndExpression.mmd`](semantica/uml/act_bitwiseAndExpression.mmd).*

#### 7.7.9 `equalityExpression`

```ebnf
equalityExpression ::= relationalExpression
                       { ( '==' | '!=' ) relationalExpression } ;
```

**Atributos:** ↑ tipo = bool, lugar, codigo

**Interpretación semántica.** `==` y `!=` comparan dos valores y producen `true` o `false`. Entre
números se aplica la promoción `int → float`. Entre `float` se compara con el
FPU (`FCMPV`), así que `NaN == NaN` es falso y `0.0 == -0.0` es verdadero,
como dice IEEE 754. Los `string` se comparan por contenido (`RT_CMPS`); los
punteros, por dirección (también con `null`); `bool` y `char`, por valor.

**Verificaciones:**

* Los dos operandos son del mismo tipo después de la promoción numérica, o uno es puntero y el otro `null`.
* No se comparan `struct` ni arreglos completos.

**Traducción a DUOS:**

```text
    ; enteros                ; float
    LOAD a.lugar             FCMPV t, a, b
    LOAD b.lugar             ; t = 0 si son iguales
    SUB                      ; (F_IGUAL)
    JZ L_igual
    ...
```

![Acción semántica de equalityExpression](semantica/uml/act_equalityExpression.svg)

*Figura: Acción semántica de equalityExpression. Fuente: [`act_equalityExpression.mmd`](semantica/uml/act_equalityExpression.mmd).*

#### 7.7.10 `relationalExpression`

```ebnf
relationalExpression ::= shiftExpression
                         { ( '<' | '>' | '<=' | '>=' ) shiftExpression } ;
```

**Atributos:** ↑ tipo = bool, lugar, codigo

**Interpretación semántica.** `<`, `>`, `<=` y `>=` comparan números con signo. Con enteros se usa
`SUB` y el salto nativo con signo (`JLTN` y `JGTN`, que miran las banderas
`N`, `V` y `Z`). Con `float` se usa `FCMPV`, que devuelve 0 (igual), 1
(menor), 2 (mayor) o 3 (no ordenados). Si algún operando es `NaN`, todas las
comparaciones son falsas.

**Verificaciones:**

* Los operandos son numéricos (`int`, `char`, `float`) o ambos `char`.

**Traducción a DUOS:**

```text
    ; a < b (int)            ; a < b (float)
    SET t, 1                 FCMPV t, a, b
    LOAD a.lugar             JEQI t, F_MENOR, L_v
    LOAD b.lugar             SET t, 0
    SUB          ; a - b     JMP L_fin
    JLTN L_fin               L_v: SET t, 1
    SET t, 0                 L_fin:
L_fin:
```

![Acción semántica de relationalExpression](semantica/uml/act_relationalExpression.svg)

*Figura: Acción semántica de relationalExpression. Fuente: [`act_relationalExpression.mmd`](semantica/uml/act_relationalExpression.mmd).*

#### 7.7.11 `shiftExpression`

```ebnf
shiftExpression    ::= additiveExpression
                       { ( '<<' | '>>' ) additiveExpression } ;
```

**Atributos:** ↑ tipo = int, lugar, codigo

**Interpretación semántica.** `a << k` y `a >> k` desplazan los bits de `a` `k` posiciones, con `SHL` y
`SHR` (desplazamiento lógico sobre 64 bits). `SHL` y `SHR` toman el valor de
`NOS` y la cantidad de `TOS`.

**Verificaciones:**

* Los dos operandos son enteros.
* Si `k` es constante, 0 ≤ k < 64 (si no, aviso).

**Traducción a DUOS:**

```text
    LOAD a.lugar             ; NOS <- a
    LOAD k.lugar             ; TOS <- k
    SHL                      ; o SHR
    STORE t
```

![Acción semántica de shiftExpression](semantica/uml/act_shiftExpression.svg)

*Figura: Acción semántica de shiftExpression. Fuente: [`act_shiftExpression.mmd`](semantica/uml/act_shiftExpression.mmd).*

#### 7.7.12 `additiveExpression`

```ebnf
additiveExpression ::= multiplicativeExpression
                       { ( '+' | '-' ) multiplicativeExpression } ;
```

**Atributos:** ↑ tipo, lugar, codigo

**Interpretación semántica.** Suma y resta. Si los dos operandos son enteros, el resultado es `int`
(aritmética módulo 2^64 con `ADD`/`SUB`). Si alguno es `float`, el otro se
convierte con `I2F` y la operación la hace el FPU IEEE 754 (`FADDV`,
`FSUBV`), con redondeo al par más cercano. `puntero ± entero` avanza
`entero` celdas (8 bytes cada una). Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`.

**Verificaciones:**

* Los operandos son numéricos, o puntero ± entero.
* No se suman `string` ni `bool`.

**Traducción a DUOS:**

```text
    ; int                    ; float
    LOAD a.lugar             FADDV t, a, b
    LOAD b.lugar             ; con int: I2FV ta, a primero
    ADD          ; o SUB
    STORE t
```

![Acción semántica de additiveExpression](semantica/uml/act_additiveExpression.svg)

*Figura: Acción semántica de additiveExpression. Fuente: [`act_additiveExpression.mmd`](semantica/uml/act_additiveExpression.mmd).*

#### 7.7.13 `multiplicativeExpression`

```ebnf
multiplicativeExpression ::= unaryExpression
                             { ( '*' | '/' | '%' ) unaryExpression } ;
```

**Atributos:** ↑ tipo, lugar, codigo

**Interpretación semántica.** `*`, `/` y `%`. Con enteros, `*` usa `MUL`, y `/` y `%` usan la división
con signo y truncamiento hacia cero de `mate.lib` (`IDIVSV`, `IMODSV`): `-7 /
2 = -3` y `-7 % 2 = -1`. Una división entre cero detiene el programa con un
mensaje de error en tiempo de ejecución. Si alguno es `float`, se usan
`FMULV` y `FDIVV` del FPU: dividir entre `0.0` da `±inf` o `NaN`, como dice
IEEE 754, sin detener la máquina. Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`.

**Verificaciones:**

* Los operandos son numéricos.
* `%` solo con enteros.
* Una división entera entre la constante 0 es error en compilación.

**Traducción a DUOS:**

```text
    ; int a * b              ; int a / b         ; float a / b
    LOAD a.lugar             RT_DIVCERO b        FDIVV t, a, b
    LOAD b.lugar             IDIVSV t, a, b
    MUL
    STORE t
```

![Acción semántica de multiplicativeExpression](semantica/uml/act_multiplicativeExpression.svg)

*Figura: Acción semántica de multiplicativeExpression. Fuente: [`act_multiplicativeExpression.mmd`](semantica/uml/act_multiplicativeExpression.mmd).*

#### 7.7.14 `unaryExpression`

```ebnf
unaryExpression    ::= ( '+' | '-' | '!' | 'not' | '~' | '&' | '*'
                         | 'free' )
                       unaryExpression
                     | powerExpression ;
```

**Atributos:** ↑ tipo, lugar, codigo, es_lvalue

**Interpretación semántica.** Operadores prefijos (se asocian a la derecha):

* `-e`: opuesto. Con `int` se calcula `0 - e`; con `float` se invierte el bit
  de signo (`FNEGV`), así que `-0.0` existe y `-NaN` sigue siendo NaN.
* `+e`: no cambia el valor (solo verifica que sea numérico).
* `!e` / `not e`: negación lógica; el resultado es 1 si `e` es 0, y 0 si no.
* `~e`: complemento de los 64 bits (`NOT`).
* `&e`: dirección del *lvalue* `e`; el tipo es `T*`.
* `*e`: el valor apuntado por `e`; es un *lvalue* indirecto.
* `free e`: devuelve al montículo el bloque que se reservó con `new`.

**Verificaciones:**

* `-` y `+`: numérico. `~`: entero. `!`: tipo de condición.
* `&`: el operando es un *lvalue*. `*`: el operando es un puntero distinto de `void*`.
* `free`: el operando es un puntero y el resultado es `void` (solo se usa como sentencia).

**Traducción a DUOS:**

```text
    ; -x (int)        ; -x (float)    ; *p             ; free p
    PUSH 0            FNEGV t, x      ; lugar indirecto RT_FREE p
    LOAD x.lugar                      ; (dir = p)
    SUB
    STORE t
```

![Acción semántica de unaryExpression](semantica/uml/act_unaryExpression.svg)

*Figura: Acción semántica de unaryExpression. Fuente: [`act_unaryExpression.mmd`](semantica/uml/act_unaryExpression.mmd).*

#### 7.7.15 `powerExpression`

```ebnf
powerExpression    ::= postfixExpression [ '**' unaryExpression ] ;
```

**Atributos:** ↑ tipo, lugar, codigo

**Interpretación semántica.** `a ** b` es la potencia. Se asocia a la derecha y liga más que el menos
unario (`-2**2 = -4`). La operación depende de los tipos:

| `a` | `b` | Rutina (`mate.lib`) | Resultado |
|:--|:--|:--|:--|
| `int` | `int` ≥ 0 | `IPOTV` (cuadrados sucesivos) | `int` |
| `float` | `int` | `FPOTIV` (exponente negativo: `1/x^\|n\|`) | `float` |
| numérico | `0.5` constante | `FSQRTV` (Herón) | `float` |
| numérico | `float` | `FPOTV` (`e^(b·ln a)`, requiere `a > 0`) | `float` |

`(dx*dx + dy*dy) ** 0.5` se traduce como raíz cuadrada.

**Verificaciones:**

* Operandos numéricos.
* `int ** int` con exponente constante negativo es error (el resultado no es entero).

**Traducción a DUOS:**

```text
    ; float ** 0.5
    FSQRTV t, a
    ; int ** int
    IPOTV t, a, b
```

![Acción semántica de powerExpression](semantica/uml/act_powerExpression.svg)

*Figura: Acción semántica de powerExpression. Fuente: [`act_powerExpression.mmd`](semantica/uml/act_powerExpression.mmd).*

#### 7.7.16 `postfixExpression`

```ebnf
postfixExpression  ::= primaryExpression { postfixOperator } ;
```

**Atributos:** ↑ tipo, lugar, codigo, es_lvalue

**Interpretación semántica.** Aplica los operadores posfijos de izquierda a derecha sobre una
expresión primaria: `p->siguiente->valor` aplica `->` dos veces. Cada
operador recibe el resultado anterior como atributo heredado.

![Acción semántica de postfixExpression](semantica/uml/act_postfixExpression.svg)

*Figura: Acción semántica de postfixExpression. Fuente: [`act_postfixExpression.mmd`](semantica/uml/act_postfixExpression.mmd).*

#### 7.7.17 `postfixOperator`

```ebnf
postfixOperator    ::= '[' expression ']'
                     | '.' identifier
                     | '->' identifier
                     | '(' [ argumentList ] ')' ;
```

**Atributos:** ↓ base; ↑ tipo, lugar, codigo, es_lvalue

**Interpretación semántica.** * `b[i]`: elemento `i` de un arreglo. Se verifica en ejecución que `0 ≤ i <
  longitud`; si no, la máquina imprime un error y se detiene, como en
  `estructuras.lib`. En una matriz, `m[i][j]` es el elemento de la fila `i` y
  columna `j` (dirección = base + 16 + (i·columnas + j)·8). `m[i]` sola no es un
  valor. En un `string`, `s[i]` es un `char`. En un puntero, `p[i]` es `*(p +
  i)` sin verificación.
* `b.c`: el campo `c` del `struct` `b`, a su desplazamiento.
* `b->c`: el campo `c` del `struct` apuntado por `b`; equivale a `(*b).c`.
* `b(args)`: llamada a la rutina `b` con la convención de la sección 3.4. Los
  argumentos se evalúan de izquierda a derecha; los que se omiten toman su
  valor por defecto. El resultado de una `func` queda en un temporal y el de un
  `proc` es `void`.

**Verificaciones:**

* `[]`: la base es un arreglo, una matriz, un `string` o un puntero, y el índice es entero.
* `.`: la base es un `struct` con ese campo. `->`: la base es un puntero a `struct` con ese campo.
* Llamada: la base es una rutina (no `interrupt`); número de argumentos entre obligatorios y total; cada argumento es asignable a su parámetro; el resultado de un `proc` no se usa como valor.

**Traducción a DUOS:**

```text
    ; v[i]                    ; f(a, b)
    RT_INDICE t, v, i         <evaluar a, b en temporales>
    ; t = &v[i], verificado   RT_GUARDAR f_marco, TAM_f   ; solo si f es recursiva
    ; lugar indirecto (t)     MOV f_p1, a ; MOV f_p2, b
                              CALLN f
                              RT_RESTAURAR f_marco, TAM_f ; solo si f es recursiva
                              MOV t, _rt_ret
```

![Acción semántica de postfixOperator](semantica/uml/act_postfixOperator.svg)

*Figura: Acción semántica de postfixOperator. Fuente: [`act_postfixOperator.mmd`](semantica/uml/act_postfixOperator.mmd).*

#### 7.7.18 `primaryExpression`

```ebnf
primaryExpression  ::= literal
                     | qualifiedName
                     | constructorExpression
                     | '(' expression ')'
                     | 'new' typeSpec
                       [ '[' expression ']' ]
                       [ '(' [ argumentList ] ')' ]
                     | 'sizeof' '(' sizeofOperand ')'
                     | 'input' '(' [ expression ] ')' ;
```

**Atributos:** ↑ tipo, lugar, codigo, es_lvalue

**Interpretación semántica.** Los operandos básicos:

* un literal: su valor constante;
* un nombre: la variable (*lvalue* directo), la constante o la rutina a la
  que se refiere;
* un constructor `T(args)`;
* `( e )`: el valor de `e` (solo agrupa);
* `new T`: reserva en el montículo un bloque del tamaño de `T` y devuelve un
  `T*`. Con `new T[n]` se reserva un arreglo dinámico de `n` elementos (con
  encabezado) y con `new T(args)` se inicializa el bloque como un constructor;
* `sizeof(x)`: el tamaño en bytes de un tipo o del tipo de una expresión. Se
  calcula en compilación y la expresión no se evalúa;
* `input([p])`: lee el valor de 64 bits del puerto de E/S `p` (0 por defecto)
  con `IN_PORT`. El tipo es `int`.

**Verificaciones:**

* Un nombre debe ser una variable, constante o rutina; un tipo solo es válido en `sizeof` o en un constructor.
* `new T[n]`: `n` es entero. `new` de un `struct` incompleto es error.
* `input(p)`: `p` es entero.

**Traducción a DUOS:**

```text
    ; new T                  ; input(p)
    RT_NUEVO t, TAM_T        LOAD p.lugar
    ; t = dirección          IN_PORT
                             STORE t
```

![Acción semántica de primaryExpression](semantica/uml/act_primaryExpression.svg)

*Figura: Acción semántica de primaryExpression. Fuente: [`act_primaryExpression.mmd`](semantica/uml/act_primaryExpression.mmd).*

#### 7.7.19 `constructorExpression`

```ebnf
constructorExpression ::= definedType '(' [ argumentList ] ')' ;
```

**Atributos:** ↑ tipo = T, lugar (temporal de tamaño T), codigo

**Interpretación semántica.** `T(a1, ..., an)` crea un valor temporal del `struct T` y asigna los
argumentos a los campos en el orden en que se declararon. Los campos que no
reciben argumento quedan en cero. Por ejemplo, `Punto(1.0, 2.0)` crea el punto
con `x = 1.0` e `y = 2.0`.

**Verificaciones:**

* `T` es un `struct` completo.
* Hay a lo sumo tantos argumentos como campos.
* Cada argumento es asignable al tipo de su campo.

**Traducción a DUOS:**

```text
    ; Punto(1.0, 2.0)
    MOV t+0, c_1_0
    MOV t+8, c_2_0
```

![Acción semántica de constructorExpression](semantica/uml/act_constructorExpression.svg)

*Figura: Acción semántica de constructorExpression. Fuente: [`act_constructorExpression.mmd`](semantica/uml/act_constructorExpression.mmd).*

#### 7.7.20 `sizeofOperand`

```ebnf
sizeofOperand      ::= expression | typeRef ;
```

**Atributos:** ↑ tipo medido

**Interpretación semántica.** El operando de `sizeof`: un tipo (`sizeof(Punto2D)`, `sizeof(Nodo*)`) o una
expresión, de la que solo se usa el tipo (no se genera código para ella).

![Acción semántica de sizeofOperand](semantica/uml/act_sizeofOperand.svg)

*Figura: Acción semántica de sizeofOperand. Fuente: [`act_sizeofOperand.mmd`](semantica/uml/act_sizeofOperand.mmd).*

#### 7.7.21 `argumentList`

```ebnf
argumentList       ::= expression { ',' expression } ;
```

**Atributos:** ↑ lista de (tipo, lugar), codigo

**Interpretación semántica.** Evalúa los argumentos de izquierda a derecha y deja cada valor en su
propio temporal antes de la llamada. Así, un argumento que llama a otra
rutina no pisa los anteriores.

![Acción semántica de argumentList](semantica/uml/act_argumentList.svg)

*Figura: Acción semántica de argumentList. Fuente: [`act_argumentList.mmd`](semantica/uml/act_argumentList.mmd).*

### 7.8 Literales

#### 7.8.1 `literal`

```ebnf
literal            ::= intLiteral
                     | floatLiteral
                     | charLiteral
                     | stringLiteral
                     | booleanLiteral
                     | 'null' ;
```

**Atributos:** ↑ tipo, valor constante

**Interpretación semántica.** Un literal es un valor constante. No genera código: el lugar es la
constante misma o, para `float` y `string`, una etiqueta del área de datos.
`null` es la dirección 0 y se puede asignar a cualquier puntero.

![Acción semántica de literal](semantica/uml/act_literal.svg)

*Figura: Acción semántica de literal. Fuente: [`act_literal.mmd`](semantica/uml/act_literal.mmd).*

#### 7.8.2 `intLiteral`

```ebnf
intLiteral         ::= DEC_INT | HEX_INT | BIN_INT ;
```

**Atributos:** ↑ tipo = int, valor

**Interpretación semántica.** Convierte el lexema decimal (`42`), hexadecimal (`0x2A`) o binario
(`0b101010`) a su valor entero. Se usa como inmediato (`PUSH v` o `SET d, v`).

**Verificaciones:**

* El valor cabe en 64 bits (< 2^64). Si es ≥ 2^63, se avisa porque como `int` con signo es negativo.

**Traducción a DUOS:**

```text
    SET t, 42      ; o directamente como operando inmediato
```

![Acción semántica de intLiteral](semantica/uml/act_intLiteral.svg)

*Figura: Acción semántica de intLiteral. Fuente: [`act_intLiteral.mmd`](semantica/uml/act_intLiteral.mmd).*

#### 7.8.3 `floatLiteral`

```ebnf
floatLiteral       ::= FLOAT ;
```

**Atributos:** ↑ tipo = float, lugar = etiqueta .DOUBLE

**Interpretación semántica.** Convierte el lexema (`3.14`, `.5`, `1.`, `2.5e-10`) al `double` IEEE 754
más cercano (redondeo al par más cercano). El compilador lo guarda una sola
vez en el área de datos con `.DOUBLE` y reusa la etiqueta si el mismo valor
aparece otra vez. La conversión la hace el compilador, no la máquina, y da el
mismo resultado que `float()` de Python.

**Verificaciones:**

* Si el valor desborda (`1e400`), es `inf` y se avisa. Si se redondea a 0 sin ser 0 (`1e-400`), se avisa.

**Traducción a DUOS:**

```text
c_3_14: .DOUBLE 3.14       ; en el área de datos
```

![Acción semántica de floatLiteral](semantica/uml/act_floatLiteral.svg)

*Figura: Acción semántica de floatLiteral. Fuente: [`act_floatLiteral.mmd`](semantica/uml/act_floatLiteral.mmd).*

#### 7.8.4 `charLiteral`

```ebnf
charLiteral        ::= CHAR ;
```

**Atributos:** ↑ tipo = char, valor

**Interpretación semántica.** Calcula el código del carácter, con escapes `\n`, `\t`, `\0`, `\\`,
`\'` y `\xHH`. Es un entero entre 0 y 255.

**Verificaciones:**

* El literal tiene exactamente un carácter (o un escape).

**Traducción a DUOS:**

```text
    SET t, 65      ; 'A'
```

![Acción semántica de charLiteral](semantica/uml/act_charLiteral.svg)

*Figura: Acción semántica de charLiteral. Fuente: [`act_charLiteral.mmd`](semantica/uml/act_charLiteral.mmd).*

#### 7.8.5 `stringLiteral`

```ebnf
stringLiteral      ::= STRING ;
```

**Atributos:** ↑ tipo = string, lugar = etiqueta

**Interpretación semántica.** Guarda la cadena una sola vez en el área de datos, con el formato `[largo |
c0 | c1 | ...]`: una palabra por carácter. Con ese formato, `s[i]` y el
recorrido `for c in s` usan el mismo acceso indirecto que los arreglos. El
valor del literal es la dirección de la cadena.

**Traducción a DUOS:**

```text
s_1:  .WORD 4, 104, 111, 108, 97      ; "hola"
```

![Acción semántica de stringLiteral](semantica/uml/act_stringLiteral.svg)

*Figura: Acción semántica de stringLiteral. Fuente: [`act_stringLiteral.mmd`](semantica/uml/act_stringLiteral.mmd).*

#### 7.8.6 `booleanLiteral`

```ebnf
booleanLiteral     ::= 'true' | 'false' ;
```

**Atributos:** ↑ tipo = bool, valor

**Interpretación semántica.** `true` vale 1 y `false` vale 0.

![Acción semántica de booleanLiteral](semantica/uml/act_booleanLiteral.svg)

*Figura: Acción semántica de booleanLiteral. Fuente: [`act_booleanLiteral.mmd`](semantica/uml/act_booleanLiteral.mmd).*

## 8. Ejemplo completo: algoritmo de Euclides

Este ejemplo muestra cómo las acciones de la sección 7 se combinan en un
programa. El fuente:

```text
func mcd(int a, int b) : int {
    while b != 0 do
        int t = b;
        b = a % b;
        a = t;
    done
    return a;
}

proc main() {
    println("mcd(1071, 462) =", mcd(1071, 462));
}
```

**Análisis semántico.** Esto es lo que hace cada acción:

1. `program`, pasada 1: registra `mcd : (int, int) → int` y `main : () → void`.
   El punto de entrada es `main`.
2. `functionDefinition` (`mcd`): abre el ámbito `mcd` y declara los parámetros
   `a` y `b` en las celdas `mcd_a` y `mcd_b` del marco.
3. `whileStatement`: `b != 0` es `equalityExpression` entre `int` y `int`, así
   que da `bool` y es una condición válida.
4. `declaration` (`int t = b;`): `t` es una variable local nueva (`mcd_t`) del
   ámbito del cuerpo del ciclo. `b` es asignable a `int`.
5. `multiplicativeExpression` (`a % b`): enteros, el divisor no es constante,
   así que se emite `RT_DIVCERO` y `IMODSV`.
6. `statement` (`return a;`): `mcd` es `func int` y `a` es `int`, válido.
   Todos los caminos terminan en `return`.
7. `postfixOperator`, llamada `mcd(1071, 462)`: dos argumentos `int` para dos
   parámetros `int`. `mcd` no es recursiva, así que no se guarda el marco.
8. `printStatement`: un `string` (`RT_PRINTS`) y un `int` (`ISPRINTV`),
   separados por un espacio y con salto de línea al final.

**Traducción esperada** (esquema; el inciso e la produce):

```text
#include <macros>
#include <fpu>
#include <mate>
#include <duoxc_rt>
inicio:
    MATE_INSTALL
    RT_INICIAR
    CALLN main
    HALT

mcd:
L1:                             ; while b != 0
    SET mcd_t1, 1
    LOAD mcd_b
    PUSH 0
    SUB
    JNZ L3
    SET mcd_t1, 0
L3: JEQI mcd_t1, 0, L2
    MOV mcd_t, mcd_b            ; int t = b
    RT_DIVCERO mcd_b
    IMODSV mcd_t2, mcd_a, mcd_b ; b = a % b
    MOV mcd_b, mcd_t2
    MOV mcd_a, mcd_t            ; a = t
    JMP L1
L2: MOV _rt_ret, mcd_a          ; return a
    JMP mcd_fin
mcd_fin:
    RET

main:
    RT_PRINTS s_1
    PUTC 32
    SET mcd_a, 1071             ; argumentos
    SET mcd_b, 462
    CALLN mcd
    MOV main_t1, _rt_ret
    ISPRINTV main_t1
    NL
main_fin:
    RET

.VAR mcd_a, mcd_b, mcd_t, mcd_t1, mcd_t2     ; marco de mcd
.VAR main_t1                                 ; marco de main
s_1: .WORD 16, 109, 99, 100, 40, 49, 48, 55, 49, 44, 32, 52, 54, 50, 41, 32, 61
```

Salida esperada en la consola de DUOS: `mcd(1071, 462) = 21`.
