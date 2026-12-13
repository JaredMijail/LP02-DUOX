# Interpretación semántica del lenguaje DUOXC

**Taller #02, inciso d.** Para cada producción de la gramática
([`gramatica_duoxc.md`](gramatica_duoxc.md), inciso a) este documento
describe en lenguaje natural lo que hace el lenguaje al reconocer el patrón y
presenta el diseño detallado de su acción semántica en UML. Antes de las
producciones están el modelo de clases del compilador (sección 2), el modelo
de ejecución en la máquina DUOS (sección 3), la aritmética de punto flotante
IEEE 754 (sección 4) y las reglas de tipos (sección 5). Las acciones de las
producciones usan estos elementos.

> **Nota de la tercera entrega:** el compilador YACC usa ahora
> `malloc(bytes)` y `free(puntero)` como funciones predefinidas (estilo C).
> Las secciones de `new`/`free` de este documento describen la versión
> del Taller #02 y se conservan como referencia histórica. El diseño y la
> implementación vigentes están en [`docs/memoria/`](../../docs/memoria/README.md).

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
comprueba que cubra las @@NPROD@@ producciones de la gramática, ni una más ni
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

@@IMG:secuencia@@

## 2. Modelo de clases del análisis semántico

@@IMG:clases@@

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
| `string` | dirección de `[largo | c0 | c1 | ...]` | 8 |
| `T*` | dirección (`null` = 0) | 8 |
| `struct T` | campos contiguos en orden de declaración | suma de los campos |
| `array T v[n]` | `[capacidad | longitud | e0 ... e(n-1)]` | 16 + 8n |
| `matrix T m[f][c]` | `[filas | columnas | a00 a01 ...]` por filas | 16 + 8fc |

Los encabezados de arreglos y matrices tienen el formato de
`estructuras.lib` (Tarea 29), así que sus macros (`VEC_IMPRIMIR`,
`MAT_IMPRIMIR`, ...) sirven sobre los datos del compilador.

### 3.2 Uso de la memoria

| Zona | Contenido |
|:--|:--|
| `0x0000 - 0x0FFF` | vectores e interrupciones del mini-SO (sin cambios) |
| desde `0x1000` | código del programa, luego las bibliotecas enlazadas y el área de datos: variables globales, marcos de las rutinas, constantes `.DOUBLE` y cadenas |
| después de los datos | **pila de marcos** (`_rt_pila`), crece hacia arriba |
| hasta `0xEFFF` | **montículo** de `malloc` y `free`, crece hacia abajo; se verifica que no choque con la pila de marcos |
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

@@IMG:llamada@@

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
| `RT_PRINTS s` | imprime una cadena `[largo | c0 ...]` |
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
| `& | ^ ~ << >>` | enteros | `int` |
| `< > <= >=` | numéricos | `bool` |
| `== !=` | iguales tras la promoción, `string` o puntero y `null` | `bool` |
| `&& || !` (`and or not`) | de condición | `bool` |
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
