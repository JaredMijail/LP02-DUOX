; =====================================================================
;  errores.asm  -  Prueba de las comprobaciones de rango de DUOXDS
;
;  Cada operacion invalida deja un codigo en DS_ERR; la aplicacion lo
;  guarda antes de la siguiente operacion.  En el modo rapido
;  (-D DS_SIN_COMPROBACION) las comprobaciones desaparecen: el programa
;  sigue, pero los resultados ya no estan protegidos.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    ; vector de 4 elementos y matriz de 3x3
    SET v, 1
    SET m, 2
    SET v2, 3
    SET n, 4
    SET n32, 32
    SET f, 3
    SET c, 3
    VEC_NUEVO v, n
    MAT_NUEVO m, f, c
    VEC_NUEVO v2, n32

    SET x, 7
    VEC_SET v, i, x             ; i = 0 (variable sin inicializar: vale 0)
    SET i, 9
    VEC_GET v, i, y             ; indice fuera de rango
    VEC_ESTADO e1

    SET i, 9
    VEC_SET v, i, x
    VEC_ESTADO e2

    VEC_GET v, cero, y          ; indice valido
    VEC_ESTADO e3

    SET i, 9
    VEC_GET i, cero, y          ; handle invalido
    VEC_ESTADO e4

    VEC_PUSH v2, x              ; vector lleno
    VEC_ESTADO e5

    SET i, 3
    MAT_GET m, i, cero, y       ; fila fuera de rango
    MAT_ESTADO e6

    SET i, 0
    MAT_GET m, i, i, y          ; acceso valido
    MAT_ESTADO e7

    SET b, 4
    SET f2, 2
    SET c2, 2
    MAT_NUEVO b, f2, c2
    MAT_MUL m, b, m             ; 3x3 por 2x2: dimensiones incompatibles
    MAT_ESTADO e8

    DS_PRINTS "E1_INDICE="
    DS_PRINTI e1
    DS_NL
    DS_PRINTS "E2_SET="
    DS_PRINTI e2
    DS_NL
    DS_PRINTS "E3_VALIDO="
    DS_PRINTI e3
    DS_NL
    DS_PRINTS "E4_HANDLE="
    DS_PRINTI e4
    DS_NL
    DS_PRINTS "E5_CAPACIDAD="
    DS_PRINTI e5
    DS_NL
    DS_PRINTS "E6_FILA="
    DS_PRINTI e6
    DS_NL
    DS_PRINTS "E7_VALIDO="
    DS_PRINTI e7
    DS_NL
    DS_PRINTS "E8_DIMENSION="
    DS_PRINTI e8
    DS_NL
    HALT

.VAR v, m, v2, n, n32, f, c, i, x, y, cero, b, f2, c2
.VAR e1, e2, e3, e4, e5, e6, e7, e8

DS_RUTINAS
