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
