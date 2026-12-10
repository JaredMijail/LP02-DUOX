"""
Arnés de pruebas del preprocesador DUOS.

Convención de casos en `casos/`:
  * `X.asm`  + `X.out`       -> debe salir con código 0 y producir esa salida exacta.
  * `X.warn` (opcional)      -> además, `stderr` debe contener ese texto (aviso).
  * `error_X.asm` + `error_X.err` -> debe fallar (código != 0) y `stderr`
                                      debe contener el texto del `.err`.

Casos especiales:
  * `salida_a_archivo()` comprueba la opción -o.
  * `integracion()` encadena preprocesador -> ensamblador -> emulador.
  * `bibliotecas()` prueba #include de bibliotecas precompiladas (.lib) y -m.
  * `compatibilidad()` verifica que preprocesar un .asm ya válido no cambie
    el binario que produce el ensamblador.

Uso (desde preprocesador/):
    python3 pruebas/ejecutar.py
"""
from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile

# Rutas base: AQUI = preprocesador/pruebas, RAIZ = preprocesador/.
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
CASOS = AQUI / "casos"
PP = RAIZ / "pp"          # ejecutable compilado por el Makefile (versión FLEX)
# Si no está compilado, se prueba la traducción a Python (pp.py).
PP_CMD = [str(PP)] if PP.exists() else [sys.executable, str(RAIZ / "pp.py")]

# Argumentos adicionales que necesitan ciertos casos:
#   -I ... para resolver #include <...>
#   -D ... para que #ifdef ACTIVO sea verdadero
ARGUMENTOS = {
    "include_angulo.asm": ["-I", str(CASOS / "inc")],
    "condicionales.asm": ["-D", "ACTIVO"],
}

fallos = 0


def falla(nombre: str, detalle: str) -> None:
    """Registra un fallo y lo imprime (no aborta: se ejecutan todos los casos)."""
    global fallos
    fallos += 1
    print(f"  MAL {nombre}: {detalle}")


def revisar(archivo: str) -> None:
    """Ejecuta un caso .asm y lo compara con su salida o su diagnóstico esperado."""
    args = ARGUMENTOS.get(archivo, [])
    r = subprocess.run([*PP_CMD, *args, str(CASOS / archivo)],
                       capture_output=True, text=True)

    if archivo.startswith("error_"):
        # Caso negativo: se espera código != 0 y un texto concreto en stderr.
        esperado = (CASOS / archivo.replace(".asm", ".err")).read_text().strip()
        if r.returncode == 0:
            falla(archivo, "salió con código 0 y se esperaba un error")
        elif esperado not in r.stderr:
            falla(archivo, f"diagnóstico {r.stderr.strip()!r} sin {esperado!r}")
        else:
            print(f"  ok  {archivo}")
        return

    # Caso positivo: la salida de stdout debe coincidir byte a byte con el .out.
    esperado = (CASOS / archivo.replace(".asm", ".out")).read_text()
    aviso = CASOS / archivo.replace(".asm", ".warn")
    if r.returncode != 0:
        falla(archivo, f"código {r.returncode}: {r.stderr.strip()}")
    elif r.stdout != esperado:
        falla(archivo, f"salida {r.stdout!r} != {esperado!r}")
    elif aviso.exists() and aviso.read_text().strip() not in r.stderr:
        # Algunos casos exigen además un aviso (p. ej. redefinición).
        falla(archivo, f"sin el aviso {aviso.read_text().strip()!r}")
    else:
        print(f"  ok  {archivo}")


def salida_a_archivo() -> None:
    """Comprueba que -o escribe el resultado en el archivo y no en stdout."""
    with tempfile.TemporaryDirectory() as tmp:
        destino = pathlib.Path(tmp) / "salida.i"
        r = subprocess.run([*PP_CMD, "-o", str(destino), str(CASOS / "basico.asm")],
                           capture_output=True, text=True)
        esperado = (CASOS / "basico.out").read_text()
        if r.returncode != 0 or not destino.exists() or destino.read_text() != esperado \
                or r.stdout:
            falla("-o", f"código {r.returncode}, stdout {r.stdout!r}")
        else:
            print("  ok  -o (salida a archivo)")


def compatibilidad() -> None:
    """Preprocesar dos veces no cambia el programa.

    El ensamblador ya pasa cada fuente por pp. Aquí se preprocesa heron.asm a
    mano (las bibliotecas quedan como líneas .BIBLIOTECA) y se ensambla ese
    texto: el binario debe ser idéntico al de ensamblar heron.asm directamente.
    """
    asm = RAIZ.parent / "src" / "lp02_duox"
    fuente = asm / "asm" / "heron.asm"
    if not (asm / "ensamblador.py").exists() or not fuente.exists():
        return  # el resto del proyecto no está disponible: se omite la prueba

    sys.path.insert(0, str(asm))
    from ensamblador import ensamblar_archivo          # noqa: E402

    with tempfile.TemporaryDirectory() as tmp:
        salida = pathlib.Path(tmp) / "heron.asm"
        r = subprocess.run([*PP_CMD, "-I", str(asm / "bibliotecas"), str(fuente),
                            "-o", str(salida)], capture_output=True, text=True)
        if r.returncode != 0:
            falla("compatibilidad", f"pp falló: {r.stderr.strip()}")
            return
        try:
            directo, _, _ = ensamblar_archivo(str(fuente))
            filtrado, _, _ = ensamblar_archivo(str(salida))
        except Exception as e:                         # noqa: BLE001
            falla("compatibilidad", f"{type(e).__name__}: {e}")
            return
    if bytes(directo) != bytes(filtrado):
        falla("compatibilidad", "el código ensamblado cambió al preprocesar")
    else:
        print(f"  ok  compatibilidad (heron.asm: {len(filtrado)} bytes idénticos)")


def bibliotecas() -> None:
    """#include de una biblioteca precompilada y marcas #linea (-m).

    Si existe x.lib en la ruta de búsqueda, #include <x>, .INCLUDE "x.asm" y
    #include "x.inc" producen UNA línea .BIBLIOTECA (no se copia texto); un
    archivo sin .lib se sigue incluyendo como texto. Con -m, cada marca
    #linea indica el archivo y la línea de la siguiente línea emitida.
    """
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        (d / "lib").mkdir()
        (d / "lib" / "util.lib").write_text("BIBLIOTECA util\nTAMANO 0\nFIN\n")
        (d / "texto.inc").write_text("POP\n")
        prog = d / "p.asm"
        prog.write_text('#include <util>\n.INCLUDE "util.asm"\n#include "texto.inc"\nHALT\n')
        r = subprocess.run([*PP_CMD, "-I", str(d / "lib"), str(prog)],
                           capture_output=True, text=True)
        esperado = [f'.BIBLIOTECA "{(d / "lib" / "util.lib").resolve().as_posix()}"', "POP", "HALT"]
        lineas = [x for x in r.stdout.splitlines() if x.strip()]
        if r.returncode != 0 or lineas != esperado:
            falla("bibliotecas", f"salida {lineas!r} != {esperado!r} ({r.stderr.strip()})")
            return
        r = subprocess.run([*PP_CMD, "-m", "-I", str(d / "lib"), str(prog)],
                           capture_output=True, text=True)
        marcas = [x for x in r.stdout.splitlines() if x.startswith("#linea")]
        if r.returncode != 0 or not marcas or marcas[-1] != f'#linea 4 "{prog}"' \
                or not any("texto.inc" in m for m in marcas):
            falla("bibliotecas", f"marcas #linea inesperadas: {marcas!r}")
            return
    print("  ok  bibliotecas (#include -> .BIBLIOTECA y marcas #linea con -m)")


def integracion() -> None:
    """Cadena completa: preprocesador -> ensamblador -> emulador.

    El programa de `casos/integracion/prog.asm` usa #define y .INCLUDE para
    cargar los códigos ASCII de A, B y C; el emulador debe imprimir "ABC\n".
    """
    entrada = CASOS / "integracion" / "prog.asm"
    r = subprocess.run([*PP_CMD, str(entrada)], capture_output=True, text=True)
    if r.returncode != 0:
        falla("integracion", f"el preprocesador falló: {r.stderr.strip()}")
        return

    # Se importan los módulos del entorno de ejecución para ensamblar y correr.
    sys.path.insert(0, str(RAIZ.parent / "src" / "lp02_duox"))
    from ensamblador import ensamblar_archivo          # noqa: E402
    from ejecutar import correr, nueva_maquina         # noqa: E402

    with tempfile.TemporaryDirectory() as tmp:
        fuente = pathlib.Path(tmp) / "prog.asm"
        fuente.write_text(r.stdout)                    # salida ya preprocesada
        try:
            codigo, _, _ = ensamblar_archivo(str(fuente))
            emu = nueva_maquina(bytes(codigo))
            correr(emu, max_pasos=20000)
        except Exception as e:                         # noqa: BLE001
            falla("integracion", f"{type(e).__name__}: {e}")
            return
    if emu.salida != "ABC\n":
        falla("integracion", f"salida de la máquina {emu.salida!r} != 'ABC\\n'")
    else:
        print("  ok  integracion (preprocesador -> ensamblador -> emulador)")


def main() -> None:
    # Si no existe el ejecutable, se compila antes de probar.
    # Sin el binario FLEX se usa pp.py (ver PP_CMD); no hace falta compilar.

    print("Casos:")
    for ruta in sorted(CASOS.glob("*.asm")):
        revisar(ruta.name)
    salida_a_archivo()
    integracion()
    compatibilidad()
    bibliotecas()

    print(f"\n{'FALLOS: %d' % fallos if fallos else 'OK: preprocesador sin fallos'}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
