# Pruebas de la gramática E-BNF de DUOXC

Estas pruebas acompañan a [`docs/gramatica_duoxc.md`](../gramatica_duoxc.md)
(Taller #02, inciso a). Verifican la gramática sin depender de Bison, Yacc ni
de una biblioteca externa: leen la E-BNF, la convierten a BNF y reconocen los
programas con un analizador **Earley**.

## Qué comprueban

1. **Completitud:** todas las producciones tienen un único lado izquierdo, todos
   los no terminales referenciados están definidos y no quedan no terminales sin
   referencia (salvo `program`, que es el símbolo inicial).
2. **Aceptación:** los programas de `casos/validos/` deben ser aceptados.
3. **Rechazo:** los programas de `casos/invalidos/` deben ser rechazados.
4. **Regresión:** se incluye `AnalizadorLexico/test_programa.dx` (760 tokens)
   como caso válido.

El léxico de prueba clasifica como `ID_TIPO` los nombres declarados con
`struct` (`Punto2D`, `Nodo`, etc.). Es el refinamiento descrito en la sección 5
de la gramática: evita confundir `T * x;` (declaración de puntero) con una
multiplicación.

## Ejecución

Desde la raíz del repositorio:

```bash
python3 docs/pruebas_gramatica/validar_gramatica.py
```

Salida esperada:

```text
Gramática: docs/gramatica_duoxc.md
  OK     completitud: 69 producciones, 173 no terminales, 353 reglas BNF
  OK     .../control_anotaciones_constructor.dx: aceptado (148 tokens)
  ...
Resultado: 13/13 casos correctos
```

También se puede validar un archivo concreto (se espera que sea aceptado):

```bash
python3 docs/pruebas_gramatica/validar_gramatica.py ruta/programa.dx
```

## Organización

```text
docs/pruebas_gramatica/
├── README.md
├── validar_gramatica.py          # lector E-BNF + léxico + Earley
└── casos/
    ├── validos/
    │   ├── expresiones.dx                 # precedencia, unarios y asignaciones
    │   ├── estructuras_punteros.dx        # TDA, punteros, arreglos, matrices
    │   ├── control_anotaciones_constructor.dx  # anotaciones, defaults, asm
    │   └── minimo.dx                      # sentencia en el nivel superior
    └── invalidos/
        ├── falta_fi.dx
        ├── falta_done.dx
        ├── declaracion_sin_punto_y_coma.dx
        ├── parentesis_sin_cerrar.dx
        ├── for_invalido.dx
        ├── func_sin_tipo_retorno.dx
        ├── operador_reservado.dx          # =>
        └── caracter_invalido.dx           # #
```

Para agregar un caso, basta con crear un `.dx` en `validos/` o en `invalidos/`;
el script lo descubre automáticamente.

## Alcance

Son pruebas **sintácticas**: verifican que la cadena de tokens tenga una
derivación en la gramática. No comprueban tipos, ámbitos, *lvalues*, número de
argumentos ni otras reglas semánticas, que corresponden a los incisos d y e del
Taller #02. El reconocedor tampoco sustituye al analizador léxico FLEX del
Taller #01: su léxico es el mínimo necesario para alimentar la gramática.
`AnalizadorLexico/comparar_con_gramatica.py` comprueba que el léxico FLEX,
ajustado en el inciso b, produce los mismos terminales en todos estos casos.
