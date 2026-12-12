"""
Máquina DUOS: arranque.

    python3 main.py                    # visor Tkinter con el programa demo ("hola")
    python3 main.py asm/heron.asm      # ensambla y abre el visor
    python3 main.py bin/heron.hex      # código ya ensamblado

Si Tkinter no está instalado se usa la interfaz de texto original
(interfaz.py: paso a paso, ejecutar todo, interrupción y salida).
Para correr sin ventana: python3 ejecutar.py programa.asm
"""
from __future__ import annotations

import importlib.util
import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))
_RAIZ = os.path.dirname(_AQUI)
for _d in (_AQUI, os.path.join(_RAIZ, "03_ensamblador"), os.path.join(_RAIZ, "04_cargador")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import config
import ejecutar


def main() -> None:
    args = sys.argv[1:]
    hay_tk = importlib.util.find_spec("tkinter") is not None
    if args:
        ejecutar.main(args + (["--visor"] if hay_tk else ["--consola"]))
        return
    programa = bytes.fromhex("".join(config._programa_demo().split()))
    if hay_tk:
        import visor
        visor.abrir(programa, None, "demo (hola)")
    else:
        from interfaz import Interfaz
        emu = ejecutar.nueva_maquina(programa, silencio=False)
        Interfaz(emu).ejecutar()


if __name__ == "__main__":
    main()
