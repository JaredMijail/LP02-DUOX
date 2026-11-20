; =====================================================================
;  determinante.asm  -  Problema 3: determinante de una matriz con el
;                        algoritmo fraccionario de Bareiss y pivoteo
;                        parcial.
;
;  La matriz se elige con el preprocesador:
;      -D CASO3      3x3
;      -D CASO4      4x4
;      -D CASO5      5x5
;      -D PIVOTE     3x3 con A[0][0] = 0 (prueba el pivoteo)
;      -D SINGULAR   3x3 singular (determinante 0)
;
;  Bareiss evita las fracciones: cada division es exacta.
;      a_ij <- (a_ij * a_kk - a_ik * a_kj) / a_(k-1)(k-1)
;  Al final, det = signo * a_(n-1)(n-1).  El signo se obtiene de la
;  paridad de la permutacion de filas guardada en un vector.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

; La tabla de datos se emite antes del codigo; este salto la evita.
    JMP inicio

#ifdef CASO3
#include "datos/det3.inc"
#endif
#ifdef CASO4
#include "datos/det4.inc"
#endif
#ifdef CASO5
#include "datos/det5.inc"
#endif
#ifdef PIVOTE
#include "datos/pivote.inc"
#endif
#ifdef SINGULAR
#include "datos/singular.inc"
#endif

#ifndef N
#include "datos/det3.inc"
#endif

inicio:
    DS_INSTALAR

    SET sing, 0
    SET n, N
    SET a, 1
    SET p, 2
    SET src, MATRIZ

    MAT_NUEVO a, n, n
    VEC_NUEVO p, n
    MAT_CARGA a, src

    ; permutacion inicial [0, 1, ..., n-1]
    SET i, 0
perm_ciclo:
    JGE i, n, perm_fin
    VEC_SET p, i, i
    ADDI i, i, 1
    JMP perm_ciclo
perm_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "MATRIZ="
    MAT_IMPRIMIR a
    DS_NL

    ; ---------------------------------------------- eliminacion de Bareiss
    SET prev, 1
    SET k, 0
bareiss:
    SUBI t3, n, 1
    JGE k, t3, bareiss_fin

    ; --- pivote: mayor valor absoluto en la columna k, filas k..n-1
    MAT_GET a, k, k, val
    DS_ABS maxv, val
    MOV piv, k
    ADDI i, k, 1
piv_ciclo:
    JGE i, n, piv_fin
    MAT_GET a, i, k, val
    DS_ABS av, val
    JGT av, maxv, piv_mejor
    JMP piv_sig
piv_mejor:
    MOV maxv, av
    MOV piv, i
piv_sig:
    ADDI i, i, 1
    JMP piv_ciclo
piv_fin:
    JEQI maxv, 0, singular

    ; --- intercambiar filas k y piv (si hace falta)
    JEQ piv, k, sin_swap
    SET j, 0
swap_ciclo:
    JGE j, n, swap_fin
    MAT_GET a, k, j, x
    MAT_GET a, piv, j, y
    MAT_SET a, k, j, y
    MAT_SET a, piv, j, x
    ADDI j, j, 1
    JMP swap_ciclo
swap_fin:
    ; intercambiar p[k] y p[piv]
    VEC_GET p, k, x
    VEC_GET p, piv, y
    VEC_SET p, k, y
    VEC_SET p, piv, x
sin_swap:

    ; --- pivote actual
    MAT_GET a, k, k, pv

    ; --- eliminar filas i > k
    ADDI i, k, 1
elim_i:
    JGE i, n, elim_fin
    MAT_GET a, i, k, x            ; x = a_ik
    ADDI j, k, 1
elim_j:
    JGE j, n, elim_sig_i
    MAT_GET a, i, j, d1           ; d1 = a_ij
    DS_SMUL d1, d1, pv
    MAT_GET a, k, j, d2           ; d2 = a_kj
    DS_SMUL d2, d2, x
    SUBM d3, d1, d2
    DS_SDIV d3, d3, prev             ; division exacta
    MAT_SET a, i, j, d3
    ADDI j, j, 1
    JMP elim_j
elim_sig_i:
    ADDI i, i, 1
    JMP elim_i
elim_fin:
    MOV prev, pv
    ADDI k, k, 1
    JMP bareiss

; ---------------------------------------------- determinante
bareiss_fin:
    JEQI sing, 0, calcular_det
    SET det, 0
    JMP det_listo
calcular_det:
    SUBI t3, n, 1
    MAT_GET a, t3, t3, det

    ; paridad de la permutacion: numero de inversiones
    SET inv, 0
    SET i, 0
inv_i:
    JGE i, n, inv_fin
    ADDI j, i, 1
inv_j:
    JGE j, n, inv_sig_i
    VEC_GET p, i, x
    VEC_GET p, j, y
    JGT x, y, inv_inc
    JMP inv_sig_j
inv_inc:
    ADDI inv, inv, 1
inv_sig_j:
    ADDI j, j, 1
    JMP inv_j
inv_sig_i:
    ADDI i, i, 1
    JMP inv_i
inv_fin:
    LOWI t3, inv, 1
    JEQI t3, 0, det_positivo
    RSUBI det, 0, det              ; det <- 0 - det
det_positivo:
det_listo:
    ; un determinante nulo tambien es una matriz singular
    JNEI det, 0, det_no_cero
    SET sing, 1
det_no_cero:

    DS_PRINTS "DET="
    DS_PRINTI det
    DS_NL
    DS_PRINTS "PERMUTACION="
    VEC_IMPRIMIR p
    DS_NL
    DS_PRINTS "SINGULAR="
    JEQI sing, 0, no_singular
    DS_PRINTS "SI"
    JMP singular_listo
no_singular:
    DS_PRINTS "NO"
singular_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

singular:
    SET sing, 1
    SET det, 0
    JMP bareiss_fin

.VAR n, a, p, src, i, j, k, val, av, maxv, piv, pv, x, y
.VAR d1, d2, d3, det, prev, inv, t3, sing, e

DS_RUTINAS
