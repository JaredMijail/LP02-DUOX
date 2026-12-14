; =====================================================================
;  rutinas.inc - Rutinas comunes de los escenarios de prueba del
;  proyecto final (gestión manual de memoria con malloc/free).
;
;  Se escriben igual que el código que emite el compilador DUOXC
;  (02_compilador/04_yacc_generador/generador.c): CALL/RET nativos,
;  sin macros, y acceso a memoria con LOAD_OFF/STORE_OFF sobre BP = 0xFFFF
;  (dirección - 65535).
;
;  Interfaz:
;      R_X   entrada de imp_int, peek y poke (dirección o número)
;      R_V   valor que escribe poke / que devuelve peek
;
;  Se incluye DESPUÉS del HALT de cada escenario.
; =====================================================================

; ---------------------------------------------------------------------
; imp_int: imprime R_X como entero sin signo en decimal
; ---------------------------------------------------------------------
imp_int:
    LOAD R_X
    PUSH 0
    ADD                 ; Z = (R_X == 0)
    JNZ ii_nz
    PUSH 48
    OUT
    RET
ii_nz:
    PUSH 0
    STORE R_N
ii_div:
    LOAD R_X
    PUSH 0
    ADD
    JZ ii_out
    PUSH 10
    LOAD R_X
    MOD                 ; TOS = R_X % 10
    PUSH 48
    ADD
    STORE R_D
    LOAD R_N            ; ii_buf[R_N] = R_D
    PUSH 8
    MUL
    PUSH ii_buf
    ADD
    PUSH 65535
    SUB
    LOAD R_D
    SWAP
    STORE_OFF
    LOAD R_N
    PUSH 1
    ADD
    STORE R_N
    PUSH 10
    LOAD R_X
    DIV                 ; TOS = R_X // 10
    STORE R_X
    JMP ii_div
ii_out:                 ; imprime los dígitos al revés
    LOAD R_N
    PUSH 0
    ADD
    JZ ii_fin
    LOAD R_N
    PUSH 1
    SUB
    STORE R_N
    LOAD R_N
    PUSH 8
    MUL
    PUSH ii_buf
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    OUT
    JMP ii_out
ii_fin:
    RET

; ---------------------------------------------------------------------
; imp_hex: imprime R_X como 0xHHHH (4 dígitos hexadecimales)
; ---------------------------------------------------------------------
imp_hex:
    PUSH 48
    OUT
    PUSH 120
    OUT
    PUSH 12
    STORE R_N           ; desplazamiento: 12, 8, 4, 0
ih_bucle:
    LOAD R_X
    LOAD R_N
    SHR                 ; TOS = R_X >> R_N   (SHR: NOS >> TOS)
    PUSH 15
    AND
    STORE R_D           ; R_D = dígito (0..15)
    LOAD R_D
    PUSH 10
    SUB                 ; TOS = R_D - 10     (SUB: NOS - TOS)
    PUSH 63
    SHR                 ; 1 si R_D - 10 es negativo, es decir R_D < 10
    JNZ ih_digito
    LOAD R_D
    PUSH 55             ; 'A' - 10
    ADD
    OUT
    JMP ih_sig
ih_digito:
    LOAD R_D
    PUSH 48             ; '0'
    ADD
    OUT
ih_sig:
    LOAD R_N
    PUSH 0
    ADD
    JZ ih_fin
    LOAD R_N
    PUSH 4
    SUB
    STORE R_N
    JMP ih_bucle
ih_fin:
    RET

; ---------------------------------------------------------------------
; peek: R_V <- MEM[R_X]          poke: MEM[R_X] <- R_V
; ---------------------------------------------------------------------
peek:
    LOAD R_X
    PUSH 65535
    SUB
    LOAD_OFF
    STORE R_V
    RET

poke:
    LOAD R_X
    PUSH 65535
    SUB
    LOAD R_V
    SWAP
    STORE_OFF
    RET

; ---------------------------------------------------------------------
; nl: salto de línea
; ---------------------------------------------------------------------
nl:
    PUSH 10
    OUT
    RET

.VAR R_X, R_V, R_N, R_D
ii_buf: .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
