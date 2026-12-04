# Sección de Trazabilidad y Ejemplo Paso a Paso de Compilación (DUOXC)

**Asignatura:** Lenguajes de Programación (LP02)  
**Proyecto:** Compilador del Sistema de Procesamiento del Lenguaje (SPL) para la Arquitectura DUOX / DUOS (64-bit Stack Machine)  
**Grupo:** Grupo F  

---

## 1. Introducción al Caso de Estudio: Algoritmo de Euclides (MCD)

Para demostrar el funcionamiento interno e integrado de la cadena de compilación del lenguaje **DUOXC (DX)**, se presenta el análisis de trazabilidad completa del **Algoritmo de Euclides** para el cálculo del Máximo Común Divisor (MCD). 

Este ejemplo ilustra cómo el código fuente de alto nivel atraviesa las 5 etapas del compilador:
1. **Análisis Léxico (FLEX)**: Generación de tokens a partir del ID 258.
2. **Análisis Sintáctico (YACC / Bison)**: Reducción mediante la gramática E-BNF.
3. **Análisis Semántico y Tabla de Símbolos**: Asignación de desplazamientos (*offsets*) de pila respecto al `BP`.
4. **Generación de Código Ensamblador DUOX**: Emisión de instrucciones de pila (`LOAD_OFF`, `STORE_OFF`, `MOD`, `JZ`, `JMP`, `RET`).
5. **Simulación de Ejecución en la Máquina de Pila**: Traza del estado del registro de tope de pila (`TOS`) y segundo en pila (`NOS`).

---

## 2. Código Fuente de Entrada (`prueba1_euclides.dx`)

```cpp
// Algoritmo de Euclides en DUOXC (DX)
func int mcd(int a, int b) {
    while b != 0 do
        int temp = b;
        b = a % b;
        a = temp;
    done
    return a;
}
```

---

## 3. Trazabilidad por Fases del Compilador

### Fase 1: Análisis Léxico (`duoxc.l`)
El escáner en FLEX procesa el flujo de caracteres y emite la siguiente secuencia de tuplas `(Token ID, Lexema, Línea)`:

| Lexema | Token ID (Bison) | Nombre del Token | Descripción |
| :--- | :---: | :--- | :--- |
| `func` | 277 | `TOKEN_KW_FUNC` | Palabra reservada de subprograma con retorno |
| `int` | 267 | `TOKEN_KW_INT` | Tipo primitivo escalar de 64 bits |
| `mcd` | 300 | `TOKEN_ID` | Identificador de función |
| `(` | 40 | `'('` | Delimitador ASCII literal |
| `int` | 267 | `TOKEN_KW_INT` | Tipo del primer parámetro |
| `a` | 300 | `TOKEN_ID` | Nombre del parámetro `a` |
| `,` | 44 | `','` | Separador de argumentos |
| `int` | 267 | `TOKEN_KW_INT` | Tipo del segundo parámetro |
| `b` | 300 | `TOKEN_ID` | Nombre del parámetro `b` |
| `)` | 41 | `')'` | Delimitador ASCII literal |
| `{` | 123 | `'{'` | Inicio de cuerpo de rutina / ámbito |
| `while` | 262 | `TOKEN_KW_WHILE` | Inicio de bucle condicional |
| `b` | 300 | `TOKEN_ID` | Operando izquierdo de comparación |
| `!=` | 315 | `TOKEN_OP_NEQ` | Operador relacional de desigualdad |
| `0` | 301 | `TOKEN_LIT_INT` | Literal entero decimal |
| `do` | 263 | `TOKEN_KW_DO` | Inicio de cuerpo de bucle |
| ... | ... | ... | ... |

---

### Fase 2: Análisis Sintáctico y Árbol de Reducciones (YACC / `duoxc.y`)

El parser LALR(1) aplica las siguientes reglas de la gramática E-BNF (`gramatica_duoxc.md`):

1. **Reconocimiento del Subprograma**:
   $$\text{routineDefinition} \rightarrow \text{routineHeader} \quad \text{compoundStatement}$$
   $$\text{routineHeader} \rightarrow \text{TOKEN\_KW\_FUNC} \quad \text{TOKEN\_ID} \quad \text{'('} \quad \text{parameterList} \quad \text{')'} \quad \text{':'} \quad \text{typeRef}$$

2. **Estructura del Bucle While**:
   $$\text{whileStatement} \rightarrow \text{TOKEN\_KW\_WHILE} \quad \text{expression} \quad \text{TOKEN\_KW\_DO} \quad \text{statementList} \quad \text{TOKEN\_KW\_DONE}$$

3. **Expresión del Modulo**:
   $$\text{multiplicativeExpression} \rightarrow \text{unaryExpression} \quad \text{TOKEN\_OP\_MOD} \quad \text{unaryExpression}$$

---

### Fase 3: Estado de la Tabla de Símbolos (`tabla_simbolos.c`)

Al ingresar al ámbito local de la función `mcd`, el módulo de tabla de símbolos reserva y calcula las posiciones en la pila de llamadas (*Stack Frame*) de la CPU DUOX:

* **Direccionamiento de Parámetros** (Pasados en el marco anterior, por encima de `BP`):
  * `a`: Offset `BP + 24` (Entrada en 64 bits)
  * `b`: Offset `BP + 16`
* **Direccionamiento de Variables Locales** (Por debajo del registro `BP`):
  * `temp`: Offset `BP - 8`

```text
               +-----------------------+
     BP + 24   |  Parámetro 'a'        |  (48)
               +-----------------------+
     BP + 16   |  Parámetro 'b'        |  (18)
               +-----------------------+
     BP + 8    |  Dirección de Retorno |  (PC anterior)
               +-----------------------+
     BP + 0    |  BP Anterior          |  <-- Base Pointer (BP)
               +-----------------------+
     BP - 8    |  Variable 'temp'      |  (18 en iteración 1)
               +-----------------------+
```

---

### Fase 4: Código Ensamblador DUOX Generado (`salida_euclides.asm`)

El generador de código emite las siguientes instrucciones nativas para la máquina de pila de 64 bits:

```assembly
; ============================================================================
; CÓDIGO ENSAMBLADOR GENERADO PARA LA FUNCIÓN: mcd
; Arquitectura: DUOX / DUOS Stack Machine (64-bit)
; ============================================================================

mcd:
    PUSH BP             ; Preserva el Base Pointer anterior
    MOV BP, SP          ; Establece el nuevo marco de pila
    SUB SP, 8           ; Reserva 8 bytes para la variable local 'temp'

L_WHILE_START_1:
    LOAD_OFF 16         ; Carga parámetro 'b' al tope de la pila (TOS)
    LOAD_IMM 0          ; Carga literal 0 al TOS
    SUB                 ; Evalúa (b - 0)
    JZ L_WHILE_END_1    ; Si es cero (b == 0), sale del bucle

    ; --- Cuerpo del Bucle: temp = b ---
    LOAD_OFF 16         ; Carga 'b'
    STORE_OFF -8        ; Almacena en 'temp' (BP - 8)

    ; --- Cuerpo del Bucle: b = a % b ---
    LOAD_OFF 24         ; Carga 'a'
    LOAD_OFF 16         ; Carga 'b'
    MOD                 ; Realiza (a % b), resultado en TOS
    STORE_OFF 16        ; Guarda el resultado en 'b' (BP + 16)

    ; --- Cuerpo del Bucle: a = temp ---
    LOAD_OFF -8         ; Carga 'temp'
    STORE_OFF 24        ; Almacena en 'a' (BP + 24)

    JMP L_WHILE_START_1 ; Salto incondicional al inicio del bucle

L_WHILE_END_1:
    LOAD_OFF 24         ; Carga el resultado final 'a' al TOS
    MOV SP, BP          ; Restaura el Stack Pointer
    POP BP              ; Restaura el Base Pointer
    RET                 ; Retorna a la rutina llamante con resultado en TOS
```

---

## 4. Traza de Ejecución en Pila (`TOS` / `NOS`) para `mcd(48, 18)`

A continuación se detalla la evolución de los datos en la pila de la CPU DUOX durante la evaluación numérica de `mcd(48, 18)` hasta obtener el resultado **6**:

```text
[Inicio]: Se llama a mcd(48, 18).
          Stack Frame: a = 48 (BP+24), b = 18 (BP+16).

--- Iteración 1 ---
1. LOAD_OFF 16   => Pila: [18] (TOS)
2. LOAD_OFF 24   => Pila: [48, 18] (NOS: 48, TOS: 18)
3. MOD           => Operación (48 % 18 = 12). Pila: [12] (TOS)
4. STORE_OFF 16  => Guarda 12 en 'b'. Estado: a = 48, b = 12, temp = 18.

--- Iteración 2 ---
1. LOAD_OFF 16   => Pila: [12] (TOS)
2. LOAD_OFF 24   => Pila: [18, 12] (NOS: 18, TOS: 12)
3. MOD           => Operación (18 % 12 = 6). Pila: [6] (TOS)
4. STORE_OFF 16  => Guarda 6 en 'b'. Estado: a = 12, b = 6, temp = 12.

--- Iteración 3 ---
1. LOAD_OFF 16   => Pila: [6] (TOS)
2. LOAD_OFF 24   => Pila: [12, 6] (NOS: 12, TOS: 6)
3. MOD           => Operación (12 % 6 = 0). Pila: [0] (TOS)
4. STORE_OFF 16  => Guarda 0 en 'b'. Estado: a = 6, b = 0, temp = 6.

--- Evaluación Condición ---
1. LOAD_OFF 16   => Pila: [0] (TOS)
2. JZ L_END      => Se cumple b == 0. Salto a L_WHILE_END_1.

--- Retorno ---
1. LOAD_OFF 24   => Carga 'a' (6) al TOS.
2. RET           => Retorna 6 como el MCD final.
```

---

## 5. Conclusión de la Trazabilidad

Esta trazabilidad demuestra que el compilador del lenguaje **DUOXC**:
1. Mantiene coherencia estricta entre la **gramática E-BNF** y las **reducciones de YACC**.
2. Mapea adecuadamente los **ámbitos de variables** en memoria física y pila.
3. Genera un binario ensamblador **nativamente compatible** con las instrucciones de pila de 64 bits de la máquina virtual **DUOX / DUOS**.
