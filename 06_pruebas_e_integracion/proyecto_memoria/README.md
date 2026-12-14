# Escenarios de prueba del proyecto final (memoria dinámica)

Programas en ensamblador DUOX que usan `memoria.lib` con la misma secuencia
de llamada que emite el compilador (`dx_MM_SIZE`, `dx_MM_STACK = dx_SPS`,
`CALL dx_mm_malloc` / `dx_MM_ARG`, `CALL dx_mm_free`). Cada uno trae en la
cabecera el programa DUOXC equivalente.

| Archivo | Escenario |
| --- | --- |
| `escenario1_arreglo_dinamico.asm` | E1 · arreglo de 5 enteros: reservar, llenar, sumar, `free`, `free(null)` |
| `escenario2_lista_enlazada.asm` | E2 · lista enlazada: insertar, borrar un nodo del medio, reutilizar el hueco, liberar todo |
| `escenario3_fragmentacion.asm` | E3 · fragmentación externa, división y coalescencia |
| `escenario4_errores_limites.asm` | E4 · doble `free`, punteros inválidos, tamaño negativo, falta de memoria, frontera pila–montículo |
| `rutinas.inc` | Impresión de enteros/hexadecimal y `peek`/`poke` (incluido por los escenarios) |
| `correr_escenarios.py` | Ejecuta E1–E4, toma fotos del montículo en cada `foto_N`, compara con la salida esperada y hace el experimento 5 (costo de `malloc`/`free`) |
| `resultados/` | Salidas y fotos del montículo de cada escenario, y la tabla de rendimiento |

```bash
# todos los escenarios + experimento de rendimiento (desde la raíz del repo)
python3 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py

# uno solo, con el mapa del montículo al final o en el visor
python3 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario3_fragmentacion.asm --heap
python3 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario3_fragmentacion.asm --visor
```

El análisis completo está en
[`docs/proyecto_final/06_experimentacion_resultados.md`](../../docs/proyecto_final/06_experimentacion_resultados.md).
