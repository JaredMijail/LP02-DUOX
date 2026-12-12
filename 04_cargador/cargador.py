"""
Cargador de la máquina DUOS (único módulo que monta programas en la RAM).

El ensamblador entrega el programa ya enlazado: el código del usuario desde
0x1000 y, a continuación, el de las bibliotecas precompiladas, con todas las
direcciones resueltas. Al cargador solo le queda copiarlo en la RAM a partir
de la dirección base, apuntar el PC al inicio y dejar los núcleos listos.

EmuladorDUOS hereda de Cargador, así que se usa como emu.cargar_programa(...).
"""
import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))
_RAIZ = os.path.dirname(_AQUI)
_EMU = os.path.join(_RAIZ, "05_emulador_duos")
if _EMU not in sys.path:
    sys.path.insert(0, _EMU)

from config import Global


class Cargador:

    def cargar_programa(self, programa, base: int = Global.PROGRAMA_BASE) -> None:
        """Monta en RAM, desde `base`, un programa dado como bytes o como
        cadena hexadecimal (el contenido de un .hex)."""
        if isinstance(programa, str):
            programa = bytes.fromhex("".join(programa.split()))
        programa = bytes(programa)
        if base < 0 or base + len(programa) > Global.RAM_SIZE:
            raise ValueError(f"el programa ({len(programa)} bytes) no cabe en la RAM "
                             f"desde 0x{base:04X}")
        self.ram[base:base + len(programa)] = programa
        self.PC = base
        self._reiniciar_nucleos()
        print(f"[Cargador] Programa de usuario cargado en 0x{base:04X} "
              f"({len(programa)} bytes)")
