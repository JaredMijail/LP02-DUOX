# Material histórico

Archivos de etapas anteriores del proyecto. **No forman parte del build ni de
las pruebas**; se conservan como registro de cómo evolucionó el trabajo. Se
sacaron de las carpetas de código para que haya un solo módulo por tarea: un
preprocesador, un ensamblador y un cargador.

| Carpeta | Contenido | Reemplazado por |
| --- | --- | --- |
| `ensamblador_ply/` | `LexerAssembler.py` y `LinkerLoader.py`: primer prototipo con PLY del ensamblador y del enlazador-cargador. Venían con un único ejemplo (5 factorial) y ningún otro archivo del proyecto los usaba. Eran un **segundo ensamblador** en paralelo al de `ensamblador.py`. | `src/lp02_duox/ensamblador.py` (con su léxico PLY en `lexico_asm.py`), `biblioteca.py` y `cargador.py` |
| `preprocesador_ply/` | `preprocesador.py` y `programa.txt`: bosquejo del preprocesador con PLY. | `preprocesador/` (FLEX + C) |
| `tarea9_algoritmos/` | `Euclides.txt`, `Factorial.txt` y `Fibonacci.txt`: los tres algoritmos clásicos en la sintaxis anterior de la máquina (terminan en `HLT`, que el ensamblador actual no reconoce). | `src/lp02_duox/asm/clasicos/` |
