; =====================================================================
;  fibonacci.asm - los primeros 10 términos de la sucesión de Fibonacci
;
;  Versión actual de historico/tarea9_algoritmos/Fibonacci.txt.
;      python3 ejecutar.py asm/clasicos/fibonacci.asm --visor
; =====================================================================
#include <macros>
#include <fpu>          ; IPRINTV imprime con la rutina PRINTU del FPU

inicio:
    FPU_INSTALL
    PUSH 10
    STORE n
    PUSH 0
    STORE a
    PUSH 1
    STORE b
bucle:                  ; n veces: imprime a ; (a, b) <- (b, a + b)
    LOAD n
    PUSH 0
    ADD                 ; Z = (n == 0)
    JZ fin
    IPRINTV a
    PUTC ' '
    LOAD a
    LOAD b
    ADD                 ; TOS = a + b
    STORE t
    LOAD b
    STORE a
    LOAD t
    STORE b
    LOAD n
    PUSH 1
    SUB                 ; TOS = n - 1
    STORE n
    JMP bucle
fin:
    NL
    HALT

.VAR n, a, b, t
