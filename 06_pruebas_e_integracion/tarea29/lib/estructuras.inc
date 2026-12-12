; =====================================================================
;  estructuras.inc  -  Libreria basica de estructuras de datos para DUOS
;  LP02 - Tarea 29 - Grupo F
;  Autores: Gonzalo Rodriguez Bohorquez, Jared Mijail Ramirez Escalante,
;           David Felipe Lancheros Ramirez, Jorge Andres Hernandez Garcia,
;           Sara Isabel Ospina Valderrama, Juan Manuel Cristancho Alvarez,
;           Sebastian Steeven Rodriguez Ortiz
;
;  Uso (el preprocesador del SPL la incluye y la gestiona):
;
;      #define ED_ZONA 0x9F00          ; opcional: zona de trabajo
;      #include <estructuras>           ; biblioteca precompilada estructuras.lib
;      ...
;      ED_INICIAR                       ; primera instruccion del programa
;
;  Estructuras (todas viven en el monticulo de la libreria):
;
;    Lista (vector):  [ capacidad | longitud | e0 | e1 | ... ]
;    Matriz:          [ filas | columnas | a00 | a01 | ... ]  (por filas)
;
;  Cada casilla es una palabra de 64 bits. Una variable de tipo lista o
;  matriz guarda la DIRECCION de la estructura. Los operandos de las macros
;  son variables de memoria (.VAR); las macros con sufijo I reciben
;  constantes. Los indices empiezan en 0 y se verifican: un indice fuera de
;  rango o un monticulo agotado imprime un mensaje y detiene la maquina.
;
;  Acceso indirecto. El ISA de DUOS solo tiene LOAD/STORE con direccion
;  inmediata, asi que la libreria escribe la direccion calculada en el
;  operando de la propia instruccion LOAD/STORE antes de ejecutarla
;  (codigo automodificable, como en la maquina de von Neumann).
;
;  La libreria no usa CALL, JLT ni JGT nativos: macros.inc los redefine
;  como macros. Asi ambas inclusiones pueden convivir en un programa.
;  Las comparaciones son sin signo y validas para valores < 2^63.
; =====================================================================

#ifndef ESTRUCTURAS_INC
#define ESTRUCTURAS_INC

; Biblioteca precompilada: este archivo es la FUENTE de
; src/lp02_duox/bibliotecas/estructuras.lib (ensamblador.py --bibliotecas).
; Un programa la usa con #include <estructuras>. Usa las macros de macros.inc:
#include <macros>

#ifndef ED_ZONA
#define ED_ZONA 0x9F00
#endif
#ifndef ED_HEAP_FIN
#define ED_HEAP_FIN 0xF000
#endif

; ----------------------------------------------- variables de la libreria
.EQU ED_HP,   ED_ZONA + 0x00     ; siguiente direccion libre del monticulo
.EQU ED_LIM,  ED_ZONA + 0x08     ; fin del monticulo + 1
.EQU ED_T0,   ED_ZONA + 0x10     ; temporales internos
.EQU ED_T1,   ED_ZONA + 0x18
.EQU ED_T2,   ED_ZONA + 0x20
.EQU ED_T3,   ED_ZONA + 0x28
.EQU ED_T4,   ED_ZONA + 0x30
.EQU ED_T5,   ED_ZONA + 0x38
.EQU ED_T6,   ED_ZONA + 0x40
.EQU ED_T7,   ED_ZONA + 0x48
.EQU ED_T8,   ED_ZONA + 0x50
.EQU ED_T9,   ED_ZONA + 0x58
.EQU ED_T10,  ED_ZONA + 0x60
.EQU ED_T11,  ED_ZONA + 0x68
.EQU ED_PX,   ED_ZONA + 0x70     ; impresion de enteros
.EQU ED_PP,   ED_ZONA + 0x78
.EQU ED_PT,   ED_ZONA + 0x80
.EQU ED_HEAP_INI, ED_ZONA + 0x100
.EQU ED_B63,  1 << 63

; =====================================================================
;  Macros internas
; =====================================================================

.MACRO _ED_LEERDIR d       ; d <- MEM[TOS]
    STORE %%op+1
%%op:
    LOAD 0
    STORE \d
.ENDM

.MACRO _ED_PONER x         ; MEM[TOS] <- x
    STORE %%op+1
    LOAD \x
%%op:
    STORE 0
.ENDM

.MACRO _ED_SI_GE a, b, L   ; si a >= b ir a L   (t = (a-b+2^63) div 2^63)
    LOAD \a
    LOAD \b
    SUB
    PUSH ED_B63
    ADD
    PUSH ED_B63
    SWAP
    DIV
    PUSH 1
    SUB
    JZ \L
.ENDM

.MACRO _ED_SI_LT a, b, L   ; si a < b ir a L
    LOAD \a
    LOAD \b
    SUB
    PUSH ED_B63
    ADD
    PUSH ED_B63
    SWAP
    DIV
    PUSH 0
    SUB
    JZ \L
.ENDM

.MACRO _ED_RESERVAR d, n   ; d <- monticulo; reserva 16 + 8*n bytes
    LOAD ED_HP
    STORE \d
    LOAD \n
    PUSH 8
    MUL
    LOAD \d
    ADD
    PUSH 16
    ADD
    STORE ED_HP
    _ED_SI_GE ED_HP, ED_LIM, ed_error_memoria
.ENDM

; =====================================================================
;  Inicializacion
; =====================================================================

.MACRO ED_INICIAR          ; primera instruccion del programa
    PUSH ED_HEAP_INI
    STORE ED_HP
    PUSH ED_HEAP_FIN + 1
    STORE ED_LIM
    JMP %%sigue
ed_error_rango:
    PRINTS "ERROR: indice fuera de rango"
    PUTC 10
    HALT
ed_error_memoria:
    PRINTS "ERROR: monticulo agotado"
    PUTC 10
    HALT
ed_error_lleno:
    PRINTS "ERROR: lista llena"
    PUTC 10
    HALT
%%sigue:
.ENDM

; =====================================================================
;  Listas (vectores)
; =====================================================================

.MACRO VEC_NUEVO v, cap    ; v <- lista vacia con capacidad cap (variable)
    _ED_RESERVAR \v, \cap
    LOAD \v
    _ED_PONER \cap
.ENDM

.MACRO VEC_NUEVOI v, cap   ; v <- lista vacia con capacidad cap (constante)
    PUSH \cap
    STORE ED_T3
    VEC_NUEVO \v, ED_T3
.ENDM

.MACRO VEC_DESDE v, etq    ; v <- lista declarada en el programa con
    PUSH \etq              ;      etq: .WORD capacidad, longitud, e0, e1, ...
    STORE \v
.ENDM

.MACRO VEC_CAP d, v        ; d <- capacidad de v
    LOAD \v
    _ED_LEERDIR \d
.ENDM

.MACRO VEC_LONG d, v       ; d <- longitud de v
    LOAD \v
    PUSH 8
    ADD
    _ED_LEERDIR \d
.ENDM

.MACRO VEC_FIJARLONG v, n  ; longitud de v <- n (n <= capacidad; casillas nuevas en 0)
    VEC_CAP ED_T0, \v
    _ED_SI_LT ED_T0, \n, ed_error_lleno
    LOAD \v
    PUSH 8
    ADD
    _ED_PONER \n
.ENDM

.MACRO _ED_ELEM v, i       ; TOS <- direccion de v[i] (verifica i < longitud)
    VEC_LONG ED_T0, \v
    _ED_SI_GE \i, ED_T0, ed_error_rango
    LOAD \i
    PUSH 8
    MUL
    LOAD \v
    ADD
    PUSH 16
    ADD
.ENDM

.MACRO VEC_LEER d, v, i    ; d <- v[i]
    _ED_ELEM \v, \i
    _ED_LEERDIR \d
.ENDM

.MACRO VEC_ESCRIBIR v, i, x ; v[i] <- x
    _ED_ELEM \v, \i
    _ED_PONER \x
.ENDM

.MACRO VEC_AGREGAR v, x    ; agrega x al final de v
    VEC_LONG ED_T1, \v
    VEC_CAP ED_T0, \v
    _ED_SI_GE ED_T1, ED_T0, ed_error_lleno
    LOAD ED_T1
    PUSH 8
    MUL
    LOAD \v
    ADD
    PUSH 16
    ADD
    _ED_PONER \x
    LOAD ED_T1
    PUSH 1
    ADD
    STORE ED_T1
    LOAD \v
    PUSH 8
    ADD
    _ED_PONER ED_T1
.ENDM

.MACRO VEC_AGREGARI v, k   ; agrega la constante k al final de v
    PUSH \k
    STORE ED_T4
    VEC_AGREGAR \v, ED_T4
.ENDM

.MACRO VEC_INTERCAMBIAR v, i, j ; v[i] <-> v[j]
    VEC_LEER ED_T4, \v, \i
    VEC_LEER ED_T5, \v, \j
    VEC_ESCRIBIR \v, \i, ED_T5
    VEC_ESCRIBIR \v, \j, ED_T4
.ENDM

.MACRO VEC_IMPRIMIR v      ; imprime [e0, e1, ...]
    PUTC 91
    VEC_LONG ED_T7, \v
    PUSH 0
    STORE ED_T6
%%ciclo:
    _ED_SI_GE ED_T6, ED_T7, %%fin
    LOAD ED_T6
    PUSH 0
    SUB
    JZ %%primero
    PUTC 44
    PUTC 32
%%primero:
    VEC_LEER ED_T5, \v, ED_T6
    ED_IMPRIMIR_ENTERO ED_T5
    LOAD ED_T6
    PUSH 1
    ADD
    STORE ED_T6
    JMP %%ciclo
%%fin:
    PUTC 93
.ENDM

; =====================================================================
;  Matrices
; =====================================================================

.MACRO MAT_NUEVA m, f, c   ; m <- matriz f x c en ceros (variables)
    LOAD \f
    LOAD \c
    MUL
    STORE ED_T2
    _ED_RESERVAR \m, ED_T2
    LOAD \m
    _ED_PONER \f
    LOAD \m
    PUSH 8
    ADD
    _ED_PONER \c
.ENDM

.MACRO MAT_NUEVAI m, f, c  ; m <- matriz f x c en ceros (constantes)
    PUSH \f
    STORE ED_T8
    PUSH \c
    STORE ED_T9
    MAT_NUEVA \m, ED_T8, ED_T9
.ENDM

.MACRO MAT_FILAS d, m      ; d <- numero de filas
    LOAD \m
    _ED_LEERDIR \d
.ENDM

.MACRO MAT_COLS d, m       ; d <- numero de columnas
    LOAD \m
    PUSH 8
    ADD
    _ED_LEERDIR \d
.ENDM

.MACRO _ED_CELDA m, i, j   ; TOS <- direccion de m[i][j] (verifica i y j)
    MAT_FILAS ED_T0, \m
    _ED_SI_GE \i, ED_T0, ed_error_rango
    MAT_COLS ED_T1, \m
    _ED_SI_GE \j, ED_T1, ed_error_rango
    LOAD \i
    LOAD ED_T1
    MUL
    LOAD \j
    ADD
    PUSH 8
    MUL
    LOAD \m
    ADD
    PUSH 16
    ADD
.ENDM

.MACRO MAT_LEER d, m, i, j ; d <- m[i][j]
    _ED_CELDA \m, \i, \j
    _ED_LEERDIR \d
.ENDM

.MACRO MAT_ESCRIBIR m, i, j, x ; m[i][j] <- x
    _ED_CELDA \m, \i, \j
    _ED_PONER \x
.ENDM

.MACRO MAT_IMPRIMIR m      ; imprime la matriz, una fila por linea
    MAT_FILAS ED_T10, \m
    MAT_COLS ED_T11, \m
    PUSH 0
    STORE ED_T8
%%fila:
    _ED_SI_GE ED_T8, ED_T10, %%fin
    PUTC 124
    PUSH 0
    STORE ED_T9
%%col:
    _ED_SI_GE ED_T9, ED_T11, %%finfila
    PUTC 32
    MAT_LEER ED_T5, \m, ED_T8, ED_T9
    ED_IMPRIMIR_ENTERO ED_T5
    LOAD ED_T9
    PUSH 1
    ADD
    STORE ED_T9
    JMP %%col
%%finfila:
    PUTC 32
    PUTC 124
    PUTC 10
    LOAD ED_T8
    PUSH 1
    ADD
    STORE ED_T8
    JMP %%fila
%%fin:
.ENDM

; =====================================================================
;  Impresion de enteros sin signo (< 2^63) en decimal
; =====================================================================

.MACRO ED_IMPRIMIR_ENTERO x
    LOAD \x
    STORE ED_PX
    PUSH 1
    STORE ED_PP
%%sube:                    ; p <- mayor potencia de 10 <= x
    LOAD ED_PP
    PUSH 10
    MUL
    STORE ED_PT
    _ED_SI_LT ED_PX, ED_PT, %%baja
    LOAD ED_PT
    STORE ED_PP
    JMP %%sube
%%baja:                    ; imprime x div p, x <- x mod p, p <- p div 10
    LOAD ED_PP
    LOAD ED_PX
    DIV
    PUSH 48
    ADD
    OUT
    LOAD ED_PP
    LOAD ED_PX
    MOD
    STORE ED_PX
    PUSH 10
    LOAD ED_PP
    DIV
    STORE ED_PP
    JNZ %%baja
.ENDM

#endif
