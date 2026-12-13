# Diseño de la gestión de memoria dinámica

## 1. Objetivo

Dotar al lenguaje DUOXC del compilador YACC de memoria dinámica **manual**,
reutilizable y verificable:

```c
int* v = malloc(n * sizeof(int));
free(v);
```

La solución debe:

1. reservar y liberar bloques de tamaño variable;
2. reutilizar memoria liberada;
3. reducir la fragmentación externa;
4. detectar errores básicos (`free` inválido, doble `free`, falta de memoria);
5. no invadir la pila de marcos;
6. permitir que el visor muestre el estado real del montículo.

## 2. Modelo de memoria de DUOS

```mermaid
flowchart TB
    subgraph RAM["RAM de 64 KB"]
        V["0x0000 · vectores e interrupciones"]
        OS["0x0100 · mini-SO"]
        P["0x1000 · código + datos + bibliotecas"]
        S["__FIN_IMAGEN · pila de marcos ↑"]
        H["montículo ↓ · malloc/free"]
        T["0xF000 · tope del montículo"]
        CPU["0xF000-0xFFFF · pila del sistema/CPU"]
    end
    V --> OS --> P --> S --> H --> T --> CPU
```

La pila de marcos (`dx_SPS`) crece hacia direcciones mayores. El montículo
(`dx_MM_BASE`) crece hacia direcciones menores desde `0xF000`. Entre ambos se
mantiene una zona de guarda de 256 bytes.

## 3. Componentes

```mermaid
flowchart LR
    DX["Programa .dx<br/>malloc(bytes) · free(p)"] --> SEM["semantico.c"]
    SEM --> GEN["generador.c"]
    GEN --> ASM["programa.asm<br/>#include &lt;memoria&gt;"]
    ASM --> ENS["ensamblador.py"]
    LIB["memoria.asm<br/>memoria.lib"] --> ENS
    ENS --> HEX[".hex"]
    HEX --> EMU["emulador DUOS"]
    EMU --> VIS["visor Tkinter"]
    EMU --> PAR["monticulo.py"]
    PAR --> VIS
```

| Componente | Responsabilidad |
| --- | --- |
| `duoxc.l`, `duoxc.y` | Reconocer `malloc(...)` y `free(...)` como llamadas normales. |
| `semantico.c` | Validar argumentos, asignar `void*` a punteros y marcar `usa_heap`. |
| `generador.c` | Emitir la llamada a `dx_mm_malloc` / `dx_mm_free` y `#include <memoria>`. |
| `memoria.asm` | Implementar el asignador dentro de la máquina. |
| `monticulo.py` | Interpretar la RAM y reconstruir los bloques. |
| `visor.py` | Mostrar la barra, la tabla y las estadísticas del heap. |

## 4. UML de clases

```mermaid
classDiagram
    class GestorMonticulo {
        +dx_MM_BASE
        +dx_MM_LIBRE
        +dx_MM_SIZE
        +dx_MM_STACK
        +dx_MM_RES
        +dx_MM_ARG
        +dx_MM_STATUS
        +dx_mm_malloc()
        +dx_mm_free()
        +insertar_libre(q)
        +quitar_libre(q)
    }
    class Bloque {
        +int dir
        +int tam_palabras
        +bool usado
        +int header
        +int footer
        +int next_libre
        +int prev_libre
        +fin()
        +payload()
    }
    class Compilador {
        +analizar_malloc()
        +analizar_free()
        +generar_llamada()
    }
    class VisorMonticulo {
        +analizar(ram, base)
        +resumen(bloques)
        +mapa_texto(bloques)
        +dibujar()
    }
    Compilador --> GestorMonticulo : genera llamadas
    GestorMonticulo --> Bloque : administra
    VisorMonticulo --> Bloque : interpreta
```

## 5. Diagrama de flujo de `malloc(bytes)`

```mermaid
flowchart TD
    A["malloc(bytes)"] --> B{"bytes < 0?"}
    B -- sí --> E["status = 1<br/>resultado = null"]
    B -- no --> C["palabras = (bytes+7)/8"]
    C --> D["total = max(4, palabras+2)"]
    D --> F["recorrer lista libre"]
    F --> G{"¿bloque >= total?"}
    G -- sí --> H["quitar de la lista libre"]
    H --> I{"¿sobra espacio para >= 4 palabras?"}
    I -- sí --> J["dividir: ocupado abajo + libre arriba"]
    I -- no --> K["usar el bloque completo"]
    J --> L["marcar cabecera/pie como ocupado"]
    K --> L
    L --> M["devolver dir+8"]
    G -- no --> N["extender base hacia abajo"]
    N --> O{"¿base >= SPS + guarda?"}
    O -- no --> E
    O -- sí --> P["crear bloque ocupado en la nueva base"]
    P --> M
```

## 6. Diagrama de flujo de `free(p)`

```mermaid
flowchart TD
    A["free(p)"] --> B{"p == null?"}
    B -- sí --> Z["fin"]
    B -- no --> C{"alineado y dentro del heap?"}
    C -- no --> X["status = 2"]
    C -- sí --> D["leer cabecera y pie"]
    D --> E{"¿cabecera == pie?"}
    E -- no --> X
    E -- sí --> F{"¿bloque ocupado?"}
    F -- no --> Y["status = 3 (doble free)"]
    F -- sí --> G["marcar como libre"]
    G --> H{"¿vecino izquierdo libre?"}
    H -- sí --> I["quitarlo de la lista y fusionar"]
    H -- no --> J["seguir"]
    I --> J
    J --> K{"¿vecino derecho libre?"}
    K -- sí --> L["quitarlo de la lista y fusionar"]
    K -- no --> M["seguir"]
    L --> M
    M --> N{"¿el bloque queda en la base?"}
    N -- sí --> O["subir dx_MM_BASE (devolver memoria)"]
    N -- no --> P["insertar en la lista libre"]
    O --> Z
    P --> Z
```

## 7. Estados de un bloque

```mermaid
stateDiagram-v2
    [*] --> Libre: se libera
    [*] --> Ocupado: malloc
    Libre --> Ocupado: primer ajuste
    Libre --> Dividido: sobra espacio
    Dividido --> Ocupado: parte baja
    Dividido --> Libre: resto
    Ocupado --> Libre: free
    Libre --> Fusionado: vecino libre
    Fusionado --> Libre: un solo bloque
```

## 8. Secuencia de una reserva

```mermaid
sequenceDiagram
    participant P as Programa DUOXC
    participant C as generador.c
    participant M as memoria.lib
    participant R as RAM
    P->>C: malloc(32)
    C->>R: dx_MM_SIZE = 32
    C->>R: dx_MM_STACK = dx_SPS
    C->>M: CALL dx_mm_malloc
    M->>R: recorre dx_MM_LIBRE
    M->>R: escribe cabecera/pie
    M->>R: dx_MM_RES = dir+8
    M-->>C: RET
    C->>P: LOAD dx_MM_RES
```

## 9. Decisiones de diseño

| Decisión | Motivo |
| --- | --- |
| Lista libre explícita | Permite reutilizar huecos de cualquier tamaño. |
| Primer ajuste | Es simple, determinista y suficiente para el tamaño del heap. |
| Cabecera y pie | Permiten coalescer con el bloque anterior en O(1). |
| Tamaño en palabras | La máquina direcciona palabras de 64 bits. |
| `malloc` recibe bytes | Es la convención normal de C y encaja con `sizeof`. |
| Crecimiento hacia abajo | Evita mezclar el heap con la pila de marcos. |
| Biblioteca `memoria.lib` | El algoritmo se implementa y prueba una sola vez. |
| Parser separado del visor | Permite probar la lectura del heap sin Tkinter. |
