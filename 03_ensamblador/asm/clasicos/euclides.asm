; =====================================================================
;  euclides.asm - máximo común divisor por el algoritmo de Euclides
;
;  Versión actual de historico/tarea9_algoritmos/Euclides.txt (mismos
;  datos: 90 y 46). El ciclo usa solo instrucciones nativas, así que es un
;  buen ejemplo para ver en el visor cómo cambian TOS, NOS y la bandera Z:
;      python3 ejecutar.py asm/clasicos/euclides.asm --visor
;  LOAD no actualiza banderas: "PUSH 0 ; ADD" deja Z = (TOS == 0).
; =====================================================================
#include <macros>
#include <fpu>          ; IPRINTV imprime con la rutina PRINTU del FPU

inicio:
    FPU_INSTALL         ; instala los vectores del FPU
    PUSH 90
    STORE a
    PUSH 46
    STORE b
bucle:                  ; mientras b != 0:  (a, b) <- (b, a mod b)
    LOAD b
    PUSH 0
    ADD                 ; Z = (b == 0)
    JZ fin
    LOAD b              ; TOS = b
    LOAD a              ; TOS = a, NOS = b
    MOD                 ; TOS = a mod b      (MOD: TOS <- TOS % NOS)
    STORE t
    LOAD b
    STORE a
    LOAD t
    STORE b
    JMP bucle
fin:
    PRINTS "MCD(90, 46) = "
    IPRINTV a
    NL
    HALT

.VAR a, b, t
