"""
LP02 - Tarea 29 - Grupo F
Corre un programa que usa la libreria de estructuras de datos por toda la
cadena del SPL: preprocesador (pp) -> ensamblador -> cargador -> emulador.

Uso:
    python3 tarea29/correr.py tarea29/pruebas/mezclas.asm

El preprocesador resuelve #include <estructuras.inc> y #include <macros.inc>
con las rutas tarea29/lib y src/lp02_duox/asm. El texto preprocesado queda en
tarea29/bin/<programa>.pp.asm y el codigo maquina en tarea29/bin/<programa>.hex.
"""
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T29 = os.path.join(RAIZ, "tarea29")
SRC = os.path.join(RAIZ, "src", "lp02_duox")
PP = os.path.join(RAIZ, "preprocesador", "pp")
sys.path.insert(0, SRC)

from ensamblador import ensamblar_archivo, a_hex, ErrorEnsamblador  # noqa: E402
from ejecutar import nueva_maquina, correr  # noqa: E402


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    fuente = sys.argv[1]
    nombre = os.path.splitext(os.path.basename(fuente))[0]
    os.makedirs(os.path.join(T29, "bin"), exist_ok=True)
    pp_salida = os.path.join(T29, "bin", nombre + ".pp.asm")

    if not os.path.exists(PP):
        subprocess.run(["make", "-C", os.path.join(RAIZ, "preprocesador")], check=True,
                       stdout=subprocess.DEVNULL)
    r = subprocess.run([PP, "-I", os.path.join(T29, "lib"), "-I", os.path.join(SRC, "asm"),
                        "-o", pp_salida, fuente], capture_output=True, text=True)
    if r.returncode != 0:
        print("[Preprocesador] error:\n" + r.stderr)
        sys.exit(2)
    print(f"[Preprocesador] {fuente} -> {os.path.relpath(pp_salida, RAIZ)}")

    try:
        codigo, _simbolos, ens = ensamblar_archivo(pp_salida)
    except ErrorEnsamblador as e:
        print(f"[Ensamblador] error: {e}")
        sys.exit(3)
    with open(os.path.join(T29, "bin", nombre + ".hex"), "w") as f:
        f.write(a_hex(codigo))
    print(f"[Ensamblador] {len(codigo)} bytes en 0x1000-0x{0x1000 + len(codigo) - 1:04X}")

    emu = nueva_maquina(bytes(codigo))
    t0 = time.time()
    pasos = correr(emu)
    print("=" * 72)
    print(emu.salida, end="" if emu.salida.endswith("\n") else "\n")
    print("=" * 72)
    print(f"[DUOS] HALT tras {pasos:,} instrucciones en {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
