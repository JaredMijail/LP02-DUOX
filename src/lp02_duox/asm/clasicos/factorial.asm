; =====================================================================
;  factorial.asm - 5! con un ciclo de multiplicaciones
;
;  Versión actual de historico/tarea9_algoritmos/Factorial.txt.
;      python3 ejecutar.py asm/clasicos/factorial.asm --visor
;  SUB calcula NOS - TOS: "LOAD n ; PUSH 1 ; SUB" deja n - 1.
; =====================================================================
#include <macros>
#include <fpu>          ; IPRINTV imprime con la rutina PRINTU del FPU

inicio:
    FPU_INSTALL
    PUSH 5
    STORE n
    PUSH 1
    STORE r
bucle:                  ; mientras n != 0:  r <- r * n ; n <- n - 1
    LOAD n
    PUSH 0
    ADD                 ; Z = (n == 0)
    JZ fin
    LOAD r
    LOAD n
    MUL                 ; TOS = n * r
    STORE r
    LOAD n
    PUSH 1
    SUB                 ; TOS = n - 1
    STORE n
    JMP bucle
fin:
    PRINTS "5! = "
    IPRINTV r
    NL
    HALT

.VAR n, r
