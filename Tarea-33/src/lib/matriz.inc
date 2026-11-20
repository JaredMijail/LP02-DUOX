; =====================================================================
;  matriz.inc  -  Matrices de enteros de 64 bits para DUOS
;
;  Descriptor (DS_MAT_TAB), cuatro palabras por handle:
;
;      +0  base    direccion de la matriz en DS_MAT_DAT (fila mayor)
;      +8  fil     numero de filas
;      +16 col     numero de columnas
;      +24 usado   0 = libre, 1 = creada
;
;  Los elementos se guardan por filas: A[i][j] esta en
;  base + (i*col + j)*8.
;
;  API (los argumentos son variables .VAR):
;
;      MAT_NUEVO    h, f, c       crea h como matriz f x c en cero
;      MAT_GET      h, i, j, d    d <- h[i][j]
;      MAT_SET      h, i, j, x    h[i][j] <- x
;      MAT_DIM      h, df, dc     df, dc <- filas y columnas
;      MAT_CARGA    h, src        copia fil*col palabras desde src
;      MAT_ESTADO   d             d <- ultimo codigo de error
;      MAT_MUL      a, b, c       c <- a * b   (c ya creada)
;      MAT_MULV     a, v, r       r <- a * v   (r ya creado)
;      MAT_IDENT    h             h <- identidad
;      MAT_TRASP    a, b          b <- a^T     (b ya creada)
;      MAT_IMPRIMIR h             imprime la matriz
; =====================================================================

#ifndef MATRIZ_INC
#define MATRIZ_INC

#include "vector.inc"

; ---------------------------------------------------- API publica
.MACRO MAT_NUEVO h, f, c
    SET DMA_OP, DSM_NUEVO
    MOV DMA_H, \h
    MOV DMA_F, \f
    MOV DMA_C, \c
    CALL V_DS_MAT
.ENDM

.MACRO MAT_GET h, i, j, d
    SET DMA_OP, DSM_GET
    MOV DMA_H, \h
    MOV DMA_I, \i
    MOV DMA_J, \j
    CALL V_DS_MAT
    MOV \d, DMA_R
.ENDM

.MACRO MAT_SET h, i, j, x
    SET DMA_OP, DSM_SET
    MOV DMA_H, \h
    MOV DMA_I, \i
    MOV DMA_J, \j
    MOV DMA_X, \x
    CALL V_DS_MAT
.ENDM

.MACRO MAT_DIM h, df, dc
    SET DMA_OP, DSM_DIM
    MOV DMA_H, \h
    CALL V_DS_MAT
    MOV \df, DMA_RF
    MOV \dc, DMA_RC
.ENDM

.MACRO MAT_CARGA h, src
    SET DMA_OP, DSM_CARGA
    MOV DMA_H, \h
    MOV DMA_SRC, \src
    CALL V_DS_MAT
.ENDM

.MACRO MAT_ESTADO d
    SET DMA_OP, DSM_ESTADO
    CALL V_DS_MAT
    MOV \d, DMA_R
.ENDM

.MACRO MAT_MUL a, b, c
    SET DMA_OP, DMA_MUL
    MOV DMA_HA, \a
    MOV DMA_HB, \b
    MOV DMA_HC, \c
    CALL V_DS_MALG
.ENDM

.MACRO MAT_MULV a, v, r
    SET DMA_OP, DMA_MULV
    MOV DMA_HA, \a
    MOV DMA_HV, \v
    MOV DMA_HR, \r
    CALL V_DS_MALG
.ENDM

.MACRO MAT_IDENT h
    SET DMA_OP, DMA_IDENT
    MOV DMA_H, \h
    CALL V_DS_MALG
.ENDM

.MACRO MAT_TRASP a, b
    SET DMA_OP, DMA_TRASP
    MOV DMA_HA, \a
    MOV DMA_HB, \b
    CALL V_DS_MALG
.ENDM

.MACRO MAT_IMPRIMIR h
    SET DMA_OP, DMA_IMPRIMIR
    MOV DMA_H, \h
    CALL V_DS_MALG
.ENDM

; ---------------------------------------------------- implementacion
.MACRO MAT_RUTINAS

; ============================ servicio de matrices (V_DS_MAT)
ds_mat_servicio:
    JEQI DMA_OP, DSM_NUEVO,  dsm_nuevo
    JEQI DMA_OP, DSM_GET,    dsm_get
    JEQI DMA_OP, DSM_SET,    dsm_set
    JEQI DMA_OP, DSM_DIM,    dsm_dim
    JEQI DMA_OP, DSM_CARGA,  dsm_carga
    JEQI DMA_OP, DSM_ESTADO, dsm_estado
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- crear
dsm_nuevo:
    DS_RANGO_M
    JEQI DS_ERR, DS_OK, dsm_nuevo_rango
    JMP dsm_fin
dsm_nuevo_rango:
    JGTI DMA_F, MAT_FIL, dsm_err_dim
    JGTI DMA_C, MAT_COL, dsm_err_dim
    SUBI DSU_DIR0, DMA_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_MAT_TAB
    ; base
    SUBI DSU_BASE, DMA_H, 1
    MULI DSU_BASE, DSU_BASE, MAT_FIL*MAT_COL*8
    ADDI DSU_BASE, DSU_BASE, DS_MAT_DAT
    MOV DSU_DIR, DSU_DIR0
    MOV DSU_VAL, DSU_BASE
    DS_ESCRIBE
    ; filas
    ADDI DSU_DIR, DSU_DIR0, 8
    MOV DSU_VAL, DMA_F
    DS_ESCRIBE
    ; columnas
    ADDI DSU_DIR, DSU_DIR0, 16
    MOV DSU_VAL, DMA_C
    DS_ESCRIBE
    ; usado
    ADDI DSU_DIR, DSU_DIR0, 24
    SET DSU_VAL, 1
    DS_ESCRIBE
    ; ceros
    MULM DSU_J, DMA_F, DMA_C
    SET DSU_I, 0
dsm_nuevo_cero:
    JGE DSU_I, DSU_J, dsm_nuevo_listo
    MULI DSU_DIR, DSU_I, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    SET DSU_VAL, 0
    DS_ESCRIBE
    ADDI DSU_I, DSU_I, 1
    JMP dsm_nuevo_cero
dsm_nuevo_listo:
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- leer A[i][j]
dsm_get:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8      ; filas
    DS_LEE
    JGE DMA_I, DSU_VAL, dsm_err_rango
    ADDI DSU_DIR, DSU_DIR0, 16     ; columnas
    DS_LEE
    JGE DMA_J, DSU_VAL, dsm_err_rango
    MOV DMA_C, DSU_VAL             ; columnas
    ; base
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    ; dir = base + (i*col + j)*8
    MULM DSU_DIR, DMA_I, DMA_C
    ADDM DSU_DIR, DSU_DIR, DMA_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    DS_LEE
    MOV DMA_R, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- escribir A[i][j]
dsm_set:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    JGE DMA_I, DSU_VAL, dsm_err_rango
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    JGE DMA_J, DSU_VAL, dsm_err_rango
    MOV DMA_C, DSU_VAL
    MOV DSU_DIR, DSU_DIR0
    DS_LEE
    MOV DSU_BASE, DSU_VAL
    MULM DSU_DIR, DMA_I, DMA_C
    ADDM DSU_DIR, DSU_DIR, DMA_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DSU_BASE
    MOV DSU_VAL, DMA_X
    DS_ESCRIBE
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- dimensiones
dsm_dim:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV DMA_RF, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    MOV DMA_RC, DSU_VAL
    SET DS_ERR, DS_OK
    JMP dsm_fin

; ---------------------------------------------------- cargar desde tabla
;  DMA_SRC contiene la direccion de la tabla (fila mayor).
dsm_carga:
    DS_PREP_M
    JNEI DS_ERR, DS_OK, dsm_fin
    ADDI DSU_DIR, DSU_DIR0, 8
    DS_LEE
    MOV MC_F, DSU_VAL
    ADDI DSU_DIR, DSU_DIR0, 16
    DS_LEE
    MOV MC_C, DSU_VAL
    SET MC_I, 0
dsm_carga_i:
    JGE MC_I, MC_F, dsm_carga_fin
    SET MC_J, 0
dsm_carga_j:
    JGE MC_J, MC_C, dsm_carga_sig_i
    ; dir = DMA_SRC + (i*col + j)*8
    MULM DSU_DIR, MC_I, MC_C
    ADDM DSU_DIR, DSU_DIR, MC_J
    MULI DSU_DIR, DSU_DIR, 8
    ADDM DSU_DIR, DSU_DIR, DMA_SRC
    LOAD DSU_DIR
    STORE dsm_carga_ld+1
dsm_carga_ld:
    LOAD 0
    STORE MC_VAL
    MAT_SET DMA_H, MC_I, MC_J, MC_VAL
    ADDI MC_J, MC_J, 1
    JMP dsm_carga_j
dsm_carga_sig_i:
    ADDI MC_I, MC_I, 1
    JMP dsm_carga_i
dsm_carga_fin:
    SET DS_ERR, DS_OK
    JMP dsm_fin

dsm_estado:
    MOV DMA_R, DS_ERR
    JMP dsm_fin

dsm_err_dim:
    SET DS_ERR, DS_E_DIMENSION
    SET DMA_R, 0
    JMP dsm_fin
dsm_err_rango:
    SET DS_ERR, DS_E_RANGO
    SET DMA_R, 0
    JMP dsm_fin
dsm_fin:
    IRET

; ============================ algoritmos de matriz (V_DS_MALG)
ds_malg_servicio:
    JEQI DMA_OP, DMA_MUL,      dsm_mul
    JEQI DMA_OP, DMA_MULV,     dsm_mulv
    JEQI DMA_OP, DMA_IDENT,    dsm_ident
    JEQI DMA_OP, DMA_TRASP,    dsm_trasp
    JEQI DMA_OP, DMA_IMPRIMIR, dsm_imprimir
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- C = A * B
dsm_mul:
    MAT_DIM DMA_HA, MM_AF, MM_AC
    MAT_DIM DMA_HB, MM_BF, MM_BC
    MAT_DIM DMA_HC, MM_CF, MM_CC
    JNE MM_AC, MM_BF, dsm_mul_err
    JNE MM_AF, MM_CF, dsm_mul_err
    JNE MM_BC, MM_CC, dsm_mul_err
    SET MM_I, 0
dsm_mul_i:
    JGE MM_I, MM_AF, dsm_mul_fin
    SET MM_J, 0
dsm_mul_j:
    JGE MM_J, MM_BC, dsm_mul_sig_i
    SET MM_S, 0
    SET MM_K, 0
dsm_mul_k:
    JGE MM_K, MM_AC, dsm_mul_guarda
    MAT_GET DMA_HA, MM_I, MM_K, MM_X
    MAT_GET DMA_HB, MM_K, MM_J, MM_Y
    MULM MM_T, MM_X, MM_Y
    ADDM MM_S, MM_S, MM_T
    ADDI MM_K, MM_K, 1
    JMP dsm_mul_k
dsm_mul_guarda:
    MAT_SET DMA_HC, MM_I, MM_J, MM_S
    ADDI MM_J, MM_J, 1
    JMP dsm_mul_j
dsm_mul_sig_i:
    ADDI MM_I, MM_I, 1
    JMP dsm_mul_i
dsm_mul_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_mul_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- r = A * v
dsm_mulv:
    MAT_DIM DMA_HA, MV_AF, MV_AC
    VEC_LEN DMA_HV, MV_N
    VEC_LEN DMA_HR, MV_M
    JNE MV_AC, MV_N, dsm_mulv_err
    JNE MV_AF, MV_M, dsm_mulv_err
    SET MV_I, 0
dsm_mulv_i:
    JGE MV_I, MV_AF, dsm_mulv_fin
    SET MV_S, 0
    SET MV_K, 0
dsm_mulv_k:
    JGE MV_K, MV_AC, dsm_mulv_guarda
    MAT_GET DMA_HA, MV_I, MV_K, MV_X
    VEC_GET DMA_HV, MV_K, MV_Y
    MULM MV_T, MV_X, MV_Y
    ADDM MV_S, MV_S, MV_T
    ADDI MV_K, MV_K, 1
    JMP dsm_mulv_k
dsm_mulv_guarda:
    ; r[i] <- suma
    VEC_SET DMA_HR, MV_I, MV_S
    ADDI MV_I, MV_I, 1
    JMP dsm_mulv_i
dsm_mulv_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_mulv_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- identidad
dsm_ident:
    MAT_DIM DMA_H, MI_F, MI_C
    SET MI_I, 0
dsm_ident_i:
    JGE MI_I, MI_F, dsm_ident_fin
    SET MI_J, 0
dsm_ident_j:
    JGE MI_J, MI_C, dsm_ident_sig_i
    SET MI_V, 0
    JNE MI_I, MI_J, dsm_ident_set
    SET MI_V, 1
dsm_ident_set:
    MAT_SET DMA_H, MI_I, MI_J, MI_V
    ADDI MI_J, MI_J, 1
    JMP dsm_ident_j
dsm_ident_sig_i:
    ADDI MI_I, MI_I, 1
    JMP dsm_ident_i
dsm_ident_fin:
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- B = A^T
dsm_trasp:
    MAT_DIM DMA_HA, MT_AF, MT_AC
    MAT_DIM DMA_HB, MT_BF, MT_BC
    JNE MT_AC, MT_BF, dsm_trasp_err
    JNE MT_AF, MT_BC, dsm_trasp_err
    SET MT_I, 0
dsm_trasp_i:
    JGE MT_I, MT_AF, dsm_trasp_fin
    SET MT_J, 0
dsm_trasp_j:
    JGE MT_J, MT_AC, dsm_trasp_sig_i
    MAT_GET DMA_HA, MT_I, MT_J, MT_X
    MAT_SET DMA_HB, MT_J, MT_I, MT_X
    ADDI MT_J, MT_J, 1
    JMP dsm_trasp_j
dsm_trasp_sig_i:
    ADDI MT_I, MT_I, 1
    JMP dsm_trasp_i
dsm_trasp_fin:
    SET DS_ERR, DS_OK
    IRET
dsm_trasp_err:
    SET DS_ERR, DS_E_DIMENSION
    IRET

; ---------------------------------------------------- imprimir
dsm_imprimir:
    MAT_DIM DMA_H, MI_F, MI_C
    PRINTS "["
    SET MI_I, 0
dsm_imp_i:
    JGE MI_I, MI_F, dsm_imp_fin
    JEQI MI_I, 0, dsm_imp_sin_coma
    PRINTS "; "
dsm_imp_sin_coma:
    PRINTS "["
    SET MI_J, 0
dsm_imp_j:
    JGE MI_J, MI_C, dsm_imp_fin_fila
    JEQI MI_J, 0, dsm_imp_sin_coma2
    PRINTS ", "
dsm_imp_sin_coma2:
    MAT_GET DMA_H, MI_I, MI_J, MT_X
    DS_PRINTI MT_X
    ADDI MI_J, MI_J, 1
    JMP dsm_imp_j
dsm_imp_fin_fila:
    PRINTS "]"
    ADDI MI_I, MI_I, 1
    JMP dsm_imp_i
dsm_imp_fin:
    PRINTS "]"
    IRET

; ---------------------------------------------------- datos
DS_MAT_TAB:
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
DS_MAT_DAT:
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
    .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0

; estado de los algoritmos
.VAR MC_I, MC_J, MC_F, MC_C, MC_VAL
.VAR MM_I, MM_J, MM_K, MM_S, MM_T, MM_X, MM_Y
.VAR MM_AF, MM_AC, MM_BF, MM_BC, MM_CF, MM_CC
.VAR MV_I, MV_K, MV_S, MV_T, MV_X, MV_Y, MV_N, MV_M, MV_AF, MV_AC
.VAR MI_I, MI_J, MI_F, MI_C, MI_V
.VAR MT_I, MT_J, MT_AF, MT_AC, MT_BF, MT_BC, MT_X

.ENDM

#endif
