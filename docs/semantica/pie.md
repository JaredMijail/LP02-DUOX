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
