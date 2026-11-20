; =====================================================================
;  mezclas.asm  -  Problema 1: ordenar un vector con el algoritmo de
;                  mezclas (merge sort) de la libreria DUOXDS.
;
;  El tamano N se elige con el preprocesador:
;      pp -DN=8  ...
;      pp -DN=16 ...
;      pp -DN=32 ...
;
;  Los datos se generan con un generador congruencial lineal para que
;  la salida sea reproducible y no dependa de una tabla externa:
;
;      semilla <- (semilla * 1103515245 + 12345) mod 2^64
;      semilla <- semilla mod 2^31
;      x       <- semilla mod 1000
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef N
#define N 16
#endif

inicio:
    DS_INSTALAR

    SET v, 1
    SET n, N
    VEC_NUEVO v, n

    ; ---------------------------------------------- datos de entrada
    SET semilla, 12345
    SET i, 0
gen_ciclo:
    JGE i, n, gen_fin
    MULI semilla, semilla, 1103515245
    ADDI semilla, semilla, 12345
    LOWI semilla, semilla, 31
    MODI x, semilla, 1000
    VEC_SET v, i, x
    ADDI i, i, 1
    JMP gen_ciclo
gen_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "ENTRADA: "
    VEC_IMPRIMIR v
    DS_NL

    ; ---------------------------------------------- ordenamiento
    VEC_MEZCLA v

    DS_PRINTS "SALIDA:  "
    VEC_IMPRIMIR v
    DS_NL

    VEC_COMPARACIONES c
    DS_PRINTS "COMPARACIONES="
    DS_PRINTI c
    DS_NL

    ; ---------------------------------------------- verificacion
    SET ok, 1
    SET i, 1
ver_ciclo:
    JGE i, n, ver_fin
    SUBI j, i, 1
    VEC_GET v, j, a
    VEC_GET v, i, b
    JLE a, b, ver_sigue
    SET ok, 0
ver_sigue:
    ADDI i, i, 1
    JMP ver_ciclo
ver_fin:
    DS_PRINTS "ORDENADO="
    JEQI ok, 0, ver_no
    DS_PRINTS "SI"
    JMP ver_listo
ver_no:
    DS_PRINTS "NO"
ver_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR v, n, i, j, x, a, b, ok, c, e, semilla

DS_RUTINAS
