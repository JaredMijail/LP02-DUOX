"""
ejecutar_pruebas.py - Batería de pruebas del compilador DUOXC.

1. Programas de ejemplo (compilador/ejemplos/*.dx): se compilan, ensamblan y
   ejecutan en el emulador DUOS; su salida debe ser idéntica a
   pruebas/esperado/<programa>.txt. Si el fuente tiene una línea
   "// ENTRADA: ..." esos valores alimentan input().
2. Errores de compilación (pruebas/errores/*.dx): cada "// ESPERA: texto" debe
   aparecer en los mensajes del compilador y el código de salida debe ser el de
   "// CODIGO: n" (1 = léxico/sintáctico, 2 = semántico).
3. Errores en tiempo de ejecución (pruebas/ejecucion/*.dx): cada "// SALIDA:"
   debe aparecer en la salida del programa y el código debe ser 4.

Uso:  python3 pruebas/ejecutar_pruebas.py            (todas)
      python3 pruebas/ejecutar_pruebas.py --regenerar (reescribe pruebas/esperado/)
"""
import glob
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.dirname(AQUI)
DUOXC = os.path.join(COMP, "duoxc.py")


def directivas(ruta, clave):
    with open(ruta, encoding="utf-8") as f:
        return [ln.split(clave, 1)[1].strip() for ln in f if ln.startswith("// " + clave)]


def correr(ruta, extra, tmp):
    salida = os.path.join(tmp, os.path.splitext(os.path.basename(ruta))[0] + ".asm")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, DUOXC, ruta, "-q", "-o", salida] + extra,
                       capture_output=True, text=True, encoding="utf-8", env=env)
    return r.returncode, r.stdout, r.stderr


def main():
    regenerar = "--regenerar" in sys.argv
    ok = fallas = 0
    with tempfile.TemporaryDirectory() as tmp:
        print("== Programas de ejemplo")
        for ruta in sorted(glob.glob(os.path.join(COMP, "ejemplos", "*.dx"))):
            nombre = os.path.splitext(os.path.basename(ruta))[0]
            entrada = directivas(ruta, "ENTRADA:")
            extra = ["-r"] + (["--entrada", entrada[0]] if entrada else [])
            codigo, out, err = correr(ruta, extra, tmp)
            esperado_ruta = os.path.join(AQUI, "esperado", nombre + ".txt")
            if regenerar and codigo == 0:
                with open(esperado_ruta, "w", encoding="utf-8") as f:
                    f.write(out)
            try:
                with open(esperado_ruta, encoding="utf-8") as f:
                    esperado = f.read()
            except FileNotFoundError:
                esperado = None
            if codigo == 0 and out == esperado:
                ok += 1
                print(f"  ok     {nombre}")
            else:
                fallas += 1
                print(f"  FALLA  {nombre} (código {codigo})\n{err}")
                if esperado is not None:
                    import difflib
                    print("".join(difflib.unified_diff(esperado.splitlines(True),
                                                       out.splitlines(True), "esperado", "obtenido")))

        for titulo, carpeta, clave, flujo in (
                ("Errores de compilación", "errores", "ESPERA:", "err"),
                ("Errores en tiempo de ejecución", "ejecucion", "SALIDA:", "out")):
            print(f"== {titulo}")
            for ruta in sorted(glob.glob(os.path.join(AQUI, carpeta, "*.dx"))):
                nombre = os.path.basename(ruta)
                codigo_esp = int(directivas(ruta, "CODIGO:")[0])
                esperas = directivas(ruta, clave)
                codigo, out, err = correr(ruta, ["-r"], tmp)
                texto = err + out
                faltan = [e for e in esperas if e not in texto]
                if codigo == codigo_esp and not faltan:
                    ok += 1
                    print(f"  ok     {nombre}  ({len(esperas)} mensajes, código {codigo})")
                else:
                    fallas += 1
                    print(f"  FALLA  {nombre}: código {codigo} (se esperaba {codigo_esp})")
                    for e in faltan:
                        print(f"         falta: {e}")
                    print("         salida:\n" + "\n".join("           " + x for x in texto.splitlines()))
    print(f"\n{ok} pruebas correctas, {fallas} fallidas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
