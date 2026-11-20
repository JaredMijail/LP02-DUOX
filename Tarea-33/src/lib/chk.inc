; =====================================================================
;  chk.inc  -  Servicios internos de la libreria DUOXDS
;
;  Un solo vector (V_DS_CHK) concentra las operaciones de bajo nivel:
;
;      DSC_PREP_V    valida handle de vector y deja DSU_DIR0
;      DSC_PREP_M    valida handle de matriz y deja DSU_DIR0
;      DSC_RANGO_V   valida solo el rango del handle de vector
;      DSC_RANGO_M   valida solo el rango del handle de matriz
;      DSC_LEE       DSU_VAL <- MEM[DSU_DIR]
;      DSC_ESCRIBE   MEM[DSU_DIR] <- DSU_VAL
;
;  La lectura/escritura indirecta se hace parcheando el operando de una
;  instruccion LOAD/STORE (el ISA de DUOS no tiene modo indirecto).
; =====================================================================

#ifndef CHK_INC
#define CHK_INC

#include "ds.h"

.MACRO CHK_RUTINAS

ds_chk_servicio:
    JEQI DSC_OP, DSC_PREP_V,  dsc_prep_v
    JEQI DSC_OP, DSC_PREP_M,  dsc_prep_m
    JEQI DSC_OP, DSC_RANGO_V, dsc_rango_v
    JEQI DSC_OP, DSC_RANGO_M, dsc_rango_m
    JEQI DSC_OP, DSC_LEE,     dsc_lee
    JEQI DSC_OP, DSC_ESCRIBE, dsc_escribe
    SET DS_ERR, DS_E_OP
    IRET

; ---------------------------------------------------- validar vector
dsc_rango_v:
#ifndef DS_SIN_COMPROBACION
    JGEI DVI_H, 1, dsc_rv_alto
    JMP dsc_err_handle
dsc_rv_alto:
    JGTI DVI_H, VEC_MAX, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

dsc_prep_v:
    ; rango del handle
    JGEI DVI_H, 1, dsc_pv_alto
    JMP dsc_err_handle
dsc_pv_alto:
#ifndef DS_SIN_COMPROBACION
    JGTI DVI_H, VEC_MAX, dsc_err_handle
#endif
    SUBI DSU_DIR0, DVI_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_VEC_TAB
#ifndef DS_SIN_COMPROBACION
    ADDI DSU_DIR, DSU_DIR0, 24      ; campo usado
    LOAD DSU_DIR
    STORE dsc_pv_ld+1
dsc_pv_ld:
    LOAD 0
    STORE DSU_VAL
    JEQI DSU_VAL, 0, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- validar matriz
dsc_rango_m:
#ifndef DS_SIN_COMPROBACION
    JGEI DMA_H, 1, dsc_rm_alto
    JMP dsc_err_handle
dsc_rm_alto:
    JGTI DMA_H, MAT_MAX, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

dsc_prep_m:
    JGEI DMA_H, 1, dsc_pm_alto
    JMP dsc_err_handle
dsc_pm_alto:
#ifndef DS_SIN_COMPROBACION
    JGTI DMA_H, MAT_MAX, dsc_err_handle
#endif
    SUBI DSU_DIR0, DMA_H, 1
    MULI DSU_DIR0, DSU_DIR0, 32
    ADDI DSU_DIR0, DSU_DIR0, DS_MAT_TAB
#ifndef DS_SIN_COMPROBACION
    ADDI DSU_DIR, DSU_DIR0, 24
    LOAD DSU_DIR
    STORE dsc_pm_ld+1
dsc_pm_ld:
    LOAD 0
    STORE DSU_VAL
    JEQI DSU_VAL, 0, dsc_err_handle
#endif
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- leer palabra
dsc_lee:
    LOAD DSU_DIR
    STORE dsc_lee_sitio+1
dsc_lee_sitio:
    LOAD 0
    STORE DSU_VAL
    SET DS_ERR, DS_OK
    IRET

; ---------------------------------------------------- escribir palabra
dsc_escribe:
    LOAD DSU_DIR
    STORE dsc_esc_sitio+1
    LOAD DSU_VAL
dsc_esc_sitio:
    STORE 0
    SET DS_ERR, DS_OK
    IRET

dsc_err_handle:
    SET DS_ERR, DS_E_HANDLE
    IRET

.ENDM

#endif
