# Pruebas Transversales e Integración (`06_pruebas_e_integracion/`)

Esta carpeta centraliza la evidencia experimental del **Taller #02** y las pruebas de integración de la cadena completa del SPL.

## Contenido

* [`Pruebas y trazabilidad.md`](Pruebas%20y%20trazabilidad.md): Pruebas de escritorio y análisis detallado de los **5 programas de prueba** del compilador YACC/Bison (Euclides, factorial recursivo, FPU IEEE 754, TDA `struct` con punteros y arreglos/matrices).
* [`Analisis pruebas.pdf`](Analisis%20pruebas.pdf): Documento PDF consolidado de experimentación y resultados.
* [`resultados/`](resultados/): Salidas ensamblador DUOX (`.asm`) generadas para los 5 casos de [`02_compilador/04_yacc_generador/pruebas/`](../02_compilador/04_yacc_generador/pruebas/) y ejecutadas en el emulador.
* [`proyecto_memoria/`](proyecto_memoria/): Escenarios de prueba del **proyecto final** (memoria dinámica con `malloc`/`free`): arreglo dinámico, lista enlazada, fragmentación y coalescencia, errores y límites, y el experimento de costo de `malloc`/`free`. Análisis en [`docs/proyecto_final/06_experimentacion_resultados.md`](../docs/proyecto_final/06_experimentacion_resultados.md).
* [`fuentes/`](fuentes/): Programas DUOXC de integración usados por el proyecto final (`prueba1`, `prueba3`, `prueba5` y `prueba6`).
* [`tarea29/`](tarea29/): Pruebas de integración con la biblioteca precompilada `estructuras.lib` (`mezclas.asm`, `matrices.asm`, `busqueda.asm`, `error_rango.asm`).

## Ejecución rápida (desde la raíz del repositorio)

```bash
# Validar gramática E-BNF sobre los 5 programas de prueba del compilador YACC
python3 02_compilador/02_gramatica_ebnf/pruebas_gramatica/validar_gramatica.py \
  02_compilador/04_yacc_generador/pruebas/*.dx

# Correr prueba de integración de la Tarea 29
python3 06_pruebas_e_integracion/tarea29/correr.py 06_pruebas_e_integracion/tarea29/pruebas/mezclas.asm

# Escenarios del proyecto final (memoria dinámica) y experimento de rendimiento
python3 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py

# Correr toda la batería del repositorio
python3 probar_todo.py
```
