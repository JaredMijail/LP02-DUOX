#!/usr/bin/env python3
"""Genera el documento de código, el documento completo y los PDF.

Requisitos: pandoc y typst.  Si typst no está en PATH, se busca en
TYPST, ~/.local/bin/typst y /tmp/opencode/tools/.../typst.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DOCS = os.path.join(RAIZ, "docs")
PDF = os.path.join(DOCS, "pdf")

SECCIONES = [
    "01_marco_teorico.md",
    "02_descripcion_justificacion.md",
    "03_diseno_pseudocodigo.md",
    "04_codigo_fuente.md",
    "05_manual_usuario_tecnico.md",
    "06_experimentacion_resultados.md",
]

FUENTES = [
    ("src/lib/ds.h", "asm", "Configuración, API común e instalación"),
    ("src/lib/chk.inc", "asm", "Servicios internos de validación y acceso"),
    ("src/lib/io.inc", "asm", "Impresión de enteros"),
    ("src/lib/vector.inc", "asm", "TAD vector y mezclas"),
    ("src/lib/matriz.inc", "asm", "TAD matriz y productos"),
    ("src/apps/humo.asm", "asm", "Prueba mínima"),
    ("src/apps/mezclas.asm", "asm", "Aplicación de mezclas"),
    ("src/apps/matrices.asm", "asm", "Aplicación de matrices"),
    ("src/apps/determinante.asm", "asm", "Aplicación de determinante"),
    ("src/apps/errores.asm", "asm", "Prueba de errores"),
    ("src/apps/datos/det3.inc", "asm", "Datos 3×3"),
    ("src/apps/datos/det4.inc", "asm", "Datos 4×4"),
    ("src/apps/datos/det5.inc", "asm", "Datos 5×5"),
    ("src/apps/datos/pivote.inc", "asm", "Datos con pivoteo"),
    ("src/apps/datos/singular.inc", "asm", "Datos singulares"),
    ("scripts/correr.py", "python", "Preprocesa, ensambla y ejecuta"),
    ("scripts/referencia.py", "python", "Modelos de referencia"),
    ("scripts/experimentos.py", "python", "Batería de experimentos"),
    ("Makefile", "make", "Automatización"),
    ("README.md", "markdown", "Guía rápida de la entrega"),
]


def cabecera(titulo: str, subtitulo: str) -> str:
    return f"""---
title: "{titulo}"
subtitle: "{subtitulo}"
author: "Ramirez Escalante Jared Mijail; Ospina Valderrama Sara Isabel; Lancheros Ramirez David Felipe; Rodriguez Bohorquez Gonzalo; Cristancho Alvarez Juan Manual; Hernandez Garcia Jorge Andres"
date: "Noviembre de 2026"
lang: es
---
"""


def generar_codigo() -> str:
    out = [cabecera("Código fuente completo", "Librería DUOXDS y aplicaciones — Tarea 33")]
    out.append("""
# 1. Contenido

Este documento reproduce el código fuente completo de la entrega. Los archivos
también están disponibles, sin formato, en `src/` y `scripts/`. La versión de
cada archivo es la que se compiló para generar los resultados del documento de
experimentación.

| Archivo | Líneas | Descripción |
| --- | ---: | --- |
""")
    for ruta, _leng, desc in FUENTES:
        p = os.path.join(RAIZ, ruta)
        n = sum(1 for _ in open(p, encoding="utf-8"))
        out.append(f"| `{ruta}` | {n} | {desc} |")
    out.append("\n# 2. Listados\n")
    for ruta, leng, desc in FUENTES:
        p = os.path.join(RAIZ, ruta)
        texto = open(p, encoding="utf-8").read()
        out.append(f"\n## `{ruta}`\n\n{desc}.\n\n````{leng}\n{texto}\n````\n")
    return "\n".join(out)


def quitar_yaml(texto: str) -> str:
    if texto.startswith("---\n"):
        fin = texto.find("\n---\n", 4)
        if fin != -1:
            return texto[fin + 5:]
    return texto


def generar_completo() -> str:
    out = [cabecera("Tarea 33 — Librería DUOXDS", "Documento completo: marco teórico, justificación, diseño, código, manuales y experimentación")]
    out.append("""
# Presentación

Este documento reúne los entregables de la Tarea 33 en el orden solicitado:
marco teórico, descripción y justificación, diseño, código fuente, manual de
usuario y técnico, y experimentación. Cada sección también existe como PDF
independiente en `docs/pdf/`.

**Integrantes:** Ramirez Escalante Jared Mijail, Ospina Valderrama Sara Isabel,
Lancheros Ramirez David Felipe, Rodriguez Bohorquez Gonzalo, Cristancho Alvarez
Juan Manual, Hernandez Garcia Jorge Andres.

""")
    for sec in SECCIONES:
        p = os.path.join(DOCS, sec)
        out.append(f"\n\n<!-- {sec} -->\n\n")
        out.append(quitar_yaml(open(p, encoding="utf-8").read()))
    return "\n".join(out)


def buscar_typst() -> str | None:
    for cand in [os.environ.get("TYPST"), shutil.which("typst"),
                 os.path.expanduser("~/.local/bin/typst"),
                 "/tmp/opencode/tools/typst-x86_64-unknown-linux-musl/typst"]:
        if cand and os.path.exists(cand):
            return cand
    return None


def pdf(md: str, salida: str, typst: str, toc: bool = True) -> None:
    cmd = ["pandoc", md, "-o", salida, "--pdf-engine=" + typst,
           "-V", "lang=es"]
    if toc:
        cmd.append("--toc")
        cmd += ["--toc-depth=3"]
    subprocess.run(cmd, check=True)
    print("  ", os.path.relpath(salida, RAIZ))


def main() -> int:
    os.makedirs(PDF, exist_ok=True)
    codigo = os.path.join(DOCS, "04_codigo_fuente.md")
    with open(codigo, "w", encoding="utf-8") as f:
        f.write(generar_codigo())
    print("Generado", os.path.relpath(codigo, RAIZ))

    completo = os.path.join(DOCS, "Tarea33_completo.md")
    with open(completo, "w", encoding="utf-8") as f:
        f.write(generar_completo())
    print("Generado", os.path.relpath(completo, RAIZ))

    typst = buscar_typst()
    if not typst:
        print("No se encontró typst: se generaron los Markdown pero no los PDF.")
        print("Instale typst (https://typst.app) o defina TYPST=/ruta/typst.")
        return 0

    print("Generando PDF con", typst)
    for sec in SECCIONES:
        nombre = os.path.splitext(sec)[0]
        pdf(os.path.join(DOCS, sec), os.path.join(PDF, nombre + ".pdf"), typst,
            toc=(sec != "03_diseno_pseudocodigo.md"))
    pdf(completo, os.path.join(PDF, "Tarea33_completo.pdf"), typst, toc=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
