# Taller #02 — Inciso F: Experimentos, Pruebas de Escritorio y Trazabilidad del Compilador DUOXC

**Asignatura:** Lenguajes de Programacion (LP02)  
**Grupo:** Grupo F — Universidad Nacional de Colombia  
**Arquitectura Destino:** Maquina Virtual DUOX / DUOS (Pila de 64 bits, FPU IEEE 754)

---

## 1. Metodologia de Experimentacion

Se validan **cinco (5) programas representativos** escritos en **DUOXC (`.dx`)** con el compilador YACC/Bison (`02_compilador/04_yacc_generador/`), verificando:
1. Aceptacion sintactica mediante el validador oficial de la gramatica E-BNF (`02_compilador/02_gramatica_ebnf/pruebas_gramatica/validar_gramatica.py`: 5/5 casos validos).
2. Generacion de codigo ensamblador DUOX nativo compatible con `docs/ISA_CPU.md` (guardado en `06_pruebas_e_integracion/resultados/salida_*.asm`).
3. Ensamblado binario y ejecucion real en el emulador `05_emulador_duos/emuladorDuos.py`, registrando tamano en memoria, pasos ejecutados y salida exacta por consola.

| Caso | Programa fuente | Caracteristicas evaluadas | Bytes (`RAM`) | Pasos (`HALT`) | Salida obtenida |
| :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | `prueba1_euclides.dx` | `while`, `%` (con signo), `func : int`, llamadas | 2350 B (`0x1000-0x192D`) | 867 | `MCD de 252 y 105:\n21` |
| 2 | `prueba2_factorial_recursivo.dx` | Recursion, `if/else/fi`, marcos `dx_FP` | 1910 B (`0x1000-0x1775`) | 1038 | `Factorial de 6:\n720` |
| 3 | `prueba3_punto_flotante_fpu.dx` | `float` IEEE 754, `**`, FPU + `mate.lib` | 23678 B (`0x1000-0x6C7D`) | 9100 | `Hipotenusa de triangulo (3.0, 4.0):\n5.000000` |
| 4 | `prueba4_estructuras_tda.dx` | `struct`, `TOKEN_ID_TIPO`, `&`, `->`, `.` | 24056 B (`0x1000-0x6DF7`) | 2770 | `Area del rectangulo:\n16.000000` |
| 5 | `prueba5_arreglos_matrices.dx` | `array`, `matrix`, `for/in`, `+=` | 3146 B (`0x1000-0x1C49`) | 3528 | `0 1 1 2 3 5 8 13 21 34` / `5` |

---

## 2. Caso 1: Algoritmo de Euclides (`02_compilador/04_yacc_generador/pruebas/prueba1_euclides.dx`)

### 2.1 Codigo Fuente
```cpp
func euclides_mcd(int a, int b) : int {
    while b != 0 do
        int temp = b;
        b = a % b;
        a = temp;
    done
    return a;
}

proc main() {
    int num1 = 252;
    int num2 = 105;
    int mcd = euclides_mcd(num1, num2);

    println("MCD de 252 y 105:");
    print(mcd);
    println("");
}
```

### 2.2 Tabla de Simbolos y Marco de Activacion
| Identificador | Categoria | Tipo | Ambito | Ubicacion |
| :--- | :--- | :--- | :--- | :--- |
| `euclides_mcd` | Funcion | `int` | Global | Etiqueta `dx_f_euclides_mcd` |
| `a` | Parametro | `int` | `euclides_mcd` | `FP + 8` |
| `b` | Parametro | `int` | `euclides_mcd` | `FP + 16` |
| `temp` | Variable local | `int` | `while` | `FP + 24` |
| `main` | Procedimiento | `void` | Global | Etiqueta `dx_f_main` |
| `num1`, `num2`, `mcd` | Variables locales | `int` | `main` | `FP + 8`, `FP + 16`, `FP + 24` |

### 2.3 Prueba de Escritorio (`euclides_mcd(252, 105)`)
| Paso | `a` (`FP+8`) | `b` (`FP+16`) | `temp` (`FP+24`) | `a % b` | Transicion |
| :---: | :---: | :---: | :---: | :---: | :--- |
| Inicio | 252 | 105 | - | - | `CALL dx_f_euclides_mcd` |
| Iteracion 1 | 252 | 105 | 105 | 42 | `b <- 42`, `a <- 105`, `JMP dx_while_1` |
| Iteracion 2 | 105 | 42 | 42 | 21 | `b <- 21`, `a <- 42`, `JMP dx_while_1` |
| Iteracion 3 | 42 | 21 | 21 | 0 | `b <- 0`, `a <- 21`, `JMP dx_while_1` |
| Salida | **21** | 0 | 21 | - | `JZ dx_done_4`, `dx_RV <- 21`, `RET` |

---

## 3. Caso 2: Factorial Recursivo (`02_compilador/04_yacc_generador/pruebas/prueba2_factorial_recursivo.dx`)

### 3.1 Codigo Fuente
```cpp
func factorial(int n) : int {
    if n <= 1 do
        return 1;
    else
        return n * factorial(n - 1);
    fi
}

proc main() {
    int valor = 6;
    int resultado = factorial(valor);

    println("Factorial de 6:");
    print(resultado);
    println("");
}
```

### 3.2 Prueba de Escritorio de Marcos en Pila (`dx_FP`, `dx_SPS`)
Cada llamada guarda `dx_FP` previo en `MEM[dx_SPS]` y avanza `dx_SPS` en 32 bytes (`dx_fs_factorial = 32`):
1. `factorial(6)` -> guarda `n = 6` en temporal, llama `factorial(5)`
2. `factorial(5)` -> `5 * factorial(4)`
3. `factorial(4)` -> `4 * factorial(3)`
4. `factorial(3)` -> `3 * factorial(2)`
5. `factorial(2)` -> `2 * factorial(1)`
6. `factorial(1)` -> `n <= 1` verdadero -> `dx_RV = 1`, `RET`
7. Desenrollado: `2*1=2`, `3*2=6`, `4*6=24`, `5*24=120`, `6*120=720`.

---

## 4. Caso 3: Punto Flotante IEEE 754 y FPU (`02_compilador/04_yacc_generador/pruebas/prueba3_punto_flotante_fpu.dx`)

### 4.1 Codigo Fuente
```cpp
func calcular_hipotenusa(float a, float b) : float {
    float a_cuadrado = a ** 2.0;
    float b_cuadrado = b ** 2.0;
    float suma = a_cuadrado + b_cuadrado;
    return suma ** 0.5;
}

proc main() {
    float cateto1 = 3.0;
    float cateto2 = 4.0;
    float hipotenusa = calcular_hipotenusa(cateto1, cateto2);

    println("Hipotenusa de triangulo (3.0, 4.0):");
    println(hipotenusa);
}
```

### 4.2 Servicios FPU / Mate Utilizados
El compilador enlaza `#include <macros>`, `#include <fpu>` y `#include <mate>` despues del codigo nativo, e invoca `MATE_INSTALL` al inicio:
- `a ** 2.0` -> `FMULV dx_FR, dx_FA, dx_FB` (`INT 18` via `V_FMUL`): `3.0 * 3.0 = 9.0`, `4.0 * 4.0 = 16.0`.
- `a_cuadrado + b_cuadrado` -> `FADDV dx_FR, dx_FA, dx_FB` (`INT 16` via `V_FADD`): `9.0 + 16.0 = 25.0`.
- `suma ** 0.5` -> `FSQRTV dx_FR, dx_FA` (`INT 2` via `V_MSQRT`, metodo de Heron IEEE 754): `sqrt(25.0) = 5.0`.
- `println(hipotenusa)` -> `FPRINTV dx_FA` (`INT 23` via `V_FPRINT` con `FPREC = 6`): `5.000000`.

---

## 5. Caso 4: Estructuras TDA, Punteros y `TOKEN_ID_TIPO` (`02_compilador/04_yacc_generador/pruebas/prueba4_estructuras_tda.dx`)

### 5.1 Codigo Fuente
```cpp
struct Punto2D {
    float x;
    float y;
};

func area_rectangulo(struct Punto2D p1, struct Punto2D p2) : float {
    float ancho = p2.x - p1.x;
    float alto = p2.y - p1.y;
    return ancho * alto;
}

proc main() {
    Punto2D origen;
    origen.x = 1.0;
    origen.y = 2.0;

    Punto2D esquina;
    Punto2D* ptr = &esquina;
    ptr->x = 5.0;
    ptr->y = 6.0;

    float area = area_rectangulo(origen, esquina);
    println("Area del rectangulo:");
    println(area);
}
```

### 5.2 Resolucion Lexica y Mapeo de Campos
- Al reconocer `struct Punto2D`, el parser registra `Punto2D` en `tabla_simbolos.c`, de modo que en `Punto2D origen;` y `Punto2D* ptr = &esquina;` el lexico devuelve `TOKEN_ID_TIPO`, resolviendo sin ambigüedad la declaracion frente a una multiplicacion.
- `sizeof(Punto2D)` = 16 bytes: campo `x` en `+0`, campo `y` en `+8`.
- `ptr` almacena la direccion de `esquina` (`dx_FP + 24`); `ptr->x = 5.0` escribe mediante `STORE_OFF` en `MEM[ptr + 0]` y `ptr->y = 6.0` en `MEM[ptr + 8]`.
- `area_rectangulo` recibe copias por valor de `origen` (16 B) y `esquina` (16 B), calcula `(5.0 - 1.0) * (6.0 - 2.0) = 16.000000`.

---

## 6. Caso 5: Arreglos, Matrices y Bucle `for/in` (`02_compilador/04_yacc_generador/pruebas/prueba5_arreglos_matrices.dx`)

### 6.1 Codigo Fuente
```cpp
proc main() {
    array int fib[10];
    fib[0] = 0;
    fib[1] = 1;

    int i = 2;
    while i < 10 do
        fib[i] = fib[i - 1] + fib[i - 2];
        i += 1;
    done

    println("Serie de Fibonacci (10 terminos):");
    int val = 0;
    for val in fib do
        print(val);
        print(" ");
    done
    println("");

    matrix int m[2][2];
    m[0][0] = 1;
    m[0][1] = 2;
    m[1][0] = 3;
    m[1][1] = 4;
    int traza = m[0][0] + m[1][1];
    println("Traza matriz 2x2:");
    println(traza);
}
```

### 6.2 Distribucion en Memoria y Resultados
- `fib[10]` ocupa `16 + 10 * 8 = 96` bytes (`[capacidad=10 | longitud=10 | e0..e9]`).
- `for val in fib` lee la longitud (`10`) en `MEM[base + 8]` e itera `idx = 0..9`, imprimiendo `0 1 1 2 3 5 8 13 21 34`.
- `m[2][2]` ocupa `16 + 2 * 2 * 8 = 48` bytes (`[filas=2 | cols=2 | m00..m11]`); `traza = m[0][0] + m[1][1] = 1 + 4 = 5`.
