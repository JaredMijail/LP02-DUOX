"""
Bibliotecas precompiladas de DUOS (formato DUOS-LIB, archivos .lib).

Una biblioteca del lenguaje (macros, fpu, mate, estructuras) se ensambla UNA
vez con `python3 ensamblador.py --bibliotecas` y se guarda en
`bibliotecas/<nombre>.lib`. Cuando un programa hace `#include <fpu>`, el
preprocesador no copia el texto de fpu.asm: deja la línea

    .BIBLIOTECA "…/bibliotecas/fpu.lib"

y el ensamblador lee aquí ese archivo, coloca su código después del programa,
lo reubica y resuelve sus símbolos. Es la misma idea de una biblioteca de C
(código ya compilado + su encabezado): el código de la biblioteca no se vuelve
a ensamblar, y lo que no puede ir compilado (las macros, que se expanden en el
programa que las usa) viaja como texto en la interfaz de la biblioteca.

Formato (texto, una declaración por línea, ';' inicia comentario):

    BIBLIOTECA nombre
    REQUIERE otra                       bibliotecas que hay que cargar antes
    CONSTANTE nombre, valor             .EQU exportados (valores absolutos)
    MACRO nombre p1, p2, ...            macro exportada; su cuerpo va en
    CUERPO "texto de una línea"         líneas CUERPO (cadenas JSON)
    FINMACRO
    TAMANO n                            bytes de código y datos
    GLOBAL nombre, desplazamiento       etiquetas exportadas (desde el inicio)
    CODIGO #hex                         el código de máquina, por tramos
    REUBICA d1, d2, ...                 campos de 8 bytes que son direcciones
                                        propias: al cargar se les suma la base
    EXTREF d, símbolo                   campos que valen la dirección de un
                                        símbolo de OTRA biblioteca
    LINEA d, tam, "origen", "texto"     de dónde salió cada instrucción
                                        (para el listado y el visor)
    FIN

El archivo se lee con un analizador léxico hecho con lex.py (PLY), como el
del ensamblador, y un reconocedor de una declaración por línea.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ply import lex  # noqa: E402

PALABRAS = {"BIBLIOTECA", "REQUIERE", "CONSTANTE", "MACRO", "CUERPO", "FINMACRO",
            "TAMANO", "GLOBAL", "CODIGO", "REUBICA", "EXTREF", "LINEA", "FIN"}


class ErrorBiblioteca(Exception):
    pass


# ------------------------------------------------------------------ léxico
tokens = ("ID", "NUMERO", "DATOS", "CADENA", "COMA", "NL")

t_ignore = " \t\r"
t_ignore_COMENTARIO = r";[^\n]*"
t_COMA = r","


def t_DATOS(t):
    r"\#[0-9A-Fa-f]*"
    t.value = bytes.fromhex(t.value[1:])
    return t


def t_NUMERO(t):
    r"-?(0[xX][0-9A-Fa-f]+|\d+)"
    t.value = int(t.value, 0)
    return t


def t_CADENA(t):
    r'"(\\.|[^"\\\n])*"'
    t.value = json.loads(t.value)
    return t


def t_ID(t):
    r"[A-Za-z_.%][\w.%]*"
    return t


def t_NL(t):
    r"\n+"
    t.lexer.lineno += len(t.value)
    return t


def t_error(t):
    raise ErrorBiblioteca(f"línea {t.lexer.lineno}: carácter no válido {t.value[0]!r}")


_lexer = lex.lex()


# ------------------------------------------------------------------ modelo
@dataclass
class MacroLib:
    nombre: str
    params: list
    cuerpo: list            # líneas de texto


@dataclass
class Biblioteca:
    nombre: str
    ruta: str = ""
    requiere: list = field(default_factory=list)
    constantes: dict = field(default_factory=dict)     # nombre -> valor
    macros: list = field(default_factory=list)         # [MacroLib]
    codigo: bytearray = field(default_factory=bytearray)
    globales: dict = field(default_factory=dict)       # nombre -> desplazamiento
    reubicaciones: list = field(default_factory=list)  # desplazamientos
    refs_externas: list = field(default_factory=list)  # (desplazamiento, símbolo)
    lineas: list = field(default_factory=list)         # (desp, tam, origen, texto)
    base: int = 0                                      # dirección asignada al cargar


def _declaraciones(texto: str):
    """Agrupa los tokens por línea: [(num_linea, [tokens])]."""
    lx = _lexer.clone()
    lx.lineno = 1
    lx.input(texto)
    actual, linea = [], 1
    while True:
        t = lx.token()
        if t is None or t.type == "NL":
            if actual:
                yield linea, actual
            actual = []
            if t is None:
                return
            linea = lx.lineno
            continue
        if not actual:
            linea = t.lineno
        actual.append(t)


def _valores(toks: list, tipos: tuple, donde: str) -> list:
    """Valores separados por comas, comprobando el tipo de cada uno."""
    vals = []
    for k, t in enumerate(toks):
        if k % 2 == 1:
            if t.type != "COMA":
                raise ErrorBiblioteca(f"{donde}: se esperaba ','")
            continue
        if t.type not in tipos:
            raise ErrorBiblioteca(f"{donde}: valor inesperado {t.value!r}")
        vals.append(t.value)
    if toks and toks[-1].type == "COMA":
        raise ErrorBiblioteca(f"{donde}: ',' sobrante")
    return vals


def leer(texto: str, ruta: str = "<biblioteca>") -> Biblioteca:
    lib = None
    macro = None
    tam = None
    fin = False
    for num, toks in _declaraciones(texto):
        donde = f"{ruta}:{num}"
        cab = toks[0]
        if cab.type != "ID" or cab.value not in PALABRAS:
            raise ErrorBiblioteca(f"{donde}: declaración desconocida {cab.value!r}")
        p, resto = cab.value, toks[1:]
        if fin:
            raise ErrorBiblioteca(f"{donde}: texto después de FIN")
        if lib is None and p != "BIBLIOTECA":
            raise ErrorBiblioteca(f"{donde}: el archivo debe empezar con BIBLIOTECA")
        if macro is not None and p not in ("CUERPO", "FINMACRO"):
            raise ErrorBiblioteca(f"{donde}: falta FINMACRO de la macro {macro.nombre}")
        if p == "BIBLIOTECA":
            if lib is not None or len(resto) != 1 or resto[0].type != "ID":
                raise ErrorBiblioteca(f"{donde}: BIBLIOTECA nombre")
            lib = Biblioteca(resto[0].value, ruta)
        elif p == "REQUIERE":
            lib.requiere += _valores(resto, ("ID",), donde)
        elif p == "CONSTANTE":
            v = _valores(resto, ("ID", "NUMERO"), donde)
            if len(v) != 2 or not isinstance(v[1], int):
                raise ErrorBiblioteca(f"{donde}: CONSTANTE nombre, valor")
            lib.constantes[v[0]] = v[1]
        elif p == "MACRO":
            if not resto or resto[0].type != "ID":
                raise ErrorBiblioteca(f"{donde}: MACRO nombre p1, p2, ...")
            macro = MacroLib(resto[0].value, _valores(resto[1:], ("ID",), donde), [])
        elif p == "CUERPO":
            if macro is None or len(resto) != 1 or resto[0].type != "CADENA":
                raise ErrorBiblioteca(f"{donde}: CUERPO \"texto\" fuera de una MACRO")
            macro.cuerpo.append(resto[0].value)
        elif p == "FINMACRO":
            if macro is None:
                raise ErrorBiblioteca(f"{donde}: FINMACRO sin MACRO")
            lib.macros.append(macro)
            macro = None
        elif p == "TAMANO":
            v = _valores(resto, ("NUMERO",), donde)
            if len(v) != 1 or v[0] < 0:
                raise ErrorBiblioteca(f"{donde}: TAMANO n")
            tam = v[0]
        elif p == "GLOBAL":
            v = _valores(resto, ("ID", "NUMERO"), donde)
            if len(v) != 2 or not isinstance(v[1], int):
                raise ErrorBiblioteca(f"{donde}: GLOBAL nombre, desplazamiento")
            lib.globales[v[0]] = v[1]
        elif p == "CODIGO":
            for b in _valores(resto, ("DATOS",), donde):
                lib.codigo += b
        elif p == "REUBICA":
            lib.reubicaciones += _valores(resto, ("NUMERO",), donde)
        elif p == "EXTREF":
            v = _valores(resto, ("NUMERO", "ID"), donde)
            if len(v) != 2 or not isinstance(v[0], int):
                raise ErrorBiblioteca(f"{donde}: EXTREF desplazamiento, símbolo")
            lib.refs_externas.append((v[0], v[1]))
        elif p == "LINEA":
            v = _valores(resto, ("NUMERO", "CADENA"), donde)
            if len(v) != 4:
                raise ErrorBiblioteca(f"{donde}: LINEA desp, tam, \"origen\", \"texto\"")
            lib.lineas.append(tuple(v))
        elif p == "FIN":
            fin = True
    if lib is None:
        raise ErrorBiblioteca(f"{ruta}: archivo vacío")
    if macro is not None:
        raise ErrorBiblioteca(f"{ruta}: falta FINMACRO de la macro {macro.nombre}")
    if not fin:
        raise ErrorBiblioteca(f"{ruta}: falta FIN (archivo incompleto)")
    if tam is None or tam != len(lib.codigo):
        raise ErrorBiblioteca(f"{ruta}: TAMANO {tam} no coincide con el código "
                              f"({len(lib.codigo)} bytes)")
    for d in lib.reubicaciones + [d for d, _ in lib.refs_externas]:
        if not 0 <= d <= len(lib.codigo) - 8:
            raise ErrorBiblioteca(f"{ruta}: campo a reubicar fuera del código (0x{d:04X})")
    for n, d in lib.globales.items():
        if not 0 <= d <= len(lib.codigo):
            raise ErrorBiblioteca(f"{ruta}: GLOBAL {n} fuera del código")
    return lib


def leer_archivo(ruta: str) -> Biblioteca:
    with open(ruta, encoding="utf-8") as f:
        return leer(f.read(), ruta)


def _cad(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def escribir(lib: Biblioteca, fuente: str = "") -> str:
    """Texto DUOS-LIB de la biblioteca."""
    out = ["; DUOS-LIB: biblioteca precompilada de la máquina DUOS",
           f"; generada por ensamblador.py --bibliotecas{' desde ' + fuente if fuente else ''}",
           "; no editar a mano: se regenera desde la fuente",
           f"BIBLIOTECA {lib.nombre}"]
    for r in lib.requiere:
        out.append(f"REQUIERE {r}")
    for n, v in lib.constantes.items():
        out.append(f"CONSTANTE {n}, {v}")
    for m in lib.macros:
        out.append(f"MACRO {m.nombre}" + (" " + ", ".join(m.params) if m.params else ""))
        for c in m.cuerpo:
            out.append(f"CUERPO {_cad(c)}")
        out.append("FINMACRO")
    out.append(f"TAMANO {len(lib.codigo)}")
    for n, d in lib.globales.items():
        out.append(f"GLOBAL {n}, 0x{d:04X}")
    for i in range(0, len(lib.codigo), 32):
        out.append("CODIGO #" + lib.codigo[i:i + 32].hex().upper())
    for i in range(0, len(lib.reubicaciones), 8):
        out.append("REUBICA " + ", ".join(f"0x{d:04X}" for d in lib.reubicaciones[i:i + 8]))
    for d, s in lib.refs_externas:
        out.append(f"EXTREF 0x{d:04X}, {s}")
    for d, t, o, x in lib.lineas:
        out.append(f"LINEA 0x{d:04X}, {t}, {_cad(o)}, {_cad(x)}")
    out.append("FIN")
    return "\n".join(out) + "\n"


def sumar_campo(codigo: bytearray, off: int, delta: int) -> None:
    """Suma `delta` al campo de 64 bits (big-endian) que empieza en `off`."""
    v = int.from_bytes(codigo[off:off + 8], "big")
    codigo[off:off + 8] = ((v + delta) & ((1 << 64) - 1)).to_bytes(8, "big")
