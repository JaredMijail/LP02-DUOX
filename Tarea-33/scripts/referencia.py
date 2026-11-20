#!/usr/bin/env python3
"""Modelos de referencia en Python para validar las salidas de DUOXDS."""
from __future__ import annotations


def lcg(n: int, semilla: int = 12345) -> list[int]:
    xs = []
    for _ in range(n):
        semilla = (semilla * 1103515245 + 12345) & ((1 << 64) - 1)
        semilla &= (1 << 31) - 1
        xs.append(semilla % 1000)
    return xs


def merge_sort_contado(a: list[int]) -> tuple[list[int], int]:
    """Misma mezcla bottom-up de dsv_mezcla; devuelve (ordenado, comparaciones)."""
    a = a[:]
    n = len(a)
    tmp = [0] * n
    comp = 0
    w = 1
    while w < n:
        l = 0
        while l < n:
            mid = min(l + w, n)
            r = min(l + 2 * w, n)
            i, j, k = l, mid, l
            while k < r:
                if i >= mid:
                    tmp[k] = a[j]; j += 1
                elif j >= r:
                    tmp[k] = a[i]; i += 1
                else:
                    comp += 1
                    if a[i] <= a[j]:
                        tmp[k] = a[i]; i += 1
                    else:
                        tmp[k] = a[j]; j += 1
                k += 1
            for t in range(l, r):
                a[t] = tmp[t]
            l += 2 * w
        w *= 2
    return a, comp


def vec(xs) -> str:
    return "[" + ", ".join(str(x) for x in xs) + "]"


def mat(ms) -> str:
    return "[" + "; ".join(vec(f) for f in ms) + "]"


def matriz_producto(mf: int, mc: int, nc: int) -> dict:
    A = [[((i + 1) * 3 + (j + 2) * 5 + 7) % 10 for j in range(mc)] for i in range(mf)]
    B = [[(7 * i + 3 * j + 19) % 10 for j in range(nc)] for i in range(mc)]
    C = [[sum(A[i][k] * B[k][j] for k in range(mc)) for j in range(nc)] for i in range(mf)]
    x = list(range(1, mc + 1))
    r = [sum(A[i][k] * x[k] for k in range(mc)) for i in range(mf)]
    filas = [sum(f) for f in A]
    return {
        "A": f"A={mat(A)}",
        "B": f"B={mat(B)}",
        "C": f"C=A*B={mat(C)}",
        "x": f"x={vec(x)}",
        "r": f"r=A*x={vec(r)}",
        "filas": f"filas(A)={vec(filas)}",
    }


def det_bareiss(M: list[list[int]]) -> int:
    """Determinante exacto con pivoteo parcial (sin el signo de las permutaciones)."""
    A = [f[:] for f in M]
    n = len(A)
    if n == 1:
        return A[0][0]
    prev = 1
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))
        if A[p][k] == 0:
            return 0
        if p != k:
            A[k], A[p] = A[p], A[k]
        pv = A[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * pv - A[i][k] * A[k][j]) // prev
        prev = pv
    return A[n - 1][n - 1]


MATRICES = {
    "CASO3": [[2, 1, 3], [1, 4, 2], [3, 2, 5]],
    "CASO4": [[4, 1, 2, 3], [1, 5, 3, 2], [2, 3, 6, 1], [3, 2, 1, 7]],
    "CASO5": [[6, 1, 1, 2, 1], [1, 7, 2, 1, 2], [2, 1, 8, 1, 1],
              [1, 2, 1, 9, 2], [1, 1, 2, 1, 10]],
    "PIVOTE": [[0, 2, 1], [1, 3, 2], [2, 1, 4]],
    "SINGULAR": [[1, 2, 3], [2, 4, 6], [1, 1, 1]],
}
