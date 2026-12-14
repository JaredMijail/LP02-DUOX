Emulador DUOS. Grupo F

Integrantes: Sara Isabel Ospina Valderrama, Sebastian Steeven Rodríguez Ortiz,
Juan Manuel Cristancho Alvarez, Jared Mijail Ramirez Escalante,
Gonzalo Rodriguez Bohorquez, David Felipe Lancheros Ramirez,
Jorge Andrés Hernández Garcia.

Para iniciar el lanzador gráfico:

python3 main.py                       # elegir .dx, .asm o .hex
python3 main.py asm/heron.asm         # abrir directamente un .asm/.hex

---------------------------------------------------------------------------

# Máquina DUOS: ensamblador, cargador, emulador y visor

La máquina implementa el ISA completo de [`docs/ISA_CPU.md`](../../docs/ISA_CPU.md)
(48 instrucciones, dos núcleos, E/S y NIC). El FPU, la librería `mate` y los
programas de ejemplo están escritos en el ensamblador de la máquina y usan solo
ese repertorio.

## Un solo camino

```
programa.asm ─▶ preprocesador (pp -m) ─▶ ensamblador.py ─▶ cargador.py ─▶ emuladorDuos.py
                 #include <fpu>  ──▶  .BIBLIOTECA "fpu.lib"     │
                                                               └▶ bin/programa.hex .lst .sym
```

Hay **un** ensamblador (`ensamblador.py`), **un** cargador (`cargador.py`) y **un**
punto de entrada (`ejecutar.py`; `main.py` y `tarea29/correr.py` lo usan). Los
prototipos anteriores quedaron en [`historico/`](../../historico/README.md).

## Archivos

| Archivo | Qué es |
|---|---|
| `config.py` | Constantes de la máquina (RAM, pilas, vectores, mapa de memoria). |
| `instrucciones.py` | Enum `Op` y semántica de cada instrucción. |
| `emuladorDuos.py` | Núcleos, memoria, E/S, NIC, interrupciones y ciclo fetch-decode-execute. Hereda `cargar_programa` de `Cargador`. |
| `lexico_asm.py` | Léxico del ensamblador con `lex.py` (PLY): una regla `t_*` por categoría léxica. |
| `ensamblador.py` | El ensamblador: preprocesa, tokeniza, expande macros, carga bibliotecas, dos pasos, ubica y reubica las bibliotecas; escribe `.hex`, `.lst` y `.sym`. |
| `biblioteca.py` | Lector y escritor del formato DUOS-LIB de las bibliotecas precompiladas ([`docs/bibliotecas.md`](../../docs/bibliotecas.md)). |
| `cargador.py` | Monta el código enlazado en RAM desde 0x1000 y deja el PC listo. |
| `ejecutar.py` | Ensambla (o lee un `.hex`), carga y ejecuta. `--visor`, `--consola`, `--traza`, `--verificar64`, `-I dir`. |
| `visor.py` | Visor Tkinter del estado de la máquina, con pestaña **Montículo (heap)**. |
| `lanzador.py` | Selector gráfico: ejecuta preprocesador, compilador, ensamblador y cargador como procesos independientes, luego abre el visor. |
| `monticulo.py` | Lector independiente del heap: bloques, lista libre, uso y fragmentación. |
| `main.py` | Arranque: lanzador gráfico (o consola si no hay Tkinter). |
| `interfaz.py` | Menú de texto original (paso a paso, ejecutar todo, interrupción, salida). |
| `bibliotecas/*.lib` | Bibliotecas **precompiladas**: `macros`, `fpu`, `mate`, `estructuras`. |
| `bibliotecas/fuentes/` | Sus fuentes: `macros.inc` (macros memoria a memoria, comparaciones, CALL por vector), `fpu.asm` (**el FPU**: FADD, FSUB, FMUL, FDIV, FCMP, FI2F, FF2I, FPRINT, FHEX), `mate.inc` (40 instrucciones matemáticas). La de estructuras está en `tarea29/lib/`. |
| `asm/prueba_mate.asm` | Prueba de las 40 instrucciones de `mate`. |
| `asm/heron.asm` | Parte 2: raíz cuadrada por el método de Herón (Peña, p. 26). |
| `asm/brun.asm` | Parte 3: estimación de la constante de Brun. |
| `asm/demo_fpu.asm` | Demostración del formato y de los casos especiales. |
| `asm/clasicos/` | Euclides, factorial y Fibonacci (Tarea 9) con instrucciones nativas. |
| `bin/` | Programas ya ensamblados: `.hex` (sirve con `main.py`), `.lst` y `.sym`. |
| `pruebas/prueba_isa.py` | Una prueba por instrucción y coherencia ISA ↔ emulador ↔ ensamblador ↔ doc. |
| `pruebas/prueba_bibliotecas.py` | Formato `.lib`, equivalencia biblioteca = texto, reubicación, errores con línea original, visor. |
| `pruebas/prueba_memoria.py` | `malloc/free`: reserva, reutilización, división, coalescencia, errores y lector del heap. |
| `pruebas/pruebas_fpu.py` | Pruebas diferenciales del FPU contra la aritmética IEEE real. |
| `pruebas/referencia.py` | Herón y Brun en Python; compara bit a bit con la salida de DUOS. |
| `pruebas/mapeo_mate.py` | Mide las expansiones de `mate` (tablas de `docs/mapeo_ensamblador.md`). |

## Cómo correrlo (Python 3.10+, flex y gcc para el preprocesador; Tkinter para el visor)

```bash
python3 pruebas/prueba_isa.py               # ISA completo (< 1 s)
python3 pruebas/prueba_memoria.py           # malloc/free y montículo
python3 pruebas/prueba_bibliotecas.py       # bibliotecas y cadena unificada
python3 ejecutar.py asm/demo_fpu.asm        # formato y casos especiales (< 1 s)
python3 ejecutar.py asm/heron.asm           # método de Herón (< 1 s)
python3 ejecutar.py asm/brun.asm            # constante de Brun hasta 10^5 (~35 s)

python3 pruebas/pruebas_fpu.py 2000         # pruebas del FPU (~20 s)
python3 pruebas/referencia.py               # Herón y Brun contra Python

# Ver la máquina por dentro (registros, banderas, pila, variables y montículo):
python3 ejecutar.py asm/clasicos/euclides.asm --visor
python3 ejecutar.py programa_con_heap.asm --heap   # mapa del montículo en consola
# Con la interfaz de texto original (imprime la traza de cada ciclo):
python3 ejecutar.py asm/heron.asm --consola  # opción 2 (ejecutar todo) y luego 4 (salida)

# Si se cambia una fuente de bibliotecas/fuentes/ (o tarea29/lib/estructuras.inc):
python3 ensamblador.py --bibliotecas
```

## Cómo se usa el FPU desde ensamblador

```asm
#include <macros>
#include <fpu>                   ; biblioteca precompilada: su código va después del programa
    FPU_INSTALL              ; instala los vectores de interrupción del FPU
    FDIVV r, uno, tres       ; r <- 1.0 / 3.0   (MOV FA,..; MOV FB,..; CALL V_FDIV; MOV r,FR)
    FPRINTV r                ; 0.333333333333333
    HALT
uno:  .DOUBLE 1.0
tres: .DOUBLE 3.0
.VAR r
```

Antes el programa terminaba con `.INCLUDE "fpu.asm"` y el FPU se volvía a
ensamblar en cada programa; ahora `fpu.lib` ya está ensamblada y el ensamblador
la coloca en el mismo lugar (después del programa). El binario resultante es
idéntico byte a byte (lo comprueba `pruebas/prueba_bibliotecas.py`).

Cada servicio del FPU es una rutina a la que se entra con una interrupción de
software (`PUSH n` + `INT`) y de la que se sale con `IRET`, porque la librería se
despacha con la tabla de vectores. Vectores: 16 FADD, 17 FSUB, 18 FMUL, 19 FDIV,
20 FCMP, 21 FI2F, 22 FF2I, 23 FPRINT, 24 FHEX, 25 PRINTU, 26–29 de uso interno;
2–15, 30 y 31 quedan libres para el programa.

## Observaciones sobre la máquina

* Formatos: tipo 0 = 1 byte, tipo 1 = 9 (opcode + operando de 64 bits), tipo 2 = 17
  (`MEM_COPY`). Los saltos usan direcciones absolutas.
* `SUB` calcula `NOS - TOS`, pero `DIV` y `MOD` calculan `TOS // NOS` y `TOS % NOS`.
* `PSW` tiene `C Z N V I LOCK CORE_ID`. `Z`/`N` se actualizan en toda operación
  aritmética o lógica; `C`/`V` solo en `ADD`/`SUB`; las usan `JZ/JNZ/JGT/JLT`.
* Los dos núcleos se turnan un ciclo por vez y `HALT` detiene solo el núcleo actual.
  No hay caché modelada (`CACHE_FLUSH` no hace nada) y el NIC es loopback.
* La aritmética de registros no se recorta a 64 bits (las banderas sí se calculan
  módulo 2^64); el FPU nunca se apoya en eso.
* Los programas grandes cubren la dirección 0x2000 (buffer de la llamada `INT 1`),
  así que aquí se imprime con `OUT` directamente.
