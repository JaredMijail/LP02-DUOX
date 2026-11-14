; =====================================================================
;  mezclas.asm - Ordenamiento por mezclas (merge sort) con la libreria
;  LP02 - Tarea 29 - Grupo F
;
;  Version iterativa (de abajo hacia arriba): mezcla tramos de ancho
;  1, 2, 4, ... alternando entre la lista A y una lista auxiliar B.
; =====================================================================
#include <macros.inc>
#include <estructuras.inc>

    ED_INICIAR

    VEC_DESDE A, datos
    VEC_LONG n, A
    VEC_NUEVO B, n          ; lista auxiliar con la misma capacidad
    VEC_FIJARLONG B, n

    PRINTS "Lista original: "
    VEC_IMPRIMIR A
    NL

    SET ancho, 1
pasada:                     ; mientras ancho < n
    JGE ancho, n, terminado
    SET i, 0
tramo:                      ; para i = 0, 2*ancho, 4*ancho, ... < n
    JGE i, n, fin_pasada
    MOV lo, i
    ADDM mid, i, ancho      ; mid = min(i + ancho, n)
    JLE mid, n, mid_ok
    MOV mid, n
mid_ok:
    ADDM hi, mid, ancho     ; hi = min(mid + ancho, n)
    JLE hi, n, hi_ok
    MOV hi, n
hi_ok:
    ; ---- mezcla A[lo:mid] y A[mid:hi] en B[lo:hi]
    MOV p, lo
    MOV q, mid
    MOV k, lo
mezcla:
    JGE k, hi, fin_mezcla
    JGE p, mid, toma_q      ; el tramo izquierdo se acabo
    JGE q, hi, toma_p       ; el tramo derecho se acabo
    VEC_LEER x, A, p
    VEC_LEER y, A, q
    JLE x, y, toma_p        ; <= conserva el orden de los iguales (estable)
toma_q:
    VEC_LEER x, A, q
    VEC_ESCRIBIR B, k, x
    ADDI q, q, 1
    JMP siguiente
toma_p:
    VEC_LEER x, A, p
    VEC_ESCRIBIR B, k, x
    ADDI p, p, 1
siguiente:
    ADDI k, k, 1
    JMP mezcla
fin_mezcla:
    ADDM i, i, ancho
    ADDM i, i, ancho
    JMP tramo
fin_pasada:
    MOV t, A                ; intercambia los papeles de A y B
    MOV A, B
    MOV B, t
    MULI ancho, ancho, 2
    JMP pasada

terminado:
    PRINTS "Lista ordenada: "
    VEC_IMPRIMIR A
    NL
    HALT

; ------------------------------------------------------------------ datos
.VAR A, B, n, ancho, i, lo, mid, hi, p, q, k, x, y, t
datos:  .WORD 12, 12, 38, 27, 43, 3, 9, 82, 10, 3, 55, 1, 70, 16
