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
PP = RAIZ / "pp"          # ejecutable compilado por el Makefile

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
    r = subprocess.run([str(PP), *args, str(CASOS / archivo)],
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
        r = subprocess.run([str(PP), "-o", str(destino), str(CASOS / "basico.asm")],
                           capture_output=True, text=True)
        esperado = (CASOS / "basico.out").read_text()
        if r.returncode != 0 or not destino.exists() or destino.read_text() != esperado \
                or r.stdout:
            falla("-o", f"código {r.returncode}, stdout {r.stdout!r}")
        else:
            print("  ok  -o (salida a archivo)")


def compatibilidad() -> None:
    """El fuente que ya ensambla el proyecto debe ensamblar igual tras pasar por pp.

    Se preprocesa heron.asm y se compara el binario resultante con el que se
    obtiene ensamblando el original. Si son idénticos, el preprocesador no
    alteró el significado del programa.
    """
    asm = RAIZ.parent / "src" / "lp02_duox"
    fuente = asm / "asm" / "heron.asm"
    if not (asm / "ensamblador.py").exists() or not fuente.exists():
        return  # el resto del proyecto no está disponible: se omite la prueba

    sys.path.insert(0, str(asm))
    from ensamblador import ensamblar_archivo          # noqa: E402

    with tempfile.TemporaryDirectory() as tmp:
        salida = pathlib.Path(tmp) / "heron.asm"
        r = subprocess.run([str(PP), str(fuente), "-o", str(salida)],
                           capture_output=True, text=True)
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


def integracion() -> None:
    """Cadena completa: preprocesador -> ensamblador -> emulador.

    El programa de `casos/integracion/prog.asm` usa #define y .INCLUDE para
    cargar los códigos ASCII de A, B y C; el emulador debe imprimir "ABC\n".
    """
    entrada = CASOS / "integracion" / "prog.asm"
    r = subprocess.run([str(PP), str(entrada)], capture_output=True, text=True)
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
    if not PP.exists():
        subprocess.run(["make", "-s"], cwd=RAIZ, check=True)

    print("Casos:")
    for ruta in sorted(CASOS.glob("*.asm")):
        revisar(ruta.name)
    salida_a_archivo()
    integracion()
    compatibilidad()

    print(f"\n{'FALLOS: %d' % fallos if fallos else 'OK: preprocesador sin fallos'}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
