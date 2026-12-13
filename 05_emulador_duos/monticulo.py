"""
monticulo.py - Lector del montículo (heap) de la máquina DUOS.

No depende de Tkinter: interpreta la RAM y el formato de bloques que usa
`03_ensamblador/bibliotecas/fuentes/memoria.asm`.

Formato de cada bloque, en palabras de 64 bits:

    [ cabecera: (tamaño << 1) | usado ]
    [ payload ... ]
    [ pie: copia de la cabecera ]

El tamaño incluye cabecera, payload y pie. Un bloque libre guarda en las
dos primeras palabras del payload los enlaces `next` y `prev` de la lista
libre. El montículo crece hacia abajo desde 0xF000 y su base actual se
guarda en `dx_MM_BASE`.

Uso desde el visor o las pruebas:

    from monticulo import analizar, resumen
    bloques, errores = analizar(emu.ram, base, TOPE)
"""
from __future__ import annotations

from dataclasses import dataclass

TOPE = 0xF000
PALABRA = 8
MIN_PALABRAS = 4
BIT_USADO = 1


@dataclass
class Bloque:
    dir: int
    tam_palabras: int
    usado: bool
    header: int
    footer: int
    next_libre: int | None = None
    prev_libre: int | None = None

    @property
    def fin(self) -> int:
        return self.dir + self.tam_palabras * PALABRA

    @property
    def payload(self) -> int:
        return self.dir + PALABRA

    @property
    def payload_palabras(self) -> int:
        return max(0, self.tam_palabras - 2)

    @property
    def bytes(self) -> int:
        return self.tam_palabras * PALABRA

    @property
    def estado(self) -> str:
        return "ocupado" if self.usado else "libre"

    def como_dict(self) -> dict:
        return {
            "dir": self.dir,
            "fin": self.fin,
            "tam_palabras": self.tam_palabras,
            "bytes": self.bytes,
            "usado": self.usado,
            "estado": self.estado,
            "payload": self.payload,
            "payload_palabras": self.payload_palabras,
            "next_libre": self.next_libre,
            "prev_libre": self.prev_libre,
            "header": self.header,
            "footer": self.footer,
        }


def _palabra(ram, direccion: int) -> int:
    if direccion < 0 or direccion + PALABRA > len(ram):
        return 0
    return int.from_bytes(ram[direccion:direccion + PALABRA], "big")


def analizar(ram, base: int, tope: int = TOPE) -> tuple[list[Bloque], list[str]]:
    """Recorre los bloques de [base, tope). Devuelve (bloques, errores)."""
    errores: list[str] = []
    bloques: list[Bloque] = []
    if base == tope:
        return bloques, errores
    if base < 0 or base >= tope:
        return bloques, [f"base del montículo inválida: 0x{base:04X}"]
    if base % PALABRA:
        return bloques, [f"base del montículo no alineada: 0x{base:04X}"]

    dir_ = base
    vistos = set()
    while dir_ < tope:
        if dir_ in vistos:
            errores.append(f"ciclo de bloques en 0x{dir_:04X}")
            break
        vistos.add(dir_)
        if dir_ + PALABRA > tope:
            errores.append(f"cabecera fuera del montículo en 0x{dir_:04X}")
            break

        header = _palabra(ram, dir_)
        tam = header >> 1
        usado = bool(header & BIT_USADO)
        if tam < MIN_PALABRAS:
            errores.append(f"bloque inválido en 0x{dir_:04X}: tamaño {tam} palabra(s)")
            break
        fin = dir_ + tam * PALABRA
        if fin > tope:
            errores.append(f"bloque 0x{dir_:04X} termina fuera del montículo (0x{fin:04X})")
            break

        footer = _palabra(ram, fin - PALABRA)
        if footer != header:
            errores.append(f"pie inconsistente en 0x{dir_:04X}: "
                           f"cabecera 0x{header:X}, pie 0x{footer:X}")
            break

        bloque = Bloque(dir=dir_, tam_palabras=tam, usado=usado,
                        header=header, footer=footer)
        if not usado:
            bloque.next_libre = _palabra(ram, dir_ + PALABRA)
            bloque.prev_libre = _palabra(ram, dir_ + 2 * PALABRA)
        bloques.append(bloque)
        dir_ = fin

    if dir_ != tope and not errores:
        errores.append(f"el último bloque termina en 0x{dir_:04X}, no en 0x{tope:04X}")
    return bloques, errores


def resumen(bloques: list[Bloque]) -> dict:
    """Estadísticas del montículo a partir de los bloques leídos."""
    usados = [b for b in bloques if b.usado]
    libres = [b for b in bloques if not b.usado]
    libre_pal = sum(b.payload_palabras for b in libres)
    usado_pal = sum(b.payload_palabras for b in usados)
    mayor = max((b.payload_palabras for b in libres), default=0)
    fragmentacion = 0.0
    if libre_pal:
        fragmentacion = 100.0 * (1.0 - mayor / libre_pal)
    return {
        "bloques": len(bloques),
        "ocupados": len(usados),
        "libres": len(libres),
        "palabras_usadas": usado_pal,
        "palabras_libres": libre_pal,
        "bytes_usados": usado_pal * PALABRA,
        "bytes_libres": libre_pal * PALABRA,
        "mayor_libre": mayor,
        "fragmentacion": fragmentacion,
        "base": bloques[0].dir if bloques else TOPE,
        "fin": bloques[-1].fin if bloques else TOPE,
    }


def mapa_texto(bloques: list[Bloque], errores=()) -> str:
    """Representación de texto, útil para pruebas y para `--heap`."""
    filas = ["Dir      Fin      Estado   Palabras  Payload   Next     Prev"]
    for b in bloques:
        filas.append(
            f"0x{b.dir:04X}  0x{b.fin:04X}  {b.estado:<8} {b.tam_palabras:>7} "
            f"0x{b.payload:04X}  "
            f"{('0x%04X' % b.next_libre) if b.next_libre else '-':>7}  "
            f"{('0x%04X' % b.prev_libre) if b.prev_libre else '-':>7}"
        )
    for e in errores:
        filas.append(f"ERROR: {e}")
    return "\n".join(filas)
