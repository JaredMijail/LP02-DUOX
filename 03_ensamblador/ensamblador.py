"""
Ensamblador de la máquina DUOS (único ensamblador del proyecto).

Traduce un programa escrito con mnemónicos al código de máquina de DUOS. NO
amplía el repertorio de instrucciones: cada macro se expande únicamente a
instrucciones nativas.

Cadena completa (todo pasa por aquí, en este orden):

    programa.asm
      │  1. preprocesador (preprocesador/pp, FLEX + C) con -m: resuelve
      │     #define, #ifdef, #include de texto y deja marcas #linea para
      │     saber de qué archivo y línea viene cada línea. Un #include de
      │     una biblioteca precompilada (x.lib) NO copia texto: deja
      │     .BIBLIOTECA "x.lib"
      ▼
      2. léxico (lexico_asm.py, lex.py de PLY): tokens de cada línea
      3. macros y bibliotecas: expande .MACRO, PRINTS, PUTC y carga cada
         .BIBLIOTECA (biblioteca.py): sus constantes, macros y símbolos
      4. paso 1: direcciones y tabla de símbolos del programa
      5. ubicación: el código de cada biblioteca va después del programa,
         en orden de dependencias; se reubica (REUBICA) y se resuelven las
         referencias entre bibliotecas (EXTREF)
      6. paso 2: código de máquina
      ▼
    programa.hex (para el cargador), .lst (listado) y .sym (tabla de símbolos)

Repertorio nativo (opcodes y formatos de docs/ISA_CPU.md):

    Tipo 0 (1 byte): operan sobre TOS/NOS
        NOP 00  ADD 01  SUB 02  MUL 03  DIV 04  MOD 05  AND 06  OR 07
        XOR 08  NOT 09  SHL 0A  SHR 0B  POP 11  DUP 12  SWAP 13
        LOAD_OFF 16  STORE_OFF 17  RET 26  HALT 27  GET_CORE 30  LOCK 31
        UNLOCK 32  CORE_YIELD 34  IN_PORT 40  OUT_PORT 41  NET_SEND 42
        NET_RECV 43  NET_STAT 44  OUT 45  CACHE_FLUSH 50  SET_FLAGS 52
        GET_FLAGS 53  INT 54  IRET 55  EI 56  DI 57
    Tipo 1 (9 bytes): opcode + operando de 64 bits
        PUSH 10 imm  LOAD 14 dir  STORE 15 dir  LOAD_IMM 18 imm (LDI)
        JMP 20 addr  JZ 21 addr  JNZ 22 addr  JGT 23 addr  JLT 24 addr
        CALL 25 addr  CORE_START 33 addr
    Tipo 2 (17 bytes): opcode + dos direcciones de 64 bits
        MEM_COPY 51 src, dst

Directivas:
    etiqueta:                 define una etiqueta (dirección absoluta)
    .EQU nombre, expr         constante simbólica
    .WORD expr[, expr...]     palabras de 64 bits (big-endian)
    .DOUBLE real[, real...]   palabras con el patrón IEEE 754 binary64 del real
    .VAR a, b, ...            reserva una palabra en cero para cada nombre
    .MACRO nombre p1, p2 ...  define una macro; en el cuerpo se usa \\p1 ...
    .ENDM                     fin de la macro. %%x crea etiquetas locales.
    .BIBLIOTECA "x.lib"       enlaza una biblioteca precompilada (la escribe
                              el preprocesador al ver #include <x>)
    PRINTS "texto"            pseudo-instrucción: PUSH c ; OUT por carácter
    PUTC expr                 pseudo-instrucción: PUSH expr ; OUT
    #include / .INCLUDE       los resuelve el preprocesador

Expresiones: enteros (decimal, 0x.., 0b..), 'c', nombres, + - * // % << >>
& | ^ ** ~ y paréntesis, con la precedencia de Python.

Uso:
    python3 ensamblador.py programa.asm [-o salida.hex] [-I dir]
        -> salida.hex, salida.lst y salida.sym
    python3 ensamblador.py --bibliotecas
        -> (re)compila las bibliotecas del lenguaje en bibliotecas/*.lib
"""
from __future__ import annotations

import os
import json
import re
import struct
import subprocess
import sys
from dataclasses import dataclass, field

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from lexico_asm import ErrorLexico, dividir_por_comas, texto, tokenizar  # noqa: E402
from biblioteca import (Biblioteca, ErrorBiblioteca, MacroLib, escribir,  # noqa: E402
                        leer_archivo, sumar_campo)

RAIZ = os.path.dirname(AQUI)
PP = os.path.join(RAIZ, "01_preprocesador", "pp")
PP_PY = os.path.join(RAIZ, "01_preprocesador", "pp.py")
BIBLIOTECAS = os.path.join(AQUI, "bibliotecas")
FUENTES = os.path.join(BIBLIOTECAS, "fuentes")

# Bibliotecas del lenguaje, en orden de dependencias: (nombre, fuente)
FUENTES_BIBLIOTECAS = [
    ("macros", os.path.join(FUENTES, "macros.inc")),
    ("fpu", os.path.join(FUENTES, "fpu.asm")),
    ("mate", os.path.join(FUENTES, "mate.inc")),
    ("memoria", os.path.join(FUENTES, "memoria.asm")),
    ("estructuras", os.path.join(RAIZ, "06_pruebas_e_integracion", "tarea29", "lib", "estructuras.inc")),
]

BASE = 0x1000          # origen del programa: Global.PROGRAMA_BASE
MASK64 = (1 << 64) - 1
LIMITE_SEGURO = 0xF000  # por encima está la pila del sistema (SP = 0xFFFF)

# mnemónico -> (opcode, bytes totales, tipo de operando)
#   None: sin operando ; "imm": inmediato de 8 bytes ; "dir": dirección de 8
#   bytes ; "addr": destino absoluto de 8 bytes ; "bloque": dos direcciones.
ISA = {
    "NOP": (0x00, 1, None),
    "ADD": (0x01, 1, None),
    "SUB": (0x02, 1, None),
    "MUL": (0x03, 1, None),
    "DIV": (0x04, 1, None),
    "MOD": (0x05, 1, None),
    "AND": (0x06, 1, None),
    "OR": (0x07, 1, None),
    "XOR": (0x08, 1, None),
    "NOT": (0x09, 1, None),
    "SHL": (0x0A, 1, None),
    "SHR": (0x0B, 1, None),
    "PUSH": (0x10, 9, "imm"),
    "POP": (0x11, 1, None),
    "DUP": (0x12, 1, None),
    "SWAP": (0x13, 1, None),
    "LOAD": (0x14, 9, "dir"),
    "STORE": (0x15, 9, "dir"),
    "LOAD_OFF": (0x16, 1, None),
    "STORE_OFF": (0x17, 1, None),
    "LOAD_IMM": (0x18, 9, "imm"),
    "LDI": (0x18, 9, "imm"),
    "JMP": (0x20, 9, "addr"),
    "JZ": (0x21, 9, "addr"),
    "JNZ": (0x22, 9, "addr"),
    "JGT": (0x23, 9, "addr"),
    "JLT": (0x24, 9, "addr"),
    "CALL": (0x25, 9, "addr"),
    "RET": (0x26, 1, None),
    "HALT": (0x27, 1, None),
    "GET_CORE": (0x30, 1, None),
    "LOCK": (0x31, 1, None),
    "UNLOCK": (0x32, 1, None),
    "CORE_START": (0x33, 9, "addr"),
    "CORE_YIELD": (0x34, 1, None),
    "IN_PORT": (0x40, 1, None),
    "OUT_PORT": (0x41, 1, None),
    "NET_SEND": (0x42, 1, None),
    "NET_RECV": (0x43, 1, None),
    "NET_STAT": (0x44, 1, None),
    "OUT": (0x45, 1, None),
    "CACHE_FLUSH": (0x50, 1, None),
    "MEM_COPY": (0x51, 17, "bloque"),
    "SET_FLAGS": (0x52, 1, None),
    "GET_FLAGS": (0x53, 1, None),
    "INT": (0x54, 1, None),
    "IRET": (0x55, 1, None),
    "EI": (0x56, 1, None),
    "DI": (0x57, 1, None),
}


class ErrorEnsamblador(Exception):
    pass


@dataclass
class Linea:
    texto: str
    archivo: str
    num: int
    nivel: int = 0          # profundidad de expansión de macro (para el listado)
    toks: list | None = None
    etiqueta: bool = False


@dataclass
class Elemento:
    tipo: str               # "instr" | "word"
    mnem: str = ""
    expr: str | None = None                       # texto del operando (listado)
    args: list = field(default_factory=list)      # grupos de tokens a evaluar
    dir: int = 0
    tam: int = 0
    origen: Linea | None = None


@dataclass
class Macro:
    nombre: str
    params: list
    cuerpo: list


# ------------------------------------------------------------ preprocesador
MARCA = re.compile(r'^#linea (\d+) "(.*)"$')


def preprocesar(ruta: str, rutas=()) -> str:
    """Pasa `ruta` por el preprocesador (con marcas de línea) y devuelve el
    texto. Busca includes en `rutas` y luego en bibliotecas/."""
    if not os.path.exists(ruta):
        raise ErrorEnsamblador(f"no existe el archivo {ruta}")
    # Se usa el preprocesador FLEX si está compilado; si no, su traducción a
    # Python (01_preprocesador/pp.py), que funciona en cualquier sistema.
    cmd = [PP, "-m"] if os.path.exists(PP) else [sys.executable, PP_PY, "-m"]
    for r in rutas:
        cmd += ["-I", str(r)]
    cmd += ["-I", BIBLIOTECAS, ruta]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise ErrorEnsamblador("preprocesador:\n" + r.stderr.strip())
    return r.stdout


def _quitar_comentario(s: str) -> str:
    """Quita el comentario de una línea cruda (sin tokenizar). Se usa solo
    para el cuerpo de las macros, que se guarda tal cual hasta expandirlo."""
    fuera = []
    en_cad = None
    for c in s:
        if en_cad:
            fuera.append(c)
            if c == en_cad:
                en_cad = None
            continue
        if c in "\"'":
            en_cad = c
        elif c == ";":
            break
        fuera.append(c)
    return "".join(fuera).rstrip()


def _dividir_args(s: str) -> list:
    """Texto de cada argumento separado por comas (usa el léxico)."""
    toks = tokenizar(s)
    return [texto(s, g) for g in dividir_por_comas(toks)]


# ------------------------------------------------------------- valores
@dataclass
class Valor:
    """Resultado de evaluar una expresión.

    v      valor numérico con las etiquetas en su dirección nominal (0x1000+)
    r      coeficiente de reubicación: cuántas veces aparece "la base del
           programa" en el valor (1 = es una dirección del programa, 0 = es
           una constante). Es la técnica clásica de los ensambladores
           reubicables (Beck, System Software, sección 2.3).
    ext    símbolo externo que hay que sumar al enlazar, o None
    malo   la expresión combina direcciones de forma no reubicable (por
           ejemplo, etiqueta * 2); solo es error si hay que reubicar
    """
    v: int
    r: int = 0
    ext: str | None = None
    malo: bool = False


def _lineal(a: Valor, b: Valor, signo: int) -> Valor:
    ext, malo = a.ext, a.malo or b.malo
    if b.ext:
        if signo < 0 or ext:
            malo = True
        else:
            ext = b.ext
    return Valor(a.v + signo * b.v, a.r + signo * b.r, ext, malo)


def _no_lineal(a: Valor, b: Valor | None, v: int) -> Valor:
    usados = [a] + ([b] if b is not None else [])
    malo = any(x.malo or x.r != 0 or x.ext for x in usados)
    return Valor(v, 0, None, malo)


class Evaluador:
    """Evaluador de expresiones por descenso recursivo sobre tokens.

    Gramática (precedencia de Python, de menor a mayor):
        expr    -> xor ( '|' xor )*
        xor     -> and ( '^' and )*
        and     -> shift ( '&' shift )*
        shift   -> suma ( ('<<' | '>>') suma )*
        suma    -> term ( ('+' | '-') term )*
        term    -> unario ( ('*' | '//' | '%') unario )*
        unario  -> ('-' | '+' | '~') unario | pot
        pot     -> prim ( '**' unario )?
        prim    -> NUMERO | CARACTER | ID | '(' expr ')'
    """

    def __init__(self, ens: "Ensamblador", toks: list, pila: tuple):
        self.ens, self.toks, self.i, self.pila = ens, toks, 0, pila

    def _ver(self):
        return self.toks[self.i].type if self.i < len(self.toks) else None

    def _tomar(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def evaluar(self) -> Valor:
        if not self.toks:
            raise ErrorEnsamblador("expresión vacía")
        v = self.expr()
        if self.i != len(self.toks):
            raise ErrorEnsamblador(f"expresión inválida cerca de {self.toks[self.i].value!r}")
        return v

    def expr(self):
        a = self.xor()
        while self._ver() == "OR":
            self._tomar()
            b = self.xor()
            a = _no_lineal(a, b, a.v | b.v)
        return a

    def xor(self):
        a = self.and_()
        while self._ver() == "XOR":
            self._tomar()
            b = self.and_()
            a = _no_lineal(a, b, a.v ^ b.v)
        return a

    def and_(self):
        a = self.shift()
        while self._ver() == "AND":
            self._tomar()
            b = self.shift()
            a = _no_lineal(a, b, a.v & b.v)
        return a

    def shift(self):
        a = self.suma()
        while self._ver() in ("SHL", "SHR"):
            op = self._tomar().type
            b = self.suma()
            if b.v < 0:
                raise ErrorEnsamblador("desplazamiento negativo")
            a = _no_lineal(a, b, a.v << b.v if op == "SHL" else a.v >> b.v)
        return a

    def suma(self):
        a = self.term()
        while self._ver() in ("MAS", "MENOS"):
            op = self._tomar().type
            b = self.term()
            a = _lineal(a, b, 1 if op == "MAS" else -1)
        return a

    def term(self):
        a = self.unario()
        while self._ver() in ("POR", "DIVENT", "MOD"):
            op = self._tomar().type
            b = self.unario()
            if op != "POR" and b.v == 0:
                raise ErrorEnsamblador("división entre cero en una expresión")
            v = a.v * b.v if op == "POR" else a.v // b.v if op == "DIVENT" else a.v % b.v
            if op == "POR" and not a.ext and not b.ext and (a.r == 0 or b.r == 0) \
                    and not a.malo and not b.malo:
                # constante * dirección sigue siendo lineal (k * etiqueta)
                k = b.v if a.r else a.v
                a = Valor(v, (a.r or b.r) * k if (a.r or b.r) else 0)
            else:
                a = _no_lineal(a, b, v)
        return a

    def unario(self):
        t = self._ver()
        if t in ("MENOS", "MAS", "NOT"):
            self._tomar()
            a = self.unario()
            if t == "MENOS":
                return Valor(-a.v, -a.r, None, a.malo or bool(a.ext))
            if t == "MAS":
                return a
            return _no_lineal(a, None, ~a.v)
        return self.pot()

    def pot(self):
        a = self.prim()
        if self._ver() == "POT":
            self._tomar()
            b = self.unario()
            if b.v < 0:
                raise ErrorEnsamblador("exponente negativo")
            a = _no_lineal(a, b, a.v ** b.v)
        return a

    def prim(self):
        t = self._ver()
        if t is None:
            raise ErrorEnsamblador("expresión incompleta")
        tok = self._tomar()
        if t in ("NUMERO", "CARACTER"):
            return Valor(tok.value)
        if t == "ID":
            return self.ens._simbolo(tok.value, self.pila)
        if t == "PARIZQ":
            v = self.expr()
            if self._ver() != "PARDER":
                raise ErrorEnsamblador("falta ')' en la expresión")
            self._tomar()
            return v
        raise ErrorEnsamblador(f"expresión inválida cerca de {tok.value!r}")


# ---------------------------------------------------------- ensamblador
# ---------------------------------------------------------- ensamblador
class Ensamblador:
    """Ensambla un programa (biblioteca=False) o una biblioteca del lenguaje
    (biblioteca=True). En modo biblioteca los símbolos de OTRAS bibliotecas
    quedan como referencias externas (EXTREF) y las direcciones propias se
    anotan para reubicarlas (REUBICA) cuando se enlacen."""

    def __init__(self, biblioteca: bool = False):
        self.modo_biblioteca = biblioteca
        self.macros: dict[str, Macro] = {}
        self.macros_propias: list = []          # macros definidas con .MACRO aquí
        self.simbolos: dict[str, int] = {}
        self.origen_simbolo: dict[str, Linea] = {}
        self.equs: dict[str, list] = {}
        self.elementos: list[Elemento] = []
        self.contador_macro = 0
        self.fin = BASE
        # bibliotecas enlazadas
        self.bibliotecas: list[Biblioteca] = []  # en orden de carga
        self._rutas_lib: set = set()
        self.constantes_lib: dict = {}           # nombre -> (valor, biblioteca)
        self.globales_lib: dict = {}             # nombre -> (biblioteca, desp)
        self.dir_lib: dict = {}                  # nombre -> dirección final
        # reubicación (solo en modo biblioteca)
        self.reubicaciones: list = []
        self.refs_externas: list = []            # (desplazamiento, símbolo)
        self.no_reubicables: list = []           # (lugar, texto)

    # ------------------------------------------------------------ lectura
    @staticmethod
    def _lineas(texto_pp: str, ruta: str) -> list:
        """Convierte la salida del preprocesador en Lineas con el archivo y
        la línea originales (marcas #linea)."""
        archivo, num, salida = ruta, 1, []
        for t in texto_pp.split("\n"):
            m = MARCA.match(t)
            if m:
                num, archivo = int(m.group(1)), m.group(2)
                continue
            salida.append(Linea(t, archivo, num))
            num += 1
        return salida

    @staticmethod
    def _tokens(ln: Linea) -> list:
        try:
            return tokenizar(ln.texto)
        except ErrorLexico as e:
            raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: error léxico: {e}") from None

    # ------------------------------------------------------ bibliotecas
    def _cargar_biblioteca(self, ruta: str, ln: Linea, cadena: tuple = ()) -> None:
        ruta = os.path.realpath(ruta)
        if ruta in self._rutas_lib:
            return
        lugar = f"{ln.archivo}:{ln.num}"
        if ruta in cadena:
            raise ErrorEnsamblador(f"{lugar}: dependencia circular entre bibliotecas: "
                                   + " -> ".join(os.path.basename(c) for c in cadena + (ruta,)))
        try:
            lib = leer_archivo(ruta)
        except OSError as e:
            raise ErrorEnsamblador(f"{lugar}: no se pudo abrir la biblioteca {ruta}: "
                                   f"{e.strerror}") from None
        except ErrorBiblioteca as e:
            raise ErrorEnsamblador(f"{lugar}: biblioteca dañada: {e}") from None
        if any(b.nombre == lib.nombre for b in self.bibliotecas):
            self._rutas_lib.add(ruta)
            return
        for req in lib.requiere:            # primero sus dependencias
            cand = os.path.join(os.path.dirname(ruta), req + ".lib")
            if not os.path.exists(cand):
                cand = os.path.join(BIBLIOTECAS, req + ".lib")
            if not os.path.exists(cand):
                raise ErrorEnsamblador(f"{lugar}: la biblioteca {lib.nombre} requiere "
                                       f"{req}.lib y no se encontró")
            self._cargar_biblioteca(cand, ln, cadena + (ruta,))
        self._rutas_lib.add(ruta)
        for n, v in lib.constantes.items():
            self._sin_choque_lib(n, lib.nombre, lugar)
            self.constantes_lib[n] = (v, lib.nombre)
        for n, d in lib.globales.items():
            self._sin_choque_lib(n, lib.nombre, lugar)
            self.globales_lib[n] = (lib, d)
        for m in lib.macros:
            cuerpo = [Linea(c, f"{lib.nombre}.lib", k + 1) for k, c in enumerate(m.cuerpo)]
            self.macros[m.nombre.upper()] = Macro(m.nombre.upper(), list(m.params), cuerpo)
        self.bibliotecas.append(lib)

    def _sin_choque_lib(self, nombre: str, lib: str, lugar: str) -> None:
        otra = (self.constantes_lib.get(nombre, (None, None))[1]
                or (self.globales_lib[nombre][0].nombre if nombre in self.globales_lib else None))
        if otra and otra != lib:
            raise ErrorEnsamblador(f"{lugar}: el símbolo {nombre} lo exportan las "
                                   f"bibliotecas {otra} y {lib}")

    def _sin_choque(self, nombre: str, lugar: str, que: str) -> None:
        """Un nombre del programa no puede tapar uno de una biblioteca."""
        if nombre in self.constantes_lib:
            raise ErrorEnsamblador(f"{lugar}: {que} {nombre}: ese nombre ya lo define la "
                                   f"biblioteca {self.constantes_lib[nombre][1]}")
        if nombre in self.globales_lib:
            raise ErrorEnsamblador(f"{lugar}: {que} {nombre}: ese nombre ya lo define la "
                                   f"biblioteca {self.globales_lib[nombre][0].nombre}")

    def _ubicar_bibliotecas(self) -> None:
        """Asigna a cada biblioteca su dirección: van una tras otra después
        del programa, en el orden en que se cargaron (dependencias primero)."""
        base = self.fin
        for lib in self.bibliotecas:
            lib.base = base
            for n, d in lib.globales.items():
                self.dir_lib[n] = base + d
            base += len(lib.codigo)

    def _codigo_bibliotecas(self) -> bytearray:
        """Código de las bibliotecas ya reubicado y con sus referencias externas
        resueltas: el trabajo de un enlazador, hecho aquí mismo."""
        salida = bytearray()
        for lib in self.bibliotecas:
            c = bytearray(lib.codigo)
            for d in lib.reubicaciones:
                sumar_campo(c, d, lib.base - BASE)
            for d, s in lib.refs_externas:
                if s not in self.dir_lib:
                    raise ErrorEnsamblador(f"la biblioteca {lib.nombre} usa {s}, que no lo "
                                           f"exporta ninguna biblioteca enlazada")
                sumar_campo(c, d, self.dir_lib[s])
            salida += c
        return salida

    # --------------------------------------------- expansión (paso 0)
    def _expandir(self, lineas: list, nivel: int = 0) -> list:
        salida = []
        i = 0
        while i < len(lineas):
            ln = lineas[i]
            i += 1
            toks = self._tokens(ln)
            # etiquetas al inicio de la línea:  ID ':'
            while len(toks) >= 2 and toks[0].type == "ID" and toks[1].type == "DOSPUNTOS":
                salida.append(Linea(toks[0].value + ":", ln.archivo, ln.num, nivel,
                                    etiqueta=True))
                toks = toks[2:]
            if not toks:
                continue
            if toks[0].type != "ID":
                raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: se esperaba una instrucción "
                                       f"o directiva y llegó {toks[0].value!r}")
            op = toks[0].value.upper()
            resto = toks[1:]
            txt = texto(ln.texto, toks)

            if op == ".MACRO":
                if not resto or resto[0].type != "ID":
                    raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: .MACRO sin nombre")
                nombre = resto[0].value.upper()
                params = [texto(ln.texto, g) for g in dividir_por_comas(resto[1:])]
                cuerpo = []
                while True:
                    if i >= len(lineas):
                        raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: .MACRO {nombre} sin .ENDM")
                    l2 = lineas[i]
                    i += 1
                    # el cuerpo se guarda crudo: contiene \param y %%etiqueta,
                    # que solo son tokens válidos después de sustituirlos
                    if _quitar_comentario(l2.texto).strip().upper() == ".ENDM":
                        break
                    cuerpo.append(l2)
                self.macros[nombre] = Macro(nombre, params, cuerpo)
                if nombre not in self.macros_propias:
                    self.macros_propias.append(nombre)
                continue

            if op == ".BIBLIOTECA":
                if len(resto) != 1 or resto[0].type != "CADENA":
                    raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: .BIBLIOTECA \"archivo.lib\"")
                # la ruta se toma literal (sin interpretar escapes ni acentos)
                self._cargar_biblioteca(resto[0].lexema[1:-1], ln)
                continue

            if op == ".INCLUDE":
                raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: .INCLUDE lo resuelve el "
                                       f"preprocesador; ensamble el archivo con ensamblar()")

            if op in self.macros:
                mac = self.macros[op]
                args = [texto(ln.texto, g) for g in dividir_por_comas(resto)]
                if len(args) != len(mac.params):
                    raise ErrorEnsamblador(
                        f"{ln.archivo}:{ln.num}: la macro {op} espera {len(mac.params)} "
                        f"argumentos y recibió {len(args)}")
                self.contador_macro += 1
                uid = self.contador_macro
                valores = dict(zip(mac.params, args))
                nuevas = []
                for cl in mac.cuerpo:
                    t = re.sub(r"\\(\w+)",
                               lambda mm: valores.get(mm.group(1), mm.group(0)), cl.texto)
                    t = re.sub(r"%%(\w+)", lambda mm: f"__m{uid}_{mm.group(1)}", t)
                    nuevas.append(Linea(t, ln.archivo, ln.num, nivel + 1))
                salida.extend(self._expandir(nuevas, nivel + 1))
                continue

            if op == "PRINTS":
                if len(resto) != 1 or resto[0].type != "CADENA":
                    raise ErrorEnsamblador(f"{ln.archivo}:{ln.num}: PRINTS \"texto\"")
                for c in resto[0].value:
                    salida.append(Linea(f"PUSH {ord(c)}", ln.archivo, ln.num, nivel + 1))
                    salida.append(Linea("OUT", ln.archivo, ln.num, nivel + 1))
                continue
            if op == "PUTC":
                salida.append(Linea(f"PUSH {texto(ln.texto, resto)}", ln.archivo, ln.num,
                                    nivel + 1))
                salida.append(Linea("OUT", ln.archivo, ln.num, nivel + 1))
                continue

            salida.append(Linea(txt, ln.archivo, ln.num, nivel, toks=tokenizar(txt)))
        return salida

    # ------------------------------------------------------ expresiones
    def _simbolo(self, nombre: str, pila: tuple) -> Valor:
        if nombre in self.simbolos:
            return Valor(self.simbolos[nombre], 1)
        if nombre in self.equs:
            if nombre in pila:
                raise ErrorEnsamblador(f".EQU circular: {nombre}")
            return Evaluador(self, self.equs[nombre], pila + (nombre,)).evaluar()
        if nombre in self.constantes_lib:
            return Valor(self.constantes_lib[nombre][0])
        if nombre in self.globales_lib:
            if self.modo_biblioteca:            # se resuelve al enlazar
                return Valor(0, 0, nombre)
            return Valor(self.dir_lib[nombre])
        if nombre == "__FIN_IMAGEN":
            # Primer byte libre después del programa Y de las bibliotecas
            # enlazadas (que van a continuación del programa). Lo usa el
            # compilador DUOXC como base de la pila de marcos.
            return Valor(self.fin + sum(len(b.codigo) for b in self.bibliotecas))
        raise ErrorEnsamblador(f"símbolo no definido: {nombre}")

    def valor(self, expr, pila=()) -> Valor:
        toks = tokenizar(expr) if isinstance(expr, str) else expr
        return Evaluador(self, toks, pila).evaluar()

    def evaluar(self, expr, pila=()) -> int:
        """Valor numérico de una expresión (texto o lista de tokens)."""
        return self.valor(expr, pila).v

    # ------------------------------------------------- paso 1: direcciones
    def _paso1(self, lineas: list):
        dir_ = BASE
        for ln in lineas:
            lugar = f"{ln.archivo}:{ln.num}"
            if ln.etiqueta:
                nombre = ln.texto[:-1]
                if nombre in self.simbolos or nombre in self.equs:
                    raise ErrorEnsamblador(f"{lugar}: etiqueta repetida {nombre}")
                self._sin_choque(nombre, lugar, "etiqueta")
                self.simbolos[nombre] = dir_
                self.origen_simbolo[nombre] = ln
                continue
            toks = ln.toks if ln.toks is not None else self._tokens(ln)
            op = toks[0].value.upper()
            resto = toks[1:]
            grupos = dividir_por_comas(resto)
            txt_resto = texto(ln.texto, resto)
            if op == ".EQU":
                if len(grupos) != 2 or len(grupos[0]) != 1 or grupos[0][0].type != "ID":
                    raise ErrorEnsamblador(f"{lugar}: .EQU nombre, valor")
                nombre = grupos[0][0].value
                self._sin_choque(nombre, lugar, ".EQU")
                self.equs[nombre] = grupos[1]
                self.origen_simbolo.setdefault(nombre, ln)
                continue
            if op == ".VAR":
                nombres = self._nombres(grupos, lugar, op)
                for nombre in nombres:
                    if nombre in self.simbolos:
                        raise ErrorEnsamblador(f"{lugar}: variable repetida {nombre}")
                    self._sin_choque(nombre, lugar, "variable")
                    self.simbolos[nombre] = dir_
                    self.origen_simbolo[nombre] = ln
                    self.elementos.append(Elemento("word", args=[None], dir=dir_, tam=8,
                                                   origen=ln))
                    dir_ += 8
                continue
            if op == ".WORD":
                self.elementos.append(Elemento("word", args=grupos, dir=dir_,
                                               tam=8 * len(grupos), origen=ln))
                dir_ += 8 * len(grupos)
                continue
            if op == ".DOUBLE":
                vals = []
                for g in grupos:
                    try:
                        real = float(texto(ln.texto, g))
                    except ValueError:
                        raise ErrorEnsamblador(f"{lugar}: real inválido {texto(ln.texto, g)}")
                    vals.append(struct.unpack(">Q", struct.pack(">d", real))[0])
                self.elementos.append(Elemento("word", args=vals, dir=dir_,
                                               tam=8 * len(vals), origen=ln))
                dir_ += 8 * len(vals)
                continue
            if op not in ISA:
                raise ErrorEnsamblador(f"{lugar}: instrucción desconocida '{op}'")
            opcode, tam, tipo = ISA[op]
            if tipo in ("imm", "dir", "addr", "bloque") and not resto:
                raise ErrorEnsamblador(f"{lugar}: {op} necesita un operando")
            if tipo is None and resto:
                raise ErrorEnsamblador(f"{lugar}: {op} no lleva operando")
            if tipo == "bloque" and len(grupos) != 2:
                raise ErrorEnsamblador(f"{lugar}: {op} necesita dos direcciones")
            args = grupos if tipo == "bloque" else ([resto] if resto else [])
            self.elementos.append(Elemento("instr", mnem=op, expr=txt_resto or None,
                                           args=args, dir=dir_, tam=tam, origen=ln))
            dir_ += tam
        self.fin = dir_

    @staticmethod
    def _nombres(grupos, lugar, op):
        nombres = []
        for g in grupos:
            if len(g) != 1 or g[0].type != "ID":
                raise ErrorEnsamblador(f"{lugar}: {op} espera nombres separados por comas")
            nombres.append(g[0].value)
        if not nombres:
            raise ErrorEnsamblador(f"{lugar}: {op} sin nombres")
        return nombres

    # ------------------------------------------------- paso 2: código
    def _campo(self, val: Valor, offset: int, el: Elemento, txt: str) -> None:
        """En modo biblioteca, anota cómo reubicar el campo de 8 bytes."""
        if not self.modo_biblioteca:
            return
        lugar = f"{el.origen.archivo}:{el.origen.num}"
        if val.malo or (val.ext and val.r != 0) or val.r not in (0, 1):
            self.no_reubicables.append((lugar, txt))
        elif val.ext:
            self.refs_externas.append((offset, val.ext))
        elif val.r == 1:
            self.reubicaciones.append(offset)

    def _paso2(self) -> bytearray:
        codigo = bytearray()
        for el in self.elementos:
            try:
                if el.tipo == "word":
                    for k, p in enumerate(el.args):
                        if p is None or isinstance(p, int):        # .VAR / .DOUBLE
                            codigo += (p or 0).to_bytes(8, "big")
                            continue
                        val = self.valor(p)
                        self._campo(val, el.dir - BASE + 8 * k, el, texto(el.origen.texto, p))
                        codigo += (val.v & MASK64).to_bytes(8, "big")
                    continue
                opcode, tam, tipo = ISA[el.mnem]
                b = bytearray([opcode])
                for k, arg in enumerate(el.args):
                    val = self.valor(arg)
                    v = val.v
                    externo = val.ext is not None
                    if tipo == "imm":
                        if not (-(1 << 63) <= v <= MASK64):
                            raise ErrorEnsamblador(f"inmediato fuera de 64 bits: {el.expr}")
                    elif tipo in ("dir", "bloque"):
                        if not externo and not (0 <= v <= 0xFFF8):
                            raise ErrorEnsamblador(f"dirección fuera de la RAM: {el.expr}")
                    elif tipo == "addr":
                        if not externo and not (0 <= v <= 0xFFFF):
                            raise ErrorEnsamblador(f"destino fuera de la RAM: {el.expr}")
                    self._campo(val, el.dir - BASE + 1 + 8 * k, el, texto(el.origen.texto, arg))
                    b += (v & MASK64).to_bytes(8, "big")
                assert len(b) == tam
                codigo += b
            except ErrorEnsamblador as e:
                o = el.origen
                raise ErrorEnsamblador(f"{o.archivo}:{o.num}: {e}") from None
        return codigo

    # ---------------------------------------------------------- API
    def ensamblar(self, ruta: str, rutas=(), preprocesar_archivo: bool = True) -> bytearray:
        """preprocesador -> léxico -> macros y bibliotecas -> paso 1 ->
        ubicación de bibliotecas -> paso 2. Devuelve el código desde 0x1000."""
        if preprocesar_archivo:
            texto = preprocesar(ruta, rutas)
        else:
            with open(ruta, encoding="utf-8") as f:
                texto = f.read()
        lineas = self._expandir(self._lineas(texto, ruta))
        self._paso1(lineas)
        if not self.modo_biblioteca:
            self._ubicar_bibliotecas()
        codigo = self._paso2()
        if not self.modo_biblioteca:
            codigo += self._codigo_bibliotecas()
        if BASE + len(codigo) > LIMITE_SEGURO:
            raise ErrorEnsamblador(
                f"el programa ocupa hasta 0x{BASE + len(codigo):04X} e invade la zona de pila")
        return codigo

    # ------------------------------------------------- listado y símbolos
    @staticmethod
    def _texto_elemento(el: Elemento) -> str:
        if el.tipo == "instr":
            return f"{el.mnem} {el.expr or ''}".strip()
        return _quitar_comentario(el.origen.texto).strip() if el.origen else ""

    def filas(self, codigo: bytes) -> list:
        """Una fila por instrucción o dato, del programa y de las bibliotecas:
        dict(dir, bytes, texto, origen, nivel, biblioteca). La usan el
        listado y el visor."""
        filas = []
        for el in self.elementos:
            o = el.origen
            off = el.dir - BASE
            filas.append(dict(dir=el.dir, bytes=bytes(codigo[off:off + el.tam]),
                              texto=self._texto_elemento(el),
                              origen=f"{os.path.basename(o.archivo)}:{o.num}",
                              nivel=o.nivel, biblioteca=None))
        if not self.modo_biblioteca:
            for lib in self.bibliotecas:
                for d, t, origen, txt in lib.lineas:
                    a = lib.base + d
                    filas.append(dict(dir=a, bytes=bytes(codigo[a - BASE:a - BASE + t]),
                                      texto=txt.strip(), nivel=(len(txt) - len(txt.lstrip())) // 2,
                                      origen=origen, biblioteca=lib.nombre))
        return filas

    def etiquetas(self) -> dict:
        """dirección -> nombre (etiquetas del programa y de las bibliotecas)."""
        etq = {}
        for n, v in self.dir_lib.items():
            etq.setdefault(v, n)
        for n, v in self.simbolos.items():
            if not n.startswith("__m"):
                etq[v] = n
        return etq

    def listado(self, codigo: bytes) -> str:
        etq = self.etiquetas()
        salida, lib_actual = [], None
        for f in self.filas(codigo):
            if f["biblioteca"] != lib_actual:
                lib_actual = f["biblioteca"]
                salida.append(f"{'':4}  {'':36}  ; ---- biblioteca precompilada "
                              f"{lib_actual} (bibliotecas/{lib_actual}.lib) ----")
            if f["dir"] in etq:
                salida.append(f"{'':4}  {'':36}  {etq.pop(f['dir'])}:")
            salida.append(f"{f['dir']:04X}  {f['bytes'].hex(' ').upper():<36.36}  "
                          f"{'  ' * f['nivel']}{f['texto']}")
        return "\n".join(salida)

    def tabla_simbolos(self) -> list:
        """[(nombre, valor, clase, origen)]: etiquetas de código, datos,
        constantes del programa y símbolos de las bibliotecas enlazadas."""
        datos = {el.dir for el in self.elementos if el.tipo == "word"}
        tabla = []
        for n, v in self.simbolos.items():
            if n.startswith("__m"):
                continue
            o = self.origen_simbolo.get(n)
            tabla.append((n, v, "dato" if v in datos else "codigo",
                          f"{os.path.basename(o.archivo)}:{o.num}" if o else ""))
        for n, toks in self.equs.items():
            try:
                v = self.valor(toks).v
            except ErrorEnsamblador:
                continue
            o = self.origen_simbolo.get(n)
            tabla.append((n, v, "constante", f"{os.path.basename(o.archivo)}:{o.num}" if o else ""))
        for lib in self.bibliotecas:
            dato_lib = {d for d, _t, _o, x in lib.lineas
                        if x.strip().upper().startswith((".VAR", ".WORD", ".DOUBLE"))}
            for n, d in lib.globales.items():
                clase = "dato" if d in dato_lib else "codigo"
                tabla.append((n, self.dir_lib.get(n, lib.base + d),
                              f"{clase} ({lib.nombre})", f"{lib.nombre}.lib"))
        return sorted(tabla, key=lambda x: (x[1], x[0]))

    def texto_tabla_simbolos(self) -> str:
        t = self.tabla_simbolos()
        out = [f"; Tabla de símbolos ({len(t)} entradas)",
               f"; {'NOMBRE':<24} {'VALOR':>8}  {'CLASE':<22} ORIGEN"]
        for n, v, c, o in t:
            out.append(f"  {n:<24} 0x{v & 0xFFFF:04X}  {c:<22} {o}" if 0 <= v <= 0xFFFF
                       else f"  {n:<24} {v:>8}  {c:<22} {o}")
        if self.bibliotecas:
            out.append("; Bibliotecas enlazadas:")
            for lib in self.bibliotecas:
                out.append(f";   {lib.nombre:<12} 0x{lib.base:04X}  {len(lib.codigo)} bytes")
        return "\n".join(out) + "\n"

    # -------------------------------------------------------- bibliotecas
    def biblioteca(self, codigo: bytes, nombre: str) -> Biblioteca:
        """Interfaz + código de la biblioteca que se acaba de ensamblar."""
        if self.no_reubicables:
            lugar, txt = self.no_reubicables[0]
            raise ErrorEnsamblador(f"{lugar}: la expresión '{txt}' no es reubicable "
                                   f"(combina direcciones con *, //, %, << ...)")
        lib = Biblioteca(nombre, requiere=[b.nombre for b in self.bibliotecas],
                         codigo=bytearray(codigo),
                         reubicaciones=list(self.reubicaciones),
                         refs_externas=list(self.refs_externas))
        for n, toks in self.equs.items():
            try:
                val = self.valor(toks)
            except ErrorEnsamblador:
                continue
            if val.ext or val.malo:
                continue
            if val.r == 0:
                lib.constantes[n] = val.v
            elif val.r == 1:
                lib.globales[n] = val.v - BASE
        for n, v in self.simbolos.items():
            if not n.startswith("__m"):
                lib.globales[n] = v - BASE
        for n in self.macros_propias:
            m = self.macros[n]
            lib.macros.append(MacroLib(m.nombre, list(m.params), [ln.texto for ln in m.cuerpo]))
        for el in self.elementos:
            o = el.origen
            lib.lineas.append((el.dir - BASE, el.tam, f"{os.path.basename(o.archivo)}:{o.num}",
                               "  " * o.nivel + self._texto_elemento(el)))
        return lib


def ensamblar_archivo(ruta: str, rutas=(), preprocesar_archivo: bool = True):
    """Devuelve (codigo: bytearray, simbolos: dict, ensamblador). `simbolos`
    incluye las etiquetas del programa y las de las bibliotecas enlazadas."""
    ens = Ensamblador()
    codigo = ens.ensamblar(ruta, rutas, preprocesar_archivo)
    simbolos = dict(ens.dir_lib)
    simbolos.update({k: v for k, v in ens.simbolos.items() if not k.startswith("__m")})
    return codigo, simbolos, ens


def compilar_biblioteca(fuente: str, nombre: str, destino: str | None = None,
                        rutas=()) -> Biblioteca:
    """Ensambla la fuente de una biblioteca y escribe bibliotecas/<nombre>.lib
    (o `destino`)."""
    ens = Ensamblador(biblioteca=True)
    codigo = ens.ensamblar(fuente, rutas)
    lib = ens.biblioteca(codigo, nombre)
    destino = destino or os.path.join(BIBLIOTECAS, nombre + ".lib")
    try:
        etiqueta_fuente = os.path.relpath(fuente, RAIZ).replace("\\", "/")
    except ValueError:
        etiqueta_fuente = fuente
    with open(destino, "w", encoding="utf-8") as f:
        f.write(escribir(lib, etiqueta_fuente))
    return lib


def compilar_bibliotecas() -> list:
    """Recompila todas las bibliotecas del lenguaje, en orden de dependencias."""
    hechas = []
    for nombre, fuente in FUENTES_BIBLIOTECAS:
        lib = compilar_biblioteca(fuente, nombre)
        hechas.append(lib)
        print(f"  {nombre + '.lib':<16} {len(lib.codigo):>6} bytes  "
              f"{len(lib.macros):>3} macros  {len(lib.constantes):>3} constantes  "
              f"{len(lib.globales):>3} símbolos  requiere: {', '.join(lib.requiere) or '-'}")
    return hechas


def a_hex(codigo: bytes, por_linea: int = 16) -> str:
    return "\n".join(codigo[i:i + por_linea].hex(" ").upper()
                     for i in range(0, len(codigo), por_linea)) + "\n"


def escribir_salidas(ruta_hex: str, codigo: bytes, ens: Ensamblador) -> None:
    """Escribe programa.hex, programa.lst y programa.sym."""
    raiz = os.path.splitext(ruta_hex)[0]
    with open(ruta_hex, "w") as f:
        f.write(a_hex(codigo))
    with open(raiz + ".lst", "w", encoding="utf-8") as f:
        f.write(ens.listado(codigo) + "\n")
    with open(raiz + ".sym", "w", encoding="utf-8") as f:
        f.write(ens.texto_tabla_simbolos())


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--bibliotecas" in args:
        print("Compilando las bibliotecas del lenguaje en bibliotecas/:")
        try:
            compilar_bibliotecas()
        except ErrorEnsamblador as e:
            print(f"Error de ensamblado: {e}")
            sys.exit(2)
        return
    rutas, salida, manifest, resto = [], None, None, []
    sin_preprocesar = False
    i = 0
    while i < len(args):
        if args[i] == "-I" and i + 1 < len(args):
            rutas.append(args[i + 1])
            i += 2
        elif args[i] == "-o" and i + 1 < len(args):
            salida = args[i + 1]
            i += 2
        elif args[i] == "--manifest" and i + 1 < len(args):
            manifest = args[i + 1]
            i += 2
        elif args[i] == "--sin-preprocesar":
            sin_preprocesar = True
            i += 1
        else:
            resto.append(args[i])
            i += 1
    if len(resto) != 1:
        print(__doc__)
        sys.exit(1)
    ruta = resto[0]
    salida = salida or os.path.splitext(ruta)[0] + ".hex"
    try:
        codigo, _simbolos, ens = ensamblar_archivo(
            ruta, rutas, preprocesar_archivo=not sin_preprocesar)
    except ErrorEnsamblador as e:
        print(f"Error de ensamblado: {e}")
        sys.exit(2)
    escribir_salidas(salida, codigo, ens)
    if manifest:
        datos = {
            "filas": [
                {
                    "dir": fila["dir"],
                    "bytes": fila["bytes"].hex(),
                    "texto": fila["texto"],
                    "origen": fila["origen"],
                    "nivel": fila["nivel"],
                    "biblioteca": fila["biblioteca"],
                }
                for fila in ens.filas(codigo)
            ],
            "etiquetas": {str(k): v for k, v in ens.etiquetas().items()},
            "tabla": [list(fila) for fila in ens.tabla_simbolos()],
        }
        with open(manifest, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)
    libs = ", ".join(f"{b.nombre} (0x{b.base:04X})" for b in ens.bibliotecas)
    print(f"{ruta}: {len(codigo)} bytes (0x{BASE:04X}-0x{BASE + len(codigo) - 1:04X}) -> {salida}"
          + (f"\n  bibliotecas enlazadas: {libs}" if libs else ""))


if __name__ == "__main__":
    main()
