; =====================================================================
;  Escenario 2 - Lista enlazada en el montículo: inserción, borrado,
;  reutilización del hueco y liberación completa (sin fugas)
;
;  Programa DUOXC equivalente:
;
;      struct Nodo { int valor; Nodo* sig; };     // 16 bytes
;
;      proc main() {
;          Nodo* cabeza = null;
;          int k = 1;
;          while k <= 5 do                        // inserta 10..50 al inicio
;              Nodo* n = malloc(sizeof(Nodo));
;              n->valor = k * 10;
;              n->sig = cabeza;
;              cabeza = n;
;              k += 1;
;          done
;          imprimir(cabeza);                      // 50 40 30 20 10
;          borrar(cabeza, 30);                    // free del nodo 30
;          Nodo* m = malloc(sizeof(Nodo));        // reutiliza el hueco del 30
;          m->valor = 99; m->sig = cabeza; cabeza = m;
;          imprimir(cabeza);                      // 99 50 40 20 10
;          liberar_todo(cabeza);                  // el montículo queda vacío
;          halt;
;      }
;
;  Ejecutar:  py 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario2_lista_enlazada.asm --heap
; =====================================================================
#include <memoria>

inicio:
    PUSH __FIN_IMAGEN
    STORE dx_SPS
    PUSH 0
    STORE cabeza

    ; ---- inserta 5 nodos al inicio de la lista
    PUSH 1
    STORE k
insertar:
    LOAD k
    PUSH 6
    SUB                     ; TOS = k - 6
    JZ insertados
    LOAD k
    PUSH 10
    MUL
    STORE valor
    CALL nuevo_nodo         ; cabeza = Nodo(valor, cabeza)
    LOAD k
    PUSH 1
    ADD
    STORE k
    JMP insertar
insertados:
    PRINTS "lista inicial:  "
    CALL imprimir
foto_1:                     ; 5 nodos ocupados

    ; ---- borra el nodo con valor 30
    PUSH 30
    STORE valor
    CALL borrar
    PRINTS "free(nodo 30) en "
    LOAD borrado
    STORE R_X
    CALL imp_hex
    PRINTS " -> estado "
    LOAD dx_MM_STATUS
    STORE R_X
    CALL imp_int
    CALL nl
    PRINTS "sin el 30:      "
    CALL imprimir
foto_2:                     ; hueco libre en medio de la lista

    ; ---- inserta 99: malloc debe reutilizar el hueco (primer ajuste)
    PUSH 99
    STORE valor
    CALL nuevo_nodo
    PRINTS "malloc(16) para el 99 -> "
    LOAD cabeza
    STORE R_X
    CALL imp_hex
    LOAD cabeza
    LOAD borrado
    SUB                     ; cabeza - borrado: 0 si es el mismo bloque
    JNZ no_reutiliza
    PRINTS " (reutiliza el hueco del 30)"
no_reutiliza:
    CALL nl
    PRINTS "con el 99:      "
    CALL imprimir
foto_3:

    ; ---- libera todos los nodos
    PUSH 0
    STORE fallos
    LOAD cabeza
    STORE p
liberar:
    LOAD p
    PUSH 0
    ADD
    JZ liberados
    LOAD p                  ; sig = p->sig   (antes de liberar p)
    PUSH 8
    ADD
    STORE R_X
    CALL peek
    LOAD R_V
    STORE sig
    LOAD p                  ; free(p)
    STORE dx_MM_ARG
    CALL dx_mm_free
    LOAD dx_MM_STATUS
    LOAD fallos
    ADD
    STORE fallos
    LOAD sig
    STORE p
    JMP liberar
liberados:
    PUSH 0
    STORE cabeza
    PRINTS "liberar todo -> errores "
    LOAD fallos
    STORE R_X
    CALL imp_int
    PRINTS ", base del monticulo = "
    LOAD dx_MM_BASE
    STORE R_X
    CALL imp_hex
    CALL nl
foto_4:                     ; montículo vacío
    HALT

; ---------------------------------------------------------------------
; nuevo_nodo: n = malloc(16); n->valor = valor; n->sig = cabeza; cabeza = n
; ---------------------------------------------------------------------
nuevo_nodo:
    PUSH 16
    STORE dx_MM_SIZE
    LOAD dx_SPS
    STORE dx_MM_STACK
    CALL dx_mm_malloc
    LOAD dx_MM_RES
    STORE nodo
    LOAD nodo               ; nodo->valor = valor
    STORE R_X
    LOAD valor
    STORE R_V
    CALL poke
    LOAD nodo               ; nodo->sig = cabeza
    PUSH 8
    ADD
    STORE R_X
    LOAD cabeza
    STORE R_V
    CALL poke
    LOAD nodo
    STORE cabeza
    RET

; ---------------------------------------------------------------------
; imprimir: recorre la lista desde cabeza e imprime los valores
; ---------------------------------------------------------------------
imprimir:
    LOAD cabeza
    STORE q
imp_sig:
    LOAD q
    PUSH 0
    ADD
    JZ imp_fin
    LOAD q
    STORE R_X
    CALL peek
    LOAD R_V
    STORE R_X
    CALL imp_int
    PUSH 32
    OUT
    LOAD q
    PUSH 8
    ADD
    STORE R_X
    CALL peek
    LOAD R_V
    STORE q
    JMP imp_sig
imp_fin:
    CALL nl
    RET

; ---------------------------------------------------------------------
; borrar: quita de la lista el primer nodo con valor == valor y lo libera.
;         Deja su dirección en 'borrado' (0 si no estaba).
; ---------------------------------------------------------------------
borrar:
    PUSH 0
    STORE borrado
    PUSH 0
    STORE ant
    LOAD cabeza
    STORE q
bor_bucle:
    LOAD q
    PUSH 0
    ADD
    JZ bor_fin
    LOAD q
    STORE R_X
    CALL peek
    LOAD R_V
    LOAD valor
    SUB                     ; q->valor - valor
    JZ bor_encontrado
    LOAD q
    STORE ant
    LOAD q
    PUSH 8
    ADD
    STORE R_X
    CALL peek
    LOAD R_V
    STORE q
    JMP bor_bucle
bor_encontrado:
    LOAD q                  ; sig = q->sig
    PUSH 8
    ADD
    STORE R_X
    CALL peek
    LOAD R_V
    STORE sig
    LOAD ant
    PUSH 0
    ADD
    JNZ bor_medio
    LOAD sig                ; era la cabeza
    STORE cabeza
    JMP bor_libera
bor_medio:
    LOAD ant                ; ant->sig = sig
    PUSH 8
    ADD
    STORE R_X
    LOAD sig
    STORE R_V
    CALL poke
bor_libera:
    LOAD q
    STORE borrado
    LOAD q                  ; free(q)
    STORE dx_MM_ARG
    CALL dx_mm_free
bor_fin:
    RET

#include "rutinas.inc"

.VAR dx_SPS, cabeza, k, valor, nodo, p, q, ant, sig, borrado, fallos
