"""
prueba_memoria.py - Pruebas del gestor manual del montículo (malloc/free).

Se ejecutan programas de ensamblador que usan `memoria.lib` y se revisa:
  * reservas, direcciones y cabeceras/pies;
  * reutilización de bloques libres;
  * división de un bloque;
  * coalescencia con el vecino izquierdo/derecho;
  * free(null), doble free, puntero inválido y agotamiento;
  * el lector que usa el visor (monticulo.py).

Uso (desde la raíz del repositorio):
    python3 05_emulador_duos/pruebas/prueba_memoria.py
"""
from __future__ import annotations

import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
EMU = os.path.dirname(AQUI)
RAIZ = os.path.dirname(EMU)
for _d in (EMU, os.path.join(RAIZ, "03_ensamblador"), os.path.join(RAIZ, "04_cargador")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from ensamblador import ensamblar_archivo        # noqa: E402
from ejecutar import correr, nueva_maquina      # noqa: E402
from monticulo import analizar, resumen, mapa_texto  # noqa: E402

fallos = 0


def check(nombre: str, ok: bool, detalle: str = "") -> None:
    global fallos
    print(f"  {'ok   ' if ok else 'FALLO'} {nombre}"
          + ("" if ok or not detalle else f": {detalle}"))
    if not ok:
        fallos += 1


def ejecutar(cuerpo: str):
    """Ensambla y ejecuta un programa con memoria.lib; devuelve (emu, sym)."""
    fuente = ("#include <memoria>\n"
              "    PUSH 0x3000\n"
              "    STORE dx_MM_STACK\n"
              + cuerpo +
              "    HALT\n")
    with tempfile.NamedTemporaryFile("w", suffix=".asm", delete=False) as f:
        f.write(fuente)
        ruta = f.name
    try:
        codigo, sym, _ens = ensamblar_archivo(ruta)
    finally:
        os.unlink(ruta)
    emu = nueva_maquina(bytes(codigo))
    correr(emu, max_pasos=2_000_000)
    return emu, sym


def mem(emu, sym, nombre: str) -> int:
    return emu.leer_mem(sym[nombre])


def reservar(nombre: str, tam: int) -> str:
    return (f"    PUSH {tam}\n"
            f"    STORE dx_MM_SIZE\n"
            f"    CALL dx_mm_malloc\n"
            f"    LOAD dx_MM_RES\n"
            f"    STORE {nombre}\n")


def liberar(nombre: str) -> str:
    return (f"    LOAD {nombre}\n"
            f"    STORE dx_MM_ARG\n"
            f"    CALL dx_mm_free\n")


def t_basico():
    print("Reservas y formato de bloques")
    emu, sym = ejecutar(
        reservar("p1", 24) + reservar("p2", 16) +
        "    .VAR p1, p2\n")
    p1, p2 = mem(emu, sym, "p1"), mem(emu, sym, "p2")
    check("dos punteros distintos", p1 != p2, f"{p1:04X} == {p2:04X}")
    check("malloc devuelve bloques alineados", p1 % 8 == 0 and p2 % 8 == 0)
    check("estado OK", mem(emu, sym, "dx_MM_STATUS") == 0)
    base = mem(emu, sym, "dx_MM_BASE")
    bloques, errores = analizar(emu.ram, base)
    check("el lector ve dos bloques ocupados", len(bloques) == 2 and not errores,
          mapa_texto(bloques, errores))
    check("los bloques no se solapan", bloques[0].fin == bloques[1].dir)
    check("tamaños 5 y 4 palabras",
          sorted(b.tam_palabras for b in bloques) == [4, 5],
          str([(b.dir, b.tam_palabras) for b in bloques]))
    r = resumen(bloques)
    check("resumen: 5 palabras de payload usadas", r["palabras_usadas"] == 5, str(r))
    check("cabeza libre nula", mem(emu, sym, "dx_MM_LIBRE") == 0)


def t_reuso():
    print("Reutilización de un bloque libre")
    emu, sym = ejecutar(
        reservar("p1", 24) + reservar("p2", 16) +
        liberar("p1") + reservar("p3", 16) +
        "    .VAR p1, p2, p3\n")
    p1, p2, p3 = (mem(emu, sym, n) for n in ("p1", "p2", "p3"))
    check("malloc reutiliza el bloque liberado", p3 == p1,
          f"p1={p1:04X} p3={p3:04X}")
    check("el otro bloque sigue distinto", p2 != p3)
    check("estado OK", mem(emu, sym, "dx_MM_STATUS") == 0)


def t_division():
    print("División de un bloque libre")
    emu, sym = ejecutar(
        reservar("p1", 16) + reservar("p2", 64) + reservar("p3", 16) +
        liberar("p2") + reservar("p4", 16) +
        "    .VAR p1, p2, p3, p4\n")
    p2, p4 = mem(emu, sym, "p2"), mem(emu, sym, "p4")
    check("la parte baja del bloque se reutiliza", p4 == p2,
          f"p2={p2:04X} p4={p4:04X}")
    base = mem(emu, sym, "dx_MM_BASE")
    bloques, errores = analizar(emu.ram, base)
    libres = [b for b in bloques if not b.usado]
    check("queda un bloque libre por el resto", len(libres) == 1 and not errores,
          mapa_texto(bloques, errores))
    check("el resto tiene 6 palabras", libres and libres[0].tam_palabras == 6,
          str([(b.dir, b.tam_palabras, b.usado) for b in bloques]))


def t_coalescencia():
    print("Coalescencia de bloques vecinos")
    emu, sym = ejecutar(
        reservar("a", 16) + reservar("b", 16) + reservar("c", 16) +
        liberar("b") + liberar("a") + reservar("d", 40) +
        "    .VAR a, b, c, d\n")
    b, d = mem(emu, sym, "b"), mem(emu, sym, "d")
    check("malloc grande reutiliza A+B fusionados", d == b,
          f"b={b:04X} d={d:04X}")
    base = mem(emu, sym, "dx_MM_BASE")
    bloques, errores = analizar(emu.ram, base)
    check("sin errores de formato", not errores, mapa_texto(bloques, errores))
    check("quedan dos bloques ocupados", len(bloques) == 2 and all(b.usado for b in bloques),
          str([(b.dir, b.tam_palabras, b.usado) for b in bloques]))


def t_errores():
    print("Errores y casos límite")
    emu, sym = ejecutar(
        reservar("a", 16) + reservar("b", 16) +
        liberar("a") + liberar("a") +
        "    .VAR a, b\n")
    check("doble free se detecta", mem(emu, sym, "dx_MM_STATUS") == 3,
          str(mem(emu, sym, "dx_MM_STATUS")))

    emu, sym = ejecutar(
        "    PUSH 0x1234\n"
        "    STORE dx_MM_ARG\n"
        "    CALL dx_mm_free\n")
    check("free de puntero inválido se detecta", mem(emu, sym, "dx_MM_STATUS") == 2,
          str(mem(emu, sym, "dx_MM_STATUS")))

    emu, sym = ejecutar(
        reservar("a", 16) +
        "    LOAD a\n"
        "    PUSH 8\n"
        "    ADD\n"
        "    STORE dx_MM_ARG\n"
        "    CALL dx_mm_free\n"
        "    .VAR a\n")
    check("free de puntero interior se clasifica como inválido",
          mem(emu, sym, "dx_MM_STATUS") == 2,
          str(mem(emu, sym, "dx_MM_STATUS")))

    emu, sym = ejecutar(
        "    PUSH 0\n"
        "    STORE dx_MM_ARG\n"
        "    CALL dx_mm_free\n")
    check("free(null) no hace nada", mem(emu, sym, "dx_MM_STATUS") == 0)

    emu, sym = ejecutar(
        "    PUSH 0xEFF0\n"
        "    STORE dx_MM_STACK\n"
        "    PUSH 20000\n"
        "    STORE dx_MM_SIZE\n"
        "    CALL dx_mm_malloc\n")
    check("agotamiento: no invade la pila", mem(emu, sym, "dx_MM_STATUS") == 1)
    check("agotamiento: devuelve null", mem(emu, sym, "dx_MM_RES") == 0)
    check("agotamiento: no mueve la base", mem(emu, sym, "dx_MM_BASE") == 0xF000)


def t_lector():
    print("Lector del montículo")
    emu, sym = ejecutar(
        reservar("p1", 24) + reservar("p2", 16) +
        "    .VAR p1, p2\n")
    base = mem(emu, sym, "dx_MM_BASE")
    bloques, errores = analizar(emu.ram, base)
    check("cabecera y pie coinciden", all(b.header == b.footer for b in bloques))
    check("payload correcto", all(b.payload == b.dir + 8 for b in bloques))
    check("mapa de texto", "ocupado" in mapa_texto(bloques), mapa_texto(bloques))
    check("base=tope sin bloques", analizar(emu.ram, 0xF000)[0] == [])


def main() -> int:
    print("== Gestor manual del montículo (memoria.lib)")
    for t in (t_basico, t_reuso, t_division, t_coalescencia, t_errores, t_lector):
        t()
    print(f"\n{'FALLOS: %d' % fallos if fallos else 'OK: gestor de memoria dinámica'}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
