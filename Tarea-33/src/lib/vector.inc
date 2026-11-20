; =====================================================================
;  vector.inc  -  Vectores (listas) de enteros de 64 bits para DUOS
;
;  Modelo: handles (1..VEC_MAX).  Cada handle tiene un descriptor en
;  DS_VEC_TAB con cuatro palabras:
;
;      +0  base    direccion del primer elemento en DS_VEC_DAT
;      +8  len     numero de elementos usados
;      +16 cap     capacidad (VEC_CAP)
;      +24 usado   0 = libre, 1 = creado
;
;  Los elementos viven en una zona estatica, uno por palabra de 64
;  bits.  Como el ISA no tiene direccionamiento indirecto, las rutinas
;  que calculan una direccion en tiempo de ejecucion parchean el
;  operando de una instruccion LOAD/STORE (automodificacion).  Es el
;  mismo recurso que usan los ensambladores para los punteros.
;
;  API (todas las variables son etiquetas .VAR, no literales):
;
;      VEC_NUEVO    h, n          crea el vector h con n elementos en 0
;      VEC_LEN      h, d          d <- longitud
;      VEC_GET      h, i, d       d <- h[i]
;      VEC_SET      h, i, x       h[i] <- x
;      VEC_PUSH     h, x          agrega x al final
;      VEC_POP      h, d          d <- ultimo y lo elimina
;      VEC_BUSCAR   h, x, d       d <- indice de x, o -1
;      VEC_ESTADO   d             d <- ultimo codigo de error
;      VEC_COMPARACIONES d        d <- comparaciones de la ultima mezcla
;      VEC_MEZCLA   h             ordena con el algoritmo de mezclas
;      VEC_IMPRIMIR h             imprime [a, b, ...]
; =====================================================================

#ifndef VECTOR_INC
#define VECTOR_INC

#include "ds.h"

; ---------------------------------------------------- API publica
.MACRO VEC_NUEVO h, n
    SET DVI_OP, DSV_NUEVO
    MOV DVI_H, \h
    MOV DVI_N, \n
    CALL V_DS_VEC
.ENDM

.MACRO VEC_LEN h, d
    SET DVI_OP, DSV_LEN
    MOV DVI_H, \h
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_GET h, i, d
    SET DVI_OP, DSV_GET
    MOV DVI_H, \h
    MOV DVI_I, \i
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_SET h, i, x
    SET DVI_OP, DSV_SET
    MOV DVI_H, \h
    MOV DVI_I, \i
    MOV DVI_X, \x
    CALL V_DS_VEC
.ENDM

.MACRO VEC_PUSH h, x
    SET DVI_OP, DSV_PUSH
    MOV DVI_H, \h
    MOV DVI_X, \x
    CALL V_DS_VEC
.ENDM

.MACRO VEC_POP h, d
    SET DVI_OP, DSV_POP
    MOV DVI_H, \h
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_BUSCAR h, x, d
    SET DVI_OP, DSV_BUSCAR
    MOV DVI_H, \h
    MOV DVI_X, \x
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_ESTADO d
    SET DVI_OP, DSV_ESTADO
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_COMPARACIONES d
    SET DVI_OP, DSV_CMP
    CALL V_DS_VEC
    MOV \d, DVI_R
.ENDM

.MACRO VEC_MEZCLA h
    SET DVA_OP, DSA_MEZCLA
    MOV DVA_H, \h
    CALL V_DS_VALG
.ENDM

.MACRO VEC_IMPRIMIR h
    SET DVA_OP, DSA_IMPRIMIR
    MOV DVA_H, \h
    CALL V_DS_VALG
.ENDM

; ---------------------------------------------------- implementacion
;  VEC_RUTINAS se expande una sola vez, despues del HALT.
.MACRO VEC_RUTINAS

; ============================ servicio de vectores (V_DS_VEC)
ds_vec_servicio:
    JEQI DVI_OP, DSV_NUEVO,   dsv_nuevo
    JEQI DVI_OP, DSV_GET,     dsv_get
    JEQI DVI_OP, DSV_SET,     dsv_set
    JEQI DVI_OP, DSV_LEN,     dsv_len
    JEQI DVI_OP, DSV_PUSH,    dsv_push
    JEQI DVI_OP, DSV_POP,     dsv_pop
    JEQI DVI_OP, DSV_ESTADO,  dsv_estado
    JEQI DVI_OP, DSV_BUSCAR,  dsv_buscar
    JEQI DVI_OP, DSV_CMP,     dsv_cmp
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- crear
;  DVI_H = handle, DVI_N = longitud inicial
dsv_nuevo:
    DS_RANGO_V                    ; valida 1 <= h <= VEC_MAX
    JEQI DS_ERR, DS_OK, dsv_nuevo_rango
    JMP dsv_fin
dsv_nuevo_rango:
    JGTI DVI_N, VEC_CAP, dsv_err_cap
    ; descriptor: dir0 = DS_VEC_TAB + (h-1)*32
    SUBI DSU_DIR0, DVI_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_VEC_TAB
    ; base = DS_VEC_DAT + (h-1)*VEC_CAP*8
    SUBI DSU_BASE, DVI_H, 1
    MULI DSU_BASE, DSU_BASE, VEC_CAP*8
    ADDI DSU_BASE, DSU_BASE, DS_VEC_DAT
    ; campo base
    MOV DSU_DIR, DSU_DIR0
    MOV DSU_VAL, DSU_BASE
    DS_ESCRIBE
    ; campo len
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DVI_N
    DS_ESCRIBE
    ; campo cap
    ADDI DSU_DIR, DSU_DIR0, 16
    SET DSU_VAL, VEC_CAP
    DS_ESCRIBE
    ; campo usado
    ADDI DSU_DIR, DSU_DIR0, 24
    SET DSU_VAL, 1
    DS_ESCRIBE
    ; elementos a cero
    SET DSU_I, 0
dsv_nuevo_cero:
    JGE DSU_I, DVI_N, dsv_nuevo_listo
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    SET DSU_VAL, 0
    DS_ESCRIBE
    ADDI DSU_I, DSU_I, 1
    JMP dsv_nuevo_cero
dsv_nuevo_listo:
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- leer h[i]
dsv_get:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; len
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_indice
    MOV DSU_DIR, DSU_DIR0          ; base
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- escribir h[i]
dsv_set:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_indice
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DVI_X
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- longitud
dsv_len:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- push
dsv_push:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; len
    DS_LEE
    MOV DVI_I, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16     ; cap
    DS_LEE
    JGE DVI_I, DSU_VAL, dsv_err_cap
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; h[len] = x
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DVI_X
    DS_ESCRIBE
    ; len = len + 1
    ADDI DSU_DIR, DSU_DIR0, 8
    ADDI DSU_VAL, DVI_I, 1
    DS_ESCRIBE
    MOV DVI_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- pop
dsv_pop:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JEQI DSU_VAL, 0, dsv_err_vacio
    MOV DVI_I, DSU_VAL
    SUBI DVI_I, DVI_I, 1
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; leer h[len-1]
    MULI DSU_DIR, DVI_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DVI_R, DSU_VAL
    ; len = len - 1
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DVI_I
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- estado
dsv_estado:
    MOV DVI_R, DS_ERR
    JMP dsv_fin

; ---------------------------------------------------- busqueda lineal
dsv_buscar:
    DS_PREP_V
    JNEI DS_ERR, DS_OK, dsv_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DVI_N, DSU_VAL
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    SET DSU_I, 0
dsv_buscar_ciclo:
    JGE DSU_I, DVI_N, dsv_buscar_no
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    JEQ DSU_VAL, DVI_X, dsv_buscar_si
    ADDI DSU_I, DSU_I, 1
    JMP dsv_buscar_ciclo
dsv_buscar_si:
    MOV DVI_R, DSU_I
    SET DS_ERR, DS_OK
    JMP dsv_fin
dsv_buscar_no:
    SET DVI_R, -1
    SET DS_ERR, DS_OK
    JMP dsv_fin

; ---------------------------------------------------- comparaciones
dsv_cmp:
    MOV DVI_R, DS_CMP
    JMP dsv_fin

; ---------------------------------------------------- errores
dsv_err_handle:
    SET DS_ERR, DS_E_HANDLE
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_indice:
    SET DS_ERR, DS_E_INDICE
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_cap:
    SET DS_ERR, DS_E_CAPACIDAD
    SET DVI_R, 0
    JMP dsv_fin
dsv_err_vacio:
    SET DS_ERR, DS_E_VACIO
    SET DVI_R, 0
    JMP dsv_fin
dsv_fin:
    IRET

; ============================ algoritmos de vector (V_DS_VALG)
ds_valg_servicio:
    JEQI DVA_OP, DSA_MEZCLA,   dsv_mezcla
    JEQI DVA_OP, DSA_IMPRIMIR, dsv_imprimir
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- mezcla (merge sort)
;  Ordenamiento estable iterativo (bottom-up):
;    para ancho = 1, 2, 4, ... < n
;      para cada bloque [l, r) de 2*ancho
;        mezclar [l, mid) y [mid, r) en MS_AUX
;        copiar MS_AUX[l..r) de vuelta al vector
;  Las comparaciones se cuentan en DS_CMP.
dsv_mezcla:
    VEC_LEN DVA_H, MS_N
    SET DS_CMP, 0
    JLTI MS_N, 2, dsv_mezcla_fin
    SET MS_W, 1
dsv_ms_ancho:
    JGE MS_W, MS_N, dsv_mezcla_fin
    SET MS_L, 0
dsv_ms_bloque:
    JGE MS_L, MS_N, dsv_ms_sig_ancho
    ; mid = min(l + w, n)
    ADDM MS_MID, MS_L, MS_W
    JLE MS_MID, MS_N, dsv_ms_mid_ok
    MOV MS_MID, MS_N
dsv_ms_mid_ok:
    ; r = min(l + 2w, n)
    MULI MS_TMP, MS_W, 2
    ADDM MS_R, MS_L, MS_TMP
    JLE MS_R, MS_N, dsv_ms_r_ok
    MOV MS_R, MS_N
dsv_ms_r_ok:
    MOV MS_I, MS_L
    MOV MS_J, MS_MID
    MOV MS_K, MS_L
dsv_ms_mezcla:
    JGE MS_K, MS_R, dsv_ms_copia
    JGE MS_I, MS_MID, dsv_ms_toma_j
    JGE MS_J, MS_R, dsv_ms_toma_i
    VEC_GET DVA_H, MS_I, MS_A
    VEC_GET DVA_H, MS_J, MS_B
    ADDI DS_CMP, DS_CMP, 1
    JLE MS_A, MS_B, dsv_ms_toma_i
    JMP dsv_ms_toma_j
dsv_ms_toma_i:
    VEC_GET DVA_H, MS_I, MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_ms_guarda
dsv_ms_toma_j:
    VEC_GET DVA_H, MS_J, MS_TMPVAL
    ADDI MS_J, MS_J, 1
dsv_ms_guarda:
    ; MS_AUX[k] = valor
    MULI MS_TMP, MS_K, 8
    ADDI MS_TMP, MS_TMP, MS_AUX
    LOAD MS_TMP
    STORE dsv_ms_aux_st+1
    LOAD MS_TMPVAL
dsv_ms_aux_st:
    STORE 0
    ADDI MS_K, MS_K, 1
    JMP dsv_ms_mezcla
dsv_ms_copia:
    ; copiar MS_AUX[l..r) al vector
    MOV MS_I, MS_L
dsv_ms_copia_ciclo:
    JGE MS_I, MS_R, dsv_ms_copia_fin
    MULI MS_TMP, MS_I, 8
    ADDI MS_TMP, MS_TMP, MS_AUX
    LOAD MS_TMP
    STORE dsv_ms_aux_ld+1
dsv_ms_aux_ld:
    LOAD 0
    STORE MS_TMPVAL
    VEC_SET DVA_H, MS_I, MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_ms_copia_ciclo
dsv_ms_copia_fin:
    MULI MS_TMP, MS_W, 2
    ADDM MS_L, MS_L, MS_TMP
    JMP dsv_ms_bloque
dsv_ms_sig_ancho:
    MULI MS_W, MS_W, 2
    JMP dsv_ms_ancho
dsv_mezcla_fin:
    IRET

; ---------------------------------------------------- imprimir vector
dsv_imprimir:
    MOV MS_H, DVA_H
    VEC_LEN MS_H, MS_N
    PRINTS "["
    SET MS_I, 0
dsv_imp_ciclo:
    JGE MS_I, MS_N, dsv_imp_fin
    JEQI MS_I, 0, dsv_imp_sin_coma
    PRINTS ", "
dsv_imp_sin_coma:
    VEC_GET MS_H, MS_I, MS_TMPVAL
    DS_PRINTI MS_TMPVAL
    ADDI MS_I, MS_I, 1
    JMP dsv_imp_ciclo
dsv_imp_fin:
    PRINTS "]"
    IRET

; ---------------------------------------------------- datos
DS_VEC_TAB:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
DS_VEC_DAT:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

; estado del algoritmo de mezcla
.VAR MS_H, MS_N, MS_W, MS_L, MS_MID, MS_R, MS_I, MS_J, MS_K
.VAR MS_A, MS_B, MS_TMPVAL, MS_TMP
MS_AUX:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

.ENDM

#endif
