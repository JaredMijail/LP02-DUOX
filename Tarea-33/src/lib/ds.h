; =====================================================================
;  ds.h  -  Configuracion comun de la libreria DUOXDS
;           (estructuras de datos basicas para la maquina DUOS)
;
;  La libreria se incorpora con el preprocesador:
;
;      #include "ds.h"
;      #include "vector.inc"
;      #include "matriz.inc"
;
;  El preprocesador resuelve los #include, aplica las guardas y elige
;  la configuracion (#define / #ifdef).  El ensamblador solo ve el
;  texto ya limpio y expande las macros .MACRO de la libreria.
;
;  Configuracion que el programador puede cambiar antes de incluir:
;
;      #define VEC_MAX 8       numero de vectores simultaneos
;      #define VEC_CAP 32      capacidad maxima de cada vector
;      #define MAT_MAX 4       numero de matrices simultaneas
;      #define MAT_FIL 8       filas maximas por matriz
;      #define MAT_COL 8       columnas maximas por matriz
;      #define DS_SIN_COMPROBACION   modo rapido (sin cotas)
;
;  Si DS_SIN_COMPROBACION esta definido, las rutinas se ahorran las
;  comprobaciones de rango.  Es util para medir el costo de la
;  seguridad, pero el programa queda a cargo de no salirse.
; =====================================================================

#ifndef DS_H
#define DS_H

#include "macros.inc"

; ---------------------------------------------------- configuracion
#ifndef VEC_MAX
#define VEC_MAX 8
#endif

#ifndef VEC_CAP
#define VEC_CAP 32
#endif

#ifndef MAT_MAX
#define MAT_MAX 4
#endif

#ifndef MAT_FIL
#define MAT_FIL 8
#endif

#ifndef MAT_COL
#define MAT_COL 8
#endif

; ---------------------------------------------------- codigos de error
.EQU DS_OK,            0
.EQU DS_E_HANDLE,      1     ; handle inexistente o no creado
.EQU DS_E_INDICE,      2     ; indice fuera de [0, longitud)
.EQU DS_E_CAPACIDAD,   3     ; no cabe en la capacidad del vector
.EQU DS_E_DIMENSION,   4     ; dimensiones incompatibles
.EQU DS_E_VACIO,       5     ; operacion sobre estructura vacia
.EQU DS_E_RANGO,       6     ; fila/columna fuera de la matriz
.EQU DS_E_OP,          7     ; operacion desconocida en el servicio
.EQU DS_E_RUTINA,      8     ; rutina de servicio no instalada

; ---------------------------------------------------- vectores de servicio
; 8-15 y 30-31 estan libres para el usuario (docs/ISA_CPU.md).
.EQU V_DS_VEC,   8       ; operaciones de vector
.EQU V_DS_VALG,  9       ; algoritmos de vector (mezcla, impresion)
.EQU V_DS_MAT,  10       ; operaciones de matriz
.EQU V_DS_MALG, 11       ; algoritmos de matriz (producto, etc.)
.EQU V_DS_IO,   12       ; impresion de enteros y cadenas
.EQU V_DS_CHK,  13       ; servicios internos de memoria y validacion

; ---------------------------------------------------- operaciones
; Servicio V_DS_VEC
.EQU DSV_NUEVO,   1
.EQU DSV_GET,     2
.EQU DSV_SET,     3
.EQU DSV_LEN,     4
.EQU DSV_PUSH,    5
.EQU DSV_POP,     6
.EQU DSV_ESTADO,  7
.EQU DSV_BUSCAR,  8
.EQU DSV_CMP,     9

; Servicio V_DS_VALG
.EQU DSA_MEZCLA,  1
.EQU DSA_IMPRIMIR, 2

; Servicio V_DS_MAT
.EQU DSM_NUEVO,   1
.EQU DSM_GET,     2
.EQU DSM_SET,     3
.EQU DSM_DIM,     4
.EQU DSM_CARGA,   5
.EQU DSM_ESTADO,  6

; Servicio V_DS_MALG
.EQU DMA_MUL,     1
.EQU DMA_MULV,    2
.EQU DMA_IDENT,   3
.EQU DMA_TRASP,   4
.EQU DMA_IMPRIMIR, 5

; Servicio V_DS_IO
.EQU DSI_PRINTI,  1
.EQU DSI_PRINTU,  2
.EQU DSI_NL,      3
.EQU DSI_CHAR,    4

; Servicio interno V_DS_CHK
.EQU DSC_PREP_V,  1
.EQU DSC_PREP_M,  2
.EQU DSC_RANGO_V, 3
.EQU DSC_RANGO_M, 4
.EQU DSC_LEE,     5
.EQU DSC_ESCRIBE, 6

; ---------------------------------------------------- instalacion
;  DS_INSTALAR debe ejecutarse una vez al comienzo del programa.
.MACRO DS_INSTALAR
    VECTOR V_DS_VEC,  ds_vec_servicio
    VECTOR V_DS_VALG, ds_valg_servicio
    VECTOR V_DS_MAT,  ds_mat_servicio
    VECTOR V_DS_MALG, ds_malg_servicio
    VECTOR V_DS_IO,   ds_io_servicio
    VECTOR V_DS_CHK,  ds_chk_servicio
    SET DS_ERR, DS_OK
    SET DS_CMP, 0
.ENDM

; ---------------------------------------------------- llamadas internas
;  Las macros CALL de macros.inc usan la tabla de vectores.  Estas
;  ayudas dejan el codigo de las rutinas mas legible.
.MACRO DS_PREP_V
    SET DSC_OP, DSC_PREP_V
    CALL V_DS_CHK
.ENDM

.MACRO DS_PREP_M
    SET DSC_OP, DSC_PREP_M
    CALL V_DS_CHK
.ENDM

.MACRO DS_RANGO_V
    SET DSC_OP, DSC_RANGO_V
    CALL V_DS_CHK
.ENDM

.MACRO DS_RANGO_M
    SET DSC_OP, DSC_RANGO_M
    CALL V_DS_CHK
.ENDM

.MACRO DS_LEE
    SET DSC_OP, DSC_LEE
    CALL V_DS_CHK
.ENDM

.MACRO DS_ESCRIBE
    SET DSC_OP, DSC_ESCRIBE
    CALL V_DS_CHK
.ENDM

; ---------------------------------------------------- impresion
.MACRO DS_PRINTI x
    SET DSI_OP, DSI_PRINTI
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_PRINTU x
    SET DSI_OP, DSI_PRINTU
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_NL
    SET DSI_OP, DSI_NL
    CALL V_DS_IO
.ENDM

.MACRO DS_PUTC x
    SET DSI_OP, DSI_CHAR
    MOV DSI_VAL, \x
    CALL V_DS_IO
.ENDM

.MACRO DS_PRINTS texto
    PRINTS \texto
.ENDM

; ---------------------------------------------------- valor absoluto
;  d <- |a| para enteros de 64 bits en complemento a dos.
.MACRO DS_ABS d, a
    SHRI DSI_ABS_S, \a, 63
    JEQI DSI_ABS_S, 0, %%positivo
    RSUBI \d, UNOS64, \a
    ADDI \d, \d, 1
    JMP %%fin
%%positivo:
    MOV \d, \a
%%fin:
.ENDM

; ---------------------------------------------------- producto con signo
;  La memoria de DUOS guarda 64 bits sin signo; para operar con enteros
;  con signo hay que separar signo y magnitud.  d <- a * b.
.MACRO DS_SMUL d, a, b
    SHRI DSI_S1, \a, 63
    SHRI DSI_S2, \b, 63
    LOAD DSI_S1
    LOAD DSI_S2
    XOR
    STORE DSI_SS
    DS_ABS DSI_AA, \a
    DS_ABS DSI_BB, \b
    MULM DSI_QQ, DSI_AA, DSI_BB
    JEQI DSI_SS, 0, %%positivo
    RSUBI DSI_QQ, 0, DSI_QQ
%%positivo:
    MOV \d, DSI_QQ
.ENDM

; ---------------------------------------------------- division con signo
;  d <- a / b (truncada hacia cero; b != 0).  Las divisiones de Bareiss
;  son exactas, asi que el truncamiento no altera el resultado.
.MACRO DS_SDIV d, a, b
    SHRI DSI_S1, \a, 63
    SHRI DSI_S2, \b, 63
    LOAD DSI_S1
    LOAD DSI_S2
    XOR
    STORE DSI_SS
    DS_ABS DSI_AA, \a
    DS_ABS DSI_BB, \b
    DIVM DSI_QQ, DSI_AA, DSI_BB
    JEQI DSI_SS, 0, %%positivo
    RSUBI DSI_QQ, 0, DSI_QQ
%%positivo:
    MOV \d, DSI_QQ
.ENDM

; ---------------------------------------------------- datos comunes
.MACRO DS_DATOS
    .VAR DS_ERR, DS_CMP
    ; vector
    .VAR DVI_OP, DVI_H, DVI_I, DVI_N, DVI_X, DVI_R
    ; vector: algoritmos
    .VAR DVA_OP, DVA_H, DVA_I, DVA_R
    ; matriz
    .VAR DMA_OP, DMA_H, DMA_F, DMA_C, DMA_I, DMA_J, DMA_X, DMA_R
    .VAR DMA_HA, DMA_HB, DMA_HC, DMA_HV, DMA_HR
    .VAR DMA_RF, DMA_RC, DMA_SRC
    ; IO
    .VAR DSI_OP, DSI_VAL, DSI_I, DSI_DIG, DSI_DIR, DSI_TMP, DSI_SIG, DSI_ABS_S
    .VAR DSI_S1, DSI_S2, DSI_SS, DSI_AA, DSI_BB, DSI_QQ
    ; servicios internos
    .VAR DSC_OP, DSC_DIR, DSC_VAL
    .VAR DSU_DIR0, DSU_DIR, DSU_VAL, DSU_BASE, DSU_I, DSU_J
.ENDM

;  DS_RUTINAS emite UNA vez, despues del HALT, el codigo y los datos
;  de la biblioteca.  Debe ir despues de DS_INSTALAR en el programa.
.MACRO DS_RUTINAS
    VEC_RUTINAS
    MAT_RUTINAS
    CHK_RUTINAS
    IO_RUTINAS
    DS_DATOS
.ENDM

#include "chk.inc"
#include "io.inc"

#endif
