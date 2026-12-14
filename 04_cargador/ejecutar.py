"""
Punto de entrada único: ensambla (si hace falta), carga y ejecuta un programa
en la máquina DUOS.

    programa.asm ──ensamblador.py──▶ código enlazado ──cargador──▶ RAM ──▶ emulador
    programa.hex ───────────────────────────────────┘

Uso:
    python3 ejecutar.py asm/heron.asm              # ensambla, ejecuta y muestra la salida
    python3 ejecutar.py asm/heron.asm --visor      # ventana Tkinter con el estado de la máquina
    python3 ejecutar.py bin/heron.hex --visor      # también acepta código ya ensamblado
    python3 ejecutar.py asm/heron.asm --consola    # menú de texto original (paso a paso)
    python3 ejecutar.py asm/heron.asm --traza      # con la traza por ciclo del emulador
    python3 ejecutar.py asm/heron.asm --heap       # imprime el montículo al terminar
    python3 ejecutar.py asm/heron.asm --verificar64
        # además comprueba en cada ciclo que TOS y NOS caben en 64 bits
    python3 ejecutar.py prog.asm -I mis_includes   # directorio extra para #include

Al ensamblar se escriben bin/<programa>.hex, .lst (listado, con el código de
las bibliotecas enlazadas) y .sym (tabla de símbolos).
"""
from __future__ import annotations

import os
import json
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ENS = os.path.join(RAIZ, "03_ensamblador")
EMU = os.path.join(RAIZ, "05_emulador_duos")
for _d in (AQUI, ENS, EMU):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import cargador                       # noqa: E402
import config                         # noqa: E402
import emuladorDuos                   # noqa: E402
import instrucciones                  # noqa: E402
from config import Global             # noqa: E402
from emuladorDuos import EmuladorDUOS  # noqa: E402
from ensamblador import ErrorEnsamblador, ensamblar_archivo, escribir_salidas  # noqa: E402

MIN64, MAX64 = -(1 << 63), (1 << 64) - 1


def _silenciar(silencio: bool, destino=None):
    """La traza por ciclo del emulador hace lentísimos los programas largos;
    se desvía a `destino` (o a ninguna parte)."""
    nulo = destino or ((lambda *a, **k: None) if silencio else print)
    emuladorDuos.print = nulo
    instrucciones.print = nulo
    cargador.print = nulo


def nueva_maquina(codigo: bytes | None, silencio: bool = True, destino=None) -> EmuladorDUOS:
    """Crea una máquina limpia, monta el mini-SO y carga el programa en 0x1000."""
    _silenciar(silencio, destino)
    p_emu = dict(config.parametrosEmu)
    p_emu["ram"] = bytearray(Global.RAM_SIZE)
    p_emu["PSW"] = {"Z": 0, "N": 0, "I": 0}
    p_so = dict(config.parametrosSo)
    p_so["ram"] = bytearray(Global.RAM_SIZE)
    emu = EmuladorDUOS(p_emu)
    emu.cargar_SO(p_so)
    if codigo is not None:
        emu.cargar_programa(bytes(codigo), Global.PROGRAMA_BASE)
    return emu


def crear_snapshot(ruta_hex: str, destino: str) -> None:
    """Carga un .hex en una máquina limpia y escribe su estado inicial."""
    codigo, _ens = preparar(ruta_hex)
    emu = nueva_maquina(codigo, silencio=True)
    datos = {
        "ram": bytes(emu.ram).hex(),
        "PC": emu.PC,
        "TOS": emu.TOS,
        "NOS": emu.NOS,
        "SP": emu.SP,
        "BP": emu.BP,
        "PSW": dict(emu.PSW),
        "_nucleo": emu._nucleo,
        "_activos": list(emu._activos),
        "_ctx": [
            [ctx[0], ctx[1], ctx[2], ctx[3], ctx[4], dict(ctx[5]), ctx[6]]
            for ctx in emu._ctx
        ],
        "_ceder": emu._ceder,
        "halt": emu.halt,
        "interrupt_pending": emu.interrupt_pending,
        "salida": emu.salida,
    }
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(datos, f)


def correr(emu: EmuladorDUOS, max_pasos: int = 10**9, verificar64: bool = False) -> int:
    """Ejecuta hasta HALT. Devuelve el número de instrucciones ejecutadas."""
    pasos = 0
    paso = emu.paso
    if verificar64:
        while pasos < max_pasos:
            if not paso():
                break
            pasos += 1
            if not (MIN64 <= emu.TOS <= MAX64 and MIN64 <= emu.NOS <= MAX64):
                raise OverflowError(
                    f"registro fuera de 64 bits en PC=0x{emu.PC:04X}: TOS={emu.TOS} NOS={emu.NOS}")
    else:
        while pasos < max_pasos and paso():
            pasos += 1
    if pasos >= max_pasos:
        raise RuntimeError("se alcanzó el máximo de pasos sin HALT")
    return pasos + 1  # cuenta el HALT


def preparar(ruta: str, rutas=()):
    """(codigo, ensamblador o None). Un .asm se ensambla y deja sus salidas en
    bin/; un .hex se lee tal cual."""
    if ruta.lower().endswith(".hex"):
        with open(ruta) as f:
            return bytes.fromhex("".join(f.read().split())), None
    codigo, _simbolos, ens = ensamblar_archivo(ruta, rutas)
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    bin_dir = os.path.join(ENS, "bin")
    os.makedirs(bin_dir, exist_ok=True)
    escribir_salidas(os.path.join(bin_dir, nombre + ".hex"), codigo, ens)
    print(f"[Ensamblador] {ruta}: {len(codigo)} bytes en 0x{Global.PROGRAMA_BASE:04X}-"
          f"0x{Global.PROGRAMA_BASE + len(codigo) - 1:04X} -> 03_ensamblador/bin/{nombre}.hex (.lst, .sym)")
    for lib in ens.bibliotecas:
        print(f"[Ensamblador]   biblioteca precompilada {lib.nombre}.lib en "
              f"0x{lib.base:04X} ({len(lib.codigo)} bytes)")
    return bytes(codigo), ens


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    rutas, args, snapshot = [], [], None
    i = 0
    while i < len(argv):
        if argv[i] == "-I" and i + 1 < len(argv):
            rutas.append(argv[i + 1])
            i += 2
        elif argv[i] == "--snapshot" and i + 1 < len(argv):
            snapshot = argv[i + 1]
            i += 2
        else:
            args.append(argv[i])
            i += 1
    opciones = {a for a in args if a.startswith("--")}
    archivos = [a for a in args if not a.startswith("--")]
    if len(archivos) != 1:
        print(__doc__)
        sys.exit(1)
    ruta = archivos[0]
    if "--cargar" in opciones:
        if snapshot is None:
            print("Falta --snapshot destino.json")
            sys.exit(1)
        try:
            crear_snapshot(ruta, snapshot)
        except (OSError, ValueError) as e:
            print(f"No se pudo cargar {ruta}: {e}")
            sys.exit(2)
        print(f"[Cargador] Instantánea inicial escrita en {snapshot}")
        return
    try:
        codigo, ens = preparar(ruta, rutas)
    except ErrorEnsamblador as e:
        print(f"Error de ensamblado: {e}")
        sys.exit(2)
    except (OSError, ValueError) as e:
        print(f"No se pudo leer {ruta}: {e}")
        sys.exit(2)

    if "--visor" in opciones:
        import visor
        visor.abrir(codigo, ens, os.path.basename(ruta))
        return
    if "--consola" in opciones:
        from interfaz import Interfaz
        emu = nueva_maquina(codigo, silencio=False)
        Interfaz(emu).ejecutar()
        return

    emu = nueva_maquina(codigo, silencio="--traza" not in opciones)
    t0 = time.time()
    pasos = correr(emu, verificar64="--verificar64" in opciones)
    dt = time.time() - t0
    print("=" * 72)
    print(emu.salida, end="" if emu.salida.endswith("\n") else "\n")
    print("=" * 72)
    if "--heap" in opciones:
        import monticulo
        simbolos = {n: v for n, v, _c, _o in ens.tabla_simbolos()} if ens else {}
        if "dx_MM_BASE" in simbolos:
            base = emu.leer_mem(simbolos["dx_MM_BASE"])
            bloques, errores = monticulo.analizar(emu.ram, base)
            r = monticulo.resumen(bloques)
            print(f"[Montículo] base=0x{base:04X} tope=0x{monticulo.TOPE:04X} "
                  f"usado={r['bytes_usados']} B libre={r['bytes_libres']} B "
                  f"bloques={r['bloques']} fragmentación={r['fragmentacion']:.1f}%")
            print(monticulo.mapa_texto(bloques, errores))
        else:
            print("[Montículo] el programa no usa malloc/free")
    print(f"[DUOS] HALT tras {pasos:,} instrucciones en {dt:.1f} s"
          + ("  (registros verificados en 64 bits)" if "--verificar64" in opciones else ""))


if __name__ == "__main__":
    main()
