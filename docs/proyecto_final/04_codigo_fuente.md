# Código fuente

## 1. Dónde está el código completo

El código fuente completo es el repositorio del grupo (rama `main`):
**https://github.com/JaredMijail/LP02-DUOX**. Para la entrega se comprime la
carpeta del repositorio. Este documento sirve de índice: dice qué archivo
hace qué, cuáles cambiaron en el proyecto final y muestra los fragmentos
centrales.

**Herramientas y librerías.** Solo se usa la instalación estándar de
Python 3 y de C99, más las herramientas de LEX/YACC permitidas:

| Herramienta | Versión | Uso |
| --- | --- | --- |
| Python | 3.10 o superior (probado con 3.10 y 3.14) | preprocesador `pp.py`, ensamblador, cargador, emulador, visor (Tkinter, que viene con Python), pruebas |
| gcc (C99) | la de la distribución (Linux / WSL / MSYS2) | compilador DUOXC |
| flex | 2.6.x | `duoxc.l` |
| bison | 3.x | `duoxc.y` |
| PLY (copia incluida en el repo) | 2022.10.27 | léxico del ensamblador (`03_ensamblador/ply/`) |

No se usa ninguna librería externa que resuelva la gestión de memoria: el
asignador está escrito desde cero en ensamblador DUOX.

## 2. Archivos del proyecto final (versión 1.2)

| Archivo | Líneas | Papel en la gestión de memoria |
| --- | ---: | --- |
| `03_ensamblador/bibliotecas/fuentes/memoria.asm` | 654 | **Asignador**: `dx_mm_malloc`, `dx_mm_free`, lista libre, división, coalescencia |
| `03_ensamblador/bibliotecas/memoria.lib` | — | `memoria.asm` precompilada (la enlaza el compilador) |
| `02_compilador/04_yacc_generador/duoxc.l` | 289 | `new`/`free` dejan de ser palabras reservadas |
| `02_compilador/04_yacc_generador/duoxc.y` | 1117 | `malloc(...)` y `free(...)` son llamadas comunes |
| `02_compilador/04_yacc_generador/semantico.c` | 735 | Valida `malloc`/`free`, tipo `void*`, marca `usa_heap` |
| `02_compilador/04_yacc_generador/generador.c` | 1529 | Emite las llamadas, el control pila–montículo y `#include <memoria>` |
| `05_emulador_duos/monticulo.py` | 175 | Reconstruye los bloques a partir de la RAM |
| `05_emulador_duos/visor.py` | 950 | Pestaña **Montículo (heap)** |
| `05_emulador_duos/lanzador.py` | 334 | Lanzador gráfico: elige `.dx`/`.asm`/`.hex`, compila, ensambla y abre el visor |
| `04_cargador/ejecutar.py` | 171 | Opción `--heap` (mapa del montículo en consola) |
| `05_emulador_duos/pruebas/prueba_memoria.py` | 204 | Pruebas unitarias del asignador |
| `02_compilador/04_yacc_generador/pruebas/prueba6_memoria_dinamica.dx` | 35 | Programa DUOXC de prueba |
| `06_pruebas_e_integracion/proyecto_memoria/` | 1247 | Escenarios de prueba y experimento de rendimiento (documento 06) |

## 3. Resto del sistema (versiones anteriores, se reutilizan)

| Módulo | Archivos principales | Líneas |
| --- | --- | ---: |
| Preprocesador | `01_preprocesador/pp.py` (Python), `src/pp.l` (FLEX), `preprocesadorScript.py` | 587 + 32 |
| Compilador DUOXC | `duoxc.l`, `duoxc.y`, `ast.c/h`, `tabla_simbolos.c`, `semantico.c/h`, `generador.c/h`, `main.c`, `Makefile` | ~4 500 |
| Ensamblador / enlazador | `03_ensamblador/ensamblador.py`, `lexico_asm.py`, `biblioteca.py` | 1 480 |
| Cargador | `04_cargador/cargador.py`, `ejecutar.py` | 209 |
| Emulador DUOS | `05_emulador_duos/emuladorDuos.py`, `instrucciones.py`, `config.py`, `interfaz.py`, `main.py` | 777 |
| Bibliotecas | `03_ensamblador/bibliotecas/fuentes/` (`macros.inc`, `fpu.asm`, `mate.inc`, `memoria.asm`) | — |
| Pruebas | `probar_todo.py` y las carpetas `pruebas/` de cada módulo | — |

## 4. Fragmentos centrales

### 4.1 Primer ajuste (`memoria.asm`)

Recorre la lista libre desde `dx_MM_LIBRE`. `DXMM_LOAD d, a` es una macro
interna que lee `MEM[a]` con `LOAD_OFF`. `dx_MM_T1` es el tamaño pedido en
palabras.

```asm
    LOAD dx_MM_LIBRE
    STORE dx_MM_CUR
mm_bucle:
    LOAD dx_MM_CUR
    PUSH 0
    SUB
    JZ mm_extender              ; lista agotada: crecer hacia abajo
    DXMM_LOAD dx_MM_HDR, dx_MM_CUR
    LOAD dx_MM_HDR
    PUSH 1
    SHR
    STORE dx_MM_SZ              ; tamaño = cabecera >> 1
    LOAD dx_MM_SZ
    LOAD dx_MM_T1
    SUB
    JLT mm_siguiente            ; no cabe
    JMP mm_tomar                ; primer bloque suficiente
mm_siguiente:
    LOAD dx_MM_CUR
    PUSH 8
    ADD
    STORE dx_MM_T0
    DXMM_LOAD dx_MM_CUR, dx_MM_T0   ; cur = cur->next
    JMP mm_bucle
```

### 4.2 Validación en `free` (`memoria.asm`)

```asm
    LOAD dx_MM_ARG
    PUSH 7
    AND
    JNZ mm_free_invalido        ; no alineado a 8
    LOAD dx_MM_ARG
    PUSH 8
    SUB
    STORE dx_MM_B               ; B = p - 8
    LOAD dx_MM_B
    LOAD dx_MM_BASE
    SUB
    JLT mm_free_invalido        ; por debajo del montículo
    DXMM_LOAD dx_MM_HDR, dx_MM_B
    ...
    ...                         ; validar tamaño y pie
    LOAD dx_MM_USED
    PUSH 0
    SUB
    JZ mm_free_doble            ; solo después de validar el bloque
```

### 4.3 Análisis semántico (`semantico.c`)

```c
if (fname && strcmp(fname, "malloc") == 0) {
    G_SEM->usa_heap = true;
    if (nargs != 1)
        sem_error(n->linea, "malloc esperaba 1 argumento (bytes) y recibio %d.", nargs);
    else if (!es_tipo_entero(n->c1->tipo_eval))
        sem_error(n->linea, "malloc requiere un numero entero de bytes.");
    n->tipo_eval = crear_tipo_puntero(crear_tipo_primitivo(TIPO_VOID), 1);
    break;
}
if (fname && strcmp(fname, "free") == 0) {
    G_SEM->usa_heap = true;
    if (nargs != 1)
        sem_error(n->linea, "free esperaba 1 argumento (puntero) y recibio %d.", nargs);
    else if (n->c1->tipo_eval.nivel_puntero <= 0)
        sem_error(n->linea, "free requiere un puntero.");
    ...
}
```

### 4.4 Generación de código (`generador.c`)

```c
if (!fn && fname && strcmp(fname, "malloc") == 0) {
    int arg = gen_expr(n->c1);
    emit_load_frame(arg);
    emit("STORE dx_MM_SIZE");
    emit("LOAD dx_SPS");             /* frontera actual de la pila */
    emit("STORE dx_MM_STACK");
    emit("CALL dx_mm_malloc");
    emit("LOAD dx_MM_RES");
    emit_store_tos_frame(slot);
}
if (!fn && fname && strcmp(fname, "free") == 0) {
    ...
    emit("STORE dx_MM_ARG");
    emit("CALL dx_mm_free");
    emit("LOAD dx_MM_STATUS");      /* 2 o 3: mensaje y HALT */
    emit("PUSH 0");
    emit("SUB");
    emit("JZ %s", libre_ok);
    ...
}
```

En el prólogo de cada función, si el programa usa el montículo:

```c
emit("LOAD dx_SPS");
emit("PUSH 256");
emit("ADD");
emit("LOAD dx_MM_BASE");
emit("SUB");                         /* (SPS + 256) - base */
emit("JLT %s", ok);                  /* si no es negativo: la pila invade el heap */
```

### 4.5 Lector del montículo (`monticulo.py`)

```python
def resumen(bloques):
    usados = [b for b in bloques if b.usado]
    libres = [b for b in bloques if not b.usado]
    libre_pal = sum(b.payload_palabras for b in libres)
    mayor = max((b.payload_palabras for b in libres), default=0)
    fragmentacion = 100.0 * (1.0 - mayor / libre_pal) if libre_pal else 0.0
    ...
```

## 5. Cómo reconstruir los binarios

```bash
# Compilador DUOXC (Linux, WSL o MSYS2 con gcc, flex y bison)
cd 02_compilador/04_yacc_generador && make

# Bibliotecas precompiladas (incluida memoria.lib), desde la raíz
python3 03_ensamblador/ensamblador.py --bibliotecas
```
