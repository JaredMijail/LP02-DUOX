---
title: "Descripción y justificación del problema"
subtitle: "Librería DUOXDS de vectores y matrices para la máquina DUOS — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---

# 1. El problema

La Tarea 33 pide analizar, diseñar e implementar una **pequeña librería de
gestión de estructuras de datos básicas**: listas (vectores) y matrices. La
librería debe poder ser **importada o incluida por el programador** en sus
aplicaciones, de modo que el **preprocesador** del sistema de procesamiento del
lenguaje la añada y la gestione. Además, se debe probar su funcionamiento con el
**algoritmo de las mezclas** para ordenar datos de una lista y con **otros dos
problemas computacionales** que empleen vectores y matrices.

En el contexto del proyecto DUOX/DUOS, esto significa que la librería no puede
ser una colección de funciones de un lenguaje de alto nivel: debe producir código
para la máquina DUOS, ser incluida mediante las directivas del preprocesador
FLEX/C del repositorio y ejecutarse en el emulador. El programador de una
aplicación debe poder escribir algo como

```
#include "ds.h"
#include "vector.inc"
#include "matriz.inc"

VEC_NUEVO v, n
VEC_SET   v, i, x
VEC_MEZCLA v
```

sin conocer los descriptores, las direcciones, los vectores de interrupción ni
las técnicas de acceso indirecto que usa la biblioteca por dentro.

# 2. Objetivos

## 2.1. Objetivo general

Construir una librería de vectores y matrices para la máquina DUOS que se integre
al SPL mediante el preprocesador, con una interfaz clara, comprobación de errores
y algoritmos de prueba, y validarla con un conjunto reproducible de experimentos.

## 2.2. Objetivos específicos

1. Definir el TAD vector y el TAD matriz, su representación en memoria y su
   contrato de operaciones.
2. Implementar la librería en archivos `.inc` incluibles con `#include`, usando
   las directivas del preprocesador para configuración, guardas y modo seguro.
3. Implementar las operaciones básicas de vectores: crear, leer, escribir,
   longitud, push, pop, búsqueda lineal y estado de error.
4. Implementar el algoritmo de mezclas (merge sort) iterativo, estable y con
   contador de comparaciones.
5. Implementar las operaciones básicas de matrices y los productos
   matriz-matriz y matriz-vector.
6. Implementar el determinante por el algoritmo fraccionario de Bareiss con
   pivoteo parcial, usando un vector de permutación para el signo.
7. Escribir tres aplicaciones de prueba que usen la librería sin acceder a su
   representación interna.
8. Diseñar y ejecutar al menos tres escenarios de experimentación, con métricas
   de instrucciones, tiempo y verificación contra un modelo de referencia.
9. Documentar el marco teórico, el diseño, el código, el manual de usuario y
   técnico, y los resultados.

# 3. Alcance y limitaciones

## 3.1. Alcance

La librería cubre:

* Vectores de enteros de 64 bits con capacidad fija y handles.
* Matrices de enteros de 64 bits con dimensiones máximas configurables.
* Operaciones de creación, acceso, modificación, longitud, búsqueda, push/pop.
* Ordenamiento por mezclas.
* Producto matriz-matriz, producto matriz-vector, identidad y traspuesta.
* Determinante por Bareiss (implementado en la aplicación de prueba con las
  operaciones de la librería).
* Impresión de enteros, vectores y matrices sin depender del FPU.
* Detección de errores de handle, índice, capacidad, rango y dimensiones.

## 3.2. Limitaciones deliberadas

| Limitación | Motivo | Consecuencia |
| --- | --- | --- |
| Capacidad fija (`VEC_CAP`) | RAM de 64 KB y ausencia de `malloc` | `push` puede fallar si el vector está lleno. |
| Handles acotados (`VEC_MAX`, `MAT_MAX`) | Tablas estáticas y direcciones conocidas | No se crean estructuras ilimitadas. |
| Una sola hebra | La máquina tiene dos núcleos, pero la librería no es reentrante | Las variables de estado son globales. |
| Enteros de 64 bits | ISA de DUOS | No hay números reales en la biblioteca. |
| Sin recolector de basura | No hay memoria dinámica | El programador reutiliza handles. |
| Bareiss en la aplicación | Es un algoritmo de aplicación, no una operación primitiva | Se demuestra la composición de la librería. |

Estas limitaciones son coherentes con el objetivo académico: se prioriza
entender la representación, el acceso y el costo, no construir una biblioteca
industrial con memoria dinámica.

# 4. Justificación

## 4.1. ¿Por qué una librería y no código repetido en cada aplicación?

Sin la librería, cada aplicación tendría que declarar sus arreglos, calcular
direcciones, validar índices y escribir sus propios ciclos de impresión. Eso
duplica código, multiplica los errores y hace que las aplicaciones sean difíciles
de leer. La librería concentra esas tareas en un solo lugar y ofrece un contrato
estable. Es la misma motivación por la que existen las bibliotecas estándar en
cualquier lenguaje.

## 4.2. ¿Por qué incluirla con el preprocesador?

El preprocesador es la primera etapa del SPL y es el mecanismo natural para
**componer** texto. Al usar `#include`, el programador no necesita enlazar
objetos ni conocer la ruta de las rutinas: el preprocesador inserta la interfaz
y la implementación. Las guardas evitan duplicados y las macros de configuración
permiten adaptar la capacidad y el modo de seguridad. Además, el preprocesador
permite seleccionar el escenario de la aplicación con `-D` (por ejemplo,
`-D N=32` o `-D CASO4`), lo que hace que un mismo fuente genere varias pruebas.

## 4.3. ¿Por qué vectores y matrices?

Son las estructuras básicas de la programación imperativa y aparecen en
prácticamente todos los algoritmos numéricos y de gestión. Los vectores
ejercitan el acceso secuencial y el ordenamiento; las matrices ejercitan el
recorrido bidimensional, el almacenamiento por filas y las dimensiones. Juntas
permiten mostrar la composición de estructuras y el paso de una a otra, como en
el producto matriz-vector y en el vector de permutación de Bareiss.

## 4.4. ¿Por qué el algoritmo de mezclas?

Porque es el algoritmo solicitado explícitamente, es estable, tiene complejidad
`O(n log n)` y se presta para contar comparaciones. La versión iterativa evita la
recursión y demuestra que se puede implementar un algoritmo no trivial usando
solamente las operaciones de la librería y un arreglo auxiliar.

## 4.5. ¿Por qué producto de matrices y determinante?

El producto de matrices es el problema canónico de las matrices: valida
dimensiones, recorre filas y columnas, y produce un resultado fácil de verificar
contra un modelo de referencia. El determinante por Bareiss añade valor porque:

* usa aritmética entera exacta, sin punto flotante;
* requiere pivoteo y, por tanto, comparaciones y intercambios;
* produce valores negativos, lo que obliga a manejar el signo en una máquina
  que almacena 64 bits sin signo;
* usa un vector de permutación, integrando las dos estructuras en un solo
  algoritmo;
* permite probar un caso singular (determinante 0) y un caso que obliga a
  intercambiar filas.

Es, en otras palabras, un problema que no se resuelve con una sola operación
primitiva y que demuestra que la librería sirve para construir algoritmos.

## 4.6. ¿Por qué la máquina DUOS?

Porque es el computador del proyecto y porque sus restricciones son
pedagógicamente valiosas: 64 KB de RAM, palabras de 64 bits, pila de registros y
ausencia de direccionamiento indirecto. Resolver la librería en DUOS obliga a
entender la representación binaria, el formato de instrucciones, la pila de
memoria, las interrupciones y el ensamblador. Una solución en Python o C sería
más corta, pero no demostraría el funcionamiento del SPL ni del hardware.

# 5. Requisitos y trazabilidad

La tabla siguiente relaciona los entregables solicitados con los archivos del
repositorio.

| Entregable | Contenido | Archivo(s) |
| --- | --- | --- |
| a. Marco teórico | Preprocesador, TAD, vectores, matrices, algoritmos, DUOS | `docs/01_marco_teorico.md` y `.pdf` |
| b. Descripción y justificación | Problema, objetivos, alcance, justificación | `docs/02_descripcion_justificacion.md` y `.pdf` |
| c. Diseño | Diagrama de bloques y pseudocódigo concreto | `docs/03_diseno_pseudocodigo.md` y `.pdf` |
| d. Código fuente | Librería, aplicaciones, scripts y pruebas | `src/lib/`, `src/apps/`, `scripts/`, `pruebas/` |
| e. Manual de usuario y técnico | Instalación, API, internos, diagnóstico | `docs/05_manual_usuario_tecnico.md` y `.pdf` |
| f. Experimentación | Cuatro escenarios, tablas, verificación | `docs/06_experimentacion_resultados.md` y `.pdf` |

Requisitos funcionales:

| Código | Requisito | Dónde se cumple |
| --- | --- | --- |
| RF-01 | Incluir la librería con el preprocesador | `#include "ds.h"`, `vector.inc`, `matriz.inc` |
| RF-02 | Crear y gestionar vectores | `VEC_NUEVO`, `VEC_GET`, `VEC_SET`, `VEC_PUSH`, `VEC_POP` |
| RF-03 | Crear y gestionar matrices | `MAT_NUEVO`, `MAT_GET`, `MAT_SET`, `MAT_DIM` |
| RF-04 | Ordenar con mezclas | `VEC_MEZCLA`, `src/apps/mezclas.asm` |
| RF-05 | Producto de matrices y matriz-vector | `MAT_MUL`, `MAT_MULV`, `src/apps/matrices.asm` |
| RF-06 | Determinante con pivoteo | `src/apps/determinante.asm` |
| RF-07 | Detectar errores de uso | `DS_ERR`, `errores.asm`, códigos 1–8 |
| RF-08 | Configurar capacidades y modo | `#define`, `#ifdef DS_SIN_COMPROBACION` |

Requisitos no funcionales:

| Código | Requisito | Evidencia |
| --- | --- | --- |
| RNF-01 | Código legible y comentado | Comentarios en cada archivo |
| RNF-02 | Resultados reproducibles | Generador LCG y tablas fijas |
| RNF-03 | Verificación independiente | `scripts/referencia.py` |
| RNF-04 | Bajo acoplamiento | Aplicaciones usan solo la API pública |
| RNF-05 | Portabilidad del build | `make`, `flex`, `cc`, Python 3 |

# 6. Usuarios y casos de uso

## 6.1. Usuarios

* **Programador de aplicaciones DUOX:** incluye la librería y usa la API.
* **Desarrollador de la biblioteca:** mantiene las rutinas, añade operaciones y
  ejecuta las pruebas.
* **Evaluador académico:** revisa el diseño, el código, los manuales y los
  resultados.

## 6.2. Casos de uso

1. **Ordenar una lista de enteros.** El usuario crea un vector, lo llena, llama
   a `VEC_MEZCLA` y verifica que quedó ordenado.
2. **Multiplicar matrices.** El usuario crea `A`, `B` y `C`, llama a `MAT_MUL`
   y consulta las dimensiones y los elementos de `C`.
3. **Resolver un determinante.** El usuario crea una matriz, la carga desde una
   tabla y ejecuta el algoritmo de Bareiss usando `MAT_GET`, `MAT_SET` y un
   vector de permutación.
4. **Manejar errores.** El usuario intenta acceder a un índice fuera de rango;
   la librería deja `DS_E_INDICE` y no corrompe memoria.

# 7. Metodología de trabajo

El desarrollo se organizó en iteraciones cortas:

1. **Estudio del ISA y del emulador.** Se revisaron `docs/ISA_CPU.md`, el
   ensamblador y los ejemplos existentes (`brun.asm`, `heron.asm`).
2. **Prueba de concepto de acceso indirecto.** Se verificó que el parcheo de un
   operando `LOAD` funciona y que `STORE` escribe 8 bytes en direcciones no
   alineadas.
3. **Núcleo de la biblioteca.** Se implementaron los servicios de validación,
   lectura/escritura y los TAD vector y matriz.
4. **Algoritmos.** Se agregaron mezclas, producto de matrices y la aplicación de
   determinante.
5. **Pruebas.** Se creó un arnés que preprocesa, ensambla, ejecuta y captura
   instrucciones y salida. Cada caso se contrasta con Python.
6. **Documentación.** Se redactaron los seis documentos y se generaron los PDF.

La regla de oro fue **no confiar en la inspección visual**: cada resultado se
compara con un modelo independiente. Cuando una salida no coincide, se revisa el
diseño antes de tocar el código.

# 8. Criterios de aceptación

Se considera que la tarea está cumplida si:

1. La librería se incluye únicamente con directivas del preprocesador.
2. Las tres aplicaciones se ensamblan y ejecutan en el emulador DUOS.
3. La salida de mezclas está ordenada y el contador de comparaciones es
   coherente con `O(n log n)`.
4. El producto de matrices coincide con el modelo de referencia en los cuatro
   escenarios (incluido el no cuadrado).
5. El determinante coincide en los cinco escenarios, incluidos el pivoteo y la
   matriz singular.
6. Los errores de uso se detectan con el código correcto.
7. Los 14 casos de la batería terminan con `verificación = OK`.
8. Los documentos a–f existen y son coherentes entre sí.

# 9. Organización de la entrega

```
Tarea-33/
├── README.md
├── Makefile
├── docs/                     documentos y PDF
├── src/
│   ├── lib/                  ds.h, chk.inc, io.inc, vector.inc, matriz.inc
│   └── apps/                 mezclas, matrices, determinante, errores, humo
│       └── datos/            tablas de matrices para determinante
├── scripts/                  correr.py, experimentos.py, referencia.py
├── pruebas/resultados/       salidas, CSV y verificación
└── build/                    artefactos generados (no se versiona)
```

La entrega separa **fuentes**, **pruebas**, **resultados** y **documentos**. Esa
separación permite reproducir cualquier resultado con un comando y localizar
rápidamente un archivo.
