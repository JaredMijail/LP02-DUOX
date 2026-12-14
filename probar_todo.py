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
EMU = os.path.join(RAIZ, "05_emulador_duos")

PASOS = [
    ("Gramática E-BNF del compilador (Taller #02a): completitud y casos",
     [sys.executable, "02_compilador/02_gramatica_ebnf/pruebas_gramatica/validar_gramatica.py"], "."),
    ("Léxico DUOXC ajustado (Taller #02b): mismos terminales que la gramática",
     [sys.executable, "02_compilador/01_analizador_lexico/comparar_con_gramatica.py"], ".", "flex", "gcc"),
    ("Preprocesador: directivas, bibliotecas y marcas #linea",
     [sys.executable, "pruebas/ejecutar.py"], "01_preprocesador"),
    ("Compilador YACC (Taller #03): compilación y ejecución con malloc/free",
     [sys.executable, "02_compilador/04_yacc_generador/pruebas/ejecutar_pruebas.py"], ".", "yacc"),
    ("Compilador de referencia PLY (Taller #02e): ejemplos, errores y ejecución",
     [sys.executable, "02_compilador/05_referencia_ply/pruebas/ejecutar_pruebas.py"], "."),
    ("ISA: 48 instrucciones", [sys.executable, "pruebas/prueba_isa.py"], EMU),
    ("Gestor manual del montículo: malloc/free, división, coalescencia y visor",
     [sys.executable, "pruebas/prueba_memoria.py"], EMU),
    ("Proyecto final: escenarios E1-E4 del montículo y costo de malloc/free",
     [sys.executable, "06_pruebas_e_integracion/proyecto_memoria/correr_escenarios.py"], "."),
    ("Bibliotecas precompiladas y cadena unificada",
     [sys.executable, "pruebas/prueba_bibliotecas.py"], EMU),
    ("FPU IEEE 754 contra la aritmética real", [sys.executable, "pruebas/pruebas_fpu.py", "300"],
     EMU),
]
if "--largo" in sys.argv:
    PASOS.append(("Herón y Brun contra Python", [sys.executable, "pruebas/referencia.py"], EMU))


def analizador_lexico() -> bool:
    """Compila duoxc.l y revisa que el programa de prueba no tenga errores y
    que la tabla de símbolos traiga las entradas esperadas."""
    d = os.path.join(RAIZ, "02_compilador", "01_analizador_lexico")
    if not (shutil.which("flex") and shutil.which("gcc")):
        print("  omitido  se necesitan flex y gcc para compilar duoxc.l "
              "(la referencia PLY usa 02_compilador/05_referencia_ply/lexico.py)")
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
    t29 = os.path.join(RAIZ, "06_pruebas_e_integracion", "tarea29")
    for nombre in ("mezclas", "matrices", "busqueda", "error_rango"):
        r = subprocess.run([sys.executable, os.path.join(t29, "correr.py"),
                            os.path.join(t29, "pruebas", f"{nombre}.asm")],
                           cwd=RAIZ, capture_output=True, text=True)
        esperado = open(os.path.join(t29, "resultados", nombre + ".txt")).read()
        quitar_tiempo = lambda s: re.sub(r" en [\d.]+ s", "", s)   # noqa: E731
        igual = quitar_tiempo(r.stdout) == quitar_tiempo(esperado)
        print(f"  {'ok' if igual else 'FALLO'}  {nombre}")
        ok &= igual
    return ok


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    t0 = time.time()
    resultados = []
    print("\n=== Analizador léxico DUOXC (FLEX + C) con tabla de símbolos")
    resultados.append(("Analizador léxico DUOXC y tabla de símbolos", analizador_lexico()))
    for titulo, cmd, cwd, *req in PASOS:
        print(f"\n=== {titulo}")
        faltan = [x for x in req if not shutil.which(x)] if req else []
        if faltan:
            print("  omitido  se necesita: " + ", ".join(faltan))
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
