"""
Pruebas de las bibliotecas precompiladas y de la cadena unificada
preprocesador -> ensamblador -> cargador.

    python3 pruebas/prueba_bibliotecas.py

Comprueba:
  * que cada bibliotecas/*.lib se lee y se vuelve a escribir igual, y que está
    al día con su fuente (recompilarla da el mismo archivo);
  * que enlazar la biblioteca precompilada da EXACTAMENTE el mismo binario que
    incluir su fuente como texto al final del programa (heron.asm);
  * reubicación (REUBICA) y referencias entre bibliotecas (EXTREF) con dos
    bibliotecas pequeñas hechas aquí, que luego se ejecutan en el emulador;
  * errores: biblioteca inexistente o dañada, choque de nombres, y que los
    mensajes digan el archivo y la línea ORIGINALES (marcas #linea de pp);
  * que el visor se puede importar y desensambla un .hex (si hay Tkinter).
"""
from __future__ import annotations

import glob
import importlib.util
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
EMU = os.path.dirname(AQUI)
RAIZ = os.path.dirname(EMU)
ENS = os.path.join(RAIZ, "03_ensamblador")
CARG = os.path.join(RAIZ, "04_cargador")
for _d in (EMU, ENS, CARG):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from biblioteca import escribir, leer                         # noqa: E402
from ensamblador import (BIBLIOTECAS, FUENTES, FUENTES_BIBLIOTECAS, ErrorEnsamblador,  # noqa: E402
                         compilar_biblioteca, ensamblar_archivo)
from ejecutar import correr, nueva_maquina                    # noqa: E402

fallos = 0


def check(nombre: str, ok: bool, detalle: str = "") -> None:
    global fallos
    print(f"  {'ok   ' if ok else 'FALLO'} {nombre}" + ("" if ok or not detalle else f": {detalle}"))
    if not ok:
        fallos += 1


def error_de(ruta: str) -> str:
    try:
        ensamblar_archivo(ruta)
    except ErrorEnsamblador as e:
        return str(e)
    return ""


def t_formato():
    print("Formato DUOS-LIB")
    for ruta in sorted(glob.glob(os.path.join(BIBLIOTECAS, "*.lib"))):
        texto = open(ruta, encoding="utf-8").read()
        lib = leer(texto, ruta)
        cuerpo = [x for x in texto.splitlines() if not x.startswith(";")]
        vuelta = [x for x in escribir(lib).splitlines() if not x.startswith(";")]
        check(f"{os.path.basename(ruta)} se lee y se reescribe igual", cuerpo == vuelta)
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, fuente in FUENTES_BIBLIOTECAS:
            nueva = os.path.join(tmp, nombre + ".lib")
            compilar_biblioteca(fuente, nombre, nueva)
            a = [x for x in open(nueva, encoding="utf-8") if not x.startswith(";")]
            b = [x for x in open(os.path.join(BIBLIOTECAS, nombre + ".lib"), encoding="utf-8")
                 if not x.startswith(";")]
            check(f"{nombre}.lib está al día con su fuente", a == b,
                  "ejecute: python3 ensamblador.py --bibliotecas")


def t_equivalencia():
    print("Enlazar la biblioteca = incluir su fuente como texto")
    heron = os.path.join(ENS, "asm", "heron.asm")
    with tempfile.TemporaryDirectory() as tmp:
        # fpu_texto.asm no tiene .lib, así que el preprocesador sí copia el texto
        shutil.copy(os.path.join(FUENTES, "fpu.asm"), os.path.join(tmp, "fpu_texto.asm"))
        lineas = [x for x in open(heron, encoding="utf-8") if not x.startswith("#include <fpu>")]
        texto = os.path.join(tmp, "heron_texto.asm")
        with open(texto, "w", encoding="utf-8") as f:
            f.writelines(lineas + ['.INCLUDE "fpu_texto.asm"\n'])
        con_lib, _, ens = ensamblar_archivo(heron)
        con_texto, _, _ = ensamblar_archivo(texto)
    check("heron.asm: mismo binario con fpu.lib que con fpu.asm como texto",
          bytes(con_lib) == bytes(con_texto), f"{len(con_lib)} vs {len(con_texto)} bytes")
    fpu = [b for b in ens.bibliotecas if b.nombre == "fpu"][0]
    check("el código de fpu.lib va justo después del programa", fpu.base == ens.fin)
    emu = nueva_maquina(bytes(con_lib))
    correr(emu)
    check("heron.asm corre y converge", "comprobacion y*y = 12345.678" in emu.salida)


DOBLE = """; biblioteca de prueba: TOS <- 2*TOS
doble:
    DUP
    ADD
    RET
dir_doble: .WORD doble          ; dirección propia: se reubica (REUBICA)
largo:     .WORD fin - doble    ; diferencia de direcciones: constante
fin:
"""
USA = """; biblioteca de prueba que usa otra (EXTREF)
#include "doble"
cuadruple:
    CALL doble
    CALL doble
    RET
"""
PROGRAMA = """#include <usa>
inicio:
    PUSH 21
    CALL doble          ; 42 = '*'
    OUT
    PUSH 12
    CALL cuadruple      ; 48 = '0'
    OUT
    HALT
"""


def t_enlace():
    print("Reubicación y referencias entre bibliotecas")
    with tempfile.TemporaryDirectory() as tmp:
        libdir = os.path.join(tmp, "lib")
        os.mkdir(libdir)
        for n, t in (("doble", DOBLE), ("usa", USA)):
            with open(os.path.join(libdir, n + ".asm"), "w", encoding="utf-8") as f:
                f.write(t)
        doble = compilar_biblioteca(os.path.join(libdir, "doble.asm"), "doble",
                                    os.path.join(libdir, "doble.lib"))
        usa = compilar_biblioteca(os.path.join(libdir, "usa.asm"), "usa",
                                  os.path.join(libdir, "usa.lib"))
        check("doble.lib anota el campo de dir_doble en REUBICA",
              doble.reubicaciones == [doble.globales["dir_doble"]])
        check("usa.lib requiere doble y la llama con EXTREF",
              usa.requiere == ["doble"] and [s for _, s in usa.refs_externas] == ["doble", "doble"])
        prog = os.path.join(tmp, "prog.asm")
        with open(prog, "w", encoding="utf-8") as f:
            f.write(PROGRAMA)
        codigo, sim, ens = ensamblar_archivo(prog, [libdir])
        check("se cargan en orden de dependencias", [b.nombre for b in ens.bibliotecas]
              == ["doble", "usa"])
        d = sim["dir_doble"] - 0x1000
        check("REUBICA: dir_doble apunta a doble ya ubicada",
              int.from_bytes(codigo[d:d + 8], "big") == sim["doble"])
        d = sim["largo"] - 0x1000
        check("una diferencia de direcciones no se reubica",
              int.from_bytes(codigo[d:d + 8], "big") == 3 + 8 + 8)   # DUP ADD RET + 2 palabras
        emu = nueva_maquina(bytes(codigo))
        correr(emu, max_pasos=1000)
        check("el programa enlazado corre: salida '*0'", emu.salida == "*0", repr(emu.salida))


def t_errores():
    print("Errores con archivo y línea originales")
    with tempfile.TemporaryDirectory() as tmp:
        def prog(nombre, texto):
            ruta = os.path.join(tmp, nombre)
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)
            return ruta
        e = error_de(prog("a.asm", '.BIBLIOTECA "/no/existe.lib"\nHALT\n'))
        check("biblioteca inexistente", "no se pudo abrir la biblioteca" in e, e)
        prog("rota.lib", "BIBLIOTECA rota\nTAMANO 9\nCODIGO #00\nFIN\n")
        e = error_de(prog("b.asm", '#include "rota"\nHALT\n'))
        check("biblioteca dañada (TAMANO no coincide)", "dañada" in e, e)
        e = error_de(prog("c.asm", "#include <fpu>\nfpu_fadd:\n    HALT\n"))
        check("choque de nombres con una biblioteca", "ya lo define la biblioteca fpu" in e, e)
        prog("defs.inc", "; definiciones\n\n    NOEXISTE 3\n")
        e = error_de(prog("d.asm", "#define UNO 1\n#define DOS 2\n; comentario\n"
                                   "    PUSH UNO\n    FOO\n    HALT\n"))
        check("error en el programa: línea 5 (después de #define)", "d.asm:5:" in e, e)
        e = error_de(prog("e.asm", '#include <macros>\n#include "defs.inc"\n    HALT\n'))
        check("error dentro de un archivo incluido: defs.inc:3", "defs.inc:3:" in e, e)
        e = error_de(prog("f.asm", "#include <macros>\n\n    MOV x\n.VAR x\n"))
        check("macro de biblioteca con aridad equivocada: f.asm:3", "f.asm:3:" in e
              and "MOV" in e, e)


def t_visor():
    print("Visor")
    if importlib.util.find_spec("tkinter") is None:
        print("  (Tkinter no está instalado: se omite)")
        return
    import visor
    filas = visor.desensamblar(bytes.fromhex("10 0000000000000005 45 27"))
    check("desensambla un .hex", [f["texto"] for f in filas] == ["PUSH 0x5", "OUT", "HALT"],
          str(filas))


def main():
    for t in (t_formato, t_equivalencia, t_enlace, t_errores, t_visor):
        t()
    print(f"\n{'FALLOS: %d' % fallos if fallos else 'OK: bibliotecas y cadena unificada'}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
