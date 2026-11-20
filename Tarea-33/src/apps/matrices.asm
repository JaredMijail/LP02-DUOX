; =====================================================================
;  matrices.asm  -  Problema 2: producto de matrices y producto
;                    matriz-vector con la libreria DUOXDS.
;
;  Dimensiones configurables con el preprocesador:
;      A: MF x MC      B: MC x NC      C = A*B: MF x NC
;
;      pp -D MF=3 -D MC=3 -D NC=3 ...
;      pp -D MF=4 -D MC=4 -D NC=4 ...
;      pp -D MF=2 -D MC=3 -D NC=4 ...   (no cuadradas)
;
;  Datos deterministas:
;      A[i][j] = ((i+1)*3 + (j+2)*5 + 7) mod 10
;      B[i][j] = (7*i + 3*j + 19) mod 10
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef MF
#define MF 3
#endif
#ifndef MC
#define MC 3
#endif
#ifndef NC
#define NC 3
#endif

inicio:
    DS_INSTALAR

    SET a, 1
    SET b, 2
    SET c, 3
    SET vr, 4
    SET vx, 5
    SET mf, MF
    SET mc, MC
    SET nc, NC

    MAT_NUEVO a, mf, mc
    MAT_NUEVO b, mc, nc
    MAT_NUEVO c, mf, nc
    VEC_NUEVO vr, mf
    VEC_NUEVO vx, mc

    ; ---------------------------------------------- A
    SET i, 0
a_i:
    JGE i, mf, a_fin
    SET j, 0
a_j:
    JGE j, mc, a_sig_i
    MULI t1, i, 3
    ADDI t1, t1, 3
    MULI t2, j, 5
    ADDI t2, t2, 10
    ADDM t3, t1, t2
    ADDI t3, t3, 7
    MODI val, t3, 10
    MAT_SET a, i, j, val
    ADDI j, j, 1
    JMP a_j
a_sig_i:
    ADDI i, i, 1
    JMP a_i
a_fin:

    ; ---------------------------------------------- B
    SET i, 0
b_i:
    JGE i, mc, b_fin
    SET j, 0
b_j:
    JGE j, nc, b_sig_i
    MULI t1, i, 7
    ADDI t1, t1, 14
    MULI t2, j, 3
    ADDI t2, t2, 4
    ADDM t3, t1, t2
    ADDI t3, t3, 1
    MODI val, t3, 10
    MAT_SET b, i, j, val
    ADDI j, j, 1
    JMP b_j
b_sig_i:
    ADDI i, i, 1
    JMP b_i
b_fin:

    ; ---------------------------------------------- C = A*B
    MAT_MUL a, b, c

    DS_PRINTS "A="
    MAT_IMPRIMIR a
    DS_NL
    DS_PRINTS "B="
    MAT_IMPRIMIR b
    DS_NL
    DS_PRINTS "C=A*B="
    MAT_IMPRIMIR c
    DS_NL

    ; ---------------------------------------------- vector x = [1..mc]
    SET j, 0
x_ciclo:
    JGE j, mc, x_fin
    ADDI val, j, 1
    VEC_SET vx, j, val
    ADDI j, j, 1
    JMP x_ciclo
x_fin:

    ; ---------------------------------------------- r = A*x
    MAT_MULV a, vx, vr
    DS_PRINTS "x="
    VEC_IMPRIMIR vx
    DS_NL
    DS_PRINTS "r=A*x="
    VEC_IMPRIMIR vr
    DS_NL

    ; ---------------------------------------------- suma de filas de A
    SET i, 0
sum_i:
    JGE i, mf, sum_fin
    SET s, 0
    SET j, 0
sum_j:
    JGE j, mc, sum_guarda
    MAT_GET a, i, j, val
    ADDM s, s, val
    ADDI j, j, 1
    JMP sum_j
sum_guarda:
    VEC_SET vr, i, s
    ADDI i, i, 1
    JMP sum_i
sum_fin:
    DS_PRINTS "filas(A)="
    VEC_IMPRIMIR vr
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR a, b, c, vr, vx, mf, mc, nc
.VAR i, j, val, t1, t2, t3, s, e

DS_RUTINAS
