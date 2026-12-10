#!/usr/bin/env python3
"""pp.py - preprocesador DUOS en Python.

Traducción directa del preprocesador FLEX + C (historico/preprocesador_flex/
src: pp.l, macros.c, main.c) para que el SPL funcione sin flex ni compilador
de C (por ejemplo en Windows). Mismas opciones, mismas reglas, mismos
mensajes y misma salida que la versión FLEX:

    uso: pp.py [opciones] archivo
      -o salida        escribe el resultado en 'salida' (por defecto stdout)
      -I dir           agrega 'dir' a la búsqueda de #include <...>
      -D NOMBRE[=val]  define una macro antes de procesar
      -m               emite marcas #linea N "archivo" (las usa el ensamblador)

Directivas: #include "x" / <x> / .INCLUDE, #define (con y sin parámetros,
con continuación '\\'), #undef, #ifdef, #ifndef, #else, #endif y #error.
Si un #include pide x y en la ruta de búsqueda hay una biblioteca
precompilada x.lib, se emite .BIBLIOTECA "x.lib" en lugar del texto.

Como en FLEX, en cada posición se prueban todas las reglas y gana la
coincidencia más larga; si empatan, gana la que aparece primero. Las reglas
con '^' solo valen al inicio de una línea.
"""
from __future__ import annotations

import os
import re
import sys

MAX_PILA, MAX_COND, MAX_RUTAS, MAX_ANIDAR, MAX_ACTIVAS = 256, 128, 16, 32, 64
MAX_BIBLIOTECAS, MAX_PARAMS = 32, 16

# --------------------------------------------------------------- patrones
ESP = r"[ \t]"
NL = r"\r?\n"
NOMBRE = r"[A-Za-z_][A-Za-z0-9_]*"
CADENA = r'"[^"\n]*"'
ANGULO = r"<[^>\n]*>"
COMENT = rf"(?:{ESP}*(?:;|//)[^\n]*)?"
CUERPO = r"(?:[^\\\n]|\\\r?\n|\\[^\n])*"
PARAMS = rf"\({ESP}*(?:{NOMBRE}{ESP}*(?:,{ESP}*{NOMBRE}{ESP}*)*)?\)"
FIN = rf"{COMENT}{ESP}*(?:{NL})?"


def _kw(p):
    return f"(?i:{p})"


REGLAS = [  # (nombre, regex, solo_inicio_de_linea)
    ("include", rf"{ESP}*#{ESP}*{_kw('include')}{ESP}+(?:{CADENA}|{ANGULO}){FIN}", True),
    ("include", rf"{ESP}*\.{ESP}*{_kw('include')}{ESP}+(?:{CADENA}|{ANGULO}){FIN}", True),
    ("define", rf"{ESP}*#{ESP}*{_kw('define')}{ESP}+{NOMBRE}(?:{PARAMS})?(?:[ \t]+{CUERPO})?(?:{NL})?", True),
    ("undef", rf"{ESP}*#{ESP}*{_kw('undef')}{ESP}+{NOMBRE}{FIN}", True),
    ("ifdef", rf"{ESP}*#{ESP}*{_kw('ifdef')}{ESP}+{NOMBRE}{FIN}", True),
    ("ifndef", rf"{ESP}*#{ESP}*{_kw('ifndef')}{ESP}+{NOMBRE}{FIN}", True),
    ("else", rf"{ESP}*#{ESP}*{_kw('else')}{FIN}", True),
    ("endif", rf"{ESP}*#{ESP}*{_kw('endif')}{FIN}", True),
    ("error", rf"{ESP}*#{ESP}*{_kw('error')}{ESP}+[^\n]*(?:{NL})?", True),
    ("otra", rf"{ESP}*#{ESP}*{NOMBRE}[^\n]*(?:{NL})?", True),
    ("punto", rf"{ESP}*\.[A-Za-z_][A-Za-z0-9_]*", True),
    ("llamada", rf"{NOMBRE}{ESP}*\(", False),
    ("ident", NOMBRE, False),
    ("texto", CADENA, False),
    ("texto", r"'(?:[^'\\\n]|\\.)*'", False),
    ("texto", r";[^\n]*", False),
    ("texto", r"//[^\n]*", False),
    ("bloque", r"/\*(?:[^*]|\*+[^*/])*\*+/", False),
    ("nl", NL, False),
    ("texto", r"[ \t\r]+", False),
    ("texto", r".", False),
]
REGLAS = [(n, re.compile(r, re.S if n == "bloque" else 0), bol) for n, r, bol in REGLAS]


class Macro:
    def __init__(self, nombre, params, cuerpo):
        self.nombre, self.params, self.cuerpo = nombre, params, cuerpo  # params None = objeto


class Fuente:
    def __init__(self, texto, es_archivo, nombre, dir_, activa, linea, ncond):
        self.texto, self.pos = texto, 0
        self.es_archivo, self.nombre, self.dir = es_archivo, nombre, dir_
        self.activa, self.linea, self.cond_al_entrar = activa, linea, ncond


def dir_de(ruta):
    i = max(ruta.rfind("/"), ruta.rfind("\\"))
    if i < 0:
        return "."
    return ruta[:i] if i > 0 else ruta[:1]


def unir(d, nombre):
    return f"{d}/{nombre}"


class Preprocesador:
    def __init__(self, salida, marcas=False):
        self.out = salida
        self.marcas = marcas
        self.pila: list[Fuente] = []
        self.activas: list[str] = []
        self.rutas: list[str] = []
        self.cond: list[dict] = []
        self.anidados = 0
        self.fallos = 0
        self.en_columna0 = True
        self.bibliotecas: list[str] = []
        self.macros: dict[str, Macro] = {}

    # ---------------------------------------------------------- salida
    @property
    def activo(self):
        return not self.cond or (self.cond[-1]["padre"] and self.cond[-1]["rama"])

    def salida(self, t):
        if t:
            self.out.write(t)
            self.en_columna0 = t.endswith("\n")

    def emitir(self, t):
        if self.activo:
            self.salida(t)

    def marca(self):
        if not self.marcas or not self.activo:
            return
        archivos = [f for f in self.pila if f.es_archivo]
        if not archivos:
            return
        f = archivos[-1]
        if not self.en_columna0:
            self.salida("\n")
        self.out.write(f'#linea {f.linea} "{f.nombre}"\n')
        self.en_columna0 = True

    def _donde(self):
        if self.pila:
            return f"{self.pila[-1].nombre}:{self.pila[-1].linea}"
        return "pp"

    def errorf(self, msg):
        pref = f"{self._donde()}: error: " if self.pila else "pp: error: "
        sys.stderr.write(pref + msg + "\n")
        self.fallos += 1

    def aviso(self, msg):
        pref = f"{self._donde()}: aviso: " if self.pila else "pp: aviso: "
        sys.stderr.write(pref + msg + "\n")

    def contar(self, s):
        if self.pila:
            self.pila[-1].linea += s.count("\n")

    # ---------------------------------------------------------- pila
    def empujar(self, texto, es_archivo, nombre, dir_, activa, linea):
        if len(self.pila) + 1 >= MAX_PILA:
            self.errorf("demasiados niveles de inclusión o expansión")
            return False
        self.pila.append(Fuente(texto, es_archivo, nombre, dir_, activa, linea, len(self.cond)))
        return True

    def desempujar(self):
        f = self.pila[-1]
        if len(self.cond) != f.cond_al_entrar:
            self.errorf(f"{f.nombre} terminó con {len(self.cond) - f.cond_al_entrar} "
                        "bloque(s) condicional(es) sin cerrar")
            del self.cond[f.cond_al_entrar:]
        if f.es_archivo:
            self.anidados -= 1
        elif self.activas:
            self.activas.pop()
        self.pila.pop()
        if self.pila and (f.es_archivo or self.en_columna0):
            self.marca()

    def expandir(self, texto, macro):
        if len(self.activas) >= MAX_ACTIVAS or len(self.pila) + 1 >= MAX_PILA:
            self.errorf(f"expansión de {macro} demasiado profunda")
            return
        d = self.pila[-1].dir if self.pila else "."
        linea = self.pila[-1].linea if self.pila else 1
        if self.empujar(texto, False, f"expansión de {macro}", d, macro, linea):
            self.activas.append(macro)

    # ------------------------------------------------------- archivos
    @staticmethod
    def _leer(ruta):
        try:
            with open(ruta, encoding="utf-8", errors="surrogateescape", newline="") as fh:
                return fh.read()
        except OSError:
            return None

    def incluir_biblioteca(self, pedido, angular):
        base = re.split(r"[/\\]", pedido)[-1]
        lib = base.split(".")[0] + ".lib"
        encontrada = None
        if not angular and self.pila:
            r = unir(self.pila[-1].dir, lib)
            if os.path.isfile(r):
                encontrada = r
        for d in self.rutas:
            if encontrada:
                break
            r = unir(d, lib)
            if os.path.isfile(r):
                encontrada = r
        if not encontrada:
            return False
        ruta = os.path.realpath(encontrada).replace("\\", "/")
        if ruta in self.bibliotecas:
            return True
        if len(self.bibliotecas) < MAX_BIBLIOTECAS:
            self.bibliotecas.append(ruta)
        if not self.en_columna0:
            self.salida("\n")
        self.out.write(f'.BIBLIOTECA "{ruta}"\n')
        self.en_columna0 = True
        return True

    def incluir(self, pedido, angular):
        if self.anidados >= MAX_ANIDAR:
            self.errorf(f"profundidad de #include excedida ({MAX_ANIDAR})")
            return
        if self.incluir_biblioteca(pedido, angular):
            return
        texto = resuelto = None
        candidatos = []
        if not angular and os.path.isabs(pedido):
            candidatos.append(pedido)
        if not angular and self.pila:
            candidatos.append(unir(self.pila[-1].dir, pedido))
        candidatos += [unir(d, pedido) for d in self.rutas]
        if not angular:
            candidatos.append(pedido)
        for c in candidatos:
            texto = self._leer(c) if os.path.isfile(c) else None
            if texto is not None:
                resuelto = c
                break
        if texto is None:
            self.errorf(f'no se encontró el archivo incluido "{pedido}"')
            return
        if self.empujar(texto, True, resuelto, dir_de(resuelto), None, 1):
            self.anidados += 1

    # ------------------------------------------------------ directivas
    def dir_include(self, linea):
        if not self.activo:
            return
        i, cierra, angular = linea.find('"'), '"', False
        if i < 0:
            i, cierra, angular = linea.find("<"), ">", True
        if i < 0:
            self.errorf("falta el nombre del archivo en #include")
            return
        j = linea.find(cierra, i + 1)
        if j < 0:
            self.errorf(f"falta '{cierra}' en #include")
            return
        self.incluir(linea[i + 1:j], angular)

    @staticmethod
    def _tras_kw(linea, largo):
        p = linea.lstrip(" \t")[1:].lstrip(" \t")  # salta '#' o '.'
        return p[largo:].lstrip(" \t")

    def dir_define(self, linea):
        if not self.activo:
            return
        p = self._tras_kw(linea, 6)
        m = re.match(r"[A-Za-z0-9_]+", p)
        if not m:
            self.errorf("falta el nombre en #define")
            return
        nombre = m.group(0)
        p = p[len(nombre):]
        params = None
        if p.startswith("("):
            params = []
            p = p[1:]
            while True:
                p = p.lstrip(" \t")
                if p.startswith(")"):
                    p = p[1:]
                    break
                if p.startswith(","):
                    p = p[1:]
                    continue
                if not p:
                    self.errorf(f"falta ')' en los parámetros de {nombre}")
                    return
                q = re.match(r"[A-Za-z0-9_]+", p)
                if not q:
                    self.errorf(f"parámetro inválido en {nombre}")
                    return
                if len(params) >= MAX_PARAMS:
                    self.errorf(f"{nombre} tiene demasiados parámetros")
                    return
                if q.group(0) in params:
                    self.errorf(f"parámetro repetido {q.group(0)} en {nombre}")
                    return
                params.append(q.group(0))
                p = p[q.end():]
        p = p.lstrip(" \t")
        cuerpo = re.sub(r"\\\r?\n", "", p).rstrip()
        vieja = self.macros.get(nombre)
        if vieja and not (vieja.params == params and vieja.cuerpo == cuerpo):
            self.aviso(f"{nombre} redefinida con otro cuerpo")
        self.macros[nombre] = Macro(nombre, params, cuerpo)

    def _nombre_tras(self, linea, largo):
        m = re.match(r"[A-Za-z0-9_]+", self._tras_kw(linea, largo))
        return m.group(0) if m else None

    def dir_undef(self, linea):
        if not self.activo:
            return
        nombre = self._nombre_tras(linea, 5)
        if not nombre:
            self.errorf("falta el nombre en #undef")
            return
        self.macros.pop(nombre, None)

    def dir_cond(self, linea, largo, negar):
        nombre = self._nombre_tras(linea, largo)
        if not nombre:
            self.errorf("falta el nombre en #ifdef/#ifndef")
            return
        if len(self.cond) >= MAX_COND:
            self.errorf("demasiados bloques condicionales anidados")
            return
        existe = nombre in self.macros
        self.cond.append(dict(padre=self.activo, rama=(not existe) if negar else existe,
                              visto_else=False, linea=self.pila[-1].linea))

    def dir_else(self):
        if not self.cond:
            self.errorf("#else sin #if")
            return
        if self.cond[-1]["visto_else"]:
            self.errorf("#else repetido")
            return
        self.cond[-1]["visto_else"] = True
        self.cond[-1]["rama"] = not self.cond[-1]["rama"]

    def dir_endif(self):
        if not self.cond:
            self.errorf("#endif sin #if")
            return
        self.cond.pop()

    def dir_error(self, linea):
        if not self.activo:
            return
        self.errorf(self._tras_kw(linea, 5).strip())

    # ------------------------------------------------------- macros
    def identificador(self, nombre):
        if not self.activo:
            return
        m = self.macros.get(nombre)
        if not m or m.params is not None or nombre in self.activas:
            self.salida(nombre)
            return
        self.expandir(m.cuerpo, m.nombre)

    def llamada(self, texto):
        if not self.activo:
            return
        nombre = re.match(NOMBRE, texto).group(0)
        m = self.macros.get(nombre)
        if not m or nombre in self.activas:
            self.salida(texto)
            return
        if m.params is None:
            self.expandir(m.cuerpo + texto[len(nombre):], m.nombre)
            return
        args_texto = self.leer_argumentos()
        if args_texto is None:
            return
        args = self.separar_args(args_texto)
        if args is None:
            self.errorf(f"demasiados argumentos en {nombre}")
            return
        if len(args) != len(m.params):
            self.errorf(f"{nombre} espera {len(m.params)} argumento(s) y recibió {len(args)}")
            return
        self.expandir(self.sustituir(m, args), m.nombre)

    def leer_argumentos(self):
        f = self.pila[-1]
        prof, buf, en_cad, esc = 1, [], False, False
        while f.pos < len(f.texto):
            c = f.texto[f.pos]
            f.pos += 1
            if c == "\n":
                f.linea += 1
            if en_cad:
                buf.append(c)
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    en_cad = False
                continue
            if c == '"':
                en_cad = True
                buf.append(c)
                continue
            if c == "(":
                prof += 1
            elif c == ")":
                prof -= 1
                if prof == 0:
                    return "".join(buf)
            buf.append(c)
        self.errorf("falta ')' en la llamada a la macro")
        return None

    @staticmethod
    def separar_args(texto):
        if not texto.strip(" \t\r\n"):
            return []
        args, prof, en_cad, esc, ini = [], 0, False, False, 0
        for i, c in enumerate(texto + "\0"):
            if en_cad:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    en_cad = False
                continue
            if c == '"':
                en_cad = True
            elif c == "(":
                prof += 1
            elif c == ")" and prof > 0:
                prof -= 1
            elif (c == "," and prof == 0) or c == "\0":
                if len(args) >= MAX_PARAMS:
                    return None
                args.append(texto[ini:i].strip())
                ini = i + 1
        return args

    @staticmethod
    def sustituir(m, args):
        indice = {p: a for p, a in zip(m.params, args)}
        return re.sub(r"[A-Za-z_][A-Za-z0-9_]*", lambda x: indice.get(x.group(0), x.group(0)),
                      m.cuerpo)

    # ------------------------------------------------------- escáner
    def iniciar(self, ruta):
        texto = self._leer(ruta)
        if texto is None:
            sys.stderr.write(f'pp: no se puede abrir "{ruta}"\n')
            self.fallos += 1
            return False
        self.empujar(texto, True, ruta, dir_de(ruta), None, 1)
        self.anidados += 1
        self.marca()
        return True

    def ejecutar(self):
        while self.pila:
            f = self.pila[-1]
            if f.pos >= len(f.texto):
                if len(self.pila) <= 1:
                    if self.cond:
                        self.errorf(f"faltó #endif (el #if de la línea {self.cond[-1]['linea']} "
                                    "quedó abierto)")
                    return
                self.desempujar()
                continue
            inicio_linea = f.pos == 0 or f.texto[f.pos - 1] == "\n"
            mejor, largo = None, 0
            for nombre, rx, bol in REGLAS:
                if bol and not inicio_linea:
                    continue
                m = rx.match(f.texto, f.pos)
                if m and len(m.group(0)) > largo:
                    mejor, largo = nombre, len(m.group(0))
            t = f.texto[f.pos:f.pos + largo]
            f.pos += largo
            self.accion(mejor, t)

    def accion(self, regla, t):
        if regla == "include":
            self.contar(t); self.dir_include(t); self.marca()
        elif regla == "define":
            self.dir_define(t); self.contar(t); self.marca()
        elif regla == "undef":
            self.dir_undef(t); self.contar(t); self.marca()
        elif regla == "ifdef":
            self.dir_cond(t, 5, False); self.contar(t); self.marca()
        elif regla == "ifndef":
            self.dir_cond(t, 6, True); self.contar(t); self.marca()
        elif regla == "else":
            self.dir_else(); self.contar(t); self.marca()
        elif regla == "endif":
            self.dir_endif(); self.contar(t); self.marca()
        elif regla == "error":
            self.dir_error(t); self.contar(t); self.marca()
        elif regla == "otra":
            if self.activo:
                self.errorf("directiva no soportada: " + re.split(r"[\r\n]", t)[0])
            self.contar(t); self.marca()
        elif regla == "llamada":
            self.llamada(t)
        elif regla == "ident":
            self.identificador(t)
        elif regla in ("bloque", "nl"):
            self.emitir(t); self.contar(t)
        else:
            self.emitir(t)


USO = """uso: pp [opciones] archivo
  -o salida        escribe el resultado en 'salida' (por defecto stdout)
  -I dir           agrega 'dir' a la búsqueda de #include <...>
  -D NOMBRE[=val]  define una macro antes de procesar
  -m               emite marcas #linea N "archivo" (las usa el ensamblador)

Si un #include pide x y en la ruta de búsqueda hay una biblioteca
precompilada x.lib, se emite .BIBLIOTECA "x.lib" en lugar del texto.
"""


def main(argv):
    entrada = salida = None
    rutas, defs, marcas = [], [], False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-o" and i + 1 < len(argv):
            salida = argv[i + 1]; i += 1
        elif a == "-I" and i + 1 < len(argv):
            rutas.append(argv[i + 1]); i += 1
        elif a == "-D" and i + 1 < len(argv):
            defs.append(argv[i + 1]); i += 1
        elif a == "-m":
            marcas = True
        elif a in ("-h", "--help"):
            sys.stdout.write(USO)
            return 0
        elif a.startswith("-"):
            sys.stderr.write(f"pp: opción desconocida {a}\n" + USO)
            return 2
        elif entrada:
            sys.stderr.write("pp: solo se procesa un archivo de entrada\n")
            return 2
        else:
            entrada = a
        i += 1
    if not entrada:
        sys.stderr.write(USO)
        return 2
    try:
        out = open(salida, "w", encoding="utf-8", newline="") if salida else sys.stdout
    except OSError:
        sys.stderr.write(f'pp: no se puede crear "{salida}"\n')
        return 2
    pp = Preprocesador(out, marcas)
    pp.rutas = rutas[:MAX_RUTAS]
    for d in defs:
        nombre, _, valor = d.partition("=")
        pp.macros[nombre] = Macro(nombre, None, valor if "=" in d else "1")
    if not pp.iniciar(entrada):
        return 1
    pp.ejecutar()
    if out is not sys.stdout:
        out.close()
    if pp.fallos:
        sys.stderr.write(f"pp: {pp.fallos} error(es)\n")
    return 1 if pp.fallos else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
