"""
Mapeo de las 40 instrucciones de la biblioteca mate a instrucciones nativas DUOS.

Carga la biblioteca precompilada bibliotecas/mate.lib (con macros.lib y fpu.lib)
y expande cada macro por separado con el mismo expansor de ensamblador.py;
cuenta las instrucciones nativas que genera: mnemónico, opcode, bytes, y
cuántas son llamadas a subrutinas (PUSH n ; INT). También mide las subrutinas
y los datos de MATE_RUTINAS, que ya vienen ensamblados dentro de mate.lib (se
pagan una sola vez por programa), y la macro de instalación MATE_INSTALL. Los
resultados alimentan las tablas de docs/mapeo_ensamblador.md.

Uso (desde src/lp02_duox):
    py pruebas/mapeo_mate.py              # tablas resumen
    py pruebas/mapeo_mate.py FABSV IPARV  # listado nativo completo de esas macros
"""
from __future__ import annotations

import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
EMU = os.path.dirname(AQUI)
RAIZ = os.path.dirname(EMU)
sys.path.insert(0, os.path.join(RAIZ, "03_ensamblador"))

from ensamblador import BIBLIOTECAS, Ensamblador, Linea, ISA  # noqa: E402

MATE = os.path.join(BIBLIOTECAS, "mate.lib")

# número, macro y una llamada de ejemplo (los operandos son nombres de variables)
LLAMADAS = [
    (1, "IABSV", "d, a"), (2, "INEGV", "d, a"), (3, "ISGNV", "d, a"),
    (4, "IMINV", "d, a, b"), (5, "IMAXV", "d, a, b"), (6, "ICLAMPV", "d, a, lo, hi"),
    (7, "IPOTV", "d, b, e"), (8, "IFACTV", "d, n"), (9, "IMCDV", "d, a, b"),
    (10, "IMCMV", "d, a, b"), (11, "IRAIZV", "d, a"), (12, "IPARV", "d, a"),
    (13, "IPROMV", "d, a, b"), (14, "IDIVSV", "d, a, b"), (15, "IMODSV", "d, a, b"),
    (16, "IDISTV", "d, a, b"), (17, "IPRIMOV", "d, n"), (18, "ICOMBV", "d, n, k"),
    (19, "ILOG2V", "d, a"), (20, "IFIBV", "d, n"),
    (21, "FABSV", "d, x"), (22, "FNEGV", "d, x"), (23, "FSQRV", "d, x"),
    (24, "FSQRTV", "d, x"), (25, "FPOTIV", "d, x, n"), (26, "FMINV", "d, x, y"),
    (27, "FMAXV", "d, x, y"), (28, "FRECV", "d, x"), (29, "FEXPV", "d, x"),
    (30, "FLNV", "d, x"), (31, "FPOTV", "d, x, y"), (32, "FSINV", "d, x"),
    (33, "FCOSV", "d, x"), (34, "FTANV", "d, x"), (35, "FPROMV", "d, x, y"),
    (36, "FHIPOTV", "d, x, y"), (37, "FCLAMPV", "d, x, lo, hi"), (38, "FSGNV", "d, x"),
    (39, "FTRUNCV", "d, x"), (40, "FFLOORV", "d, x"),
]

# primera etiqueta de cada bloque de MATE_RUTINAS -> (vector(es), descripción)
BLOQUES = {
    "mt_rut_sqrt": ("2 V_MSQRT", "raiz cuadrada (Heron)"),
    "mt_rut_exp": ("3 V_MEXP", "e^x (Taylor + reduccion)"),
    "mt_rut_ln": ("4 V_MLN", "ln x (serie de atanh)"),
    "mt_rut_sin": ("5 V_MSIN, 6 V_MCOS", "sen / cos (codigo compartido)"),
    "mt_rut_mcm": ("7 V_MMCM", "MCM"),
    "MT_CERO": ("-", "constantes y temporales (.DOUBLE/.WORD/.VAR)"),
}


def _ensamblador() -> Ensamblador:
    """Ensamblador con la biblioteca mate (y sus dependencias) ya cargada."""
    ens = Ensamblador()
    ens._cargar_biblioteca(MATE, Linea(".BIBLIOTECA", "mapeo_mate.py", 0))
    return ens


def _lineas(llamada: str) -> list:
    """Textos ya expandidos de una llamada (instrucciones, etiquetas y directivas)."""
    ens = _ensamblador()
    return [ln.texto.strip() for ln in ens._expandir([Linea(llamada, MATE, 0)])]


def _es_etiqueta(txt: str) -> bool:
    return txt.endswith(":") and " " not in txt


def expandir(llamada: str) -> list:
    """Devuelve las instrucciones nativas (mnemónico, texto) de una llamada."""
    return [(t.split(None, 1)[0].upper(), t) for t in _lineas(llamada) if not _es_etiqueta(t)]


def resumen(nativas: list) -> tuple:
    cuenta = Counter(m for m, _ in nativas)
    total = sum(ISA[m][1] * n for m, n in cuenta.items())
    detalle = ", ".join(f"{m} {ISA[m][0]:02X}/{ISA[m][1]} ×{n}"
                        for m, n in sorted(cuenta.items(), key=lambda x: -x[1]))
    return len(nativas), total, cuenta["INT"], detalle


def bloques_rutinas() -> list:
    """Mide cada bloque de MATE_RUTINAS dentro de mate.lib: [(etiqueta,
    instrucciones, bytes)]. Usa las filas LINEA de la biblioteca."""
    lib = [b for b in _ensamblador().bibliotecas if b.nombre == "mate"][0]
    inicio = sorted((lib.globales[e], e) for e in BLOQUES)
    filas = []
    for k, (desde, etiqueta) in enumerate(inicio):
        hasta = inicio[k + 1][0] if k + 1 < len(inicio) else len(lib.codigo)
        n = total = 0
        for d, tam, _origen, txt in lib.lineas:
            if desde <= d < hasta:
                total += tam
                if not txt.strip().upper().startswith((".WORD", ".DOUBLE", ".VAR")):
                    n += 1
        filas.append((etiqueta, n, total))
    return filas


def main():
    pedidas = [a.upper() for a in sys.argv[1:]]
    if pedidas:
        for num, nombre, ops in LLAMADAS:
            if nombre not in pedidas:
                continue
            nativas = expandir(f"{nombre} {ops}")
            print(f"; {num}. {nombre} {ops}")
            for m, txt in nativas:
                op, tam, _ = ISA[m]
                print(f"    {txt:<36} ; {op:02X}  {tam:>2} B")
            n, total, _, _ = resumen(nativas)
            print(f"; {n} instrucciones, {total} bytes\n")
        return

    print("| # | Macro | Instr. | Bytes | Llamadas INT | Detalle (mnemónico opcode/bytes ×veces) |")
    print("|---|---|---|---|---|---|")
    suma = 0
    for num, nombre, ops in LLAMADAS:
        n, total, ints, detalle = resumen(expandir(f"{nombre} {ops}"))
        suma += total
        print(f"| {num} | {nombre} | {n} | {total} | {ints} | {detalle} |")
    print(f"\nUna expansion de cada una de las 40: {suma} bytes\n")

    print("| Bloque de MATE_RUTINAS | Vector(es) | Contenido | Instr. | Bytes |")
    print("|---|---|---|---|---|")
    fijo = 0
    for etiqueta, n, total in bloques_rutinas():
        vec, desc = BLOQUES[etiqueta]
        fijo += total
        print(f"| {etiqueta} | {vec} | {desc} | {n} | {total} |")
    n, total, _, _ = resumen(expandir("MATE_INSTALL"))
    print(f"| MATE_INSTALL | - | instala vectores 2-7 y 16-29 (incluye FPU_INSTALL) | {n} | {total} |")
    print(f"\nCosto fijo de la libreria por programa (MATE_RUTINAS + MATE_INSTALL): "
          f"{fijo + total} bytes (sin contar fpu.lib)")


if __name__ == "__main__":
    main()
