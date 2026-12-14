; =====================================================================
;  Escenario 4 - Errores y límites: doble free, punteros inválidos,
;  tamaño negativo, falta de memoria y frontera pila/montículo
;
;  Programa DUOXC equivalente (cada error se prueba por separado, porque
;  el compilador detiene el programa con un mensaje cuando free falla):
;
;      int* p = malloc(24);  int* q = malloc(24);      // q queda en la base
;      free(p);  free(p);                               // doble free    -> estado 3
;      free(q + 1);                                     // no es inicio  -> 2 esperado
;      free(q);  free(q);                               // doble free del bloque
;                                                       // de la base    -> estado 2
;      free(12345);                                     // no alineado   -> estado 2
;      free(0x2000);                                    // fuera del heap -> estado 2
;      malloc(-8);                                      // tamaño inválido -> null
;      malloc(60000);                                   // no cabe       -> null
;      while malloc(1024) != null do n += 1; done      // agotamiento
;
;  Aquí se llama directamente a memoria.lib y se imprime dx_MM_STATUS:
;      0 = OK, 1 = sin memoria / tamaño inválido, 2 = puntero inválido,
;      3 = doble free.
;
;  Ejecutar:  py 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario4_errores_limites.asm --heap
; =====================================================================
#include <memoria>

inicio:
    PUSH __FIN_IMAGEN
    STORE dx_SPS

    ; ---- p queda arriba y q en la base del montículo
    PUSH 24
    STORE tam
    CALL reservar
    LOAD res
    STORE p
    PUSH 24
    STORE tam
    CALL reservar
    LOAD res
    STORE q

    ; ---- doble free de un bloque que sigue dentro del montículo
    LOAD p
    STORE ptr
    PRINTS "free(p)          "
    CALL liberar
    PRINTS "free(p) otra vez "
    CALL liberar

    ; ---- puntero que no es el inicio de un bloque
    LOAD q
    PUSH 8
    ADD
    STORE ptr
    PRINTS "free(q + 8)      "
    CALL liberar

    ; ---- doble free del bloque de la base: el primer free devuelve el
    ;      tramo (la base sube) y el segundo ya cae fuera del montículo
    LOAD q
    STORE ptr
    PRINTS "free(q)          "
    CALL liberar
    PRINTS "free(q) otra vez "
    CALL liberar
    PRINTS "base = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl

    ; ---- puntero no alineado a 8
    PUSH 12345
    STORE ptr
    PRINTS "free(12345)      "
    CALL liberar

    ; ---- puntero fuera del montículo
    PUSH 0x2000
    STORE ptr
    PRINTS "free(0x2000)     "
    CALL liberar
foto_1:                     ; los errores no dañaron el montículo

    ; ---- tamaño negativo
    PUSH 0
    PUSH 8
    SUB                     ; TOS = 0 - 8 = -8
    STORE tam
    CALL reservar

    ; ---- pedido que no cabe
    PUSH 60000
    STORE tam
    CALL reservar
    PRINTS "base sin cambios = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl

    ; ---- agotamiento: malloc(1024) hasta que devuelva null
    PUSH 0
    STORE n
agotar:
    PUSH 1024
    STORE dx_MM_SIZE
    LOAD dx_SPS
    STORE dx_MM_STACK
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    PUSH 0
    ADD
    JZ agotado
    LOAD n
    PUSH 1
    ADD
    STORE n
    JMP agotar
agotado:
    PRINTS "bloques de 1024 B reservados = "
    LOAD n
    STORE R_X
    CALL imp_int
    CALL nl
    PRINTS "ultimo malloc(1024) -> null, estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl
    PRINTS "fin de la pila (dx_SPS) = "
    LOAD dx_SPS
    STORE R_X
    CALL imp_hex
    PRINTS ", base del monticulo = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl
    PRINTS "separacion pila-monticulo = "
    LOAD dx_MM_BASE
    LOAD dx_SPS
    SUB                     ; base - SPS (debe ser >= 256)
    STORE R_X
    CALL imp_int
    PRINTS " bytes"
    CALL nl
foto_2:                     ; montículo lleno

    ; ---- libera los n bloques desde la base (el de la base siempre es
    ;      el último reservado)
    PUSH 0
    STORE fallos
devolver:
    LOAD n
    PUSH 0
    ADD
    JZ devuelto
    LOAD dx_MM_BASE
    PUSH 8
    ADD
    STORE dx_MM_ARG
    CALL dx_mm_free
    LOAD dx_MM_STATUS
    LOAD fallos
    ADD
    STORE fallos
    LOAD n
    PUSH 1
    SUB
    STORE n
    JMP devolver
devuelto:
    PRINTS "liberar los bloques -> errores "
    LOAD fallos
    STORE R_X
    CALL imp_int
    PRINTS ", base final = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl
foto_3:                     ; montículo vacío
    HALT

; ---------------------------------------------------------------------
reservar:
    LOAD tam
    STORE dx_MM_SIZE
    LOAD dx_SPS
    STORE dx_MM_STACK
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE res
    PRINTS "malloc("
    LOAD tam
    PUSH 63
    SHR
    JZ res_pos
    PRINTS "-"
    PUSH 0
    LOAD tam
    SUB                     ; 0 - tam
    STORE R_X
    JMP res_num
res_pos:
    LOAD tam
    STORE R_X
res_num:
    CALL imp_int
    PRINTS ") -> "
    LOAD res
    PUSH 0
    ADD
    JZ res_null
    LOAD res
    STORE R_X
    CALL imp_hex
    JMP res_est
res_null:
    PRINTS "null"
res_est:
    PRINTS ", estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl
    RET

liberar:
    LOAD ptr
    STORE dx_MM_ARG
    CALL dx_mm_free
    PRINTS "-> estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl
    RET

#include "rutinas.inc"

.VAR dx_SPS, tam, res, ptr, p, q, n, fallos
