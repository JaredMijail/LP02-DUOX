"""
correr_escenarios.py - Experimentación del proyecto final (gestión manual de
memoria con malloc/free en DUOS).

Hace dos cosas:

1. Ejecuta los cuatro escenarios (`escenario*.asm`) en el emulador DUOS con la
   biblioteca `memoria.lib`. En cada etiqueta `foto_N` del programa toma una
   foto del montículo (bloques, lista libre, uso y fragmentación) y al final
   compara la salida del programa con la esperada.

2. Mide el costo, en instrucciones ejecutadas, de `malloc` y `free` según la
   cantidad de bloques en la lista libre (experimento 5).

Los resultados quedan en `resultados/`. Uso, desde la raíz del repositorio:

    py 06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py
"""
from __future__ import annotations

import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
for _d in (os.path.join(RAIZ, "05_emulador_duos"),
           os.path.join(RAIZ, "03_ensamblador"),
           os.path.join(RAIZ, "04_cargador")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from ensamblador import ensamblar_archivo          # noqa: E402
from ejecutar import nueva_maquina                 # noqa: E402
from monticulo import analizar, resumen, mapa_texto  # noqa: E402

RESULTADOS = os.path.join(AQUI, "resultados")
MAX_PASOS = 5_000_000

# Salida esperada de cada escenario (calculada a mano en el documento de
# pruebas; si cambia el asignador, el script lo avisa).
ESPERADO = {
    "escenario1_arreglo_dinamico": [
        "malloc(40) -> v = 0xEFD0",
        "v = 11 22 33 44 55 ",
        "suma = 165",
        "free(v) -> estado 0",
        "free(null) -> estado 0",
        "base del monticulo = 0xF000",
    ],
    "escenario2_lista_enlazada": [
        "lista inicial:  50 40 30 20 10 ",
        "free(nodo 30) en 0xEFA8 -> estado 0",
        "sin el 30:      50 40 20 10 ",
        "malloc(16) para el 99 -> 0xEFA8 (reutiliza el hueco del 30)",
        "con el 99:      99 50 40 20 10 ",
        "liberar todo -> errores 0, base del monticulo = 0xF000",
    ],
    "escenario3_fragmentacion": [
        "malloc(32) -> 0xEFD8",
        "malloc(64) -> 0xEF88",
        "malloc(32) -> 0xEF58",
        "malloc(64) -> 0xEF08",
        "malloc(32) -> 0xEED8",
        "free(0xEF88) -> estado 0",
        "free(0xEF08) -> estado 0",
        "malloc(16) -> 0xEF08",
        "free(0xEF58) -> estado 0",
        "malloc(128) -> 0xEF28",
        "base tras malloc(128) = 0xEED0",
        "free(0xEF08) -> estado 0",
        "free(0xEF28) -> estado 0",
        "free(0xEFD8) -> estado 0",
        "free(0xEED8) -> estado 0",
        "base final = 0xF000",
    ],
    "escenario4_errores_limites": [
        "malloc(24) -> 0xEFE0, estado 0",
        "malloc(24) -> 0xEFB8, estado 0",
        "free(p)          -> estado 0",
        "free(p) otra vez -> estado 3",
        "free(q + 8)      -> estado 3",      # hallazgo: lo correcto sería 2
        "free(q)          -> estado 0",
        "free(q) otra vez -> estado 2",
        "base = 0xF000",
        "free(12345)      -> estado 2",
        "free(0x2000)     -> estado 2",
        "malloc(-8) -> null, estado 1",
        "malloc(60000) -> null, estado 1",
        "base sin cambios = 0xF000",
        "bloques de 1024 B reservados = 45",
        "ultimo malloc(1024) -> null, estado 1",
        None,                                 # direcciones de pila: dependen del tamaño del programa
        None,
        "liberar los bloques -> errores 0, base final = 0xF000",
    ],
}


# --------------------------------------------------------------------------
def ensamblar(ruta: str):
    codigo, sym, ens = ensamblar_archivo(ruta)
    return bytes(codigo), sym


def foto(emu, sym) -> tuple[str, dict]:
    base = emu.leer_mem(sym["dx_MM_BASE"])
    bloques, errores = analizar(emu.ram, base)
    r = resumen(bloques)
    libre = emu.leer_mem(sym["dx_MM_LIBRE"])
    cab = (f"base=0x{base:04X}  lista_libre=0x{libre:04X}  bloques={r['bloques']} "
           f"(ocupados={r['ocupados']}, libres={r['libres']})  "
           f"payload usado={r['bytes_usados']} B  libre={r['bytes_libres']} B  "
           f"mayor hueco={r['mayor_libre'] * 8} B  fragmentacion={r['fragmentacion']:.1f}%")
    return cab + "\n" + mapa_texto(bloques, errores), r


def correr_con_fotos(codigo: bytes, sym: dict):
    """Ejecuta hasta HALT y toma una foto al llegar a cada etiqueta foto_N."""
    fotos_dir = {v: k for k, v in sym.items() if k.startswith("foto_")}
    emu = nueva_maquina(codigo)
    pasos, fotos = 0, []
    while pasos < MAX_PASOS:
        if emu.PC in fotos_dir:
            texto, r = foto(emu, sym)
            fotos.append((fotos_dir[emu.PC], pasos, texto, r))
        if not emu.paso():
            break
        pasos += 1
    else:
        raise RuntimeError("no llegó a HALT")
    return emu, pasos + 1, fotos


def escenarios() -> int:
    fallos = 0
    for nombre in sorted(ESPERADO):
        ruta = os.path.join(AQUI, nombre + ".asm")
        codigo, sym = ensamblar(ruta)
        emu, pasos, fotos = correr_con_fotos(codigo, sym)
        salida = emu.salida.splitlines()
        esperado = ESPERADO[nombre]
        ok = len(salida) == len(esperado) and all(
            e is None or e == s for e, s in zip(esperado, salida))
        fallos += not ok
        lineas = [f"Escenario: {nombre}.asm",
                  f"Imagen: {len(codigo)} bytes en 0x1000-0x{0x1000 + len(codigo) - 1:04X}"
                  f"  (__FIN_IMAGEN = 0x{sym['__FIN_IMAGEN']:04X})"
                  if "__FIN_IMAGEN" in sym else f"Imagen: {len(codigo)} bytes",
                  f"Instrucciones ejecutadas hasta HALT: {pasos:,}",
                  f"Salida comparada con la esperada: {'OK' if ok else 'DIFERENTE'}",
                  "", "--- Salida del programa ---", emu.salida.rstrip(), ""]
        for etiqueta, paso, texto, _r in fotos:
            lineas += [f"--- {etiqueta} (instrucción {paso:,}) ---", texto, ""]
        os.makedirs(RESULTADOS, exist_ok=True)
        with open(os.path.join(RESULTADOS, nombre + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lineas).rstrip() + "\n")
        print(f"  {'ok   ' if ok else 'FALLO'} {nombre}: {pasos:,} instrucciones, "
              f"{len(fotos)} fotos del montículo")
        if not ok:
            for e, s in zip(esperado + [None] * len(salida), salida):
                if e is not None and e != s:
                    print(f"        esperado: {e!r}\n        obtenido: {s!r}")
    return fallos


# --------------------------------------------------------------------------
# Experimento 5: costo de malloc/free según el largo de la lista libre
# --------------------------------------------------------------------------
def _programa_medicion(n: int, pedido: int) -> str:
    """n huecos de 16 B (separados por bloques ocupados) en la lista libre y,
    entre med_ini y med_fin, un único malloc(pedido)."""
    lin = ["#include <memoria>",
           "    PUSH 0x3000", "    STORE dx_MM_STACK"]
    for i in range(n):
        for v in (f"h{i}", f"s{i}"):
            lin += ["    PUSH 16", "    STORE dx_MM_SIZE", "    CALL dx_mm_malloc",
                    "    LOAD dx_MM_RES", f"    STORE {v}"]
    for i in range(n):
        lin += [f"    LOAD h{i}", "    STORE dx_MM_ARG", "    CALL dx_mm_free"]
    lin += ["med_ini:",
            f"    PUSH {pedido}", "    STORE dx_MM_SIZE", "    CALL dx_mm_malloc",
            "    LOAD dx_MM_RES", "    STORE pm",
            "med_fin:",
            "    LOAD pm", "    STORE dx_MM_ARG",
            "lib_ini:",
            "    CALL dx_mm_free",
            "lib_fin:",
            "    HALT"]
    variables = ["pm"] + [f"h{i}" for i in range(n)] + [f"s{i}" for i in range(n)]
    lin.append(".VAR " + ", ".join(variables))
    return "\n".join(lin) + "\n"


def _medir(n: int, pedido: int) -> tuple[int, int, int]:
    """(instrucciones de malloc, instrucciones de free, bloques en la lista libre)."""
    with tempfile.NamedTemporaryFile("w", suffix=".asm", delete=False,
                                     encoding="utf-8") as f:
        f.write(_programa_medicion(n, pedido))
        ruta = f.name
    try:
        codigo, sym = ensamblar(ruta)
    finally:
        os.unlink(ruta)
    marcas = {sym[k]: k for k in ("med_ini", "med_fin", "lib_ini", "lib_fin")}
    emu = nueva_maquina(codigo)
    pasos, en = 0, {}
    lista = 0
    while pasos < MAX_PASOS:
        if emu.PC in marcas:
            en[marcas[emu.PC]] = pasos
            if marcas[emu.PC] == "med_ini":
                base = emu.leer_mem(sym["dx_MM_BASE"])
                bloques, _ = analizar(emu.ram, base)
                lista = sum(1 for b in bloques if not b.usado)
        if not emu.paso():
            break
        pasos += 1
    # se restan las instrucciones de preparación (PUSH/STORE/LOAD/STORE)
    return (en["med_fin"] - en["med_ini"] - 4,
            en["lib_fin"] - en["lib_ini"],
            lista)


def rendimiento() -> list[str]:
    filas = ["Experimento 5: costo de malloc y free según el largo de la lista libre",
             "(instrucciones DUOS ejecutadas dentro de dx_mm_malloc / dx_mm_free)",
             "",
             "Caso A: malloc(64) que NO cabe en ningún hueco de 16 B -> recorre toda",
             "        la lista (peor caso del primer ajuste) y luego extiende la base.",
             "Caso B: malloc(16) que cabe en el primer hueco de la lista (mejor caso).",
             "",
             f"{'huecos':>7} {'malloc A':>9} {'free A':>7} {'malloc B':>9} {'free B':>7}"]
    datos = []
    for n in (0, 1, 2, 4, 8, 16, 24, 32, 40, 48, 56, 64):
        ma, fa, lista = _medir(n, 64)
        mb, fb, _ = _medir(n, 16) if n else (None, None, 0)
        datos.append((n, ma, fa, mb, fb))
        filas.append(f"{lista:>7} {ma:>9} {fa:>7} "
                     f"{'-' if mb is None else mb:>9} {'-' if fb is None else fb:>7}")
    # ajuste lineal del peor caso: costo = a + b * n
    xs = [d[0] for d in datos]
    ys = [d[1] for d in datos]
    m = len(xs)
    sx, sy = sum(xs), sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    b = (m * sxy - sx * sy) / (m * sxx - sx * sx)
    a = (sy - b * sx) / m
    filas += ["",
              f"Ajuste lineal del caso A: instrucciones ~ {a:.1f} + {b:.2f} * huecos",
              "Lectura: el costo del peor caso crece linealmente con la lista libre",
              "(O(n)); el mejor caso y free no dependen de n (O(1))."]
    return filas


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    print("Escenarios del proyecto final (memoria dinámica)")
    fallos = escenarios()
    print("Experimento 5: rendimiento de malloc/free")
    filas = rendimiento()
    with open(os.path.join(RESULTADOS, "experimento5_rendimiento.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(filas) + "\n")
    print("\n".join("  " + x for x in filas[7:]))
    print(f"\n{'OK' if not fallos else 'FALLOS'}: {4 - fallos} de 4 escenarios coinciden "
          f"con lo esperado. Resultados en {os.path.relpath(RESULTADOS, RAIZ)}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
