# Gramática libre de contexto del lenguaje DUOXC (DX)

**Taller #02 — Inciso a.** Gramática del lenguaje de propósito general DUOXC,
presentada en notación **E-BNF** (ISO/IEC 14977). Todos los no terminales están
definidos; no se usa ningún no terminal implícito.

## 1. Convenciones

- `[ X ]`: cero o una vez. `{ X }`: cero o más veces. `( X | Y )`: agrupación.
- `'...'`: terminal literal. `(* ... *)`: comentario de la gramática.
- Cada producción termina en `;`.
- Espacios, saltos de línea y comentarios `//` y `/* ... */` los elimina el
  analizador léxico; no son terminales de la gramática.
- `ID` es un identificador; `ID_TIPO` es un identificador ya registrado como
  tipo de dato (véase la nota de la sección 5).
- Los literales numéricos, de carácter y de cadena se describen en la sección 2.

## 2. Terminales léxicos

| Terminal | Patrón / significado |
|:--|:--|
| `ID` | `[A-Za-z_][A-Za-z0-9_]*` que no sea nombre de tipo |
| `ID_TIPO` | igual que `ID`, pero el lexer lo clasifica como tipo declarado con `struct` |
| `DEC_INT` | `0 \| [1-9][0-9]*` |
| `HEX_INT` | `0[xX][0-9A-Fa-f]+` |
| `BIN_INT` | `0[bB][01]+` |
| `FLOAT` | `[0-9]+\.[0-9]*([eE][+-]?[0-9]+)?` \| `\.[0-9]+([eE][+-]?[0-9]+)?` \| `[0-9]+[eE][+-]?[0-9]+` |
| `CHAR` | literal de carácter con escapes: `'a'`, `'\n'`, `'\x41'` |
| `STRING` | literal de cadena con escapes: `"texto\n"`, `""` |

Las palabras reservadas y los operadores (`if`, `while`, `int`, `+`, `**`,
`->`, `::`, etc.) se escriben como terminales literales entre comillas en la
gramática. Su correspondencia con los códigos `TOKEN_*` está en
[`AnalizadorLexico/README.md`](../AnalizadorLexico/README.md).

## 3. Gramática E-BNF

```ebnf
(* ==================================================================
   Programa y unidades de nivel superior
   ================================================================== *)

program            ::= { topLevelItem } ;

topLevelItem       ::= annotation topLevelItem
                     | structDeclaration
                     | routineDefinition
                     | declaration
                     | statement ;

annotation         ::= '@' qualifiedName [ '(' [ argumentList ] ')' ] ;

(* ==================================================================
   Tipos y declaraciones
   ================================================================== *)

typeSpec           ::= { 'array' | 'matrix' } baseType ;

typeRef            ::= typeSpec { '*' } ;

baseType           ::= scalarType
                     | definedType
                     | 'struct' structName ;

scalarType         ::= 'int' | 'float' | 'char' | 'bool' | 'string' | 'void' ;

definedType        ::= ID_TIPO { '::' identifier } ;

structName         ::= ( identifier | ID_TIPO ) { '::' identifier } ;

qualifiedName      ::= identifier { '::' identifier } ;

identifier         ::= ID ;

structDeclaration  ::= 'struct' structName ( structBody | ';' ) ;

structBody         ::= '{' { fieldDeclaration } '}' [ ';' ] ;

fieldDeclaration   ::= typeSpec declaratorList ';' ;

declaration        ::= typeSpec declaratorList ';' ;

declaratorList     ::= declarator { ',' declarator } ;

declarator         ::= { '*' } identifier
                       [ arrayDimensions ]
                       [ '=' initializer ] ;

arrayDimensions    ::= '[' expression ']' { '[' expression ']' } ;

initializer        ::= expression
                     | '{' [ initializer { ',' initializer } ] '}' ;

(* ==================================================================
   Subprogramas
   ================================================================== *)

routineDefinition  ::= [ 'interrupt' ]
                       ( functionDefinition | procedureDefinition ) ;

functionDefinition ::= 'func' identifier '(' [ parameterList ] ')'
                       ':' typeRef compoundStatement ;

procedureDefinition ::= 'proc' identifier '(' [ parameterList ] ')'
                        compoundStatement ;

parameterList      ::= parameter { ',' parameter } ;

parameter          ::= typeSpec parameterDeclarator [ '=' expression ] ;

parameterDeclarator ::= { '*' } identifier
                        [ '[' [ expression ] ']'
                          { '[' [ expression ] ']' } ] ;

(* ==================================================================
   Sentencias
   ================================================================== *)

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

statementList      ::= { blockItem } ;

blockItem          ::= annotation blockItem
                     | declaration
                     | statement ;

compoundStatement  ::= '{' statementList '}' ;

expressionStatement ::= expression ';' ;

emptyStatement     ::= ';' ;

ifStatement        ::= 'if' expression 'do' statementList
                       { 'elif' expression 'do' statementList }
                       [ 'else' statementList ]
                       'fi' ;

whileStatement     ::= 'while' expression 'do' statementList 'done' ;

forStatement       ::= 'for' forHeader 'do' statementList 'done' ;

forHeader          ::= identifier 'in' expression
                     | '(' [ forInit ] ';' [ expression ] ';'
                       [ expression ] ')' ;

forInit            ::= declarationWithoutSemi | expression ;

declarationWithoutSemi ::= typeSpec declaratorList ;

printStatement     ::= ( 'print' | 'println' )
                       '(' [ argumentList ] ')' ';' ;

(* ==================================================================
   Ensamblador inline (48 instrucciones nativas de DUOX)
   ================================================================== *)

asmBlock           ::= 'asm' '{' { asmInstruction } '}' [ ';' ] ;

asmInstruction     ::= asmOpcode [ asmOperandList ] [ ';' ] ;

asmOperandList     ::= expression { ',' expression } ;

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

(* ==================================================================
   Expresiones (de menor a mayor precedencia)
   ================================================================== *)

expression         ::= assignmentExpression ;

assignmentExpression ::= logicalOrExpression
                         [ assignmentOperator assignmentExpression ] ;

assignmentOperator ::= '=' | '+=' | '-=' | '*=' | '/=' | '%=' ;

logicalOrExpression ::= logicalAndExpression
                        { ( '||' | 'or' ) logicalAndExpression } ;

logicalAndExpression ::= bitwiseOrExpression
                         { ( '&&' | 'and' ) bitwiseOrExpression } ;

bitwiseOrExpression ::= bitwiseXorExpression
                        { '|' bitwiseXorExpression } ;

bitwiseXorExpression ::= bitwiseAndExpression
                         { '^' bitwiseAndExpression } ;

bitwiseAndExpression ::= equalityExpression
                         { '&' equalityExpression } ;

equalityExpression ::= relationalExpression
                       { ( '==' | '!=' ) relationalExpression } ;

relationalExpression ::= shiftExpression
                         { ( '<' | '>' | '<=' | '>=' ) shiftExpression } ;

shiftExpression    ::= additiveExpression
                       { ( '<<' | '>>' ) additiveExpression } ;

additiveExpression ::= multiplicativeExpression
                       { ( '+' | '-' ) multiplicativeExpression } ;

multiplicativeExpression ::= unaryExpression
                             { ( '*' | '/' | '%' ) unaryExpression } ;

unaryExpression    ::= ( '+' | '-' | '!' | 'not' | '~' | '&' | '*'
                         | 'free' )
                       unaryExpression
                     | powerExpression ;

powerExpression    ::= postfixExpression [ '**' unaryExpression ] ;

postfixExpression  ::= primaryExpression { postfixOperator } ;

postfixOperator    ::= '[' expression ']'
                     | '.' identifier
                     | '->' identifier
                     | '(' [ argumentList ] ')' ;

primaryExpression  ::= literal
                     | qualifiedName
                     | constructorExpression
                     | '(' expression ')'
                     | 'new' typeSpec
                       [ '[' expression ']' ]
                       [ '(' [ argumentList ] ')' ]
                     | 'sizeof' '(' sizeofOperand ')'
                     | 'input' '(' [ expression ] ')' ;

constructorExpression ::= definedType '(' [ argumentList ] ')' ;

sizeofOperand      ::= expression | typeRef ;

literal            ::= intLiteral
                     | floatLiteral
                     | charLiteral
                     | stringLiteral
                     | booleanLiteral
                     | 'null' ;

intLiteral         ::= DEC_INT | HEX_INT | BIN_INT ;

floatLiteral       ::= FLOAT ;

charLiteral        ::= CHAR ;

stringLiteral      ::= STRING ;

booleanLiteral     ::= 'true' | 'false' ;

argumentList       ::= expression { ',' expression } ;
```

## 4. Precedencia y asociatividad

De mayor a menor precedencia:

| Nivel | Operadores / construcciones | Asociatividad |
|:--|:--|:--|
| 1 | `f(...)`, `a[...]`, `a.m`, `a->m` | izquierda |
| 2 | `+ - ! not ~ & *` (unarios), `free` | derecha |
| 3 | `**` | derecha |
| 4 | `* / %` | izquierda |
| 5 | `+ -` | izquierda |
| 6 | `<< >>` | izquierda |
| 7 | `< > <= >=` | izquierda |
| 8 | `== !=` | izquierda |
| 9 | `&` | izquierda |
| 10 | `^` | izquierda |
| 11 | `\|` | izquierda |
| 12 | `&&`, `and` | izquierda |
| 13 | `\|\|`, `or` | izquierda |
| 14 | `= += -= *= /= %=` | derecha |

`**` liga más que el menos unario de su izquierda, de modo que `-2**2` se
interpreta como `-(2**2)`. El operando derecho de `**` admite unarios:
`2**-1` es válido.

## 5. Notas de diseño

1. **Completitud.** Cada no terminal que aparece a la derecha de una producción
   tiene su propia producción en la gramática. Las repeticiones y opcionales se
   expresan con `{ }` y `[ ]`, no con producciones épsilon ocultas.
2. **`ID_TIPO` y el conflicto tipo/variable.** La gramática distingue `ID` de
   `ID_TIPO` para que `T * x;` sea inequívocamente una declaración de puntero y
   no una multiplicación. `ID_TIPO` es un refinamiento léxico de `ID`: el
   analizador léxico lo emite (`TOKEN_ID_TIPO`, 307) cuando el nombre ya fue
   declarado con `struct`, consultando su tabla de símbolos (ajuste del inciso
   b, [`AnalizadorLexico/README.md`](../AnalizadorLexico/README.md) sección 7). Es
   la solución clásica al *typedef-name* de C y evita ambigüedad en un parser
   LR. Si se usa `struct T x;`, el tipo también se reconoce por la palabra
   `struct`.
3. **Declaraciones y expresiones.** En una sentencia, una declaración empieza
   con una palabra de tipo, `array`, `matrix`, `struct` o `ID_TIPO`; una
   expresión empieza con `ID`, un literal, un operador unario, `(`, `new`,
   `sizeof` o `input`. Por eso ambos conjuntos no se solapan.
4. **Restricciones semánticas.** La gramática acepta construcciones cuya
   validez depende del análisis semántico: el lado izquierdo de una asignación
   debe ser un *lvalue*; `break` y `continue` sólo dentro de un ciclo; el
   número y tipo de argumentos debe coincidir con la firma; las dimensiones de
   arreglos y matrices deben ser constantes positivas; un `return` con valor
   sólo en `func`; y los tipos deben ser compatibles. Estas reglas no forman
   parte de la GLC.
5. **Punteros múltiples.** El lexer reconoce `**` como el operador de potencia.
   Para declarar un puntero a puntero se separan los asteriscos (`T* *p`); el
   léxico no se cambió para esto.
6. **Terminales reservados.** `=>` está reservado para una futura construcción
   de patrones y no se usa en esta versión de la gramática. `@` se usa para
   anotaciones.

## 6. Pruebas de la gramática

Las pruebas de completitud, aceptación y rechazo están en
[`docs/pruebas_gramatica/`](pruebas_gramatica/README.md). Incluyen
`AnalizadorLexico/test_programa.dx` y casos adicionales de expresiones,
punteros, TDA, matrices, anotaciones y errores sintácticos:

```bash
python3 docs/pruebas_gramatica/validar_gramatica.py
```
