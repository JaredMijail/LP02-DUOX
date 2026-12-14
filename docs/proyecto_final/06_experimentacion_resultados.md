# Experimentación y análisis de resultados

## 1. Metodología

La gestión de memoria se probó en dos niveles complementarios.

| Nivel | Qué prueba | Escenarios | Responsable |
| --- | --- | --- | --- |
| **Integración** (cadena completa) | Que un programa `.dx` con `malloc`/`free` pase por preprocesador → compilador YACC → ensamblador → cargador → DUOS y dé el resultado correcto | I1, I2, I3 | Sebastián Rodríguez (Linux, con `duoxc_compiler`) |
| **Asignador** (`memoria.lib`) | Que el algoritmo haga lo que dice el diseño: direcciones exactas, división, coalescencia, errores, límites y costo | E1–E4 y experimento 5 | Sara Ospina (Windows, `correr_escenarios.py`) |

Para cada escenario se documentan el objetivo, la entrada, el resultado
esperado (calculado a mano con las reglas del documento 03), el resultado
obtenido en el emulador y el análisis.

**Instrumentación.** `correr_escenarios.py` ensambla cada programa con
`memoria.lib`, lo ejecuta instrucción por instrucción y, cada vez que el
contador de programa llega a una etiqueta `foto_N`, lee el montículo con
`monticulo.py` (el mismo lector que usa el visor). La salida de cada
programa se compara automáticamente con la esperada. Los programas de los
escenarios E1–E4 usan la misma secuencia de llamada que emite `generador.c`
(`dx_MM_SIZE`, `dx_MM_STACK = dx_SPS`, `CALL dx_mm_malloc`), así que ejercitan
el mismo código que un programa compilado.

**Métricas.**

- *Instrucciones ejecutadas* hasta `HALT` (el emulador las cuenta).
- *Fragmentación externa* = 1 − mayor hueco / total libre.
- *Estado* devuelto por el asignador: 0 OK, 1 sin memoria, 2 inválido,
  3 doble free.

**Reproducción.**

```bash
python3 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py
python3 04_cargador/ejecutar.py 06_pruebas_e_integracion/proyecto_memoria/escenario3_fragmentacion.asm --visor
```

Los resultados completos (salida y todas las fotos del montículo) quedan en
`06_pruebas_e_integracion/proyecto_memoria/resultados/`.

## 2. Resumen de resultados

| Escenario | Qué evalúa | Esperado | Obtenido | Instrucciones |
| --- | --- | --- | --- | ---: |
| I1 Euclides con `malloc` | Cadena completa, `#DEFINE`, `malloc`/`free` en `main` | `MCD … 21` | `21` ✔ | 2 061 |
| I2 Fibonacci + matriz | Arreglo estático alimentado desde el montículo | 13 términos y traza 5 | ✔ (con fuga detectada) | 10 669 |
| I3 `prueba6_memoria_dinamica` | Arreglo dinámico, `free(null)`, lista con `struct` | `11,22,33` y `7 -> 9` | ✔ | 2 665 |
| E1 Arreglo dinámico | Reserva, uso, `free`, `free(null)` | `v` en `0xEFD0`, suma 165, montículo vacío | ✔ | 1 723 |
| E2 Lista enlazada | Inserción, borrado, reutilización del hueco | El nodo 99 ocupa el hueco del 30 (`0xEFA8`) | ✔ | 4 931 |
| E3 Fragmentación | División y coalescencia | `malloc(128)` cabe sin mover la base | ✔ | 5 899 |
| E4 Errores y límites | Doble free, inválidos, `null`, agotamiento | Códigos 1/2/3 y la guarda respetada | ✔ (con un hallazgo) | 16 711 |
| Exp. 5 Rendimiento | Costo de `malloc`/`free` | O(n) y O(1) | 96 + 27·n y constante ✔ | — |

---

## 3. Escenarios de integración (compilador YACC)

Ejecutados por Sebastián Rodríguez desde la raíz del repositorio:

```bash
python3 01_preprocesador/preprocesadorScript.py <programa>.dx    # -> output.asm
./02_compilador/04_yacc_generador/duoxc_compiler output.asm
python3 04_cargador/ejecutar.py output.asm            # consola
python3 04_cargador/ejecutar.py output.asm --visor    # visor
```

### 3.1 I1 · Euclides con el primer operando en el montículo (`prueba1_euclides.dx`)

```c
#DEFINE NUMB 105
#DEFINE NUMA 252
func euclides_mcd(int a, int b) : int { … }
proc main() {
    int* v = malloc(1 * sizeof(int));
    v[0] = NUMA;
    int mcd = euclides_mcd(v[0], NUMB);
    println("MCD de 252 y 105:");  print(mcd);
    free(v);
}
```

**Esperado:** `malloc(8)` → 1 palabra de payload → bloque mínimo de 4
palabras (32 B) en `0xEFE0`; salida `21`.

![I1 · salida en consola](img/sebastian_p1_consola.png)

![I1 · al salir de malloc: un bloque ocupado de 4 palabras en 0xEFE0](img/sebastian_p1_malloc.png)

![I1 · durante free(v): el bloque ya está marcado libre y el asignador revisa sus vecinos](img/sebastian_p1_free.png)

**Análisis.** El preprocesador sustituye las macros, el compilador emite la
llamada a `dx_mm_malloc` y enlaza `memoria.lib` (4 112 bytes en `0x2999`). El
bloque queda donde predice el cálculo (`0xEFE0`, payload `0xEFE8`). El valor
guardado en el montículo llega correctamente a la función. En `free(v)` el
bloque se marca libre y, como está en la base, al terminar la base vuelve a
`0xF000`. Esto prueba la integración de las cinco etapas.

### 3.2 I2 · Fibonacci y matriz (`prueba5_arreglos_matrices.dx`)

```c
int* v = malloc(2 * sizeof(int));
v[0] = 0;  v[1] = 1;
array int fib[NUMFIBO];  fib[0] = v[0];  fib[1] = v[1];
…   // 13 términos y traza de una matriz 2x2; NO hay free(v)
```

![I2 · salida en consola](img/sebastian_p2_consola.png)

![I2 · montículo con el bloque de 2 palabras](img/sebastian_p2_visor_malloc.png)

![I2 · al terminar el bloque sigue ocupado](img/sebastian_p2_fin_sin_free.png)

**Análisis.** La salida es correcta (`0 1 1 2 3 5 8 13 21 34 55 89 144` y
traza `5`). Al terminar, el visor muestra el bloque **todavía ocupado**: el
programa no llama a `free(v)`. Es una **fuga de memoria**. No produce un
error, porque la gestión es manual, pero la herramienta la hace visible. Es
exactamente el tipo de defecto que el visor permite enseñar.

### 3.3 I3 · Arreglo dinámico y lista enlazada (`prueba6_memoria_dinamica.dx`)

```c
int* v = malloc(3 * sizeof(int));  v[0] = 11; v[1] = 22; v[2] = 33;
println(v[0], ",", v[1], ",", v[2]);
free(v);  free(null);
Nodo* a = malloc(sizeof(Nodo));  Nodo* b = malloc(sizeof(Nodo));
a->valor = 7; a->sig = b; b->valor = 9; b->sig = null;
println(a->valor, " -> ", a->sig->valor);
free(b);  free(a);
```

![I3 · salida en consola](img/sebastian_p3_consola.png)

![I3 · durante free(b): b ya está marcado libre (verde) y a sigue ocupado (rojo)](img/sebastian_p3_dos_bloques.png)

![I3 · al terminar: montículo vacío](img/sebastian_p3_free_b.png)

**Análisis.** Coincide con `pruebas/esperado/prueba6_memoria_dinamica.txt`
(`11,22,33` y `7 -> 9`). `sizeof(Nodo)` = 16 B → bloques de 4 palabras
(`a` en `0xEFE0`, `b` en `0xEFC0`). La primera captura está tomada en medio
de `free(b)` (instrucción 2 423, dentro de `mm_sin_der`): `b` ya figura como
libre y el asignador está revisando su vecino derecho. Como `b` está en la
base, al terminar `free(b)` la base sube a `0xEFE0`; luego `free(a)` la
devuelve a `0xF000` y el visor muestra "montículo vacío". `free(null)` no
produce error.

---

## 4. Escenarios del asignador

Las direcciones dependen solo del orden de las operaciones, porque el
montículo empieza siempre en `0xF000`. Recordatorio: `malloc(n)` ocupa
`t = max(4, ⌈n/8⌉ + 2)` palabras.

### 4.1 E1 · Arreglo dinámico de 5 enteros

**Objetivo.** Verificar la reserva, la escritura y la lectura por índice,
`free` y `free(null)`.

**Esperado.** `malloc(40)`: 5 palabras de payload, `t = 7` (56 B); base
`0xF000 − 56 = 0xEFC8`; puntero `0xEFD0`. `v = 11 22 33 44 55`, suma 165.

**Obtenido** (`resultados/escenario1_arreglo_dinamico.txt`):

```text
malloc(40) -> v = 0xEFD0
v = 11 22 33 44 55
suma = 165
free(v) -> estado 0
free(null) -> estado 0
base del monticulo = 0xF000
```

| Foto | Base | Bloques | Detalle |
| --- | --- | --- | --- |
| foto_1 (tras llenar) | `0xEFC8` | 1 ocupado de 7 palabras | payload 40 B en `0xEFD0` |
| foto_2 (tras `free`) | `0xF000` | 0 | el bloque estaba en la base: se devuelve |

**Análisis.** Las direcciones coinciden con el cálculo a mano. Como el único
bloque está en la base, `free` no lo mete en la lista libre: sube la base y
el montículo queda vacío (no hay fuga). Desperdicio interno: 16 B de
cabecera y pie sobre 40 B útiles (28,6 %).

### 4.2 E2 · Lista enlazada: borrar y reutilizar

**Objetivo.** Comprobar que un hueco dejado en medio de una estructura se
reutiliza (primer ajuste) y que liberar toda la lista no deja fugas.

**Entrada.** Inserta 10, 20, 30, 40, 50 al inicio (nodos de 16 B → 4
palabras), borra el 30, inserta 99 y libera todo.

**Obtenido:**

```text
lista inicial:  50 40 30 20 10
free(nodo 30) en 0xEFA8 -> estado 0
sin el 30:      50 40 20 10
malloc(16) para el 99 -> 0xEFA8 (reutiliza el hueco del 30)
con el 99:      99 50 40 20 10
liberar todo -> errores 0, base del monticulo = 0xF000
```

| Foto | Base | Ocupados | Libres | Lista libre |
| --- | --- | ---: | ---: | --- |
| foto_1 (5 nodos) | `0xEF60` | 5 | 0 | vacía |
| foto_2 (sin el 30) | `0xEF60` | 4 | 1 (`0xEFA0`, 4 pal.) | `0xEFA0` |
| foto_3 (con el 99) | `0xEF60` | 5 | 0 | vacía |
| foto_4 (todo libre) | `0xF000` | 0 | 0 | vacía |

**Análisis.** El nodo 99 recibe **exactamente** la dirección del nodo 30
(`0xEFA8`) y la base no se mueve entre foto_2 y foto_3: la memoria liberada se
reutiliza. Esto es justo lo que la v1.1 no podía hacer (su `free` era un
`RET`). Al recorrer la lista liberando cada nodo, la coalescencia y el
retorno de la base dejan el montículo vacío y sin errores.

### 4.3 E3 · Fragmentación, división y coalescencia

**Objetivo.** Medir la fragmentación externa y comprobar que la coalescencia
permite atender un pedido más grande que cualquier hueco individual.

**Entrada.** `a=malloc(32)`, `b=malloc(64)`, `c=malloc(32)`, `d=malloc(64)`,
`e=malloc(32)`; `free(b)`, `free(d)`; `x=malloc(16)`; `free(c)`;
`y=malloc(128)`; liberar todo.

**Esperado (a mano).** Tamaños: 32 B → 6 pal., 64 B → 10 pal., 16 B → 4 pal.,
128 B → 18 pal.

| Paso | Cálculo |
| --- | --- |
| Reservas | `a 0xEFD0` · `b 0xEF80` · `c 0xEF50` · `d 0xEF00` · `e 0xEED0` (base) |
| `free(b)`, `free(d)` | Dos huecos de 10 pal. separados por `c`. Libre 128 B, mayor 64 B → **50 %** |
| `x = malloc(16)` | Cabeza de la lista = `d` (10 pal.); sobran 6 ≥ 4 → se divide: `x` en `0xEF00` y resto libre de 6 pal. en `0xEF20` |
| `free(c)` | Vecino izquierdo (resto de `d`) libre y vecino derecho (`b`) libre → 6 + 6 + 10 = **22 pal.** en `0xEF20` |
| `y = malloc(128)` | 18 ≤ 22 → se divide: `y` en `0xEF20` (puntero `0xEF28`), resto de 4 pal. La base **no cambia** |

**Obtenido** (salida y fotos de `resultados/escenario3_fragmentacion.txt`):

| Foto | Ocupados | Libres | Libre total | Mayor hueco | Fragmentación |
| --- | ---: | ---: | ---: | ---: | ---: |
| foto_1 · 5 reservas | 5 | 0 | 0 B | 0 B | 0,0 % |
| foto_2 · `free(b)`, `free(d)` | 3 | 2 | 128 B | 64 B | **50,0 %** |
| foto_3 · `malloc(16)` divide `d` | 4 | 2 | 96 B | 64 B | 33,3 % |
| foto_4 · `free(c)` fusiona | 3 | 1 | 160 B | 160 B | **0,0 %** |
| foto_5 · `malloc(128)` | 4 | 1 | 16 B | 16 B | 0,0 % |
| foto_6 · todo libre | 0 | 0 | 0 B | 0 B | 0,0 % |

```text
foto_4: base=0xEED0  lista_libre=0xEF20
Dir      Fin      Estado   Palabras  Payload
0xEED0  0xEF00  ocupado        6 0xEED8      <- e
0xEF00  0xEF20  ocupado        4 0xEF08      <- x
0xEF20  0xEFD0  libre         22 0xEF28      <- resto de d + c + b fusionados
0xEFD0  0xF000  ocupado        6 0xEFD8      <- a
```

```mermaid
xychart-beta
    title "E3: fragmentación externa en cada foto (%)"
    x-axis ["foto_1", "foto_2", "foto_3", "foto_4", "foto_5", "foto_6"]
    y-axis "fragmentación %" 0 --> 60
    bar [0, 50, 33.3, 0, 0, 0]
```

**Análisis.**

- Todas las direcciones coinciden con el cálculo a mano, incluido el orden
  LIFO de la lista libre (la cabeza era `d`, el último liberado).
- La **división** evita desperdiciar 48 B: `malloc(16)` usa solo 4 de las 10
  palabras del hueco.
- La **coalescencia** junta tres trozos (6 + 6 + 10 palabras) en uno de 22.
  Gracias a eso `malloc(128)`, que no cabía en ningún hueco de 64 B, se
  atiende **sin bajar la base** (sigue en `0xEED0`). Sin coalescencia habría
  tenido que crecer 144 B más.
- La fragmentación sube a 50 % cuando se liberan bloques no contiguos y vuelve
  a 0 % en cuanto se libera el bloque que los separa.

### 4.4 E4 · Errores y límites

**Objetivo.** Comprobar que el asignador rechaza las operaciones inválidas sin
dañar el montículo y que nunca invade la pila.

**Obtenido:**

```text
malloc(24) -> 0xEFE0, estado 0
malloc(24) -> 0xEFB8, estado 0
free(p)          -> estado 0
free(p) otra vez -> estado 3
free(q + 8)      -> estado 3
free(q)          -> estado 0
free(q) otra vez -> estado 2
base = 0xF000
free(12345)      -> estado 2
free(0x2000)     -> estado 2
malloc(-8) -> null, estado 1
malloc(60000) -> null, estado 1
base sin cambios = 0xF000
bloques de 1024 B reservados = 45
ultimo malloc(1024) -> null, estado 1
fin de la pila (dx_SPS) = 0x3740, base del monticulo = 0x3930
separacion pila-monticulo = 496 bytes
liberar los bloques -> errores 0, base final = 0xF000
```

| Caso | Esperado | Obtenido | Resultado |
| --- | --- | --- | --- |
| Doble `free` de un bloque dentro del montículo | 3 | 3 | ✔ |
| `free(q + 8)` (no es inicio de bloque) | 2 | **3** | ⚠ hallazgo |
| Doble `free` del bloque de la base | error | 2 | ✔ (ver análisis) |
| `free(12345)` (no alineado) | 2 | 2 | ✔ |
| `free(0x2000)` (fuera del montículo) | 2 | 2 | ✔ |
| `malloc(-8)` | `null`, 1 | `null`, 1 | ✔ |
| `malloc(60000)` | `null`, 1, base intacta | ✔ | ✔ |
| Agotamiento con bloques de 1 KiB | parar antes de `dx_SPS + 256` | 45 bloques; separación 496 B ≥ 256 | ✔ |
| Montículo íntegro tras los errores | sin cambios | foto_1 vacía; al final 0 errores y base `0xF000` | ✔ |

**Análisis.**

- **Agotamiento.** La imagen del programa termina en `0x3740`. Caben 45 bloques
  de 1 040 B (1 024 + cabecera y pie), con la base en `0x3930`. El bloque 46
  necesitaría bajar la base a `0x3520`, por debajo de `0x3740 + 256`, así que
  `malloc` devuelve `null` sin tocar nada. El montículo usó 46 080 B útiles de
  46 800 B (98,5 %): la sobrecarga de metadatos con bloques grandes es del
  1,5 %.
- **Doble `free` del bloque de la base.** Al liberar `q` (que estaba en la base
  y además se fusionó con `p`, ya libre), la memoria se devuelve y la base sube
  a `0xF000`. El segundo `free(q)` cae por debajo de la base y se reporta como
  inválido (2) en vez de doble (3). El error se detecta igual.
- **Hallazgo.** `free(q + 8)` debería devolver 2 (puntero inválido), pero
  devuelve 3 (doble `free`). La causa está en `dx_mm_free`: revisa el bit de
  ocupado **antes** de validar el tamaño y el pie. Como `MEM[q]` es un dato del
  usuario con bit 0 en 0, se interpreta como "bloque libre". El pseudocódigo de
  `docs/memoria/02_implementacion.md` (§6) tiene el orden correcto; la
  implementación no lo sigue. **Impacto:** bajo. El programa compilado se
  detiene igual, porque `generador.c` trata 2 y 3 como error, y el montículo no
  se modifica. **Corrección propuesta:** mover el bloque
  `LOAD dx_MM_USED … JZ mm_free_doble` después de la comprobación del pie.

---

## 5. Experimento 5 · Costo de `malloc` y `free`

**Objetivo.** Verificar experimentalmente la complejidad del diseño:
`malloc` O(n) en el número de bloques libres y `free` O(1).

**Diseño.** Para n = 0, 1, 2, 4, …, 64 se construye un montículo con n huecos
libres de 16 B separados por bloques ocupados (para que no se fusionen) y se
cuentan las instrucciones DUOS ejecutadas dentro de una única llamada:

- **Caso A (peor caso):** `malloc(64)`, que no cabe en ningún hueco; recorre
  toda la lista y luego extiende la base.
- **Caso B (mejor caso):** `malloc(16)`, que cabe en el primer hueco.

**Resultados** (`resultados/experimento5_rendimiento.txt`):

| Huecos en la lista | `malloc` A | `free` A | `malloc` B | `free` B |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 96 | 142 | — | — |
| 1 | 123 | 151 | 131 | 182 |
| 2 | 150 | 151 | 141 | 201 |
| 4 | 204 | 151 | 141 | 201 |
| 8 | 312 | 151 | 141 | 201 |
| 16 | 528 | 151 | 141 | 201 |
| 24 | 744 | 151 | 141 | 201 |
| 32 | 960 | 151 | 141 | 201 |
| 40 | 1 176 | 151 | 141 | 201 |
| 48 | 1 392 | 151 | 141 | 201 |
| 56 | 1 608 | 151 | 141 | 201 |
| 64 | 1 824 | 151 | 141 | 201 |

```mermaid
xychart-beta
    title "Instrucciones por llamada según el número de huecos (cada 8)"
    x-axis "huecos en la lista libre" [0, 8, 16, 24, 32, 40, 48, 56, 64]
    y-axis "instrucciones DUOS" 0 --> 1900
    line [96, 312, 528, 744, 960, 1176, 1392, 1608, 1824]
    line [96, 141, 141, 141, 141, 141, 141, 141, 141]
    line [142, 201, 201, 201, 201, 201, 201, 201, 201]
```

*Rojo: `malloc` en el peor caso (recta 96 + 27·n). Azul: `malloc` en el
mejor caso. Verde: `free` con coalescencia. El punto n = 0 del mejor caso y
de `free` corresponde al caso A (no hay huecos).*

**Análisis.**

- El peor caso se ajusta **exactamente** a la recta
  `instrucciones = 96 + 27·n`: cada bloque libre que no sirve cuesta 27
  instrucciones (leer la cabecera, comparar y seguir el `next`). Es la
  complejidad O(n) del primer ajuste prevista en el diseño.
- El mejor caso y `free` son constantes (131–141 y 142–201 instrucciones)
  sin importar el largo de la lista: la lista doblemente enlazada permite
  quitar un bloque en O(1) y el pie permite encontrar al vecino izquierdo en
  O(1). La diferencia entre 151 y 201 en `free` es el trabajo de fusionar con
  un vecino libre.
- Con 64 huecos un `malloc` cuesta unas 1 800 instrucciones. En los programas
  de prueba la lista rara vez pasa de unos pocos bloques, así que el primer
  ajuste es suficiente. Si un programa generara cientos de huecos pequeños,
  la mejora natural serían las **listas segregadas** por tamaño
  (documento 01, §4.3).

---

## 6. Conclusiones

1. **Correctitud.** Los 7 escenarios dieron el resultado esperado. En los del
   asignador, las direcciones calculadas a mano coinciden byte a byte con las
   del emulador.
2. **Reutilización.** A diferencia de la v1.1, la memoria liberada se vuelve a
   usar (E2: mismo hueco; E3: la base no crece).
3. **Fragmentación controlada.** La coalescencia inmediata devuelve la
   fragmentación externa a 0 % en cuanto se liberan los bloques intermedios
   (E3), y el retorno de la base deja el montículo vacío al final de todos los
   escenarios.
4. **Seguridad.** Los errores se detectan sin dañar el montículo, y el
   montículo nunca invade la pila (E4: guarda de 256 B respetada).
5. **Costo.** `malloc` = 96 + 27·n instrucciones en el peor caso; `free`,
   constante. Coincide con el análisis teórico.
6. **Herramienta didáctica.** El visor permitió ver una fuga real (I2) y la
   fusión de bloques (I3) sin instrumentar el programa.
7. **Hallazgo.** Un puntero interior pasado a `free` se clasifica como doble
   `free` en lugar de inválido. Tiene impacto bajo y una corrección de una
   línea, que queda propuesta.
