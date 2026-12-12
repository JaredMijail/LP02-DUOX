; =====================================================================
;  matrices.asm - Producto de matrices C = A x B con la libreria
;  LP02 - Tarea 29 - Grupo F
;
;  A es 2 x 3, B es 3 x 2 y C = A x B es 2 x 2:
;      C[i][j] = suma de A[i][k] * B[k][j], k = 0 .. 2
; =====================================================================
#include <macros.inc>
#include <estructuras.inc>

    ED_INICIAR

    MAT_NUEVAI A, 2, 3      ; A = | 1 2 3 |
    SET f, 0                ;     | 4 5 6 |
    SET v, 1
llena_a:                    ; A[f][c] = 3*f + c + 1
    JGEI f, 2, fin_a
    SET c, 0
llena_a_col:
    JGEI c, 3, sig_a
    MAT_ESCRIBIR A, f, c, v
    ADDI v, v, 1
    ADDI c, c, 1
    JMP llena_a_col
sig_a:
    ADDI f, f, 1
    JMP llena_a
fin_a:

    MAT_NUEVAI B, 3, 2      ; B = |  7  8 |
    SET f, 0                ;     |  9 10 |
llena_b:                    ;     | 11 12 |
    JGEI f, 3, fin_b
    SET c, 0
llena_b_col:
    JGEI c, 2, sig_b
    MAT_ESCRIBIR B, f, c, v
    ADDI v, v, 1
    ADDI c, c, 1
    JMP llena_b_col
sig_b:
    ADDI f, f, 1
    JMP llena_b
fin_b:

    MAT_FILAS m, A          ; dimensiones: C es (filas de A) x (columnas de B)
    MAT_COLS n, A
    MAT_COLS p, B
    MAT_NUEVA C, m, p

    SET i, 0
ciclo_i:
    JGE i, m, imprimir
    SET j, 0
ciclo_j:
    JGE j, p, sig_i
    SET suma, 0
    SET k, 0
ciclo_k:
    JGE k, n, guarda
    MAT_LEER a, A, i, k
    MAT_LEER b, B, k, j
    MULM prod, a, b
    ADDM suma, suma, prod
    ADDI k, k, 1
    JMP ciclo_k
guarda:
    MAT_ESCRIBIR C, i, j, suma
    ADDI j, j, 1
    JMP ciclo_j
sig_i:
    ADDI i, i, 1
    JMP ciclo_i

imprimir:
    PRINTS "A ="
    NL
    MAT_IMPRIMIR A
    PRINTS "B ="
    NL
    MAT_IMPRIMIR B
    PRINTS "C = A x B ="
    NL
    MAT_IMPRIMIR C
    HALT

.VAR A, B, C, f, c, v, m, n, p, i, j, k, a, b, prod, suma
