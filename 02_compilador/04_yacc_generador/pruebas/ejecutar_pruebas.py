"""
ejecutar_pruebas.py - Pruebas de compilación y ejecución del compilador YACC.

Compila cada pruebas/prueba*.dx con ./duoxc_compiler, ensambla el .asm y lo
ejecuta en el emulador DUOS. La salida de la máquina debe coincidir con
pruebas/esperado/<nombre>.txt.

Uso:
    python3 pruebas/ejecutar_pruebas.py
    python3 pruebas/ejecutar_pruebas.py --regenerar
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.dirname(AQUI)
RAIZ = os.path.dirname(os.path.dirname(COMP))
ENS = os.path.join(RAIZ, "03_ensamblador")
CARG = os.path.join(RAIZ, "04_cargador")
EMU = os.path.join(RAIZ, "05_emulador_duos")
for _d in (ENS, CARG, EMU):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from ensamblador import ensamblar_archivo        # noqa: E402
from ejecutar import correr, nueva_maquina      # noqa: E402


def main() -> int:
    regenerar = "--regenerar" in sys.argv
    compilador = os.path.join(COMP, "duoxc_compiler")
    r = subprocess.run(["make", "-s"], cwd=COMP, capture_output=True, text=True)
    if r.returncode != 0:
        print("FALLO: no se pudo compilar el compilador YACC\n" + r.stderr)
        return 1
    if not os.path.exists(compilador):
        print("FALLO: no existe duoxc_compiler")
        return 1

    esperado_dir = os.path.join(AQUI, "esperado")
    os.makedirs(esperado_dir, exist_ok=True)
    ok = fallas = 0
    with tempfile.TemporaryDirectory() as tmp:
        for ruta in sorted(glob.glob(os.path.join(AQUI, "prueba*.dx"))):
            nombre = os.path.splitext(os.path.basename(ruta))[0]
            asm = os.path.join(tmp, nombre + ".asm")
            r = subprocess.run([compilador, ruta, asm], cwd=COMP,
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0:
                fallas += 1
                print(f"  FALLA  {nombre}: no compila (código {r.returncode})")
                print("\n".join("         " + x for x in (r.stderr or r.stdout).splitlines()[-8:]))
                continue
            try:
                codigo, _sim, _ens = ensamblar_archivo(asm)
                emu = nueva_maquina(bytes(codigo))
                correr(emu)
            except Exception as e:                      # noqa: BLE001
                fallas += 1
                print(f"  FALLA  {nombre}: {e}")
                continue
            salida = emu.salida
            esperado_ruta = os.path.join(esperado_dir, nombre + ".txt")
            if regenerar:
                with open(esperado_ruta, "w", encoding="utf-8") as f:
                    f.write(salida)
            try:
                with open(esperado_ruta, encoding="utf-8") as f:
                    esperado = f.read()
            except FileNotFoundError:
                esperado = None
            if salida == esperado:
                ok += 1
                print(f"  ok     {nombre}")
            else:
                fallas += 1
                print(f"  FALLA  {nombre}: la salida no coincide")
                if esperado is not None:
                    import difflib
                    print("".join(difflib.unified_diff(
                        esperado.splitlines(True), salida.splitlines(True),
                        "esperado", "obtenido")))
                else:
                    print("         falta pruebas/esperado/" + nombre + ".txt")
                    print("         salida obtenida:", repr(salida))
    print(f"\n{ok} pruebas correctas, {fallas} fallidas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
