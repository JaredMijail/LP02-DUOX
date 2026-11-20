#!/usr/bin/env python3
"""Preprocesa, ensambla y ejecuta una aplicacion de la Tarea 33.

Ejemplo:
    python3 scripts/correr.py src/apps/mezclas.asm -D N=16 --nombre mezclas16
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
REPO = os.path.dirname(RAIZ)
DUOX = os.path.join(REPO, "src", "lp02_duox")
PP = os.path.join(REPO, "preprocesador", "pp")

sys.path.insert(0, DUOX)
import ejecutar as ej                      # noqa: E402
from ensamblador import ensamblar_archivo, a_hex   # noqa: E402


def preprocesar(app: str, salida: str, defines: list[str]) -> None:
    if not os.path.exists(PP):
        subprocess.run(["make", "-C", os.path.join(REPO, "preprocesador")], check=True)
    cmd = [PP,
           "-I", os.path.join(RAIZ, "src", "lib"),
           "-I", os.path.join(REPO, "src", "lp02_duox", "asm"),
           "-I", os.path.join(RAIZ, "src", "apps"),
           "-o", salida]
    for d in defines:
        cmd += ["-D", d]
    cmd.append(app)
    subprocess.run(cmd, check=True)


def ejecutar_asm(ruta_asm: str, directorio: str, nombre: str) -> dict:
    codigo, _simbolos, ens = ensamblar_archivo(ruta_asm)
    os.makedirs(directorio, exist_ok=True)
    with open(os.path.join(directorio, nombre + ".hex"), "w") as f:
        f.write(a_hex(codigo))
    with open(os.path.join(directorio, nombre + ".lst"), "w", encoding="utf-8") as f:
        f.write(ens.listado(codigo) + "\n")

    emu = ej.nueva_maquina(bytes(codigo), silencio=True)
    t0 = time.perf_counter()
    pasos = ej.correr(emu)
    segundos = time.perf_counter() - t0
    return {
        "salida": emu.salida,
        "pasos": pasos,
        "segundos": segundos,
        "bytes": len(codigo),
        "inicio": "0x1000",
        "fin": f"0x{0x1000 + len(codigo) - 1:04X}",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--nombre", default=None)
    ap.add_argument("--build", default=os.path.join(RAIZ, "build"))
    ap.add_argument("-D", dest="defines", action="append", default=[])
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    nombre = args.nombre or os.path.splitext(os.path.basename(args.app))[0]
    os.makedirs(args.build, exist_ok=True)
    plano = os.path.join(args.build, nombre + ".asm")
    preprocesar(args.app, plano, args.defines)
    r = ejecutar_asm(plano, args.build, nombre)
    r["nombre"] = nombre
    r["app"] = args.app
    r["defines"] = args.defines

    print(r["salida"], end="" if r["salida"].endswith("\n") else "\n")
    print(f"[Tarea33] {nombre}: {r['pasos']:,} instrucciones, "
          f"{r['segundos']:.3f} s, {r['bytes']} bytes ({r['inicio']}-{r['fin']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
