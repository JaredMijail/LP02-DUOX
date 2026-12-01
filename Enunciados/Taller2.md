a.      Realizar el Análisis y diseño de una gramática libre de contexto (lo más genérica y flexible que sea posible) que le permita al desarrollador escribir fácilmente programas válidos como lenguaje de propósito general. La gramática debe presentarse en notación E-BNF. Todos los no terminales deben estar definidos en la gramática (es decir, la gramática tiene que ser completa).

b.     De ser necesario, ajustar el analizador léxico ya construido en el Taller # 01. y, ajustado o no, deben incluirlo como parte de la solución a este Taller # 02.

c.      Para la gramática propuesta, presentarse todos los diagramas de sintaxis (tanto los del análisis léxico como los del análisis sintáctico) integrados al manual técnico del compilador. Estos diagramas deben realizarse en la herramienta https://www.bottlecaps.de/rr/ui y debe entregarse un archivo con extensión .ebnf que contenga la especificación E-BNF de la gramática de su compilador que pueda ser leído y procesado en dicha herramienta.

d.     Describir en lenguaje natural la interpretación semántica de cada una de las producciones propuestas, es decir, se debe especificar lo que internamente debe hacer el lenguaje cuando reconozca ese patrón (producción) y también, para cada producción, deben presentar los diseños detallados de la acción semántica en UML. El compilador debe soportar el uso de la aritmética de punto flotante.

e.      Implementar el compilador propuesto en el metalenguaje de programación YACC (o su equivalente en C++,  Java o Python). Es de resaltar que no es suficiente con verificar que el programa fuente esté correctamente escrito, sino que, principalmente, también debe implementar sus acciones semánticas a través de las cuales el lenguaje realiza lo que el programador escribe en su programa fuente.

f.       Como conjunto de pruebas, escriba (al menos) cinco (5) programas (suficientemente representativos y complejos) en el compilador implementado y muestre (mediante pruebas de escritorio) que ellos son aceptados por la gramática propuesta (uno de estos ejemplos debe ser el algoritmo de Euclides) y, luego, impleméntelos y córralos en el lenguaje construido. Analice los resultados que arroja su compilador.

g.      Los demás entregables son, como mínimo, los requeridos para una tarea automatizada.