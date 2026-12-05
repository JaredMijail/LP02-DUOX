# Trazabilidad Paso a Paso del Compilador DUOXC (Algoritmo de Euclides)

**Asignatura:** Lenguajes de Programacion (LP02)  
**Grupo:** Grupo F — Universidad Nacional de Colombia  
**Arquitectura:** Maquina de Pila DUOX / DUOS (64 bits)

---

## 1. Caso de Estudio: Algoritmo de Euclides (`prueba1_euclides.dx`)

Este documento muestra la trazabilidad completa del calculo del Maximo Común Divisor (MCD) en el compilador YACC/Bison (`compilador YACC/`) desde el codigo fuente DUOXC hasta la ejecucion en la CPU DUOS.

```cpp
func euclides_mcd(int a, int b) : int {
    while b != 0 do
        int temp = b;
        b = a % b;
        a = temp;
    done
    return a;
}

proc main() {
    int num1 = 252;
    int num2 = 105;
    int mcd = euclides_mcd(num1, num2);

    println("MCD de 252 y 105:");
    print(mcd);
    println("");
}
```

---

## 2. Fase 1: Analisis Lexico (`duoxc.l`)

| Lexema | Token | Descripcion |
| :--- | :--- | :--- |
| `func` | `TOKEN_KW_FUNC` | Declaracion de funcion con retorno |
| `euclides_mcd` | `TOKEN_ID` | Identificador de funcion |
| `(` | `TOKEN_LPAREN` | Apertura de parametros |
| `int` | `TOKEN_KW_INT` | Tipo primitivo entero de 64 bits |
| `a` | `TOKEN_ID` | Parametro `a` |
| `,` | `TOKEN_COMMA` | Separador de parametros |
| `int` | `TOKEN_KW_INT` | Tipo entero |
| `b` | `TOKEN_ID` | Parametro `b` |
| `)` | `TOKEN_RPAREN` | Cierre de parametros |
| `:` | `TOKEN_COLON` | Separador de tipo de retorno |
| `int` | `TOKEN_KW_INT` | Tipo de retorno |
| `while` | `TOKEN_KW_WHILE` | Inicio de ciclo |
| `!=` | `TOKEN_OP_NEQ` | Comparacion relacional |
| `0` | `TOKEN_LIT_INT` | Literal entero decimal |
| `do` ... `done` | `TOKEN_KW_DO`, `TOKEN_KW_DONE` | Cuerpo del ciclo |

---

## 3. Fase 2: Analisis Sintactico y AST (`duoxc.y`)

El parser Bison LALR(1) reduce las reglas de `docs/gramatica_duoxc.md`:
1. `functionDefinition ::= 'func' identifier '(' parameterList ')' ':' typeRef compoundStatement` -> nodo `AST_FUNC_DECL`.
2. `whileStatement ::= 'while' expression 'do' statementList 'done'` -> nodo `AST_WHILE`.
3. `assignmentExpression ::= logicalOrExpression '=' assignmentExpression` -> nodo `AST_ASSIGN`.
4. `multiplicativeExpression ::= unaryExpression '%' unaryExpression` -> nodo `AST_BINOP (OP_MOD)`.

---

## 4. Fase 3: Tabla de Simbolos y Marco de Activacion (`tabla_simbolos.c`, `semantico.c`)

Cada rutina recibe un marco en la pila de software (`dx_FP` y `dx_SPS`). El desplazamiento `+0` guarda el `dx_FP` del llamador y los simbolos locales se asignan a partir de `+8`:

| Simbolo | Categoria | Tipo | Ambito | Ubicacion |
| :--- | :--- | :--- | :--- | :--- |
| `euclides_mcd` | `FUNCION` | `int` | Global (0) | Etiqueta `dx_f_euclides_mcd` |
| `a` | `PARAMETRO` | `int` | Rutina (1) | `FP + 8` |
| `b` | `PARAMETRO` | `int` | Rutina (1) | `FP + 16` |
| `temp` | `VARIABLE` | `int` | Bloque (2) | `FP + 24` |
| `main` | `PROCEDIMIENTO` | `void` | Global (0) | Etiqueta `dx_f_main` |
| `num1` | `VARIABLE` | `int` | Rutina (1) | `FP + 8` |
| `num2` | `VARIABLE` | `int` | Rutina (1) | `FP + 16` |
| `mcd` | `VARIABLE` | `int` | Rutina (1) | `FP + 24` |

---

## 5. Fase 4: Ensamblador DUOX Generado (`pruebas/resultados/salida_euclides.asm`)

El generador traduce las operaciones usando solo instrucciones reales de `docs/ISA_CPU.md` (acceso indirecto via `BP = 0xFFFF` con `LOAD_OFF`/`STORE_OFF`, y maximo 2 registros `TOS`/`NOS`):

```assembly
dx_f_euclides_mcd:
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_FP
    SWAP
    STORE_OFF          ; marco[0] <- dx_FP del llamador
    LOAD dx_SPS
    STORE dx_FP
    PUSH dx_fs_euclides_mcd
    ADD
    STORE dx_SPS
dx_while_1:
    LOAD dx_FP
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD_OFF           ; TOS = b (MEM[FP+16])
    PUSH 0
    SUB
    JNZ dx_cmp_t_2
    PUSH 0
    JMP dx_cmp_e_3
dx_cmp_t_2:
    PUSH 1
dx_cmp_e_3:
    PUSH 0
    SUB
    JZ dx_done_4       ; si b == 0 sale del ciclo
    ...
    CALL dx_rt_mods    ; dx_RV <- a % b
    ...
    JMP dx_while_1
dx_done_4:
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_RV        ; valor de retorno = a
    JMP dx_fin_euclides_mcd
```

---

## 6. Fase 5: Traza y Resultado Verificado en el Emulador DUOS

Al ensamblar `salida_euclides.asm` con `src/lp02_duox/ensamblador.py` y ejecutarlo en `emuladorDuos.py`:
- **Imagen binaria:** 2163 bytes (`0x1000` a `0x1872`).
- **Instrucciones ejecutadas hasta `HALT`:** 828 ciclos.

| Iteracion | `a` (`FP+8`) | `b` (`FP+16`) | `temp` (`FP+24`) | `a % b` | Accion |
| :---: | :---: | :---: | :---: | :---: | :--- |
| Inicio | 252 | 105 | - | - | `CALL dx_f_euclides_mcd` |
| 1 | 252 | 105 | 105 | `252 % 105 = 42` | `b = 42`, `a = 105` |
| 2 | 105 | 42 | 42 | `105 % 42 = 21` | `b = 21`, `a = 42` |
| 3 | 42 | 21 | 21 | `42 % 21 = 0` | `b = 0`, `a = 21` |
| Fin | **21** | 0 | 21 | - | `b == 0` (`JZ`), retorna `21` en `dx_RV` |

**Salida por consola DUOS:**
```text
MCD de 252 y 105:
21
```
