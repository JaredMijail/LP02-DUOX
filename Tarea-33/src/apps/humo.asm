; =====================================================================
;  humo.asm - prueba minima de la libreria DUOXDS
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    SET h, 1
    SET n, 5
    VEC_NUEVO h, n

    SET i, 0
    SET x, 10
llenar:
    JGE i, n, listo
    VEC_SET h, i, x
    ADDI x, x, 10
    ADDI i, i, 1
    JMP llenar
listo:
    VEC_LEN h, n2
    DS_PRINTS "len="
    DS_PRINTI n2
    DS_NL
    VEC_IMPRIMIR h
    DS_NL

    VEC_GET h, i, y
    DS_PRINTI y
    DS_NL
    HALT

.VAR h, n, n2, i, x, y

DS_RUTINAS
