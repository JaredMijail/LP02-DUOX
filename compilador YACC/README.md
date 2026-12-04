# Sistema de Procesamiento del Lenguaje (SPL) — DUOX / DUOS (64-bit)

> **Asignatura:** Lenguajes de Programación (LP02)  
> **Integrantes:** Grupo F  
> **Arquitectura Destino:** Máquina de Pila DUOX / OS DUOS (64 bits, Dual-Core, FPU IEEE 754)  

---

## 📋 Descripción General

Este repositorio contiene la implementación completa del **Sistema de Procesamiento del Lenguaje (SPL)** para la arquitectura virtual basada en pila de 64 bits **DUOX / DUOS**. El proyecto integra todas las etapas del pipeline de traducción y ejecucion:

1. **Preprocesador (`pp.l`, `macros.c`):** Manejo de directivas de inclusión (`#include`), sustitución de macros (`#define`) y compilación condicional (`#ifdef`, `#ifndef`).
2. **Analizador Léxico DUOXC (`duoxc.l`):** Tokenizador generado en **FLEX** con enumeración de tokens iniciando en el código `258`, soporte para 35 palabras clave, 48 opcodes nativos, literales multibase y el estado exclusivo `%x COMMENT_ML`.
3. **Analizador Sintáctico y Semántico (`duoxc.y`):** Parser **YACC / Bison** basado en la gramática libre de contexto E-BNF (`gramatica_duoxc.md`) con resolución de precedencia en 14 niveles y desambiguación dinámica de tipos (`ID_TIPO` - Token 307).
4. **Tabla de Símbolos y Ámbitos (`tabla_simbolos.c`, `tabla_simbolos.h`):** Pila de ámbitos LIFO con asignación de offsets relativos al registro Base Pointer (`BP-8`, `BP-16`...) para variables locales y direccionamiento directo a partir de `0x1000` para variables globales.
5. **Emulador de FPU IEEE 754 (`fpu.asm`, `mate.inc`):** Coprocesador matemáticos emulado en software mediante el vector de interrupciones `INT 16` a `INT 24` para operaciones de doble precisión (`binary64`).

---

## ⚙️ Arquitectura Destino DUOX / DUOS

* **Modelo de Ejecución:** Máquina basada en pila de 64 bits.
* **Registros Principales:**
  * `TOS` (Top of Stack) y `NOS` (Next on Stack): Registros de trabajo en la cima de la pila.
  * `SP` (Stack Pointer), `BP` (Base Pointer), `PC` (Program Counter) y `PSW` (Processor Status Word).
* **Memoria:** RAM de 64 KB con dirección base de usuario en `0x1000`.
* **Conjunto de Instrucciones (ISA):** 48 opcodes nativos (aritmética de pila, saltos condicionales `JZ`/`JNZ`, llamadas `CALL`/`RET`, gestión de puertos E/S e interrupciones `INT`/`IRET`).
* **Concurrencia y Red:** Soporte dual-core (`@asm_CORE_START`, `@asm_LOCK`, `@asm_UNLOCK`) e interfaz de red por paquetes.

---

## 📂 Estructura del Repositorio

```text
.
├── Makefile                      # Script de automatización de compilación
├── main.c                        # Punto de entrada del compilador
├── duoxc.y                       # Especificación sintáctica en YACC/Bison
├── duoxc.l                       # Especificación léxica en FLEX
├── tabla_simbolos.h              # Interfaz de la Tabla de Símbolos y Ámbitos
├── tabla_simbolos.c              # Implementación de ámbitos y offsets de BP
├── gramatica_duoxc.md            # Gramática E-BNF oficial del lenguaje DUOXC
├── prueba1_euclides.dx           # Prueba 1: Algoritmo de Euclides (MCD)
├── prueba2_factorial_recursivo.dx# Prueba 2: Recursión y gestión de pila BP
├── prueba3_punto_flotante_fpu.dx # Prueba 3: Aritmética FPU IEEE 754 (**)
├── prueba4_estructuras_tda.dx    # Prueba 4: Structs, punteros y token ID_TIPO
└── prueba5_arreglos_matrices.dx  # Prueba 5: Arreglos e iteración for/in
```

---

## 🛠️ Requisitos de Compilación

Para compilar e instalar el proyecto se requieren las siguientes herramientas en un entorno Unix/Linux o Windows (via WSL / w64devkit):

* **GCC** (GNU Compiler Collection - Estándar C99)
* **FLEX** (Fast Lexical Analyzer Generator v2.6+)
* **Bison** (GNU Parser Generator v3.0+)
* **GNU Make**

---

## 🚀 Instrucciones de Uso

### 1. Compilación del Proyecto

Para compilar todo el sistema de procesamiento del lenguaje y generar el executable `duoxc_compiler`:

```bash
make
```

### 2. Ejecución del Compilador

Para compilar un programa fuente escrito en DUOXC (`.dx`) y generar su correspondiente código ensamblador DUOX (`.asm`):

```bash
./duoxc_compiler <archivo_fuente.dx> [archivo_salida.asm]
```

**Ejemplos:**

```bash
# Compilar el Algoritmo de Euclides
./duoxc_compiler prueba1_euclides.dx salida_euclides.asm

# Compilar programa con operaciones FPU IEEE 754
./duoxc_compiler prueba3_punto_flotante_fpu.dx salida_fpu.asm
```

### 3. Limpieza del Entorno

Para remover los objetos intermediarios (`.o`), headers generados (`y.tab.h`, `lex.yy.c`, `y.tab.c`) y binarios:

```bash
make clean
```

---

## 🧪 Batería de Pruebas Incluidas

1. **`prueba1_euclides.dx`**: Evalúa la implementación del algoritmo clásico para calcular el Máximo Común Divisor (MCD) mediante bucles `while` y operaciones de residuo `%`.
2. **`prueba2_factorial_recursivo.dx`**: Valida las llamadas recursivas a función (`func`), la preservación del marco de pila `BP` y la emisión de opcodes `CALL` y `RET`.
3. **`prueba3_punto_flotante_fpu.dx`**: Demuestra la integración con el coprocesador matemáticos emulado usando el operador de potencia `**` e interrupciones `INT 16–24`.
4. **`prueba4_estructuras_tda.dx`**: Comprueba la definición de `struct`, acceso por punteros (`->`) y la resolución del token `TOKEN_ID_TIPO` (307) para evitar ambigüedades en Bison.
5. **`prueba5_arreglos_matrices.dx`**: Prueba la indexación de arreglos `[]`, la sentencia `for x in arreglo do ... done` y asignaciones compuestas `+=`.

---

## 📝 Licencia y Reconocimientos

Proyecto desarrollado en el marco de la asignatura **Lenguajes de Programación (LP02)**.
* **Profesor / Evaluación:** Talleres #01 y #02.
* **Grupo F:** Todos los derechos reservados.
