# Compilador DUOXC — Taller #02
## Análisis sintáctico, análisis semántico y generación de código para la máquina DUOX / DUOS
### Grupo F — LP02-DUOX

El compilador traduce programas escritos en **DUOXC** (el lenguaje cuyo léxico se definió en el
Taller #01, `AnalizadorLexico/duoxc.l`) a **ensamblador de la máquina DUOX**. Ese ensamblador lo
procesa el ensamblador del proyecto (`src/lp02_duox/ensamblador.py`), el cargador lo monta en
`0x1000` y el **emulador DUOS** lo ejecuta. No basta con verificar que el programa esté bien
escrito: cada construcción del lenguaje tiene su **acción semántica**, que la traduce a
instrucciones nativas que hacen lo que el programador escribió.

Está construido con **PLY** (`lex.py` + `yacc.py`), el equivalente en Python de FLEX + YACC/Bison,
incluido en `src/lp02_duox/ply` (el mismo que usa el ensamblador). No necesita instalar nada:
solo Python 3.

```
 fuente.dx
    │  lexico.py      análisis léxico (PLY lex, mismos tokens que duoxc.l)
    ▼
 tokens
    │  sintactico.py  análisis sintáctico LALR(1) (PLY yacc); las acciones semánticas
    ▼                 de cada regla construyen el árbol de sintaxis abstracta
 AST  (arbol.py)
    │  semantico.py   tabla de símbolos, ámbitos, tipos, conversiones, constantes,
    ▼                 marcos de activación, errores semánticos
 AST decorado
    │  generador.py   esquema de traducción dirigido por la sintaxis → ensamblador DUOX
    ▼
 fuente.asm ──► ensamblador.py ──► fuente.hex / fuente.lst ──► cargador (0x1000) ──► emulador DUOS
```

---

## 1. Uso rápido

```bash
cd compilador

# compilar y ejecutar
python3 duoxc.py ejemplos/02_control.dx -r

# compilar solamente (genera ejemplos/02_control.asm, .hex y .lst)
python3 duoxc.py ejemplos/02_control.dx

# programa que lee datos con input()
python3 duoxc.py ejemplos/07_entrada.dx -r --entrada "5 2.5 7 1 9 4 3"

# ver cada fase
python3 duoxc.py ejemplos/06_tda.dx --tokens     # tokens
python3 duoxc.py ejemplos/06_tda.dx --ast        # árbol sintáctico decorado con tipos
python3 duoxc.py ejemplos/06_tda.dx --tabla      # tabla de símbolos y marcos

# batería de pruebas (23 casos)
python3 pruebas/ejecutar_pruebas.py
```

En Windows se usa `py` en lugar de `python3`. Otras opciones: `-o salida.asm`, `-q` (solo la salida
del programa), `--pp` (pasa primero el fuente por el preprocesador FLEX del Taller #01, si está
compilado) y `--gramatica` (escribe `parser.out` con la tabla LALR de PLY).

Códigos de salida: `0` bien, `1` error léxico o sintáctico, `2` error semántico, `3` error de
ensamblado, `4` el programa terminó por un error en tiempo de ejecución.

---

## 2. Archivos

| Archivo | Fase | Contenido |
|---|---|---|
| `lexico.py` | Léxico | Traducción a PLY de `duoxc.l`: 35 palabras reservadas, literales (dec, hex, bin, float, char, cadena con escapes), operadores, comentarios y los 48 mnemónicos `@asm_…` |
| `sintactico.py` | Sintáctico | Gramática LALR(1) (sin conflictos), precedencia de operadores, recuperación de errores. Cada regla `p_*` es una acción semántica que construye el AST |
| `arbol.py` | AST | Clases de los nodos y volcado del árbol (`--ast`) |
| `semantico.py` | Semántico | Tipos, tabla de símbolos por ámbitos, verificación de tipos, plegado de constantes, marcos de activación |
| `generador.py` | Código | Traducción a ensamblador DUOX y rutinas de soporte en tiempo de ejecución |
| `duoxc.py` | Driver | Línea de comandos: compila, ensambla, carga y ejecuta |
| `ejemplos/` | | 10 programas que cubren todo el lenguaje |
| `pruebas/` | | Salidas esperadas, casos de error de compilación y de ejecución, y el script que los corre |

---

## 3. El lenguaje DUOXC

Imperativo, con tipos estáticos, estructuras de secuencia, selección e iteración, tipos de datos
abstractos (`struct`), arreglos, matrices, punteros, memoria dinámica y aritmética de punto
flotante IEEE 754 de 64 bits.

### 3.1 Tipos

| Tipo | Representación en la máquina |
|---|---|
| `int` | entero con signo de 64 bits (complemento a dos) |
| `float` | IEEE 754 binary64; las operaciones las hace el FPU de `fpu.asm` |
| `char` | código del carácter (0–255) en una palabra |
| `bool` | 0 o 1 |
| `string` | dirección de una cadena constante (8 caracteres por palabra, termina en 0) |
| `T*` | dirección de memoria; `null` es 0 |
| `struct S { … };` | TDA: campos consecutivos (una palabra por escalar) |
| `array T v[n]` | `n` elementos consecutivos |
| `matrix T m[f][c]` | arreglo de `f` filas de `c` elementos (por filas) |

### 3.2 Programa

```
DUOX::N = 10;                       // constante de ámbito (se evalúa al compilar)
struct Punto { float x; float y; }; // tipo de dato abstracto
int contador = 0;                   // variable global (se inicializa antes de main)

func nombre(int a, Punto p, array int v[DUOX::N]) : float { ... return x; }
proc nombre(...) { ... }            // procedimiento: sin valor de retorno
interrupt proc isr() { ... }        // manejador de interrupción (termina con IRET)
proc main() { ... }                 // punto de entrada obligatorio
```

* Escalares y structs se pasan **por valor**; `array` y `matrix` se pasan **por referencia**.
* Las funciones pueden ser recursivas (también de forma mutua) y se pueden usar antes de
  definirse.

### 3.3 Sentencias

```
int x = 5;            float y;            array int v[3] = {1, 2, 3};
x = e;   x += e;   x -= e;   x *= e;   x /= e;   x %= e;
v[i] = e;   m[i][j] = e;   p.campo = e;   q->campo = e;   *p = e;

if cond do ... elif cond do ... else ... fi
while cond do ... done
for i in range(n) do ... done            // también range(a, b) y range(a, b, paso)
for x in arreglo do ... done             // recorre los elementos (o las filas de una matrix)
break;   continue;   return e;   return;   halt;

print(e1, e2, ...);   println(e1, ...);   // cualquier escalar o cadena
x = input();                                // lee int, char o float según la variable
p = new Punto;   free(p);
asm { @asm_PUSH 6  @asm_PUSH 7  @asm_MUL  @asm_STORE global }
```

### 3.4 Expresiones y precedencia (de menor a mayor)

| Nivel | Operadores | Asociatividad |
|---|---|---|
| 1 | `or` `\|\|` | izquierda |
| 2 | `and` `&&` | izquierda |
| 3 | `not` | derecha |
| 4 | `==` `!=` `<` `>` `<=` `>=` | no asociativos |
| 5 | `\|` | izquierda |
| 6 | `^` | izquierda |
| 7 | `&` | izquierda |
| 8 | `<<` `>>` | izquierda |
| 9 | `+` `-` | izquierda |
| 10 | `*` `/` `%` | izquierda |
| 11 | `-` `+` `~` `!` `&` (dirección) `*` (desreferencia), unarios | derecha |
| 12 | `**` | derecha |
| 13 | `[ ]` `.` `->` llamada | izquierda |

`&&`/`and` y `||`/`or` evalúan en **cortocircuito**. `/` y `%` entre enteros truncan hacia cero,
como en C. `>>` es desplazamiento aritmético (conserva el signo).

Funciones predefinidas: `sqrt`, `sin`, `cos`, `tan`, `exp`, `ln` (`log`), `pow`, `floor`
(float → float, con la librería `mate.inc`), `abs` (int o float), `len(arreglo)`,
`sizeof(Tipo)` (en bytes) y las conversiones `int(e)`, `float(e)`, `char(e)`, `bool(e)`.

---

## 4. Gramática (análisis sintáctico)

Gramática libre de contexto que reconoce `sintactico.py`, escrita con los lexemas en lugar de los
nombres de token. PLY construye con ella un analizador **LALR(1) sin conflictos**; la
precedencia de la tabla 3.4 resuelve la ambigüedad de `expr`.

```
programa       ::= decls_globales
decls_globales ::= decls_globales decl_global
               | ε
decl_global    ::= def_struct
               | def_funcion
               | decl_var
               | def_const
               | error ';'
def_const      ::= ID '::' ID '=' expr ';'
def_struct     ::= 'struct' ID '{' campos '}' ';'
               | 'struct' ID '{' campos '}'
campos         ::= campos campo
               | campo
campo          ::= tipo ID ';'
               | 'array' tipo ID dims ';'
tipo_base      ::= 'int'
               | 'float'
               | 'char'
               | 'bool'
               | 'string'
               | ID
tipo           ::= tipo_base
               | tipo '*'
tipo_ret       ::= tipo
               | 'void'
dims           ::= '[' expr ']'
               | '[' expr ']' '[' expr ']'
def_funcion    ::= 'func' ID '(' params ')' ':' tipo_ret bloque
               | 'proc' ID '(' params ')' bloque
               | 'interrupt' 'proc' ID '(' ')' bloque
params         ::= lista_params
               | ε
lista_params   ::= lista_params ',' param
               | param
param          ::= tipo ID
               | 'array' tipo ID dims
               | 'matrix' tipo ID dims
bloque         ::= '{' sentencias '}'
sentencias     ::= sentencias sentencia
               | ε
sentencia      ::= decl_var
               | si
               | mientras
               | para
               | imprimir
               | bloque_asm
               | bloque
               | error ';'
               | destino '=' expr ';'
               | destino '+=' expr ';'
               | destino '-=' expr ';'
               | destino '*=' expr ';'
               | destino '/=' expr ';'
               | destino '%=' expr ';'
               | postfija ';'
               | 'break' ';'
               | 'continue' ';'
               | 'halt' ';'
               | 'return' expr ';'
               | 'return' ';'
               | 'free' '(' expr ')' ';'
decl_var       ::= tipo ID ';'
               | tipo ID '=' expr ';'
               | 'array' tipo ID dims ';'
               | 'array' tipo ID dims '=' '{' lista_expr '}' ';'
               | 'matrix' tipo ID dims ';'
               | 'matrix' tipo ID dims '=' '{' lista_expr '}' ';'
destino        ::= postfija
               | '*' unaria
si             ::= 'if' expr 'do' sentencias ramas_elif rama_else 'fi'
ramas_elif     ::= ramas_elif 'elif' expr 'do' sentencias
               | ε
rama_else      ::= 'else' sentencias
               | ε
mientras       ::= 'while' expr 'do' sentencias 'done'
para           ::= 'for' ID 'in' expr 'do' sentencias 'done'
imprimir       ::= 'print' '(' args ')' ';'
               | 'println' '(' args ')' ';'
bloque_asm     ::= 'asm' '{' instrs_asm '}'
instrs_asm     ::= instrs_asm instr_asm
               | ε
instr_asm      ::= ASM_INSTR
               | ASM_INSTR operando_asm
               | ASM_INSTR operando_asm ',' operando_asm
operando_asm   ::= LIT_INT
               | LIT_HEX
               | LIT_BIN
               | LIT_CHAR
               | '-' LIT_INT
               | ID
               | ID '::' ID
expr           ::= expr 'or' expr
               | expr '||' expr
               | expr 'and' expr
               | expr '&&' expr
               | expr '==' expr
               | expr '!=' expr
               | expr '<' expr
               | expr '>' expr
               | expr '<=' expr
               | expr '>=' expr
               | expr '|' expr
               | expr '^' expr
               | expr '&' expr
               | expr '<<' expr
               | expr '>>' expr
               | expr '+' expr
               | expr '-' expr
               | expr '*' expr
               | expr '/' expr
               | expr '%' expr
               | 'not' expr
               | unaria
unaria         ::= '-' unaria
               | '+' unaria
               | '~' unaria
               | '!' unaria
               | '&' unaria
               | '*' unaria
               | potencia
potencia       ::= postfija '**' unaria
               | postfija
postfija       ::= primaria
               | postfija '[' expr ']'
               | postfija '.' ID
               | postfija '->' ID
               | ID '(' args ')'
args           ::= lista_expr
               | ε
lista_expr     ::= lista_expr ',' expr
               | expr
primaria       ::= ID
               | ID '::' ID
               | '(' expr ')'
               | LIT_INT
               | LIT_HEX
               | LIT_BIN
               | LIT_FLOAT
               | LIT_CHAR
               | LIT_STR
               | 'true'
               | 'false'
               | 'null'
               | 'input' '(' ')'
               | 'new' tipo_base
               | 'sizeof' '(' tipo ')'
               | 'int' '(' expr ')'
               | 'float' '(' expr ')'
               | 'char' '(' expr ')'
               | 'bool' '(' expr ')'
```

Las reglas `error ';'` implementan la **recuperación de errores**: el analizador informa el
error, descarta tokens hasta el siguiente `;` y sigue, para reportar varios errores en una
sola compilación. Cuando el token inesperado está en una línea posterior al anterior, el mensaje
sugiere que falta un `;`.

---

## 5. Acciones semánticas

### 5.1 En el analizador sintáctico: construcción del AST

Igual que `$$ = …` en YACC, cada regla construye su nodo cuando se reduce. Por ejemplo:

```python
def p_mientras(self, p):
    "mientras : KW_WHILE expr KW_DO sentencias KW_DONE"
    p[0] = A.Mientras(p[2], p[4], linea=p.lineno(1))

def p_postfija_indice(self, p):
    "postfija : postfija OP_LBRACKET expr OP_RBRACKET"
    p[0] = A.Indice(p[1], p[3], linea=p.lineno(2))
```

### 5.2 En el análisis semántico: tabla de símbolos y tipos

`semantico.py` recorre el AST en cinco pasadas: nombres de los `struct` (para admitir punteros
a structs que se definen después, como `Nodo* sig`), campos de los structs, constantes `::` y
firmas de funciones (para admitir llamadas antes de la definición y recursión mutua), variables
globales y, por último, los cuerpos de las funciones. Verifica, entre otras cosas:

* variables, funciones, tipos, campos y constantes declarados; nada declarado dos veces en el
  mismo ámbito; los bloques `if`/`while`/`for` abren ámbitos nuevos;
* tipos de cada operador, de cada asignación, de cada argumento y de cada `return`;
  conversión implícita `int → float` (se inserta un nodo `Conversion` en el AST); un `float`
  no se asigna a `int` sin `int(...)`;
* número de argumentos; los `array` se pasan solo como `array` del mismo tipo y tamaño;
* `break` y `continue` solo dentro de un ciclo; `return` con valor solo en `func`;
* `.` sobre structs y `->` sobre punteros a struct; `*` sobre punteros; `&` sobre variables;
* tamaños de arreglos constantes y positivos; índices constantes dentro del rango;
* operandos de las instrucciones `@asm_` según su formato en el ISA (ninguno, inmediato,
  dirección, o dos direcciones para `MEM_COPY`);
* existencia de `proc main()` y aviso si una `func` puede terminar sin `return`.

También **pliega las constantes** (`2 ** 10`, `DUOX::N * 2`, `-5`…) y asigna a cada parámetro,
variable local y variable oculta de los ciclos su posición dentro del **marco de activación** de
su función. Un error no produce mensajes en cascada: la expresión toma un tipo `error` que es
compatible con todo.

### 5.3 En la generación de código: esquema de traducción

Cada nodo tiene su traducción a instrucciones nativas de DUOX. Las principales:

| Construcción | Traducción |
|---|---|
| `a + b` (int) | carga `a` y `b` en `NOS`/`TOS`, `ADD`, `STORE` al temporal o destino. También `SUB MUL AND OR XOR SHL` nativas |
| `a / b`, `a % b` (int) | rutina `dx_rt_divs`/`dx_rt_mods`: signo y magnitud, `DIV`/`MOD` sin signo; error si `b = 0` |
| `a + b` (float) | `FA ← a`, `FB ← b`, `PUSH V_FADD`, `INT`, `LOAD FR` (FPU IEEE 754) |
| `a < b` (int) | `a - b` con `SUB` y salto `JLT`/`JGT`/`JZ` según las banderas `N`, `V`, `Z` (comparación con signo) |
| `a < b` (float) | `INT V_FCMP` y salto según `FR` (0 igual, 1 menor, 2 mayor, 3 sin orden) |
| `c1 && c2` | cortocircuito: si `c1` es falsa, salta sin evaluar `c2` |
| `if/elif/else` | una etiqueta por rama; la condición salta a la siguiente rama si es falsa |
| `while` | etiqueta de inicio, condición que sale si es falsa, cuerpo, `JMP` al inicio |
| `for i in range(a, b, k)` | `i ← a`, límite evaluado una vez, `JLT`/`JGT` según el signo de `k`, `i += k` |
| `for x in v` | índice oculto, dirección del arreglo evaluada una vez, copia `v[idx]` a `x` |
| `v[i]` | verifica `0 ≤ i < n`; dirección = base + `i`·tamaño; acceso indirecto |
| `p->c`, `*p` | verifica `p ≠ null`; acceso indirecto a `p + desplazamiento` |
| llamada `f(a, b)` | evalúa los argumentos, los copia al marco de `f`, `CALL dx_f_f`, resultado en `dx_RV` |
| `new T` / `free(p)` | rutinas `dx_rt_new` (primer ajuste en lista libre, si no, montículo) y `dx_rt_free` |
| `print(x)` | según el tipo: `dx_rt_print_int`, `INT V_FPRINT`, `OUT`, `true`/`false`, `dx_rt_print_str` |
| `x = input()` | `PUSH 0xD0`, `IN_PORT` (0xD1 para float, 0xD2 para char) |
| `asm { … }` | cada `@asm_X op` se emite tal cual como `X op` |

Ejemplo: esta función no es recursiva, así que su marco es estático y cada variable se lee y
escribe con un `LOAD`/`STORE` directo:

```
func suma_hasta(int n) : int {        dx_f_suma_hasta:
    int s = 0;                            PUSH 0
                                          STORE dx_m_suma_hasta+16
    while n > 0 do                    dx_while1:
                                          LOAD dx_m_suma_hasta+8
                                          PUSH 0
                                          SUB
                                          JLT dx_done2
                                          JZ dx_done2
        s += n;                           LOAD dx_m_suma_hasta+16
                                          LOAD dx_m_suma_hasta+8
                                          ADD
                                          STORE dx_m_suma_hasta+16
        n -= 1;                           LOAD dx_m_suma_hasta+8
                                          PUSH 1
                                          SUB
                                          STORE dx_m_suma_hasta+8
    done                                  JMP dx_while1
                                      dx_done2:
    return s;                             LOAD dx_m_suma_hasta+16
}                                         STORE dx_RV
                                          JMP dx_fin_suma_hasta
                                      dx_fin_suma_hasta:
                                          RET
```

El `.asm` generado lleva como comentario cada línea del fuente antes de su traducción.

---

## 6. Modelo de ejecución

### 6.1 Memoria

```
0x0000 ┌──────────────────────────────┐
       │ vectores de interrupción     │  0-1 mini-SO, 2-7 mate.inc, 8-15 usuario, 16-29 FPU
0x1000 ├──────────────────────────────┤
       │ código generado              │  arranque, funciones, rutinas de soporte
       │ datos: globales, cadenas,    │
       │ marcos estáticos             │
       │ mate.inc / fpu.asm (si hay   │  solo si el programa usa float
       │ punto flotante)              │
       ├──────────────────────────────┤ dx_fin_programa
       │ pila de marcos  ↓ crece      │  funciones recursivas (dx_FP, dx_SPS)
       │                              │
       │ montículo       ↑ crece      │  new / free (dx_HEAP, lista libre dx_LIBRE)
0xF000 ├──────────────────────────────┤
       │ pila de hardware             │  direcciones de retorno de CALL / INT
0xFFFF └──────────────────────────────┘
```

### 6.2 Evaluación de expresiones

La máquina solo tiene dos registros de trabajo (`TOS`, `NOS`), así que las expresiones se
evalúan "de memoria a memoria": cada subexpresión deja su valor en un **temporal** del marco de
la función y la operación siguiente lo vuelve a cargar. Las constantes se emiten como inmediatos
(`PUSH`) y las variables simples se usan directamente, sin copiarlas.

### 6.3 Acceso indirecto a memoria

El ISA solo tiene `LOAD dir`/`STORE dir` con la dirección fija en la instrucción. Para los
arreglos, los campos por puntero, la memoria dinámica y las variables de las funciones
recursivas hace falta acceder a una dirección calculada en tiempo de ejecución. Para eso se usan
`LOAD_OFF`/`STORE_OFF`, que acceden a `MEM[BP + desplazamiento]` tomando el desplazamiento de
`TOS`. En el núcleo 0, `BP` vale `0xFFFF` y ninguna instrucción lo modifica, así que con el
desplazamiento `d − 0xFFFF` (aritmética modular de 64 bits) se llega a cualquier dirección `d`:

```
    <dirección d en TOS>
    PUSH 0xFFFF
    SUB              ; TOS = d - BP
    LOAD_OFF         ; TOS = MEM[BP + (d - BP)] = MEM[d]
```

El código compilado se ejecuta en el núcleo 0. El núcleo 1 (con `BP = 0xF800`) se puede usar
desde `asm { }`, pero no para correr funciones compiladas.

### 6.4 Funciones y marcos de activación

El compilador construye el **grafo de llamadas** y separa las funciones en dos clases:

* **No recursivas** (no están en un ciclo del grafo): nunca hay dos activaciones a la vez, así
  que su marco es un bloque estático `dx_m_<función>` y sus variables se acceden con
  `LOAD`/`STORE` directos.
* **Recursivas** (directa o mutuamente): cada llamada crea su marco en la **pila de marcos**:

```
dx_FP ──► marco[0]      FP del llamador (enlace dinámico)
          marco[1..p]   parámetros
          marco[...]    variables locales y variables ocultas de los ciclos
          marco[...]    temporales
dx_SPS ─► (primer byte libre)
```

Prólogo: `marco[0] ← FP`, `FP ← SPS`, `SPS ← SPS + tamaño`, y verificación de que la pila no
choque con el montículo ni pase de 400 llamadas anidadas. Epílogo: `SPS ← FP`,
`FP ← marco[0]`, `RET`. La dirección de retorno la guardan `CALL`/`RET` nativos en la pila de
hardware. El llamador evalúa todos los argumentos antes de copiarlos al marco nuevo (así una
llamada dentro de un argumento no pisa los argumentos ya copiados). El resultado vuelve en
`dx_RV`.

### 6.5 Punto flotante

Si el programa usa `float`, el compilador incluye `macros.inc` (o `mate.inc` si usa la librería
matemática) y `fpu.asm`, instala los vectores del FPU al arrancar (`FPU_INSTALL` o
`MATE_INSTALL`) y fija 6 decimales para imprimir. Las cuatro operaciones, la comparación y las
conversiones `int ↔ float` son servicios del FPU (`INT 16…22`); `sqrt`, `sin`, `cos`, `exp`, `ln`
son las subrutinas de `mate.inc` (`INT 2…6`). `x ** 0.5` se traduce como raíz cuadrada (Herón),
`x ** n` con `n` entero por multiplicaciones sucesivas, y `x ** y` como `e^(y·ln x)`.
El código generado usa solo instrucciones nativas hasta el `.INCLUDE`, porque `macros.inc`
redefine `CALL` como llamada por vector y el compilador necesita el `CALL` nativo.

### 6.6 Verificaciones en tiempo de ejecución

El programa se detiene con `[Error de ejecucion] linea N: …` si un índice queda fuera de rango,
se divide entre cero, se accede a través de `null`, se agota el montículo o la recursión es
demasiado profunda.

---

## 7. Ejemplos y pruebas

| Programa | Qué muestra |
|---|---|
| `01_basico.dx` | variables, tipos, operadores aritméticos, de bits y lógicos, bases numéricas |
| `02_control.dx` | `if/elif/else`, `while`, `for`, `break`, `continue`, recursión (factorial, Ackermann) |
| `03_flotantes.dx` | aritmética IEEE 754, Herón, regla del trapecio, serie de Leibniz, `sqrt/sin/cos/exp/ln/floor` |
| `04_arreglos.dx` | merge sort recursivo, búsqueda binaria, arreglos por referencia, histograma |
| `05_matrices.dx` | producto, transpuesta, determinante por Gauss con pivoteo |
| `06_tda.dx` | TDA pila (struct con arreglo), fracción (structs por valor), cola dinámica con `new`/`free` |
| `07_entrada.dx` | lectura con `input()` |
| `08_bajo_nivel.dx` | constantes `::`, punteros, `asm { }`, ISR instalada en el vector 8, puertos |
| `09_recursion.dx` | Hanói, N reinas, recursión mutua, árbol binario de búsqueda |
| `programa_completo.dx` | versión ejecutable de `AnalizadorLexico/test_programa.dx` |

`python3 pruebas/ejecutar_pruebas.py` compila y ejecuta los 10 programas y compara su salida con
`pruebas/esperado/`, y comprueba los mensajes de 8 programas con errores léxicos, sintácticos y
semánticos (`pruebas/errores/`) y de 5 con errores en tiempo de ejecución
(`pruebas/ejecucion/`).

`AnalizadorLexico/test_programa.dx` (el programa del Taller #01) pasa los análisis léxico y
sintáctico; el semántico rechaza, con razón, sus instrucciones `@asm_LOAD_IMM`, `@asm_PUSH`,
`@asm_STORE`, `@asm_CORE_START` y `@asm_MEM_COPY` escritas sin el operando que exige el ISA.
`ejemplos/programa_completo.dx` es la versión corregida y ejecutable.

---

## 8. Limitaciones conocidas

* Las cadenas son constantes: se pueden asignar, pasar e imprimir, pero no concatenar ni
  comparar.
* Una función no devuelve structs ni arreglos (sí punteros a ellos).
* Un `interrupt proc` no guarda los registros auxiliares del compilador (`dx_R1`, `FA`, …): está
  pensado para invocarse con `INT` desde puntos conocidos del programa, como en
  `08_bajo_nivel.dx`.
* Programa, datos, pila de marcos y montículo comparten unos 56 KB (de `0x1000` a `0xF000`); el
  FPU y `mate.inc` ocupan unos 22 KB cuando el programa usa punto flotante.
