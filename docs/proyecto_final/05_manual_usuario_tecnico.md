# Manual de usuario y manual técnico

# Parte I · Manual de usuario

## 1. ¿Qué es?

El Sistema de Procesamiento del Lenguaje DUOX (SPL) convierte un programa
escrito en **DUOXC** (extensión `.dx`) en código para la máquina **DUOS** y
lo ejecuta en un emulador. La versión 1.2 agrega **memoria dinámica manual**:
el programa puede pedir memoria con `malloc` y devolverla con `free`, como
en C.

## 2. Requisitos

| Para… | Se necesita |
| --- | --- |
| Ensamblar, ejecutar, ver el visor y correr las pruebas | Python 3.10 o superior con Tkinter (viene en la instalación estándar) |
| Compilar programas `.dx` | `gcc`, `flex`, `bison` y `make` (Linux, WSL en Windows o MSYS2) |

En Windows, Python se llama con `py`; en Linux y macOS, con `python3`. Los
comandos de este manual usan `python3`.

## 3. Instalación

```bash
git clone https://github.com/JaredMijail/LP02-DUOX.git
cd LP02-DUOX
cd 02_compilador/04_yacc_generador && make && cd ../..   # crea duoxc_compiler
python3 probar_todo.py                                     # comprueba que todo funciona
```

## 4. Escribir un programa con memoria dinámica

```c
struct Nodo {
    int valor;
    Nodo* sig;
};

proc main() {
    int* v = malloc(3 * sizeof(int));   // arreglo dinámico de 3 enteros
    v[0] = 11;  v[1] = 22;  v[2] = 33;
    println(v[0], ",", v[1], ",", v[2]);
    free(v);

    Nodo* a = malloc(sizeof(Nodo));     // nodo de una lista
    a->valor = 7;
    a->sig = null;
    println(a->valor);
    free(a);
}
```

| Construcción | Significado |
| --- | --- |
| `malloc(bytes)` | Reserva al menos `bytes` bytes. Devuelve un puntero (`void*`) que se puede asignar a cualquier `T*`, o `null` si no hay memoria. |
| `free(p)` | Devuelve el bloque `p`. `p` debe ser exactamente un valor devuelto por `malloc`. |
| `free(null)` | Permitido; no hace nada. |
| `sizeof(T)` | Tamaño de un tipo en bytes (`int`, `float` y punteros ocupan 8). |
| `p[i]` | Acceso al elemento `i` de un arreglo dinámico. |
| `p->campo` | Acceso a un campo de un `struct` apuntado. |
| `if p == null do … fi` | Comprobar si `malloc` falló. |

**Buenas prácticas**

1. Un `free` por cada `malloc`. Si no se libera, el bloque queda ocupado
   hasta el final (fuga) y se ve en rojo en el visor.
2. No usar `p` después de `free(p)`.
3. Antes de liberar un nodo de una lista, guardar `p->sig`.
4. Comprobar `null` cuando se piden bloques grandes.

## 5. Compilar y ejecutar

### 5.1 Con el lanzador gráfico

```bash
python3 05_emulador_duos/main.py
```

Se abre el **Lanzador de programas**: *Seleccionar archivo* (`.dx`, `.asm` o
`.hex`) → *Compilar y abrir visor*. El panel *Proceso* muestra cada fase
(compilar, ensamblar, cargar, visor) y *Detalle* muestra los mensajes. Si
`duoxc_compiler` no existe, el lanzador intenta construirlo con `make`.

El lanzador compila el `.dx` directamente, sin preprocesarlo. Si el programa
usa `#DEFINE` o `#include`, primero hay que preprocesarlo (paso 1 de la
sección 5.2) y abrir el archivo resultante.

### 5.2 Desde la terminal

Desde la raíz del repositorio:

```bash
# 1. Preprocesar (#DEFINE, #include) -> output.asm
python3 01_preprocesador/preprocesadorScript.py mi_programa.dx

# 2. Compilar a ensamblador DUOX
./02_compilador/04_yacc_generador/duoxc_compiler output.asm salida.asm

# 3a. Ensamblar, cargar y ejecutar en consola
python3 04_cargador/ejecutar.py salida.asm

# 3b. ... mostrando además el montículo al terminar
python3 04_cargador/ejecutar.py salida.asm --heap

# 3c. ... o abrir el visor gráfico
python3 04_cargador/ejecutar.py salida.asm --visor
```

Si el programa no tiene `#DEFINE` ni `#include`, el paso 1 se puede omitir:
`duoxc_compiler mi_programa.dx salida.asm`.

Ejemplo real con `--heap` (demostración incluida en el repositorio: reserva
tres bloques y libera el del medio):

```text
$ python3 04_cargador/ejecutar.py 03_ensamblador/asm/memoria/demo_monticulo.asm --heap
[Ensamblador] 03_ensamblador/asm/memoria/demo_monticulo.asm: 4317 bytes en 0x1000-0x20DC
[Ensamblador]   biblioteca precompilada memoria.lib en 0x10CD (4112 bytes)
========================================================================
[Montículo] base=0xEF88 tope=0xF000 usado=48 B libre=24 B bloques=3 fragmentación=0.0%
Dir      Fin      Estado   Palabras  Payload   Next     Prev
0xEF88  0xEFA8  ocupado        4 0xEF90        -        -
0xEFA8  0xEFD0  libre          5 0xEFB0        -        -
0xEFD0  0xF000  ocupado        6 0xEFD8        -        -
[DUOS] HALT tras 496 instrucciones en 0.0 s
```

El programa de la sección 4 debe imprimir `11,22,33` y `7`. Su versión
completa, `prueba6_memoria_dinamica.dx`, se compiló y ejecutó en el
documento 06 (escenario I3).

## 6. El visor y la pestaña *Montículo (heap)*

`--visor` (o el lanzador) abre una ventana con el programa en memoria, los
registros, las banderas y varias pestañas. En **Montículo** se ve:

- una línea de resumen: base, tope, número de bloques, bytes libres y la
  última operación (`malloc` o `free`, con su bloque);
- una barra que va de la base (izquierda) al tope `0xF000` (derecha), con
  los bloques **ocupados en rojo** y los **libres en verde**;
- una tabla con dirección, estado, tamaño, payload y los enlaces `next`/`prev`
  de la lista libre.

| Control | Acción |
| --- | --- |
| Paso (F10) | Ejecuta una instrucción |
| Ejecutar / Pausa (F5) | Ejecuta continuamente; se detiene en los puntos de parada (doble clic en una línea) |
| Hasta HALT | Ejecuta hasta el final |
| Reiniciar | Vuelve a cargar el programa |
| Interrupción | Genera una interrupción de teclado |
| Velocidad | Instrucciones que se ejecutan entre cada refresco de la pantalla |

Consejo: poner un punto de parada justo después de cada `CALL dx_mm_malloc`
o `CALL dx_mm_free` para ver cómo cambia el montículo.

## 7. Mensajes de error

| Mensaje | Fase | Causa | Solución |
| --- | --- | --- | --- |
| `malloc esperaba 1 argumento (bytes) y recibio N.` | Compilación | `malloc()` sin argumento o con varios | Pasar un solo entero |
| `malloc requiere un numero entero de bytes.` | Compilación | Argumento `float` u otro tipo | Usar `n * sizeof(T)` |
| `free requiere un puntero.` | Compilación | `free(5)`, `free(x)` con `x` entero | Pasar el puntero devuelto por `malloc` |
| `[Error] free: puntero invalido o doble free` | Ejecución | `free` dos veces del mismo bloque, o de un puntero que no viene de `malloc` | Revisar el orden de los `free` |
| `[Error] desbordamiento de pila: la pila invade el monticulo` | Ejecución | Una recursión creció hasta la zona del montículo | Liberar memoria antes o reducir la recursión |
| `malloc` devuelve `null` | Ejecución | No queda espacio entre la pila y el montículo | Liberar bloques o pedir menos |

## 8. Preguntas frecuentes

**¿Cuánta memoria hay para `malloc`?** Lo que quede entre el final de la
imagen del programa (más la pila de marcos y 256 bytes de guarda) y
`0xF000`. Para un programa pequeño son unos 45 KiB.

**¿Por qué `malloc(1)` ocupa 32 bytes?** Todo bloque tiene cabecera, pie y al
menos 2 palabras de datos (para poder enlazarlo cuando esté libre).

**¿Se puede usar desde ensamblador?** Sí: incluir `#include <memoria>`,
poner los bytes en `dx_MM_SIZE` y `dx_SPS` en `dx_MM_STACK`, y hacer
`CALL dx_mm_malloc` (ver los programas de `06_pruebas_e_integracion/proyecto_memoria/`).

---

# Parte II · Manual técnico

## 9. Arquitectura

```text
prog.dx ─▶ pp.py ─▶ duoxc_compiler ─▶ prog.asm ─▶ ensamblador.py ─▶ .hex ─▶ cargador ─▶ DUOS ─▶ consola / visor
                    (léxico, sintaxis,         (+ memoria.lib,            (0x1000)        └─ monticulo.py
                     semántica, generación)      fpu.lib, …)
```

| Carpeta | Contenido |
| --- | --- |
| `01_preprocesador/` | `pp.py` (Python) y `src/pp.l` (FLEX) |
| `02_compilador/04_yacc_generador/` | Compilador DUOXC en C + FLEX + Bison |
| `03_ensamblador/` | Ensamblador/enlazador, bibliotecas `.lib` y sus fuentes |
| `04_cargador/` | Cargador y punto de entrada `ejecutar.py` |
| `05_emulador_duos/` | Emulador, lanzador gráfico (`lanzador.py`), visor, lector del montículo y pruebas |
| `06_pruebas_e_integracion/` | Pruebas de integración y escenarios del proyecto |
| `docs/memoria/`, `docs/proyecto_final/` | Documentación del proyecto |

## 10. Convención de llamada del asignador (ABI de `memoria.lib`)

| Símbolo | Dirección | Uso |
| --- | --- | --- |
| `dx_MM_SIZE` | entrada de `malloc` | bytes pedidos (entero con signo) |
| `dx_MM_STACK` | entrada de `malloc` | valor actual de `dx_SPS` |
| `dx_MM_RES` | salida de `malloc` | puntero al payload, o 0 |
| `dx_MM_ARG` | entrada de `free` | puntero a liberar |
| `dx_MM_STATUS` | salida | 0 OK · 1 sin memoria o tamaño inválido · 2 puntero inválido · 3 doble free |
| `dx_MM_BASE` | estado | dirección más baja del montículo (inicial `0xF000`) |
| `dx_MM_LIBRE` | estado | cabeza de la lista libre (0 = vacía) |
| `dx_MM_OP`, `dx_MM_OP_DIR`, `dx_MM_OP_PAL` | estado | última operación, para el visor |

Las rutinas se llaman con `CALL` nativo y vuelven con `RET`. Usan
temporales propios (`dx_MM_T0…`, `dx_MM_HDR`, …) y no conservan TOS/NOS.
Constantes: `DXMM_TOPE = 0xF000`, `DXMM_GUARDA = 256`, `DXMM_MIN_PAL = 4`.

## 11. Formato de bloque y algoritmos

- Bloque de `t` palabras: cabecera `(t << 1) | ocupado`, payload de `t − 2`
  palabras, pie igual a la cabecera. Mínimo `t = 4`.
- Libre: `next` en `+8`, `prev` en `+16` (lista doblemente enlazada; se
  inserta al inicio).
- `malloc`: primer ajuste; divide si sobran ≥ 4 palabras (el bloque ocupado
  queda en la parte baja); si no hay hueco, baja `dx_MM_BASE` respetando
  `dx_MM_STACK + 256`.
- `free`: valida, marca libre, fusiona con los vecinos izquierdo y derecho; si
  el resultado empieza en la base, sube la base en vez de insertarlo en la
  lista.

| Operación | Costo medido (instrucciones DUOS) | Complejidad |
| --- | --- | --- |
| `malloc` que extiende la base | 96 + 27·n (n = bloques libres recorridos) | O(n) |
| `malloc` que usa el primer hueco | 131–141 | O(1) |
| `free` | 142–201 | O(1) |

(Ver el experimento 5 del documento 06.)

## 12. Integración en el compilador

1. **Léxico** (`duoxc.l`): `new` y `free` ya no son palabras reservadas.
2. **Sintaxis** (`duoxc.y`): `malloc(...)` y `free(...)` son
   `postfixExpression '(' optArgumentList ')'`.
3. **Semántica** (`semantico.c`): un argumento entero para `malloc` (tipo
   resultado `void*`), un puntero para `free`; activa `usa_heap`. `void*` se
   puede asignar a cualquier `T*`.
4. **Generación** (`generador.c`): secuencia de llamada de la sección 10;
   después de `free` comprueba `dx_MM_STATUS` y, si no es 0, imprime el error
   y hace `HALT`. En el prólogo de cada función verifica
   `dx_SPS + 256 < dx_MM_BASE`. Al final del `.asm` emite `#include <memoria>`.
5. **Enlace** (`ensamblador.py`): carga `memoria.lib`, la coloca después del
   programa y reubica sus etiquetas.

## 13. Pruebas

```bash
python3 probar_todo.py                                            # toda la batería
python3 05_emulador_duos/pruebas/prueba_memoria.py                # asignador (unitarias)
python3 02_compilador/04_yacc_generador/pruebas/ejecutar_pruebas.py  # 6 programas .dx (requiere make)
python3 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py  # escenarios y rendimiento
```

## 14. Mantenimiento y extensión

| Cambio | Dónde | Notas |
| --- | --- | --- |
| Cambiar la política (mejor ajuste) | `memoria.asm`, bucle `mm_bucle` | Recorrer toda la lista guardando el menor bloque suficiente |
| Agregar `calloc(n, t)` | `semantico.c` + `generador.c` | `malloc(n*t)` seguido de un ciclo que ponga 0 |
| Agregar `realloc(p, n)` | `memoria.asm` | Si el vecino derecho está libre y alcanza, crecer en el sitio; si no, `malloc` + copia + `free` |
| Uso desde los dos núcleos | `memoria.asm` | Proteger `dx_mm_malloc`/`dx_mm_free` con `LOCK` |
| Cambiar la guarda | `DXMM_GUARDA` en `memoria.asm` y `256` en `generador.c` | Deben coincidir |
| Cargador reubicable | `ensamblador.py` + `04_cargador/cargador.py` | Que el ensamblador emita el programa desde 0 con su tabla de reubicación (como ya hace con las `.lib`) y que `cargar_programa(base)` sume la base a esas direcciones. Ver el documento 02, §5.1 |

Después de modificar `memoria.asm`:

```bash
python3 03_ensamblador/ensamblador.py --bibliotecas    # regenera memoria.lib
python3 05_emulador_duos/pruebas/prueba_memoria.py
python3 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py
```

## 15. Limitaciones conocidas

- No hay `realloc`, `calloc` ni compactación.
- El primer ajuste es O(n) en el número de bloques libres.
- No se detectan punteros colgantes (usar `p` después de `free(p)`).
- El asignador no es seguro con los dos núcleos a la vez (no usa `LOCK`).
- El cargador es absoluto: el programa siempre se monta en `0x1000`. La
  reubicación de las bibliotecas la hace el ensamblador al enlazar (documento
  02, §5.1).
- `free` revisa el bit de ocupado antes que el tamaño y el pie: un puntero
  que no es el inicio de un bloque puede reportarse como doble `free`
  (estado 3) en lugar de inválido (estado 2). El programa se detiene igual,
  porque el compilador trata los dos códigos como error (ver el documento 06,
  escenario 4).
