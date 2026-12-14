# Diseño de la aplicación (UML)

El diseño se presenta de lo general a lo particular: qué hace el sistema
(casos de uso), con qué piezas (componentes y clases), dónde vive cada cosa
en la RAM (mapa de memoria), cómo colaboran las piezas (secuencias) y cómo
se comportan los algoritmos (actividades y estados).

La versión detallada de los algoritmos, con trazas de direcciones reales,
está en `docs/memoria/01_diseno.md` y `docs/memoria/02_implementacion.md`.

## 1. Casos de uso

```mermaid
flowchart LR
    P(["👤 Programador DUOXC"])
    E(["👤 Estudiante / evaluador"])
    subgraph SPL["Sistema de Procesamiento del Lenguaje DUOX v1.2"]
        U1(["Escribir programa con malloc/free"])
        U2(["Compilar a ensamblador DUOX"])
        U3(["Ensamblar y enlazar memoria.lib"])
        U4(["Ejecutar en DUOS"])
        U5(["Reservar bloque"])
        U6(["Liberar bloque"])
        U7(["Detectar error de memoria"])
        U8(["Observar el montículo en el visor"])
        U9(["Correr pruebas automáticas"])
    end
    P --> U1 --> U2 --> U3 --> U4
    U4 -. incluye .-> U5
    U4 -. incluye .-> U6
    U6 -. extiende .-> U7
    U5 -. extiende .-> U7
    E --> U8
    E --> U9
    P --> U8
```

| Caso de uso | Actor | Flujo principal | Flujos alternos |
| --- | --- | --- | --- |
| Reservar bloque | Programa en ejecución | `malloc(n)` → primer ajuste → divide si sobra → devuelve puntero | Sin hueco: extiende la base. Sin espacio: devuelve `null`. |
| Liberar bloque | Programa en ejecución | `free(p)` → valida → marca libre → coalesce → lista libre | `p == null`: nada. Inválido o doble: mensaje y `HALT`. |
| Observar el montículo | Programador / evaluador | `ejecutar.py prog.asm --visor` → pestaña *Montículo (heap)* | `--heap`: mapa de texto en consola. |

## 2. Componentes del sistema

```mermaid
flowchart TB
    subgraph C1["01_preprocesador"]
        PP["pp.py / pp (FLEX)<br/>#define · #include"]
    end
    subgraph C2["02_compilador/04_yacc_generador"]
        LX["duoxc.l<br/>léxico"]
        PS["duoxc.y<br/>sintáctico"]
        SM["semantico.c<br/>tipos · sizeof · usa_heap"]
        GN["generador.c<br/>CALL dx_mm_malloc / dx_mm_free"]
        LX --> PS --> SM --> GN
    end
    subgraph C3["03_ensamblador"]
        EN["ensamblador.py"]
        LIB[("memoria.lib<br/>(fuente: memoria.asm)")]
        LIB --> EN
    end
    subgraph C4["04_cargador"]
        CG["cargador.py · ejecutar.py"]
    end
    subgraph C5["05_emulador_duos"]
        EM["emuladorDuos.py"]
        MO["monticulo.py<br/>lector del heap"]
        VI["visor.py<br/>pestaña Montículo"]
        EM --> MO --> VI
    end
    PP -->|".dx preprocesado"| LX
    GN -->|"programa.asm<br/>#include &lt;memoria&gt;"| EN
    EN -->|".hex"| CG --> EM
```

| Componente | Responsabilidad en el proyecto | Interfaz que ofrece |
| --- | --- | --- |
| `duoxc.l`, `duoxc.y` | Reconocer `malloc(...)` y `free(...)` como llamadas | Tokens y AST |
| `semantico.c` | Validar argumentos, tipo `void*`, marcar `usa_heap` | AST anotado |
| `generador.c` | Emitir llamadas al runtime, control de pila y `#include <memoria>` | `programa.asm` |
| `memoria.asm` / `memoria.lib` | Asignador dentro de la máquina | `dx_mm_malloc`, `dx_mm_free`, variables `dx_MM_*` |
| `ensamblador.py` | Enlazar y reubicar `memoria.lib` | `.hex`, `.lst`, `.sym` |
| `monticulo.py` | Reconstruir los bloques a partir de la RAM | `analizar`, `resumen`, `mapa_texto` |
| `visor.py` | Dibujar el montículo paso a paso | Pestaña *Montículo (heap)* |

## 3. Diagrama de clases

`memoria.lib` está escrita en ensamblador, así que sus "clases" son
conceptuales: un módulo con estado global y operaciones. `Bloque` sí existe
como clase en `monticulo.py`.

```mermaid
classDiagram
    direction LR
    class GestorMonticulo {
        <<memoria.lib>>
        +dx_MM_BASE : palabra = 0xF000
        +dx_MM_LIBRE : palabra = 0
        +dx_MM_SIZE : palabra
        +dx_MM_STACK : palabra
        +dx_MM_RES : palabra
        +dx_MM_ARG : palabra
        +dx_MM_STATUS : 0..3
        +dx_MM_OP / OP_DIR / OP_PAL
        +dx_mm_malloc()
        +dx_mm_free()
        -dx_mm_insertar_libre(q)
        -dx_mm_quitar_libre(q)
    }
    class Bloque {
        <<monticulo.py>>
        +dir : int
        +tam_palabras : int
        +usado : bool
        +header : int
        +footer : int
        +next_libre : int
        +prev_libre : int
        +fin() int
        +payload() int
        +payload_palabras() int
        +estado() str
    }
    class GeneradorCodigo {
        <<generador.c>>
        +gen_expr(AST_CALL malloc)
        +gen_expr(AST_CALL free)
        +prologo_funcion()
        +emitir_include_memoria()
    }
    class AnalizadorSemantico {
        <<semantico.c>>
        +usa_heap : bool
        +revisar_llamada(malloc, free)
        +compatible(void*, T*)
    }
    class LectorMonticulo {
        <<monticulo.py>>
        +analizar(ram, base, tope) list~Bloque~
        +resumen(bloques) dict
        +mapa_texto(bloques) str
    }
    class Visor {
        <<visor.py>>
        -_actualizar_monticulo()
        -_dibujar_monticulo()
    }
    AnalizadorSemantico --> GeneradorCodigo : AST anotado
    GeneradorCodigo ..> GestorMonticulo : emite CALL
    GestorMonticulo "1" *-- "0..*" Bloque : administra
    LectorMonticulo ..> Bloque : crea
    Visor --> LectorMonticulo : usa
```

## 4. Mapa de memoria y formato de bloque

```mermaid
flowchart TB
    subgraph RAM["RAM de DUOS (64 KiB)"]
        direction TB
        A["0x0000–0x00FF · vectores de interrupción"]
        B["0x0100–0x0FFF · mini-SO"]
        C["0x1000 · código + datos del programa"]
        D["bibliotecas enlazadas (memoria.lib, fpu.lib…)"]
        E["__FIN_IMAGEN · pila de marcos dx_SPS ↑ crece hacia arriba"]
        F["zona libre (guarda ≥ 256 B)"]
        G["dx_MM_BASE · montículo ↓ crece hacia abajo"]
        H["0xF000 · tope del montículo"]
        I["0xF000–0xFFFF · pilas del sistema (2 núcleos)"]
        A --> B --> C --> D --> E --> F --> G --> H --> I
    end
```

Formato de un bloque de `t` palabras (todas de 64 bits):

| Desplazamiento | Bloque ocupado | Bloque libre |
| --- | --- | --- |
| `+0` | cabecera `(t << 1) \| 1` | cabecera `(t << 1) \| 0` |
| `+8` | payload[0] ← puntero devuelto | `next` (siguiente libre) |
| `+16` | payload[1] | `prev` (libre anterior) |
| … | … | … |
| `+8·(t−1)` | pie = cabecera | pie = cabecera |

Reglas: `t ≥ 4` (32 bytes); payload = `t − 2` palabras;
`malloc(n)` usa `t = max(4, ⌈n/8⌉ + 2)`.

## 5. Secuencia: de `malloc` en DUOXC a la RAM

```mermaid
sequenceDiagram
    autonumber
    actor U as Programador
    participant CC as duoxc_compiler
    participant AS as ensamblador.py
    participant CPU as DUOS
    participant MM as memoria.lib
    participant R as RAM
    U->>CC: int* v = malloc(5 * sizeof(int));
    CC->>CC: semántico: 1 argumento entero → void*, usa_heap = true
    CC-->>AS: STORE dx_MM_SIZE · LOAD dx_SPS · STORE dx_MM_STACK · CALL dx_mm_malloc · #include <memoria>
    AS->>AS: enlaza y reubica memoria.lib
    AS-->>CPU: programa.hex
    CPU->>MM: CALL dx_mm_malloc (dx_MM_SIZE = 40)
    MM->>R: recorre la lista libre desde dx_MM_LIBRE
    alt hay un bloque libre suficiente
        MM->>R: lo quita de la lista y lo divide si sobran ≥ 4 palabras
    else no hay
        MM->>MM: nueva_base = dx_MM_BASE − 8·t
        alt nueva_base ≥ dx_MM_STACK + 256
            MM->>R: dx_MM_BASE = nueva_base
        else colisión con la pila
            MM-->>CPU: dx_MM_RES = 0, dx_MM_STATUS = 1
        end
    end
    MM->>R: escribe cabecera y pie (bit ocupado = 1)
    MM-->>CPU: RET con dx_MM_RES = bloque + 8
    CPU->>R: guarda el puntero en v
```

## 6. Secuencia: `free` con coalescencia

```mermaid
sequenceDiagram
    autonumber
    participant CPU as Programa
    participant MM as dx_mm_free
    participant R as RAM
    CPU->>MM: dx_MM_ARG = p · CALL dx_mm_free
    MM->>MM: p == 0 → fin (estado 0)
    MM->>MM: ¿alineado a 8 y B = p − 8 ≥ dx_MM_BASE?
    MM->>R: lee cabecera y pie de B
    alt bit ocupado = 0
        MM-->>CPU: estado 3 (doble free)
    else pie ≠ cabecera o tamaño fuera de rango
        MM-->>CPU: estado 2 (puntero inválido)
    else válido
        MM->>R: marca B libre
        MM->>R: ¿vecino izquierdo libre? (lee MEM[B − 8])
        MM->>R: quitar_libre(vecino) y fusionar
        MM->>R: ¿vecino derecho libre? (lee MEM[B + 8·t])
        MM->>R: quitar_libre(vecino) y fusionar
        alt el bloque fusionado empieza en dx_MM_BASE
            MM->>R: dx_MM_BASE sube (la memoria vuelve a la zona libre)
        else
            MM->>R: insertar_libre(B) al inicio de la lista
        end
        MM-->>CPU: estado 0
    end
    CPU->>CPU: generador.c: si estado ≠ 0 → "[Error] free: puntero invalido o doble free" y HALT
```

## 7. Actividad: `malloc(bytes)`

```mermaid
flowchart TD
    A(["malloc(bytes)"]) --> B{"bytes < 0?"}
    B -- sí --> X["estado = 1 · devolver null"]
    B -- no --> C["palabras = ⌈bytes / 8⌉ (mín. 1)<br/>t = max(4, palabras + 2)"]
    C --> D["cur = dx_MM_LIBRE"]
    D --> E{"cur == 0?"}
    E -- no --> F{"tamaño(cur) ≥ t?"}
    F -- no --> G["cur = cur.next"] --> E
    F -- sí --> H["quitar cur de la lista"]
    H --> I{"tamaño(cur) − t ≥ 4?"}
    I -- sí --> J["dividir: ocupado [cur, t] + libre [cur + 8t, resto]<br/>insertar el resto en la lista"]
    I -- no --> K["usar el bloque completo"]
    J --> L["cabecera = pie = (t << 1) | 1"]
    K --> L
    L --> M(["devolver cur + 8"])
    E -- sí --> N["nueva = dx_MM_BASE − 8t"]
    N --> O{"nueva ≥ dx_MM_STACK + 256?"}
    O -- no --> X
    O -- sí --> P["dx_MM_BASE = nueva"] --> L
    X --> Z(["fin"])
    M --> Z
```

## 8. Actividad: `free(p)`

```mermaid
flowchart TD
    A(["free(p)"]) --> B{"p == 0?"}
    B -- sí --> Z(["fin · estado 0"])
    B -- no --> C{"p alineado a 8<br/>y p − 8 ≥ dx_MM_BASE?"}
    C -- no --> INV["estado = 2"]
    C -- sí --> D["leer cabecera de B = p − 8"]
    D --> E{"bit ocupado == 1?"}
    E -- no --> DOB["estado = 3"]
    E -- sí --> F{"t ≥ 4, B + 8t ≤ 0xF000<br/>y pie == cabecera?"}
    F -- no --> INV
    F -- sí --> G["marcar libre"]
    G --> H{"¿vecino izquierdo libre?"}
    H -- sí --> H2["quitarlo de la lista · B = inicio vecino · t += t_vecino"] --> I
    H -- no --> I{"¿vecino derecho libre?"}
    I -- sí --> I2["quitarlo de la lista · t += t_vecino"] --> J
    I -- no --> J["escribir cabecera y pie del bloque fusionado"]
    J --> K{"B == dx_MM_BASE?"}
    K -- sí --> L["dx_MM_BASE = B + 8t"] --> Z2(["fin · estado 0"])
    K -- no --> M["insertar B al inicio de la lista libre"] --> Z2
    INV --> Z3(["fin con error"])
    DOB --> Z3
```

## 9. Estados de un bloque

```mermaid
stateDiagram-v2
    [*] --> Ocupado : malloc extiende la base
    Ocupado --> Libre : free (válido)
    Libre --> Ocupado : malloc (primer ajuste, sin dividir)
    Libre --> Dividido : malloc con sobrante ≥ 4 palabras
    Dividido --> Ocupado : parte baja
    Dividido --> Libre : resto (vuelve a la lista)
    Libre --> Fusionado : free de un vecino
    Fusionado --> Libre : un solo bloque más grande
    Libre --> Devuelto : queda en la base
    Devuelto --> [*] : dx_MM_BASE sube
    Ocupado --> Ocupado : free inválido / doble free (sin cambios)
```

## 10. Correspondencia entre diseño y código

| Elemento del diseño | Archivo y símbolo |
| --- | --- |
| Primer ajuste | `memoria.asm`: `mm_buscar`, `mm_bucle` |
| División | `memoria.asm`: rama de `dx_mm_malloc` con resto ≥ `DXMM_MIN_PAL` |
| Extensión de la base y guarda | `memoria.asm`: comparación con `dx_MM_STACK + DXMM_GUARDA` |
| Coalescencia | `memoria.asm`: `mm_sin_izq`, `mm_sin_der` |
| Lista doblemente enlazada | `dx_mm_insertar_libre`, `dx_mm_quitar_libre` |
| Validación semántica | `semantico.c`, líneas ~247–270 |
| Emisión de llamadas | `generador.c`, líneas ~650–690 |
| Control pila–montículo en el prólogo | `generador.c`, bloque `if (G_EST->usa_heap)` del prólogo |
| Lectura del montículo | `05_emulador_duos/monticulo.py`: `analizar` |
| Visualización | `05_emulador_duos/visor.py`: `_actualizar_monticulo`, `_dibujar_monticulo` |
