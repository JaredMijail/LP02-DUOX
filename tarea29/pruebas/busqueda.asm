; =====================================================================
;  busqueda.asm - Busqueda binaria en una lista ordenada con la libreria
;  LP02 - Tarea 29 - Grupo F
;
;  La lista se construye con VEC_AGREGARI (cuadrados 0, 1, 4, ..., 225) y
;  se buscan varias claves: algunas estan y otras no.
; =====================================================================
#include <macros.inc>
#include <estructuras.inc>

    ED_INICIAR

    VEC_NUEVOI L, 16
    SET i, 0
construye:                  ; L = [0, 1, 4, 9, ..., 225]
    JGEI i, 16, listo
    MULM x, i, i
    VEC_AGREGAR L, x
    ADDI i, i, 1
    JMP construye
listo:
    PRINTS "Lista: "
    VEC_IMPRIMIR L
    NL

    VEC_DESDE claves, tabla_claves
    VEC_LONG nc, claves
    SET c, 0
cada_clave:
    JGE c, nc, fin
    VEC_LEER clave, claves, c

    ; ---- busqueda binaria en L[lo:hi)
    SET lo, 0
    VEC_LONG hi, L
busca:
    JGE lo, hi, no_esta
    ADDM mid, lo, hi
    DIVI mid, mid, 2
    VEC_LEER x, L, mid
    JEQ x, clave, esta
    JLT x, clave, derecha
    MOV hi, mid             ; la clave esta a la izquierda
    JMP busca
derecha:
    ADDI lo, mid, 1
    JMP busca
esta:
    PRINTS "Clave "
    ED_IMPRIMIR_ENTERO clave
    PRINTS ": encontrada en la posicion "
    ED_IMPRIMIR_ENTERO mid
    NL
    JMP otra
no_esta:
    PRINTS "Clave "
    ED_IMPRIMIR_ENTERO clave
    PRINTS ": no esta en la lista"
    NL
otra:
    ADDI c, c, 1
    JMP cada_clave
fin:
    HALT

.VAR L, claves, nc, c, clave, i, x, lo, hi, mid
tabla_claves: .WORD 6, 6, 49, 0, 225, 50, 144, 7
