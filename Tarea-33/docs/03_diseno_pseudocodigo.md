---
title: "Diseño de la solución"
subtitle: "Diagrama de bloques y pseudocódigo concreto — Tarea 33"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---

# 1. Diagrama de bloques

```
                         APLICACIÓN (.asm)
                                |
                    #include "ds.h"
                    #include "vector.inc"
                    #include "matriz.inc"
                                |
                                v
                 +------------------------------+
                 |       PREPROCESADOR          |
                 |  FLEX + C  (pp)              |
                 |  - resuelve #include         |
                 |  - aplica #define / #ifdef   |
                 |  - deja texto sin directivas |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 |       ENSAMBLADOR DUOX       |
                 |  - expande .MACRO            |
                 |  - resuelve etiquetas        |
                 |  - genera .hex y .lst        |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 |      EMULADOR DUOS           |
                 |  RAM 64 KB, TOS/NOS/SP/BP    |
                 |  INT/IRET, dos núcleos       |
                 +------------------------------+
                                |
                                v
                         SALIDA POR CONSOLA
```

Dentro de la librería:

```
                         DS_INSTALAR
                              |
        +---------------------+---------------------+
        |                     |                     |
   V_DS_CHK              V_DS_VEC / VALG      V_DS_MAT / MALG
   validación            vectores             matrices
   lectura/escritura     mezcla, impresión    producto, traspuesta
        |                     |                     |
        +---------------------+---------------------+
                              |
                         V_DS_IO
                    impresión de enteros
```

# 2. Mapa de memoria

| Zona | Rango | Uso |
| --- | --- | --- |
| Vectores del sistema | `0x0000–0x0078` | teclado, print, FPU, librería mate |
| Servicios DUOXDS | `0x0040–0x0068` | vectores 8–13: `INT` |
| Programa | `0x1000–0xEFFF` | código, tablas y datos de DUOXDS |
| Pilas | `0xF000–0xFFFF` | pila del núcleo 0 y del núcleo 1 |

Distribución interna de DUOXDS (valores por defecto):

| Símbolo | Palabras | Bytes | Contenido |
| --- | --- | --- | --- |
| `DS_VEC_TAB` | 32 | 256 | 8 descriptores × 4 palabras |
| `DS_VEC_DAT` | 256 | 2048 | 8 vectores × 32 elementos |
| `DS_MAT_TAB` | 16 | 128 | 4 descriptores × 4 palabras |
| `DS_MAT_DAT` | 256 | 2048 | 4 matrices × 8 × 8 |
| `DS_IO_BUF` | 32 | 256 | dígitos de impresión |
| variables | ~60 | 480 | estado de los servicios |

# 3. Interfaz pública

## 3.1. Vectores

```
VEC_NUEVO    (h, n)          crea el vector h con n elementos en cero
VEC_LEN      (h, d)          d <- longitud
VEC_GET      (h, i, d)       d <- h[i]
VEC_SET      (h, i, x)       h[i] <- x
VEC_PUSH     (h, x)          agrega x al final
VEC_POP      (h, d)          d <- último; longitud--
VEC_BUSCAR   (h, x, d)       d <- índice de x, o -1
VEC_ESTADO   (d)             d <- último código de error
VEC_COMPARACIONES (d)        d <- comparaciones de la última mezcla
VEC_MEZCLA   (h)             ordena con mezclas
VEC_IMPRIMIR (h)             imprime [a, b, ...]
```

## 3.2. Matrices

```
MAT_NUEVO    (h, f, c)       crea la matriz h de f × c en cero
MAT_GET      (h, i, j, d)    d <- h[i][j]
MAT_SET      (h, i, j, x)    h[i][j] <- x
MAT_DIM      (h, df, dc)     df, dc <- filas y columnas
MAT_CARGA    (h, src)        copia f*c palabras desde src
MAT_ESTADO   (d)             d <- último código de error
MAT_MUL      (a, b, c)       c <- a * b
MAT_MULV     (a, v, r)       r <- a * v
MAT_IDENT    (h)             h <- identidad
MAT_TRASP    (a, b)          b <- a^T
MAT_IMPRIMIR (h)             imprime [[...]; [...]]
```

## 3.3. Servicios e impresión

```
DS_INSTALAR                  instala los vectores 8–13
DS_RUTINAS                   emite código y datos (una vez, tras HALT)
DS_PRINTI    (x)             imprime entero con signo
DS_PRINTU    (x)             imprime entero sin signo
DS_NL                        salto de línea
DS_PUTC      (x)             imprime un carácter
DS_PRINTS    ("texto")       imprime una cadena
```

# 4. Pseudocódigo concreto

## 4.1. Validación de un handle de vector

```
funcion prep_vector(h):
    si h < 1 o h > VEC_MAX:
        DS_ERR <- DS_E_HANDLE
        retornar falso
    dir0 <- DS_VEC_TAB + (h - 1) * 32
    si MEM[dir0 + 24] = 0:
        DS_ERR <- DS_E_HANDLE
        retornar falso
    DS_ERR <- DS_OK
    retornar verdadero
```

## 4.2. Crear un vector

```
funcion vector_nuevo(h, n):
    si no prep_rango_vector(h):
        retornar
    si n > VEC_CAP:
        DS_ERR <- DS_E_CAPACIDAD
        retornar
    dir0  <- DS_VEC_TAB + (h - 1) * 32
    base  <- DS_VEC_DAT + (h - 1) * VEC_CAP * 8
    MEM[dir0 + 0]  <- base
    MEM[dir0 + 8]  <- n
    MEM[dir0 + 16] <- VEC_CAP
    MEM[dir0 + 24] <- 1
    para i = 0 .. n-1:
        MEM[base + i*8] <- 0
    DS_ERR <- DS_OK
```

## 4.3. Leer y escribir un elemento

```
funcion vector_get(h, i):
    si no prep_vector(h):
        retornar 0
    len  <- MEM[dir0(h) + 8]
    si i >= len:
        DS_ERR <- DS_E_INDICE
        retornar 0
    base <- MEM[dir0(h) + 0]
    dir  <- base + i * 8
    DS_ERR <- DS_OK
    retornar MEM[dir]          // con automodificación: LOAD parcheado

funcion vector_set(h, i, x):
    si no prep_vector(h):
        retornar
    len <- MEM[dir0(h) + 8]
    si i >= len:
        DS_ERR <- DS_E_INDICE
        retornar
    base <- MEM[dir0(h) + 0]
    dir  <- base + i * 8
    MEM[dir] <- x              // STORE parcheado
    DS_ERR <- DS_OK
```

## 4.4. Push y pop

```
funcion vector_push(h, x):
    si no prep_vector(h):
        retornar
    len <- MEM[dir0 + 8]
    cap <- MEM[dir0 + 16]
    si len >= cap:
        DS_ERR <- DS_E_CAPACIDAD
        retornar
    base <- MEM[dir0 + 0]
    MEM[base + len*8] <- x
    MEM[dir0 + 8] <- len + 1
    DS_ERR <- DS_OK

funcion vector_pop(h):
    si no prep_vector(h):
        retornar 0
    len <- MEM[dir0 + 8]
    si len = 0:
        DS_ERR <- DS_E_VACIO
        retornar 0
    base <- MEM[dir0 + 0]
    valor <- MEM[base + (len-1)*8]
    MEM[dir0 + 8] <- len - 1
    DS_ERR <- DS_OK
    retornar valor
```

## 4.5. Búsqueda lineal

```
funcion vector_buscar(h, x):
    si no prep_vector(h):
        retornar -1
    n    <- MEM[dir0 + 8]
    base <- MEM[dir0 + 0]
    para i = 0 .. n-1:
        si MEM[base + i*8] = x:
            DS_ERR <- DS_OK
            retornar i
    DS_ERR <- DS_OK
    retornar -1
```

## 4.6. Mezclas iterativo

```
funcion vector_mezcla(h):
    si no prep_vector(h):
        retornar
    n <- MEM[dir0 + 8]
    si n < 2:
        retornar
    DS_CMP <- 0
    ancho <- 1
    mientras ancho < n:
        l <- 0
        mientras l < n:
            mid <- min(l + ancho, n)
            r   <- min(l + 2*ancho, n)
            i <- l; j <- mid; k <- l
            mientras k < r:
                si i >= mid:
                    AUX[k] <- A[j]; j <- j + 1
                sino si j >= r:
                    AUX[k] <- A[i]; i <- i + 1
                sino:
                    DS_CMP <- DS_CMP + 1
                    si A[i] <= A[j]:
                        AUX[k] <- A[i]; i <- i + 1
                    sino:
                        AUX[k] <- A[j]; j <- j + 1
                k <- k + 1
            para t = l .. r-1:
                A[t] <- AUX[t]
            l <- l + 2*ancho
        ancho <- ancho * 2
```

## 4.7. Crear una matriz y acceder a un elemento

```
funcion matriz_nuevo(h, f, c):
    si no prep_rango_matriz(h):
        retornar
    si f > MAT_FIL o c > MAT_COL:
        DS_ERR <- DS_E_DIMENSION
        retornar
    dir0 <- DS_MAT_TAB + (h - 1) * 32
    base <- DS_MAT_DAT + (h - 1) * MAT_FIL * MAT_COL * 8
    MEM[dir0 + 0]  <- base
    MEM[dir0 + 8]  <- f
    MEM[dir0 + 16] <- c
    MEM[dir0 + 24] <- 1
    para i = 0 .. f*c-1:
        MEM[base + i*8] <- 0
    DS_ERR <- DS_OK

funcion matriz_get(h, i, j):
    si no prep_matriz(h):
        retornar 0
    f <- MEM[dir0 + 8]
    c <- MEM[dir0 + 16]
    si i >= f o j >= c:
        DS_ERR <- DS_E_RANGO
        retornar 0
    base <- MEM[dir0 + 0]
    dir  <- base + (i*c + j) * 8
    DS_ERR <- DS_OK
    retornar MEM[dir]

funcion matriz_set(h, i, j, x):
    si no prep_matriz(h):
        retornar
    f <- MEM[dir0 + 8]
    c <- MEM[dir0 + 16]
    si i >= f o j >= c:
        DS_ERR <- DS_E_RANGO
        retornar
    base <- MEM[dir0 + 0]
    MEM[base + (i*c + j)*8] <- x
    DS_ERR <- DS_OK
```

## 4.8. Producto de matrices

```
funcion matriz_mul(A, B, C):
    (m, k) <- dimensiones(A)
    (k2, n) <- dimensiones(B)
    (m2, n2) <- dimensiones(C)
    si k != k2 o m != m2 o n != n2:
        DS_ERR <- DS_E_DIMENSION
        retornar
    para i = 0 .. m-1:
        para j = 0 .. n-1:
            s <- 0
            para t = 0 .. k-1:
                s <- s + A[i][t] * B[t][j]
            C[i][j] <- s
    DS_ERR <- DS_OK
```

## 4.9. Producto matriz-vector

```
funcion matriz_mulv(A, v, r):
    (m, k) <- dimensiones(A)
    nv <- longitud(v)
    nr <- longitud(r)
    si k != nv o m != nr:
        DS_ERR <- DS_E_DIMENSION
        retornar
    para i = 0 .. m-1:
        s <- 0
        para t = 0 .. k-1:
            s <- s + A[i][t] * v[t]
        r[i] <- s
    DS_ERR <- DS_OK
```

## 4.10. Determinante por Bareiss con pivoteo

```
funcion determinante(A, P):
    n <- filas(A)
    prev <- 1
    para k = 0 .. n-2:
        // pivoteo parcial
        piv  <- k
        maxv <- |A[k][k]|
        para i = k+1 .. n-1:
            si |A[i][k]| > maxv:
                maxv <- |A[i][k]|
                piv  <- i
        si maxv = 0:
            retornar 0
        si piv != k:
            intercambiar filas k y piv de A
            intercambiar P[k] y P[piv]
        pv <- A[k][k]
        para i = k+1 .. n-1:
            x <- A[i][k]
            para j = k+1 .. n-1:
                A[i][j] <- (A[i][j]*pv - x*A[k][j]) / prev
        prev <- pv
    det <- A[n-1][n-1]
    inv <- 0
    para i = 0 .. n-1:
        para j = i+1 .. n-1:
            si P[i] > P[j]:
                inv <- inv + 1
    si inv es impar:
        det <- -det
    retornar det
```

## 4.11. Impresión de un entero sin signo

```
funcion imprimir_entero(x):
    si x = 0:
        emitir '0'
        retornar
    i <- 0
    mientras x > 0:
        d <- x mod 10
        BUF[i] <- '0' + d
        x <- x div 10
        i <- i + 1
    mientras i > 0:
        i <- i - 1
        emitir BUF[i]
```

## 4.12. Impresión con signo

```
funcion imprimir_entero_con_signo(x):
    si bit63(x) = 1:
        emitir '-'
        x <- 2^64 - x
    imprimir_entero(x)
```

## 4.13. Instalación

```
procedimiento DS_INSTALAR:
    MEM[8*8]  <- direccion(ds_vec_servicio)
    MEM[9*8]  <- direccion(ds_valg_servicio)
    MEM[10*8] <- direccion(ds_mat_servicio)
    MEM[11*8] <- direccion(ds_malg_servicio)
    MEM[12*8] <- direccion(ds_io_servicio)
    MEM[13*8] <- direccion(ds_chk_servicio)
    DS_ERR <- 0
    DS_CMP <- 0
```

# 5. Convención de llamada

| Elemento | Convención |
| --- | --- |
| Servicio | `CALL n` = `PUSH n; INT`; retorno con `IRET`. |
| Argumentos | Variables globales `DVI_*`, `DVA_*`, `DMA_*`, `DSI_*`, `DSC_*`. |
| Resultados | `DVI_R`, `DMA_R`, `DMA_RF`, `DMA_RC`, `DSU_VAL`. |
| Error | `DS_ERR` con los códigos de la tabla siguiente. |
| Temporales | `DSU_*` para direcciones; `MS_*`, `MM_*`, `MV_*`, `MT_*` para algoritmos. |

| Código | Nombre | Significado |
| --- | --- | --- |
| 0 | `DS_OK` | Sin error. |
| 1 | `DS_E_HANDLE` | Handle fuera de rango o no creado. |
| 2 | `DS_E_INDICE` | Índice fuera de `[0, len)`. |
| 3 | `DS_E_CAPACIDAD` | El vector no admite más elementos. |
| 4 | `DS_E_DIMENSION` | Dimensiones incompatibles. |
| 5 | `DS_E_VACIO` | `pop` sobre un vector vacío. |
| 6 | `DS_E_RANGO` | Fila o columna fuera de la matriz. |
| 7 | `DS_E_OP` | Operación desconocida. |
| 8 | `DS_E_RUTINA` | Rutina no instalada (reservado). |

# 6. Máquina de estados de un handle

```
        VEC_NUEVO
  LIBRE ----------> USADO
    ^                 |
    |   (reutilización)|
    +-----------------+
         VEC_NUEVO
```

No hay operación `destruir` en la interfaz: un handle se reutiliza llamando de
nuevo a `VEC_NUEVO`, que reinicializa el descriptor y los elementos. Esto evita
fragmentación y mantiene el contrato simple. Si se necesitara liberar, bastaría
poner `usado = 0` y dejar que las comprobaciones rechacen el handle.

# 7. Decisiones de diseño

1. **Handles en lugar de direcciones.** El usuario no manipula punteros.
2. **Descriptores separados de los datos.** Permiten validar y cambiar la
   representación sin tocar la interfaz.
3. **Un vector de servicio por familia.** Menos vectores de interrupción y
   despacho por código de operación.
4. **Automodificación encapsulada.** Solo las rutinas de acceso la usan; la
   aplicación no la ve.
5. **Variables globales de estado.** La máquina es de un solo hilo y las rutinas
   no son reentrantes; se documenta la limitación.
6. **Enteros de 64 bits.** La biblioteca no depende del FPU; la impresión usa
   `DIV` y `MOD`.
7. **Modo seguro por defecto.** El programador puede pedir el modo rápido con
   `DS_SIN_COMPROBACION`.
