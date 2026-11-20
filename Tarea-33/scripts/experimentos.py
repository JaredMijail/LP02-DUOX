#!/usr/bin/env python3
"""Bateria de experimentos de la Tarea 33.

Ejecuta las tres aplicaciones en varios escenarios, guarda las salidas en
pruebas/resultados/ y contrasta cada resultado con un modelo de referencia
en Python.  Genera resumen.csv y verificacion.txt.
"""
from __future__ import annotations

import csv
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

import correr                 # noqa: E402
import referencia as ref      # noqa: E402

BUILD = os.path.join(RAIZ, "build", "experimentos")
RES = os.path.join(RAIZ, "pruebas", "resultados")
APP = os.path.join(RAIZ, "src", "apps")

CASOS = [
    # nombre, app, defines, tipo
    ("mezclas_n8", "mezclas.asm", ["N=8"], "mezclas", 8),
    ("mezclas_n16", "mezclas.asm", ["N=16"], "mezclas", 16),
    ("mezclas_n32", "mezclas.asm", ["N=32"], "mezclas", 32),
    ("mezclas_n32_rapido", "mezclas.asm", ["N=32", "DS_SIN_COMPROBACION"],
     "mezclas", 32),
    ("matrices_3x3", "matrices.asm", [], "matrices", (3, 3, 3)),
    ("matrices_4x4", "matrices.asm", ["MF=4", "MC=4", "NC=4"], "matrices", (4, 4, 4)),
    ("matrices_6x6", "matrices.asm", ["MF=6", "MC=6", "NC=6"], "matrices", (6, 6, 6)),
    ("matrices_2x3x4", "matrices.asm", ["MF=2", "MC=3", "NC=4"], "matrices", (2, 3, 4)),
    ("det_3x3", "determinante.asm", ["CASO3"], "det", "CASO3"),
    ("det_4x4", "determinante.asm", ["CASO4"], "det", "CASO4"),
    ("det_5x5", "determinante.asm", ["CASO5"], "det", "CASO5"),
    ("det_pivote", "determinante.asm", ["PIVOTE"], "det", "PIVOTE"),
    ("det_singular", "determinante.asm", ["SINGULAR"], "det", "SINGULAR"),
    ("errores_rango", "errores.asm", [], "errores", None),
]


def lineas(salida: str) -> list[str]:
    return [l for l in salida.splitlines() if l.strip()]


def verificar(tipo: str, dato, salida: str) -> list[tuple[str, bool, str]]:
    ls = lineas(salida)
    res: list[tuple[str, bool, str]] = []

    def check(nombre: str, ok: bool, detalle: str = "") -> None:
        res.append((nombre, ok, detalle))

    if tipo == "mezclas":
        n = dato
        xs = ref.lcg(n)
        ordenado, comp = ref.merge_sort_contado(xs)
        esperado = {
            "N": f"N={n}",
            "ENTRADA": f"ENTRADA: {ref.vec(xs)}",
            "SALIDA": f"SALIDA:  {ref.vec(ordenado)}",
            "COMPARACIONES": f"COMPARACIONES={comp}",
            "ORDENADO": "ORDENADO=SI",
            "ESTADO": "ESTADO=0",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    elif tipo == "matrices":
        mf, mc, nc = dato
        e = ref.matriz_producto(mf, mc, nc)
        for k, v in e.items():
            check(k, v in ls, v)
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "det":
        M = ref.MATRICES[dato]
        d = ref.det_bareiss(M)
        # El signo de las permutaciones se calcula con la paridad de la
        # permutacion de filas; el modelo de referencia lo obtiene con la
        # definicion por permutaciones.
        import itertools
        n = len(M)
        exacto = 0
        for p in itertools.permutations(range(n)):
            inv = sum(1 for i in range(n) for j in range(i + 1, n) if p[i] > p[j])
            prod = 1
            for i in range(n):
                prod *= M[i][p[i]]
            exacto += (-1 if inv % 2 else 1) * prod
        check("N", f"N={n}" in ls, f"N={n}")
        check("DET", f"DET={exacto}" in ls, f"DET={exacto}")
        sing = "SI" if exacto == 0 else "NO"
        check("SINGULAR", f"SINGULAR={sing}" in ls, f"SINGULAR={sing}")
        check("ESTADO", "ESTADO=0" in ls, "ESTADO=0")
    elif tipo == "errores":
        esperado = {
            "E1_INDICE": "E1_INDICE=2",
            "E2_SET": "E2_SET=2",
            "E3_VALIDO": "E3_VALIDO=0",
            "E4_HANDLE": "E4_HANDLE=1",
            "E5_CAPACIDAD": "E5_CAPACIDAD=3",
            "E6_FILA": "E6_FILA=6",
            "E7_VALIDO": "E7_VALIDO=0",
            "E8_DIMENSION": "E8_DIMENSION=4",
        }
        for k, v in esperado.items():
            check(k, v in ls, v)
    return res


def main() -> int:
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    filas = []
    fallos = 0
    detalle_verif: list[str] = []

    for nombre, app, defines, tipo, dato in CASOS:
        plano = os.path.join(BUILD, nombre + ".asm")
        correr.preprocesar(os.path.join(APP, app), plano, defines)
        r = correr.ejecutar_asm(plano, BUILD, nombre)
        ruta_txt = os.path.join(RES, nombre + ".txt")
        with open(ruta_txt, "w", encoding="utf-8") as f:
            f.write(f"# caso: {nombre}\n")
            f.write(f"# app: {app}\n")
            f.write(f"# defines: {' '.join(defines) if defines else '(ninguno)'}\n")
            f.write(f"# instrucciones: {r['pasos']}\n")
            f.write(f"# tiempo_s: {r['segundos']:.6f}\n")
            f.write(f"# bytes: {r['bytes']} ({r['inicio']}-{r['fin']})\n\n")
            f.write(r["salida"])

        checks = verificar(tipo, dato, r["salida"])
        ok = all(c[1] for c in checks) and r["salida"].strip() != ""
        if not ok:
            fallos += 1
        detalle_verif.append(f"== {nombre} ==")
        for cnombre, cok, cdet in checks:
            detalle_verif.append(f"  [{'OK' if cok else 'FALLA'}] {cnombre}: {cdet}")
            if not cok:
                detalle_verif.append(f"    salida real:\n{r['salida']}")
        detalle_verif.append("")

        filas.append({
            "caso": nombre,
            "app": app,
            "defines": " ".join(defines),
            "instrucciones": r["pasos"],
            "tiempo_s": f"{r['segundos']:.6f}",
            "bytes": r["bytes"],
            "verificacion": "OK" if ok else "FALLA",
        })

    with open(os.path.join(RES, "resumen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    with open(os.path.join(RES, "verificacion.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(detalle_verif))

    print("\n".join(f"{x['caso']:22s} {str(x["instrucciones"]):>10s} instr  "
                    f"{x['tiempo_s']:>9s} s  {x['verificacion']}"
                    for x in filas))
    print(f"\nCasos: {len(filas)}   Fallos: {fallos}")
    print(f"Resultados en {RES}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
