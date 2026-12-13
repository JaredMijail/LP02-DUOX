# Compilador DUOXC en YACC / Bison — Talleres #02 y #03

> **Asignatura:** Lenguajes de Programacion (LP02) — Universidad Nacional de Colombia  
> **Grupo:** Grupo F (`LP02-DUOX`)  
> **Arquitectura Destino:** Maquina de Pila DUOX / DUOS (64 bits, FPU IEEE 754 `binary64`)

---

## 1. Descripcion General

Este directorio contiene la implementacion en **C99 + FLEX + YACC/Bison** del compilador para el lenguaje estructurado de alto nivel **DUOXC (`.dx`)**, alineada con la gramatica oficial E-BNF ([`02_compilador/02_gramatica_ebnf/gramatica_duoxc.md`](../02_gramatica_ebnf/gramatica_duoxc.md)), el analizador lexico ajustado con `TOKEN_ID_TIPO` ([`02_compilador/01_analizador_lexico/duoxc.l`](../01_analizador_lexico/duoxc.l)), la interpretacion semantica de dos pasadas ([`02_compilador/03_analisis_semantico/semantica_duoxc.md`](../03_analisis_semantico/semantica_duoxc.md)) y el repertorio real de 48 instrucciones nativas de la CPU DUOX ([`docs/ISA_CPU.md`](../../docs/ISA_CPU.md)).

### Cadena interna del compilador

```
fuente.dx ──▶ duoxc.l (FLEX, 134 tokens + ID_TIPO)
          ──▶ duoxc.y (Bison LALR(1), 69 producciones -> AST)
          ──▶ semantico.c (2 pasadas + tabla_simbolos.c: tipos, ambitos, FPU, marcos)
          ──▶ generador.c (codigo DUOX 64-bit: dx_FP/dx_SPS, LOAD_OFF/STORE_OFF, FPU/mate)
          ──▶ salida.asm ──▶ 03_ensamblador/ensamblador.py ──▶ 04_cargador/cargador.py ──▶ 05_emulador_duos/emuladorDuos.py
```

---

## 2. Estructura de Archivos

| Archivo | Funcion |
| :--- | :--- |
| `Makefile` | Automatiza la generacion con `bison -d -v`, `flex` y `gcc -std=c99` (`./duoxc_compiler`). |
| `main.c` | Driver CLI: abre el fuente `.dx`, invoca parseo, analisis semantico y escritura limpia a `.asm`. |
| `duoxc.l` | Especificacion FLEX alineada con `02_compilador/01_analizador_lexico/duoxc.l` (36 keywords, 48 opcodes `@asm_*`, literales multibase y distincion dinamica `TOKEN_ID` / `TOKEN_ID_TIPO`). |
| `duoxc.y` | Gramatica Bison LALR(1) libre de conflictos que construye el AST de las 69 producciones. |
| `ast.h`, `ast.c` | Representacion de nodos del Arbol de Sintaxis Abstracta y listas enlazadas. |
| `tabla_simbolos.h`, `tabla_simbolos.c` | Pila de ambitos, resolucion de `struct` y campos (`offset_bytes`), asignacion de desplazamientos en marco (`FP+offset`) y tabla de tipos registrados para `TOKEN_ID_TIPO`. |
| `semantico.h`, `semantico.c` | Analisis en 2 pasadas: structs/firmas/globales en pasada 1; tipos, promocion `int -> float`, lvalues, ciclos, retornos y tamanos de marco en pasada 2. |
| `generador.h`, `generador.c` | Emite ensamblador DUOX nativo (pila `TOS`/`NOS`, `LOAD_OFF`/`STORE_OFF`, FPU/mate y, si se usa heap, `#include <memoria>` al final). |
| `pruebas/` | 6 programas de prueba en DUOXC (Euclides, Factorial recursivo, FPU IEEE 754, TDA `struct` con punteros, Arreglos + Matrices y `malloc`/`free`). |

---

## 2.1 Memoria dinamica: `malloc` / `free`

La tercera entrega reemplaza `new T` por funciones predefinidas normales de C:

```c
int* v = malloc(4 * sizeof(int));
v[0] = 42;
free(v);

Nodo* n = malloc(sizeof(Nodo));
n->valor = 7;
n->sig = null;
free(n);
```

* `malloc(bytes)` recibe **bytes**, devuelve `void*` y retorna `null` si no hay
  memoria.
* `free(p)` libera el bloque; `free(null)` no hace nada.
* `new` y `free` ya no son palabras reservadas.
* El compilador enlaza `03_ensamblador/bibliotecas/memoria.lib`, que implementa
  lista libre, primer ajuste, división y coalescencia.
* El visor tiene una pestaña **Montículo (heap)** y `ejecutar.py --heap` imprime
  el mapa en consola.

Detalle completo: [`docs/memoria/`](../../docs/memoria/README.md).

---

## 3. Compilacion y Uso

Requiere **GCC** (C99), **FLEX** (2.6+), **Bison** (3.0+) y **GNU Make** en Linux / macOS / WSL / MinGW:

```bash
cd 02_compilador/04_yacc_generador
make
./duoxc_compiler pruebas/prueba1_euclides.dx pruebas/salida_euclides.asm
```

Para inspeccionar la tabla de simbolos durante la compilacion:

```bash
./duoxc_compiler pruebas/prueba4_estructuras_tda.dx pruebas/salida_tda.asm --tabla
```

Y para ensamblar y ejecutar el `.asm` generado sobre la maquina virtual DUOS:

```bash
python3 ../../04_cargador/ejecutar.py pruebas/salida_euclides.asm --consola
```
