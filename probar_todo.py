"""
Corre todas las pruebas del proyecto LP02-DUOX desde la raíz del repositorio.

    python3 probar_todo.py           (menos de un minuto)
    python3 probar_todo.py --largo   (agrega Herón y Brun contra Python, ~1 min más)

Necesita Python 3.10+, gcc y flex. Para el visor Tkinter se recomienda el
entorno uv del repositorio (uv sync), cuyo Python incluye Tcl/Tk y evita
depender de las librerías Tk del sistema.
"""
import os
import re
import shutil
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(RAIZ, "src", "lp02_duox")

PASOS = [
    ("Gramática E-BNF del compilador (Taller #02a): completitud y casos",
     [sys.executable, "docs/pruebas_gramatica/validar_gramatica.py"], "."),
    ("Léxico DUOXC ajustado (Taller #02b): mismos terminales que la gramática",
     [sys.executable, "AnalizadorLexico/comparar_con_gramatica.py"], ".", "flex"),
    ("Preprocesador: directivas, bibliotecas y marcas #linea",
     [sys.executable, "pruebas/ejecutar.py"], "preprocesador"),
    ("Compilador DUOXC (Taller #02e): ejemplos, errores y ejecución",
     [sys.executable, "pruebas/ejecutar_pruebas.py"], "compilador"),
    ("ISA: 48 instrucciones", [sys.executable, "pruebas/prueba_isa.py"], SRC),
    ("Bibliotecas precompiladas y cadena unificada",
     [sys.executable, "pruebas/prueba_bibliotecas.py"], SRC),
    ("FPU IEEE 754 contra la aritmética real", [sys.executable, "pruebas/pruebas_fpu.py", "300"],
     SRC),
]
if "--largo" in sys.argv:
    PASOS.append(("Herón y Brun contra Python", [sys.executable, "pruebas/referencia.py"], SRC))


def analizador_lexico() -> bool:
    """Compila duoxc.l y revisa que el programa de prueba no tenga errores y
    que la tabla de símbolos traiga las entradas esperadas."""
    d = os.path.join(RAIZ, "AnalizadorLexico")
    if not (shutil.which("flex") and shutil.which("gcc")):
        print("  omitido  se necesitan flex y gcc para compilar duoxc.l "
              "(el compilador usa su traducción a PLY, compilador/lexico.py)")
        return None
    r = subprocess.run(["make", "-s"], cwd=d, capture_output=True, text=True)
    if r.returncode != 0:
        print("  FALLO  no compila:\n" + r.stderr)
        return False
    r = subprocess.run(["./duoxc_lex", "test_programa.dx"], cwd=d, capture_output=True, text=True)
    salida = r.stdout
    esperadas = [r"Punto2D\s+tipo \(struct\)", r"\bx\s+campo\s+float\s+Punto2D",
                 r"factorial\s+funcion\s+int\s+global", r"\bn\s+parametro\s+int\s+factorial",
                 r"\bfib\s+variable\s+array int\s+main", r"isr_teclado\s+proc\. interrupcion",
                 r"\ba\s+parametro\s+Punto2D\s+distancia", r"\ba\s+variable\s+int\s+main"]
    ok = r.returncode == 0 and "Errores léxicos detectados      : 0" in salida
    for e in esperadas:
        if not re.search(e, salida):
            print(f"  FALLO  falta en la tabla de símbolos: {e}")
            ok = False
    n = re.search(r"Símbolos en la tabla\s+: (\d+)", salida)
    print(f"  {'ok' if ok else 'FALLO'}  test_programa.dx: 0 errores léxicos, "
          f"{n.group(1) if n else '?'} símbolos en la tabla")
    return ok


def tarea29() -> bool:
    ok = True
    for nombre in ("mezclas", "matrices", "busqueda", "error_rango"):
        r = subprocess.run([sys.executable, "tarea29/correr.py", f"tarea29/pruebas/{nombre}.asm"],
                           cwd=RAIZ, capture_output=True, text=True)
        esperado = open(os.path.join(RAIZ, "tarea29", "resultados", nombre + ".txt")).read()
        quitar_tiempo = lambda s: re.sub(r" en [\d.]+ s", "", s)   # noqa: E731
        igual = quitar_tiempo(r.stdout) == quitar_tiempo(esperado)
        print(f"  {'ok' if igual else 'FALLO'}  {nombre}")
        ok &= igual
    return ok


def main():
    # La consola de Windows (cp1252) no puede mostrar todos los caracteres de
    # las salidas; se reemplazan en vez de abortar.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    t0 = time.time()
    resultados = []
    print("\n=== Analizador léxico DUOXC (FLEX + C) con tabla de símbolos")
    resultados.append(("Analizador léxico DUOXC y tabla de símbolos", analizador_lexico()))
    for titulo, cmd, cwd, *req in PASOS:
        print(f"\n=== {titulo}")
        if req and not (shutil.which("flex") and shutil.which("gcc")):
            print("  omitido  se necesitan flex y gcc")
            resultados.append((titulo, None))
            continue
        r = subprocess.run(cmd, cwd=os.path.join(RAIZ, cwd), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        cola = (r.stdout + r.stderr).strip().splitlines()[-3:]
        print("\n".join("  " + c for c in cola))
        resultados.append((titulo, r.returncode == 0))
    print("\n=== Tarea 29: librería de estructuras por toda la cadena")
    resultados.append(("Tarea 29", tarea29()))

    print("\n" + "=" * 60)
    for titulo, ok in resultados:
        print(f"  {'OMITIDO' if ok is None else 'OK     ' if ok else 'FALLO  '}  {titulo}")
    corridos = [ok for _, ok in resultados if ok is not None]
    omitidos = len(resultados) - len(corridos)
    print(f"\n{sum(corridos)}/{len(corridos)} grupos de pruebas correctos en {time.time() - t0:.0f} s"
          + (f" ({omitidos} omitidos por falta de flex/gcc)" if omitidos else ""))
    sys.exit(0 if all(corridos) else 1)


if __name__ == "__main__":
    main()
