# Gestión manual de memoria dinámica — `malloc` / `free`

Esta carpeta documenta la tercera entrega: el montículo (heap) de DUOS y el
asignador manual que usa el compilador YACC.

| Documento | Contenido |
| --- | --- |
| [`01_diseno.md`](01_diseno.md) | Mapa de memoria, UML, diagramas de flujo y de estados. |
| [`02_implementacion.md`](02_implementacion.md) | Formato de bloques, algoritmos, pseudocódigo, trazas y pruebas. |
| [`diagramas.puml`](diagramas.puml) | Fuente PlantUML de los diagramas principales. |

Los entregables del proyecto final (marco teórico, justificación, UML,
código, manuales y experimentación, literales a–f) están en
[`docs/proyecto_final/`](../proyecto_final/README.md), y sus PDF en
`entregables/proyecto_final/`.

## Resumen

- El lenguaje usa **`malloc(bytes)`** y **`free(puntero)`** como funciones
  predefinidas, al estilo de C.
- `new` y `free` **dejaron de ser palabras reservadas** en el compilador YACC.
- El asignador es una **lista libre con primer ajuste**, cabecera y pie de
  bloque, división y **coalescencia inmediata**.
- El montículo crece hacia abajo desde `0xF000`; la pila de marcos crece hacia
  arriba desde `__FIN_IMAGEN`.
- El visor Tkinter tiene una pestaña **Montículo (heap)** que muestra los
  bloques, la lista libre, el uso y la fragmentación.

## Uso rápido

```c
int* v = malloc(4 * sizeof(int));
v[0] = 42;
free(v);
```

```bash
cd 02_compilador/04_yacc_generador
make
./duoxc_compiler pruebas/prueba6_memoria_dinamica.dx /tmp/memoria.asm
cd ../..
python3 04_cargador/ejecutar.py /tmp/memoria.asm --visor
```

Para ver el montículo sin abrir la ventana:

```bash
python3 04_cargador/ejecutar.py /tmp/memoria.asm --heap
```

También hay una demostración directa en ensamblador:

```bash
python3 04_cargador/ejecutar.py 03_ensamblador/asm/memoria/demo_monticulo.asm --visor
```
