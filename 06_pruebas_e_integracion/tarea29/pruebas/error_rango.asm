; =====================================================================
;  error_rango.asm - Verificacion de limites de la libreria
;  LP02 - Tarea 29 - Grupo F
;  Lee la posicion 3 de una lista de longitud 3: la libreria debe detener
;  la maquina con un mensaje en lugar de leer memoria ajena.
; =====================================================================
#include <macros.inc>
#include <estructuras.inc>

    ED_INICIAR
    VEC_NUEVOI L, 5
    VEC_AGREGARI L, 10
    VEC_AGREGARI L, 20
    VEC_AGREGARI L, 30
    PRINTS "L = "
    VEC_IMPRIMIR L
    NL
    SET i, 3
    PRINTS "Leyendo L[3]..."
    NL
    VEC_LEER x, L, i
    PRINTS "Esto no debe imprimirse"
    HALT

.VAR L, i, x
