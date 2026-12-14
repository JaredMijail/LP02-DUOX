# Proyecto final LP02 · Grupo F

**Título:** Gestión manual de memoria dinámica (`malloc`/`free`) para el
lenguaje DUOXC en la máquina DUOS

Universidad Nacional de Colombia · Lenguajes de Programación (LP02) ·
2026-II · Prof. Jorge Eduardo Ortiz Triviño

## Entregables

Corresponden a los literales a–f de los lineamientos (tareas automatizadas y
proyecto). Cada uno existe en Markdown (para leer en GitHub) y en PDF (en
`entregables/proyecto_final/`).

| Literal | Entregable | Markdown | PDF |
| --- | --- | --- | --- |
| a | Marco teórico | [01_marco_teorico.md](01_marco_teorico.md) | `PF_01_marco_teorico.pdf` |
| b | Descripción y justificación del problema | [02_descripcion_justificacion.md](02_descripcion_justificacion.md) | `PF_02_descripcion_justificacion.pdf` |
| c | Diseño de la aplicación (UML) | [03_diseno_uml.md](03_diseno_uml.md) | `PF_03_diseno_uml.pdf` |
| d | Código fuente completo | [04_codigo_fuente.md](04_codigo_fuente.md) (índice) + el repositorio | `PF_04_codigo_fuente.pdf` |
| e | Manual de usuario y manual técnico | [05_manual_usuario_tecnico.md](05_manual_usuario_tecnico.md) | `PF_05_manual_usuario_tecnico.pdf` |
| f | Experimentación y análisis (≥ 3 escenarios) | [06_experimentacion_resultados.md](06_experimentacion_resultados.md) | `PF_06_experimentacion_resultados.pdf` |

Documentación técnica complementaria (algoritmos y trazas detalladas):
[`docs/memoria/`](../memoria/README.md).

Evidencia reproducible de las pruebas:
[`06_pruebas_e_integracion/proyecto_memoria/`](../../06_pruebas_e_integracion/proyecto_memoria/).

## Resumen (≤ 250 palabras, para el correo de entrega)

El proyecto agrega gestión manual de memoria dinámica al lenguaje DUOXC y a
su compilador construido con FLEX y Bison para la máquina de pila DUOS de
64 bits diseñada por el grupo. Los programas pueden reservar memoria con
`malloc(bytes)` y devolverla con `free(puntero)`, al estilo de C, para crear
arreglos de tamaño variable y estructuras enlazadas. El asignador se escribió
en ensamblador DUOX como biblioteca precompilada (`memoria.lib`) que el
compilador enlaza automáticamente. Usa una lista libre explícita doblemente
enlazada con política de primer ajuste, bloques con cabecera y pie,
división de bloques y coalescencia inmediata. El montículo crece hacia abajo
desde `0xF000` y la pila de marcos hacia arriba, separadas por una zona de
guarda que el asignador y el prólogo de cada función verifican. El análisis
semántico valida los argumentos y el tipo `void*`, y el generador emite las
llamadas al runtime y detiene el programa ante un doble `free` o un puntero
inválido. Se añadió al visor una pestaña que muestra los bloques, la lista
libre y la fragmentación paso a paso. La solución se validó con pruebas de
integración de punta a punta y con escenarios del asignador cuyas
direcciones, calculadas a mano, coinciden con las del emulador. Se
comprobaron la reutilización de memoria, la eliminación de la fragmentación
por coalescencia, la detección de errores y la frontera pila–montículo. El
costo medido de `malloc` es 96 + 27·n instrucciones (n = bloques libres) y el
de `free` es constante, como predice el diseño.

## Integrantes y roles (borrador: cada integrante debe confirmar el suyo)

| Integrante | Rol en el software |
| --- | --- |
| Jared Mijail Ramírez Escalante | Asignador `memoria.asm`/`memoria.lib`, integración de `malloc`/`free` en el compilador YACC, pestaña del montículo en el visor, documentación `docs/memoria/` |
| Sebastián Steeven Rodríguez Ortiz | Pruebas de integración de punta a punta (escenarios I1–I3), script del preprocesador, programas de prueba |
| David Felipe Lancheros Ramírez | Compilador YACC/Bison (analizador sintáctico) |
| Sara Isabel Ospina Valderrama | Documentación del proyecto (entregables a–f), escenarios del asignador E1–E4 y experimento de rendimiento; antes: librería `mate.inc` y semántica del Taller 2 |
| Gonzalo Rodríguez Bohórquez | Compilador de referencia en Python/PLY |
| Juan Manuel Cristancho Álvarez | Analizador léxico DUOXC en FLEX, reorganización modular del SPL, correcciones de `generador.c`/`semantico.c`, rediseño del visor y lanzador gráfico |
| Jorge Andrés Hernández García | *(por confirmar)* |

## Regenerar los PDF

```bash
python3 docs/proyecto_final/generar_pdf.py
```

Necesita Microsoft Edge o Google Chrome (para imprimir a PDF) y conexión a
internet la primera vez (carga `marked` y `mermaid` desde un CDN solo para
dibujar el documento; no forman parte de la solución).
