; =====================================================================
;  io.inc  -  Impresion de enteros para DUOXDS
;
;  Se evita depender del FPU: los digitos se obtienen con DIV/MOD y se
;  guardan en una pequena zona de memoria; luego se emiten en orden
;  inverso con OUT.  La lectura del buffer usa el mismo mecanismo de
;  parcheo de operandos que el resto de la libreria.
; =====================================================================

#ifndef IO_INC
#define IO_INC

#include "ds.h"

.MACRO IO_RUTINAS

ds_io_servicio:
    JEQI DSI_OP, DSI_PRINTI, dsio_printi
    JEQI DSI_OP, DSI_PRINTU, dsio_printu
    JEQI DSI_OP, DSI_NL,     dsio_nl
    JEQI DSI_OP, DSI_CHAR,   dsio_char
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- entero con signo
dsio_printi:
    SHRI DSI_SIG, DSI_VAL, 63
    JEQI DSI_SIG, 0, dsio_printu
    PUSH 45                       ; '-'
    OUT
    RSUBI DSI_VAL, UNOS64, DSI_VAL
    ADDI DSI_VAL, DSI_VAL, 1
    JMP dsio_printu

; ---------------------------------------------------- entero sin signo
dsio_printu:
    JEQI DSI_VAL, 0, dsio_cero
    SET DSI_I, 0
dsio_digito:
    MODI DSI_DIG, DSI_VAL, 10
    ADDI DSI_DIG, DSI_DIG, 48
    MULI DSI_DIR, DSI_I, 8
    ADDI DSI_DIR, DSI_DIR, DS_IO_BUF
    LOAD DSI_DIR
    STORE dsio_st+1
    LOAD DSI_DIG
dsio_st:
    STORE 0
    DIVI DSI_VAL, DSI_VAL, 10
    ADDI DSI_I, DSI_I, 1
    JNEI DSI_VAL, 0, dsio_digito
dsio_emite:
    JEQI DSI_I, 0, dsio_fin
    SUBI DSI_I, DSI_I, 1
    MULI DSI_DIR, DSI_I, 8
    ADDI DSI_DIR, DSI_DIR, DS_IO_BUF
    LOAD DSI_DIR
    STORE dsio_ld+1
dsio_ld:
    LOAD 0
    OUT
    JMP dsio_emite
dsio_cero:
    PUSH 48
    OUT
dsio_fin:
    IRET

; ---------------------------------------------------- salto de linea
dsio_nl:
    PUSH 10
    OUT
    IRET

; ---------------------------------------------------- un caracter
dsio_char:
    LOAD DSI_VAL
    OUT
    IRET

; ---------------------------------------------------- datos
DS_IO_BUF:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

.ENDM

#endif
