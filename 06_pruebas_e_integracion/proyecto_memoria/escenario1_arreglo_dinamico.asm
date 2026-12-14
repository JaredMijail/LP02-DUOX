; =====================================================================
;  Escenario 1 - Arreglo dinámico de enteros con malloc/free
;
;  Programa DUOXC equivalente:
;
;      proc main() {
;          int n = 5;
;          int* v = malloc(n * sizeof(int));     // 40 bytes
;          int i = 0;
;          int suma = 0;
;          while i < n do
;              v[i] = (i + 1) * 11;
;              suma += v[i];
;              i += 1;
;          done
;          println(v[0], " ", v[1], " ", v[2], " ", v[3], " ", v[4]);
;          println(suma);                       // 165
;          free(v);
;          free(null);                          // permitido: no hace nada
;          halt;
;      }
;
;  Las llamadas a malloc/free usan la misma secuencia que emite
;  generador.c (dx_MM_SIZE, dx_MM_STACK = dx_SPS, CALL dx_mm_malloc ...).
;  Las etiquetas foto_N marcan los puntos donde correr_escenarios.py
;  toma una "foto" del montículo.
;
;  Ejecutar:  py 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario1_arreglo_dinamico.asm --heap
; =====================================================================
#include <memoria>

inicio:
    PUSH __FIN_IMAGEN       ; la pila de marcos empieza al final de la imagen,
    STORE dx_SPS            ; igual que en un programa compilado

    ; ---- int* v = malloc(n * sizeof(int))
    PUSH 5
    STORE n
    LOAD n
    PUSH 8
    MUL
    STORE dx_MM_SIZE
    LOAD dx_SPS
    STORE dx_MM_STACK
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE v

    PRINTS "malloc(40) -> v = "
    LOAD v
    STORE R_X
    CALL imp_hex
    CALL nl

    ; ---- while i < n do v[i] = (i + 1) * 11; suma += v[i]; i += 1; done
    PUSH 0
    STORE i
    PUSH 0
    STORE suma
llenar:
    LOAD i
    LOAD n
    SUB                     ; TOS = i - n
    JZ lleno
    LOAD i                  ; R_X = v + 8*i
    PUSH 8
    MUL
    LOAD v
    ADD
    STORE R_X
    LOAD i                  ; R_V = (i + 1) * 11
    PUSH 1
    ADD
    PUSH 11
    MUL
    STORE R_V
    CALL poke               ; v[i] = R_V
    LOAD suma
    LOAD R_V
    ADD
    STORE suma
    LOAD i
    PUSH 1
    ADD
    STORE i
    JMP llenar
lleno:

    ; ---- imprime v[0..n-1] leyendo del montículo
    PRINTS "v = "
    PUSH 0
    STORE i
mostrar:
    LOAD i
    LOAD n
    SUB
    JZ mostrado
    LOAD i
    PUSH 8
    MUL
    LOAD v
    ADD
    STORE R_X
    CALL peek
    LOAD R_V
    STORE R_X
    CALL imp_int
    PUSH 32
    OUT
    LOAD i
    PUSH 1
    ADD
    STORE i
    JMP mostrar
mostrado:
    CALL nl
    PRINTS "suma = "
    LOAD suma
    STORE R_X
    CALL imp_int
    CALL nl

foto_1:                     ; montículo con el arreglo reservado

    ; ---- free(v)
    LOAD v
    STORE dx_MM_ARG
    CALL dx_mm_free
    PRINTS "free(v) -> estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl

    ; ---- free(null)
    PUSH 0
    STORE dx_MM_ARG
    CALL dx_mm_free
    PRINTS "free(null) -> estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl

    PRINTS "base del monticulo = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl

foto_2:                     ; montículo vacío otra vez
    HALT

#include "rutinas.inc"

.VAR dx_SPS, n, v, i, suma
