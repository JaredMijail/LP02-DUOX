"""
LP02 - Tarea 29 - Grupo F
Corre un programa que usa la libreria de estructuras de datos por toda la
cadena del SPL: preprocesador (pp) -> ensamblador -> cargador -> emulador.

Uso:
    python3 tarea29/correr.py tarea29/pruebas/mezclas.asm
    python3 tarea29/correr.py tarea29/pruebas/mezclas.asm --visor

El programa pide #include <macros.inc> y #include <estructuras.inc>. Las dos
son bibliotecas precompiladas (src/lp02_duox/bibliotecas/*.lib): el
preprocesador deja .BIBLIOTECA en su lugar y el ensamblador las enlaza
despues del programa. La fuente de la libreria sigue en tarea29/lib; si se
modifica, se recompila con  python3 src/lp02_duox/ensamblador.py --bibliotecas
El codigo maquina queda en tarea29/bin/<programa>.hex (.lst, .sym).
"""
import os
import sys
import time

T29 = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(T29))
for _d in ("03_ensamblador", "04_cargador", "05_emulador_duos"):
    sys.path.insert(0, os.path.join(RAIZ, _d))

from ensamblador import ensamblar_archivo, escribir_salidas, ErrorEnsamblador  # noqa: E402
from ejecutar import nueva_maquina, correr  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    fuente = args[0]
    nombre = os.path.splitext(os.path.basename(fuente))[0]
    os.makedirs(os.path.join(T29, "bin"), exist_ok=True)

    try:
        codigo, _simbolos, ens = ensamblar_archivo(fuente, [os.path.join(T29, "lib")])
    except ErrorEnsamblador as e:
        print(f"[Ensamblador] error: {e}")
        sys.exit(3)
    escribir_salidas(os.path.join(T29, "bin", nombre + ".hex"), codigo, ens)
    print(f"[Ensamblador] {len(codigo)} bytes en 0x1000-0x{0x1000 + len(codigo) - 1:04X}"
          f"  (bibliotecas: {', '.join(b.nombre for b in ens.bibliotecas)})")

    if "--visor" in sys.argv:
        import visor
        visor.abrir(bytes(codigo), ens, os.path.basename(fuente))
        return
    emu = nueva_maquina(bytes(codigo))
    t0 = time.time()
    pasos = correr(emu)
    print("=" * 72)
    print(emu.salida, end="" if emu.salida.endswith("\n") else "\n")
    print("=" * 72)
    print(f"[DUOS] HALT tras {pasos:,} instrucciones en {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
