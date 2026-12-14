# Sistema de Procesamiento del Lenguaje (SPL) — Máquina DUOX / DUOS
## Talleres #01, #02 y #03 — Grupo F (Universidad Nacional de Colombia, 2026-II)

**Integrantes:**
* Sara Isabel Ospina Valderrama
* Sebastian Steeven Rodríguez Ortiz
* Juan Manuel Cristancho Álvarez
* Jared Mijail Ramírez Escalante
* Gonzalo Rodríguez Bohórquez
* David Felipe Lancheros Ramírez
* Jorge Andrés Hernández García

---

## 1. Cadena del SPL (Pipeline Completo)

El proyecto está organizado en módulos numerados que reflejan el flujo exacto del Sistema de Procesamiento del Lenguaje (SPL) desde el código fuente de alto nivel `.dx` o ensamblador `.asm` hasta su ejecución en la CPU virtual de 64 bits:

```
[.dx / .asm] ─▶ 01_preprocesador ─▶ 02_compilador (subfases 01..04) ─▶ 03_ensamblador ─▶ 04_cargador ─▶ 05_emulador_duos
```

---

## 2. Mapa Rápido del Repositorio

```text
LP02-DUOX/
├── 01_preprocesador/                        # MÓDULO 1: Preprocesador (FLEX + C)
│   ├── src/                                 #   pp.l, pp.h, macros.c, main.c
│   ├── pruebas/                             #   ejecutar.py y casos de prueba
│   ├── Makefile                             #   make / make test
│   └── README.md
│
├── 02_compilador/                           # MÓDULO 2: Compilador DUOXC (por subfases)
│   ├── 01_analizador_lexico/                #   [Subfase 1] FLEX + tabla de símbolos (duoxc.l)
│   ├── 02_gramatica_ebnf/                   #   [Subfase 2] Gramatica.ebnf, gramatica_duoxc.md y validador Earley
│   ├── 03_analisis_semantico/               #   [Subfase 3] Reglas semánticas, generar_semantica.py y UML
│   ├── 04_yacc_generador/                   #   [Subfase 4] Compilador principal YACC/Bison + AST + Semántico + CodeGen DUOX + malloc/free
│   └── 05_referencia_ply/                   #   [Referencia] Implementación paralela en Python/PLY + ejemplos
│
├── 03_ensamblador/                          # MÓDULO 3: Ensamblador, Enlazador y Bibliotecas DUOS
│   ├── ensamblador.py                       #   Ensamblador de 2 pasadas + enlace/reubicación de .lib
│   ├── lexico_asm.py                        #   Léxico PLY del ensamblador
│   ├── biblioteca.py                        #   Formato binario/texto DUOS-LIB (.lib)
│   ├── ply/                                 #   Librería PLY 3.11 embebida
│   ├── bibliotecas/                         #   macros.lib, fpu.lib, mate.lib, memoria.lib, estructuras.lib + fuentes/
│   ├── asm/                                 #   Programas de ejemplo (.asm): heron, brun, clasicos/, etc.
│   └── bin/                                 #   Salidas compiladas (.hex, .lst, .sym)
│
├── 04_cargador/                             # MÓDULO 4: Cargador de Memoria y Lanzador
│   ├── cargador.py                          #   Monta binarios en RAM desde 0x1000 y prepara núcleos
│   └── ejecutar.py                          #   Punto de entrada único: ensambla, carga y ejecuta
│
├── 05_emulador_duos/                        # Hardware Virtual DUOS (CPU 64 bits, FPU, Visor Tkinter)
│   ├── main.py                              #   Arranque directo con visor Tkinter o consola
│   ├── config.py                            #   Constantes de memoria (64 KB), SP y vectores INT
│   ├── instrucciones.py                     #   48 instrucciones nativas del ISA DUOS
│   ├── emuladorDuos.py                      #   Ciclo Fetch-Decode-Execute (hereda de Cargador)
│   ├── interfaz.py                          #   Consola paso a paso en texto
│   ├── visor.py                             #   Visor gráfico Tkinter (F10 paso, F5 ejecutar)
│   └── pruebas/                             #   Pruebas de ISA, bibliotecas, FPU IEEE 754 y referencia Python
│
├── 06_pruebas_e_integracion/                # Pruebas Transversales y Trazabilidad del Taller #02
│   ├── README.md                            #   Guía rápida de ejecución de pruebas
│   ├── Pruebas y trazabilidad.md            #   Pruebas de escritorio y resultados en DUOS (5 casos)
│   ├── Analisis pruebas.pdf                 #   Informe PDF de experimentación y resultados
│   ├── resultados/                          #   Ensambladores .asm generados para los 5 casos
│   ├── fuentes/                             #   Fuentes DUOXC usados por integración
│   ├── proyecto_memoria/                    #   Escenarios E1-E4 y experimento de rendimiento
│   └── tarea29/                             #   Integración con librería estructuras.inc (listas/matrices)
│
├── docs/                                    # Arquitectura hardware, bibliotecas, memoria y enunciados
│   ├── ISA_CPU.md                           #   Especificación formal de las 48 instrucciones DUOS
│   ├── memoria/                             #   Diseño e implementación de malloc/free y del montículo
│   ├── bibliotecas.md                       #   Formato DUOS-LIB y protocolo de reubicación
│   ├── mapeo_ensamblador.md                 #   Mapeo de mate.inc a instrucciones nativas y FPU
│   ├── informes/                            #   Informe técnico FPU IEEE 754 (.docx)
│   └── enunciados/                          #   Taller 1.md y Taller2.md
│
├── entregables/                             # PDF del Taller #02 y del proyecto final
│   ├── 01_marco_teorico.pdf
│   ├── 02_descripcion_justificacion.pdf
│   ├── 03_diseno_uml.pdf
│   ├── 04_codigo_fuente.pdf
│   ├── 05_manual_usuario_tecnico.pdf
│   ├── 06_experimentacion_resultados.pdf
│   ├── README.md                            #   Explica ambos conjuntos de entregables
│   └── proyecto_final/                      #   PF_01..PF_06 del proyecto de memoria
│
├── historico/                               # Material histórico v0 (fuera del build)
├── probar_todo.py                           # Ejecutor unificado de pruebas desde la raíz
├── CAMBIOS.md                               # Notas de versión 1.1 del SPL
├── pyproject.toml                           # Configuración Python / uv
└── uv.lock
```

---

## 3. Guía Rápida de Uso y Pruebas

### 3.1 Entorno Python
```bash
uv sync
source .venv/bin/activate
```

### 3.2 Pruebas por módulo (desde la raíz)

* **Módulo 1 — Preprocesador (`01_preprocesador/`):**
  ```bash
  cd 01_preprocesador && make test
  ```
* **Módulo 2 — Compilador DUOXC (`02_compilador/`):**
  * Subfase 1 (Léxico FLEX + tabla de símbolos): `cd 02_compilador/01_analizador_lexico && make test && make gramatica`
  * Subfase 2 (Gramática E-BNF + Earley): `python3 02_compilador/02_gramatica_ebnf/pruebas_gramatica/validar_gramatica.py`
  * Subfase 3 (Semántica y UML): `python3 02_compilador/03_analisis_semantico/generar_semantica.py`
  * Subfase 4 (Compilador YACC/Bison principal): `cd 02_compilador/04_yacc_generador && make test`
  * Referencia PLY: `python3 02_compilador/05_referencia_ply/pruebas/ejecutar_pruebas.py`
* **Módulos 3, 4 y 5 — Ensamblador, Cargador y Emulador DUOS:**
  ```bash
  python3 04_cargador/ejecutar.py 03_ensamblador/asm/clasicos/euclides.asm --visor
  python3 04_cargador/ejecutar.py 03_ensamblador/asm/heron.asm
  python3 04_cargador/ejecutar.py 03_ensamblador/asm/heron.asm --heap
  python3 05_emulador_duos/pruebas/prueba_isa.py
  python3 05_emulador_duos/pruebas/pruebas_fpu.py 300
  ```
* **Batería completa del proyecto:**
  ```bash
  python3 probar_todo.py
  python3 probar_todo.py --largo
  ```

---

## 4. Documentación Clave y Entregables

* **Entregables PDF del Taller #02:** [`entregables/`](entregables/) (`01_marco_teorico.pdf` a `06_experimentacion_resultados.pdf`).
* **Gramática E-BNF (Bottlecaps RR):** [`02_compilador/02_gramatica_ebnf/Gramatica.ebnf`](02_compilador/02_gramatica_ebnf/Gramatica.ebnf).
* **Especificación semántica y UML (69 producciones):** [`02_compilador/03_analisis_semantico/semantica_duoxc.md`](02_compilador/03_analisis_semantico/semantica_duoxc.md).
* **Experimentación y pruebas de escritorio (5 casos):** [`06_pruebas_e_integracion/Pruebas y trazabilidad.md`](06_pruebas_e_integracion/Pruebas%20y%20trazabilidad.md).
* **Gestión de memoria dinámica (Taller #03):** [`docs/memoria/`](docs/memoria/README.md) (diseño UML, `malloc/free`, montículo y visor).
* **Detalles de cambios v1.1:** [`CAMBIOS.md`](CAMBIOS.md).
