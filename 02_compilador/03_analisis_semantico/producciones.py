"""Especificación semántica de las producciones de DUOXC (Taller #02, inciso d).

Cada entrada describe una producción de docs/gramatica_duoxc.md:

    nt              no terminal (lado izquierdo)
    atributos       atributos heredados (↓) y sintetizados (↑) que usa la acción
    interpretacion  qué hace el lenguaje cuando reconoce el patrón
    verificaciones  reglas semánticas que se comprueban (errores y avisos)
    traduccion      esquema del código DUOS que se genera (puede ser "")
    actividad       acción semántica detallada, en el mini-lenguaje de pasos
                    que generar_semantica.py convierte en un diagrama de
                    actividad UML (Mermaid):
                        "texto"                      acción
                        ("si", cond, [sí], [no])     decisión con dos ramas
                        ("cada", "x en L", [pasos])  ciclo
                        ("error", "mensaje")         reportar error y seguir
                        ("aviso", "mensaje")         reportar aviso y seguir
                        ("fin",)                     terminar la acción aquí

Las acciones usan las clases del modelo de la sección 2 del documento:
TablaSimbolos (ts), Simbolo, Tipo, Operando (lugar) y GeneradorCodigo (gen).
"""

SECCIONES = [
    ("Programa y unidades de nivel superior",
     ["program", "topLevelItem", "annotation"]),
    ("Tipos",
     ["typeSpec", "typeRef", "baseType", "scalarType", "definedType",
      "structName", "qualifiedName", "identifier"]),
    ("Tipos de datos abstractos y declaraciones",
     ["structDeclaration", "structBody", "fieldDeclaration", "declaration",
      "declaratorList", "declarator", "arrayDimensions", "initializer"]),
    ("Subprogramas",
     ["routineDefinition", "functionDefinition", "procedureDefinition",
      "parameterList", "parameter", "parameterDeclarator"]),
    ("Sentencias",
     ["statement", "statementList", "blockItem", "compoundStatement",
      "expressionStatement", "emptyStatement", "ifStatement",
      "whileStatement", "forStatement", "forHeader", "forInit",
      "declarationWithoutSemi", "printStatement"]),
    ("Ensamblador en línea",
     ["asmBlock", "asmInstruction", "asmOperandList", "asmOpcode"]),
    ("Expresiones",
     ["expression", "assignmentExpression", "assignmentOperator",
      "logicalOrExpression", "logicalAndExpression", "bitwiseOrExpression",
      "bitwiseXorExpression", "bitwiseAndExpression", "equalityExpression",
      "relationalExpression", "shiftExpression", "additiveExpression",
      "multiplicativeExpression", "unaryExpression", "powerExpression",
      "postfixExpression", "postfixOperator", "primaryExpression",
      "constructorExpression", "sizeofOperand", "argumentList"]),
    ("Literales",
     ["literal", "intLiteral", "floatLiteral", "charLiteral",
      "stringLiteral", "booleanLiteral"]),
]

ESPEC = {}


def p(nt, atributos, interpretacion, verificaciones, traduccion, actividad):
    ESPEC[nt] = dict(nt=nt, atributos=atributos, interpretacion=interpretacion,
                     verificaciones=verificaciones, traduccion=traduccion,
                     actividad=actividad)


# =====================================================================
#  1. Programa y unidades de nivel superior
# =====================================================================

p("program",
  "↑ program.codigo (programa .asm completo)",
  """Es la unidad de compilación: un archivo `.dx` ya preprocesado. Al
reconocerlo, el compilador crea el ámbito global y hace el análisis en dos
pasadas sobre el árbol sintáctico. La primera registra las firmas de todos los
`struct` y subprogramas, para que se puedan usar antes de su definición (y
para permitir la recursión mutua). La segunda verifica tipos y genera el
código. Las sentencias de nivel superior se ejecutan en el orden del texto,
antes de llamar al punto de entrada: la rutina marcada con `@entry` o, si no
hay ninguna, `proc main()`. Si no hay punto de entrada, el programa son solo
las sentencias de nivel superior. El resultado es un programa ensamblador DUOS
que incluye las bibliotecas precompiladas que necesita (`#include <macros>`,
`<fpu>`, `<duoxc_rt>` y, si se usa, `<mate>`) y que sigue la cadena única
pp → ensamblador → cargador → emulador.""",
  ["Hay a lo sumo un punto de entrada (`@entry` o `main`); dos son error.",
   "El punto de entrada es un `proc` sin parámetros.",
   "Toda rutina declarada se define; todo `struct` adelantado (`struct T;`) se completa si se usa por valor.",
   "Si hubo errores no se genera código (el compilador informa todos los errores, no solo el primero)."],
  """#include <macros>
#include <fpu>
#include <duoxc_rt>
#include <mate>              ; imprimir enteros con signo, **, / y % enteros
inicio:
    MATE_INSTALL             ; o FPU_INSTALL si no se usa mate
    RT_INICIAR               ; pila de marcos y montículo
    VECTOR n, isr            ; por cada rutina @vector(n)
    <código de las sentencias de nivel superior>
    CALLN main               ; si hay punto de entrada
    HALT
<código de cada rutina>
<datos: variables globales, marcos, literales .DOUBLE y cadenas>""",
  ["crear TablaSimbolos con el ámbito global",
   "pasada 1: registrar firmas de structs y rutinas",
   ("cada", "unidad de nivel superior", ["analizar la unidad (topLevelItem)"]),
   "buscar el punto de entrada (@entry o main)",
   ("si", "¿más de un punto de entrada?", [("error", "punto de entrada duplicado")], []),
   ("si", "¿hay errores?", ["informar los diagnósticos", ("fin",)], []),
   "emitir #include de las bibliotecas usadas",
   "emitir prólogo: instalar vectores, RT_INICIAR",
   "emitir código de nivel superior y CALLN entrada; HALT",
   "emitir rutinas y área de datos",
   "program.codigo ← texto ensamblador"])

p("topLevelItem",
  "↓ anotaciones pendientes; ↑ item.codigo",
  """Clasifica cada unidad del archivo. Una anotación se acumula y se aplica a
la unidad que la sigue. Las declaraciones de `struct` y de rutinas no generan
código en el lugar donde aparecen: el `struct` solo crea un tipo y la rutina
va a la zona de subprogramas. Una declaración de nivel superior crea variables
globales, con almacenamiento estático. Una sentencia de nivel superior se
agrega al código de inicio del programa. Aquí entra también la definición de
constantes con nombre calificado (`DUOX::BASE = 0x1000;`).""",
  ["Las anotaciones se aplican solo a la unidad siguiente.",
   "`return`, `break` y `continue` no pueden aparecer en el nivel superior."],
  "",
  [("si", "¿es annotation?", ["agregar a la lista de anotaciones pendientes", "analizar el topLevelItem siguiente con ellas"],
    [("si", "¿struct o rutina?", ["registrar en el ámbito global con sus anotaciones"],
      [("si", "¿declaración?", ["declarar variables globales (almacenamiento estático)"],
        [("si", "¿return / break / continue?", [("error", "sentencia no permitida en el nivel superior")],
          ["agregar el código al bloque de inicio del programa"])])])]),
   "vaciar las anotaciones pendientes"])

p("annotation",
  "↑ anotacion(nombre, args)",
  """Agrega metadatos a la unidad siguiente. El compilador reconoce estas
anotaciones:

* `@entry`: marca el punto de entrada.
* `@vector(n)`: instala una rutina `interrupt` en el vector `n` al iniciar.
* `@inline`: sugiere expandir una función pequeña en lugar de llamarla.
* `@deprecated("msg")`: cada uso del símbolo produce un aviso con `msg`.

Las demás (`@version`, `@local`, etc.) solo se guardan en la tabla de símbolos
como información y no cambian el código. Una anotación desconocida produce un
aviso, no un error.""",
  ["Los argumentos de una anotación son expresiones constantes.",
   "`@vector(n)`: `n` es 0 (reemplaza la rutina de teclado del mini-SO) o un vector libre (8-15, 30 o 31); 1 (impresión), 2-7 (`mate`) y 16-29 (FPU) están ocupados. Solo aplica a rutinas `interrupt`.",
   "`@entry` solo aplica a un `proc` sin parámetros."],
  "",
  ["nombre ← qualifiedName.texto",
   ("cada", "argumento", ["evaluar como constante (plegado en compilación)",
                          ("si", "¿no es constante?", [("error", "argumento de anotación no constante")], [])]),
   ("si", "¿nombre conocido?", ["validar dónde se aplica (entry, vector, inline, deprecated)"],
    [("aviso", "anotación desconocida: se ignora")]),
   "↑ anotacion(nombre, valores)"])

# =====================================================================
#  2. Tipos
# =====================================================================

p("typeSpec",
  "↑ typeSpec.tipo, ↑ typeSpec.rango (número de array/matrix)",
  """Construye el tipo base y le aplica los prefijos `array` (rango 1) y
`matrix` (rango 2). Las dimensiones concretas las da el declarador
(`array int v[10]`). Se admite `array matrix T` (arreglo de matrices), pero
cada prefijo debe tener sus dimensiones en el declarador.""",
  ["`void` solo es válido como tipo de retorno o detrás de `*` (puntero genérico).",
   "El rango total (suma de prefijos) es a lo sumo 3."],
  "",
  ["tipo ← baseType.tipo",
   ("cada", "prefijo de derecha a izquierda", [("si", "¿array?", ["rango += 1"], ["rango += 2"])]),
   ("si", "¿rango > 3?", [("error", "demasiadas dimensiones")], []),
   "↑ (tipo, rango)"])

p("typeRef",
  "↑ typeRef.tipo",
  """Tipo de una referencia: el tipo de `typeSpec` con cero o más niveles de
puntero. Se usa en el tipo de retorno de `func` y en `sizeof`. Un puntero es
una dirección de 64 bits.""",
  ["Un tipo `struct T` incompleto solo se admite detrás de `*`."],
  "",
  ["t ← typeSpec.tipo",
   ("cada", "'*'", ["t ← Puntero(t)"]),
   ("si", "¿struct incompleto sin '*'?", [("error", "tipo incompleto")], []),
   "↑ t"])

p("baseType",
  "↑ baseType.tipo",
  """Elige el tipo base: un escalar, un tipo definido por el usuario o
`struct Nombre`. Con `struct Nombre` el tipo se busca por su palabra clave,
así que puede ser un `struct` adelantado.""",
  ["El nombre debe ser un `struct` declarado (completo o adelantado)."],
  "",
  [("si", "¿scalarType?", ["↑ escalar"],
    [("si", "¿definedType?", ["↑ tipo definido"],
      ["buscar structName en ts",
       ("si", "¿existe y es struct?", ["↑ TipoStruct"], [("error", "struct no declarado")])])])])

p("scalarType",
  "↑ scalarType.tipo",
  """Los tipos escalares ocupan una palabra de 64 bits:

| Tipo | Representación en DUOS |
|:--|:--|
| `int` | entero con signo en complemento a dos |
| `float` | binario de 64 bits IEEE 754 (doble precisión) |
| `char` | código del carácter (0-255) |
| `bool` | 0 (falso) o 1 (verdadero) |
| `string` | dirección de una cadena `[largo | c0 | c1 ...]` |
| `void` | sin valor |""",
  [],
  "",
  ["↑ TipoEscalar(nombre de la palabra reservada)"])

p("definedType",
  "↑ definedType.tipo",
  """Un tipo con nombre (`Punto2D`, `Geo::Punto`). El analizador léxico ya lo
entregó como `ID_TIPO` porque el nombre está en la tabla de símbolos como
`struct`. Con `::` se busca el tipo dentro del espacio de nombres indicado.""",
  ["Cada parte calificada debe existir y la última debe ser un tipo."],
  "",
  ["s ← ts.buscar(ID_TIPO)",
   ("cada", "'::' id", ["s ← s.miembro(id)", ("si", "¿no existe?", [("error", "nombre calificado desconocido")], [])]),
   ("si", "¿s es tipo?", ["↑ s.tipo"], [("error", "no es un tipo")])])

p("structName",
  "↑ structName.nombre (calificado)",
  """Nombre de un `struct` en su declaración o en `struct T x;`. Puede ser un
`ID` (tipo nuevo) o un `ID_TIPO` (ya conocido, como al completar un `struct`
adelantado).""",
  [],
  "",
  ["nombre ← texto de ID o ID_TIPO",
   ("cada", "'::' id", ["nombre ← nombre + '::' + id"]),
   "↑ nombre"])

p("qualifiedName",
  "↑ qualifiedName.texto, ↑ qualifiedName.simbolo",
  """Un nombre, posiblemente calificado (`DUOX::STACK_TOP`). En una expresión
se resuelve con las reglas de ámbito: primero el bloque actual, luego los
bloques que lo encierran, la rutina, y por último el ámbito global. `A::b`
busca `b` en el espacio de nombres `A`. Así queda ligado el uso de un nombre a
su declaración (y se marca el símbolo como usado).""",
  ["Un nombre usado debe estar declarado, salvo en una definición de constante calificada en el nivel superior (`DUOX::X = ...;`).",
   "Si el símbolo tiene `@deprecated`, se avisa."],
  "",
  ["texto ← unir partes con '::'",
   "s ← ts.resolver(texto)",
   ("si", "¿s existe?", ["s.usado ← verdadero",
                         ("si", "¿s deprecated?", [("aviso", "uso de símbolo obsoleto")], []),
                         "↑ simbolo = s"],
    [("si", "¿asignación de constante calificada en nivel superior?", ["↑ simbolo pendiente de definir"],
      [("error", "identificador no declarado")])])])

p("identifier",
  "↑ identifier.nombre, ↑ identifier.linea",
  """El lexema de un `ID`. Lleva la línea donde apareció, que el
preprocesador conserva con las marcas `#linea`, para que los mensajes
semánticos indiquen el archivo y la línea originales.""",
  [],
  "",
  ["↑ nombre ← yytext; linea ← yylineno"])

# =====================================================================
#  3. TDA y declaraciones
# =====================================================================

p("structDeclaration",
  "↑ símbolo de tipo struct en ts",
  """Declara un tipo de dato abstracto. `struct T;` es una declaración
adelantada: crea un tipo incompleto, que sirve para declarar punteros
(`T* siguiente`). `struct T { ... }` lo define: le da a cada campo un
desplazamiento en palabras y calcula el tamaño. Un valor de tipo `struct`
ocupa palabras contiguas, con los campos en el orden en que se declaran.
Desde ese momento el nombre es un `ID_TIPO`.""",
  ["Un struct no se define dos veces.",
   "Un struct no se contiene a sí mismo por valor (sí por puntero).",
   "Los nombres de los campos no se repiten."],
  "",
  ["nombre ← structName.nombre",
   "s ← ts.buscar_local(nombre)",
   ("si", "¿solo ';'?", [("si", "¿s no existe?", ["ts.declarar(nombre, TipoStruct incompleto)"], [])],
    [("si", "¿s existe y está completo?", [("error", "struct redefinido")],
      ["crear o completar TipoStruct(nombre)",
       "analizar structBody con el struct como ámbito",
       "marcar el tipo completo; tamaño = suma de campos"])])])

p("structBody",
  "↓ struct actual; ↑ lista de campos",
  """Abre el ámbito del `struct`, declara sus campos en orden y lo cierra. El
`;` final es opcional.""",
  [],
  "",
  ["ts.abrir_ambito(struct)", "desp ← 0",
   ("cada", "fieldDeclaration", ["analizar con desp; desp += tamaño de los campos"]),
   "struct.tamano ← desp", "ts.cerrar_ambito()"])

p("fieldDeclaration",
  "↓ desplazamiento; ↑ campos",
  """Declara uno o más campos del mismo tipo. Cada campo recibe el
desplazamiento siguiente dentro del `struct` (en bytes, múltiplo de 8). Un
campo arreglo con dimensiones constantes se guarda en línea, dentro del
`struct`.""",
  ["El tipo del campo es completo, o es un puntero.",
   "Un campo no tiene inicializador.",
   "Un campo no es del mismo tipo `struct` que lo contiene (solo por puntero)."],
  "",
  [("cada", "declarador", [
      "t ← tipo del declarador (typeSpec + '*' + dimensiones)",
      ("si", "¿tiene '=' inicializador?", [("error", "un campo no lleva inicializador")], []),
      ("si", "¿t es el mismo struct por valor?", [("error", "struct recursivo por valor")],
       [("si", "¿nombre repetido?", [("error", "campo duplicado")],
         ["ts.declarar(campo, t, desp)", "desp += tamaño(t)"])])])])

p("declaration",
  "↓ ámbito actual; ↑ declaration.codigo",
  """Declara variables. `typeSpec` da el tipo base, que baja como atributo
heredado a cada declarador (definición L-atribuida). Una variable global
ocupa una celda estática; una local ocupa una celda del marco de su rutina.
El valor inicial lo da el inicializador; si no hay inicializador, la variable
empieza en 0 (`0.0`, `false`, `null`). Esto se repite cada vez que se ejecuta
la declaración, así que una variable local se reinicia en cada iteración y en
cada llamada.""",
  ["Ver `declarator`."],
  """    ; int x = e;   (x global o celda del marco)
    <código de e>
    MOV x, e.lugar
    ; float y;     (sin inicializador)
    SET y, 0""",
  ["t ← typeSpec.tipo",
   "declaratorList.tipo_heredado ← t",
   "analizar declaratorList",
   "↑ código de los inicializadores"])

p("declaratorList",
  "↓ tipo heredado; ↑ codigo",
  """Aplica el mismo tipo base a cada declarador separado por comas. Las
variables se declaran de izquierda a derecha, así que un inicializador puede
usar una variable declarada antes en la misma lista (`int a = 1, b = a + 1;`).""",
  [],
  "",
  [("cada", "declarador", ["declarator.tipo_heredado ← tipo", "codigo += declarator.codigo"])])

p("declarator",
  "↓ tipo heredado; ↑ simbolo, codigo",
  """Crea una variable. El tipo final se construye así: tipo heredado, luego
los `*` (punteros) y luego las dimensiones (`[n]`, `[f][c]`). Un arreglo
guarda un encabezado `[capacidad | longitud]` seguido de los elementos. Una
matriz guarda `[filas | columnas]` seguido de los elementos por filas. Es el
mismo formato de `estructuras.lib` (Tarea 29), así que sus rutinas sirven
para estos datos. Si hay inicializador, se evalúa y se asigna, con
conversión `int → float` cuando corresponde.""",
  ["El nombre no está declarado ya en el mismo ámbito (sí puede ocultar uno de un ámbito exterior; se avisa).",
   "Las dimensiones son expresiones constantes enteras mayores que 0.",
   "El número de dimensiones coincide con el rango de `typeSpec` (array = 1, matrix = 2), o define el rango si no hay prefijo.",
   "El inicializador es asignable al tipo (ver `initializer`).",
   "No se declaran variables de tipo `void` ni de un `struct` incompleto."],
  """    ; array int v[3] = {1, 2, 3};
v:  .WORD 3, 3, 0, 0, 0        ; capacidad, longitud, elementos
    SET v+16, 1
    SET v+24, 2
    SET v+32, 3""",
  ["t ← tipo_heredado aplicando '*'",
   ("si", "¿hay arrayDimensions?", ["dims ← arrayDimensions.valores",
                                    ("si", "¿rango ≠ número de dims?", [("error", "dimensiones no coinciden con array/matrix")], []),
                                    "t ← Arreglo(t, dims) o Matriz(t, dims)"], []),
   ("si", "¿t es void o struct incompleto?", [("error", "tipo de variable inválido")], []),
   ("si", "¿nombre ya declarado en este ámbito?", [("error", "redeclaración"), ("fin",)], []),
   ("si", "¿oculta un nombre exterior?", [("aviso", "la declaración oculta otra")], []),
   "s ← ts.declarar(nombre, t)",
   "gen.reservar(s): celda global o del marco",
   ("si", "¿hay inicializador?", ["analizar initializer con tipo esperado t",
                                  "codigo ← asignar(s, initializer.lugar)"],
    ["codigo ← poner en cero(s)"]),
   "↑ s, codigo"])

p("arrayDimensions",
  "↑ lista de dimensiones constantes",
  """Da los tamaños de cada dimensión. El compilador las evalúa en tiempo de
compilación (plegado de constantes), porque el espacio de un arreglo
declarado se reserva estáticamente. Para un tamaño que solo se conoce al
ejecutar el programa se usa `new T[n]`.""",
  ["Cada dimensión es una expresión constante de tipo entero y mayor que 0."],
  "",
  [("cada", "'[' expression ']'", [
      "v ← plegar_constante(expression)",
      ("si", "¿no es constante entera?", [("error", "la dimensión debe ser una constante entera")],
       [("si", "¿v ≤ 0?", [("error", "la dimensión debe ser positiva")], ["agregar v"])])]),
   "↑ dims"])

p("initializer",
  "↓ tipo esperado; ↑ lugar o lista de valores",
  """Da el valor inicial. Una expresión se convierte al tipo esperado. Una
lista entre llaves inicializa, en orden, los elementos de un arreglo, las
filas de una matriz (con listas anidadas) o los campos de un `struct`. Los
elementos que faltan quedan en cero.""",
  ["Una expresión debe ser asignable al tipo esperado (`int → float` se convierte; `float → int` trunca y avisa).",
   "Una lista solo inicializa arreglos, matrices o `struct`, y no tiene más elementos que el destino.",
   "Las listas anidadas tienen la misma forma que las dimensiones."],
  "",
  [("si", "¿es expresión?", ["analizar expression", "convertir(expression.lugar, tipo esperado)", "↑ lugar"],
    [("si", "¿el tipo esperado admite lista?", [
        ("cada", "elemento i", ["inicializar elemento i con el tipo del elemento o del campo"]),
        ("si", "¿sobran elementos?", [("error", "demasiados inicializadores")], ["rellenar con ceros"])],
      [("error", "lista de inicializadores para un tipo escalar")])])])

# =====================================================================
#  4. Subprogramas
# =====================================================================

p("routineDefinition",
  "↑ símbolo de rutina",
  """Una rutina es una función (`func`, devuelve un valor) o un procedimiento
(`proc`, no devuelve). Con `interrupt` es una rutina de servicio de
interrupción: termina con `IRET` en vez de `RET`, guarda y restaura los
temporales que usa y puede instalarse en un vector con `@vector(n)`. Una
rutina `interrupt` no se llama desde el programa: la llama el hardware.""",
  ["Una rutina `interrupt` es un `proc` sin parámetros.",
   "Las rutinas `interrupt` no se llaman directamente."],
  "",
  [("si", "¿interrupt?", [("si", "¿es func o tiene parámetros?", [("error", "una rutina interrupt es un proc sin parámetros")], []),
                          "marcar la rutina como interrupción (epílogo IRET)"], []),
   ("si", "¿func?", ["analizar functionDefinition"], ["analizar procedureDefinition"])])

p("functionDefinition",
  "↑ símbolo función, código de la rutina",
  """Define una función. En la primera pasada se registra su firma (nombre,
parámetros y tipo de retorno), así que puede llamarse a sí misma o llamarse
antes de definirse. Al reconocer el cuerpo:

1. Abre el ámbito de la rutina y declara los parámetros.
2. Asigna a la rutina un **marco** estático (`f_marco`) con parámetros,
   variables locales y temporales.
3. Analiza el cuerpo.
4. Genera la etiqueta de entrada, el cuerpo y un epílogo común al que saltan
   todos los `return`.

El valor de retorno se deja en la celda global `_rt_ret` (fuera del marco),
para que sobreviva a la restauración del marco en una llamada recursiva (ver
la convención de llamada en la sección 3.4).""",
  ["El nombre no está declarado en el ámbito global.",
   "El tipo de retorno no es `void` (para eso está `proc`).",
   "Todo camino del cuerpo termina en `return expresión`; si no, error \"la función puede terminar sin devolver valor\"."],
  """f:                          ; entrada (CALLN f)
    <cuerpo>
f_fin:                      ; epílogo común
    RET""",
  ["s ← ts.buscar(nombre) registrado en pasada 1",
   ("si", "¿ya tiene cuerpo?", [("error", "función redefinida"), ("fin",)], []),
   ("si", "¿tipo de retorno void?", [("error", "use proc para rutinas sin valor")], []),
   "ts.abrir_ambito(f); gen.nuevo_marco(f)",
   "analizar parameterList",
   "rutina_actual ← f; analizar compoundStatement",
   ("si", "¿algún camino termina sin return?", [("error", "la función puede terminar sin devolver valor")], []),
   "emitir 'f:' + cuerpo + 'f_fin:' + RET (o IRET)",
   "f.tamano_marco ← gen.cerrar_marco()", "ts.cerrar_ambito()"])

p("procedureDefinition",
  "↑ símbolo procedimiento, código de la rutina",
  """Igual que una función, pero sin valor de retorno: su tipo es `void` y un
`return` no lleva expresión. Si el control llega al final del cuerpo, la
rutina retorna. `proc main()` es el punto de entrada cuando no hay `@entry`.""",
  ["Los `return` del cuerpo no llevan expresión."],
  """p:
    <cuerpo>
p_fin:
    RET                     ; IRET si es interrupt""",
  ["s ← ts.buscar(nombre)",
   ("si", "¿ya tiene cuerpo?", [("error", "procedimiento redefinido"), ("fin",)], []),
   "ts.abrir_ambito(p); gen.nuevo_marco(p)",
   "analizar parameterList",
   "analizar compoundStatement",
   ("si", "¿interrupt?", ["emitir guardado y restauración de temporales; epílogo IRET"], ["epílogo RET"]),
   "p.tamano_marco ← gen.cerrar_marco()", "ts.cerrar_ambito()"])

p("parameterList",
  "↑ lista de parámetros (tipo, nombre, valor por defecto)",
  """Declara los parámetros en orden. Cada uno ocupa una celda del marco. Los
parámetros con valor por defecto van al final: una llamada puede omitirlos, y
entonces la llamada misma pone el valor por defecto.""",
  ["Los nombres de los parámetros no se repiten.",
   "Después de un parámetro con valor por defecto, todos tienen valor por defecto."],
  "",
  ["visto_defecto ← falso",
   ("cada", "parámetro", [
       "analizar parameter",
       ("si", "¿tiene defecto?", ["visto_defecto ← verdadero"],
        [("si", "¿visto_defecto?", [("error", "parámetro sin valor por defecto después de uno con defecto")], [])])]),
   "↑ firma de la rutina"])

p("parameter",
  "↑ parámetro(nombre, tipo, defecto)",
  """Declara un parámetro. Los escalares, punteros y `struct` se pasan por
valor: la llamada copia el argumento en la celda del parámetro (un `struct`
completo se copia con `MEM_COPY`). Los arreglos y matrices se pasan por
referencia: se copia la dirección del encabezado, así que la rutina conoce las
dimensiones reales leyendo el encabezado.""",
  ["El valor por defecto es una expresión constante, asignable al tipo del parámetro.",
   "El tipo no es `void`."],
  "",
  ["t ← tipo (typeSpec + parameterDeclarator)",
   ("si", "¿void?", [("error", "parámetro de tipo void")], []),
   ("si", "¿hay '=' expresión?", ["v ← plegar_constante(expresión)",
                                  ("si", "¿no constante o no asignable?", [("error", "valor por defecto inválido")], [])], []),
   ("si", "¿arreglo o matriz?", ["modo ← referencia (dirección)"], ["modo ← valor"]),
   "ts.declarar(nombre, t, categoría parámetro); reservar celda en el marco"])

p("parameterDeclarator",
  "↑ nombre, punteros, dimensiones",
  """Nombre del parámetro con sus `*` y sus corchetes. En un parámetro la
dimensión puede omitirse (`int v[]`), porque el tamaño real viene en el
encabezado del arreglo que se pasa.""",
  ["Si una dimensión se da, es una constante positiva y debe coincidir con la del argumento."],
  "",
  ["t ← tipo heredado con los '*'",
   ("cada", "'[' [expresión] ']'", ["dim ← constante o 'abierta'"]),
   "↑ nombre, t, dims"])

# =====================================================================
#  5. Sentencias
# =====================================================================

p("statement",
  "↓ etiquetas de ciclo (break/continue), rutina actual; ↑ codigo, termina",
  """Despacha a cada clase de sentencia. Las sentencias simples se
interpretan así:

* `break;` salta a la salida del ciclo más interno.
* `continue;` salta al punto de continuación del ciclo más interno (la
  condición en `while`, el incremento en `for`).
* `return [e];` deja el valor en `_rt_ret` y salta al epílogo de la rutina.
* `halt;` detiene el núcleo con `HALT`.

El atributo `termina` dice si la sentencia nunca sigue a la siguiente
(`return`, `break`, `continue`, `halt`). Con él se detecta código inalcanzable
y se comprueba que una función siempre devuelve valor.""",
  ["`break` y `continue` solo dentro de un ciclo.",
   "`return e` solo en `func`, con `e` asignable al tipo de retorno; `return;` solo en `proc`.",
   "`return` no aparece en el nivel superior."],
  """    ; return e;              ; break;          ; continue;
    <código de e>            JMP L_fin         JMP L_cont
    MOV _rt_ret, e.lugar
    JMP f_fin""",
  [("si", "¿break o continue?", [
      ("si", "¿pila de ciclos vacía?", [("error", "break/continue fuera de un ciclo")],
       ["emitir JMP a la salida o a la continuación del ciclo actual"]), "termina ← verdadero"],
    [("si", "¿return?", [
        ("si", "¿rutina actual es func?", [
            ("si", "¿sin expresión?", [("error", "la función debe devolver un valor")],
             ["analizar e; convertir al tipo de retorno", "MOV _rt_ret, e.lugar"])],
         [("si", "¿con expresión?", [("error", "un proc no devuelve valor")], [])]),
        "emitir JMP f_fin", "termina ← verdadero"],
      [("si", "¿halt?", ["emitir HALT", "termina ← verdadero"],
        ["analizar la sentencia compuesta, de control, print, asm o expresión"])])])])

p("statementList",
  "↑ codigo, termina",
  """Ejecuta las sentencias y declaraciones en secuencia: el código es la
concatenación del código de cada una. Si después de una sentencia que
`termina` hay más código, ese código es inalcanzable (aviso).""",
  ["Aviso de código inalcanzable."],
  "",
  ["termina ← falso",
   ("cada", "blockItem", [
       ("si", "¿termina ya es verdadero?", [("aviso", "código inalcanzable")], []),
       "analizar blockItem", "codigo += item.codigo", "termina ← termina o item.termina"]),
   "↑ codigo, termina"])

p("blockItem",
  "↑ codigo, termina",
  """Elemento de un bloque: una declaración local o una sentencia, con
anotaciones opcionales que se aplican a ese elemento.""",
  [],
  "",
  [("si", "¿annotation?", ["acumular anotación", "analizar el blockItem siguiente"],
    [("si", "¿declaración?", ["declarar variables locales", "termina ← falso"], ["analizar statement"])])])

p("compoundStatement",
  "↑ codigo, termina",
  """Un bloque `{ ... }` abre un ámbito nuevo: los nombres que declara solo
existen hasta la llave de cierre y pueden ocultar a los de fuera. Sus
variables locales usan celdas del marco de la rutina; al cerrar el bloque,
esas celdas pueden reusarse para bloques hermanos.""",
  [],
  "",
  ["ts.abrir_ambito(bloque)", "analizar statementList", "ts.cerrar_ambito()",
   "gen.liberar_celdas_del_bloque()", "↑ statementList.codigo, termina"])

p("expressionStatement",
  "↑ codigo",
  """Evalúa la expresión por sus efectos (asignación, llamada, `free`) y
descarta el valor. Los temporales que usó se liberan al terminar la
sentencia.""",
  ["Si la expresión no tiene efectos (por ejemplo `a + 1;`), se avisa."],
  "    <código de la expresión>   ; el lugar del resultado se descarta",
  ["analizar expression",
   ("si", "¿sin efectos?", [("aviso", "expresión sin efecto")], []),
   "gen.liberar_temporales()", "↑ expression.codigo"])

p("emptyStatement",
  "↑ codigo vacío",
  "La sentencia vacía `;` no hace nada y no genera código.",
  [],
  "",
  ["↑ codigo ← vacío; termina ← falso"])

p("ifStatement",
  "↑ codigo, termina",
  """Selección múltiple. Se evalúan las condiciones en orden. La primera que
sea verdadera ejecuta su lista de sentencias y el control pasa después del
`fi`. Si ninguna es verdadera, se ejecuta el `else` si existe. Cada rama abre
su propio ámbito. La sentencia `termina` solo si tiene `else` y todas las
ramas terminan.""",
  ["Cada condición es de tipo `bool`, `int`, `char` o puntero (distinto de 0 o de `null` es verdadero); `float`, `string` y `struct` son error."],
  """    <código de c1>
    JEQI c1.lugar, 0, L1    ; falsa: siguiente rama
    <rama 1>
    JMP L_fi
L1: <código de c2>          ; elif
    JEQI c2.lugar, 0, L2
    <rama 2>
    JMP L_fi
L2: <rama else>
L_fi:""",
  ["L_fi ← gen.nueva_etiqueta()",
   ("cada", "rama if / elif", [
       "analizar la condición c",
       ("si", "¿tipo de c no admitido como condición?", [("error", "condición de tipo inválido")], []),
       "L_sig ← gen.nueva_etiqueta()",
       "emitir JEQI c.lugar, 0, L_sig",
       "abrir ámbito; analizar las sentencias; cerrar ámbito",
       "emitir JMP L_fi; emitir L_sig:"]),
   ("si", "¿hay else?", ["abrir ámbito; analizar las sentencias; cerrar ámbito"], []),
   "emitir L_fi:",
   "termina ← hay else y todas las ramas terminan"])

p("whileStatement",
  "↑ codigo",
  """Iteración con condición al inicio. Mientras la condición sea verdadera se
ejecuta el cuerpo. Si es falsa la primera vez, el cuerpo no se ejecuta.
`break` sale del ciclo y `continue` vuelve a evaluar la condición.""",
  ["La condición es de tipo `bool`, `int`, `char` o puntero."],
  """L_ini:
    <código de c>
    JEQI c.lugar, 0, L_fin
    <cuerpo>                ; continue -> JMP L_ini ; break -> JMP L_fin
    JMP L_ini
L_fin:""",
  ["L_ini, L_fin ← nuevas etiquetas",
   "emitir L_ini:", "analizar condición c",
   ("si", "¿tipo inválido?", [("error", "condición de tipo inválido")], []),
   "emitir JEQI c.lugar, 0, L_fin",
   "apilar ciclo (break → L_fin, continue → L_ini)",
   "abrir ámbito; analizar cuerpo; cerrar ámbito",
   "desapilar ciclo", "emitir JMP L_ini; L_fin:"])

p("forStatement",
  "↑ codigo",
  """Iteración controlada por un encabezado. Abre un ámbito que contiene las
variables del encabezado y el cuerpo. El encabezado define la inicialización,
la condición y el paso (ver `forHeader`). `continue` salta al paso y `break` a
la salida.""",
  [],
  """    <inicialización>
L_cond:
    <condición>   JEQI c, 0, L_fin
    <cuerpo>
L_cont:
    <paso>
    JMP L_cond
L_fin:""",
  ["ts.abrir_ambito(for)", "L_cond, L_cont, L_fin ← nuevas etiquetas",
   "analizar forHeader: inicio, condición, paso",
   "emitir inicio; L_cond:; condición; JEQI c, 0, L_fin",
   "apilar ciclo (break → L_fin, continue → L_cont)",
   "analizar cuerpo", "desapilar ciclo",
   "emitir L_cont:; paso; JMP L_cond; L_fin:", "ts.cerrar_ambito()"])

p("forHeader",
  "↑ inicio, condicion, paso (código)",
  """Hay dos formas de encabezado.

* **`x in e`** recorre una colección. Si `e` es un arreglo, `x` toma cada
  elemento en orden. Si es una matriz, toma los elementos por filas. Si es un
  `string`, toma cada carácter. Si es un entero `n`, toma los valores 0, 1,
  ..., n−1. `x` es una variable nueva del ciclo, del tipo del elemento, que
  oculta otra del mismo nombre. `e` se evalúa una sola vez y se usa un índice
  oculto.
* **`(inicio; condición; paso)`** es el ciclo de C: el inicio se ejecuta una
  vez, la condición se evalúa antes de cada vuelta (si falta, es verdadera) y
  el paso se ejecuta después de cada vuelta.""",
  ["En `x in e`, `e` es un arreglo, una matriz, un `string` o un entero.",
   "La condición, si existe, es de tipo válido para condiciones."],
  """    ; for x in v   (v arreglo)
    SET _i, 0
    MOV _n, v.longitud
L_cond:
    JGE _i, _n, L_fin
    RT_LEER x, v, _i        ; x <- v[_i]
    <cuerpo>
L_cont:
    ADDI _i, _i, 1
    JMP L_cond""",
  [("si", "¿forma 'x in e'?", [
      "analizar e",
      ("si", "¿e es arreglo, matriz, string o int?", [
          "declarar x con el tipo del elemento (int si e es int)",
          "inicio ← _i = 0; _n = largo(e)",
          "condición ← _i < _n; al entrar: x ← e[_i]",
          "paso ← _i = _i + 1"],
       [("error", "no se puede recorrer este tipo con for-in")])],
    ["inicio ← forInit (si existe)",
     ("si", "¿hay condición?", ["analizar y validar el tipo de la condición"], ["condición ← verdadero"]),
     "paso ← expresión de paso (valor descartado)"])])

p("forInit",
  "↑ codigo",
  """Inicialización del `for` de C: una declaración (sus variables viven solo
dentro del `for`) o una expresión que se evalúa por sus efectos.""",
  [],
  "",
  [("si", "¿declaración?", ["analizar declarationWithoutSemi en el ámbito del for"], ["analizar expression; descartar el valor"])])

p("declarationWithoutSemi",
  "↓ ámbito del for; ↑ codigo",
  "Igual que `declaration`, sin el `;`. Las variables pertenecen al ámbito del `for`.",
  ["Las de `declarator`."],
  "",
  ["t ← typeSpec.tipo", "analizar declaratorList con t", "↑ codigo de inicialización"])

p("printStatement",
  "↑ codigo",
  """Escribe en la consola de la máquina los argumentos, de izquierda a
derecha y separados por un espacio. `println` agrega un salto de línea al
final; `println()` solo escribe el salto. Cada tipo se imprime así:

| Tipo | Rutina | Ejemplo |
|:--|:--|:--|
| `int` | `ISPRINTV` (mate, con signo) | `-42` |
| `float` | `FPRINTV` (FPU, IEEE 754, `FPREC` decimales) | `5.000000000000000` |
| `char` | `OUT` | `A` |
| `bool` | cadena | `true` / `false` |
| `string` | `RT_PRINTS` (recorre `[largo | c0 ...]`) | `hola` |
| puntero | `IPRINTV` en hexadecimal | `0x9F10` |""",
  ["Cada argumento es de un tipo imprimible: un `struct`, un arreglo o `void` son error."],
  """    <código de a1>
    ISPRINTV a1.lugar       ; o FPRINTV / RT_PRINTS / PUTC según el tipo
    PUTC 32
    ...
    NL                      ; solo println""",
  [("cada", "argumento a", [
      "analizar a",
      ("si", "¿tipo imprimible?", ["emitir la rutina de impresión del tipo", ("si", "¿no es el último?", ["emitir PUTC 32"], [])],
       [("error", "tipo no imprimible")])]),
   ("si", "¿println?", ["emitir NL"], [])])

# =====================================================================
#  6. Ensamblador en línea
# =====================================================================

p("asmBlock",
  "↑ codigo",
  """Inserta instrucciones nativas de DUOS en el lugar del bloque, sin
cambios. El compilador no analiza su efecto sobre `TOS` y `NOS`: el
programador responde por él. Antes del bloque no queda ningún valor
pendiente en los registros, porque cada sentencia deja sus resultados en
memoria.""",
  ["Las de `asmInstruction`."],
  "    <instrucciones tal como se escribieron>",
  ["emitir comentario '; asm (línea n)'",
   ("cada", "asmInstruction", ["analizar y emitir"]),
   "↑ codigo"])

p("asmInstruction",
  "↑ línea de ensamblador",
  """Una instrucción nativa con sus operandos. La cantidad de operandos debe
coincidir con el formato del opcode: Tipo 0 sin operandos, Tipo 1 con uno y
Tipo 2 (`MEM_COPY`) con dos. Un operando puede ser una expresión constante
(inmediato), el nombre de una variable global o de una rutina (su
dirección), o `&x` de una variable local (la dirección de su celda en el
marco).""",
  ["Número de operandos según el formato del opcode.",
   "Cada operando es constante o una dirección conocida en compilación.",
   "Aviso si el bloque usa `HALT`, `RET` o `IRET` (el compilador no puede seguir el flujo)."],
  "    MNEMONICO op1[, op2]",
  ["fmt ← formato(asmOpcode)",
   "ops ← asmOperandList (o vacía)",
   ("si", "¿número de operandos ≠ fmt?", [("error", "número de operandos inválido para el opcode")], []),
   ("cada", "operando", [("si", "¿constante o dirección conocida?", ["traducir a texto del ensamblador"],
                          [("error", "operando de asm no constante")])]),
   "emitir mnemónico y operandos"])

p("asmOperandList",
  "↑ lista de operandos",
  "Lista de los operandos de una instrucción, en el orden del ensamblador.",
  [],
  "",
  [("cada", "expresión", ["plegar como constante o resolver dirección", "agregar a la lista"])])

p("asmOpcode",
  "↑ mnemónico, formato",
  """Traduce `@asm_X` al mnemónico `X` del ensamblador y a su formato (de la
tabla ISA de `ensamblador.py`). Hay tres excepciones: `CALL`, `JLT` y `JGT`
están redefinidas como macros en `macros.lib` (la versión que despacha por
vector). Por eso `@asm_CALL`, `@asm_JLT` y `@asm_JGT` se emiten con los alias
nativos `CALLN`, `JLTN` y `JGTN` (ver la sección 3.6).""",
  [],
  "",
  ["m ← texto sin el prefijo '@asm_'",
   ("si", "¿m es CALL, JLT o JGT?", ["m ← m + 'N' (alias nativo)"], []),
   "fmt ← ISA[m].formato", "↑ m, fmt"])

# =====================================================================
#  7. Expresiones
# =====================================================================

_BIN = """Cada operando ya dejó su valor en un lugar (variable, temporal o
constante). La acción toma los dos lugares, aplica la regla de tipos, pide un
temporal nuevo para el resultado y emite la instrucción. Los operadores de un
mismo nivel se asocian a la izquierda: `a - b - c` es `(a - b) - c`."""

p("expression",
  "↑ tipo, lugar, codigo, es_lvalue",
  """Una expresión es una asignación (el nivel de menor precedencia). Toda
expresión sintetiza su **tipo**, el **lugar** donde queda su valor y el
**código** que lo calcula (esquema de traducción dirigida por la sintaxis con
código de tres direcciones). Una expresión constante además se **pliega**: el
compilador calcula su valor y no genera código.""",
  [],
  "",
  ["analizar assignmentExpression", "↑ sus atributos"])

p("assignmentExpression",
  "↑ tipo, lugar, codigo",
  """`a = e` guarda el valor de `e` en el *lvalue* `a`. La asignación es una
expresión: su valor es el valor asignado, así que `a = b = 0` funciona (se
asocia a la derecha). `a op= e` equivale a `a = a op e`, pero la dirección de
`a` se calcula una sola vez (`v[f(i)] += 1` llama a `f` una vez). Asignar
`int` a `float` convierte con `I2F`. Asignar `float` a `int` trunca con `F2I`
y avisa. Asignar un `struct` copia todas sus palabras con `MEM_COPY`.""",
  ["El lado izquierdo es un *lvalue*: variable, campo, elemento o `*p`. No puede ser una constante, una llamada, un literal ni un resultado.",
   "El valor es asignable al tipo del lado izquierdo.",
   "`%=` y los operadores de bits solo con enteros."],
  """    ; x = e                  ; v[i] = e  (lvalue indirecto)
    <código de e>            <dirección de v[i] en t_dir>
    MOV x, e.lugar           <código de e>
                             RT_ESCRIBIR t_dir, e.lugar
    ; f = i  (float <- int)
    I2FV f, i""",
  [("si", "¿sin operador?", ["analizar logicalOrExpression", "↑ sus atributos", ("fin",)], []),
   "analizar el lado izquierdo L",
   ("si", "¿L no es lvalue?", [("error", "el lado izquierdo no es asignable"), ("fin",)], []),
   "analizar el lado derecho R (asociatividad derecha)",
   ("si", "¿op compuesto?", ["R ← operar(L, op, R) con las reglas de tipo del operador"], []),
   ("si", "¿R asignable a L.tipo?", ["R ← convertir(R, L.tipo)",
                                     ("si", "¿float → int?", [("aviso", "conversión con pérdida (truncamiento)")], [])],
    [("error", "tipos incompatibles en la asignación")]),
   ("si", "¿L directo?", ["emitir MOV L, R"], ["emitir RT_ESCRIBIR L.dir, R"]),
   "↑ tipo = L.tipo, lugar = L"])

p("assignmentOperator",
  "↑ operador",
  """Elige la operación: `=` asigna, y `+=`, `-=`, `*=`, `/=` y `%=` combinan
el valor actual con el nuevo usando `+`, `-`, `*`, `/` y `%`.""",
  [],
  "",
  ["↑ op ← {'=': ninguno, '+=': '+', '-=': '-', '*=': '*', '/=': '/', '%=': '%'}"])

p("logicalOrExpression",
  "↑ tipo = bool, lugar, codigo",
  """Disyunción con evaluación en cortocircuito: si el operando izquierdo es
verdadero, el derecho no se evalúa y el resultado es `true`. `or` y `||` son
equivalentes. El resultado es 0 o 1.""",
  ["Los operandos son de tipos válidos para condiciones (`bool`, `int`, `char`, puntero)."],
  """    SET t, 1
    <código de a>
    JNEI a.lugar, 0, L_fin  ; a verdadero: no evalúa b
    <código de b>
    JNEI b.lugar, 0, L_fin
    SET t, 0
L_fin:""",
  ["analizar el primer operando a",
   ("si", "¿hay '||' u 'or'?", [
       "t ← temporal; L_fin ← etiqueta", "emitir SET t, 1",
       ("cada", "operando x", [("si", "¿tipo de x inválido?", [("error", "operando no booleano")], []),
                               "emitir código de x; JNEI x, 0, L_fin"]),
       "emitir SET t, 0; L_fin:", "↑ tipo bool, lugar t"],
    ["↑ atributos de a"])])

p("logicalAndExpression",
  "↑ tipo = bool, lugar, codigo",
  """Conjunción en cortocircuito: si el operando izquierdo es falso, el derecho
no se evalúa y el resultado es `false`. `and` y `&&` son equivalentes.""",
  ["Los operandos son de tipos válidos para condiciones."],
  """    SET t, 0
    <código de a>
    JEQI a.lugar, 0, L_fin  ; a falso: no evalúa b
    <código de b>
    JEQI b.lugar, 0, L_fin
    SET t, 1
L_fin:""",
  ["analizar el primer operando a",
   ("si", "¿hay '&&' o 'and'?", [
       "t ← temporal; L_fin ← etiqueta", "emitir SET t, 0",
       ("cada", "operando x", [("si", "¿tipo de x inválido?", [("error", "operando no booleano")], []),
                               "emitir código de x; JEQI x, 0, L_fin"]),
       "emitir SET t, 1; L_fin:", "↑ tipo bool, lugar t"],
    ["↑ atributos de a"])])

for _nt, _op, _ins in [("bitwiseOrExpression", "|", "OR"),
                       ("bitwiseXorExpression", "^", "XOR"),
                       ("bitwiseAndExpression", "&", "AND")]:
    p(_nt,
      "↑ tipo = int, lugar, codigo",
      f"""Operación `{_op}` bit a bit sobre los 64 bits de los operandos, con la
instrucción nativa `{_ins}`. {_BIN}""",
      ["Los operandos son `int`, `char` o `bool`; con `float` es error (no se opera sobre la representación IEEE)."],
      f"""    LOAD a.lugar
    LOAD b.lugar
    {_ins}
    STORE t""",
      ["analizar el primer operando a",
       ("cada", f"'{_op}' b", [
           "analizar b",
           ("si", "¿a y b enteros (int, char, bool)?", [
               ("si", "¿ambos constantes?", ["plegar: valor en compilación"],
                [f"t ← temporal; emitir LOAD a; LOAD b; {_ins}; STORE t"]),
               "a ← resultado (int)"],
            [("error", f"operador {_op} con operandos no enteros")])]),
       "↑ a"])

p("equalityExpression",
  "↑ tipo = bool, lugar, codigo",
  """`==` y `!=` comparan dos valores y producen `true` o `false`. Entre
números se aplica la promoción `int → float`. Entre `float` se compara con el
FPU (`FCMPV`), así que `NaN == NaN` es falso y `0.0 == -0.0` es verdadero,
como dice IEEE 754. Los `string` se comparan por contenido (`RT_CMPS`); los
punteros, por dirección (también con `null`); `bool` y `char`, por valor.""",
  ["Los dos operandos son del mismo tipo después de la promoción numérica, o uno es puntero y el otro `null`.",
   "No se comparan `struct` ni arreglos completos."],
  """    ; enteros                ; float
    LOAD a.lugar             FCMPV t, a, b
    LOAD b.lugar             ; t = 0 si son iguales
    SUB                      ; (F_IGUAL)
    JZ L_igual
    ...""",
  ["analizar a",
   ("cada", "('==' | '!=') b", [
       "analizar b", "T ← tipo_comun(a, b)",
       ("si", "¿T inexistente o struct/arreglo?", [("error", "tipos no comparables")],
        [("si", "¿T es float?", ["convertir a y b a float", "emitir FCMPV t, a, b; t ← (t == F_IGUAL)"],
          [("si", "¿T es string?", ["emitir RT_CMPS t, a, b"],
            ["emitir LOAD a; LOAD b; SUB; JZ → t ← 1, si no t ← 0"])]),
         ("si", "¿'!='?", ["t ← 1 − t"], [])]),
       "a ← t (bool)"]),
   "↑ a"])

p("relationalExpression",
  "↑ tipo = bool, lugar, codigo",
  """`<`, `>`, `<=` y `>=` comparan números con signo. Con enteros se usa
`SUB` y el salto nativo con signo (`JLTN` y `JGTN`, que miran las banderas
`N`, `V` y `Z`). Con `float` se usa `FCMPV`, que devuelve 0 (igual), 1
(menor), 2 (mayor) o 3 (no ordenados). Si algún operando es `NaN`, todas las
comparaciones son falsas.""",
  ["Los operandos son numéricos (`int`, `char`, `float`) o ambos `char`."],
  """    ; a < b (int)            ; a < b (float)
    SET t, 1                 FCMPV t, a, b
    LOAD a.lugar             JEQI t, F_MENOR, L_v
    LOAD b.lugar             SET t, 0
    SUB          ; a - b     JMP L_fin
    JLTN L_fin               L_v: SET t, 1
    SET t, 0                 L_fin:
L_fin:""",
  ["analizar a",
   ("cada", "op b", [
       "analizar b",
       ("si", "¿ambos numéricos?", [
           ("si", "¿alguno float?", ["promover a float", "emitir FCMPV y traducir el código del resultado según op"],
            ["emitir LOAD a; LOAD b; SUB; salto con signo según op"]),
           "a ← t (bool)"],
        [("error", "comparación de tipos no numéricos")])]),
   "↑ a"])

p("shiftExpression",
  "↑ tipo = int, lugar, codigo",
  """`a << k` y `a >> k` desplazan los bits de `a` `k` posiciones, con `SHL` y
`SHR` (desplazamiento lógico sobre 64 bits). `SHL` y `SHR` toman el valor de
`NOS` y la cantidad de `TOS`.""",
  ["Los dos operandos son enteros.", "Si `k` es constante, 0 ≤ k < 64 (si no, aviso)."],
  """    LOAD a.lugar             ; NOS <- a
    LOAD k.lugar             ; TOS <- k
    SHL                      ; o SHR
    STORE t""",
  ["analizar a",
   ("cada", "('<<' | '>>') k", [
       "analizar k",
       ("si", "¿enteros?", [("si", "¿k constante fuera de [0, 63]?", [("aviso", "desplazamiento fuera de rango")], []),
                            "emitir LOAD a; LOAD k; SHL/SHR; STORE t"],
        [("error", "desplazamiento de operandos no enteros")])]),
   "↑ a"])

p("additiveExpression",
  "↑ tipo, lugar, codigo",
  f"""Suma y resta. Si los dos operandos son enteros, el resultado es `int`
(aritmética módulo 2^64 con `ADD`/`SUB`). Si alguno es `float`, el otro se
convierte con `I2F` y la operación la hace el FPU IEEE 754 (`FADDV`,
`FSUBV`), con redondeo al par más cercano. `puntero ± entero` avanza
`entero` celdas (8 bytes cada una). {_BIN}""",
  ["Los operandos son numéricos, o puntero ± entero.", "No se suman `string` ni `bool`."],
  """    ; int                    ; float
    LOAD a.lugar             FADDV t, a, b
    LOAD b.lugar             ; con int: I2FV ta, a primero
    ADD          ; o SUB
    STORE t""",
  ["analizar a",
   ("cada", "('+' | '-') b", [
       "analizar b",
       ("si", "¿numéricos?", [
           ("si", "¿alguno float?", ["promover el int con I2FV", "emitir FADDV/FSUBV t, a, b; tipo float"],
            [("si", "¿ambos constantes?", ["plegar"], ["emitir LOAD a; LOAD b; ADD/SUB; STORE t; tipo int"])])],
        [("si", "¿puntero ± int?", ["emitir t ← a ± b·8; tipo puntero"],
          [("error", "operandos inválidos para + o -")])]),
       "a ← t"]),
   "↑ a"])

p("multiplicativeExpression",
  "↑ tipo, lugar, codigo",
  f"""`*`, `/` y `%`. Con enteros, `*` usa `MUL`, y `/` y `%` usan la división
con signo y truncamiento hacia cero de `mate.lib` (`IDIVSV`, `IMODSV`): `-7 /
2 = -3` y `-7 % 2 = -1`. Una división entre cero detiene el programa con un
mensaje de error en tiempo de ejecución. Si alguno es `float`, se usan
`FMULV` y `FDIVV` del FPU: dividir entre `0.0` da `±inf` o `NaN`, como dice
IEEE 754, sin detener la máquina. {_BIN}""",
  ["Los operandos son numéricos.", "`%` solo con enteros.",
   "Una división entera entre la constante 0 es error en compilación."],
  """    ; int a * b              ; int a / b         ; float a / b
    LOAD a.lugar             RT_DIVCERO b        FDIVV t, a, b
    LOAD b.lugar             IDIVSV t, a, b
    MUL
    STORE t""",
  ["analizar a",
   ("cada", "('*' | '/' | '%') b", [
       "analizar b",
       ("si", "¿numéricos?", [
           ("si", "¿alguno float?", [("si", "¿'%'?", [("error", "% requiere enteros")],
                                       ["promover; emitir FMULV/FDIVV; tipo float"])],
            [("si", "¿divisor constante 0?", [("error", "división entre cero")],
              [("si", "¿'*'?", ["emitir MUL"], ["emitir RT_DIVCERO b; IDIVSV/IMODSV (mate)"])])])],
        [("error", "operandos no numéricos")]),
       "a ← t"]),
   "↑ a"])

p("unaryExpression",
  "↑ tipo, lugar, codigo, es_lvalue",
  """Operadores prefijos (se asocian a la derecha):

* `-e`: opuesto. Con `int` se calcula `0 - e`; con `float` se invierte el bit
  de signo (`FNEGV`), así que `-0.0` existe y `-NaN` sigue siendo NaN.
* `+e`: no cambia el valor (solo verifica que sea numérico).
* `!e` / `not e`: negación lógica; el resultado es 1 si `e` es 0, y 0 si no.
* `~e`: complemento de los 64 bits (`NOT`).
* `&e`: dirección del *lvalue* `e`; el tipo es `T*`.
* `*e`: el valor apuntado por `e`; es un *lvalue* indirecto.
* `free e`: devuelve al montículo el bloque que se reservó con `new`.""",
  ["`-` y `+`: numérico. `~`: entero. `!`: tipo de condición.",
   "`&`: el operando es un *lvalue*. `*`: el operando es un puntero distinto de `void*`.",
   "`free`: el operando es un puntero y el resultado es `void` (solo se usa como sentencia)."],
  """    ; -x (int)        ; -x (float)    ; *p             ; free p
    PUSH 0            FNEGV t, x      ; lugar indirecto RT_FREE p
    LOAD x.lugar                      ; (dir = p)
    SUB
    STORE t""",
  [("si", "¿no hay operador prefijo?", ["analizar powerExpression", ("fin",)], []),
   "analizar el operando e (recursivo)",
   ("si", "¿'-' o '+'?", [("si", "¿no numérico?", [("error", "operando no numérico")],
                            ["'-': int → 0 − e ; float → FNEGV"])],
    [("si", "¿'!' / 'not' / '~'?", ["validar el tipo; emitir negación lógica o NOT"],
      [("si", "¿'&'?", [("si", "¿e es lvalue?", ["↑ dirección de e; tipo Puntero(e.tipo)"], [("error", "& requiere un lvalue")])],
        [("si", "¿'*'?", [("si", "¿e es puntero?", ["↑ lugar indirecto(dir = e); lvalue"], [("error", "* requiere un puntero")])],
          ["operador free",
           ("si", "¿e es puntero?", ["emitir RT_FREE e; tipo void"], [("error", "free requiere un puntero")])])])])])])

p("powerExpression",
  "↑ tipo, lugar, codigo",
  """`a ** b` es la potencia. Se asocia a la derecha y liga más que el menos
unario (`-2**2 = -4`). La operación depende de los tipos:

| `a` | `b` | Rutina (`mate.lib`) | Resultado |
|:--|:--|:--|:--|
| `int` | `int` ≥ 0 | `IPOTV` (cuadrados sucesivos) | `int` |
| `float` | `int` | `FPOTIV` (exponente negativo: `1/x^|n|`) | `float` |
| numérico | `0.5` constante | `FSQRTV` (Herón) | `float` |
| numérico | `float` | `FPOTV` (`e^(b·ln a)`, requiere `a > 0`) | `float` |

`(dx*dx + dy*dy) ** 0.5` se traduce como raíz cuadrada.""",
  ["Operandos numéricos.", "`int ** int` con exponente constante negativo es error (el resultado no es entero)."],
  """    ; float ** 0.5
    FSQRTV t, a
    ; int ** int
    IPOTV t, a, b""",
  ["analizar postfixExpression a",
   ("si", "¿no hay '**'?", ["↑ a", ("fin",)], []),
   "analizar unaryExpression b",
   ("si", "¿numéricos?", [
       ("si", "¿b es la constante 0.5?", ["emitir FSQRTV t, a (a promovido a float)"],
        [("si", "¿a y b int?", [("si", "¿b constante negativa?", [("error", "exponente negativo en potencia entera")], ["emitir IPOTV t, a, b"])],
          [("si", "¿b int?", ["emitir FPOTIV t, a, b"], ["emitir FPOTV t, a, b"])])]),
       "↑ t"],
    [("error", "operandos de ** no numéricos")])])

p("postfixExpression",
  "↑ tipo, lugar, codigo, es_lvalue",
  """Aplica los operadores posfijos de izquierda a derecha sobre una
expresión primaria: `p->siguiente->valor` aplica `->` dos veces. Cada
operador recibe el resultado anterior como atributo heredado.""",
  [],
  "",
  ["x ← primaryExpression",
   ("cada", "postfixOperator", ["postfixOperator.base ← x", "x ← resultado del operador"]),
   "↑ x"])

p("postfixOperator",
  "↓ base; ↑ tipo, lugar, codigo, es_lvalue",
  """* `b[i]`: elemento `i` de un arreglo. Se verifica en ejecución que `0 ≤ i <
  longitud`; si no, la máquina imprime un error y se detiene, como en
  `estructuras.lib`. En una matriz, `m[i][j]` es el elemento de la fila `i` y
  columna `j` (dirección = base + 16 + (i·columnas + j)·8). `m[i]` sola no es un
  valor. En un `string`, `s[i]` es un `char`. En un puntero, `p[i]` es `*(p +
  i)` sin verificación.
* `b.c`: el campo `c` del `struct` `b`, a su desplazamiento.
* `b->c`: el campo `c` del `struct` apuntado por `b`; equivale a `(*b).c`.
* `b(args)`: llamada a la rutina `b` con la convención de la sección 3.4. Los
  argumentos se evalúan de izquierda a derecha; los que se omiten toman su
  valor por defecto. El resultado de una `func` queda en un temporal y el de un
  `proc` es `void`.""",
  ["`[]`: la base es un arreglo, una matriz, un `string` o un puntero, y el índice es entero.",
   "`.`: la base es un `struct` con ese campo. `->`: la base es un puntero a `struct` con ese campo.",
   "Llamada: la base es una rutina (no `interrupt`); número de argumentos entre obligatorios y total; cada argumento es asignable a su parámetro; el resultado de un `proc` no se usa como valor."],
  """    ; v[i]                    ; f(a, b)
    RT_INDICE t, v, i         <evaluar a, b en temporales>
    ; t = &v[i], verificado   RT_GUARDAR f_marco, TAM_f   ; solo si f es recursiva
    ; lugar indirecto (t)     MOV f_p1, a ; MOV f_p2, b
                              CALLN f
                              RT_RESTAURAR f_marco, TAM_f ; solo si f es recursiva
                              MOV t, _rt_ret""",
  [("si", "¿'[' índice ']'?", [
      ("si", "¿índice no entero?", [("error", "el índice debe ser entero")], []),
      ("si", "¿base arreglo/matriz?", ["emitir RT_INDICE (con verificación de rango)", "↑ lugar indirecto; lvalue"],
       [("si", "¿base string o puntero?", ["dirección = base + i·8 (string: +8 por el largo)"],
         [("error", "no se puede indexar este tipo")])])],
    [("si", "¿'.' o '->'?", [
        "S ← struct de la base (con '->' la base debe ser puntero)",
        ("si", "¿S tiene el campo?", ["↑ lugar = base + desplazamiento; lvalue"], [("error", "campo inexistente")])],
      ["r ← rutina de la base",
       ("si", "¿no es rutina o es interrupt?", [("error", "no se puede llamar"), ("fin",)], []),
       ("si", "¿número de argumentos inválido?", [("error", "número de argumentos")], []),
       ("cada", "argumento", ["evaluar en un temporal; validar y convertir al tipo del parámetro"]),
       "completar los argumentos omitidos con sus valores por defecto",
       ("si", "¿r es recursiva?", ["emitir RT_GUARDAR r_marco"], []),
       "copiar los argumentos al marco de r; emitir CALLN r",
       ("si", "¿r es recursiva?", ["emitir RT_RESTAURAR r_marco"], []),
       ("si", "¿func?", ["emitir MOV t, _rt_ret; ↑ tipo de retorno"], ["↑ void"])])])])

p("primaryExpression",
  "↑ tipo, lugar, codigo, es_lvalue",
  """Los operandos básicos:

* un literal: su valor constante;
* un nombre: la variable (*lvalue* directo), la constante o la rutina a la
  que se refiere;
* un constructor `T(args)`;
* `( e )`: el valor de `e` (solo agrupa);
* `new T`: reserva en el montículo un bloque del tamaño de `T` y devuelve un
  `T*`. Con `new T[n]` se reserva un arreglo dinámico de `n` elementos (con
  encabezado) y con `new T(args)` se inicializa el bloque como un constructor;
* `sizeof(x)`: el tamaño en bytes de un tipo o del tipo de una expresión. Se
  calcula en compilación y la expresión no se evalúa;
* `input([p])`: lee el valor de 64 bits del puerto de E/S `p` (0 por defecto)
  con `IN_PORT`. El tipo es `int`.""",
  ["Un nombre debe ser una variable, constante o rutina; un tipo solo es válido en `sizeof` o en un constructor.",
   "`new T[n]`: `n` es entero. `new` de un `struct` incompleto es error.",
   "`input(p)`: `p` es entero."],
  """    ; new T                  ; input(p)
    RT_NUEVO t, TAM_T        LOAD p.lugar
    ; t = dirección          IN_PORT
                             STORE t""",
  [("si", "¿literal?", ["↑ constante"],
    [("si", "¿qualifiedName?", [("si", "¿variable o constante?", ["↑ lugar directo (lvalue si es variable)"],
                                 [("si", "¿rutina?", ["↑ referencia a rutina (para la llamada)"], [("error", "nombre no utilizable como valor")])])],
      [("si", "¿'(' e ')'?", ["↑ atributos de e"],
        [("si", "¿new?", ["tam ← sizeof(T) (o n·sizeof(T) + 16)", "emitir RT_NUEVO t, tam (+ inicialización)", "↑ Puntero(T) o arreglo"],
          [("si", "¿sizeof?", ["↑ constante = tamaño en bytes (sin evaluar)"],
            [("si", "¿input?", ["emitir LOAD p; IN_PORT; STORE t", "↑ int"],
              ["analizar constructorExpression"])])])])])])])

p("constructorExpression",
  "↑ tipo = T, lugar (temporal de tamaño T), codigo",
  """`T(a1, ..., an)` crea un valor temporal del `struct T` y asigna los
argumentos a los campos en el orden en que se declararon. Los campos que no
reciben argumento quedan en cero. Por ejemplo, `Punto(1.0, 2.0)` crea el punto
con `x = 1.0` e `y = 2.0`.""",
  ["`T` es un `struct` completo.", "Hay a lo sumo tantos argumentos como campos.",
   "Cada argumento es asignable al tipo de su campo."],
  """    ; Punto(1.0, 2.0)
    MOV t+0, c_1_0
    MOV t+8, c_2_0""",
  ["T ← definedType.tipo",
   ("si", "¿T no es struct completo?", [("error", "constructor de un tipo no struct"), ("fin",)], []),
   ("si", "¿más argumentos que campos?", [("error", "demasiados argumentos para el constructor")], []),
   "t ← temporal de tamaño T",
   ("cada", "campo i", [("si", "¿hay argumento i?", ["convertir al tipo del campo; MOV t+desp_i, arg"], ["SET t+desp_i, 0"])]),
   "↑ t"])

p("sizeofOperand",
  "↑ tipo medido",
  """El operando de `sizeof`: un tipo (`sizeof(Punto2D)`, `sizeof(Nodo*)`) o una
expresión, de la que solo se usa el tipo (no se genera código para ella).""",
  [],
  "",
  [("si", "¿typeRef?", ["↑ typeRef.tipo"], ["analizar expression sin generar código", "↑ expression.tipo"])])

p("argumentList",
  "↑ lista de (tipo, lugar), codigo",
  """Evalúa los argumentos de izquierda a derecha y deja cada valor en su
propio temporal antes de la llamada. Así, un argumento que llama a otra
rutina no pisa los anteriores.""",
  [],
  "",
  [("cada", "expresión", ["analizar", "copiar a un temporal propio si su lugar puede cambiar", "agregar (tipo, lugar)"]),
   "↑ lista"])

# =====================================================================
#  8. Literales
# =====================================================================

p("literal",
  "↑ tipo, valor constante",
  """Un literal es un valor constante. No genera código: el lugar es la
constante misma o, para `float` y `string`, una etiqueta del área de datos.
`null` es la dirección 0 y se puede asignar a cualquier puntero.""",
  [],
  "",
  [("si", "¿null?", ["↑ tipo PunteroNulo, valor 0"], ["↑ atributos del literal específico"])])

p("intLiteral",
  "↑ tipo = int, valor",
  """Convierte el lexema decimal (`42`), hexadecimal (`0x2A`) o binario
(`0b101010`) a su valor entero. Se usa como inmediato (`PUSH v` o `SET d, v`).""",
  ["El valor cabe en 64 bits (< 2^64). Si es ≥ 2^63, se avisa porque como `int` con signo es negativo."],
  "    SET t, 42      ; o directamente como operando inmediato",
  ["v ← int(lexema, base 10, 16 o 2)",
   ("si", "¿v ≥ 2^64?", [("error", "literal entero fuera de rango")],
    [("si", "¿v ≥ 2^63?", [("aviso", "el literal se interpreta como negativo")], [])]),
   "↑ int, v"])

p("floatLiteral",
  "↑ tipo = float, lugar = etiqueta .DOUBLE",
  """Convierte el lexema (`3.14`, `.5`, `1.`, `2.5e-10`) al `double` IEEE 754
más cercano (redondeo al par más cercano). El compilador lo guarda una sola
vez en el área de datos con `.DOUBLE` y reusa la etiqueta si el mismo valor
aparece otra vez. La conversión la hace el compilador, no la máquina, y da el
mismo resultado que `float()` de Python.""",
  ["Si el valor desborda (`1e400`), es `inf` y se avisa. Si se redondea a 0 sin ser 0 (`1e-400`), se avisa."],
  "c_3_14: .DOUBLE 3.14       ; en el área de datos",
  ["v ← float(lexema) (IEEE 754 binario64)",
   ("si", "¿inf o subdesbordamiento a 0?", [("aviso", "el literal no es representable exactamente")], []),
   "e ← gen.constante_double(v) (reusa si ya existe)",
   "↑ float, lugar = e"])

p("charLiteral",
  "↑ tipo = char, valor",
  """Calcula el código del carácter, con escapes `\\n`, `\\t`, `\\0`, `\\\\`,
`\\'` y `\\xHH`. Es un entero entre 0 y 255.""",
  ["El literal tiene exactamente un carácter (o un escape)."],
  "    SET t, 65      ; 'A'",
  ["c ← decodificar escapes del lexema",
   ("si", "¿no es un solo carácter?", [("error", "literal de carácter inválido")], []),
   "↑ char, código"])

p("stringLiteral",
  "↑ tipo = string, lugar = etiqueta",
  """Guarda la cadena una sola vez en el área de datos, con el formato `[largo |
c0 | c1 | ...]`: una palabra por carácter. Con ese formato, `s[i]` y el
recorrido `for c in s` usan el mismo acceso indirecto que los arreglos. El
valor del literal es la dirección de la cadena.""",
  [],
  's_1:  .WORD 4, 104, 111, 108, 97      ; "hola"',
  ["texto ← decodificar escapes",
   "e ← gen.constante_cadena(texto) (reusa si ya existe)",
   "↑ string, lugar = dirección e"])

p("booleanLiteral",
  "↑ tipo = bool, valor",
  "`true` vale 1 y `false` vale 0.",
  [],
  "",
  ["↑ bool, 1 si true, 0 si false"])
