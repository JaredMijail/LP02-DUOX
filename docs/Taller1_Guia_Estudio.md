<div class="cover">
<div class="cover-kicker">UNIVERSIDAD NACIONAL DE COLOMBIA · COMPILADORES Y LENGUAJES DE PROGRAMACIÓN</div>
<h1 class="cover-title">Sistema de Procesamiento<br>del Lenguaje DUOX / DUOS</h1>
<h2 class="cover-sub">Taller 1 — Guía completa de estudio</h2>
<p class="cover-desc">Preprocesador · Ensamblador · Enlazador-cargador · Analizador léxico</p>
<div class="cover-rule"></div>
<p class="cover-meta"><strong>Grupo F — LP02-DUOX</strong><br>
Arquitectura destino: máquina de pila DUOX/DUOS de 64 bits<br>
Herramientas: FLEX + C99 + Python 3<br>
Documento de estudio: teoría, implementación, problemas y banco de preguntas</p>
<p class="cover-date">Noviembre de 2026</p>
</div>

<div class="pagebreak"></div>

# Cómo usar esta guía

Esta guía está pensada para **estudiar y sustentar** el Taller 1, no solamente para
leerlo. Se puede abordar en tres pasadas:

1. **Pasada conceptual (Parte I).** Entender qué es un SPL, cómo se relacionan el
   preprocesador, el analizador léxico, el ensamblador y el enlazador-cargador, y
   qué teoría hay detrás de cada uno.
2. **Pasada de implementación (Parte II).** Seguir el código real del repositorio:
   qué archivo hace qué, con qué estructuras de datos, con qué algoritmo y con qué
   resultados de prueba.
3. **Pasada crítica (Parte III).** Aprender a detectar las limitaciones y los
   errores del proyecto. En una evaluación no basta con describir lo que funciona:
   hay que saber justificar decisiones, reconocer supuestos y proponer mejoras.

> **Idea central para recordar:** un compilador no es un programa monolítico, sino
> una cadena de traductores. Cada módulo reduce la distancia entre el lenguaje
> fuente y la máquina. El preprocesador trabaja con **texto**, el analizador léxico
> con **tokens**, el ensamblador con **mnemónicos y símbolos**, el enlazador con
> **símbolos y direcciones**, y el cargador con **bytes y memoria**.

## Convenciones

- Los fragmentos de código con `archivo:línea` remiten al repositorio real.
- Las salidas de consola se muestran en bloques de texto.
- Los recuadros **«Para examen»** resumen lo que suele preguntarse.
- Los recuadros **«Cuidado»** señalan errores o matices que es fácil confundir.
- Las cifras (760 tokens, 274 líneas, 48 instrucciones) corresponden a la versión
  del repositorio sobre la que se elaboró esta guía.

### Ruta rápida de repaso (60 minutos)

| Minutos | Qué estudiar | Por qué |
|---|---|---|
| 0–10 | Capítulos 1 y 2 | Panorama del SPL y teoría léxica. |
| 10–18 | Capítulo 3 | Preprocesador: macros, includes, condicionales. |
| 18–28 | Capítulos 4 y 5 | Ensamblador, enlazador y cargador. |
| 28–36 | Capítulo 6 | DUOX: registros, ISA, FPU, memoria. |
| 36–45 | Capítulos 9 y 10 | Implementación del preprocesador y del lexer. |
| 45–52 | Capítulos 11 y 12 | Ensamblador y cargador reales. |
| 52–60 | Capítulo 15 y 17 | Problemas y banco de preguntas. |

> **Advertencia de alcance.** Esta guía describe el repositorio tal como está,
> incluidas sus deudas técnicas. No se debe afirmar en la sustentación que el
> ensamblador o el enlazador usan FLEX si el código actual no lo hace; es mejor
> reconocer la brecha y explicar cómo se cerraría (Parte III).

<div class="pagebreak"></div>

[TOC]

<div class="pagebreak"></div>

# Parte I — Fundamentos teóricos

## 1. Panorama: qué es un SPL y por qué se divide en fases

### 1.1. Definición de SPL

Un **Sistema de Procesamiento del Lenguaje (SPL)** es el conjunto de programas que
permiten tomar un programa escrito en un lenguaje de alto nivel y ejecutarlo en una
máquina concreta. En el caso de este curso, la máquina destino es **DUOX/DUOS**, una
computadora académica de arquitectura de pila, palabras de 64 bits, 64 KB de RAM,
dos núcleos, E/S, red loopback y una FPU IEEE 754 emulada por interrupciones.

El SPL del Taller 1 está formado por cuatro módulos:

| Módulo | Entrada | Salida | Herramienta | Inciso |
|---|---|---|---|---|
| Preprocesador | fuente `.spl`/`.asm` con directivas | texto sin directivas y con macros expandidas | FLEX + C99 | a |
| Ensamblador | ensamblador con mnemónicos | código máquina `.hex`, listado `.lst`, símbolos `.sym` | Python | b |
| Enlazador-cargador | código máquina y símbolos | programa montado en RAM | Python | c |
| Analizador léxico | fuente DUOXC `.dx` | flujo de tokens | FLEX + C99 | d |

El **compilador DUOXC** completo se construirá en dos fases. En el Taller 1 se hace
el **análisis léxico** (inciso d); en el Taller 2 se harán el análisis sintáctico, el
árbol de sintaxis abstracta y la generación de código.

### 1.2. La cadena de traducción

La cadena completa que se quiere construir es:

```
fuente DUOXC (.dx)
      │
      ▼
[1] PREPROCESADOR ──────────────► texto limpio
      │
      ▼
[2] ANALIZADOR LÉXICO ──────────► tokens (ID, lexema, línea)
      │
      ▼
[3] ANALIZADOR SINTÁCTICO ──────► AST (Taller 2)
      │
      ▼
[4] SEMÁNTICO + GENERADOR ──────► ensamblador DUOX (.asm) (Taller 2)
      │
      ▼
[5] ENSAMBLADOR ────────────────► código máquina (.hex)
      │
      ▼
[6] ENLAZADOR-CARGADOR ─────────► RAM inicializada en 0x1000
      │
      ▼
[7] CPU DUOX/DUOS ──────────────► ejecución y salida
```

Cada flecha es una **representación intermedia**. La calidad de un compilador se
mide, en gran parte, por la claridad de esas representaciones: si el preprocesador
entrega texto limpio, el lexer puede ser simple; si el lexer entrega tokens con
atributos, el parser puede ser declarativo; si el ensamblador entrega símbolos y
relocalizaciones, el enlazador puede combinar módulos.

### 1.3. Compilador, intérprete, ensamblador, enlazador y cargador

Estos términos suelen confundirse. La diferencia está en **qué reciben y qué
producen**, no en el lenguaje en que estén escritos.

| Concepto | Qué hace | Ejemplo en el proyecto |
|---|---|---|
| **Compilador** | Traduce de un lenguaje de alto nivel a otro de más bajo nivel; normalmente genera código, no lo ejecuta. | El compilador DUOXC (solo su fase léxica en Taller 1). |
| **Intérprete** | Ejecuta directamente una representación del programa, sin generar un binario independiente. | El emulador DUOS ejecuta instrucciones, pero no es un intérprete del lenguaje DUOXC. |
| **Ensamblador** | Traduce mnemónicos y símbolos a código máquina; resuelve etiquetas y directivas. | `ensamblador.py`. |
| **Enlazador** | Combina varios módulos objeto, resuelve símbolos externos y aplica relocalizaciones. | En este proyecto **no hay un enlazador completo**; hay concatenación por `.INCLUDE` y carga absoluta. |
| **Cargador** | Copia el binario a memoria, inicializa registros y transfiere el control. | `cargador.py` y `EmuladorDUOS.cargar_programa()`. |
| **Emulador** | Simula el hardware instrucción por instrucción. | `emuladorDuos.py` + `instrucciones.py`. |

> **Para examen:** «compilar» no es «ejecutar». El compilador produce una
> representación; el emulador la ejecuta. El ensamblador es un traductor cuyo
> lenguaje fuente es el ensamblador y cuyo lenguaje objeto es el código máquina.
> El enlazador no traduce instrucciones: combina módulos y resuelve direcciones.

### 1.4. Análisis y síntesis

Todo compilador se divide conceptualmente en dos grandes mitades:

- **Front-end (análisis):** léxico, sintáctico, semántico. Comprueba que el programa
  es válido y construye representaciones (tokens, AST, tabla de símbolos).
- **Back-end (síntesis):** generación de código intermedio, optimización y
  generación de código final. Depende de la máquina destino.

El preprocesador es un **pre-front-end** textual. El ensamblador y el enlazador son
**herramientas de la cadena de código objeto**, no fases del front-end del lenguaje.
El analizador léxico es la primera fase del front-end y la única que se implementa
completamente en el Taller 1.

### 1.5. Por qué separar en módulos

Separar tiene ventajas concretas que conviene saber argumentar:

1. **Modularidad:** cada módulo tiene una interfaz clara (texto, tokens, bytes).
2. **Reutilización:** el ensamblador sirve para cualquier programa DUOX, no solo
   para los que genere el compilador.
3. **Diagnóstico:** un error léxico se reporta con línea y lexema; un error de
   enlace se reporta con símbolo y módulo. Mezclar responsabilidades produce
   mensajes confusos.
4. **Pruebas:** se puede probar el preprocesador sin compilador, el ensamblador sin
   preprocesador y el emulador sin ensamblador.
5. **Portabilidad:** cambiar la máquina destino afecta al generador de código y al
   ensamblador, no al analizador léxico del lenguaje fuente.

### 1.6. Qué exige exactamente el Taller 1

El enunciado pide:

- **a.** Preprocesador en FLEX, capaz de gestionar al menos macros de incluir y
  definir.
- **b.** Ensamblador en FLEX.
- **c.** Enlazador-cargador en FLEX.
- **d.** Módulo de análisis léxico del compilador en FLEX, con:
  - **d.i.** vocabulario completo,
  - **d.ii.** categorías gramaticales,
  - **d.iii.** patrones con expresiones regulares.
- **e.** Todos los módulos con FLEX + C/C++ (o Java/JFLEX o Python/lex.py como
  alternativas).

En la implementación real del repositorio, el preprocesador y el lexer cumplen
FLEX + C. El ensamblador actual es Python artesanal; existen dos esbozos PLY
(`LexerAssembler.py` y `LinkerLoader.py`) que no están integrados y presentan
errores. Este punto se analiza críticamente en la Parte III: es una **brecha de
cumplimiento** que conviene reconocer antes de la sustentación.

### 1.7. La máquina destino en una página

| Característica | Valor |
|---|---|
| Tipo | Máquina de pila (stack machine), von Neumann |
| Palabra | 64 bits (8 bytes), big-endian |
| RAM | 64 KB (0x0000–0xFFFF) |
| Base del programa | 0x1000 |
| Pila núcleo 0 | desde 0xFFFF hacia abajo |
| Pila núcleo 1 | desde 0xF800 |
| Registros | PC, SP, BP, TOS, NOS, PSW |
| Banderas | C, Z, N, V, I, LOCK, CORE_ID |
| ISA | 48 instrucciones nativas |
| Formatos | tipo 0: 1 byte; tipo 1: 9 bytes; tipo 2: 17 bytes |
| FPU | IEEE 754 doble precisión, por vectores de interrupción |
| Concurrencia | 2 núcleos con turno rotativo |
| E/S | puertos de 64 bits, consola, NIC loopback |

Estos datos no son decorativos: explican por qué el ensamblador usa operandos de 8
bytes, por qué `CALL` suma 9 al PC, por qué la pila crece hacia abajo y por qué el
lexer incluye 48 tokens `@asm_*`.

<div class="pagebreak"></div>

## 2. Teoría del análisis léxico

### 2.1. Papel del analizador léxico

El **analizador léxico** (scanner, tokenizer) es la primera fase del compilador.
Recibe un flujo de caracteres y produce un flujo de **tokens**. Su interfaz típica
con el parser es una función:

```c
int yylex(void);          // devuelve el código del siguiente token
```

Cada token debe transportar, como mínimo:

- **tipo** (un entero o enumeración que lo identifica),
- **lexema** (la cadena exacta del fuente),
- **atributos** (valor numérico, posición, tipo de literal, etc.).

En FLEX, el lexema está en `yytext`, su longitud en `yyleng`, la línea en
`yylineno` y el valor semántico se comunica al parser mediante `yylval` (si se usa
Bison). En el lexer del Taller 1 se imprime el token, pero **no se llena `yylval`**:
es una decisión válida para una entrega de análisis léxico, pero insuficiente para
el Taller 2.

### 2.2. Token, lexema, patrón y atributo

Estas cuatro nociones se preguntan mucho:

| Noción | Definición | Ejemplo |
|---|---|---|
| **Token** | Unidad léxica abstracta, categoría gramatical. | `KW_WHILE`, `LIT_ENTERO_DEC`, `OP_SUMA`. |
| **Lexema** | Cadena concreta del fuente que corresponde a un token. | `while`, `42`, `+`. |
| **Patrón** | Descripción formal (expresión regular) de los lexemas de un token. | `while` o `[0-9]+`. |
| **Atributo** | Información adicional asociada al lexema. | valor `42`, línea `17`, tipo `float`. |

Un mismo lexema puede corresponder a tokens distintos según el contexto; por
ejemplo, `*` puede ser multiplicación o desreferenciación. El lexer, en general, no
resuelve esa ambigüedad: emite un token y deja que el parser decida. Este es el
fondo del problema del operador `&` en DUOXC (sección 15.1).

### 2.3. Lenguajes regulares y expresiones regulares

Un **alfabeto** es un conjunto finito de símbolos, por ejemplo
`Σ = {a, b, 0, 1}`. Una **cadena** es una secuencia finita de símbolos. Un
**lenguaje** es un conjunto de cadenas. Una **expresión regular** describe un
lenguaje regular mediante:

| Operación | Notación | Significado |
|---|---|---|
| Unión | `r | s` | una cadena de `r` o de `s` |
| Concatenación | `rs` | una cadena de `r` seguida de una de `s` |
| Clausura de Kleene | `r*` | cero o más repeticiones de `r` |
| Clausura positiva | `r+` | una o más repeticiones |
| Opcional | `r?` | cero o una repetición |
| Agrupación | `(r)` | prioridad |
| Clase | `[abc]`, `[a-z]`, `[^0-9]` | uno de los símbolos, o su complemento |

Las **definiciones regulares** permiten nombrar subexpresiones:

```flex
DIGIT      [0-9]
HEX_DIGIT  [0-9A-Fa-f]
ID         [A-Za-z_][A-Za-z0-9_]*
```

Los lenguajes regulares son exactamente los que reconocen un **autómata finito**.
No pueden contar ni recordar anidamiento arbitrario; por eso un lexer no puede
validar paréntesis balanceados ni bloques `if ... fi` anidados. Eso es tarea del
parser, que usa una pila (autómata de pila) y una gramática libre de contexto.

### 2.4. De la expresión regular al autómata

El camino teórico es:

1. **Expresión regular → AFN (Thompson).** Se construye un autómata finito no
   determinista con transiciones épsilon.
2. **AFN → AFD (construcción de subconjuntos).** Cada estado del AFD representa un
   conjunto de estados del AFN.
3. **Minimización del AFD.** Se fusionan estados equivalentes.
4. **Tabla de transiciones + acciones.** Cada estado final se asocia a la regla
   FLEX que lo produjo.

FLEX hace este trabajo en tiempo de compilación. El programador solo escribe
patrones y acciones; el archivo `lex.yy.c` contiene el autómata y la función
`yylex()`. La complejidad del reconocimiento es **O(n)** en el número de caracteres
para un AFD típico, aunque la construcción puede ser exponencial en el peor caso.

### 2.5. Maximal munch y prioridad de reglas

Dos reglas gobiernan qué patrón gana cuando varios podrían coincidir:

1. **Maximal munch (coincidencia más larga):** FLEX elige el lexema más largo que
   pueda reconocer. Por eso `==` gana sobre `=` y `while` gana sobre `w`.
2. **Prioridad por orden:** si dos reglas reconocen exactamente la misma longitud,
   gana la que aparece primero en el archivo `.l`.

Ejemplos con el lexer de DUOXC:

| Entrada | Resultado | Razón |
|---|---|---|
| `if` | `KW_IF` | Coincide la palabra clave; la regla de ID también, pero la palabra clave está antes y ambas miden 2. |
| `ifx` | `IDENTIFICADOR` | Maximal munch: `ifx` mide 3 y `if` mide 2. |
| `==` | `OP_IGUAL` | Mide 2; `=` mide 1. |
| `=` | `OP_ASIGNACION` | Solo coincide `=`. |
| `**` | `OP_POTENCIA` | Mide 2; `*` mide 1. |
| `->` | `OP_FLECHA` | Mide 2; `-` mide 1. |
| `::` | `DELIM_AMBITO` | Mide 2; `:` mide 1. |
| `<<` | `OP_DESP_IZQ` | Mide 2; `<` mide 1. |

> **Cuidado:** la prioridad por orden **no** significa «la primera regla que
> coincide». FLEX primero maximiza la longitud y solo después desempata por orden.
> Esta es la fuente de muchos errores al escribir lexers.

### 2.6. Palabras reservadas frente a identificadores

Hay dos estrategias clásicas:

- **Palabras clave como patrones explícitos.** Es la que usa `duoxc.l`: cada
  keyword tiene su propia regla y su propio `#define`. Es simple y rápida, pero
  obliga a mantener dos listas (las reglas y la tabla de nombres).
- **Palabras clave en la tabla de símbolos.** El lexer reconoce todo como
  identificador y consulta una tabla; si está, devuelve el token de palabra clave.
  Es más compacto y facilita añadir palabras, pero introduce una búsqueda en cada
  identificador.

La primera estrategia es correcta gracias al maximal munch: `ifx` no se confunde
con `if`. La segunda es más elegante para lenguajes grandes. En la implementación
actual se eligió la primera por claridad didáctica.

### 2.7. Literales y ambigüedad léxica

Los literales numéricos son una fuente inagotable de casos borde:

| Cadena | Lexer actual | Comentario |
|---|---|---|
| `42` | `LIT_ENTERO_DEC` | Correcto. |
| `0x1000` | `LIT_ENTERO_HEX` | Correcto. |
| `0b1010` | `LIT_ENTERO_BIN` | Correcto. |
| `3.14` | `LIT_FLOTANTE` | Correcto. |
| `.5` | `LIT_FLOTANTE` | Correcto por la segunda alternativa de `FLOAT_NUM`. |
| `1.` | `LIT_FLOTANTE` | Correcto por `DIGIT+\.DIGIT*`. |
| `2.5e-10` | `LIT_FLOTANTE` | Correcto. |
| `1e10` | `LIT_FLOTANTE` | Correcto por la tercera alternativa. |
| `0123` | `LIT_ENTERO_DEC(0)` + `LIT_ENTERO_DEC(123)` | **Dos tokens**, no un error. El patrón `INT_DEC` no acepta ceros a la izquierda. |
| `123abc` | `LIT_ENTERO_DEC(123)` + `IDENTIFICADOR(abc)` | Léxicamente válido; el parser lo rechazará. |
| `1..2` | `LIT_FLOTANTE(1.)` + `LIT_FLOTANTE(.2)` | Maximal munch produce dos flotantes. |
| `0x` | `LIT_ENTERO_DEC(0)` + `IDENTIFICADOR(x)` | El patrón hexadecimal exige al menos un dígito. |

Estos casos no siempre son «errores del lexer»: el lexer solo divide; el parser
decide si la secuencia tiene sentido. Pero un buen lexer debería reportar con
precisión los casos que el lenguaje prohíbe, en lugar de generar tokens sorpresa.

### 2.8. Comentarios y cadenas: por qué se necesitan estados

Una expresión regular puede describir un comentario de una línea:

```flex
"//"[^\n]*    { /* ignorar */ }
```

Pero un comentario de bloque `/* ... */` puede contener saltos de línea y asteriscos.
Se puede escribir con una expresión regular, pero suele ser más claro y robusto usar
una **condición de inicio** (start condition):

```flex
%x COMMENT_ML

"/*"                 { BEGIN(COMMENT_ML); }
<COMMENT_ML>[^*\n]+  { /* consumir */ }
<COMMENT_ML>"*"+[^*/]* { /* consumir */ }
<COMMENT_ML>\n       { /* contar línea */ }
<COMMENT_ML>"*"+"/"  { BEGIN(INITIAL); }
<COMMENT_ML><<EOF>>  { reportar_error(); }
```

La condición `%x` es **exclusiva**: mientras está activa, solo se aplican las reglas
prefijadas con `<COMMENT_ML>`. Esto evita que, dentro de un comentario, se
reconozcan palabras clave o macros. Es exactamente el mecanismo que usa el lexer de
DUOXC y también el que necesita un preprocesador para no expandir macros dentro de
comentarios.

### 2.9. Cadenas, escapes y el problema de la comilla

Una cadena con escapes no es tan simple como `"[^"]*"`. Hay que aceptar `\"` sin
terminar la cadena:

```flex
ESC_SEQ  \\([ntrfvab0\\'"]|x{HEX_DIGIT}{1,2})
STR_LIT  \"({ESC_SEQ}|[^"\\\n])*\"
```

Esta definición exige que la cadena cierre en la misma línea (no admite saltos sin
escape). Si el fuente termina antes de cerrar, el lexer debe reportar un error y
recuperarse. En el lexer actual, la regla de cadena sin cerrar exige un `\n` final;
si el archivo termina justo después de la comilla de apertura, el error se produce
por la regla comodín y puede generar varios diagnósticos en cascada.

### 2.10. Errores léxicos y recuperación

Un **error léxico** ocurre cuando ninguna regla puede reconocer el texto en la
posición actual. Estrategias de recuperación:

1. **Modo pánico:** descartar caracteres hasta un delimitador seguro (`;`, `}`, fin
   de línea).
2. **Borrado:** eliminar el carácter ofensivo y continuar.
3. **Inserción:** imaginar un carácter que permita continuar (por ejemplo, cerrar
   una comilla).
4. **Corrección local:** reemplazar por el token más cercano.

El lexer de DUOXC usa, en la práctica, **borrado de un carácter** mediante la regla
comodín `.` que reporta `TOKEN_ERROR` y continúa. Es simple, pero puede producir
cascadas: un solo `'` no cerrado genera un error por la comilla y luego interpreta
el contenido como identificadores. Una recuperación mejor sería consumir hasta el
cierre o hasta el fin de línea y emitir un solo diagnóstico.

### 2.11. La tabla de símbolos y el análisis léxico

El lexer no necesariamente construye la tabla de símbolos completa, pero sí suele
**consultarla** para palabras clave y, en algunos lenguajes, para distinguir tipos
definidos por el usuario. En C, `typedef` crea una ambigüedad léxica clásica: el
lexer no sabe si un identificador es un tipo hasta que el parser procesa la
declaración. La solución habitual es que el parser informe al lexer o que se use
una gramática con retroceso.

En DUOXC no hay `typedef`; los TDA se declaran con `struct`. Por eso el lexer puede
ser independiente del parser. Esa es una decisión de diseño que simplifica mucho la
implementación y conviene mencionarla.

### 2.12. Qué no puede hacer un lexer

- **Balancear paréntesis o llaves.** Requiere contar, y los autómatas finitos no
  cuentan sin límite.
- **Validar que `if ... fi` esté anidado correctamente.** Requiere pila.
- **Resolver el tipo de una expresión.** Requiere semántica.
- **Distinguir `&` bit a bit de `&` dirección** sin contexto sintáctico.
- **Expandir macros.** Eso es texto, no tokens; se hace antes o con una fase aparte.

> **Para examen:** el lexer reconoce **lenguajes regulares**; el parser reconoce
> **lenguajes libres de contexto**. La frontera no es arbitraria: es la diferencia
> entre autómata finito y autómata de pila.

<div class="pagebreak"></div>

## 3. Teoría del preprocesador

### 3.1. Dónde encaja y qué problema resuelve

El preprocesador es un **traductor textual** que se ejecuta antes del análisis
léxico. No entiende la gramática del lenguaje; solo reconoce directivas y nombres de
macros. Su salida es otro texto, que debe ser equivalente al original pero sin
directivas y con las macros expandidas.

En C, el preprocesador es una fase normativa del lenguaje. En un SPL académico se
incluye porque:

- evita repetir constantes y expresiones;
- permite reutilizar fragmentos (`#include`);
- permite activar o desactivar código según la configuración (`#ifdef`);
- acerca el lenguaje ensamblador a un lenguaje más cómodo.

La desventaja es que introduce un lenguaje **no tipado, no estructurado y textual**,
con reglas propias que pueden sorprender. Muchos lenguajes modernos lo evitan
(JavaScript no tiene preprocesador; Rust usa macros higiénicas; C++ sufre sus
consecuencias).

### 3.2. Directivas y fases de traducción

Una **directiva** es una línea que empieza por `#` (con blancos opcionales delante)
y que el preprocesador interpreta en lugar de copiarla. Las directivas del proyecto
son:

| Directiva | Efecto |
|---|---|
| `#include "archivo"` / `#include <archivo>` | Inserta el contenido del archivo. |
| `.INCLUDE "archivo"` | Variante usada por el ensamblador DUOX. |
| `#define NOMBRE cuerpo` | Define una macro de objeto. |
| `#define NOMBRE(a, b) cuerpo` | Define una macro con parámetros. |
| `#undef NOMBRE` | Elimina la macro. |
| `#ifdef NOMBRE` / `#ifndef NOMBRE` | Abre un bloque condicional. |
| `#else` | Alternativa del bloque. |
| `#endif` | Cierra el bloque. |
| `#error mensaje` | Emite un error definido por el usuario. |

Las directivas se reconocen **al inicio de línea**, no en cualquier posición. Esto
evita que una cadena o un comentario que contenga `#define` se interprete como
directiva. En C, el `#` debe ser el primer carácter no blanco de la línea; el
proyecto respeta esa idea.

### 3.3. Macros de objeto y macros con parámetros

Una **macro de objeto** sustituye un nombre por un texto:

```c
#define ANCHO 4
#define AREA(a, b) ((a) * (b))
```

- `ANCHO` es una macro de objeto: cada aparición de `ANCHO` se reemplaza por `4`.
- `AREA` es una macro con parámetros: cada llamada `AREA(x, y)` se reemplaza por
  `((x) * (y))`, sustituyendo los parámetros formales por los argumentos.

La diferencia es sintáctica: en C, el `(` debe seguir **inmediatamente** al nombre
para que sea una macro con parámetros. `#define F (x)` define una macro de objeto
cuyo cuerpo es `(x)`, no una macro con un parámetro. El proyecto respeta esa regla:
la regla FLEX exige `{NOMBRE}{PARAMS}?` sin espacio entre nombre y `(`.

### 3.4. El algoritmo de expansión

El algoritmo conceptual (simplificado) es:

1. Leer un identificador.
2. Si no es macro, emitirlo.
3. Si es macro de objeto, sustituir su cuerpo y **reescanear** el resultado.
4. Si es macro con parámetros y sigue un `(`, leer los argumentos, separarlos,
   sustituir los parámetros formales y reescanear el cuerpo.
5. Mientras se expande una macro, marcarla como «activa» para no recursar
   infinitamente.

El **reescaneo** es lo que permite expansiones en cadena:

```c
#define A B
#define B C
#define C 9
A          // se expande a B, luego a C, luego a 9
```

La **supresión de recursión** evita:

```c
#define A A
A          // queda A, no entra en bucle
```

En C, una macro que se está expandiendo se «pinta de azul» y no se vuelve a
expandir. El proyecto implementa esa idea con un arreglo `activas` de nombres.

### 3.5. Prescan de argumentos y el problema de la evaluación

En C, los argumentos se expanden **antes** de sustituirlos en el cuerpo (salvo en
`#` y `##`). El proyecto, en cambio, inserta los argumentos **sin pre-expandir** y
reescanea el cuerpo completo. La documentación lo llama «sustitución perezosa».

Ejemplo clásico:

```c
#define CUADRADO(x) x * x
CUADRADO(1 + 2)
```

- Expansión textual ingenua: `1 + 2 * 1 + 2` = `1 + 2 + 2` = `5` (incorrecto).
- Expansión correcta: `((1 + 2) * (1 + 2))` = `9`.

La solución no es solo el prescan: hay que **parentizar** los parámetros en el
cuerpo. El proyecto usa `((a) * (b))` en el caso de prueba, lo que demuestra que el
autor conocía el problema. Pero una macro de usuario como `#SUMA(x) x + 1` sigue
siendo vulnerable.

> **Para examen:** nunca escribas una macro con parámetros sin paréntesis alrededor
> de los parámetros y del cuerpo. Es la regla de oro de la programación con macros.

### 3.6. Condicionales e inclusión

La compilación condicional se implementa con una **pila de bloques**. Cada bloque
guarda:

- si el bloque padre estaba activo,
- el valor de su propia condición,
- si ya se vio un `#else`,
- la línea de apertura.

La expresión `ACTIVO` es verdadera solo si no hay condicionales o si el bloque de
cima tiene padre activo y rama activa. Esto permite anidar:

```c
#ifdef A
  #ifdef B
    ...
  #else
    ...
  #endif
#else
  ...
#endif
```

Los **include guards** son el idioma estándar para evitar doble inclusión:

```c
#ifndef MI_ARCHIVO_H
#define MI_ARCHIVO_H
...
#endif
```

El proyecto los soporta y tiene un caso de prueba (`include_guardas.asm`).

### 3.7. Búsqueda de archivos incluidos

La semántica de `#include` tiene dos formas:

- `#include "archivo"`: primero el directorio del archivo que incluye, luego los
  directorios de búsqueda (`-I`), luego el directorio de trabajo.
- `#include <archivo>`: solo los directorios de búsqueda (`-I`).

El proyecto implementa ese orden y mantiene un **directorio por frame**, de modo que
un include anidado se resuelve respecto de quien lo incluye, no respecto del
directorio de ejecución. Es un detalle importante y bien resuelto.

### 3.8. Riesgos y limitaciones de los preprocesadores

| Riesgo | Descripción | Ejemplo |
|---|---|---|
| **Doble evaluación** | Un argumento usado dos veces se evalúa dos veces. | `#define MAX(a,b) ((a)>(b)?(a):(b))` con `MAX(i++, j++)`. |
| **Precedencia** | Sin paréntesis, la expansión cambia el árbol. | `#define NEG(x) -x` con `NEG(a+b)`. |
| **Captura de nombres** | Una macro puede capturar una variable del contexto. | `#define swap(a,b) { int t=a; a=b; b=t; }` con `t` ya definida. |
| **Tokens pegados** | La sustitución textual puede unir tokens. | `#define X 1` y `Xfoo` no se expande, pero `##` sí pega. |
| **Falta de higiene** | La macro no respeta el ámbito del usuario. | Macros con nombres temporales fijos. |
| **Depuración** | El compilador reporta líneas del texto expandido, no del fuente. | Se necesita `#line`. |
| **Recursión** | Sin control, una macro se expande infinitamente. | `#define A A`. |

### 3.9. Estrategias de implementación

Hay dos grandes familias:

1. **Preprocesador orientado a líneas.** Lee línea por línea y decide si es
   directiva o texto. Es simple, pero no maneja bien continuaciones, comentarios
   multilínea ni macros en medio de una línea.
2. **Preprocesador basado en lexer.** Usa FLEX para reconocer directivas y
   tokens; mantiene una pila de buffers para includes y expansiones. Es más
   robusto y es el que usa el proyecto.

La pila de buffers evita la recursión de funciones en C: en lugar de llamar
recursivamente a un procesador, se cambia el buffer de entrada de FLEX y se vuelve
al anterior al llegar a `EOF`. Es una técnica elegante que también usan los
preprocesadores reales.

<div class="pagebreak"></div>

## 4. Teoría del ensamblador

### 4.1. Qué es ensamblar

Un **ensamblador** traduce un programa escrito con **mnemónicos** (representaciones
legibles de instrucciones) y **directivas** a código máquina. No es un compilador
completo: generalmente hay una correspondencia cercana entre una instrucción
ensambladora y una instrucción máquina, aunque las macros y las pseudo-instrucciones
pueden expandir una línea a varias.

El ensamblador debe:

- reconocer mnemónicos y operandos;
- evaluar expresiones simbólicas;
- mantener un **contador de localización** (location counter);
- construir una **tabla de símbolos** (etiquetas y constantes);
- resolver referencias hacia adelante;
- emitir bytes en el formato de la máquina;
- producir un listado y, si aplica, información de relocalización.

### 4.2. Formato de instrucción

En DUOX hay tres formatos:

| Formato | Longitud | Estructura | Ejemplos |
|---|---|---|---|
| Tipo 0 | 1 byte | `[opcode]` | `ADD`, `HALT`, `RET` |
| Tipo 1 | 9 bytes | `[opcode][operando 64 bits]` | `PUSH 7`, `JMP dir`, `CALL dir` |
| Tipo 2 | 17 bytes | `[opcode][origen 64 bits][destino 64 bits]` | `MEM_COPY src, dst` |

Los operandos son **big-endian**: el byte más significativo va primero. Esto importa
para el ensamblador y para el emulador, que leen `ram[dir] << 56 | ... | ram[dir+7]`.

### 4.3. Las dos pasadas

La razón de ser del ensamblador de dos pasadas es la **referencia hacia adelante**:

```asm
    JMP fin
    ...
fin:
    HALT
```

Cuando el ensamblador ve `JMP fin`, todavía no sabe la dirección de `fin`. Si
emitiera el código en una sola pasada, tendría que retroceder y parchear. El
algoritmo de dos pasadas evita eso:

**Pasada 1 (layout):**

- recorre las líneas;
- asigna una dirección a cada etiqueta;
- calcula el tamaño de cada instrucción y directiva;
- construye la tabla de símbolos;
- no emite bytes (o emite ceros provisionales).

**Pasada 2 (emisión):**

- recorre de nuevo;
- evalúa los operandos con la tabla completa;
- emite los bytes definitivos;
- reporta símbolos no definidos o fuera de rango.

En DUOX todas las instrucciones tienen tamaño fijo (1, 9 o 17 bytes), lo que
simplifica la pasada 1: no hay que resolver «saltos cortos vs largos» ni relajación
de instrucciones. Un ensamblador para x86 sí necesita múltiples pasadas o
backpatching porque el tamaño de un salto puede cambiar.

### 4.4. Contador de localización y ejemplo

Supongamos `BASE = 0x1000`:

```asm
        PUSH 7        ; 0x1000, 9 bytes
        PUSH 5        ; 0x1009, 9 bytes
        ADD           ; 0x1012, 1 byte
        STORE r       ; 0x1013, 9 bytes
        HALT          ; 0x101C, 1 byte
        .VAR r        ; 0x101D, 8 bytes
```

La tabla de símbolos queda `r = 0x101D`. La instrucción `STORE r` se emite como
`15 00 00 00 00 00 00 10 1D`. El listado muestra la dirección, los bytes y el fuente.

### 4.5. Expresiones y valores relocalizables

Un ensamblador real distingue:

- **Valor absoluto:** conocido en tiempo de ensamblado (`42`, `0x1000`).
- **Valor relocalizable:** depende de la dirección final del módulo (`etiqueta`,
  `etiqueta + 4`).

Una expresión como `fin - inicio` es absoluta (diferencia de dos relocalizables del
mismo módulo). `fin` sola es relocalizable. El ensamblador debe saber qué puede
resolver y qué debe dejar al enlazador.

En el proyecto, **todo es absoluto**: el ensamblador conoce `BASE = 0x1000` y emite
direcciones finales. Eso simplifica el diseño, pero impide enlazar módulos o cargar
en otra base (sección 15.3).

### 4.6. Directivas típicas

| Directiva | Uso |
|---|---|
| `.WORD` | Emitir palabras de 64 bits. |
| `.DOUBLE` | Emitir el patrón IEEE 754 de un real. |
| `.VAR` | Reservar palabras en cero. |
| `.EQU` | Definir una constante simbólica. |
| `.INCLUDE` | Incluir otro archivo fuente. |
| `.MACRO` / `.ENDM` | Definir una macro de ensamblador. |
| `.ORG` | Cambiar el contador de localización (no implementado). |
| `.ALIGN` | Alinear el contador (no implementado). |

### 4.7. Macros de ensamblador frente a macros del preprocesador

Son dos mecanismos distintos y es fácil confundirlos:

- **Macro del preprocesador:** sustitución textual antes de lexar. No conoce
  instrucciones ni operandos.
- **Macro del ensamblador:** se define con `.MACRO`, tiene parámetros formales y se
  expande a líneas de ensamblador; puede usar etiquetas locales (`%%etiqueta`).

En el proyecto coexisten ambos: `preprocesador/pp` expande `#define`, y
`ensamblador.py` expande `.MACRO`. Además, el ensamblador también procesa
`.INCLUDE`, lo que duplica responsabilidades con el preprocesador. Es una decisión
práctica (permite usar el ensamblador sin preprocesador), pero hay que saber
explicarla.

### 4.8. Errores típicos del ensamblador

- **Símbolo no definido:** una etiqueta nunca declarada.
- **Etiqueta duplicada:** dos definiciones con el mismo nombre.
- **Operando inválido:** `ADD 5` (ADD no lleva operando) o `PUSH` sin operando.
- **Fuera de rango:** una dirección mayor que 0xFFFF o un inmediato que no cabe en
  64 bits.
- **Expresión inválida:** paréntesis desbalanceados, operador no soportado.
- **Desbordamiento de memoria:** el programa invade la pila o los vectores.

<div class="pagebreak"></div>

## 5. Teoría del enlazador y del cargador

### 5.1. Por qué existen el enlazador y el cargador

En un proyecto real, un programa se compila en **varios módulos** (archivos `.c` o
`.asm`) que se ensamblan por separado. Cada módulo produce un **archivo objeto** con:

- código (`.text`),
- datos inicializados (`.data`),
- datos no inicializados (`.bss`),
- tabla de símbolos (definidos y no definidos),
- tabla de relocalizaciones,
- información de depuración.

El **enlazador** combina esos objetos, resuelve los símbolos y aplica las
relocalizaciones. El **cargador** lleva el resultado a memoria y arranca.

### 5.2. Resolución de símbolos y relocalización

Un símbolo puede ser:

- **definido** en el módulo (`inicio:`),
- **no definido** y referenciado (`CALL printf`),
- **local** (solo visible en el módulo),
- **global** (exportado).

La relocalización ajusta una referencia cuando el módulo se coloca en una dirección
distinta de la supuesta. Para una referencia absoluta:

```
valor_final = dirección_del_símbolo + addend
```

Para una referencia PC-relativa:

```
desplazamiento = dirección_del_símbolo + addend - dirección_de_la_referencia
```

El enlazador debe conocer el **tipo** de relocalización (absoluta de 64 bits,
PC-relativa, etc.) y el **addend** (el ajuste que puso el ensamblador).

### 5.3. Tipos de cargadores

| Tipo | Descripción | Cuándo se usa |
|---|---|---|
| **Absoluto** | El programa se carga siempre en la misma dirección; no hay relocalización. | Sistemas embebidos simples, este proyecto. |
| **Relocalizable** | El cargador ajusta las direcciones al cargar. | Sistemas con múltiples programas. |
| **Dinámico** | El enlazador resuelve símbolos en tiempo de ejecución (PLT/GOT, DLL). | Sistemas operativos modernos. |
| **Con overlays** | Se cargan partes del programa según demanda. | Sistemas con poca memoria. |

### 5.4. El caso de DUOX: carga absoluta

En el repositorio, el ensamblador produce un binario con direcciones absolutas a
partir de `0x1000`. El cargador hace:

```python
bytes_prog = bytes.fromhex("".join(hex_str.split()))
self.ram[base:base + len(bytes_prog)] = bytes_prog
self.PC = base
```

No hay tabla de relocalizaciones, no hay símbolos externos y no hay múltiples
módulos. Por eso **no se puede afirmar que exista un enlazador completo**. Lo que
hay es:

- un **ensamblador absoluto** que resuelve etiquetas,
- un **cargador absoluto** que copia bytes en `0x1000`,
- una **inclusión textual** (`.INCLUDE`) que imita la composición de módulos, pero
  no es enlace.

> **Para examen:** la diferencia clave es que `.INCLUDE` ocurre **antes** de
> ensamblar y no resuelve símbolos entre módulos; el enlazador ocurre **después** de
> ensamblar y sí resuelve símbolos y relocalizaciones.

### 5.5. Mapa de memoria y pila

El mapa de DUOS es:

| Zona | Rango | Uso |
|---|---|---|
| Vectores | 0x0000–0x0078 | teclado, print, FPU y librería |
| ISR | 0x0100 | retorno de teclado |
| Syscall | 0x0200 | impresión |
| Programa | 0x1000–0xEFFF | código y datos |
| Pilas | 0xF000–0xFFFF | núcleo 0 desde 0xFFFF; núcleo 1 desde 0xF800 |

La pila crece hacia direcciones menores. `SP` apunta al tope; `_push` resta 8 y
escribe; `_pop` lee y suma 8. `BP` es la base del marco y se usa con `LOAD_OFF` y
`STORE_OFF`. En el Taller 2, el generador de código usará ese mecanismo para
variables locales y parámetros.

### 5.6. Enlace estático, dinámico y bibliotecas

- **Estático:** el código de la biblioteca se copia dentro del ejecutable. El
  binario es grande, pero no depende de archivos externos.
- **Dinámico:** el ejecutable contiene referencias y el sistema resuelve al cargar.
  Ahorra espacio y permite actualizar bibliotecas, pero introduce dependencias.
- **Bibliotecas:** archivos `.a` (estáticas) o `.so`/`.dll` (dinámicas) con varios
  objetos y un índice de símbolos.

DUOX no tiene sistema operativo completo ni enlace dinámico; el "SO" es un mini
conjunto de rutinas en memoria. Por eso el modelo es estático y absoluto.

<div class="pagebreak"></div>

## 6. La máquina DUOX/DUOS

### 6.1. Arquitectura de pila

Una **máquina de pila** no usa registros generales para los operandos; usa una pila
de trabajo. En DUOX hay dos registros aceleradores:

- **TOS** (Top of Stack): el valor superior.
- **NOS** (Next on Stack): el segundo valor.

Las operaciones consumen implícitamente TOS y NOS y dejan el resultado en TOS. Por
ejemplo:

```asm
PUSH 7      ; NOS <- TOS; TOS <- 7
PUSH 5      ; NOS <- 7;   TOS <- 5
ADD         ; TOS <- 7 + 5 = 12
```

Esta arquitectura simplifica la generación de código para expresiones: basta emitir
el código en orden **postfijo** (RPN). Para `(a + b) * c`:

```
LOAD a
LOAD b
ADD
LOAD c
MUL
```

No hay que asignar registros ni construir un árbol de registros. La desventaja es
que hay más instrucciones y menos oportunidades de optimización local.

### 6.2. Registros y banderas

| Registro | Función |
|---|---|
| `PC` | Dirección de la siguiente instrucción. |
| `SP` | Tope de la pila de memoria. |
| `BP` | Base del marco de pila. |
| `TOS` | Tope de la pila de trabajo. |
| `NOS` | Segundo elemento de la pila de trabajo. |
| `PSW` | Banderas y estado. |

Las banderas se empaquetan en `PSW`:

- bit 0: `C` (acarreo/préstamo),
- bit 1: `Z` (cero),
- bit 2: `N` (negativo),
- bit 3: `V` (desbordamiento con signo),
- bit 4: `LOCK` (bus bloqueado),
- bits 8–15: `CORE_ID`,
- `I`: interrupciones habilitadas.

`Z` y `N` se actualizan en toda operación aritmética o lógica; `C` y `V` solo en
`ADD` y `SUB`. Los saltos condicionales usan esas banderas:

- `JZ`: salta si `Z = 1`.
- `JNZ`: salta si `Z = 0`.
- `JGT`: salta si `Z = 0` y `N = V` (mayor con signo).
- `JLT`: salta si `N != V` (menor con signo).

### 6.3. Las 48 instrucciones

| Categoría | Instrucciones |
|---|---|
| Aritmética y lógica | `NOP`, `ADD`, `SUB`, `MUL`, `DIV`, `MOD`, `AND`, `OR`, `XOR`, `NOT`, `SHL`, `SHR` |
| Pila y memoria | `PUSH`, `POP`, `DUP`, `SWAP`, `LOAD`, `STORE`, `LOAD_OFF`, `STORE_OFF`, `LOAD_IMM` |
| Control de flujo | `JMP`, `JZ`, `JNZ`, `JGT`, `JLT`, `CALL`, `RET`, `HALT` |
| Concurrencia | `GET_CORE`, `LOCK`, `UNLOCK`, `CORE_START`, `CORE_YIELD` |
| E/S y red | `IN_PORT`, `OUT_PORT`, `NET_SEND`, `NET_RECV`, `NET_STAT`, `OUT` |
| Sistema | `CACHE_FLUSH`, `MEM_COPY`, `SET_FLAGS`, `GET_FLAGS`, `INT`, `IRET`, `EI`, `DI` |

### 6.4. La inconsistencia de orden de operandos

Hay un detalle que suele pasar desapercibido y que es excelente para una pregunta
de examen:

- `ADD`: `TOS <- TOS + NOS` (conmutativo; no importa).
- `MUL`: `TOS <- TOS * NOS` (conmutativo).
- `SUB`: `TOS <- NOS - TOS` (el **primero** menos el **segundo**).
- `DIV`: `TOS <- TOS // NOS` (el **segundo** entre el **primero**).
- `MOD`: `TOS <- TOS % NOS` (el **segundo** módulo el **primero**).

Es decir, `SUB` usa `NOS - TOS`, pero `DIV` y `MOD` usan `TOS // NOS`. Para que
`DIVM d, a, b` calcule `a // b`, la macro carga `b` primero y `a` después, de modo
que `TOS = a` y `NOS = b`. Es correcto, pero **no es intuitivo**. Un diseño más
consistente usaría `NOS op TOS` para todas las operaciones no conmutativas, o
documentaría la convención con un diagrama de pila.

> **Para examen:** si te preguntan «¿cuál es el resultado de `PUSH 2; PUSH 84; DIV`?»,
> la respuesta es `42`, porque `TOS = 84` y `NOS = 2`, y `DIV` calcula `TOS // NOS`.
> Si preguntan `PUSH 20; PUSH 7; SUB`, es `13`, porque `SUB` calcula `NOS - TOS`.

### 6.5. Llamadas, pila y marcos

`CALL dir`:

1. lee la dirección destino,
2. apila `PC + 9` (la instrucción siguiente) en la pila de memoria,
3. salta a `dir`.

`RET` desapila la dirección y salta. `LOAD_OFF` y `STORE_OFF` usan `BP + offset`
para acceder a variables locales y parámetros. El generador de código del Taller 2
usará este esquema para construir marcos:

```
[BP+16] argumento 2
[BP+8]  argumento 1
[BP+0]  dirección de retorno
[BP-8]  variable local 1
...
```

### 6.6. FPU IEEE 754 por interrupciones

DUOX no tiene instrucciones nativas de punto flotante. El FPU es **software**: una
biblioteca (`fpu.asm`) que se instala en vectores de interrupción. El programa
invoca un servicio con:

```asm
PUSH vector
INT
```

`INT` apila `PC + 1` y `PSW.I`, deshabilita interrupciones y salta a
`MEM[vector * 8]`. El servicio termina con `IRET`, que restaura `I` y el PC.

Los vectores del FPU son 16–29:

| Vector | Servicio |
|---|---|
| 16 | `FADD` |
| 17 | `FSUB` |
| 18 | `FMUL` |
| 19 | `FDIV` |
| 20 | `FCMP` |
| 21 | `FI2F` (entero a flotante) |
| 22 | `FF2I` (flotante a entero) |
| 23 | `FPRINT` |
| 24 | `FHEX` |
| 25 | `PRINTU` |
| 26–29 | uso interno |

Un `double` IEEE 754 de 64 bits tiene:

- 1 bit de signo,
- 11 bits de exponente sesgado (sesgo 1023),
- 52 bits de mantisa (con bit implícito).

Valores especiales: `+0`, `-0`, `inf`, `-inf`, `NaN`. La comparación `FCMP` devuelve
0 (igual), 1 (menor), 2 (mayor) o 3 (sin orden, por NaN). La suma y la multiplicación
no son asociativas en punto flotante; por eso las pruebas comparan bit a bit con
Python y no solo con tolerancia.

### 6.7. Concurrencia, E/S y red

- Dos núcleos con turno rotativo.
- `CORE_START` arranca el núcleo 1 con `PC = dir`, `SP = BP = 0xF800`.
- `HALT` detiene solo el núcleo actual; la máquina se detiene cuando ambos paran.
- `LOCK`/`UNLOCK` marcan un cerrojo de bus en `PSW` (no hay caché que proteger).
- Puertos de 64 bits: `IN_PORT`, `OUT_PORT`.
- NIC loopback: `NET_SEND` deja el paquete en la cola de recepción; `NET_RECV` lo
  copia; `NET_STAT` informa bytes pendientes.
- `OUT` escribe `chr(TOS & 0xFF)` en consola.

<div class="pagebreak"></div>

## 7. El lenguaje DUOXC y su vocabulario léxico

### 7.1. Objetivos del lenguaje

DUOXC es un lenguaje imperativo, estructurado, con:

- tipos primitivos: `int` (64 bits), `float` (IEEE 754), `char`, `bool`, `string`;
- tipos compuestos: `struct` (TDA), `array`, `matrix`;
- control: `if/elif/else/fi`, `while/do/done`, `for/in`;
- subprogramas: `func`, `proc`, `interrupt`;
- memoria dinámica: `new`, `free`, `sizeof`;
- E/S: `print`, `println`, `input`;
- ensamblador inline: bloques `asm { @asm_... }`.

La sintaxis usa terminadores explícitos (`fi`, `done`) en lugar de llaves para los
bloques de control. Es una decisión que facilita el análisis sintáctico y evita la
ambigüedad del `else` colgante, aunque puede resultar verbosa.

### 7.2. Bosquejo gramatical

Una gramática simplificada (EBNF) sería:

```ebnf
programa    ::= { declaracion }
declaracion ::= func_def | proc_def | struct_def | var_def | sentencia
func_def    ::= "func" ID "(" [params] ")" ":" tipo "{" cuerpo "}"
proc_def    ::= "proc" ID "(" [params] ")" "{" cuerpo "}"
struct_def  ::= "struct" ID "{" { campo } "}"
var_def     ::= tipo ID { "," ID } ";"
tipo        ::= "int" | "float" | "char" | "bool" | "string"
              | "array" "[" tipo "]" | "matrix" "[" tipo "]"
cuerpo      ::= { sentencia }
sentencia   ::= asignacion | if_stmt | while_stmt | for_stmt
              | "return" [expr] ";" | "print" "(" expr ")" ";"
              | "asm" "{" { asm_instr } "}"
if_stmt     ::= "if" expr "do" cuerpo { "elif" expr "do" cuerpo }
                [ "else" cuerpo ] "fi"
while_stmt  ::= "while" expr "do" cuerpo "done"
for_stmt    ::= "for" ID "in" expr "do" cuerpo "done"
```

Esta gramática es solo un bosquejo: el Taller 2 debe refinarla, eliminar
ambigüedades y decidir precedencia de operadores.

### 7.3. Categorías léxicas

El vocabulario del lexer se organiza así:

| Categoría | Cantidad | Ejemplos |
|---|---|---|
| Palabras reservadas | 38 | `if`, `while`, `int`, `float`, `struct`, `func`, `asm` |
| Identificadores | 1 | `factorial`, `_temp`, `Punto2D` |
| Literales | 6 | `42`, `0x1000`, `0b1010`, `3.14`, `'a'`, `"hola"` |
| Operadores aritméticos | 6 | `+`, `-`, `*`, `/`, `%`, `**` |
| Operadores relacionales | 6 | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| Operadores lógicos | 3 | `&&`, `||`, `!` |
| Operadores de bits | 6 | `&`, `|`, `^`, `~`, `<<`, `>>` |
| Operadores de asignación | 6 | `=`, `+=`, `-=`, `*=`, `/=`, `%=` |
| Operadores de acceso | 5 | `.`, `->`, `[`, `]`, `&` |
| Delimitadores | 10 | `(`, `)`, `{`, `}`, `;`, `,`, `:`, `::`, `=>`, `@` |
| Mnemónicos inline | 48 | `@asm_NOP` … `@asm_DI` |
| Error | 1 | `TOKEN_ERROR` |

> **Dato fino:** el README del lexer dice «35 palabras reservadas», pero el código
> define **38** (de `TOKEN_KW_IF = 258` a `TOKEN_KW_SIZEOF = 295`, sin huecos). Es
> un ejemplo de deriva documental que conviene corregir.

### 7.4. Patrones regulares del lexer

| Categoría | Expresión regular (FLEX) |
|---|---|
| Identificador | <code>({LETTER}&#124;{UNDERSCORE})({ALNUM}&#124;{UNDERSCORE})*</code> |
| Entero decimal | <code>(0&#124;([1-9]{DIGIT}*))</code> |
| Entero hexadecimal | `0[xX]{HEX_DIGIT}+` |
| Entero binario | `0[bB]{BIN_DIGIT}+` |
| Flotante | <code>({DIGIT}+\.{DIGIT}*{EXP_PART}?&#124;\.{DIGIT}+{EXP_PART}?&#124;{DIGIT}+{EXP_PART})</code> |
| Carácter | <code>'({ESC_SEQ}&#124;[^'\\\n])'</code> |
| Cadena | <code>\"({ESC_SEQ}&#124;[^"\\\n])*\"</code> |
| Comentario de línea | `"//"[^\n]*` |
| Comentario de bloque | `"/*"` + condición `<COMMENT_ML>` |
| Mnemónico inline | <code>@asm_({LETTER}&#124;{UNDERSCORE})({ALNUM}&#124;{UNDERSCORE})*</code> |

### 7.5. De los tokens al parser

Los códigos empiezan en **258** porque Bison/Yacc reserva:

- 0 para EOF,
- 1–255 para caracteres ASCII literales,
- 256–257 para uso interno.

A partir de 258 se pueden definir tokens propios. El lexer devuelve un `int` y el
parser lo compara con constantes. Para el Taller 2 se recomienda:

1. Crear un encabezado compartido `tokens.h` con los `#define`.
2. Declarar los tokens en `duoxc.y` con `%token`.
3. Usar `%union` y `yylval` para los atributos.
4. Compilar lexer y parser juntos (`gcc lex.yy.c parser.tab.c`).

### 7.6. Decisiones de diseño del vocabulario

- **Case-sensitive:** `If` no es palabra clave; es identificador.
- **Terminadores explícitos:** `fi` y `done` evitan ambigüedad.
- **Dos formas de los operadores lógicos:** `&&`/`and`, `||`/`or`, `!`/`not`.
- **Potencia `**`:** no existe en C; se traduce a la FPU.
- **Acceso a TDA:** `.` y `->`.
- **Ámbito `::`:** permite `DUOX::PROGRAMA_BASE`.
- **Ensamblador inline:** 48 tokens `@asm_*`, uno por instrucción nativa.

### 7.7. Cumplimiento de los incisos d.i–d.iii

| Inciso | Qué pide | Dónde está |
|---|---|---|
| d.i | vocabulario completo | Sección 3 del README del lexer y `duoxc.l` (38 keywords + literales + operadores + 48 asm). |
| d.ii | categorías gramaticales | Sección 4 del README: terminales de palabras clave, identificador, literales, operadores, delimitadores, asm. |
| d.iii | patrones regulares | Sección 5 del README y definiciones de `duoxc.l`. |

El lexer cumple estos tres incisos de forma clara. La brecha está en los incisos b y
c (ensamblador y enlazador en FLEX), que se discuten en la Parte III.

<div class="pagebreak"></div>
# Parte II — Implementación real del repositorio

## 8. Estructura del repositorio y compilación

### 8.1. Mapa de archivos relevantes

```
LP02-DUOX/
├── README.md                         visión global del SPL
├── pyproject.toml                    metadatos del paquete (mejorable)
├── docs/
│   ├── ISA_CPU.md                    especificación de las 48 instrucciones
│   └── mapeo_ensamblador.md          mapeo de mate.inc
├── Enunciados/Taller 1.md
├── preprocesador/
│   ├── src/pp.l                      especificación FLEX
│   ├── src/macros.c                  tabla de macros
│   ├── src/main.c                    CLI
│   ├── src/pp.h                      interfaz común
│   ├── Makefile
│   ├── pruebas/ejecutar.py
│   └── pruebas/casos/                22 casos + includes
├── AnalizadorLexico/
│   ├── duoxc.l                       especificación FLEX
│   ├── test_programa.dx              274 líneas, todos los tokens
│   ├── Makefile
│   └── README.md
└── src/lp02_duox/
    ├── config.py                     constantes de la máquina
    ├── instrucciones.py              semántica del ISA
    ├── emuladorDuos.py               CPU, memoria, E/S, interrupciones
    ├── ensamblador.py                ensamblador actual
    ├── cargador.py                   cargador
    ├── ejecutar.py                   ensamblar + cargar + ejecutar
    ├── main.py                       interfaz original
    ├── asm/                          macros, FPU, mate.inc, ejemplos
    ├── bin/                          .hex y .lst generados
    ├── pruebas/                      ISA, FPU, referencia
    ├── LexerAssembler.py             esbozo PLY legado (no usado)
    └── LinkerLoader.py               esbozo PLY legado (no usado)
```

### 8.2. Comandos de compilación y prueba

```bash
# Preprocesador (FLEX + C)
cd preprocesador
make
make test

# Analizador léxico (FLEX + C)
cd ../AnalizadorLexico
make
make test
make clean

# Ensamblador + emulador (Python)
cd ../src/lp02_duox
python3 pruebas/prueba_isa.py
python3 ejecutar.py asm/demo_fpu.asm
python3 ejecutar.py asm/heron.asm
python3 pruebas/referencia.py
```

### 8.3. Dependencias

- `flex` (2.6 o superior).
- `gcc` o `cc` con C99/C11.
- `python3` (3.10 o superior; el `pyproject.toml` declara 3.12).
- Para el PDF de esta guía: Python + WeasyPrint (no forma parte del proyecto).

### 8.4. Estado de Git y conflicto resuelto

Antes de esta guía, la rama `main` local y `origin/main` habían divergido:

- local: `30eafb6 tarea 33`,
- remoto: `685dd43 fix(preprocesador)` y `e62fb07 tarea 29`.

Ambas ramas modificaban las mismas líneas de `preprocesador/src/pp.l` (los
comentarios de las definiciones FLEX). Se creó la rama de respaldo
`backup/main-antes-rebase`, se rebasó el commit local sobre `origin/main` y se
resolvió el conflicto conservando la versión remota (funcionalmente idéntica, con
los comentarios en su propia línea). El historial quedó lineal:

```
b4e888c tarea 33
e62fb07 feat(tarea29): libreria de estructuras de datos
685dd43 fix(preprocesador): mover comentarios de las definiciones de FLEX
1734eb8 comentarios preprocesador
...
```

Después se verificó que el preprocesador y el lexer compilaran y pasaran sus
pruebas, y se publicó `main` con un push fast-forward.

<div class="pagebreak"></div>

## 9. Implementación del preprocesador

### 9.1. Archivos y responsabilidades

| Archivo | Responsabilidad |
|---|---|
| `src/pp.l` | Reglas FLEX, pila de fuentes, directivas, expansión de macros. |
| `src/macros.c` | Diccionario nombre → macro (lista enlazada). |
| `src/pp.h` | Contrato entre el lexer generado, `macros.c` y `main.c`. |
| `src/main.c` | Opciones `-o`, `-I`, `-D`, archivo de entrada, códigos de salida. |
| `Makefile` | `flex` + `cc`, objetivos `test` y `clean`. |
| `pruebas/ejecutar.py` | Arnés de casos positivos, negativos, integración y compatibilidad. |

### 9.2. Estructura de la especificación FLEX

`pp.l` tiene las tres secciones habituales:

```flex
%{
  #include <stdio.h>
  #include <stdlib.h>
  #include <string.h>
  #include <ctype.h>
  #include <stdarg.h>
  #include "pp.h"

  #define MAX_PILA 256
  #define MAX_COND 128
  #define MAX_ANIDAR 32
  #define MAX_ACTIVAS 64

  typedef enum { F_ARCHIVO, F_EXPANSION } TipoFuente;
  typedef struct { ... } Fuente;
  static Fuente pila[MAX_PILA];
  static int tope = -1;
  ...
%}

%option noyywrap nodefault nounput 8bit

ESP      [ \t]
NL       \r?\n
NOMBRE   [A-Za-z_][A-Za-z0-9_]*
CADENA   \"[^\"\n]*\"
ANGULO   "<"[^>\n]*">"
CUERPO   ([^\\\n]|\\{NL}|\\[^\n])*
PARAMS   \({ESP}*({NOMBRE}{ESP}*(,{ESP}*{NOMBRE}{ESP}*)*)?\)

%%
  /* reglas */
%%
  /* funciones auxiliares */
```

`%option noyywrap` indica que solo hay un archivo de entrada lógico (aunque haya
includes, se manejan con buffers). `nodefault` evita la regla por defecto de FLEX,
que copiaría caracteres no reconocidos; el preprocesador tiene su propia regla
comodín. `8bit` trata los bytes sin asumir UTF-8.

### 9.3. Reconocimiento de directivas

Las directivas se anclan con `^` y toleran blancos delante:

```flex
^{ESP}*"#"{ESP}*{INCLUDE}{ESP}+({CADENA}|{ANGULO}){COMENT}{ESP}*{NL}?
    { contar(yytext); dir_include(yytext); }

^{ESP}*"."{ESP}*{INCLUDE}{ESP}+({CADENA}|{ANGULO}){COMENT}{ESP}*{NL}?
    { contar(yytext); dir_include(yytext); }

^{ESP}*"#"{ESP}*{DEFINE}{ESP}+{NOMBRE}{PARAMS}?([ \t]+{CUERPO})?{NL}?
    { dir_define(yytext); contar(yytext); }
```

Detalles importantes:

- Las palabras clave se escriben con clases `[Ii][Nn]...` porque FLEX no tiene un
  flag de case-insensitive.
- `{COMENT}` permite un comentario `;` o `//` al final de la directiva.
- `{NL}?` permite la última línea sin salto.
- `.INCLUDE` se reconoce como alternativa a `#include`; es la forma que usa el
  ensamblador DUOX.
- Cualquier otra directiva `#...` se reporta como «directiva no soportada» solo si
  el bloque está activo.
- Las directivas del ensamblador (`.WORD`, `.DOUBLE`, ...) **se copian** a la salida;
  no son del preprocesador.

### 9.4. La pila de fuentes

La estructura central es `Fuente`:

```c
typedef struct {
    struct yy_buffer_state *buf;  // buffer de FLEX
    FILE *archivo;                // descriptor (solo F_ARCHIVO)
    TipoFuente tipo;              // archivo o expansión
    char *nombre;                 // para diagnósticos
    char *dir;                    // directorio para #include relativos
    const char *activa;           // macro en expansión
    int linea;                    // línea actual del frame
    int cond_al_entrar;           // ncond al entrar
} Fuente;
```

La pila permite dos operaciones:

```c
static void empujar(struct yy_buffer_state *buf, TipoFuente tipo,
                    char *nombre, char *dir, const char *act, FILE *archivo, int linea) {
    if (tope + 1 >= MAX_PILA) {
        errorf("demasiados niveles de inclusión o expansión");
        return;
    }
    tope++;
    pila[tope] = (Fuente){ buf, archivo, tipo, nombre, dir, act, linea, ncond };
    yy_switch_to_buffer(buf);
}

static void desempujar(void) {
    Fuente *f = &pila[tope];
    if (ncond != f->cond_al_entrar) {
        errorf("%s terminó con %d bloque(s) condicional(es) sin cerrar",
               f->nombre, ncond - f->cond_al_entrar);
        ncond = f->cond_al_entrar;
    }
    if (f->tipo == F_ARCHIVO) { fclose(f->archivo); anidados--; }
    else if (nactivas > 0) nactivas--;
    yy_delete_buffer(f->buf);
    free(f->nombre);
    free(f->dir);
    tope--;
    if (tope >= 0) yy_switch_to_buffer(pila[tope].buf);
}
```

El caso `<<EOF>>` decide:

```flex
<<EOF>> {
    if (tope <= 0) {
        if (ncond)
            errorf("faltó #endif (el #if de la línea %d quedó abierto)",
                   cond[ncond - 1].linea);
        yyterminate();
    }
    desempujar();
    if (tope < 0) yyterminate();
}
```

Este diseño evita la recursión de funciones y permite anidar includes y expansiones
sin límite de pila del lenguaje anfitrión (solo el límite `MAX_PILA = 256`).

### 9.5. Resolución de `#include`

`incluir()` implementa el siguiente orden:

1. Si la ruta es absoluta (`/...`), abrirla directamente.
2. Buscar en el directorio del archivo que incluye (`pila[tope].dir`).
3. Buscar en cada directorio `-I`.
4. Buscar en el directorio de trabajo.
5. Para `<...>` (angular), solo los directorios `-I`.

Además:

- incrementa `anidados` y verifica `MAX_ANIDAR = 32`;
- crea el buffer con `yy_create_buffer(f, YY_BUF_SIZE)`;
- calcula el directorio del archivo incluido con `dir_de()`;
- guarda la ruta resuelta para los diagnósticos.

El manejo de includes anidados es correcto porque cada frame guarda su propio
directorio. Un include dentro de otro se resuelve respecto de quien lo incluye.

### 9.6. Condicionales

La pila de condicionales es independiente de la pila de fuentes:

```c
static struct { int padre, rama, visto_else, linea; } cond[MAX_COND];
static int ncond = 0;

#define ACTIVO (ncond == 0 || (cond[ncond - 1].padre && cond[ncond - 1].rama))
```

`dir_cond()` calcula `padre = ACTIVO` **antes** de apilar, de modo que un `#ifdef`
dentro de una rama inactiva queda inactivo. `dir_else()` invierte `rama` y verifica
que no haya un segundo `#else`. `dir_endif()` desapila.

El texto inactivo **no se emite ni se expande**, pero sus directivas se siguen
leyendo para respetar el anidamiento. Esto es clave: si se saltara todo el bloque
sin leer las directivas, no se sabría dónde termina.

### 9.7. Tabla de macros

`macros.c` implementa una lista enlazada simple:

```c
typedef struct Macro {
    char *nombre;
    int nparams;                 // -1 = objeto; >= 0 = con parámetros
    char *params[PP_MAX_PARAMS];
    char *cuerpo;
    struct Macro *sig;
} Macro;
```

Operaciones:

| Función | Comportamiento |
|---|---|
| `macro_buscar` | Búsqueda lineal O(n). |
| `macro_definir` | Inserta al frente; si existe, reemplaza in situ y retorna 1 (idéntica) o 2 (distinta). |
| `macro_borrar` | Desenlaza y libera (`#undef`). |
| `macro_liberar` | Vacía la tabla al terminar. |

La redefinición **reutiliza el nodo** para no invalidar punteros que pueda tener un
frame de expansión en curso. Es un detalle de implementación importante: si se
liberara el nodo, un `const char *activa` o un `Macro *` guardado quedaría colgando.

### 9.8. Expansión de macros de objeto

`identificador()` decide:

```c
static void identificador(const char *nombre) {
    if (!ACTIVO) return;
    Macro *m = macro_buscar(nombre);
    if (!m || m->nparams >= 0 || activa(nombre)) {
        fputs(yytext, yyout);   // no es macro, o es función, o está activa
        return;
    }
    expandir(m->cuerpo, m->nombre);
}
```

`expandir()` crea un buffer con `yy_scan_string(texto)`, lo apila como
`F_EXPANSION` y registra el nombre en `activas`. Al llegar al `EOF` de ese buffer,
`desempujar()` vuelve al anterior y decrementa `nactivas`.

Ejemplo del caso `anidado.asm`:

```asm
#define A B
#define B C
#define C 9
#define DOBLE(x) x + x
val = A
d = DOBLE(C)
```

Salida:

```text
val = 9
d = 9 + 9
```

Traza conceptual:

1. `A` → buffer `B`; se reescanea.
2. `B` → buffer `C`; se reescanea.
3. `C` → buffer `9`; se emite `9`.
4. `DOBLE(C)` → argumento `C`; cuerpo `C + C`; se reescanea y cada `C` se expande a
   `9`; resultado `9 + 9`.

### 9.9. Supresión de recursión

`activa(nombre)` recorre `activas[]`. Si el nombre ya está, se emite tal cual. Por
eso:

```asm
#define A A
#define B A
a = A
b = B
```

produce:

```text
a = A
b = A
```

- `A`: la macro se llama `A` y su cuerpo es `A`; al expandir, `A` ya está activa, se
  emite `A`.
- `B`: su cuerpo es `A`; al reescanear, `A` no está activa (solo `B`), se expande a
  `A`; dentro, `A` ya está activa, se emite `A`.

Este comportamiento es equivalente al «pintado de azul» del preprocesador de C.

### 9.10. Macros con parámetros

La regla FLEX detecta `NOMBRE(` (con blancos opcionales):

```flex
{NOMBRE}{ESP}*"("   { llamada(yytext, (size_t)(strcspn(yytext, " \t("))); }
```

`llamada()`:

1. Extrae el nombre.
2. Busca la macro.
3. Si no es macro o está activa, emite el lexema.
4. Si es macro de objeto seguida de `(`, expande el cuerpo y reinyecta el paréntesis.
5. Si es macro con parámetros, lee los argumentos del flujo con `input()`.

`leer_argumentos()` es una de las funciones más interesantes:

```c
static int leer_argumentos(char *buf, size_t max) {
    int prof = 1, i = 0, c, en_cad = 0, esc = 0;
    while ((c = input()) != 0 && c != EOF) {
        if (c == '\n' && tope >= 0) pila[tope].linea++;
        if ((size_t)i + 2 >= max) { errorf("argumentos demasiado largos"); return -1; }
        if (en_cad) { ... }
        if (c == '"') { en_cad = 1; buf[i++] = c; continue; }
        if (c == '(') prof++;
        else if (c == ')') { if (--prof == 0) { buf[i] = 0; return 0; } }
        buf[i++] = c;
    }
    errorf("falta ')' en la llamada a la macro");
    return -1;
}
```

Respeta:

- paréntesis anidados (`prof`),
- cadenas y escapes (`en_cad`, `esc`),
- saltos de línea (los cuenta),
- límite de tamaño (`PP_MAX_TEXTO = 8192`).

Luego `separar_args()` divide por comas de **nivel 1**, ignorando las que están
dentro de paréntesis o cadenas. `sustituir()` recorre el cuerpo identificador a
identificador y reemplaza solo coincidencias completas, no subcadenas. Finalmente
`expandir()` reescanea el resultado.

Ejemplo multilínea:

```asm
#define F(a, b) a + b
v = F(1 +
      2, 3)
```

Salida:

```text
v = 1 +
      2 + 3
```

La nueva línea y la indentación se conservan porque los argumentos se insertan tal
cual y el buffer de expansión se reescanea.

### 9.11. Línea de comandos

`main.c`:

- `-o archivo`: redirige `yyout`.
- `-I dir`: agrega ruta de búsqueda.
- `-D NOMBRE[=valor]`: define macro (sin `=`, valor `1`).
- Exactamente un archivo de entrada.
- Códigos: 0 sin errores, 1 con diagnósticos, 2 uso incorrecto.

`pp_definir_cli()` separa por `=` y llama a `macro_definir` con `nparams = -1`.

### 9.12. Pruebas del preprocesador

El arnés `pruebas/ejecutar.py` tiene 22 casos `.asm`:

- **15 positivos** con salida exacta `.out`,
- **7 negativos** `error_*` con diagnóstico esperado `.err`,
- **1 aviso** (`redefine.warn`),
- **3 pruebas especiales**: `-o`, integración preprocesador → ensamblador → emulador,
  y compatibilidad con `heron.asm`.

Casos representativos:

| Caso | Qué prueba |
|---|---|
| `basico` | macro objeto y macro con parámetros. |
| `anidado` | expansión en cadena. |
| `recursiva` | corte de recursión. |
| `condicionales` | `#ifdef/#ifndef/#else/#endif`. |
| `include_local` / `include_angulo` | búsqueda relativa y `-I`. |
| `include_anidado` | include dentro de include. |
| `include_guardas` | guardas `#ifndef`. |
| `dot_include` | `.INCLUDE`. |
| `continuacion` | `\` + salto de línea. |
| `argumentos_multilinea` | argumentos que ocupan varias líneas. |
| `cadenas` | no expandir dentro de cadenas, caracteres ni comentarios. |
| `vacio` | archivo vacío. |
| `undef` | `#undef`. |
| `error_*` | directiva, aridad, `#else`, `#endif`, include, línea, `#error`. |

Salida final:

```text
OK: preprocesador sin fallos
  ok  -o (salida a archivo)
  ok  integracion (preprocesador -> ensamblador -> emulador)
  ok  compatibilidad (heron.asm: 17439 bytes idénticos)
```

La prueba de compatibilidad es especialmente valiosa: preprocesar `heron.asm` y
ensamblarlo debe producir **exactamente** el mismo binario que ensamblarlo
directamente. Eso demuestra que el preprocesador no altera el significado del
programa en un caso real.

### 9.13. Complejidad y límites

- Búsqueda de macros: O(n) por identificador, con n pequeño.
- Expansión: O(tamaño del texto expandido), pero puede crecer mucho.
- Includes: O(profundidad × tamaño).
- Límites: 256 frames, 128 condicionales, 32 includes anidados, 64 macros activas,
  8192 bytes de argumentos, 16 parámetros por macro.
- La tabla de macros es una lista enlazada; para fuentes grandes convendría una
  tabla hash.

### 9.14. Cómo extenderlo

| Extensión | Dónde | Dificultad |
|---|---|---|
| `#if expr` / `#elif` | nueva pila de expresiones y evaluador | media |
| `#` (stringify) y `##` (paste) | `sustituir()` y lectura de argumentos | media |
| Macros variádicas | `nparams` y `...` | media |
| `#line` | contador de línea y mapeo | baja |
| `#pragma once` | set de archivos incluidos | baja |
| Prescan de argumentos | expandir cada argumento antes de sustituir | media |
| Macros higiénicas | renombrado de temporales | alta |

<div class="pagebreak"></div>

## 10. Implementación del analizador léxico

### 10.1. Archivos y compilación

| Archivo | Función |
|---|---|
| `duoxc.l` | Especificación FLEX completa. |
| `test_programa.dx` | Programa de prueba de 274 líneas. |
| `Makefile` | `flex`, `gcc`, `make test`, `make clean`. |
| `README.md` | Informe con vocabulario, categorías y patrones. |

Compilación:

```bash
flex duoxc.l
gcc -Wall -Wextra -std=c99 -D_POSIX_C_SOURCE=200809L -O2 lex.yy.c -lfl -o duoxc_lex
./duoxc_lex test_programa.dx
```

### 10.2. Códigos de token

El archivo define los tokens con `#define`, no con un `enum`. Es simple, pero
dificulta compartir la lista con Bison. Rangos:

| Rango | Uso |
|---|---|
| 258–295 | palabras reservadas |
| 300–306 | identificador y literales |
| 310–315 | operadores aritméticos |
| 320–325 | relacionales |
| 330–332 | lógicos |
| 335–340 | bits |
| 345–350 | asignación |
| 355–359 | acceso |
| 360–369 | delimitadores |
| 400–447 | mnemónicos `@asm_*` |
| 500 | error |

### 10.3. Palabras reservadas (38)

| Grupo | Tokens | Lexemas |
|---|---|---|
| Control | 258–269 | `if`, `elif`, `else`, `fi`, `while`, `do`, `done`, `for`, `in`, `break`, `continue`, `return` |
| Tipos | 270–278 | `int`, `float`, `char`, `bool`, `string`, `void`, `struct`, `array`, `matrix` |
| Booleanos/null | 279–281 | `true`, `false`, `null` |
| E/S | 282–284 | `print`, `println`, `input` |
| Subprogramas | 285–286 | `func`, `proc` |
| Hardware | 287–289 | `asm`, `interrupt`, `halt` |
| Lógicos | 290–292 | `and`, `or`, `not` |
| Memoria | 293–295 | `new`, `free`, `sizeof` |

### 10.4. Definiciones regulares

```flex
DIGIT        [0-9]
HEX_DIGIT    [0-9A-Fa-f]
BIN_DIGIT    [01]
LETTER       [a-zA-Z]
ALNUM        [a-zA-Z0-9]
UNDERSCORE   [_]
NEWLINE      [\n]
WHITESPACE   [ \t\r\f\v]

ID           ({LETTER}|{UNDERSCORE})({ALNUM}|{UNDERSCORE})*
INT_DEC      (0|([1-9]{DIGIT}*))
INT_HEX      0[xX]{HEX_DIGIT}+
INT_BIN      0[bB]{BIN_DIGIT}+
EXP_PART     [eE][+-]?{DIGIT}+
FLOAT_NUM    ({DIGIT}+\.{DIGIT}*{EXP_PART}?|\.{DIGIT}+{EXP_PART}?|{DIGIT}+{EXP_PART})
ESC_SEQ      \\([ntrfvab0\\'"]|x{HEX_DIGIT}{1,2})
CHAR_LIT     '({ESC_SEQ}|[^'\\\n])'
STR_LIT      \"({ESC_SEQ}|[^"\\\n])*\"
ASM_MNEM     @asm_({LETTER}|{UNDERSCORE})({ALNUM}|{UNDERSCORE})*
```

Observa que `ASM_MNEM` está definida pero **no se usa** en las reglas; los 48
mnemónicos se enumeran explícitamente. Es una redundancia que se analiza en la
sección 15.1.

### 10.5. Orden de las reglas y maximal munch

El orden del archivo está cuidadosamente elegido:

```flex
"//"[^\n]*           { /* comentario */ }

"/*"                 { BEGIN(COMMENT_ML); }
<COMMENT_ML>[^*\n]+  { }
<COMMENT_ML>"*"+[^*/]* { }
<COMMENT_ML>\n       { }
<COMMENT_ML>"*"+"/"  { BEGIN(INITIAL); }
<COMMENT_ML><<EOF>>  { error; }

{WHITESPACE}+        { }
{NEWLINE}+           { }

"if"                 { return TOKEN_KW_IF; }
...
"@asm_NOP"           { return TOKEN_ASM_NOP; }
...
{ID}                 { return TOKEN_ID; }
{FLOAT_NUM}          { return TOKEN_LIT_FLOAT; }
{INT_BIN}            { return TOKEN_LIT_BIN; }
{INT_HEX}            { return TOKEN_LIT_HEX; }
{INT_DEC}            { return TOKEN_LIT_INT; }
...
"+="                 { return TOKEN_OP_PLUS_EQ; }
...
"+"                  { return TOKEN_OP_PLUS; }
```

La razón de poner los operadores de dos caracteres antes que los de uno es
**legibilidad**, no necesidad: FLEX ya elige el más largo. Pero el orden es
importante en casos de igual longitud, por ejemplo `if` vs `ID` (ambos miden 2).

### 10.6. Comentarios multilínea

La condición `%x COMMENT_ML` es exclusiva. Las reglas:

- `[^*\n]+`: consume todo lo que no sea `*` ni salto.
- `"*"+[^*/]*`: consume secuencias de `*` que no cierran el comentario.
- `\n`: consume el salto (y `yylineno` se actualiza).
- `"*"+"/"`: cierra y vuelve a `INITIAL`.
- `<<EOF>>`: reporta «comentario sin cerrar».

Este es el patrón correcto para comentarios de bloque. Un error común es escribir
`/\*.*\*/` con `.` que no incluye `\n`, lo que falla en comentarios multilínea.

### 10.7. Literales: qué se reconoce y qué no

El lexer reconoce el **lexema**, pero no calcula su valor. Por ejemplo, `0x1000` se
emite como `TOKEN_LIT_HEX` con `yytext = "0x1000"`; la conversión a entero se hará
en el parser o en el generador de código. Esto es correcto desde el punto de vista
léxico, pero hay que tenerlo claro:

- `'\n'` se reconoce como carácter, pero no se convierte a `10`.
- `"a\nb"` se reconoce como cadena, pero no se procesan los escapes.
- `2.5e-10` se reconoce como flotante, pero no se convierte a `double`.

Para el Taller 2, las acciones del lexer deberían llenar `yylval` con el valor ya
convertido (o al menos con una copia del lexema), porque `yytext` se sobrescribe en
el siguiente token.

### 10.8. Operadores y delimitadores

La tabla completa:

| Categoría | Lexemas | Tokens |
|---|---|---|
| Aritméticos | `+ - * / % **` | 310–315 |
| Relacionales | `== != < > <= >=` | 320–325 |
| Lógicos | <code>&amp;&amp; &#124;&#124; !</code> | 330–332 |
| Bits | <code>&amp; &#124; ^ ~ &lt;&lt; &gt;&gt;</code> | 335–340 |
| Asignación | `= += -= *= /= %=` | 345–350 |
| Acceso | `. -> [ ] &` | 355–359 |
| Delimitadores | `( ) { } ; , : :: => @` | 360–369 |

El operador `&` es el caso problemático: el mismo lexema se usa para AND bit a bit
(`TOKEN_OP_BAND = 335`) y para dirección (`TOKEN_OP_AMP = 359`). El código **nunca
devuelve `TOKEN_OP_AMP`**: la regla `"&"` devuelve `TOKEN_OP_BAND`. Por tanto, la
dirección de memoria no se puede distinguir léxicamente. Es un problema de diseño
que se discute en 15.1.

### 10.9. Acciones y salida

Cada acción llama a `imprimir_token()` y retorna el código:

```c
"if" { imprimir_token(TOKEN_KW_IF, yytext); return TOKEN_KW_IF; }
```

`imprimir_token()` incrementa `total_tokens` e imprime:

```text
[L 269] [ID 289] [KW_HALT               ] "halt"
```

El formato incluye línea (`yylineno`), ID numérico, nombre de categoría y lexema.
`token_nombre()` es una función `switch` gigante que traduce el código a un nombre
legible; es útil para depurar, pero duplica la lista de tokens.

`main()`:

- abre el archivo (o usa `stdin`);
- llama a `yylex()` hasta que devuelve 0;
- imprime un resumen con tokens, líneas y errores;
- retorna `EXIT_FAILURE` si hubo errores.

### 10.10. Diagnóstico y líneas

`%option yylineno` hace que FLEX mantenga `yylineno`. Las reglas que consumen
saltos de línea (comentarios multilínea, `WHITESPACE` no, `NEWLINE` sí) actualizan
el contador automáticamente. El lexer reporta:

```text
[ERROR LÉXICO] Línea 42: carácter no reconocido en el vocabulario de DUOXC --> "@"
```

Limitaciones:

- No hay columna ni archivo.
- En un comentario multilínea sin cerrar, el error se reporta en la línea del
  `EOF`, no en la línea donde empezó el comentario.
- En una cadena sin cerrar, el error puede reportarse en la línea siguiente o
  generar cascada.

### 10.11. Cobertura del programa de prueba

`test_programa.dx` tiene 274 líneas y ejercita:

- estructuras `if/elif/else/fi`, `while/do/done`, `for/in`;
- funciones recursivas (`factorial`), iterativas (`potencia`), con flotantes
  (`distancia`);
- TDA (`struct Punto2D`, `struct ProcesoDUOX`);
- arreglos y matrices (`array int fib[10]`, `matrix float m[4][4]`);
- acceso `.` y `->`, ámbito `DUOX::PROGRAMA_BASE`;
- flotantes `3.14`, `2.5e-10`, `.5`, `1.`;
- caracteres con escape `'\n'`, `'\x41'`;
- cadenas;
- bloques `asm { @asm_LOAD_IMM ... }` con concurrencia, red y sistema;
- operadores de bits, asignación compuesta, etc.

Resultado:

```text
Tokens reconocidos correctamente : 760
Líneas procesadas               : 274
Errores léxicos detectados      : 0
```

### 10.12. Integración con Bison para el Taller 2

El lexer actual no está listo para Bison tal cual. Los pasos concretos son:

1. **Encabezado compartido** `tokens.h`:

```c
#ifndef TOKENS_H
#define TOKENS_H
#define TOKEN_KW_IF 258
...
#endif
```

2. **Parser** `duoxc.y`:

```yacc
%{
#include "tokens.h"
%}
%union {
    long  ival;
    double fval;
    char *sval;
}
%token <ival> TOKEN_LIT_INT TOKEN_LIT_HEX TOKEN_LIT_BIN
%token <fval> TOKEN_LIT_FLOAT
%token <sval> TOKEN_ID TOKEN_LIT_STR TOKEN_LIT_CHAR
%token TOKEN_KW_IF TOKEN_KW_WHILE ...
%%
```

3. **Lexer** `duoxc.l`:

```lex
%{
#include "duoxc.tab.h"
%}
%option yylineno
%%
"if"  { return TOKEN_KW_IF; }
{INT_DEC} { yylval.ival = strtol(yytext, NULL, 10); return TOKEN_LIT_INT; }
...
```

4. **Compilación**:

```bash
bison -d duoxc.y
flex duoxc.l
gcc lex.yy.c duoxc.tab.c -lfl -o duoxc
```

El detalle crítico es que `yytext` es un puntero al buffer y se sobrescribe; para
`TOKEN_ID` y `TOKEN_LIT_STR` hay que hacer `strdup(yytext)` y liberar después, o
usar una tabla de cadenas.

### 10.13. Mejoras posibles

| Mejora | Beneficio |
|---|---|
| `yylval` y `yylloc` | valores y posiciones para el parser. |
| Encabezado común de tokens | evitar deriva entre lexer y parser. |
| Reglas de error más inteligentes | un solo diagnóstico por literal mal formado. |
| Soporte Unicode | identificadores y cadenas en UTF-8. |
| Comentarios anidados | si el lenguaje lo permite. |
| Sufijos numéricos (`1u`, `1.0f`) | tipos explícitos. |
| `#line` o mapa de líneas | mejores diagnósticos. |
| Pruebas negativas | cobertura de errores. |

<div class="pagebreak"></div>

## 11. Implementación del ensamblador

### 11.1. Dos ensambladores en el repositorio

Hay que distinguir:

- **`src/lp02_duox/ensamblador.py`**: el ensamblador **actual**, en Python, usado
  por `ejecutar.py` y por las pruebas. Es el que produce los `.hex` y `.lst`
  oficiales.
- **`src/lp02_duox/LexerAssembler.py`**: un **esbozo legado** con PLY, con errores y
  sin integración. No es el que se ejecuta.
- **`src/lp02_duox/LinkerLoader.py`**: otro **esbozo legado** con PLY, que ni
  siquiera se puede importar sin archivos auxiliares. No es el enlazador actual.

Esta dualidad es una fuente de confusión y un riesgo de sustentación. El README
global dice «Ensamblador (Python / PLY)», pero el ensamblador actual **no usa PLY**:
es un traductor artesanal con `ast` para expresiones. El esbozo PLY no cumple.

### 11.2. Estructuras de datos

```python
@dataclass
class Linea:
    texto: str
    archivo: str
    num: int
    nivel: int = 0          # profundidad de macro

@dataclass
class Elemento:
    tipo: str               # "instr" | "word"
    mnem: str = ""
    expr: str | None = None
    palabras: list = field(default_factory=list)
    dir: int = 0
    tam: int = 0
    origen: Linea | None = None

@dataclass
class Macro:
    nombre: str
    params: list
    cuerpo: list
```

La tabla `ISA` mapea mnemónico → `(opcode, tamaño, tipo)`:

```python
ISA = {
    "NOP": (0x00, 1, None),
    "ADD": (0x01, 1, None),
    ...
    "PUSH": (0x10, 9, "imm"),
    "LOAD": (0x14, 9, "dir"),
    "STORE": (0x15, 9, "dir"),
    "JMP": (0x20, 9, "addr"),
    "MEM_COPY": (0x51, 17, "bloque"),
    ...
}
```

`LDI` es un alias de `LOAD_IMM` (0x18, 9, `imm`).

### 11.3. Pipeline del ensamblador

```
leer .asm
   │
   ▼
_expandir()  ── quita comentarios, separa etiquetas,
   │            expande .MACRO, .INCLUDE, PRINTS, PUTC
   ▼
_paso1()     ── contador de localización, tabla de símbolos,
   │            tamaños, .EQU, .VAR, .WORD, .DOUBLE
   ▼
_paso2()     ── evalúa expresiones, emite opcode + operandos
   │
   ▼
.hex / .lst / .sym
```

### 11.4. Expansión de líneas

`_expandir()` recorre las líneas y:

1. quita comentarios con `_quitar_comentario()`;
2. ignora líneas vacías;
3. extrae etiquetas al inicio (`nombre:`) y las emite como líneas propias;
4. reconoce `.MACRO`, `.INCLUDE`, macros de usuario, `PRINTS`, `PUTC`;
5. emite el resto.

La etiqueta se separa para que `_paso1()` la vea como una línea que termina en `:`.

### 11.5. Macros de ensamblador

```asm
.MACRO SET d, v
    PUSH \v
    STORE \d
.ENDM
```

En la expansión:

- `\param` se reemplaza por el argumento;
- `%%etiqueta` se convierte en `__m<uid>_etiqueta`, para evitar colisiones entre
  expansiones;
- se incrementa `contador_macro` para generar un `uid` único.

Las macros pueden llamar a otras macros; `_expandir()` las procesa recursivamente.
No hay límite de profundidad, lo que puede producir `RecursionError` si una macro se
invoca a sí misma.

### 11.6. `.INCLUDE`

```python
if op == ".INCLUDE":
    nombre = _cadena(resto)
    ruta = os.path.join(os.path.dirname(ln.archivo), nombre)
    clave = os.path.abspath(ruta)
    if clave in self.incluidos:
        continue
    self.incluidos.add(clave)
    salida.extend(self._expandir(self._leer(ruta), nivel))
    continue
```

Dos detalles:

- La ruta se resuelve respecto del archivo que incluye.
- `incluidos` implementa una política de **incluir una sola vez**; es distinto de C,
  donde incluir dos veces sin guardas duplica el contenido.

### 11.7. Directivas

| Directiva | Implementación |
|---|---|
| `.EQU nombre, expr` | guarda `nombre → expr` en `equs`; se evalúa en pasada 2. |
| `.WORD e1, e2, ...` | emite palabras de 64 bits. |
| `.DOUBLE r1, r2, ...` | convierte cada real a su patrón binary64 con `struct.pack(">d", ...)`. |
| `.VAR a, b, ...` | reserva 8 bytes en cero por nombre. |
| `.MACRO` / `.ENDM` | define macro. |
| `.INCLUDE` | incluye archivo. |
| `PRINTS "texto"` | expande a `PUSH ord(c); OUT` por carácter. |
| `PUTC expr` | expande a `PUSH expr; OUT`. |

### 11.8. Pasada 1: layout y símbolos

`_paso1()` comienza en `BASE = 0x1000` y recorre las líneas:

- Si termina en `:` y no tiene espacios, es etiqueta: guarda `simbolos[nombre] = dir`.
- `.EQU`: guarda la expresión sin evaluar.
- `.VAR`: por cada nombre, guarda el símbolo y agrega un `Elemento("word", ["0"], dir, 8)`.
- `.WORD`: agrega un elemento con tamaño `8 * len(exprs)`.
- `.DOUBLE`: convierte y agrega.
- Instrucción: busca en `ISA`, valida operando y agrega con el tamaño del formato.

Al final, `self.fin = dir_`.

Ejemplo de layout del programa mínimo:

```asm
        PUSH 7        ; 1000
        PUSH 5        ; 1009
        ADD           ; 1012
        STORE r       ; 1013
        HALT          ; 101C
        .VAR r        ; 101D
```

### 11.9. Evaluador de expresiones

`evaluar()` usa el módulo `ast` de Python para parsear la expresión y luego recorre
el árbol:

- `ast.Constant` entero → valor;
- `ast.Name` → símbolo, `.EQU` (con detección de ciclos), o error;
- `ast.UnaryOp` → `-`, `+`, `~`;
- `ast.BinOp` → `+ - * // % << >> | & ^ **`.

Ventajas:

- no usa `eval()`, por lo que no ejecuta código arbitrario;
- detecta ciclos de `.EQU` con una tupla `pila`;
- permite paréntesis y precedencia estándar.

Limitaciones:

- usa la semántica de Python, no la de C: `//` es división entera hacia abajo,
  `%` sigue el signo del divisor, `**` puede generar enteros gigantes;
- no hay `$` (contador de localización), ni relocalizaciones, ni operadores
  propios de ensamblador;
- `True`/`False` son `int` en Python y se aceptan como 1/0;
- `ZeroDivisionError` u `OverflowError` no se convierten en `ErrorEnsamblador`.

### 11.10. Pasada 2: emisión

`_paso2()` recorre los elementos:

- `word`: evalúa cada palabra y la escribe en 8 bytes big-endian, con máscara de
  64 bits.
- `instr`: emite el opcode y el operando según el tipo:
  - `imm`: inmediato de 64 bits; acepta `-(1<<63)` a `2^64-1`.
  - `dir`: dirección de 64 bits; exige `0 <= v <= 0xFFF8`.
  - `addr`: destino de salto; exige `0 <= v <= 0xFFFF`.
  - `bloque`: dos direcciones para `MEM_COPY`.
- Verifica `assert len(b) == tam`.

Los errores se envuelven con `archivo:línea`.

### 11.11. Salidas

Para el programa mínimo:

```text
10 00 00 00 00 00 00 00 07 10 00 00 00 00 00 00
00 05 01 15 00 00 00 00 00 00 10 1D 27 00 00 00
00 00 00 00 00
```

Listado:

```text
1000  10 00 00 00 00 00 00 00 07            PUSH 7
1009  10 00 00 00 00 00 00 00 05            PUSH 5
1012  01                                    ADD
1013  15 00 00 00 00 00 00 10 1D            STORE r
101C  27                                    HALT
                                            r:
101D  00 00 00 00 00 00 00 00               .VAR r
```

Símbolos (`.sym`):

```json
{"r": "0x101D"}
```

### 11.12. `.DOUBLE` e IEEE 754

`.DOUBLE 125.0` se convierte con:

```python
bits = struct.unpack(">Q", struct.pack(">d", 125.0))[0]
```

El patrón de 125.0 es `0x405F400000000000`. El ensamblador lo guarda como palabra
de 64 bits big-endian. El FPU lo interpreta con `struct.unpack(">d", ...)`.

### 11.13. Pruebas del ensamblador

`pruebas/prueba_isa.py` verifica:

- que los opcodes del enum `Op`, del despacho del emulador, de la tabla `ISA` y de
  `docs/ISA_CPU.md` coincidan;
- que cada instrucción tenga una prueba funcional;
- que los tamaños de formato sean correctos;
- que los errores del ensamblador se reporten.

Salida:

```text
Tablas: enum Op, despacho, ensamblador y documentación
Aritmética y lógica
Pila y memoria
Control de flujo
Concurrencia
E/S y red
Sistema
Errores del ensamblador

OK: ISA completo y coherente  (48/48 instrucciones probadas)
```

### 11.14. Análisis del esbozo legado `LexerAssembler.py`

Este archivo **no es el ensamblador actual**. Al leerlo se encuentran errores
graves:

1. **Tupla de tokens mal escrita:**

```python
tokens = (
    'NOP', 'ADD', ..., 'SHR'
    'PUSH', 'POP', ...
)
```

Falta una coma después de `'SHR'`, por lo que Python concatena `'SHR'` y `'PUSH'`
en `'SHRPUSH'`. Ese token no existe y `PUSH` no se declara.

2. **Métodos duplicados / reglas que se pisan:**

```python
def t_LOAD(self, t):
    r'LOAD\s[A-Z]+'
...
def t_STORE_OFF(self, t):
    r'LOAD\s[A-Z]+'      # debería ser STORE_OFF
...
def t_LOAD_IMM(self, t):
    r'LOAD\s[A-Z]+'      # debería ser LOAD_IMM
```

`t_STORE_OFF` y `t_LOAD_IMM` nunca pueden coincidir con su mnemónico real. Además,
PLY ordena las reglas por línea y `t_LOAD` captura `LOAD A` antes.

3. **`HALT` no se reconoce:**

```python
def t_HALT(self, t):
    r'HLT'
```

El ensamblador escribe `HALT`, no `HLT`.

4. **Etiquetas con rango incorrecto:**

```python
def t_LABEL(self, t):
    r'[a-zA-z]+:'
```

`[a-zA-z]` incluye `[`, `\`, `]`, `^`, `_` y `` ` `` porque el rango va de `A` (65)
a `z` (122). Debería ser `[A-Za-z_]`.

5. **Contador de PC inconsistente:** algunas instrucciones incrementan
   `pcCounter`, otras no; los saltos suman 18 en lugar de 9; `LOAD_OFF` y
   `STORE_OFF` no incrementan.

6. **Escritura de archivos al importar:** el archivo abre `Factorial.txt` y crea
   `resultLexer.txt` en el nivel superior; no es una librería, es un script.

7. **No soporta 64 bits:** `hexHelper()` genera 8 bytes a partir de un entero, pero
   no maneja negativos ni valores mayores de 32 bits correctamente.

8. **No hay segunda pasada real:** `completeLabel()` sustituye etiquetas en el texto
   ya tokenizado, pero el contador de PC no es fiable.

Conclusión: `LexerAssembler.py` debe considerarse **material histórico** y no
presentarse como la implementación del inciso b.

### 11.15. Mejoras al ensamblador

| Mejora | Razón |
|---|---|
| Formato de objeto con secciones | permitir enlace real. |
| Tabla de relocalizaciones | cargar en otra base. |
| `.ORG` y `.ALIGN` | control de layout. |
| `$` (PC actual) | expresiones relativas. |
| Límite de recursión de macros | evitar DoS. |
| Manejo de excepciones de Python | diagnósticos en lugar de trazas. |
| Búsqueda `-I` para `.INCLUDE` | coherencia con el preprocesador. |
| Listado con línea fuente | depuración. |
| Pruebas de expresiones y directivas | cobertura. |

<div class="pagebreak"></div>

## 12. Implementación del enlazador-cargador

### 12.1. Qué existe realmente

| Componente | Archivo | Función |
|---|---|---|
| Cargador | `cargador.py` + `EmuladorDUOS.cargar_programa()` | copia bytes en RAM y fija PC. |
| Script de ejecución | `ejecutar.py` | ensambla, crea máquina limpia, carga SO y programa, ejecuta. |
| Interfaz original | `main.py` + `interfaz.py` | menú paso a paso / ejecutar todo. |
| Esbozo de enlazador | `LinkerLoader.py` | no integrado, con errores. |

### 12.2. Algoritmo de carga

```python
def cargar_programa(self, hex_str: str, base: int = Global.PROGRAMA_BASE) -> None:
    bytes_prog = bytes.fromhex("".join(hex_str.split()))
    self.ram[base:base + len(bytes_prog)] = bytes_prog
    self.PC = base
    self._reiniciar_nucleos()
    print(f"[Cargador] Programa de usuario cargado en 0x{base:04X} ...")
```

Pasos:

1. Elimina blancos del texto hexadecimal.
2. Convierte a bytes.
3. Copia en `ram[base:base+len]`.
4. Fija `PC = base`.
5. Reinicia los núcleos (pero no necesariamente `SP`/`BP`; ver 15.4).

`ejecutar.py` crea una máquina limpia:

```python
p_emu = dict(config.parametrosEmu)
p_emu["ram"] = bytearray(Global.RAM_SIZE)
p_emu["PSW"] = {"Z": 0, "N": 0, "I": 0}
p_so = dict(config.parametrosSo)
p_so["ram"] = bytearray(Global.RAM_SIZE)
emu = EmuladorDUOS(p_emu)
emu.cargar_SO(p_so)
emu.cargar_programa(codigo.hex(), Global.PROGRAMA_BASE)
```

El orden importa: `cargar_SO()` reemplaza `self.ram` por la RAM del SO; si se
cargara el programa antes, se perdería.

### 12.3. Mapa de memoria y arranque

- El programa se carga en `0x1000`.
- `PC = 0x1000`.
- `SP = BP = 0xFFFF` (núcleo 0).
- El SO instala:
  - vector 0 (teclado) en `0x0000` → ISR en `0x0100`;
  - vector 1 (print) en `0x0008` → syscall en `0x0200`.
- `cargar_SO()` escribe en RAM:
  - `IRET` en `0x0100`;
  - en `0x0200`: `LOAD 0x2000; OUT; IRET`.

### 12.4. Carga absoluta y acoplamiento con `BASE`

El ensamblador usa `BASE = 0x1000` para asignar etiquetas y emitir direcciones. El
cargador acepta un parámetro `base`, pero **no relocaliza**. Si se carga en
`0x2000`:

- los `JMP`, `CALL`, `LOAD` y `STORE` siguen apuntando a `0x1000`;
- las etiquetas de datos siguen en `0x1000`;
- el programa falla o escribe en el lugar equivocado.

Por tanto, el parámetro `base` solo es seguro si vale `0x1000` o si el programa es
completamente independiente de la posición (no es el caso). Es una **limitación
conceptual**, no un simple detalle.

### 12.5. `LinkerLoader.py`: análisis crítico

El archivo pretende:

1. leer un archivo `resultLexer.txt` con código hexadecimal y referencias `{A}`;
2. convertir etiquetas `{A}` a direcciones absolutas;
3. convertir referencias `{128}` a direcciones;
4. escribir `resultLinker.txt`.

Problemas concretos:

- **Se ejecuta al importar:** abre archivos en el nivel superior; no es una
  librería.
- **Tokens mal declarados:** `tokens = ('READY', 'DIRNEEDED', 'LABELNEEDED')`, pero
  las reglas no cubren todos los casos.
- **`t_READY`** reconoce secuencias de dígitos y espacios; puede consumir líneas
  completas.
- **`addAbsLabel`** asume que la etiqueta está en la última posición y que el prefijo
  mide 3 caracteres; no funciona con instrucciones de tamaño variable.
- **`addAbsDir`** usa `ord(letra) - 65`, es decir, solo etiquetas de una letra
  mayúscula; `label[0:2]` y `label[2:4]` asumen un formato decimal de 4 dígitos.
- **`dirStart = 2000`** es decimal, no `0x2000`; el comentario dice «inicio del
  programa» pero no coincide con `BASE`.
- **No resuelve símbolos externos ni relocalizaciones.**
- **No está integrado** con `ensamblador.py` ni con `cargador.py`.

Conclusión: no se puede afirmar que el inciso c esté implementado con este archivo.
Lo que hay es un cargador absoluto funcional y un esbozo de enlazador incompleto.

### 12.6. Cómo sería un enlazador real para DUOX

Diseño mínimo:

**Formato de objeto** (texto o binario):

```
!DUOXOBJ
.text <tamaño>
<bytes>
.data <tamaño>
<bytes>
.sym
  nombre = offset, global/local
.reloc
  offset, tipo, símbolo, addend
.entry <símbolo>
```

**Enlazador:**

1. Leer todos los objetos.
2. Asignar direcciones base a cada sección (layout).
3. Construir una tabla global de símbolos; detectar duplicados.
4. Resolver referencias no definidas.
5. Aplicar relocalizaciones:
   - absoluta: `S + A`;
   - PC-relativa: `S + A - P`.
6. Escribir el binario final y un mapa de símbolos.
7. Pasar la dirección de entrada al cargador.

**Cargador:**

1. Verificar que el binario cabe en RAM.
2. Copiar `.text` y `.data`.
3. Zero-fill `.bss`.
4. Inicializar `PC`, `SP`, `BP`.
5. Transferir el control.

Este diseño permitiría compilar `modulo1.asm` y `modulo2.asm` por separado, con
`EXTERN`/`GLOBAL`, y enlazarlos. Es el ejercicio natural para el Taller 2 o para
una mejora del Taller 1.

### 12.7. Pruebas de carga

- `python3 ejecutar.py asm/heron.asm` ensambla, carga en `0x1000` y ejecuta
  139.594 instrucciones.
- `python3 ejecutar.py asm/demo_fpu.asm` ejecuta 533.800 instrucciones.
- `python3 pruebas/prueba_isa.py` usa `nueva_maquina()` y `correr()` para cada
  instrucción.

No hay pruebas específicas de carga en otra base, de programa demasiado grande, de
hex inválido o de solapamiento con la pila. Son casos que conviene añadir.

<div class="pagebreak"></div>

## 13. Recorrido completo de un programa

### 13.1. Del fuente al `HALT`

Tomemos:

```asm
; suma.asm
        PUSH 7
        PUSH 5
        ADD
        STORE r
        HALT
        .VAR r
```

**Paso 1 — Ensamblado.** `ensamblador.py` produce:

```text
1000  10 00 00 00 00 00 00 00 07   PUSH 7
1009  10 00 00 00 00 00 00 00 05   PUSH 5
1012  01                           ADD
1013  15 00 00 00 00 00 00 10 1D   STORE r
101C  27                           HALT
101D  00 00 00 00 00 00 00 00      .VAR r
```

**Paso 2 — Carga.** `cargar_programa()` copia los 37 bytes en `0x1000` y fija
`PC = 0x1000`.

**Paso 3 — Ejecución.**

| Ciclo | PC | Instrucción | TOS | NOS | Efecto |
|---|---|---|---|---|---|
| 1 | 1000 | `PUSH 7` | 7 | 0 | NOS←TOS, TOS←7 |
| 2 | 1009 | `PUSH 5` | 5 | 7 | NOS←7, TOS←5 |
| 3 | 1012 | `ADD` | 12 | 7 | TOS←5+7 |
| 4 | 1013 | `STORE r` | 12 | 7 | MEM[101D]←12 |
| 5 | 101C | `HALT` | 12 | 7 | detiene el núcleo |

La salida del emulador es:

```text
[DUOS] HALT tras 5 instrucciones
```

### 13.2. Del fuente DUOXC a tokens

Con el lexer:

```c
func factorial(n: int) : int {
    if n <= 1 do
        return 1;
    else
        return n * factorial(n - 1);
    fi
}
```

El lexer produce, entre otros:

```text
[L 1] [ID 285] [KW_FUNC] "func"
[L 1] [ID 300] [IDENTIFICADOR] "factorial"
[L 1] [ID 360] [DELIM_PAREN_ABR] "("
[L 1] [ID 300] [IDENTIFICADOR] "n"
[L 1] [ID 366] [DELIM_DOS_PUNTOS] ":"
[L 1] [ID 270] [KW_INT] "int"
[L 1] [ID 361] [DELIM_PAREN_CIE] ")"
[L 1] [ID 366] [DELIM_DOS_PUNTOS] ":"
[L 1] [ID 270] [KW_INT] "int"
[L 1] [ID 362] [DELIM_LLAVE_ABR] "{"
[L 1] [ID 258] [KW_IF] "if"
[L 1] [ID 300] [IDENTIFICADOR] "n"
[L 1] [ID 324] [OP_MENOR_IGUAL] "<="
[L 1] [ID 301] [LIT_ENTERO_DEC] "1"
[L 1] [ID 263] [KW_DO] "do"
...
```

Este flujo es la entrada del parser del Taller 2. Observa que el lexer no decide
precedencia ni tipos: solo clasifica.

### 13.3. Del ensamblador al emulador: `heron.asm`

`heron.asm` es un caso real más grande:

- incluye `macros.inc`;
- usa `.EQU V_HERON, 30`;
- instala el FPU (`FPU_INSTALL`);
- define un vector (`VECTOR V_HERON, heron`);
- imprime con `PRINTS`;
- calcula raíces con `FDIVV`, `FADDV`, `FMULV`, `FCMPV`;
- usa `IRET` para volver del servicio.

Resultado:

```text
x = 125.000000000000000   y0 = 10.000000000000000
  y01 = 11.250000000000000   0x4026800000000000
  ...
  sqrt(x) ~= 11.180339887498949   comprobacion y*y = 125.000000000000000   (5 iteraciones)

x = 2.000000000000000   y0 = 1.000000000000000
  ...
  sqrt(x) ~= 1.414213562373095   comprobacion y*y = 2.000000000000000   (6 iteraciones)
...
[DUOS] HALT tras 139,594 instrucciones en 0.3 s
```

La comparación con `pruebas/referencia.py` confirma que Herón y Brun coinciden con
Python, bit a bit en el caso de Herón.

<div class="pagebreak"></div>

## 14. Pruebas y resultados experimentales

### 14.1. Resumen

| Módulo | Comando | Resultado |
|---|---|---|
| Preprocesador | `make test` | 22 casos + 3 especiales, sin fallos |
| Lexer | `make test` | 760 tokens, 274 líneas, 0 errores |
| Ensamblador | `python3 pruebas/prueba_isa.py` | 48/48 instrucciones, tablas coherentes |
| FPU | `python3 ejecutar.py asm/demo_fpu.asm` | 533.800 instrucciones, HALT |
| Herón | `python3 ejecutar.py asm/heron.asm` | 139.594 instrucciones, resultados correctos |
| Referencia | `python3 pruebas/referencia.py` | Herón OK, Brun OK |
| Mapeo | `python3 pruebas/mapeo_mate.py` | tablas de expansión de `mate.inc` |

### 14.2. Qué demuestra cada prueba

- **Preprocesador:** cubre macros objeto, función, anidamiento, recursión,
  condicionales, includes, continuaciones, cadenas, comentarios, errores y
  compatibilidad con un programa real. Es la batería más completa del proyecto.
- **Lexer:** demuestra que el vocabulario es reconocible y que el programa de prueba
  no produce errores. No demuestra errores léxicos ni casos borde; faltan pruebas
  negativas.
- **ISA:** demuestra coherencia entre documentación, enum, despacho, ensamblador y
  comportamiento. Es una prueba de **consistencia**, no solo funcional.
- **FPU:** compara con IEEE 754 real; incluye casos especiales (`-0`, `NaN`,
  subnormales, redondeo).
- **Herón/Brun:** validan la cadena completa (ensamblador → cargador → CPU →
  FPU → salida) contra una implementación de referencia.

### 14.3. Cómo reproducir

```bash
# 1. Preprocesador
cd preprocesador && make clean && make && make test

# 2. Lexer
cd ../AnalizadorLexico && make clean && make && make test

# 3. ISA
cd ../src/lp02_duox && python3 pruebas/prueba_isa.py

# 4. FPU
python3 ejecutar.py asm/demo_fpu.asm

# 5. Herón
python3 ejecutar.py asm/heron.asm

# 6. Referencia
python3 pruebas/referencia.py
```

### 14.4. Limitaciones de la experimentación

- El lexer solo tiene un programa de prueba; no hay *fuzzing* ni pruebas de
  mutación.
- El ensamblador no tiene pruebas de expresiones, `.DOUBLE` con casos especiales,
  macros recursivas ni `.INCLUDE` faltante.
- El cargador no tiene pruebas de límites, base distinta, hex inválido o
  solapamiento con la pila.
- No hay pruebas de integración completas DUOXC → ensamblador, porque el generador
  de código es del Taller 2.
- No hay medición formal de cobertura.

<div class="pagebreak"></div>
# Parte III — Análisis crítico y preparación de la evaluación

## 15. Problemas, limitaciones y errores detectados

Esta sección es la más importante para una evaluación oral o escrita. No se trata de
«criticar por criticar», sino de demostrar que se entiende **por qué** una decisión
es correcta o incorrecta, **qué evidencia** la respalda y **cómo** se corregiría.

### 15.1. Problemas del analizador léxico

#### L1. El operador `&` es ambiguo y `TOKEN_OP_AMP` nunca se emite

**Evidencia:** en `duoxc.l` se define `TOKEN_OP_AMP = 359` para «dirección de», pero
la regla:

```flex
"&"  { imprimir_token(TOKEN_OP_BAND, yytext); return TOKEN_OP_BAND; }
```

siempre devuelve `TOKEN_OP_BAND` (AND bit a bit). Prueba:

```c
int *p = &x;
```

produce `OP_AND_BITS` para `&`, no `OP_AMPERSAND`.

**Por qué importa:** el parser no puede distinguir una dirección de un AND bit a
bit. En C, la ambigüedad se resuelve porque `&` es un operador unario o binario
según el contexto sintáctico. Un lexer puede:

1. emitir un único token `AMP` y dejar que el parser decida (la opción más
   razonable), o
2. emitir tokens distintos solo si el lenguaje tiene una regla léxica que lo
   permita (no es el caso).

**Corrección propuesta:** devolver `TOKEN_OP_AMP` para `&` y usar el mismo token en
el parser para ambas producciones; o eliminar `TOKEN_OP_AMP` y documentar que el
lenguaje no soporta dirección de memoria. Lo que no se debe hacer es declarar un
token que nunca se produce.

#### L2. `TOKEN_ASM_MNEM` está definida pero no se usa; los prefijos inválidos se aceptan

**Evidencia:** la definición:

```flex
ASM_MNEM  @asm_({LETTER}|{UNDERSCORE})({ALNUM}|{UNDERSCORE})*
```

no aparece en ninguna regla. En su lugar hay 48 reglas literales. Además:

```c
@asm_ADDX
```

se tokeniza como `@asm_ADD` + `IDENTIFICADOR("X")`, no como error. Prueba real:

```text
[L 4] [ID 401] [ASM_ADD] "@asm_ADD"
[L 4] [ID 300] [IDENTIFICADOR] "X"
```

**Por qué importa:** un mnemónico inválido no se detecta en la fase léxica; el
parser verá una instrucción válida seguida de un identificador y el diagnóstico será
confuso. Es un caso de **prefijo más largo** que FLEX resuelve por maximal munch,
pero que semánticamente debería ser un error.

**Corrección:** una regla `{ASM_MNEM}` que valide el nombre contra la tabla de 48
mnemónicos y devuelva `TOKEN_ERROR` (o un token `ASM_DESCONOCIDO`) si no coincide.
Así se conserva el maximal munch y se detecta el error en el lugar correcto.

#### L3. Discrepancia entre la documentación y el código: 35 vs 38 palabras clave

**Evidencia:** `AnalizadorLexico/README.md` afirma «35 palabras reservadas», pero
`duoxc.l` define 38 (`TOKEN_KW_IF = 258` … `TOKEN_KW_SIZEOF = 295`, sin huecos). La
tabla del propio README también lista 38.

**Por qué importa:** en una sustentación, una cifra incorrecta en el informe es una
debilidad fácil de detectar. Además, sugiere que la lista se amplió sin actualizar
la documentación.

**Corrección:** corregir el README y, mejor aún, generar la tabla a partir de una
fuente única (un archivo de tokens o un script).

#### L4. Enteros con ceros a la izquierda se parten en dos tokens

**Evidencia:** `INT_DEC = (0|([1-9]{DIGIT}*))` no acepta `0123`. FLEX aplica maximal
munch y reconoce `0` y luego `123`:

```text
[L 2] [ID 301] [LIT_ENTERO_DEC] "0"
[L 2] [ID 301] [LIT_ENTERO_DEC] "123"
```

**Por qué importa:** el lexer no reporta un error; produce dos tokens que el parser
probablemente rechazará con un mensaje poco claro. En C, `0123` es octal; en DUOXC
no está definido.

**Corrección:** decidir la semántica (rechazar, aceptar como decimal o como octal) y
escribir una regla explícita. Por ejemplo, para rechazar:

```flex
0[0-9]+  { reporte_error(yytext, "cero a la izquierda no permitido"); return TOKEN_ERROR; }
```

#### L5. Flotantes y puntos consecutivos

**Evidencia:** `1..2` produce `LIT_FLOTANTE("1.")` + `LIT_FLOTANTE(".2")`. `1.` y
`.5` son válidos por diseño.

**Por qué importa:** no es necesariamente un error (el parser rechazará `1..2`),
pero el diagnóstico puede ser confuso. En lenguajes con rangos (`1..2`) sería un
problema grave; DUOXC no tiene rangos, así que es aceptable.

**Corrección:** documentar que `1.` y `.5` son válidos y que `1..2` es una secuencia
inválida a nivel sintáctico. Si se quiere un error léxico, añadir una regla para
`{DIGIT}+\.\.`.

#### L6. Literales sin cerrar: cascada y línea incorrecta

**Evidencia:** para `"sin cerrar` al final del archivo, el lexer reporta **un** error
por la comilla de apertura y luego tokeniza `sin` y `cerrar` como identificadores.
Para `"sin cerrar\n`, la regla de cadena sin cerrar consume el salto y reporta
«Línea 2» aunque la cadena empieza en la línea 1. Prueba real:

```text
[ERROR LÉXICO] Línea 2: cadena de texto sin cerrar ... --> ""sin cerrar
```

**Por qué importa:** el número de línea es incorrecto y la recuperación no consume
el literal completo. En un compilador real, un solo error de este tipo puede generar
decenas de diagnósticos falsos.

**Corrección:** usar una condición de inicio para cadenas, consumir hasta la comilla
o el fin de línea, reportar con la línea de inicio (`yylineno` antes de consumir) y
emitir un solo `TOKEN_ERROR`.

#### L7. Caracteres sin cerrar y comillas simples

**Evidencia:** `'ab'` no coincide con `CHAR_LIT` (que exige exactamente un carácter).
La regla de error exige un `\n`; si no lo hay, el comportamiento es una cascada de
comillas y caracteres.

**Por qué importa:** mismo problema que L6, agravado porque el literal de carácter
es corto y el usuario espera un diagnóstico claro.

**Corrección:** una regla que consuma `'...'` y valide el contenido, o una condición
de inicio similar a la de cadenas.

#### L8. No se llena `yylval` ni hay posiciones

**Evidencia:** todas las acciones llaman a `imprimir_token()` y retornan el código;
ninguna asigna `yylval`. `yylineno` existe, pero no hay columna ni archivo.

**Por qué importa:** el parser del Taller 2 necesitará el valor de los literales y
el nombre de los identificadores. `yytext` es un puntero al buffer que se sobrescribe
en el siguiente token; si el parser guarda el puntero, el valor se corrompe.

**Corrección:** definir `%union`, `yylval`, `yylloc`; en las acciones, convertir y
copiar. Para identificadores y cadenas, `strdup` y liberar en el parser.

#### L9. La impresión de tokens está acoplada al lexer

**Evidencia:** `imprimir_token()` hace `printf` en cada acción. El lexer no es una
biblioteca silenciosa; siempre escribe a `stdout`.

**Por qué importa:** en el Taller 2, el parser llamará a `yylex()` y la salida de
depuración se mezclará con los diagnósticos. Además, imprimir 760 líneas por
ejecución no es aceptable en producción.

**Corrección:** compilar la impresión condicionada a `#ifdef DEBUG`, o usar una
función de callback configurable.

#### L10. Errores léxicos sin recuperación estructurada

**Evidencia:** la regla comodín:

```flex
.  { reporte_error(...); return TOKEN_ERROR; }
```

descarta un carácter y continúa. `TOKEN_ERROR` se retorna al llamador, que en
`main()` lo ignora.

**Por qué importa:** no hay sincronización (por ejemplo, saltar hasta `;` o `}`), y
el parser no sabe qué hacer con `TOKEN_ERROR`. Es aceptable para una entrega de
lexer, pero no para un compilador completo.

**Corrección:** definir una estrategia de recuperación (pánico hasta `;`, cierre de
bloque o fin de línea), contar errores y no retornar tokens inválidos al parser.

#### L11. Sin soporte Unicode, BOM ni columnas

**Evidencia:** el juego de caracteres es ASCII (`[a-zA-Z]`). Un BOM UTF-8 al inicio
produce un error. No hay `yylloc`.

**Por qué importa:** los fuentes modernos suelen ser UTF-8. Para un lenguaje
académico es aceptable, pero debe documentarse.

**Corrección:** aceptar UTF-8 en cadenas y comentarios, ignorar BOM y añadir
`yylloc` con archivo/línea/columna.

#### L12. `@` y el prefijo `@asm_`

**Evidencia:** `@` tiene su propio token (`TOKEN_AT = 369`), y los 48 mnemónicos se
reconocen explícitamente. Cualquier `@asm_` desconocido cae en `@` + ID, como en L2.

**Por qué importa:** el parser puede aceptar `@` como anotación y luego encontrar un
identificador `asm_FOO`; el diagnóstico no señala el mnemónico inválido.

**Corrección:** una regla `@asm_[A-Za-z0-9_]*` que valide contra la tabla y reporting
`TOKEN_ERROR` si no existe.

### 15.2. Problemas del preprocesador

#### P1. Sustitución textual sin prescan: precedencia y doble evaluación

**Evidencia:**

```asm
#define SQR(x) x*x
v = SQR(1+2)
```

produce:

```text
v = 1+2*1+2
```

que se evalúa como `1 + (2*1) + 2 = 5`, no como `9`. Prueba real.

**Por qué importa:** es el error clásico de macros. El proyecto lo evita en sus
propias macros (`AREA(a,b) ((a)*(b))`), pero no puede evitar que un usuario escriba
una macro incorrecta.

**Corrección:** documentar la regla de parentizar; opcionalmente, implementar
prescan de argumentos (expandir cada argumento antes de sustituir) y advertir si el
cuerpo no parentiza los parámetros.

#### P2. La sustitución no es token-based: no hay `#` ni `##`

**Evidencia:** no hay operadores de stringify ni paste; la sustitución se hace
identificador a identificador, pero el texto se inserta tal cual.

**Por qué importa:** no se pueden construir nombres (`foo_##bar`) ni cadenas
(`#x`), y la expansión puede cambiar tokens sin control. Para el Taller 1 no es
requisito, pero limita la expresividad.

**Corrección:** implementar `#` y `##` en `sustituir()` con una fase de tokenización
propia; es un cambio medio.

#### P3. No hay `#if`/`#elif` con expresiones

**Evidencia:** solo `#ifdef`/`#ifndef`. No hay `defined()`, ni comparaciones, ni
aritmética.

**Por qué importa:** el enunciado pide «al menos» incluir y definir; la compilación
condicional es un extra. Para el proyecto es suficiente, pero no es un preprocesador
completo.

**Corrección:** añadir un evaluador de expresiones enteras y una pila de `#if`
booleana; `#elif` requiere recordar si alguna rama ya se tomó.

#### P4. `#include` no expande macros en el nombre

**Evidencia:** `#include MACRO_ARCHIVO` no se expande; se busca literalmente.

**Por qué importa:** en C, el operando de `#include` se macro-expande después de
comprobar la forma. Es una limitación documentada, pero puede sorprender.

**Corrección:** tras reconocer la directiva, expandir el nombre con la tabla de
macros antes de buscar el archivo.

#### P5. Política de inclusión y ciclos

**Evidencia:** `incluir()` usa `anidados` (máximo 32) pero no un conjunto de
visitados. Un ciclo A→B→A se detecta solo al llegar a 32, con un error genérico.

**Por qué importa:** un error de ciclo debería reportarse como tal, no como
«profundidad excedida». Además, incluir dos veces el mismo archivo sin guardas
duplica el contenido (correcto según C, pero peligroso).

**Corrección:** mantener una pila de rutas activas y reportar el ciclo con la ruta
completa. Para `#pragma once`, un set de rutas ya procesadas.

#### P6. La línea del diagnóstico de `#include` es incorrecta

**Evidencia:** en la regla:

```flex
{ contar(yytext); dir_include(yytext); }
```

se cuenta la línea **antes** de procesar la directiva. Para un `#include` que falla
en la línea 1, el error se reporta en la línea 2. Prueba real:

```text
/tmp/miss.asm:2: error: no se encontró el archivo incluido "no_existe.inc"
```

**Por qué importa:** los diagnósticos deben apuntar a la línea de la directiva. Es
un error fácil de corregir y muy visible.

**Corrección:** llamar a `dir_include()` antes de `contar()`, o guardar la línea
inicial en el frame y usarla en `errorf()`. Hay que revisar el orden en todas las
directivas.

#### P7. Comentarios de bloque sin cerrar no se reportan

**Evidencia:** la regla:

```flex
"/*"([^*]|\*+[^*/])*\*+"/"  { emitir(); contar(yytext); }
```

solo coincide si hay cierre. Si falta `*/`, el texto cae en las reglas de `"/"`,
`"*"` o comodín y se copia, sin error.

**Por qué importa:** el preprocesador puede entregar al ensamblador un comentario
abierto, que probablemente causará un error más confuso.

**Corrección:** una condición de inicio para comentarios, igual que en el lexer, con
`<<EOF>>` que reporte el error.

#### P8. `#define` sin cuerpo y cuerpos vacíos

**Evidencia:** `#define X` produce un cuerpo vacío; `#define X  ` también. La regla
`([ \t]+{CUERPO})?` permite que no haya cuerpo. Es correcto, pero un `#define X`
seguido de un uso puede generar líneas vacías.

**Por qué importa:** no es un error, pero conviene documentar que una macro vacía es
legal y que su expansión no emite nada.

**Corrección:** ninguna; solo documentación.

#### P9. `#define` con parámetros: sensibilidad al espacio

**Evidencia:** `#define F(a) ...` es macro con parámetros; `#define F (a) ...` es
macro de objeto. El proyecto respeta la regla de C, pero la documentación no lo
enfatiza.

**Por qué importa:** es una fuente de confusión para estudiantes.

**Corrección:** añadir un ejemplo y una advertencia en el README.

#### P10. Fugas y casos límite de memoria

**Evidencia:** en `expandir()`:

```c
char *nombre = malloc(...);
struct yy_buffer_state *b = yy_scan_string(texto);
empujar(b, F_EXPANSION, nombre, strdup(...), macro, NULL, ...);
activas[nactivas++] = macro;
```

Si `empujar()` falla por `MAX_PILA`, retorna sin apilar, pero `activas` se
incrementa y el buffer `b` queda sin liberar. Además, `macro_definir()` puede
retornar `-1` después de asignar `nueva`, dejando memoria sin liberar.

**Por qué importa:** son fugas en casos de error, no en el camino feliz. Para un
proceso corto no afectan, pero son incorrectas.

**Corrección:** hacer que `empujar()` retorne éxito/fracaso y liberar en el
llamador; usar un `goto` de limpieza en `macro_definir`.

#### P11. `activas` guarda punteros a nombres de macros

**Evidencia:** `expandir()` recibe `m->nombre` y lo guarda en `activas[]`. Si
mientras la macro está activa se ejecuta un `#undef` de esa misma macro (posible si
el cuerpo expandido contiene una directiva), `macro_borrar()` libera el nombre y
`activa()` hace `strcmp` sobre memoria liberada.

**Por qué importa:** es un *use-after-free* sutil. En la práctica es raro, pero es
un buen ejemplo de por qué las macros y los buffers deben tener dueños claros.

**Corrección:** copiar el nombre en `activas` (y liberarlo al salir) o usar
refcount.

#### P12. Límites silenciosos

**Evidencia:** `pp_agregar_ruta()` ignora rutas después de `MAX_RUTAS = 16` sin
aviso; `MAX_COND = 128` reporta error; `MAX_ACTIVAS = 64` reporta error.

**Por qué importa:** un usuario puede pensar que una ruta `-I` se agregó cuando no
fue así.

**Corrección:** reportar un aviso al alcanzar el límite.

### 15.3. Problemas del ensamblador

#### A1. No hay enlace real: todo es absoluto

**Evidencia:** `BASE = 0x1000`; las etiquetas se resuelven a direcciones absolutas;
`.INCLUDE` es textual; no hay archivos objeto, símbolos externos ni
relocalizaciones.

**Por qué importa:** el inciso c pide un enlazador-cargador. Un cargador absoluto no
es un enlazador. Si el profesor pide enlazar dos módulos, el proyecto no puede
hacerlo sin modificar el ensamblador.

**Corrección:** implementar un formato de objeto y un enlazador (sección 12.6).

#### A2. El parámetro `base` del cargador es engañoso

**Evidencia:** `cargar_programa(hex, base)` copia en `base` y fija `PC = base`, pero
las direcciones del binario siguen siendo absolutas a `0x1000`.

**Por qué importa:** cargar en otra base produce un programa incorrecto sin ningún
error. Es una trampa de API.

**Corrección:** eliminar el parámetro o hacer que el ensamblador genere
relocalizaciones y el cargador las aplique.

#### A3. Inconsistencia `SUB` vs `DIV`/`MOD`

**Evidencia:** `SUB` calcula `NOS - TOS`; `DIV` calcula `TOS // NOS`; `MOD` calcula
`TOS % NOS`.

**Por qué importa:** no es un error funcional (las macros lo compensan), pero es una
falta de ortogonalidad que confunde. Un diseñador de ISA debería elegir una
convención y documentarla.

**Corrección:** cambiar `DIV`/`MOD` a `NOS op TOS` (y ajustar macros y pruebas), o
documentar la convención con un diagrama de pila en la especificación.

#### A4. El evaluador de expresiones usa semántica de Python

**Evidencia:** `//`, `%`, `**` y los enteros de precisión arbitraria son de Python,
no de un ensamblador. `PUSH 1//0` lanza `ZeroDivisionError` y muestra una traza, no
un `ErrorEnsamblador`. `PUSH 2**100000000` puede consumir memoria/tiempo.

**Por qué importa:** los diagnósticos deben ser controlados; una traza de Python no
es aceptable en una entrega. Además, la semántica de `%` con negativos puede
diferir de la de la CPU.

**Corrección:** envolver la evaluación en `try/except`, limitar el tamaño de los
enteros y la exponenciación, y documentar la semántica. O implementar un evaluador
propio con precedencia C.

#### A5. `.EQU` duplicado no se detecta

**Evidencia:** `self.equs[a[0]] = a[1]` sobrescribe sin comprobar. Un `.EQU X, 1`
seguido de `.EQU X, 2` se acepta y usa el último.

**Por qué importa:** una redefinición silenciosa puede ocultar errores. Las etiquetas
sí se validan contra duplicados; las constantes no.

**Corrección:** comprobar duplicados y colisiones con `simbolos`.

#### A6. Excepciones no controladas en `.INCLUDE` y `.DOUBLE`

**Evidencia:** `_leer()` usa `open()` sin `try`; un `.INCLUDE` inexistente lanza
`FileNotFoundError`. `.DOUBLE` con un símbolo lanza `ValueError`.

**Por qué importa:** el usuario ve una traza en lugar de un mensaje con archivo y
línea.

**Corrección:** capturar `OSError`/`ValueError` y convertirlas en
`ErrorEnsamblador`.

#### A7. Macros recursivas sin límite

**Evidencia:** `.MACRO M` con `M` dentro del cuerpo y luego `M` produce
`RecursionError` de Python (probado).

**Por qué importa:** es un *denial of service* trivial y un diagnóstico pobre.

**Corrección:** llevar una pila de macros activas y un límite de profundidad, como
el preprocesador.

#### A8. `.INCLUDE` incluye una sola vez

**Evidencia:** `self.incluidos` evita procesar dos veces el mismo archivo.

**Por qué importa:** es una semántica distinta de C; si un archivo se incluye dos
veces a propósito (por ejemplo, para emitir datos dos veces), no funciona. No es
necesariamente un error, pero debe documentarse.

**Corrección:** decidir la política y documentarla; si se quiere C-like, no usar el
set y confiar en las guardas.

#### A9. Alineación y acceso a palabras

**Evidencia:** después de una instrucción de 9 bytes, una etiqueta de datos puede
quedar en una dirección no múltiplo de 8 (ejemplo: `r = 0x101D`). El emulador lee 8
bytes sin exigir alineación.

**Por qué importa:** en una CPU real, un acceso desalineado puede ser lento o
prohibido. El modelo de DUOX lo permite, pero el ensamblador debería ofrecer
`.ALIGN`.

**Corrección:** añadir `.ALIGN 8` y usarlo antes de datos.

#### A10. `.DOUBLE` solo acepta literales

**Evidencia:** `struct.pack(">d", float(t))`; si `t` es un símbolo o una expresión,
falla.

**Por qué importa:** no se puede escribir `.DOUBLE PI` con `PI` definido por
`.EQU`. Es una limitación de expresividad.

**Corrección:** evaluar la expresión y luego convertir a float.

#### A11. `PRINTS` y UTF-8

**Evidencia:** `_cadena()` decodifica con `unicode_escape`; `PRINTS` emite
`ord(c)` por carácter; `OUT` escribe `chr(TOS & 0xFF)`. Un carácter no ASCII se
trunca.

**Por qué importa:** el soporte de cadenas es limitado; para ASCII funciona.

**Corrección:** documentar ASCII o implementar una codificación UTF-8 real.

#### A12. `assert` para verificar tamaño

**Evidencia:** `assert len(b) == tam`.

**Por qué importa:** con `python -O`, los `assert` se eliminan y la verificación
desaparece.

**Corrección:** usar `if len(b) != tam: raise ErrorEnsamblador(...)`.

### 15.4. Problemas del enlazador-cargador

#### D1. No hay relocalización

Ya tratado en A1/A2. Es el problema conceptual más importante del inciso c.

#### D2. El cargador no valida el tamaño ni el solapamiento

**Evidencia:**

```python
self.ram[base:base + len(bytes_prog)] = bytes_prog
```

Si `len(bytes_prog)` excede el espacio disponible, Python extiende el `bytearray`
más allá de 65536; el emulador luego ignora las direcciones fuera de rango, pero la
RAM ya no representa el modelo. Tampoco se comprueba que el programa no invada
`0xF000`.

**Por qué importa:** un binario mal formado puede corromper el estado de la máquina
sin un diagnóstico claro.

**Corrección:** validar `len(bytes_prog) <= 0xF000 - base`, lanzar error y no
modificar la RAM si no cabe.

#### D3. `cargar_programa()` no reinicia `SP`/`BP`

**Evidencia:** `_reiniciar_nucleos()` guarda el estado actual de `SP`/`BP`; no los
restaura a `0xFFFF`. Si se carga un programa después de ejecutar otro, la pila puede
quedar en un estado inconsistente.

**Por qué importa:** la API no es idempotente; `main.py` funciona porque crea una
máquina nueva, pero un uso repetido falla.

**Corrección:** fijar `SP = BP = Global.STACK_TOP` al cargar.

#### D4. El cargador no inicializa `.bss` ni memoria de datos

**Evidencia:** el binario incluye `.VAR` como ceros, así que en la práctica se
inicializa. Pero si se separara `.bss`, habría que zero-fill.

**Por qué importa:** es un requisito de un cargador real.

**Corrección:** definir secciones y zero-fill.

#### D5. `LinkerLoader.py` no es un enlazador y no se puede importar

**Evidencia:** al importarlo:

```text
FileNotFoundError: [Errno 2] No such file or directory: 'resultLexer.txt'
```

Además, tiene los errores descritos en 12.5. No está integrado.

**Por qué importa:** si se presenta como «el enlazador», es una debilidad grave de
sustentación. Es mejor decir la verdad: hay un cargador absoluto funcional y un
esbozo incompleto.

**Corrección:** o se implementa un enlazador real, o se documenta explícitamente el
alcance y se renombra el esbozo a `legacy/`.

#### D6. Sin protección de memoria

**Evidencia:** el programa puede escribir en `0x0000` (vectores), `0x0100` (ISR),
`0x0200` (syscall) y en su propia pila. `LOCK` no protege.

**Por qué importa:** es una máquina académica sin MMU; está bien para el curso, pero
un programa malicioso puede romper el SO.

**Corrección:** validar direcciones en el emulador por zonas (lo hace parcialmente
`_direccion_valida`, pero no por permisos) o añadir una MMU simple.

#### D7. Sin punto de entrada simbólico

**Evidencia:** el cargador siempre arranca en `0x1000`; no hay `.ENTRY` ni
`_start`.

**Por qué importa:** un enlazador real debe poder elegir el punto de entrada.

**Corrección:** añadir `.ENTRY nombre` y pasar la dirección al cargador.

### 15.5. Problemas transversales y de cumplimiento

#### X1. El ensamblador actual no usa FLEX

**Evidencia:** `ensamblador.py` es Python artesanal; `LexerAssembler.py` (PLY) está
roto y no se usa. El enunciado pide FLEX (o alternativa lex.py) para el ensamblador.

**Por qué importa:** es la brecha de cumplimiento más seria del Taller 1. El
preprocesador y el lexer sí cumplen; el ensamblador y el enlazador no.

**Corrección:** reescribir el analizador de líneas del ensamblador con FLEX (o PLY
bien usado) y el enlazador con la misma tecnología, o justificar formalmente por qué
la implementación artesanal es aceptable (no es lo que pide el enunciado).

#### X2. Documentación desactualizada

**Evidencia:** 35 vs 38 keywords; README dice «Ensamblador (Python/PLY)»; el README
del lexer describe `TOKEN_OP_AMP` como si se emitiera; `pyproject.toml` declara un
entry point `lp02_duox:main` que no existe (no hay `__init__.py`).

**Por qué importa:** en una evaluación, la coherencia entre informe y código es
parte de la nota.

**Corrección:** revisar el README, generar tablas desde el código y corregir
`pyproject.toml` o eliminarlo.

#### X3. Cobertura de pruebas desigual

**Evidencia:** el preprocesador tiene 22 casos; el lexer solo un programa; el
ensamblador tiene ISA pero no expresiones/directivas; el cargador no tiene pruebas.

**Por qué importa:** un proyecto con pruebas demuestra madurez; la ausencia de
pruebas negativas oculta errores.

**Corrección:** añadir pruebas por módulo, incluyendo casos límite y *fuzzing*
básico.

#### X4. Dos implementaciones paralelas

**Evidencia:** `ensamblador.py` vs `LexerAssembler.py`; `cargador.py` vs
`LinkerLoader.py`.

**Por qué importa:** confunde al lector y al evaluador; el código legado puede
hacer pensar que el proyecto está más completo de lo que está.

**Corrección:** mover el legado a `legacy/` y documentar el estado.

#### X5. Rendimiento y memoria

**Evidencia:** el lexer imprime cada token; el preprocesador usa listas enlazadas;
el ensamblador usa `ast` y `re` por línea; el emulador imprime traza por ciclo si no
se silencia.

**Por qué importa:** para programas grandes (Brun con 10^5) el emulador necesita
silenciar la traza; el resto es aceptable.

**Corrección:** niveles de depuración, buffers de salida, estructuras hash.

### 15.6. Hoja de ruta de correcciones priorizada

| Prioridad | Problema | Esfuerzo | Impacto |
|---|---|---|---|
| Alta | Documentar que el ensamblador/enlazador no usan FLEX (X1) | bajo | cumplimiento |
| Alta | Corregir `&`/`TOKEN_OP_AMP` (L1) | bajo | correctitud |
| Alta | Corregir línea de `#include` (P6) | bajo | diagnósticos |
| Alta | Validar tamaño/base en el cargador (D2) | bajo | robustez |
| Alta | Capturar excepciones del ensamblador (A4, A6) | bajo | robustez |
| Media | `yylval`/`yylloc` y encabezado común (L8) | medio | Taller 2 |
| Media | Condición de inicio para cadenas/caracteres (L6, L7) | medio | diagnósticos |
| Media | Prescan y `#`/`##` (P1, P2) | medio | expresividad |
| Media | Formato de objeto y relocalización (A1, D1) | alto | inciso c |
| Baja | Unicode, BOM, columnas (L11) | medio | calidad |
| Baja | `.ALIGN`, `.ORG`, `.ENTRY` (A9, D7) | medio | ensamblador |
| Baja | Tabla hash de macros (P12) | bajo | rendimiento |

<div class="pagebreak"></div>

## 16. Problemas teóricos de fondo (para discutir en la evaluación)

Esta sección no enumera bugs concretos, sino **tensiones conceptuales** que un
jurado puede plantear. Se presentan como preguntas abiertas con argumentos a favor y
en contra.

### 16.1. ¿Es el preprocesador una buena idea?

**A favor:** reutilización, configuración, compatibilidad con ensamblador, menos
repetición. **En contra:** lenguaje textual no tipado, reglas sorprendentes, malos
diagnósticos, contaminación de nombres, dificultad de depuración. La industria ha
evolucionado hacia macros higiénicas (Rust), plantillas (C++) o generadores de
código. Para un SPL académico, el preprocesador es didáctico y cumple el enunciado;
para un lenguaje moderno, sería cuestionable.

**Argumento para examen:** el preprocesador es aceptable si se documentan sus
límites y se usan buenas prácticas (paréntesis, nombres únicos, guardas). No es
aceptable presentarlo como una fase semánticamente transparente.

### 16.2. ¿Puede un lexer resolver la ambigüedad de `&`?

No en general. `&` puede ser AND binario o dirección unaria; la diferencia depende
del contexto sintáctico. Un lexer puede emitir un token genérico y dejar que el
parser decida, o puede usar información del parser (como hace C con `typedef`). Lo
que no puede hacer es decidir solo con el carácter. Este es un ejemplo de que la
frontera léxico/sintáctico no siempre coincide con la intuición.

### 16.3. ¿Por qué no se pueden anidar comentarios?

Porque el lenguaje de los comentarios anidados no es regular: requiere contar la
profundidad. Un autómata finito no puede. Se puede simular con un contador en el
código de la acción, pero entonces se está usando memoria auxiliar, no un AFD puro.
En la práctica, muchos lenguajes prohíben comentarios anidados justamente por esto.

### 16.4. ¿Las macros deben pre-expandir argumentos?

En C sí (salvo `#`/`##`), para que la sustitución sea predecible. Sin prescan, una
macro puede capturar el contexto de forma inesperada. Pero el prescan también puede
expandir algo que el usuario quería mantener literal. La solución moderna es
tokenizar y aplicar reglas explícitas. El proyecto optó por no pre-expandir y
reescanear; es simple, pero hay que documentarlo.

### 16.5. ¿Por qué dos pasadas y no una?

Porque las referencias hacia adelante son inevitables. Una sola pasada requeriría
backpatching (reservar espacio y volver a escribir), lo que funciona si los tamaños
son fijos, pero es más complejo de explicar y de implementar. Dos pasadas separan
claramente **layout** (direcciones) de **emisión** (bytes). En arquitecturas con
instrucciones de tamaño variable, dos pasadas pueden no bastar (relajación de
saltos); se usan algoritmos iterativos.

### 16.6. ¿Qué diferencia hay entre ensamblador y enlazador?

El ensamblador traduce **un módulo** y resuelve sus símbolos internos. El enlazador
combina **varios módulos** y resuelve símbolos entre ellos, aplicando
relocalizaciones. Un ensamblador puede producir código absoluto (como este
proyecto), en cuyo caso no hay nada que enlazar; pero entonces no se está usando el
modelo completo de compilación separada.

### 16.7. ¿Por qué una máquina de pila?

Porque simplifica la generación de código y la evaluación de expresiones (RPN), y
reduce el número de registros que el compilador debe asignar. La desventaja es que
hay más instrucciones y menos optimización local. DUOX es una máquina académica
diseñada para enseñar; la pila es una elección pedagógica razonable.

### 16.8. ¿La inconsistencia `SUB`/`DIV` es un error?

Es una **falta de ortogonalidad**, no un error de implementación. Las operaciones
no conmutativas deberían seguir la misma convención. Si se documenta y se usan
macros que la encapsulan, el impacto es bajo; si no, es una fuente de bugs. En una
evaluación, decir «es inconsistente pero está documentado y compensado en las
macros» es una respuesta madura.

### 16.9. ¿Se puede comparar punto flotante con `==`?

En general no: `0.1 + 0.2 != 0.3` en binary64. La comparación correcta usa una
tolerancia o `FCMP` con cuidado. DUOX tiene `FCMP` que devuelve «sin orden» para
NaN, lo que es correcto según IEEE 754. El proyecto lo prueba con casos especiales;
es un punto fuerte.

### 16.10. ¿Qué tan importante es la recuperación de errores?

Mucho: un compilador que se detiene en el primer error es frustrante; uno que
genera cascadas es peor. La recuperación debe ser **local** y **sincronizada**
(hasta `;`, `}`, fin de línea). El lexer actual usa borrado de un carácter; el
preprocesador reporta y continúa. Para el Taller 2, el parser deberá implementar
recuperación en modo pánico.

### 16.11. ¿La seguridad es un problema en un compilador?

Sí, si procesa fuentes no confiables: desbordamientos de buffer, bucles infinitos
por macros, includes que salen del directorio (`../../etc/passwd`), expresiones que
consumen memoria. El proyecto tiene límites (MAX_PILA, MAX_COND, MAX_ANIDAR,
PP_MAX_TEXTO), lo cual es positivo, pero también tiene puntos débiles (macros
recursivas en el ensamblador, `**` sin límite, rutas de include sin sandbox).

<div class="pagebreak"></div>

## 17. Banco de preguntas para la evaluación

### 17.1. Preguntas conceptuales

**P1. Defina token, lexema, patrón y atributo.**
Token: categoría abstracta. Lexema: cadena concreta. Patrón: expresión regular que
describe los lexemas. Atributo: información asociada (valor, línea, tipo).

**P2. ¿Qué es maximal munch y cómo se relaciona con la prioridad de reglas?**
FLEX elige el lexema más largo; si hay empate, la regla que aparece primero. Ejemplo:
`==` gana a `=` por longitud; `if` gana a `ID` por orden (ambos miden 2).

**P3. ¿Por qué `ifx` es un identificador y no `if` + `x`?**
Porque el lexema `ifx` mide 3 y la regla de identificador lo reconoce completo;
maximal munch prefiere la coincidencia más larga.

**P4. ¿Para qué sirve una condición de inicio exclusiva?**
Para reconocer contextos especiales (comentarios, cadenas) sin que las reglas
normales se apliquen dentro. `%x COMMENT_ML` es el ejemplo del lexer.

**P5. ¿Por qué el lexer no puede validar paréntesis balanceados?**
Porque requeriría contar sin límite; los autómatas finitos no pueden. Es un lenguaje
libre de contexto, no regular.

**P6. ¿Cuál es la diferencia entre macro de objeto y macro con parámetros?**
La de objeto sustituye un nombre por texto; la de parámetros recibe argumentos y
sustituye parámetros formales. En C, el `(` debe seguir inmediatamente al nombre.

**P7. Explique el algoritmo de expansión de macros del proyecto.**
Identificador → buscar macro → si objeto, apilar cuerpo; si función, leer argumentos,
separar por comas de nivel 1, sustituir parámetros, apilar cuerpo; reescanear;
marcar activa para evitar recursión; al EOF, desempilar.

**P8. ¿Qué es un include guard y por qué funciona?**
`#ifndef NOMBRE / #define NOMBRE / ... / #endif`. La primera inclusión define la
macro; las siguientes ven `#ifndef` falso y no emiten el cuerpo.

**P9. ¿Cuál es la diferencia entre `#include "x"` y `#include <x>`?**
Las comillas buscan primero el directorio del archivo que incluye; los ángulos solo
los directorios de búsqueda (`-I`).

**P10. Explique las dos pasadas del ensamblador.**
Pasada 1: layout, direcciones, tabla de símbolos. Pasada 2: evaluar operandos y
emitir bytes. Resuelve referencias hacia adelante.

**P11. ¿Por qué `JMP fin` necesita dos pasadas?**
Porque `fin` puede estar después; en la pasada 1 se asigna su dirección y en la 2 se
emite el operando.

**P12. ¿Qué es una relocalización?**
Ajuste de una referencia cuando el módulo se carga en una dirección distinta de la
supuesta. Fórmula absoluta: `S + A`; PC-relativa: `S + A - P`.

**P13. ¿Cuál es la diferencia entre enlazador y cargador?**
El enlazador combina módulos y resuelve símbolos; el cargador copia el binario a
memoria e inicializa el estado.

**P14. ¿Qué diferencia hay entre carga absoluta y relocalizable?**
Absoluta: siempre en la misma dirección, sin ajustes. Relocalizable: el cargador
ajusta las direcciones al cargar.

**P15. ¿Por qué el proyecto no tiene un enlazador completo?**
Porque el ensamblador resuelve todo en una sola unidad absoluta; `.INCLUDE` es
textual y no hay archivos objeto, símbolos externos ni relocalizaciones.

**P16. Describa los registros de DUOX y las banderas.**
PC, SP, BP, TOS, NOS, PSW; banderas C, Z, N, V, I, LOCK, CORE_ID. `Z`/`N` en toda
operación; `C`/`V` en ADD/SUB.

**P17. ¿Cómo funciona una llamada a función en DUOX?**
`CALL` apila `PC+9` en la pila de memoria y salta; `RET` desapila y salta. `BP` y
`LOAD_OFF`/`STORE_OFF` permiten marcos.

**P18. ¿Cómo se invoca el FPU?**
Con `PUSH vector; INT`. `INT` apila PC+1 y PSW.I, salta al vector; el servicio
termina con `IRET`.

**P19. ¿Qué es IEEE 754?**
Estándar de punto flotante: signo, exponente sesgado, mantisa; reglas de redondeo y
valores especiales (inf, NaN, -0). DUOX usa binary64.

**P20. ¿Por qué `0.1 + 0.2 != 0.3`?**
Porque 0.1 y 0.2 no son representables exactamente en binary64; la suma redondeada
difiere de la representación de 0.3.

### 17.2. Preguntas de análisis de código

**P21. ¿Qué imprime el lexer para `ifx == 1`?**
`IDENTIFICADOR("ifx")`, `OP_IGUAL("==")`, `LIT_ENTERO_DEC("1")`.

**P22. ¿Qué imprime para `@asm_ADDX`?**
`ASM_ADD("@asm_ADD")` + `IDENTIFICADOR("X")`; es un problema (L2).

**P23. ¿Qué produce el preprocesador para `SQR(1+2)` con `#define SQR(x) x*x`?**
`1+2*1+2`, que evalúa 5, no 9. Es el problema de precedencia (P1).

**P24. ¿Qué produce `#define A B`, `#define B C`, `#define C 9`, `A`?**
`9`, por expansión en cadena y reescaneo.

**P25. ¿Qué produce `#define A A`, `A`?**
`A`, por supresión de recursión.

**P26. Calcule las direcciones de:**
```asm
PUSH 7
PUSH 5
ADD
STORE r
HALT
.VAR r
```
`PUSH 7` en 0x1000, `PUSH 5` en 0x1009, `ADD` en 0x1012, `STORE r` en 0x1013,
`HALT` en 0x101C, `r` en 0x101D. Total 37 bytes.

**P27. Codifique `PUSH 7`.**
`10 00 00 00 00 00 00 00 07`.

**P28. Codifique `STORE r` con `r = 0x101D`.**
`15 00 00 00 00 00 00 10 1D`.

**P29. ¿Qué hace `PUSH 2; PUSH 84; DIV; HALT`?**
TOS=84, NOS=2; `DIV` calcula `TOS // NOS = 42`.

**P30. ¿Qué hace `PUSH 20; PUSH 7; SUB; HALT`?**
TOS=7, NOS=20; `SUB` calcula `NOS - TOS = 13`.

**P31. Encuentre tres errores en `LexerAssembler.py`.**
(a) falta coma en la tupla de tokens; (b) `t_STORE_OFF` y `t_LOAD_IMM` usan el regex
de `LOAD`; (c) `HALT` se declara como `HLT`; (d) etiquetas con `[a-zA-z]`; (e)
contador de PC inconsistente.

**P32. Encuentre tres problemas en `LinkerLoader.py`.**
(a) se ejecuta al importar y abre archivos; (b) asume etiquetas de una letra; (c)
`dirStart=2000` decimal; (d) no hay relocalización; (e) no está integrado.

**P33. ¿Qué pasa si se carga el programa en 0x2000?**
Los saltos y accesos siguen apuntando a 0x1000; el programa falla. No hay
relocalización.

**P34. ¿Qué pasa si el binario mide más de 0xF000 bytes?**
El cargador lo copia (posiblemente extendiendo el bytearray) y puede invadir la pila
o los vectores; no hay validación.

### 17.3. Preguntas de diseño

**P35. Diseñe un formato de objeto para DUOX.**
Encabezado, `.text`, `.data`, `.bss`, tabla de símbolos (nombre, offset, global),
tabla de relocalizaciones (offset, tipo, símbolo, addend), entry point.

**P36. Diseñe el algoritmo de un enlazador de dos módulos.**
Leer objetos, hacer el layout, fusionar secciones, construir tabla global, resolver símbolos,
aplicar relocaciones, emitir binario y mapa.

**P37. ¿Cómo añadiría `#if` al preprocesador?**
Pila de condiciones con `activo`, `tomado`; evaluador de expresiones enteras;
`#elif` solo activa si ninguna rama anterior se tomó; `#else` al final.

**P38. ¿Cómo añadiría `yylval` al lexer?**
`%union`, `%token <tipo>`, en la acción convertir `yytext` y asignar `yylval`; para
cadenas, copiar memoria; para posiciones, `yylloc`.

**P39. ¿Cómo probaría el lexer?**
Casos positivos por categoría, casos negativos (comillas, comentarios, números
inválidos), *fuzzing* con cadenas aleatorias, comparación con un lexer de
referencia, cobertura.

**P40. ¿Cómo probaría el cargador?**
Programa mínimo, programa en el límite, programa demasiado grande, base distinta,
hex inválido, solapamiento con pila, programa que escribe en vectores.

### 17.4. Ejercicios resueltos

**Ejercicio 1. Expansión de macros.**
Dado:

```c
#define A 2
#define B A + 1
#define F(x) x * B
F(A + 3)
```

Sustitución: `A + 3 * B`; reescaneo: `2 + 3 * 2 + 1`; evaluación: `2 + 6 + 1 = 9`.
Si se quisiera `(2+3) * (2+1) = 15`, habría que parentizar: `#define F(x) (x) * (B)`.

**Ejercicio 2. Tabla de símbolos.**
```asm
inicio: PUSH 1
        JMP fin
        PUSH 2
fin:    HALT
        .VAR x
```
Direcciones: `inicio=1000`; `PUSH 1` 1000–1008; `JMP fin` 1009–1011; `PUSH 2`
1012–101A; `fin=101B`; `HALT` 101B; `x=101C`. (El `JMP` ocupa 9 bytes; `PUSH 2`
empieza en 0x1012, no en 0x101B.)

**Ejercicio 3. Codificación.**
`JMP 0x101B` → `20 00 00 00 00 00 00 10 1B`.

**Ejercicio 4. Encontrar el bug.**
En `SUB` vs `DIV`, si se escribe `LOAD a; LOAD b; DIV` esperando `a/b`, se obtiene
`b/a`. La macro `DIVM` lo evita cargando `b` primero.

**Ejercicio 5. Diseñar una prueba.**
Para el preprocesador: `#define F(a,b) a+b`, `F(1,2)` → `1+2`; `F(1)` → error de
aridad; `F(1,2,3)` → error; `F((1,2),3)` → argumentos anidados; `F("a,b",2)` → coma
dentro de cadena.

<div class="pagebreak"></div>

## 18. Glosario

| Término | Definición |
|---|---|
| **AFD** | Autómata finito determinista; un estado y una transición por símbolo. |
| **AFN** | Autómata finito no determinista; puede tener varias transiciones y épsilon. |
| **Alfabeto** | Conjunto finito de símbolos. |
| **AST** | Árbol de sintaxis abstracta; representación jerárquica del programa. |
| **Backpatching** | Técnica de reservar espacio y rellenar direcciones después. |
| **Cargador** | Programa que copia un binario a memoria y transfiere el control. |
| **Clausura de Kleene** | `r*`: cero o más repeticiones. |
| **Compilador** | Traductor de alto nivel a bajo nivel. |
| **Contador de localización** | Dirección actual durante el ensamblado. |
| **Directiva** | Instrucción para el ensamblador o preprocesador, no para la CPU. |
| **DFA** | *Deterministic Finite Automaton*; sinónimo de AFD. |
| **Enlazador** | Combina módulos objeto y resuelve símbolos/relocalizaciones. |
| **Ensamblador** | Traduce mnemónicos a código máquina. |
| **EOF** | *End of file*; fin de entrada. |
| **Expresión regular** | Descripción formal de un lenguaje regular. |
| **FLEX** | Generador de analizadores léxicos a partir de expresiones regulares. |
| **FPU** | Unidad de punto flotante; en DUOX es emulada por interrupciones. |
| **IEEE 754** | Estándar de representación y aritmética de punto flotante. |
| **Include guard** | Macro que evita la doble inclusión de un archivo. |
| **Lexema** | Cadena concreta que corresponde a un token. |
| **Lexer** | Analizador léxico; convierte caracteres en tokens. |
| **Macro** | Regla de sustitución textual o de ensamblador. |
| **Maximal munch** | Regla de elegir la coincidencia más larga. |
| **Mnemónico** | Nombre legible de una instrucción (`ADD`, `PUSH`). |
| **Modelo de von Neumann** | Programa y datos en la misma memoria. |
| **Opcode** | Código numérico de una instrucción. |
| **Parser** | Analizador sintáctico; valida la gramática y construye el AST. |
| **Patrón** | Expresión regular asociada a un token. |
| **PC** | *Program Counter*; dirección de la siguiente instrucción. |
| **Pila** | Estructura LIFO; en DUOX hay pila de registros (TOS/NOS) y de memoria (SP). |
| **PLY** | Implementación de lex/yacc en Python. |
| **Preprocesador** | Traductor textual que resuelve directivas y macros antes del lexer. |
| **RPN** | Notación polaca inversa; operandos antes del operador. |
| **Relocalización** | Ajuste de direcciones al cargar o enlazar. |
| **SP** | *Stack Pointer*; tope de la pila de memoria. |
| **TDA** | Tipo de dato abstracto (struct). |
| **Token** | Unidad léxica abstracta. |
| **TOS/NOS** | Registros de tope y segundo de la pila de trabajo. |
| **Yacc/Bison** | Generador de analizadores sintácticos. |

<div class="pagebreak"></div>

## 19. Referencias y lecturas recomendadas

1. Aho, A. V.; Lam, M. S.; Sethi, R.; Ullman, J. D. *Compilers: Principles,
   Techniques, and Tools* (2.ª ed.). Pearson, 2006. Capítulos 1–3 (lexer, regex,
   autómatas), 4 (parser), 7 (generación de código).
2. Levine, J. *Flex & Bison: Text Processing Tools*. O'Reilly, 2009.
3. Flex Manual. https://github.com/westes/flex/blob/master/doc/flex.texi
4. GNU Bison Manual. https://www.gnu.org/software/bison/manual/
5. ISO/IEC 9899:2018 (C18), cláusula 6.10 (preprocesamiento).
6. IEEE 754-2019. *IEEE Standard for Floating-Point Arithmetic*.
7. Peña, R. *De Euclides a Java: Matemáticas discretas y algoritmos*. 2006.
8. Documentación del proyecto: `README.md`, `docs/ISA_CPU.md`,
   `docs/mapeo_ensamblador.md`, `preprocesador/README.md`,
   `AnalizadorLexico/README.md`, `src/lp02_duox/README.MD`.
9. Documentación de Python: `ast`, `struct`, `re`, `dataclasses`.
10. Documentación de WeasyPrint (solo para esta guía).

<div class="pagebreak"></div>

# Apéndices

## Apéndice A. Comandos y resultados esperados

### A.1. Preprocesador

```bash
cd preprocesador
make clean && make
make test
./pp pruebas/casos/basico.asm
```

Salida esperada de `basico.asm`:

```text
ancho = 4
area = ((4) * (3))
```

### A.2. Lexer

```bash
cd AnalizadorLexico
make clean && make
make test
./duoxc_lex test_programa.dx | tail -8
```

Salida esperada:

```text
=================================================================
  RESUMEN DEL ANÁLISIS LÉXICO
-----------------------------------------------------------------
  Tokens reconocidos correctamente : 760
  Líneas procesadas               : 274
  Errores léxicos detectados      : 0
=================================================================
```

### A.3. Ensamblador y emulador

```bash
cd src/lp02_duox
python3 pruebas/prueba_isa.py
python3 ejecutar.py asm/heron.asm
python3 ejecutar.py asm/demo_fpu.asm
python3 pruebas/referencia.py
```

### A.4. Limpieza

```bash
cd preprocesador && make clean
cd ../AnalizadorLexico && make clean
rm -f src/lp02_duox/bin/suma.hex src/lp02_duox/bin/suma.lst
```

## Apéndice B. Checklist para la sustentación

**Teoría**

- [ ] Definir SPL, compilador, ensamblador, enlazador, cargador.
- [ ] Explicar las fases y la frontera léxico/sintáctico.
- [ ] Definir token, lexema, patrón, atributo.
- [ ] Explicar maximal munch y prioridad.
- [ ] Explicar regex → AFN → AFD.
- [ ] Explicar por qué un lexer no balancea paréntesis.
- [ ] Explicar macros objeto/función, prescan, recursión.
- [ ] Explicar includes, guardas y condicionales.
- [ ] Explicar dos pasadas y referencias hacia adelante.
- [ ] Explicar relocalización y diferencia enlazador/cargador.
- [ ] Describir DUOX: registros, ISA, formatos, memoria, FPU.

**Implementación**

- [ ] Mostrar la estructura de `pp.l` y la pila de fuentes.
- [ ] Explicar `macros.c` y la redefinición in situ.
- [ ] Mostrar la expansión de `basico.asm` y `anidado.asm`.
- [ ] Mostrar la condición `COMMENT_ML` del lexer.
- [ ] Mostrar la tabla de tokens y los 48 `@asm_*`.
- [ ] Mostrar el pipeline de `ensamblador.py`.
- [ ] Mostrar el listado y el `.hex` del programa mínimo.
- [ ] Mostrar el cargador y el mapa de memoria.

**Crítica**

- [ ] Reconocer que el ensamblador/enlazador no usan FLEX.
- [ ] Explicar el problema de `&`/`TOKEN_OP_AMP`.
- [ ] Explicar la precedencia de macros (`SQR(1+2)`).
- [ ] Explicar la falta de relocalización.
- [ ] Explicar los errores de `LexerAssembler.py` y `LinkerLoader.py`.
- [ ] Proponer un formato de objeto y un enlazador.
- [ ] Proponer pruebas que faltan.

## Apéndice C. Tabla rápida de instrucciones DUOX

| Opcode | Mnemónico | Formato | Semántica breve |
|---|---|---|---|
| 00 | NOP | 0 | nada |
| 01 | ADD | 0 | TOS ← TOS + NOS |
| 02 | SUB | 0 | TOS ← NOS − TOS |
| 03 | MUL | 0 | TOS ← TOS × NOS |
| 04 | DIV | 0 | TOS ← TOS // NOS |
| 05 | MOD | 0 | TOS ← TOS % NOS |
| 06 | AND | 0 | TOS ← TOS & NOS |
| 07 | OR | 0 | TOS ← TOS &#124; NOS |
| 08 | XOR | 0 | TOS ← TOS ^ NOS |
| 09 | NOT | 0 | TOS ← ~TOS |
| 0A | SHL | 0 | TOS ← NOS << TOS |
| 0B | SHR | 0 | TOS ← NOS >> TOS |
| 10 | PUSH imm | 1 | NOS ← TOS; TOS ← imm |
| 11 | POP | 0 | TOS ← NOS |
| 12 | DUP | 0 | NOS ← TOS |
| 13 | SWAP | 0 | TOS ↔ NOS |
| 14 | LOAD dir | 1 | TOS ← MEM[dir] |
| 15 | STORE dir | 1 | MEM[dir] ← TOS |
| 16 | LOAD_OFF | 0 | TOS ← MEM[BP + off] |
| 17 | STORE_OFF | 0 | MEM[BP + off] ← valor |
| 18 | LOAD_IMM imm | 1 | TOS ← imm |
| 20 | JMP dir | 1 | PC ← dir |
| 21 | JZ dir | 1 | salta si Z=1 |
| 22 | JNZ dir | 1 | salta si Z=0 |
| 23 | JGT dir | 1 | salta si Z=0 y N=V |
| 24 | JLT dir | 1 | salta si N≠V |
| 25 | CALL dir | 1 | apila PC+9; salta |
| 26 | RET | 0 | PC ← pila |
| 27 | HALT | 0 | detiene núcleo |
| 30 | GET_CORE | 0 | empuja CORE_ID |
| 31 | LOCK | 0 | LOCK ← 1 |
| 32 | UNLOCK | 0 | LOCK ← 0 |
| 33 | CORE_START dir | 1 | arranca núcleo 1 |
| 34 | CORE_YIELD | 0 | cede turno |
| 40 | IN_PORT | 0 | lee puerto |
| 41 | OUT_PORT | 0 | escribe puerto |
| 42 | NET_SEND | 0 | envía paquete |
| 43 | NET_RECV | 0 | recibe paquete |
| 44 | NET_STAT | 0 | bytes pendientes |
| 45 | OUT | 0 | consola |
| 50 | CACHE_FLUSH | 0 | sin efecto |
| 51 | MEM_COPY | 2 | copia palabras |
| 52 | SET_FLAGS | 0 | actualiza PSW |
| 53 | GET_FLAGS | 0 | empuja PSW |
| 54 | INT | 0 | interrupción software |
| 55 | IRET | 0 | retorno de interrupción |
| 56 | EI | 0 | habilita interrupciones |
| 57 | DI | 0 | deshabilita interrupciones |

## Apéndice D. Nota sobre el estado del repositorio

El conflicto de Git se resolvió así:

```bash
git branch backup/main-antes-rebase 30eafb6
git rebase origin/main
# conflicto en preprocesador/src/pp.l
git checkout --ours preprocesador/src/pp.l
git add preprocesador/src/pp.l
git rebase --continue
git push origin main
```

Resultado:

- `main` local y remoto coinciden;
- el commit `tarea 33` quedó encima de los commits remotos;
- la rama de respaldo `backup/main-antes-rebase` conserva el estado anterior;
- el árbol de trabajo quedó limpio;
- el preprocesador y el lexer compilan y pasan sus pruebas.

> **Recomendación:** no borrar la rama de respaldo hasta verificar que todo el
> proyecto (incluida la tarea 29 y la tarea 33) funciona como se espera.

---

*Fin de la guía. Si algo de este documento no coincide con el código, la fuente de
verdad es el repositorio; la guía está pensada para estudiar y para detectar
precisamente ese tipo de desajustes.*
