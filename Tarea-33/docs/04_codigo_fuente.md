---
title: "Código fuente completo"
subtitle: "Librería DUOXDS y aplicaciones — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---


# 1. Contenido

Este documento reproduce el código fuente completo de la entrega. Los archivos
también están disponibles, sin formato, en `src/` y `scripts/`. La versión de
cada archivo es la que se compiló para generar los resultados del documento de
experimentación.

| Archivo | Líneas | Descripción |
| --- | ---: | --- |

| `src/lib/ds.h` | 277 | Configuración, API común e instalación |
| `src/lib/chk.inc` | 127 | Servicios internos de validación y acceso |
| `src/lib/io.inc` | 88 | Impresión de enteros |
| `src/lib/vector.inc` | 472 | TAD vector y mezclas |
| `src/lib/matriz.inc` | 478 | TAD matriz y productos |
| `src/apps/humo.asm` | 38 | Prueba mínima |
| `src/apps/mezclas.asm` | 95 | Aplicación de mezclas |
| `src/apps/matrices.asm` | 153 | Aplicación de matrices |
| `src/apps/determinante.asm` | 216 | Aplicación de determinante |
| `src/apps/errores.asm` | 92 | Prueba de errores |
| `src/apps/datos/det3.inc` | 6 | Datos 3×3 |
| `src/apps/datos/det4.inc` | 7 | Datos 4×4 |
| `src/apps/datos/det5.inc` | 8 | Datos 5×5 |
| `src/apps/datos/pivote.inc` | 6 | Datos con pivoteo |
| `src/apps/datos/singular.inc` | 6 | Datos singulares |
| `scripts/correr.py` | 90 | Preprocesa, ensambla y ejecuta |
| `scripts/referencia.py` | 100 | Modelos de referencia |
| `scripts/experimentos.py` | 171 | Batería de experimentos |
| `Makefile` | 32 | Automatización |
| `README.md` | 122 | Guía rápida de la entrega |

# 2. Listados


## `src/lib/ds.h`

Configuración, API común e instalación.

````asm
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

````


## `src/lib/chk.inc`

Servicios internos de validación y acceso.

````asm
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

````


## `src/lib/io.inc`

Impresión de enteros.

````asm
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

````


## `src/lib/vector.inc`

TAD vector y mezclas.

````asm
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

````


## `src/lib/matriz.inc`

TAD matriz y productos.

````asm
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

````


## `src/apps/humo.asm`

Prueba mínima.

````asm
; =====================================================================
;  humo.asm - prueba minima de la libreria DUOXDS
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    SET h, 1
    SET n, 5
    VEC_NUEVO h, n

    SET i, 0
    SET x, 10
llenar:
    JGE i, n, listo
    VEC_SET h, i, x
    ADDI x, x, 10
    ADDI i, i, 1
    JMP llenar
listo:
    VEC_LEN h, n2
    DS_PRINTS "len="
    DS_PRINTI n2
    DS_NL
    VEC_IMPRIMIR h
    DS_NL

    VEC_GET h, i, y
    DS_PRINTI y
    DS_NL
    HALT

.VAR h, n, n2, i, x, y

DS_RUTINAS

````


## `src/apps/mezclas.asm`

Aplicación de mezclas.

````asm
; =====================================================================
;  mezclas.asm  -  Problema 1: ordenar un vector con el algoritmo de
;                  mezclas (merge sort) de la libreria DUOXDS.
;
;  El tamano N se elige con el preprocesador:
;      pp -DN=8  ...
;      pp -DN=16 ...
;      pp -DN=32 ...
;
;  Los datos se generan con un generador congruencial lineal para que
;  la salida sea reproducible y no dependa de una tabla externa:
;
;      semilla <- (semilla * 1103515245 + 12345) mod 2^64
;      semilla <- semilla mod 2^31
;      x       <- semilla mod 1000
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef N
#define N 16
#endif

inicio:
    DS_INSTALAR

    SET v, 1
    SET n, N
    VEC_NUEVO v, n

    ; ---------------------------------------------- datos de entrada
    SET semilla, 12345
    SET i, 0
gen_ciclo:
    JGE i, n, gen_fin
    MULI semilla, semilla, 1103515245
    ADDI semilla, semilla, 12345
    LOWI semilla, semilla, 31
    MODI x, semilla, 1000
    VEC_SET v, i, x
    ADDI i, i, 1
    JMP gen_ciclo
gen_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "ENTRADA: "
    VEC_IMPRIMIR v
    DS_NL

    ; ---------------------------------------------- ordenamiento
    VEC_MEZCLA v

    DS_PRINTS "SALIDA:  "
    VEC_IMPRIMIR v
    DS_NL

    VEC_COMPARACIONES c
    DS_PRINTS "COMPARACIONES="
    DS_PRINTI c
    DS_NL

    ; ---------------------------------------------- verificacion
    SET ok, 1
    SET i, 1
ver_ciclo:
    JGE i, n, ver_fin
    SUBI j, i, 1
    VEC_GET v, j, a
    VEC_GET v, i, b
    JLE a, b, ver_sigue
    SET ok, 0
ver_sigue:
    ADDI i, i, 1
    JMP ver_ciclo
ver_fin:
    DS_PRINTS "ORDENADO="
    JEQI ok, 0, ver_no
    DS_PRINTS "SI"
    JMP ver_listo
ver_no:
    DS_PRINTS "NO"
ver_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR v, n, i, j, x, a, b, ok, c, e, semilla

DS_RUTINAS

````


## `src/apps/matrices.asm`

Aplicación de matrices.

````asm
; =====================================================================
;  matrices.asm  -  Problema 2: producto de matrices y producto
;                    matriz-vector con la libreria DUOXDS.
;
;  Dimensiones configurables con el preprocesador:
;      A: MF x MC      B: MC x NC      C = A*B: MF x NC
;
;      pp -D MF=3 -D MC=3 -D NC=3 ...
;      pp -D MF=4 -D MC=4 -D NC=4 ...
;      pp -D MF=2 -D MC=3 -D NC=4 ...   (no cuadradas)
;
;  Datos deterministas:
;      A[i][j] = ((i+1)*3 + (j+2)*5 + 7) mod 10
;      B[i][j] = (7*i + 3*j + 19) mod 10
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

#ifndef MF
#define MF 3
#endif
#ifndef MC
#define MC 3
#endif
#ifndef NC
#define NC 3
#endif

inicio:
    DS_INSTALAR

    SET a, 1
    SET b, 2
    SET c, 3
    SET vr, 4
    SET vx, 5
    SET mf, MF
    SET mc, MC
    SET nc, NC

    MAT_NUEVO a, mf, mc
    MAT_NUEVO b, mc, nc
    MAT_NUEVO c, mf, nc
    VEC_NUEVO vr, mf
    VEC_NUEVO vx, mc

    ; ---------------------------------------------- A
    SET i, 0
a_i:
    JGE i, mf, a_fin
    SET j, 0
a_j:
    JGE j, mc, a_sig_i
    MULI t1, i, 3
    ADDI t1, t1, 3
    MULI t2, j, 5
    ADDI t2, t2, 10
    ADDM t3, t1, t2
    ADDI t3, t3, 7
    MODI val, t3, 10
    MAT_SET a, i, j, val
    ADDI j, j, 1
    JMP a_j
a_sig_i:
    ADDI i, i, 1
    JMP a_i
a_fin:

    ; ---------------------------------------------- B
    SET i, 0
b_i:
    JGE i, mc, b_fin
    SET j, 0
b_j:
    JGE j, nc, b_sig_i
    MULI t1, i, 7
    ADDI t1, t1, 14
    MULI t2, j, 3
    ADDI t2, t2, 4
    ADDM t3, t1, t2
    ADDI t3, t3, 1
    MODI val, t3, 10
    MAT_SET b, i, j, val
    ADDI j, j, 1
    JMP b_j
b_sig_i:
    ADDI i, i, 1
    JMP b_i
b_fin:

    ; ---------------------------------------------- C = A*B
    MAT_MUL a, b, c

    DS_PRINTS "A="
    MAT_IMPRIMIR a
    DS_NL
    DS_PRINTS "B="
    MAT_IMPRIMIR b
    DS_NL
    DS_PRINTS "C=A*B="
    MAT_IMPRIMIR c
    DS_NL

    ; ---------------------------------------------- vector x = [1..mc]
    SET j, 0
x_ciclo:
    JGE j, mc, x_fin
    ADDI val, j, 1
    VEC_SET vx, j, val
    ADDI j, j, 1
    JMP x_ciclo
x_fin:

    ; ---------------------------------------------- r = A*x
    MAT_MULV a, vx, vr
    DS_PRINTS "x="
    VEC_IMPRIMIR vx
    DS_NL
    DS_PRINTS "r=A*x="
    VEC_IMPRIMIR vr
    DS_NL

    ; ---------------------------------------------- suma de filas de A
    SET i, 0
sum_i:
    JGE i, mf, sum_fin
    SET s, 0
    SET j, 0
sum_j:
    JGE j, mc, sum_guarda
    MAT_GET a, i, j, val
    ADDM s, s, val
    ADDI j, j, 1
    JMP sum_j
sum_guarda:
    VEC_SET vr, i, s
    ADDI i, i, 1
    JMP sum_i
sum_fin:
    DS_PRINTS "filas(A)="
    VEC_IMPRIMIR vr
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

.VAR a, b, c, vr, vx, mf, mc, nc
.VAR i, j, val, t1, t2, t3, s, e

DS_RUTINAS

````


## `src/apps/determinante.asm`

Aplicación de determinante.

````asm
; =====================================================================
;  determinante.asm  -  Problema 3: determinante de una matriz con el
;                        algoritmo fraccionario de Bareiss y pivoteo
;                        parcial.
;
;  La matriz se elige con el preprocesador:
;      -D CASO3      3x3
;      -D CASO4      4x4
;      -D CASO5      5x5
;      -D PIVOTE     3x3 con A[0][0] = 0 (prueba el pivoteo)
;      -D SINGULAR   3x3 singular (determinante 0)
;
;  Bareiss evita las fracciones: cada division es exacta.
;      a_ij <- (a_ij * a_kk - a_ik * a_kj) / a_(k-1)(k-1)
;  Al final, det = signo * a_(n-1)(n-1).  El signo se obtiene de la
;  paridad de la permutacion de filas guardada en un vector.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

; La tabla de datos se emite antes del codigo; este salto la evita.
    JMP inicio

#ifdef CASO3
#include "datos/det3.inc"
#endif
#ifdef CASO4
#include "datos/det4.inc"
#endif
#ifdef CASO5
#include "datos/det5.inc"
#endif
#ifdef PIVOTE
#include "datos/pivote.inc"
#endif
#ifdef SINGULAR
#include "datos/singular.inc"
#endif

#ifndef N
#include "datos/det3.inc"
#endif

inicio:
    DS_INSTALAR

    SET sing, 0
    SET n, N
    SET a, 1
    SET p, 2
    SET src, MATRIZ

    MAT_NUEVO a, n, n
    VEC_NUEVO p, n
    MAT_CARGA a, src

    ; permutacion inicial [0, 1, ..., n-1]
    SET i, 0
perm_ciclo:
    JGE i, n, perm_fin
    VEC_SET p, i, i
    ADDI i, i, 1
    JMP perm_ciclo
perm_fin:

    DS_PRINTS "N="
    DS_PRINTI n
    DS_NL
    DS_PRINTS "MATRIZ="
    MAT_IMPRIMIR a
    DS_NL

    ; ---------------------------------------------- eliminacion de Bareiss
    SET prev, 1
    SET k, 0
bareiss:
    SUBI t3, n, 1
    JGE k, t3, bareiss_fin

    ; --- pivote: mayor valor absoluto en la columna k, filas k..n-1
    MAT_GET a, k, k, val
    DS_ABS maxv, val
    MOV piv, k
    ADDI i, k, 1
piv_ciclo:
    JGE i, n, piv_fin
    MAT_GET a, i, k, val
    DS_ABS av, val
    JGT av, maxv, piv_mejor
    JMP piv_sig
piv_mejor:
    MOV maxv, av
    MOV piv, i
piv_sig:
    ADDI i, i, 1
    JMP piv_ciclo
piv_fin:
    JEQI maxv, 0, singular

    ; --- intercambiar filas k y piv (si hace falta)
    JEQ piv, k, sin_swap
    SET j, 0
swap_ciclo:
    JGE j, n, swap_fin
    MAT_GET a, k, j, x
    MAT_GET a, piv, j, y
    MAT_SET a, k, j, y
    MAT_SET a, piv, j, x
    ADDI j, j, 1
    JMP swap_ciclo
swap_fin:
    ; intercambiar p[k] y p[piv]
    VEC_GET p, k, x
    VEC_GET p, piv, y
    VEC_SET p, k, y
    VEC_SET p, piv, x
sin_swap:

    ; --- pivote actual
    MAT_GET a, k, k, pv

    ; --- eliminar filas i > k
    ADDI i, k, 1
elim_i:
    JGE i, n, elim_fin
    MAT_GET a, i, k, x            ; x = a_ik
    ADDI j, k, 1
elim_j:
    JGE j, n, elim_sig_i
    MAT_GET a, i, j, d1           ; d1 = a_ij
    DS_SMUL d1, d1, pv
    MAT_GET a, k, j, d2           ; d2 = a_kj
    DS_SMUL d2, d2, x
    SUBM d3, d1, d2
    DS_SDIV d3, d3, prev             ; division exacta
    MAT_SET a, i, j, d3
    ADDI j, j, 1
    JMP elim_j
elim_sig_i:
    ADDI i, i, 1
    JMP elim_i
elim_fin:
    MOV prev, pv
    ADDI k, k, 1
    JMP bareiss

; ---------------------------------------------- determinante
bareiss_fin:
    JEQI sing, 0, calcular_det
    SET det, 0
    JMP det_listo
calcular_det:
    SUBI t3, n, 1
    MAT_GET a, t3, t3, det

    ; paridad de la permutacion: numero de inversiones
    SET inv, 0
    SET i, 0
inv_i:
    JGE i, n, inv_fin
    ADDI j, i, 1
inv_j:
    JGE j, n, inv_sig_i
    VEC_GET p, i, x
    VEC_GET p, j, y
    JGT x, y, inv_inc
    JMP inv_sig_j
inv_inc:
    ADDI inv, inv, 1
inv_sig_j:
    ADDI j, j, 1
    JMP inv_j
inv_sig_i:
    ADDI i, i, 1
    JMP inv_i
inv_fin:
    LOWI t3, inv, 1
    JEQI t3, 0, det_positivo
    RSUBI det, 0, det              ; det <- 0 - det
det_positivo:
det_listo:
    ; un determinante nulo tambien es una matriz singular
    JNEI det, 0, det_no_cero
    SET sing, 1
det_no_cero:

    DS_PRINTS "DET="
    DS_PRINTI det
    DS_NL
    DS_PRINTS "PERMUTACION="
    VEC_IMPRIMIR p
    DS_NL
    DS_PRINTS "SINGULAR="
    JEQI sing, 0, no_singular
    DS_PRINTS "SI"
    JMP singular_listo
no_singular:
    DS_PRINTS "NO"
singular_listo:
    DS_NL
    VEC_ESTADO e
    DS_PRINTS "ESTADO="
    DS_PRINTI e
    DS_NL
    HALT

singular:
    SET sing, 1
    SET det, 0
    JMP bareiss_fin

.VAR n, a, p, src, i, j, k, val, av, maxv, piv, pv, x, y
.VAR d1, d2, d3, det, prev, inv, t3, sing, e

DS_RUTINAS

````


## `src/apps/errores.asm`

Prueba de errores.

````asm
; =====================================================================
;  errores.asm  -  Prueba de las comprobaciones de rango de DUOXDS
;
;  Cada operacion invalida deja un codigo en DS_ERR; la aplicacion lo
;  guarda antes de la siguiente operacion.  En el modo rapido
;  (-D DS_SIN_COMPROBACION) las comprobaciones desaparecen: el programa
;  sigue, pero los resultados ya no estan protegidos.
; =====================================================================
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

inicio:
    DS_INSTALAR

    ; vector de 4 elementos y matriz de 3x3
    SET v, 1
    SET m, 2
    SET v2, 3
    SET n, 4
    SET n32, 32
    SET f, 3
    SET c, 3
    VEC_NUEVO v, n
    MAT_NUEVO m, f, c
    VEC_NUEVO v2, n32

    SET x, 7
    VEC_SET v, i, x             ; i = 0 (variable sin inicializar: vale 0)
    SET i, 9
    VEC_GET v, i, y             ; indice fuera de rango
    VEC_ESTADO e1

    SET i, 9
    VEC_SET v, i, x
    VEC_ESTADO e2

    VEC_GET v, cero, y          ; indice valido
    VEC_ESTADO e3

    SET i, 9
    VEC_GET i, cero, y          ; handle invalido
    VEC_ESTADO e4

    VEC_PUSH v2, x              ; vector lleno
    VEC_ESTADO e5

    SET i, 3
    MAT_GET m, i, cero, y       ; fila fuera de rango
    MAT_ESTADO e6

    SET i, 0
    MAT_GET m, i, i, y          ; acceso valido
    MAT_ESTADO e7

    SET b, 4
    SET f2, 2
    SET c2, 2
    MAT_NUEVO b, f2, c2
    MAT_MUL m, b, m             ; 3x3 por 2x2: dimensiones incompatibles
    MAT_ESTADO e8

    DS_PRINTS "E1_INDICE="
    DS_PRINTI e1
    DS_NL
    DS_PRINTS "E2_SET="
    DS_PRINTI e2
    DS_NL
    DS_PRINTS "E3_VALIDO="
    DS_PRINTI e3
    DS_NL
    DS_PRINTS "E4_HANDLE="
    DS_PRINTI e4
    DS_NL
    DS_PRINTS "E5_CAPACIDAD="
    DS_PRINTI e5
    DS_NL
    DS_PRINTS "E6_FILA="
    DS_PRINTI e6
    DS_NL
    DS_PRINTS "E7_VALIDO="
    DS_PRINTI e7
    DS_NL
    DS_PRINTS "E8_DIMENSION="
    DS_PRINTI e8
    DS_NL
    HALT

.VAR v, m, v2, n, n32, f, c, i, x, y, cero, b, f2, c2
.VAR e1, e2, e3, e4, e5, e6, e7, e8

DS_RUTINAS

````


## `src/apps/datos/det3.inc`

Datos 3×3.

````asm
; Matriz 3x3 de prueba: det = 3
#define N 3
MATRIZ:
    .WORD 2, 1, 3
    .WORD 1, 4, 2
    .WORD 3, 2, 5

````


## `src/apps/datos/det4.inc`

Datos 4×4.

````asm
; Matriz 4x4 de prueba
#define N 4
MATRIZ:
    .WORD 4, 1, 2, 3
    .WORD 1, 5, 3, 2
    .WORD 2, 3, 6, 1
    .WORD 3, 2, 1, 7

````


## `src/apps/datos/det5.inc`

Datos 5×5.

````asm
; Matriz 5x5 de prueba (diagonal dominante)
#define N 5
MATRIZ:
    .WORD 6, 1, 1, 2, 1
    .WORD 1, 7, 2, 1, 2
    .WORD 2, 1, 8, 1, 1
    .WORD 1, 2, 1, 9, 2
    .WORD 1, 1, 2, 1, 10

````


## `src/apps/datos/pivote.inc`

Datos con pivoteo.

````asm
; Matriz 3x3 con A[0][0] = 0: obliga a intercambiar filas. det = -5
#define N 3
MATRIZ:
    .WORD 0, 2, 1
    .WORD 1, 3, 2
    .WORD 2, 1, 4

````


## `src/apps/datos/singular.inc`

Datos singulares.

````asm
; Matriz 3x3 singular: la fila 2 es el doble de la fila 1. det = 0
#define N 3
MATRIZ:
    .WORD 1, 2, 3
    .WORD 2, 4, 6
    .WORD 1, 1, 1

````


## `scripts/correr.py`

Preprocesa, ensambla y ejecuta.

````python
#!/usr/bin/env python3
"""Preprocesa, ensambla y ejecuta una aplicacion de la Tarea 33.

Ejemplo:
    python3 scripts/correr.py src/apps/mezclas.asm -D N=16 --nombre mezclas16
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REPO = os.path.dirname(RAIZ)
DUOX = os.path.join(REPO, "src", "lp02_duox")
PP = os.path.join(REPO, "preprocesador", "pp")

sys.path.insert(0, DUOX)
import ejecutar as ej                      # noqa: E402
from ensamblador import ensamblar_archivo, a_hex   # noqa: E402


def preprocesar(app: str, salida: str, defines: list[str]) -> None:
    if not os.path.exists(PP):
        subprocess.run(["make", "-C", os.path.join(REPO, "preprocesador")], check=True)
    cmd = [PP,
           "-I", os.path.join(RAIZ, "src", "lib"),
           "-I", os.path.join(REPO, "src", "lp02_duox", "asm"),
           "-I", os.path.join(RAIZ, "src", "apps"),
           "-o", salida]
    for d in defines:
        cmd += ["-D", d]
    cmd.append(app)
    subprocess.run(cmd, check=True)


def ejecutar_asm(ruta_asm: str, directorio: str, nombre: str) -> dict:
    codigo, _simbolos, ens = ensamblar_archivo(ruta_asm)
    os.makedirs(directorio, exist_ok=True)
    with open(os.path.join(directorio, nombre + ".hex"), "w") as f:
        f.write(a_hex(codigo))
    with open(os.path.join(directorio, nombre + ".lst"), "w", encoding="utf-8") as f:
        f.write(ens.listado(codigo) + "\n")

    emu = ej.nueva_maquina(bytes(codigo), silencio=True)
    t0 = time.perf_counter()
    pasos = ej.correr(emu)
    segundos = time.perf_counter() - t0
    return {
        "salida": emu.salida,
        "pasos": pasos,
        "segundos": segundos,
        "bytes": len(codigo),
        "inicio": "0x1000",
        "fin": f"0x{0x1000 + len(codigo) - 1:04X}",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--nombre", default=None)
    ap.add_argument("--build", default=os.path.join(RAIZ, "build"))
    ap.add_argument("-D", dest="defines", action="append", default=[])
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    nombre = args.nombre or os.path.splitext(os.path.basename(args.app))[0]
    os.makedirs(args.build, exist_ok=True)
    plano = os.path.join(args.build, nombre + ".asm")
    preprocesar(args.app, plano, args.defines)
    r = ejecutar_asm(plano, args.build, nombre)
    r["nombre"] = nombre
    r["app"] = args.app
    r["defines"] = args.defines

    print(r["salida"], end="" if r["salida"].endswith("\n") else "\n")
    print(f"[Tarea33] {nombre}: {r['pasos']:,} instrucciones, "
          f"{r['segundos']:.3f} s, {r['bytes']} bytes ({r['inicio']}-{r['fin']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()

````


## `scripts/referencia.py`

Modelos de referencia.

````python
#!/usr/bin/env python3
"""Modelos de referencia en Python para validar las salidas de DUOXDS."""
from __future__ import annotations


def lcg(n: int, semilla: int = 12345) -> list[int]:
    xs = []
    for _ in range(n):
        semilla = (semilla * 1103515245 + 12345) & ((1 << 64) - 1)
        semilla &= (1 << 31) - 1
        xs.append(semilla % 1000)
    return xs


def merge_sort_contado(a: list[int]) -> tuple[list[int], int]:
    """Misma mezcla bottom-up de dsv_mezcla; devuelve (ordenado, comparaciones)."""
    a = a[:]
    n = len(a)
    tmp = [0] * n
    comp = 0
    w = 1
    while w < n:
        l = 0
        while l < n:
            mid = min(l + w, n)
            r = min(l + 2 * w, n)
            i, j, k = l, mid, l
            while k < r:
                if i >= mid:
                    tmp[k] = a[j]; j += 1
                elif j >= r:
                    tmp[k] = a[i]; i += 1
                else:
                    comp += 1
                    if a[i] <= a[j]:
                        tmp[k] = a[i]; i += 1
                    else:
                        tmp[k] = a[j]; j += 1
                k += 1
            for t in range(l, r):
                a[t] = tmp[t]
            l += 2 * w
        w *= 2
    return a, comp


def vec(xs) -> str:
    return "[" + ", ".join(str(x) for x in xs) + "]"


def mat(ms) -> str:
    return "[" + "; ".join(vec(f) for f in ms) + "]"


def matriz_producto(mf: int, mc: int, nc: int) -> dict:
    A = [[((i + 1) * 3 + (j + 2) * 5 + 7) % 10 for j in range(mc)] for i in range(mf)]
    B = [[(7 * i + 3 * j + 19) % 10 for j in range(nc)] for i in range(mc)]
    C = [[sum(A[i][k] * B[k][j] for k in range(mc)) for j in range(nc)] for i in range(mf)]
    x = list(range(1, mc + 1))
    r = [sum(A[i][k] * x[k] for k in range(mc)) for i in range(mf)]
    filas = [sum(f) for f in A]
    return {
        "A": f"A={mat(A)}",
        "B": f"B={mat(B)}",
        "C": f"C=A*B={mat(C)}",
        "x": f"x={vec(x)}",
        "r": f"r=A*x={vec(r)}",
        "filas": f"filas(A)={vec(filas)}",
    }


def det_bareiss(M: list[list[int]]) -> int:
    """Determinante exacto con pivoteo parcial (sin el signo de las permutaciones)."""
    A = [f[:] for f in M]
    n = len(A)
    if n == 1:
        return A[0][0]
    prev = 1
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))
        if A[p][k] == 0:
            return 0
        if p != k:
            A[k], A[p] = A[p], A[k]
        pv = A[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * pv - A[i][k] * A[k][j]) // prev
        prev = pv
    return A[n - 1][n - 1]


MATRICES = {
    "CASO3": [[2, 1, 3], [1, 4, 2], [3, 2, 5]],
    "CASO4": [[4, 1, 2, 3], [1, 5, 3, 2], [2, 3, 6, 1], [3, 2, 1, 7]],
    "CASO5": [[6, 1, 1, 2, 1], [1, 7, 2, 1, 2], [2, 1, 8, 1, 1],
              [1, 2, 1, 9, 2], [1, 1, 2, 1, 10]],
    "PIVOTE": [[0, 2, 1], [1, 3, 2], [2, 1, 4]],
    "SINGULAR": [[1, 2, 3], [2, 4, 6], [1, 1, 1]],
}

````


## `scripts/experimentos.py`

Batería de experimentos.

````python
#!/usr/bin/env python3
"""Bateria de experimentos de la Tarea 33.

Ejecuta las tres aplicaciones en varios escenarios, guarda las salidas en
pruebas/resultados/ y contrasta cada resultado con un modelo de referencia
en Python.  Genera resumen.csv y verificacion.txt.
"""
from __future__ import annotations

import csv
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

import correr                 # noqa: E402
import referencia as ref      # noqa: E402

BUILD = os.path.join(RAIZ, "build", "experimentos")
RES = os.path.join(RAIZ, "pruebas", "resultados")
APP = os.path.join(RAIZ, "src", "apps")

CASOS = [
    # nombre, app, defines, tipo
    ("mezclas_n8", "mezclas.asm", ["N=8"], "mezclas", 8),
    ("mezclas_n16", "mezclas.asm", ["N=16"], "mezclas", 16),
    ("mezclas_n32", "mezclas.asm", ["N=32"], "mezclas", 32),
    ("mezclas_n32_rapido", "mezclas.asm", ["N=32", "DS_SIN_COMPROBACION"],
     "mezclas", 32),
    ("matrices_3x3", "matrices.asm", [], "matrices", (3, 3, 3)),
    ("matrices_4x4", "matrices.asm", ["MF=4", "MC=4", "NC=4"], "matrices", (4, 4, 4)),
    ("matrices_6x6", "matrices.asm", ["MF=6", "MC=6", "NC=6"], "matrices", (6, 6, 6)),
    ("matrices_2x3x4", "matrices.asm", ["MF=2", "MC=3", "NC=4"], "matrices", (2, 3, 4)),
    ("det_3x3", "determinante.asm", ["CASO3"], "det", "CASO3"),
    ("det_4x4", "determinante.asm", ["CASO4"], "det", "CASO4"),
    ("det_5x5", "determinante.asm", ["CASO5"], "det", "CASO5"),
    ("det_pivote", "determinante.asm", ["PIVOTE"], "det", "PIVOTE"),
    ("det_singular", "determinante.asm", ["SINGULAR"], "det", "SINGULAR"),
    ("errores_rango", "errores.asm", [], "errores", None),
]


def lineas(salida: str) -> list[str]:
    return [l for l in salida.splitlines() if l.strip()]


def verificar(tipo: str, dato, salida: str) -> list[tuple[str, bool, str]]:
    ls = lineas(salida)
    res: list[tuple[str, bool, str]] = []

    def check(nombre: str, ok: bool, detalle: str = "") -> None:
        res.append((nombre, ok, detalle))

    if tipo == "mezclas":
        n = dato
        xs = ref.lcg(n)
        ordenado, comp = ref.merge_sort_contado(xs)
        esperado = {
            "N": f"N={n}",
            "ENTRADA": f"ENTRADA: {ref.vec(xs)}",
            "SALIDA": f"SALIDA:  {ref.vec(ordenado)}",
            "COMPARACIONES": f"COMPARACIONES={comp}",
            "ORDENADO": "ORDENADO=SI",
            "ESTADO": "ESTADO=0",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    elif tipo == "matrices":
        mf, mc, nc = dato
        e = ref.matriz_producto(mf, mc, nc)
        for k, v in e.items():
            check(k, v in ls, v)
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "det":
        M = ref.MATRICES[dato]
        d = ref.det_bareiss(M)
        # El signo de las permutaciones se calcula con la paridad de la
        # permutacion de filas; el modelo de referencia lo obtiene con la
        # definicion por permutaciones.
        import itertools
        n = len(M)
        exacto = 0
        for p in itertools.permutations(range(n)):
            inv = sum(1 for i in range(n) for j in range(i + 1, n) if p[i] > p[j])
            prod = 1
            for i in range(n):
                prod *= M[i][p[i]]
            exacto += (-1 if inv % 2 else 1) * prod
        check("N", f"N={n}" in ls, f"N={n}")
        check("DET", f"DET={exacto}" in ls, f"DET={exacto}")
        sing = "SI" if exacto == 0 else "NO"
        check("SINGULAR", f"SINGULAR={sing}" in ls, f"SINGULAR={sing}")
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "errores":
        esperado = {
            "E1_INDICE": "E1_INDICE=2",
            "E2_SET": "E2_SET=2",
            "E3_VALIDO": "E3_VALIDO=0",
            "E4_HANDLE": "E4_HANDLE=1",
            "E5_CAPACIDAD": "E5_CAPACIDAD=3",
            "E6_FILA": "E6_FILA=6",
            "E7_VALIDO": "E7_VALIDO=0",
            "E8_DIMENSION": "E8_DIMENSION=4",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    return res


def main() -> int:
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    filas = []
    fallos = 0
    detalle_verif: list[str] = []

    for nombre, app, defines, tipo, dato in CASOS:
        plano = os.path.join(BUILD, nombre + ".asm")
        correr.preprocesar(os.path.join(APP, app), plano, defines)
        r = correr.ejecutar_asm(plano, BUILD, nombre)
        ruta_txt = os.path.join(RES, nombre + ".txt")
        with open(ruta_txt, "w", encoding="utf-8") as f:
            f.write(f"# caso: {nombre}\n")
            f.write(f"# app: {app}\n")
            f.write(f"# defines: {' '.join(defines) if defines else '(ninguno)'}\n")
            f.write(f"# instrucciones: {r['pasos']}\n")
            f.write(f"# tiempo_s: {r['segundos']:.6f}\n")
            f.write(f"# bytes: {r['bytes']} ({r['inicio']}-{r['fin']})\n\n")
            f.write(r["salida"])

        checks = verificar(tipo, dato, r["salida"])
        ok = all(c[1] for c in checks) and r["salida"].strip() != ""
        if not ok:
            fallos += 1
        detalle_verif.append(f"== {nombre} ==")
        for cnombre, cok, cdet in checks:
            detalle_verif.append(f"  [{'OK' if cok else 'FALLA'}] {cnombre}: {cdet}")
            if not cok:
                detalle_verif.append(f"    salida real:\n{r['salida']}")
        detalle_verif.append("")

        filas.append({
            "caso": nombre,
            "app": app,
            "defines": " ".join(defines),
            "instrucciones": r["pasos"],
            "tiempo_s": f"{r['segundos']:.6f}",
            "bytes": r["bytes"],
            "verificacion": "OK" if ok else "FALLA",
        })

    with open(os.path.join(RES, "resumen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    with open(os.path.join(RES, "verificacion.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(detalle_verif))

    print("\n".join(f"{x['caso']:22s} {str(x["instrucciones"]):>10s} instr  "
                    f"{x['tiempo_s']:>9s} s  {x['verificacion']}"
                    for x in filas))
    print(f"\nCasos: {len(filas)}   Fallos: {fallos}")
    print(f"Resultados en {RES}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())

````


## `Makefile`

Automatización.

````make
# Makefile - Tarea 33: libreria DUOXDS
#
#   make pp            compila el preprocesador del repositorio
#   make humo          prueba minima de la libreria
#   make experimentos  ejecuta los 14 casos y verifica contra Python
#   make pdf           genera el documento de codigo, el completo y los PDF
#   make todo          pp + experimentos + pdf
#   make limpiar       borra artefactos generados

PYTHON ?= python3
PP     := ../preprocesador/pp

.PHONY: todo pp humo experimentos pdf limpiar

todo: pp experimentos pdf

pp:
	$(MAKE) -C ../preprocesador

humo: pp
	$(PYTHON) scripts/correr.py src/apps/humo.asm --nombre humo

experimentos: pp
	$(PYTHON) scripts/experimentos.py

pdf:
	$(PYTHON) scripts/generar_documentos.py

limpiar:
	rm -rf build/experimentos build/*.asm build/*.hex build/*.lst
	rm -rf ../src/lp02_duox/bin/humo.* ../src/lp02_duox/bin/prueba_mezclas8.*
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +

````


## `README.md`

Guía rápida de la entrega.

````markdown
# Tarea 33 — Librería DUOXDS

Librería de **vectores y matrices** para la máquina DUOS, incluida mediante el
**preprocesador** del SPL de DUOX. Incluye el algoritmo de **mezclas** (merge
sort) y dos aplicaciones adicionales: **producto de matrices** y **determinante
por Bareiss**.

**Integrantes**

* Ramirez Escalante Jared Mijail
* Ospina Valderrama Sara Isabel
* Lancheros Ramirez David Felipe
* Rodriguez Bohorquez Gonzalo
* Cristancho Alvarez Juan Manual
* Hernandez Garcia Jorge Andres

## Inicio rápido

```bash
cd Tarea-33
make pp            # compila el preprocesador (flex + cc)
make humo          # prueba mínima
make experimentos  # 14 casos, resultados y verificación
make pdf           # documentos en docs/pdf/
```

Si ya existe `../preprocesador/pp`, se puede omitir `make pp`.

## Estructura

```
Tarea-33/
├── docs/
│   ├── 01_marco_teorico.md
│   ├── 02_descripcion_justificacion.md
│   ├── 03_diseno_pseudocodigo.md
│   ├── 04_codigo_fuente.md          (generado)
│   ├── 05_manual_usuario_tecnico.md
│   ├── 06_experimentacion_resultados.md
│   ├── Tarea33_completo.md          (generado)
│   └── pdf/                         (PDF de cada entregable)
├── src/
│   ├── lib/
│   │   ├── ds.h                     configuración e interfaz común
│   │   ├── chk.inc                  validación y acceso indirecto
│   │   ├── io.inc                   impresión de enteros
│   │   ├── vector.inc               TAD vector y mezclas
│   │   └── matriz.inc               TAD matriz y productos
│   └── apps/
│       ├── mezclas.asm              problema 1
│       ├── matrices.asm             problema 2
│       ├── determinante.asm         problema 3 (Bareiss)
│       ├── errores.asm              pruebas de rango
│       ├── humo.asm                 prueba mínima
│       └── datos/                   tablas para determinante
├── scripts/
│   ├── correr.py                    preprocesa + ensambla + ejecuta
│   ├── referencia.py                modelos independientes en Python
│   ├── experimentos.py              14 casos y verificación
│   └── generar_documentos.py        Markdown -> PDF
├── pruebas/resultados/              salidas, CSV y verificación
└── build/                           artefactos generados
```

## Ejemplo de uso

```asm
#include "ds.h"
#include "vector.inc"

inicio:
    DS_INSTALAR
    SET v, 1
    SET n, 8
    VEC_NUEVO v, n
    ; ... llenar con VEC_SET ...
    VEC_MEZCLA v
    VEC_IMPRIMIR v
    DS_NL
    HALT

.VAR v, n
DS_RUTINAS
```

Compilación manual:

```bash
../preprocesador/pp -I src/lib -I ../src/lp02_duox/asm \
  -D N=16 src/apps/mezclas.asm -o build/mezclas16.asm
python3 ../src/lp02_duox/ejecutar.py build/mezclas16.asm
```

## Documentos

| Entregable | PDF |
| --- | --- |
| a. Marco teórico | `docs/pdf/01_marco_teorico.pdf` |
| b. Descripción y justificación | `docs/pdf/02_descripcion_justificacion.pdf` |
| c. Diseño y pseudocódigo | `docs/pdf/03_diseno_pseudocodigo.pdf` |
| d. Código fuente | `docs/pdf/04_codigo_fuente.pdf` |
| e. Manual de usuario y técnico | `docs/pdf/05_manual_usuario_tecnico.pdf` |
| f. Experimentación | `docs/pdf/06_experimentacion_resultados.pdf` |
| Documento completo | `docs/pdf/Tarea33_completo.pdf` |

## Resultados

Los 14 casos de `make experimentos` terminan con `verificación = OK`. El resumen
está en `pruebas/resultados/resumen.csv` y el detalle en
`pruebas/resultados/verificacion.txt`.

## Requisitos

* FLEX 2.6.4 y GCC para el preprocesador.
* Python 3.10+ para el ensamblador, el emulador y los experimentos.
* Pandoc 3.x y Typst 0.15+ solo para regenerar los PDF.

> Nota de compatibilidad: en `preprocesador/src/pp.l` los comentarios que
> estaban al final de las definiciones se movieron a la línea anterior. FLEX
> 2.6.4 interpreta un `/* ... */` en línea como parte del patrón y rechaza las
> reglas; el cambio no altera el comportamiento del preprocesador (la batería
> `make -C preprocesador test` pasa completa).

````
