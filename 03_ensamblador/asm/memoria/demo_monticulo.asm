; =====================================================================
;  demo_monticulo.asm - Demostracion visual del monticulo (malloc/free)
;
;  Reserva tres bloques y libera el del medio. En el visor:
;
;      python3 04_cargador/ejecutar.py 03_ensamblador/asm/memoria/demo_monticulo.asm --visor
;
;  La pestaña "Montículo (heap)" debe mostrar:
;      ocupado   a
;      libre     b   (con enlaces next/prev)
;      ocupado   c
; =====================================================================
#include <memoria>

    ; valor de SPS para el control pila/monticulo (en un programa real es dx_SPS)
    PUSH 0x3000
    STORE dx_MM_STACK

    ; a = malloc(32)
    PUSH 32
    STORE dx_MM_SIZE
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE a

    ; b = malloc(24)
    PUSH 24
    STORE dx_MM_SIZE
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE b

    ; c = malloc(16)
    PUSH 16
    STORE dx_MM_SIZE
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE c

    ; free(b): queda un hueco reutilizable entre a y c
    LOAD b
    STORE dx_MM_ARG
    CALL dx_mm_free

    HALT

.VAR a, b, c
