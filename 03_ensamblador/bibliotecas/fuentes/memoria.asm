; =====================================================================
;  memoria.asm - Gestor manual del monticulo (heap) de DUOS
;
;  Biblioteca precompilada: 03_ensamblador/bibliotecas/memoria.lib
;
;  Tecnica: lista libre explicita, primer ajuste, cabecera y pie de bloque,
;  division de bloques y coalescencia inmediata con los vecinos.
;
;  Mapa de un bloque (todos los tamanos en palabras de 64 bits):
;
;      +0   cabecera: (tamano << 1) | usado
;      +8   payload  (si el bloque esta libre: next en +8, prev en +16)
;      ...  payload
;      -8   pie: copia exacta de la cabecera
;
;  El tamano incluye cabecera, payload y pie. El bloque minimo tiene
;  4 palabras (cabecera + next + prev + pie), es decir, 32 bytes.
;
;  El monticulo crece hacia abajo desde DXMM_TOPE (0xF000). El compilador
;  pasa en dx_MM_STACK el valor actual de dx_SPS para no invadir la pila.
;
;  API:
;      dx_MM_SIZE  <- bytes pedidos          (malloc)
;      dx_MM_STACK <- SPS actual             (malloc)
;      CALL dx_mm_malloc
;      dx_MM_RES   -> puntero o 0
;      dx_MM_STATUS-> 0 OK / 1 sin memoria
;
;      dx_MM_ARG   <- puntero                (free)
;      CALL dx_mm_free
;      dx_MM_STATUS-> 0 OK / 2 puntero invalido / 3 doble free
;
;  Estado para el visor:
;      dx_MM_BASE      base actual (direccion mas baja gestionada)
;      dx_MM_LIBRE     cabeza de la lista de bloques libres
;      dx_MM_OP        1 = malloc, 2 = free
;      dx_MM_OP_DIR    direccion del ultimo bloque operado
;      dx_MM_OP_PAL    palabras de payload del ultimo bloque operado
; =====================================================================

.EQU DXMM_TOPE, 0xF000
.EQU DXMM_GUARDA, 256
.EQU DXMM_MIN_PAL, 4

; --------------------------------------------------------- macros internas
; Carga en \d la palabra MEM[\a].
.MACRO DXMM_LOAD d, a
    LOAD \a
    PUSH 65535
    SUB
    LOAD_OFF
    STORE \d
.ENDM

; Escribe el valor \v (variable) en MEM[\d].
.MACRO DXMM_STORE d, v
    LOAD \d
    PUSH 65535
    SUB
    LOAD \v
    SWAP
    STORE_OFF
.ENDM

; Escribe el inmediato \v en MEM[\d].
.MACRO DXMM_STOREI d, v
    LOAD \d
    PUSH 65535
    SUB
    PUSH \v
    SWAP
    STORE_OFF
.ENDM

; =====================================================================
;  malloc(bytes)
; =====================================================================
dx_mm_malloc:
    PUSH 1
    STORE dx_MM_OP
    PUSH 0
    STORE dx_MM_RES
    PUSH 0
    STORE dx_MM_STATUS
    PUSH 0
    STORE dx_MM_OP_PAL

    ; rechaza tamanos negativos (interpretados como enteros con signo)
    LOAD dx_MM_SIZE
    PUSH 0
    SUB
    JLT mm_falla

    ; palabras = (bytes + 7) >> 3
    LOAD dx_MM_SIZE
    PUSH 7
    ADD
    PUSH 3
    SHR
    STORE dx_MM_T0

    ; malloc(0) reserva el bloque minimo
    LOAD dx_MM_T0
    PUSH 0
    SUB
    JNZ mm_tam_ok
    PUSH 1
    STORE dx_MM_T0
mm_tam_ok:
    ; total = payload + cabecera + pie
    LOAD dx_MM_T0
    PUSH 2
    ADD
    STORE dx_MM_T1
    LOAD dx_MM_T1
    PUSH DXMM_MIN_PAL
    SUB
    JLT mm_tam_min
    JMP mm_buscar
mm_tam_min:
    PUSH DXMM_MIN_PAL
    STORE dx_MM_T1

; --------------------------------------------------- primer ajuste
mm_buscar:
    LOAD dx_MM_LIBRE
    STORE dx_MM_CUR
mm_bucle:
    LOAD dx_MM_CUR
    PUSH 0
    SUB
    JZ mm_extender
    DXMM_LOAD dx_MM_HDR, dx_MM_CUR
    LOAD dx_MM_HDR
    PUSH 1
    SHR
    STORE dx_MM_SZ
    LOAD dx_MM_SZ
    LOAD dx_MM_T1
    SUB
    JLT mm_siguiente
    JMP mm_tomar
mm_siguiente:
    LOAD dx_MM_CUR
    PUSH 8
    ADD
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_CUR, dx_MM_T0
    JMP mm_bucle

; ------------------------------------------------ bloque libre encontrado
mm_tomar:
    LOAD dx_MM_CUR
    STORE dx_MM_Q
    CALL dx_mm_quitar_libre

    ; si sobra espacio para un bloque minimo, dividir
    LOAD dx_MM_SZ
    LOAD dx_MM_T1
    SUB
    PUSH DXMM_MIN_PAL
    SUB
    JLT mm_entero

    ; bloque ocupado en la parte baja: tamano T1
    LOAD dx_MM_T1
    PUSH 1
    SHL
    PUSH 1
    OR
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_CUR, dx_MM_HDR
    LOAD dx_MM_T1
    PUSH 8
    MUL
    STORE dx_MM_T2
    LOAD dx_MM_CUR
    LOAD dx_MM_T2
    ADD
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR

    ; resto libre en R
    LOAD dx_MM_CUR
    LOAD dx_MM_T2
    ADD
    STORE dx_MM_R
    LOAD dx_MM_SZ
    LOAD dx_MM_T1
    SUB
    STORE dx_MM_RSZ
    LOAD dx_MM_RSZ
    PUSH 1
    SHL
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_R, dx_MM_HDR
    LOAD dx_MM_RSZ
    PUSH 8
    MUL
    STORE dx_MM_T3
    LOAD dx_MM_R
    LOAD dx_MM_T3
    ADD
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR
    LOAD dx_MM_R
    STORE dx_MM_Q
    CALL dx_mm_insertar_libre

    LOAD dx_MM_CUR
    PUSH 8
    ADD
    STORE dx_MM_RES
    LOAD dx_MM_T1
    PUSH 2
    SUB
    STORE dx_MM_OP_PAL
    JMP mm_fin

; --------------------------------------------- se usa el bloque completo
mm_entero:
    LOAD dx_MM_SZ
    PUSH 1
    SHL
    PUSH 1
    OR
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_CUR, dx_MM_HDR
    LOAD dx_MM_SZ
    PUSH 8
    MUL
    STORE dx_MM_T2
    LOAD dx_MM_CUR
    LOAD dx_MM_T2
    ADD
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR
    LOAD dx_MM_CUR
    PUSH 8
    ADD
    STORE dx_MM_RES
    LOAD dx_MM_SZ
    PUSH 2
    SUB
    STORE dx_MM_OP_PAL
    JMP mm_fin

; ------------------------------------------ extender el monticulo hacia abajo
mm_extender:
    LOAD dx_MM_T1
    PUSH 8
    MUL
    STORE dx_MM_T2
    LOAD dx_MM_T2
    PUSH 65536
    SUB
    JGT mm_falla

    LOAD dx_MM_BASE
    LOAD dx_MM_T2
    SUB
    STORE dx_MM_T3
    LOAD dx_MM_STACK
    PUSH DXMM_GUARDA
    ADD
    STORE dx_MM_T4
    LOAD dx_MM_T3
    LOAD dx_MM_T4
    SUB
    JLT mm_falla

    LOAD dx_MM_T3
    STORE dx_MM_BASE
    LOAD dx_MM_T1
    PUSH 1
    SHL
    PUSH 1
    OR
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_T3, dx_MM_HDR
    LOAD dx_MM_T3
    LOAD dx_MM_T2
    ADD
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR
    LOAD dx_MM_T3
    PUSH 8
    ADD
    STORE dx_MM_RES
    LOAD dx_MM_T1
    PUSH 2
    SUB
    STORE dx_MM_OP_PAL
    JMP mm_fin

mm_falla:
    PUSH 1
    STORE dx_MM_STATUS
    PUSH 0
    STORE dx_MM_RES
mm_fin:
    LOAD dx_MM_RES
    STORE dx_MM_OP_DIR
    RET

; =====================================================================
;  free(puntero)
; =====================================================================
dx_mm_free:
    PUSH 2
    STORE dx_MM_OP
    PUSH 0
    STORE dx_MM_STATUS
    PUSH 0
    STORE dx_MM_OP_PAL
    LOAD dx_MM_ARG
    STORE dx_MM_OP_DIR
    LOAD dx_MM_ARG
    PUSH 0
    SUB
    JZ mm_free_fin

    ; alineacion a 8 bytes
    LOAD dx_MM_ARG
    PUSH 7
    AND
    JNZ mm_free_invalido

    ; B = puntero - cabecera
    LOAD dx_MM_ARG
    PUSH 8
    SUB
    STORE dx_MM_B
    LOAD dx_MM_B
    LOAD dx_MM_BASE
    SUB
    JLT mm_free_invalido

    DXMM_LOAD dx_MM_HDR, dx_MM_B
    LOAD dx_MM_HDR
    PUSH 1
    SHR
    STORE dx_MM_SZ
    LOAD dx_MM_SZ
    PUSH DXMM_MIN_PAL
    SUB
    JLT mm_free_invalido

    LOAD dx_MM_SZ
    PUSH 8
    MUL
    STORE dx_MM_T2
    LOAD dx_MM_B
    LOAD dx_MM_T2
    ADD
    STORE dx_MM_T3
    LOAD dx_MM_T3
    PUSH DXMM_TOPE
    SUB
    JGT mm_free_invalido

    ; el pie debe coincidir con la cabecera
    LOAD dx_MM_T3
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_T4, dx_MM_T0
    LOAD dx_MM_T4
    LOAD dx_MM_HDR
    SUB
    JNZ mm_free_invalido

    LOAD dx_MM_HDR
    PUSH 1
    AND
    STORE dx_MM_USED
    LOAD dx_MM_USED
    PUSH 0
    SUB
    JZ mm_free_doble

    ; marcar libre
    LOAD dx_MM_SZ
    PUSH 1
    SHL
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_B, dx_MM_HDR
    LOAD dx_MM_T3
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR

; --------------------------------------------------- coalescer con izquierda
    LOAD dx_MM_B
    LOAD dx_MM_BASE
    SUB
    JZ mm_sin_izq
    LOAD dx_MM_B
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_T4, dx_MM_T0
    LOAD dx_MM_T4
    PUSH 1
    AND
    JNZ mm_sin_izq
    LOAD dx_MM_T4
    PUSH 1
    SHR
    STORE dx_MM_PSZ
    LOAD dx_MM_PSZ
    PUSH 8
    MUL
    STORE dx_MM_T5
    LOAD dx_MM_B
    LOAD dx_MM_T5
    SUB
    STORE dx_MM_PB
    LOAD dx_MM_PB
    LOAD dx_MM_BASE
    SUB
    JLT mm_sin_izq
    DXMM_LOAD dx_MM_T6, dx_MM_PB
    LOAD dx_MM_T6
    LOAD dx_MM_T4
    SUB
    JNZ mm_sin_izq
    LOAD dx_MM_PB
    STORE dx_MM_Q
    CALL dx_mm_quitar_libre
    LOAD dx_MM_PSZ
    LOAD dx_MM_SZ
    ADD
    STORE dx_MM_SZ
    LOAD dx_MM_PB
    STORE dx_MM_B
    LOAD dx_MM_SZ
    PUSH 8
    MUL
    STORE dx_MM_T2

; --------------------------------------------------- coalescer con derecha
mm_sin_izq:
    LOAD dx_MM_B
    LOAD dx_MM_T2
    ADD
    STORE dx_MM_NB
    LOAD dx_MM_NB
    PUSH DXMM_TOPE
    SUB
    JZ mm_sin_der
    DXMM_LOAD dx_MM_T4, dx_MM_NB
    LOAD dx_MM_T4
    PUSH 1
    AND
    JNZ mm_sin_der
    LOAD dx_MM_T4
    PUSH 1
    SHR
    STORE dx_MM_NSZ
    LOAD dx_MM_NSZ
    PUSH DXMM_MIN_PAL
    SUB
    JLT mm_sin_der
    LOAD dx_MM_NSZ
    PUSH 8
    MUL
    STORE dx_MM_T5
    LOAD dx_MM_NB
    LOAD dx_MM_T5
    ADD
    STORE dx_MM_T6
    LOAD dx_MM_T6
    PUSH DXMM_TOPE
    SUB
    JGT mm_sin_der
    LOAD dx_MM_NB
    STORE dx_MM_Q
    CALL dx_mm_quitar_libre
    LOAD dx_MM_NSZ
    LOAD dx_MM_SZ
    ADD
    STORE dx_MM_SZ
    LOAD dx_MM_SZ
    PUSH 8
    MUL
    STORE dx_MM_T2

; ------------------------------------------ escribir el bloque libre final
mm_sin_der:
    LOAD dx_MM_SZ
    PUSH 1
    SHL
    STORE dx_MM_HDR
    DXMM_STORE dx_MM_B, dx_MM_HDR
    LOAD dx_MM_B
    LOAD dx_MM_T2
    ADD
    PUSH 8
    SUB
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_HDR

    ; si el bloque queda en la base, se devuelve esa memoria al sistema
    LOAD dx_MM_B
    LOAD dx_MM_BASE
    SUB
    JNZ mm_insertar
    LOAD dx_MM_B
    LOAD dx_MM_T2
    ADD
    STORE dx_MM_BASE
    JMP mm_free_ok

mm_insertar:
    LOAD dx_MM_B
    STORE dx_MM_Q
    CALL dx_mm_insertar_libre

mm_free_ok:
    LOAD dx_MM_B
    STORE dx_MM_OP_DIR
    LOAD dx_MM_SZ
    PUSH 2
    SUB
    STORE dx_MM_OP_PAL
    JMP mm_free_fin

mm_free_doble:
    PUSH 3
    STORE dx_MM_STATUS
    JMP mm_free_fin
mm_free_invalido:
    PUSH 2
    STORE dx_MM_STATUS
mm_free_fin:
    RET

; =====================================================================
;  Auxiliares de la lista libre (entrada: dx_MM_Q = bloque)
; =====================================================================
dx_mm_insertar_libre:
    LOAD dx_MM_Q
    PUSH 8
    ADD
    STORE dx_MM_T0
    LOAD dx_MM_LIBRE
    STORE dx_MM_QN
    DXMM_STORE dx_MM_T0, dx_MM_QN

    LOAD dx_MM_Q
    PUSH 16
    ADD
    STORE dx_MM_T0
    DXMM_STOREI dx_MM_T0, 0

    LOAD dx_MM_QN
    PUSH 0
    SUB
    JZ mm_ins_fin
    LOAD dx_MM_QN
    PUSH 16
    ADD
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_Q
mm_ins_fin:
    LOAD dx_MM_Q
    STORE dx_MM_LIBRE
    RET

dx_mm_quitar_libre:
    LOAD dx_MM_Q
    PUSH 8
    ADD
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_QN, dx_MM_T0
    LOAD dx_MM_Q
    PUSH 16
    ADD
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_QP, dx_MM_T0

    LOAD dx_MM_QP
    PUSH 0
    SUB
    JNZ mm_quitar_prev
    LOAD dx_MM_QN
    STORE dx_MM_LIBRE
    JMP mm_quitar_next
mm_quitar_prev:
    LOAD dx_MM_QP
    PUSH 8
    ADD
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_QN
mm_quitar_next:
    LOAD dx_MM_QN
    PUSH 0
    SUB
    JZ mm_quitar_fin
    LOAD dx_MM_QN
    PUSH 16
    ADD
    STORE dx_MM_T0
    DXMM_STORE dx_MM_T0, dx_MM_QP
mm_quitar_fin:
    RET

; =====================================================================
;  Datos exportados
; =====================================================================
dx_MM_BASE:      .WORD 0xF000
dx_MM_LIBRE:     .WORD 0
dx_MM_SIZE:      .WORD 0
dx_MM_STACK:     .WORD 0x1000
dx_MM_RES:       .WORD 0
dx_MM_ARG:       .WORD 0
dx_MM_STATUS:    .WORD 0
dx_MM_OP:        .WORD 0
dx_MM_OP_DIR:    .WORD 0
dx_MM_OP_PAL:    .WORD 0

dx_MM_T0:        .WORD 0
dx_MM_T1:        .WORD 0
dx_MM_T2:        .WORD 0
dx_MM_T3:        .WORD 0
dx_MM_T4:        .WORD 0
dx_MM_T5:        .WORD 0
dx_MM_T6:        .WORD 0
dx_MM_T7:        .WORD 0
dx_MM_HDR:       .WORD 0
dx_MM_SZ:        .WORD 0
dx_MM_USED:      .WORD 0
dx_MM_CUR:       .WORD 0
dx_MM_PREV:      .WORD 0
dx_MM_Q:         .WORD 0
dx_MM_QN:        .WORD 0
dx_MM_QP:        .WORD 0
dx_MM_B:         .WORD 0
dx_MM_R:         .WORD 0
dx_MM_RSZ:       .WORD 0
dx_MM_PSZ:       .WORD 0
dx_MM_NSZ:       .WORD 0
dx_MM_PB:        .WORD 0
dx_MM_NB:        .WORD 0
