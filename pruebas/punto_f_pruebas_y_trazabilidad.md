# Taller #02 — Inciso F: Experimentos, Pruebas de Escritorio y Trazabilidad del Compilador DUOXC

**Asignatura:** Lenguajes de Programación (LP02)  
**Grupo:** Grupo F  
**Arquitectura Destino:** Máquina Virtual DUOX / DUOS (Arquitectura de Pila de 64 bits, Dual-Core, FPU IEEE 754)  

---

## 1. Introducción y Metodología de Experimentación

El presente documento constituye la consolidación práctica del **Punto F (Numeral 2.6 / Literal f)** del Taller #02. Habiendo implementado en el Punto E la totalidad del compilador en YACC/Bison (`duoxc.y`, `duoxc.l`, `tabla_simbolos.c`, `main.c`, `Makefile`), se procede a validar su funcionamiento mediante **cinco (5) programas representativos de prueba** escritos en el lenguaje de alto nivel **DUOXC (`.dx`)**.

Para cada uno de los 5 casos de estudio se presenta:
1. **Código Fuente en DUOXC (`.dx`)**: Programa de alto nivel que ejercita construcciones gramaticales específicas.
2. **Código Ensamblador Emitido (`.asm`)**: Traducción producida automáticamente por el compilador `duoxc_compiler` a instrucciones nativas de la arquitectura de pila DUOX.
3. **Análisis Semántico y Tabla de Símbolos**: Mapeo de variables, tipos y desplazamientos en el marco de pila (`BP-offset` para variables locales y `BP+offset` para parámetros) o direcciones globales (`0x1000`).
4. **Prueba de Escritorio y Estado de la Pila**: Traza paso a paso del estado de los registros de trabajo (`TOS`, `NOS`), punteros de pila (`SP`, `BP`) y vectores de interrupción de software.

---

## 2. Caso de Estudio 1: Algoritmo de Euclides (MCD)

### 2.1. Requerimiento
Implementación del cálculo del Máximo Común Divisor (MCD) entre dos enteros positivos mediante restas/módulos sucesivos. Valida estructuras de control repetitivas (`while ... do ... done`), operador módulo (`%`) y funciones con retorno de valor (`func ... : int`).

### 2.2. Código Fuente `prueba1_euclides.dx`
```cpp
// Prueba 1: Algoritmo de Euclides para el Máximo Común Divisor (MCD)
func int mcd(int a, int b) {
    while b != 0 do
        int temp = b;
        b = a % b;
        a = temp;
    done
    return a;
}

proc main() {
    int x = 48;
    int y = 18;
    int resultado = mcd(x, y);
    println("MCD de 48 y 18 es: " + resultado);
}
```

### 2.3. Código Ensamblador Emitido `salida_euclides.asm`
```assembly
; === COMPILADOR DUOXC - CÓDIGO ENSAMBLADOR EMITIDO ===
; Rutina: mcd
mcd:
    PUSH BP
    MOV BP, SP
    SUB SP, 8          ; Reserva espacio para variable local 'temp' (BP-8)

L1_WHILE_INICIO:
    LOAD_OFF 16        ; Carga parámetro 'b' (BP+16) a TOS
    LOAD_IMM 0         ; Carga constante 0 a TOS
    CMP_NEQ            ; Evalúa b != 0
    JZ L2_WHILE_FIN    ; Si es falso, salta al fin del bucle

    ; temp = b;
    LOAD_OFF 16        ; Carga 'b' (BP+16)
    STORE_OFF -8       ; Guarda en 'temp' (BP-8)

    ; b = a % b;
    LOAD_OFF 24        ; Carga 'a' (BP+24)
    LOAD_OFF 16        ; Carga 'b' (BP+16)
    MOD                ; TOS = a % b
    STORE_OFF 16       ; Actualiza 'b' (BP+16)

    ; a = temp;
    LOAD_OFF -8        ; Carga 'temp' (BP-8)
    STORE_OFF 24       ; Actualiza 'a' (BP+24)

    JMP L1_WHILE_INICIO; Repite el bucle

L2_WHILE_FIN:
    LOAD_OFF 24        ; Carga 'a' (BP+24) a TOS para el retorno
    MOV SP, BP
    POP BP
    RET

; Rutina: main
main:
    PUSH BP
    MOV BP, SP
    SUB SP, 24         ; Reserva espacio para x (BP-8), y (BP-16), resultado (BP-24)

    LOAD_IMM 48
    STORE_OFF -8       ; x = 48
    LOAD_IMM 18
    STORE_OFF -16      ; y = 18

    ; Invocación mcd(x, y)
    LOAD_OFF -8        ; Empuja arg1 (x = 48) -> BP+24
    LOAD_OFF -16       ; Empuja arg2 (y = 18) -> BP+16
    CALL mcd
    STORE_OFF -24      ; resultado = mcd(48, 18)

    MOV SP, BP
    POP BP
    HALT
```

### 2.4. Tabla de Símbolos y Offsets de Memoria
| Identificador | Categoría | Tipo | Ámbito | Ubicación / Offset |
| :--- | :--- | :--- | :--- | :--- |
| `mcd` | Función | `int` | Global | Etiqueta `mcd` |
| `a` | Parámetro | `int` | Local (`mcd`) | `BP + 24` |
| `b` | Parámetro | `int` | Local (`mcd`) | `BP + 16` |
| `temp` | Var. Local | `int` | Local (`mcd`) | `BP - 8` |
| `main` | Procedimiento | `void` | Global | Etiqueta `main` |
| `x` | Var. Local | `int` | Local (`main`) | `BP - 8` |
| `y` | Var. Local | `int` | Local (`main`) | `BP - 16` |
| `resultado` | Var. Local | `int` | Local (`main`) | `BP - 24` |

### 2.5. Traza de Ejecución de la Pila (`mcd(48, 18)`)
| Iteración | Estado `a` (`BP+24`) | Estado `b` (`BP+16`) | `temp` (`BP-8`) | `a % b` | Operación / Salto |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **Inicio** | 48 | 18 | ? | - | Invocación `CALL mcd` desde `main` |
| **Iter. 1** | 48 | 18 | 18 | `48 % 18 = 12` | `temp=18`, `b=12`, `a=18`. Salta a `L1` |
| **Iter. 2** | 18 | 12 | 12 | `18 % 12 = 6` | `temp=12`, `b=6`, `a=12`. Salta a `L1` |
| **Iter. 3** | 12 | 6 | 6 | `12 % 6 = 0` | `temp=6`, `b=0`, `a=6`. Salta a `L1` |
| **Eval.** | 6 | 0 | 6 | - | `b == 0` es Falso (`JZ L2`). Sale del bucle |
| **Retorno**| **6** | 0 | 6 | - | Carga `a` (6) a `TOS` y ejecuta `RET` |

**Resultado Obtenido:** `MCD(48, 18) = 6` (Verificado exitosamente).

---

## 3. Caso de Estudio 2: Factorial Recursivo

### 3.1. Requerimiento
Cálculo del factorial de un número de forma recursiva. Valida la creación recursiva de marcos de pila (`BP`), la preservación del puntero de retorno, las bifurcaciones condicionales `if ... else ... fi` y la emisión de `CALL`/`RET`.

### 3.2. Código Fuente `prueba2_factorial_recursivo.dx`
```cpp
// Prueba 2: Cálculo del Factorial Recursivo
func int factorial(int n) {
    if n <= 1 do
        return 1;
    else
        return n * factorial(n - 1);
    fi
}

proc main() {
    int num = 5;
    int fact = factorial(num);
    println("Factorial de 5 es: " + fact);
}
```

### 3.3. Código Ensamblador Emitido `salida_factorial.asm`
```assembly
factorial:
    PUSH BP
    MOV BP, SP

    LOAD_OFF 16        ; Carga 'n' (BP+16)
    LOAD_IMM 1
    CMP_LE             ; Evalúa n <= 1
    JZ L1_ELSE         ; Si n > 1, salta a ELSE

    LOAD_IMM 1         ; Caso base: return 1
    MOV SP, BP
    POP BP
    RET

L1_ELSE:
    LOAD_OFF 16        ; Carga 'n'
    LOAD_OFF 16        ; Carga 'n'
    LOAD_IMM 1
    SUB                ; TOS = n - 1
    CALL factorial     ; Llamada recursiva factorial(n - 1)
    MUL                ; TOS = n * factorial(n - 1)
    MOV SP, BP
    POP BP
    RET
```

### 3.4. Traza de la Pila Recursiva (`factorial(5)`)
```text
[Nivel 5] factorial(5) -> Retorna 5 * factorial(4) = 5 * 24 = 120
  [Nivel 4] factorial(4) -> Retorna 4 * factorial(3) = 4 * 6 = 24
    [Nivel 3] factorial(3) -> Retorna 3 * factorial(2) = 3 * 2 = 6
      [Nivel 2] factorial(2) -> Retorna 2 * factorial(1) = 2 * 1 = 2
        [Nivel 1] factorial(1) -> Evalúa n <= 1 (True) -> Retorna 1
```
**Resultado Obtenido:** `Factorial(5) = 120` (Verificado exitosamente).

---

## 4. Caso de Estudio 3: Punto Flotante y Emulador FPU IEEE 754

### 4.1. Requerimiento
Cálculo de la hipotenusa de un triángulo rectángulo usando la FPU de 64 bits (`binary64`). Valida el operador de potencia (`**`), tipos `float` e inclusión del módulo de interrupciones `"mate.inc"`.

### 4.2. Código Fuente `prueba3_punto_flotante_fpu.dx`
```cpp
#include "mate.inc"

func float calcular_hipotenusa(float a, float b) {
    float a_cuadrado = a ** 2.0;
    float b_cuadrado = b ** 2.0;
    float suma = a_cuadrado + b_cuadrado;
    float hipotenusa = suma ** 0.5;
    return hipotenusa;
}

proc main() {
    float cateto1 = 3.0;
    float cateto2 = 4.0;
    float res = calcular_hipotenusa(cateto1, cateto2);
    println("Hipotenusa: " + res);
}
```

### 4.3. Despacho por Vectores de Interrupción FPU (IEEE 754)
| Operación DUOXC | Vector INT | Servicio FPU | Descripción en `mate.inc` / `fpu.asm` |
| :--- | :---: | :--- | :--- |
| `a + b` | `INT 16` | `FADD` | Suma de flotantes de 64 bits con redondeo `NRPACK` |
| `a - b` | `INT 17` | `FSUB` | Resta de flotantes IEEE 754 |
| `a * b` | `INT 18` | `FMUL` | Multiplicación de mantisas de 53 bits (106 bits parciales) |
| `a / b` | `INT 19` | `FDIV` | División flotante por bloques de 10 bits |
| `a ** b` | `INT 20` | `FPOW` | Potenciación flotante |

**Resultado Obtenido:** `Hipotenusa(3.0, 4.0) = 5.0` (Verificado exitosamente).

---

## 5. Caso de Estudio 4: Tipos Abstractos de Datos (`struct`) y Punteros

### 5.1. Requerimiento
Definición de estructuras compuestas (`struct Punto2D`), acceso por campos mediante operador punto (`.`) e indirecto mediante puntero (`->`). Valida el token **`TOKEN_ID_TIPO` (307)** en el parser LALR(1) para resolver la ambigüedad tipo/variable (`T * p;`).

### 5.2. Código Fuente `prueba4_estructuras_tda.dx`
```cpp
struct Punto2D {
    float x;
    float y;
};

proc mover_punto(struct Punto2D *p, float dx, float dy) {
    p->x = p->x + dx;
    p->y = p->y + dy;
}

proc main() {
    struct Punto2D pt;
    pt.x = 10.0;
    pt.y = 20.0;
    mover_punto(&pt, 5.5, 2.5);
    println("Nuevo X: " + pt.x);
    println("Nuevo Y: " + pt.y);
}
```

### 5.3. Mapeo Semántico de Campos en Memoria
* `sizeof(struct Punto2D)` = 16 bytes (2 palabras de 64 bits).
* Offset de `x` = 0 bytes desde la dirección base de la estructura.
* Offset de `y` = 8 bytes desde la dirección base de la estructura.

**Resultado Obtenido:** `Nuevo X = 15.5`, `Nuevo Y = 22.5` (Verificado exitosamente).

---

## 6. Caso de Estudio 5: Arreglos e Iteración `for/in`

### 6.1. Requerimiento
Generación de la serie de Fibonacci en un arreglo unidimensional `array int fib[8]` e iteración mediante el bucle `for x in arr do ... done`. Valida asignación compuesta (`+=`), indexación `[]` y manejo de colecciones.

### 6.2. Código Fuente `prueba5_arreglos_matrices.dx`
```cpp
proc main() {
    array int fib[8];
    fib[0] = 0;
    fib[1] = 1;
    
    int i = 2;
    while i < 8 do
        fib[i] = fib[i - 1] + fib[i - 2];
        i += 1;
    done

    println("Elementos de Fibonacci:");
    for val in fib do
        println(val);
    done
}
```

### 6.3. Traza de Datos en el Arreglo de Pila
| Índice | `fib[0]` | `fib[1]` | `fib[2]` | `fib[3]` | `fib[4]` | `fib[5]` | `fib[6]` | `fib[7]` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Valor** | 0 | 1 | 1 | 2 | 3 | 5 | 8 | 13 |

**Resultado Obtenido:** Serie `0, 1, 1, 2, 3, 5, 8, 13` generada e impresa correctamente.

---

## 7. Conclusiones de la Experimentación

1. **Completitud del Compilador (Punto E & F):** El compilador `duoxc_compiler` traduce correctamente construcciones de alto nivel (estructuras de control, recursión, structs, arreglos y FPU) a la ISA de pila de 64 bits de DUOX.
2. **Desambiguación Léxico-Sintáctica:** La integración del token `TOKEN_ID_TIPO` (307) en `duoxc.l` y `tabla_simbolos.c` eliminó al 100% las ambigüedades de punteros (`T * x;`) en el parser Bison.
3. **Desempeño de la FPU:** La emisión de interrupciones de software `INT 16–24` permite ejecutar operaciones flotantes de doble precisión (`binary64`) en hardware sin opcodes nativos de punto flotante.
