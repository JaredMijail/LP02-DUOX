#!/usr/bin/env python3
"""
Pruebas de aceptación de la gramática libre de contexto de DUOXC (Taller #02a).

El script hace tres cosas:

1. Lee la gramática E-BNF de docs/gramatica_duoxc.md y comprueba que todos
   los no terminales estén definidos y referenciados.
2. Convierte la E-BNF a BNF y reconoce los programas con un analizador
   Earley, de modo que no se depende de una herramienta externa.
3. Ejecuta los casos de docs/pruebas_gramatica/casos/: los de validos/ deben
   ser aceptados y los de invalidos/ deben ser rechazados. También incluye
   AnalizadorLexico/test_programa.dx como caso válido de regresión.

Uso:
    python3 docs/pruebas_gramatica/validar_gramatica.py
    python3 docs/pruebas_gramatica/validar_gramatica.py archivo1.dx archivo2.dx

Con argumentos, cada archivo se valida como programa que debe ser aceptado.
No requiere dependencias externas: solo la biblioteca estándar de Python.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict, namedtuple
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
GRAMATICA = Path(__file__).resolve().parents[1] / "gramatica_duoxc.md"
CASOS = Path(__file__).resolve().parent / "casos"
PROGRAMA_LEXER = RAIZ / "02_compilador" / "01_analizador_lexico" / "test_programa.dx"

Token = namedtuple("Token", "tipo lexema linea columna")

# ---------------------------------------------------------------------------
# 1. Lectura de la E-BNF
# ---------------------------------------------------------------------------

class ErrorEBNF(Exception):
    pass


class Terminal:
    def __init__(self, texto: str):
        self.texto = texto

    def __repr__(self) -> str:
        return f"Terminal({self.texto!r})"


class NoTerminal:
    def __init__(self, nombre: str):
        self.nombre = nombre

    def __repr__(self) -> str:
        return f"NoTerminal({self.nombre})"


class Secuencia:
    def __init__(self, elementos: list):
        self.elementos = elementos

    def __repr__(self) -> str:
        return f"Secuencia({self.elementos!r})"


class Alternativa:
    def __init__(self, opciones: list):
        self.opciones = opciones

    def __repr__(self) -> str:
        return f"Alternativa({self.opciones!r})"


class Opcional:
    def __init__(self, contenido):
        self.contenido = contenido

    def __repr__(self) -> str:
        return f"Opcional({self.contenido!r})"


class Repeticion:
    def __init__(self, contenido):
        self.contenido = contenido

    def __repr__(self) -> str:
        return f"Repeticion({self.contenido!r})"


def lexemas_ebnf(texto: str) -> list[tuple[str, str]]:
    """Tokeniza una especificación E-BNF (sin comentarios)."""
    tokens = []
    i = 0
    while i < len(texto):
        c = texto[i]
        if c.isspace():
            i += 1
            continue
        if c == "'":
            j = i + 1
            while j < len(texto) and texto[j] != "'":
                j += 1
            if j >= len(texto):
                raise ErrorEBNF("terminal entre comillas sin cerrar")
            tokens.append(("TERMINAL", texto[i + 1:j]))
            i = j + 1
            continue
        if texto.startswith("::=", i):
            tokens.append(("SIMBOLO", "::="))
            i += 3
            continue
        if c in "|;[]{}()":
            tokens.append(("SIMBOLO", c))
            i += 1
            continue
        m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", texto[i:])
        if m:
            tokens.append(("NOMBRE", m.group(0)))
            i += len(m.group(0))
            continue
        raise ErrorEBNF(f"carácter inesperado {c!r} en la posición {i}")
    return tokens


class ParserEBNF:
    def __init__(self, texto: str):
        self.tokens = lexemas_ebnf(texto)
        self.pos = 0

    def _ver(self) -> tuple[str, str]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ("EOF", "")

    def _tomar(self) -> tuple[str, str]:
        token = self._ver()
        self.pos += 1
        return token

    def _esperar(self, clase: str, valor: str) -> None:
        token = self._tomar()
        if token != (clase, valor):
            raise ErrorEBNF(f"se esperaba {clase} {valor!r}, llegó {token!r}")

    def parsear(self) -> list[tuple[str, object]]:
        producciones = []
        while self._ver()[0] != "EOF":
            clase, nombre = self._tomar()
            if clase != "NOMBRE":
                raise ErrorEBNF(f"se esperaba un no terminal, llegó {nombre!r}")
            self._esperar("SIMBOLO", "::=")
            producciones.append((nombre, self._expresion()))
            self._esperar("SIMBOLO", ";")
        return producciones

    def _expresion(self):
        opciones = [self._secuencia()]
        while self._ver() == ("SIMBOLO", "|"):
            self._tomar()
            opciones.append(self._secuencia())
        return opciones[0] if len(opciones) == 1 else Alternativa(opciones)

    def _secuencia(self):
        elementos = []
        while True:
            clase, valor = self._ver()
            if clase == "EOF" or (clase == "SIMBOLO" and valor in "|;)]}"):
                break
            elementos.append(self._atomo())
        if not elementos:
            return Secuencia([])
        return elementos[0] if len(elementos) == 1 else Secuencia(elementos)

    def _atomo(self):
        clase, valor = self._tomar()
        if clase == "TERMINAL":
            return Terminal(valor)
        if clase == "NOMBRE":
            # Convención de la gramática: los terminales léxicos se escriben
            # en mayúsculas (ID, ID_TIPO, DEC_INT, FLOAT, ...).
            if re.fullmatch(r"[A-Z][A-Z0-9_]*", valor):
                return Terminal(valor)
            return NoTerminal(valor)
        if clase == "SIMBOLO" and valor == "(":
            expresion = self._expresion()
            self._esperar("SIMBOLO", ")")
            return expresion
        if clase == "SIMBOLO" and valor == "[":
            expresion = self._expresion()
            self._esperar("SIMBOLO", "]")
            return Opcional(expresion)
        if clase == "SIMBOLO" and valor == "{":
            expresion = self._expresion()
            self._esperar("SIMBOLO", "}")
            return Repeticion(expresion)
        raise ErrorEBNF(f"átomo inesperado {valor!r}")


class GramaticaBNF:
    """Convierte una gramática E-BNF a reglas BNF aptas para Earley."""

    def __init__(self, producciones: list[tuple[str, object]]):
        self.reglas: dict[str, list[list[tuple[str, str]]]] = defaultdict(list)
        self._contador = 0
        for izquierda, derecha in producciones:
            self._agregar(izquierda, derecha)

    def _nuevo(self) -> str:
        self._contador += 1
        return f"_e{self._contador}"

    def _simbolo(self, expresion) -> tuple[str, str]:
        if isinstance(expresion, Terminal):
            return ("T", expresion.texto)
        if isinstance(expresion, NoTerminal):
            return ("N", expresion.nombre)
        if isinstance(expresion, Secuencia):
            if len(expresion.elementos) == 1:
                return self._simbolo(expresion.elementos[0])
            nombre = self._nuevo()
            self.reglas[nombre].append([self._simbolo(x) for x in expresion.elementos])
            return ("N", nombre)
        if isinstance(expresion, Alternativa):
            nombre = self._nuevo()
            for opcion in expresion.opciones:
                self.reglas[nombre].append(self._lado(opcion))
            return ("N", nombre)
        if isinstance(expresion, Opcional):
            nombre = self._nuevo()
            self.reglas[nombre].append([])
            self.reglas[nombre].append([self._simbolo(expresion.contenido)])
            return ("N", nombre)
        if isinstance(expresion, Repeticion):
            nombre = self._nuevo()
            self.reglas[nombre].append([])
            self.reglas[nombre].append([self._simbolo(expresion.contenido), ("N", nombre)])
            return ("N", nombre)
        raise TypeError(f"expresión E-BNF desconocida: {expresion!r}")

    def _lado(self, expresion) -> list[tuple[str, str]]:
        if isinstance(expresion, Secuencia):
            return [self._simbolo(x) for x in expresion.elementos]
        return [self._simbolo(expresion)]

    def _agregar(self, izquierda: str, derecha) -> None:
        if isinstance(derecha, Alternativa):
            for opcion in derecha.opciones:
                self.reglas[izquierda].append(self._lado(opcion))
        else:
            self.reglas[izquierda].append(self._lado(derecha))


def leer_gramatica(ruta: Path) -> tuple[list[tuple[str, object]], GramaticaBNF]:
    texto = ruta.read_text(encoding="utf-8")
    try:
        bloque = texto.split("```ebnf", 1)[1].split("```", 1)[0]
    except IndexError as exc:
        raise ErrorEBNF(f"no se encontró un bloque ```ebnf en {ruta}") from exc
    bloque = re.sub(r"\(\*.*?\*\)", " ", bloque, flags=re.S)
    producciones = ParserEBNF(bloque).parsear()
    return producciones, GramaticaBNF(producciones)


def comprobar_completitud(producciones, gramatica: GramaticaBNF) -> tuple[bool, str]:
    izquierdas = [izquierda for izquierda, _ in producciones]
    definidos = set(gramatica.reglas)  # incluye los no terminales temporales _eN
    duplicados = sorted({x for x in izquierdas if izquierdas.count(x) > 1})
    referidos = set()
    for reglas in gramatica.reglas.values():
        for lado in reglas:
            for clase, valor in lado:
                if clase == "N":
                    referidos.add(valor)
    indefinidos = sorted(referidos - definidos)
    sin_referencia = sorted(definidos - referidos - {"program"})
    problemas = []
    if duplicados:
        problemas.append("producciones duplicadas: " + ", ".join(duplicados))
    if indefinidos:
        problemas.append("no terminales indefinidos: " + ", ".join(indefinidos))
    if sin_referencia:
        problemas.append("no terminales sin referencia: " + ", ".join(sin_referencia))
    detalle = (
        f"{len(producciones)} producciones, {len(definidos)} no terminales, "
        f"{sum(len(x) for x in gramatica.reglas.values())} reglas BNF"
    )
    if problemas:
        return False, detalle + ". " + "; ".join(problemas)
    return True, detalle


# ---------------------------------------------------------------------------
# 2. Léxico de DUOXC
# ---------------------------------------------------------------------------

PALABRAS = {
    "if", "elif", "else", "fi", "while", "do", "done", "for", "in",
    "break", "continue", "return", "int", "float", "char", "bool", "string",
    "void", "struct", "array", "matrix", "true", "false", "null", "print",
    "println", "input", "func", "proc", "asm", "interrupt", "halt", "and",
    "or", "not", "new", "free", "sizeof",
}

OPERADORES = sorted(
    ["**", "->", "=>", "::", "<<", ">>", "<=", ">=", "==", "!=",
     "&&", "||", "+=", "-=", "*=", "/=", "%="],
    key=len,
    reverse=True,
)

SIMBOLOS = set("+-*/%&|^~!<>=(){}[];,:.")


class ErrorLexico(Exception):
    pass


class Lexer:
    """Léxico suficiente para validar sintácticamente los programas DUOXC.

    Los nombres ya declarados con ``struct`` se emiten como ``ID_TIPO`` para
    que la gramática no confunda una declaración de puntero (``T * x``) con
    una multiplicación. Es el refinamiento léxico descrito en la sección 5
    de docs/gramatica_duoxc.md.
    """

    def __init__(self, fuente: str):
        self.fuente = fuente
        self.i = 0
        self.linea = 1
        self.columna = 1
        self.tipos: set[str] = set()
        self.tokens: list[Token] = []

    def _avanzar(self, n: int) -> None:
        fragmento = self.fuente[self.i:self.i + n]
        nueva_linea = fragmento.rfind("\n")
        if nueva_linea >= 0:
            self.linea += fragmento.count("\n")
            self.columna = len(fragmento) - nueva_linea
        else:
            self.columna += n
        self.i += n

    def _agregar(self, tipo: str, lexema: str, linea: int, columna: int) -> None:
        self.tokens.append(Token(tipo, lexema, linea, columna))

    def tokenizar(self) -> list[Token]:
        f = self.fuente
        while self.i < len(f):
            c = f[self.i]
            if c.isspace():
                self._avanzar(1)
                continue
            if f.startswith("//", self.i):
                fin = f.find("\n", self.i)
                self._avanzar(len(f) - self.i if fin < 0 else fin - self.i)
                continue
            if f.startswith("/*", self.i):
                fin = f.find("*/", self.i + 2)
                if fin < 0:
                    raise ErrorLexico(f"comentario sin cerrar en {self.linea}:{self.columna}")
                self._avanzar(fin + 2 - self.i)
                continue
            if c in "'\"":
                j = self._fin_literal(self.i, c)
                self._agregar("CHAR" if c == "'" else "STRING", f[self.i:j],
                              self.linea, self.columna)
                self._avanzar(j - self.i)
                continue
            if c == "@":
                m = re.match(r"@asm_[A-Za-z_][A-Za-z0-9_]*", f[self.i:])
                if m:
                    self._agregar(m.group(0), m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                self._agregar("@", "@", self.linea, self.columna)
                self._avanzar(1)
                continue
            if c.isdigit() or (c == "." and self.i + 1 < len(f) and f[self.i + 1].isdigit()):
                m = re.match(r"0[xX][0-9A-Fa-f]+", f[self.i:])
                if m:
                    self._agregar("HEX_INT", m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                m = re.match(r"0[bB][01]+", f[self.i:])
                if m:
                    self._agregar("BIN_INT", m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                m = re.match(r"(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", f[self.i:])
                if m:
                    self._agregar("FLOAT", m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                m = re.match(r"[0-9]+[eE][+-]?[0-9]+", f[self.i:])
                if m:
                    self._agregar("FLOAT", m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                m = re.match(r"[0-9]+", f[self.i:])
                if m:
                    self._agregar("DEC_INT", m.group(0), self.linea, self.columna)
                    self._avanzar(len(m.group(0)))
                    continue
                raise ErrorLexico(f"número inválido en {self.linea}:{self.columna}")
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", f[self.i:])
            if m:
                palabra = m.group(0)
                tras_struct = bool(self.tokens) and self.tokens[-1].tipo == "struct"
                tipo = palabra if palabra in PALABRAS else (
                    "ID_TIPO" if palabra in self.tipos else "ID"
                )
                self._agregar(tipo, palabra, self.linea, self.columna)
                if tras_struct:
                    self.tipos.add(palabra)
                self._avanzar(len(palabra))
                continue
            for operador in OPERADORES:
                if f.startswith(operador, self.i):
                    self._agregar(operador, operador, self.linea, self.columna)
                    self._avanzar(len(operador))
                    break
            else:
                if c in SIMBOLOS:
                    self._agregar(c, c, self.linea, self.columna)
                    self._avanzar(1)
                else:
                    raise ErrorLexico(
                        f"carácter no reconocido {c!r} en {self.linea}:{self.columna}"
                    )
        return self.tokens

    def _fin_literal(self, inicio: int, comilla: str) -> int:
        j = inicio + 1
        while j < len(self.fuente):
            if self.fuente[j] == "\\":
                if j + 1 >= len(self.fuente):
                    break
                j += 2
                continue
            if self.fuente[j] == comilla:
                return j + 1
            if self.fuente[j] == "\n":
                break
            j += 1
        raise ErrorLexico(f"literal sin cerrar en {self.linea}:{self.columna}")


# ---------------------------------------------------------------------------
# 3. Reconocedor Earley
# ---------------------------------------------------------------------------

class Earley:
    def __init__(self, gramatica: GramaticaBNF, tokens: list[Token]):
        self.reglas = gramatica.reglas
        self.tokens = tokens

    def _coincide(self, simbolo: tuple[str, str], token: Token) -> bool:
        return simbolo[0] == "T" and simbolo[1] == token.tipo

    def reconocer(self) -> tuple[bool, int]:
        n = len(self.tokens)
        chart: list[set[tuple[str, int, int, int]]] = [set() for _ in range(n + 1)]

        def agregar(indice: int, item: tuple[str, int, int, int]) -> bool:
            if item in chart[indice]:
                return False
            chart[indice].add(item)
            return True

        for alternativa in range(len(self.reglas.get("program", []))):
            agregar(0, ("program", alternativa, 0, 0))

        for i in range(n + 1):
            cambio = True
            while cambio:
                cambio = False
                for izquierda, alternativa, punto, inicio in list(chart[i]):
                    lado = self.reglas[izquierda][alternativa]
                    if punto < len(lado):
                        simbolo = lado[punto]
                        if simbolo[0] == "N":
                            for j in range(len(self.reglas.get(simbolo[1], []))):
                                if agregar(i, (simbolo[1], j, 0, i)):
                                    cambio = True
                        elif i < n and self._coincide(simbolo, self.tokens[i]):
                            if agregar(i + 1, (izquierda, alternativa, punto + 1, inicio)):
                                cambio = True
                    else:
                        for izq2, alt2, punto2, inicio2 in list(chart[inicio]):
                            lado2 = self.reglas[izq2][alt2]
                            if (punto2 < len(lado2)
                                    and lado2[punto2] == ("N", izquierda)):
                                if agregar(i, (izq2, alt2, punto2 + 1, inicio2)):
                                    cambio = True

        aceptado = any(
            izquierda == "program" and alternativa == 0
            and punto == len(self.reglas[izquierda][alternativa])
            and inicio == 0
            for izquierda, alternativa, punto, inicio in chart[n]
        )
        alcanzado = max((i for i, conjunto in enumerate(chart) if conjunto), default=0)
        return aceptado, alcanzado


def describir_fallo(tokens: list[Token], indice: int) -> str:
    if not tokens:
        return "el programa está vacío"
    indice = min(indice, len(tokens) - 1)
    desde = max(0, indice - 4)
    hasta = min(len(tokens), indice + 5)
    partes = []
    for j in range(desde, hasta):
        t = tokens[j]
        marca = ">>" if j == indice else "  "
        partes.append(f"{marca} {t.linea}:{t.columna} {t.tipo}({t.lexema!r})")
    return "último punto reconocido:\n      " + "\n      ".join(partes)


# ---------------------------------------------------------------------------
# 4. Ejecución de casos
# ---------------------------------------------------------------------------

def validar_fuente(fuente: str, gramatica: GramaticaBNF) -> tuple[bool, str, int]:
    try:
        tokens = Lexer(fuente).tokenizar()
    except ErrorLexico as exc:
        return False, f"error léxico: {exc}", 0
    aceptado, alcanzado = Earley(gramatica, tokens).reconocer()
    if aceptado:
        return True, "", len(tokens)
    return False, describir_fallo(tokens, alcanzado), len(tokens)


def mostrar(ruta: Path) -> str:
    try:
        return str(ruta.relative_to(RAIZ))
    except ValueError:
        return str(ruta)


def main(argv: list[str]) -> int:
    try:
        producciones, gramatica = leer_gramatica(GRAMATICA)
    except (OSError, ErrorEBNF) as exc:
        print(f"FALLO  no se pudo leer la gramática: {exc}")
        return 1

    print(f"Gramática: {mostrar(GRAMATICA)}")
    completa, detalle = comprobar_completitud(producciones, gramatica)
    print(f"  {'OK   ' if completa else 'FALLO'}  completitud: {detalle}")
    if not completa:
        return 1

    if argv:
        casos = [(Path(a).resolve(), True) for a in argv]
    else:
        casos = []
        for ruta in sorted((CASOS / "validos").glob("*.dx")):
            casos.append((ruta, True))
        for ruta in sorted((CASOS / "invalidos").glob("*.dx")):
            casos.append((ruta, False))
        if PROGRAMA_LEXER.exists():
            casos.append((PROGRAMA_LEXER, True))

    fallos = 0
    for ruta, esperado_aceptado in casos:
        try:
            fuente = ruta.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"  FALLO  no se pudo leer {ruta}: {exc}")
            fallos += 1
            continue
        aceptado, detalle_fallo, n_tokens = validar_fuente(fuente, gramatica)
        correcto = aceptado == esperado_aceptado
        if correcto:
            etiqueta = "aceptado" if aceptado else "rechazado"
            extra = f" ({n_tokens} tokens)" if aceptado else " (esperado)"
            print(f"  OK     {mostrar(ruta)}: {etiqueta}{extra}")
        else:
            fallos += 1
            if esperado_aceptado:
                print(f"  FALLO  {mostrar(ruta)}: debía aceptarse")
                print(f"      {detalle_fallo}")
            else:
                print(f"  FALLO  {mostrar(ruta)}: debía rechazarse")

    print()
    print(f"Resultado: {len(casos) - fallos}/{len(casos)} casos correctos")
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
