"""
Analizador léxico del lenguaje ensamblador de DUOS, construido con lex.py (PLY).

Taller 1, inciso b/e: el ensamblador reconoce sus categorías léxicas con un
metalenguaje del estilo LEX. Cada token se define con una expresión regular
(reglas t_*), igual que en un archivo FLEX; PLY construye el autómata.

Categorías léxicas (tokens):

    ID         nombres: mnemónicos, directivas (.EQU), etiquetas, variables
    NUMERO     entero decimal, hexadecimal (0x..) o binario (0b..)
    REAL       número con punto decimal o exponente (solo para .DOUBLE)
    CARACTER   carácter entre comillas simples: 'A', '\\n'
    CADENA     texto entre comillas dobles: "hola\\n"
    COMA , DOSPUNTOS : PARIZQ ( PARDER )
    MAS + MENOS - POR * DIVENT // MOD % POT ** SHL << SHR >>
    AND & OR | XOR ^ NOT ~

Se descartan los espacios y los comentarios (desde ';' hasta el fin de línea).
Las palabras clave (mnemónicos y directivas) no son tokens aparte: llegan como
ID y el ensamblador las clasifica por tabla, que es la técnica habitual para
no multiplicar las reglas del autómata (Aho et al., sección 3.4.3).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ply import lex  # noqa: E402  (PLY viene incluido en el repositorio)


class ErrorLexico(Exception):
    """Carácter que no pertenece a ninguna categoría léxica."""


tokens = (
    "ID", "NUMERO", "REAL", "CARACTER", "CADENA",
    "COMA", "DOSPUNTOS", "PARIZQ", "PARDER",
    "MAS", "MENOS", "POT", "POR", "DIVENT", "MOD", "SHL", "SHR",
    "AND", "OR", "XOR", "NOT",
)

# ---------------------------------------------------------------- descartes
t_ignore = " \t\r"
t_ignore_COMENTARIO = r";.*"


# ------------------------------------------------- literales (con valor)
# PLY prueba las reglas-función en el orden en que se definen: REAL va antes
# que NUMERO para que "1.5" no se corte en "1" y ".5".
def t_REAL(t):
    r"\d+\.\d*([eE][+-]?\d+)?|\d+[eE][+-]?\d+"
    t.lexema = t.value
    return t


def t_NUMERO(t):
    r"0[xX][0-9A-Fa-f_]+|0[bB][01_]+|\d[\d_]*"
    t.lexema = t.value
    try:
        t.value = int(t.value, 0)
    except ValueError:
        raise ErrorLexico(f"número mal formado {t.value!r} en la columna {t.lexpos + 1}")
    return t


def decodificar(texto: str) -> str:
    """Interpreta las secuencias de escape (\\n, \\t, \\x41, ...)."""
    return bytes(texto, "utf-8").decode("unicode_escape")


def t_CARACTER(t):
    r"'(\\.|[^'\\\n])'"
    t.lexema = t.value
    t.value = ord(decodificar(t.value[1:-1]))
    return t


def t_CADENA(t):
    r'"(\\.|[^"\\\n])*"'
    t.lexema = t.value
    t.value = decodificar(t.value[1:-1])
    return t


def t_ID(t):
    r"[A-Za-z_.][\w.]*"
    return t


# ---------------------------------------------- operadores y puntuación
# Las reglas-cadena se ordenan de la expresión más larga a la más corta, así
# "**" gana a "*", "//" es un solo token y "<<" no se confunde con nada.
t_POT = r"\*\*"
t_DIVENT = r"//"
t_SHL = r"<<"
t_SHR = r">>"
t_MAS = r"\+"
t_MENOS = r"-"
t_POR = r"\*"
t_MOD = r"%"
t_AND = r"&"
t_OR = r"\|"
t_XOR = r"\^"
t_NOT = r"~"
t_COMA = r","
t_DOSPUNTOS = r":"
t_PARIZQ = r"\("
t_PARDER = r"\)"


def t_error(t):
    raise ErrorLexico(f"carácter no válido {t.value[0]!r} en la columna {t.lexpos + 1}")


_lexer = lex.lex()


def tokenizar(linea: str) -> list:
    """Devuelve la lista de tokens de una línea. Cada token tiene .type,
    .value, .lexpos (columna donde empieza) y .fin (columna donde termina),
    para poder recuperar el texto original de un operando."""
    lx = _lexer.clone()
    lx.input(linea)
    salida = []
    while True:
        tok = lx.token()
        if tok is None:
            return salida
        tok.fin = tok.lexpos + len(getattr(tok, "lexema", tok.value))
        salida.append(tok)


def texto(linea: str, toks: list) -> str:
    """Texto original que cubren los tokens `toks` (vacío si no hay)."""
    if not toks:
        return ""
    return linea[toks[0].lexpos:toks[-1].fin]


def dividir_por_comas(toks: list) -> list:
    """Parte una lista de tokens en grupos separados por comas de nivel 0
    (las comas dentro de paréntesis no cuentan)."""
    if not toks:
        return []
    grupos, actual, prof = [], [], 0
    for t in toks:
        if t.type == "PARIZQ":
            prof += 1
        elif t.type == "PARDER":
            prof -= 1
        elif t.type == "COMA" and prof == 0:
            grupos.append(actual)
            actual = []
            continue
        actual.append(t)
    grupos.append(actual)
    if not grupos[-1]:
        grupos.pop()
    return grupos


if __name__ == "__main__":
    # Demostración: python3 lexico_asm.py "inicio: LOAD x ; comentario"
    linea = " ".join(sys.argv[1:]) or "bucle: PUSH (TAM << 3) + 'A' ; ejemplo"
    print(linea)
    for t in tokenizar(linea):
        print(f"  {t.type:<10} {t.value!r}")
