; =====================================================================
;  Escenario 3 - Fragmentación externa, división de bloques y
;  coalescencia
;
;  Programa DUOXC equivalente:
;
;      proc main() {
;          int* a = malloc(32);   int* b = malloc(64);   int* c = malloc(32);
;          int* d = malloc(64);   int* e = malloc(32);
;          free(b);  free(d);         // dos huecos de 64 B separados -> fragmentación
;          int* x = malloc(16);       // primer ajuste: divide el hueco de d
;          free(c);                   // c se fusiona con el resto de d y con b
;          int* y = malloc(128);      // cabe en el hueco fusionado (sin crecer)
;          free(x); free(y); free(a); free(e);
;          halt;
;      }
;
;  La pregunta que responde: ¿la coalescencia permite atender una reserva
;  más grande que cualquiera de los huecos originales sin agrandar el
;  montículo?
;
;  Ejecutar:  py 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario3_fragmentacion.asm --heap
; =====================================================================
#include <memoria>

inicio:
    PUSH __FIN_IMAGEN
    STORE dx_SPS

    PUSH 32
    STORE tam
    CALL reservar
    LOAD res
    STORE a
    PUSH 64
    STORE tam
    CALL reservar
    LOAD res
    STORE b
    PUSH 32
    STORE tam
    CALL reservar
    LOAD res
    STORE c
    PUSH 64
    STORE tam
    CALL reservar
    LOAD res
    STORE d
    PUSH 32
    STORE tam
    CALL reservar
    LOAD res
    STORE e
foto_1:                     ; cinco bloques ocupados

    LOAD b
    STORE ptr
    CALL liberar
    LOAD d
    STORE ptr
    CALL liberar
foto_2:                     ; dos huecos separados (fragmentación)

    PUSH 16
    STORE tam
    CALL reservar
    LOAD res
    STORE x
foto_3:                     ; el hueco de d se divide

    LOAD c
    STORE ptr
    CALL liberar
foto_4:                     ; coalescencia: resto de d + c + b

    PUSH 128
    STORE tam
    CALL reservar
    LOAD res
    STORE y
    PRINTS "base tras malloc(128) = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl
foto_5:                     ; y ocupa el hueco fusionado

    LOAD x
    STORE ptr
    CALL liberar
    LOAD y
    STORE ptr
    CALL liberar
    LOAD a
    STORE ptr
    CALL liberar
    LOAD e
    STORE ptr
    CALL liberar
    PRINTS "base final = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl
foto_6:                     ; montículo vacío
    HALT

; ---------------------------------------------------------------------
; reservar: res = malloc(tam) e imprime "malloc(tam) -> res"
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
    STORE R_X
    CALL imp_int
    PRINTS ") -> "
    LOAD res
    STORE R_X
    CALL imp_hex
    CALL nl
    RET

; ---------------------------------------------------------------------
; liberar: free(ptr) e imprime "free(ptr) -> estado"
; ---------------------------------------------------------------------
liberar:
    LOAD ptr
    STORE dx_MM_ARG
    CALL dx_mm_free
    PRINTS "free("
    LOAD ptr
    STORE R_X
    CALL imp_hex
    PRINTS ") -> estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl
    RET

#include "rutinas.inc"

.VAR dx_SPS, tam, res, ptr, a, b, c, d, e, x, y
