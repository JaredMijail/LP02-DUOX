"""
semantico.py - Análisis semántico de DUOXC.

Recorre el AST que construyó el analizador sintáctico y:
  * construye la TABLA DE SÍMBOLOS por ámbitos (global, función, bloque):
    structs (TDA), constantes Modulo::NOMBRE, variables globales, funciones,
    parámetros y variables locales;
  * verifica los TIPOS de cada expresión y sentencia (int, float, char, bool,
    string, punteros, structs, array y matrix) e inserta las conversiones
    implícitas int -> float;
  * evalúa en tiempo de compilación las expresiones constantes (tamaños de
    arreglos, constantes ::, índices constantes);
  * asigna a cada variable local su posición en el MARCO DE ACTIVACIÓN de su
    función (lo usa el generador de código);
  * detecta errores semánticos (variable no declarada, tipos incompatibles,
    break fuera de un ciclo, aridad de llamadas, campos inexistentes, ...).

El resultado es el mismo AST, decorado: cada expresión tiene .tipo y, si es
constante, .const; cada identificador tiene .simbolo; cada función, .info.
"""
import struct

import arbol as A
from lexico import MNEMONICOS

MASK64 = (1 << 64) - 1


# =================================================================== tipos
class Tipo:
    tam = 1                     # tamaño en palabras de 64 bits

    def es(self, *nombres):
        return isinstance(self, TBasico) and self.nombre in nombres


class TBasico(Tipo):
    def __init__(self, nombre):
        self.nombre = nombre
        self.tam = 0 if nombre == "void" else 1

    def __eq__(self, o):
        return isinstance(o, TBasico) and o.nombre == self.nombre

    def __hash__(self):
        return hash(self.nombre)

    def __str__(self):
        return self.nombre


class TPuntero(Tipo):
    def __init__(self, base):
        self.base = base

    def __eq__(self, o):
        return isinstance(o, TPuntero) and o.base == self.base

    def __hash__(self):
        return hash(("ptr", self.base))

    def __str__(self):
        return f"{self.base}*"


class TArreglo(Tipo):
    def __init__(self, elem, n):
        self.elem = elem
        self.n = n
        self.tam = elem.tam * n

    def __eq__(self, o):
        return isinstance(o, TArreglo) and o.elem == self.elem and o.n == self.n

    def __hash__(self):
        return hash(("arr", self.elem, self.n))

    def __str__(self):
        if isinstance(self.elem, TArreglo):
            return f"matrix {self.elem.elem}[{self.n}][{self.elem.n}]"
        return f"array {self.elem}[{self.n}]"


class TStruct(Tipo):
    def __init__(self, nombre):
        self.nombre = nombre
        self.campos = {}        # nombre -> (tipo, desplazamiento en palabras)
        self.tam = 0
        self.completo = False

    def __eq__(self, o):
        return self is o

    def __hash__(self):
        return id(self)

    def __str__(self):
        return self.nombre


INT, FLOAT, CHAR, BOOL = TBasico("int"), TBasico("float"), TBasico("char"), TBasico("bool")
STRING, VOID, NULL = TBasico("string"), TBasico("void"), TBasico("null")
ERROR = TBasico("error")     # tipo de una expresión que ya produjo un error (evita cascadas)
BASICOS = {"int": INT, "float": FLOAT, "char": CHAR, "bool": BOOL, "string": STRING}


def es_numerico(t):
    return t.es("int", "char", "float", "error")


def es_entero(t):
    return t.es("int", "char", "error")


def es_condicion(t):
    return t.es("bool", "int", "char", "error") or isinstance(t, TPuntero)


def float_a_bits(x: float) -> int:
    return struct.unpack(">Q", struct.pack(">d", float(x)))[0]


def a_firmado(v: int) -> int:
    v &= MASK64
    return v - (1 << 64) if v >> 63 else v


# ================================================================ símbolos
class Simbolo:
    def __init__(self, nombre, clase, tipo, linea, **extra):
        self.nombre = nombre
        self.clase = clase      # global | local | param | const | func
        self.tipo = tipo
        self.linea = linea
        self.etiqueta = None    # globales y funciones
        self.slot = None        # locales y parámetros: palabra dentro del marco
        self.por_ref = False    # parámetro array/matrix (se pasa su dirección)
        self.valor = None       # constantes
        self.usado = False
        for k, v in extra.items():
            setattr(self, k, v)

    def __repr__(self):
        return f"<{self.clase} {self.nombre}: {self.tipo}>"


class InfoFuncion:
    """Datos del marco de activación de una función.

    Marco (en palabras, relativo a FP):
        [0]           FP del llamador (enlace dinámico)
        [1 .. p]      parámetros (structs ocupan varias palabras)
        [p+1 .. l]    variables locales y variables ocultas de los ciclos
        [l+1 .. ]     temporales de expresiones (los asigna el generador)
    """

    def __init__(self, simbolo):
        self.simbolo = simbolo
        self.proximo_slot = 1
        self.params = []        # [Simbolo]
        self.locales = []       # [Simbolo]

    def reservar(self, palabras):
        s = self.proximo_slot
        self.proximo_slot += palabras
        return s


BUILTINS = {
    # nombre: (aridad, descripción)
    "sqrt": 1, "sin": 1, "cos": 1, "tan": 1, "exp": 1, "ln": 1, "log": 1,
    "floor": 1, "abs": 1, "pow": 2, "len": 1,
}
SIMBOLOS_FPU = {"FA", "FB", "FR", "FPREC", "PU_X", "PU_W"}
SIMBOLOS_MATE = {"MT_A", "MT_B", "MT_R"}
MATE = {"sqrt", "sin", "cos", "tan", "exp", "ln", "log", "pow"}


class ErrorSemantico(Exception):
    pass


class AnalizadorSemantico:
    def __init__(self, errores, avisos):
        self.errores = errores
        self.avisos = avisos
        self.structs = {}
        self.constantes = {}
        self.funciones = {}
        self.globales = []
        self.ambitos = [{}]     # pila de diccionarios nombre -> Simbolo
        self.funcion = None     # InfoFuncion en curso
        self.nodo_funcion = None
        self.ciclos = 0
        self.usa_fpu = False
        self.usa_mate = False
        self.usa_heap = False
        self.cadenas = {}       # texto -> etiqueta
        self.inits_globales = []

    # ------------------------------------------------------------ utilidades
    def error(self, nodo, msg):
        linea = nodo.linea if isinstance(nodo, A.Nodo) else nodo
        self.errores.append(f"línea {linea}: error semántico: {msg}")

    def aviso(self, nodo, msg):
        linea = nodo.linea if isinstance(nodo, A.Nodo) else nodo
        self.avisos.append(f"línea {linea}: aviso: {msg}")

    def buscar(self, nombre):
        for amb in reversed(self.ambitos):
            if nombre in amb:
                return amb[nombre]
        return None

    def declarar(self, simbolo, nodo):
        amb = self.ambitos[-1]
        if simbolo.nombre in amb:
            previo = amb[simbolo.nombre]
            self.error(nodo, f"'{simbolo.nombre}' ya fue declarado en este ámbito "
                             f"(línea {previo.linea})")
            return False
        amb[simbolo.nombre] = simbolo
        return True

    def marcar_flotante(self, t):
        if t is FLOAT or (isinstance(t, TBasico) and t.nombre == "float"):
            self.usa_fpu = True
        elif isinstance(t, TArreglo):
            self.marcar_flotante(t.elem)
        elif isinstance(t, TStruct):
            for ct, _ in t.campos.values():
                self.marcar_flotante(ct)

    # ------------------------------------------------- resolución de tipos
    def resolver_tipo(self, ts, permitir_void=False, en_struct=None):
        if ts.base in BASICOS:
            t = BASICOS[ts.base]
        elif ts.base == "void":
            if not permitir_void or ts.punteros or ts.dims:
                self.error(ts, "'void' solo puede usarse como tipo de retorno")
                return INT
            return VOID
        elif ts.base in self.structs:
            t = self.structs[ts.base]
            if not t.completo and ts.punteros == 0:
                if en_struct is t:
                    self.error(ts, f"el struct '{t.nombre}' no puede contenerse a sí mismo "
                                   f"(use un puntero {t.nombre}*)")
                else:
                    self.error(ts, f"el struct '{t.nombre}' se usa antes de estar definido")
                return INT
        else:
            self.error(ts, f"tipo desconocido '{ts.base}'")
            return INT
        for _ in range(ts.punteros):
            t = TPuntero(t)
        dims = []
        for d in ts.dims:
            self.expr(d)
            v = getattr(d, "const", None)
            if not isinstance(v, int) or isinstance(v, bool) or not es_entero(d.tipo):
                self.error(d, "el tamaño de un arreglo debe ser una constante entera")
                v = 1
            elif v <= 0:
                self.error(d, f"el tamaño de un arreglo debe ser positivo (es {v})")
                v = 1
            dims.append(v)
        for n in reversed(dims):
            t = TArreglo(t, n)
        self.marcar_flotante(t)
        return t

    # ================================================================ programa
    def analizar(self, prog):
        decls = prog.decls
        # 1) nombres de los structs (permite punteros a structs aún no completos)
        for d in decls:
            if isinstance(d, A.DefStruct):
                if d.nombre in self.structs or d.nombre in BASICOS:
                    self.error(d, f"el tipo '{d.nombre}' ya está definido")
                else:
                    self.structs[d.nombre] = TStruct(d.nombre)
        # 2) campos de los structs, en orden
        for d in decls:
            if isinstance(d, A.DefStruct) and self.structs.get(d.nombre) is not None:
                self.def_struct(d)
        # 3) constantes, globales y firmas de funciones
        for d in decls:
            if isinstance(d, A.DefConst):
                self.def_const(d)
            elif isinstance(d, A.Funcion):
                self.firma(d)
        for d in decls:
            if isinstance(d, A.DeclVar):
                self.decl_global(d)
        # 4) cuerpos
        for d in decls:
            if isinstance(d, A.Funcion) and getattr(d, "info", None):
                self.cuerpo_funcion(d)
        # 5) main
        m = self.funciones.get("main")
        if m is None:
            self.errores.append("error semántico: falta el procedimiento principal "
                                "'proc main() { ... }'")
        elif m.nodo.clase != "proc" or m.nodo.params or m.nodo.interrupcion:
            self.error(m.nodo, "'main' debe ser un procedimiento sin parámetros: proc main()")
        for s in self.globales:
            if not s.usado:
                self.aviso(s.linea, f"la variable global '{s.nombre}' no se usa")
        return prog

    def def_struct(self, d):
        t = self.structs[d.nombre]
        off = 0
        for ts, nombre, linea in d.campos_struct:
            ct = self.resolver_tipo(ts, en_struct=t)
            if nombre in t.campos:
                self.error(linea, f"el campo '{nombre}' está repetido en struct {d.nombre}")
                continue
            t.campos[nombre] = (ct, off)
            off += ct.tam
        t.tam = max(off, 1)
        t.completo = True
        d.tipo = t

    def def_const(self, d):
        nombre = f"{d.modulo}::{d.nombre}"
        self.expr(d.expr)
        v = getattr(d.expr, "const", None)
        if v is None:
            self.error(d, f"el valor de la constante {nombre} debe poder calcularse al "
                          "compilar")
            v = 0
        if nombre in self.constantes:
            self.error(d, f"la constante {nombre} ya fue definida")
        s = Simbolo(nombre, "const", d.expr.tipo if v is not None else INT, d.linea, valor=v)
        self.constantes[nombre] = s

    def firma(self, f):
        if f.nombre in self.funciones:
            self.error(f, f"la función '{f.nombre}' ya fue definida "
                          f"(línea {self.funciones[f.nombre].linea})")
            return
        if f.nombre in BUILTINS:
            self.aviso(f, f"la función '{f.nombre}' oculta a la función predefinida del "
                          "mismo nombre")
        tret = self.resolver_tipo(f.tipo_ret, permitir_void=True)
        if isinstance(tret, (TStruct, TArreglo)):
            self.error(f, f"una función no puede devolver un {tret}; devuelva un puntero")
            tret = INT
        f.llama = set()          # funciones que llama (grafo de llamadas)
        s = Simbolo(f.nombre, "func", tret, f.linea, nodo=f, params=[])
        s.etiqueta = f"dx_f_{f.nombre}"
        info = InfoFuncion(s)
        nombres = set()
        for p in f.params:
            tp = self.resolver_tipo(p.tipo_s)
            if p.nombre in nombres:
                self.error(p, f"parámetro '{p.nombre}' repetido")
            nombres.add(p.nombre)
            sp = Simbolo(p.nombre, "param", tp, p.linea)
            if isinstance(tp, TArreglo):
                sp.por_ref = True
                sp.slot = info.reservar(1)
            else:
                sp.slot = info.reservar(tp.tam)
            info.params.append(sp)
            s.params.append(tp)
        f.info = info
        f.simbolo = s
        self.funciones[f.nombre] = s

    def decl_global(self, d):
        t = self.resolver_tipo(d.tipo_s)
        s = Simbolo(d.nombre, "global", t, d.linea)
        s.etiqueta = f"dx_g_{d.nombre}"
        if self.declarar(s, d):
            self.globales.append(s)
        d.simbolo = s
        d.tipo = t
        # el inicializador se ejecuta al arrancar, antes de main
        self.funcion = None
        self.inicializador(d, t)
        self.inits_globales.append(d)

    # ============================================================= funciones
    def cuerpo_funcion(self, f):
        info = f.info
        self.funcion = info
        self.nodo_funcion = f
        self.ambitos.append({})
        for sp in info.params:
            self.declarar(sp, f)
            sp.usado = True
        self.ambitos.append({})
        self.sentencias(f.cuerpo)
        self.ambitos.pop()
        self.ambitos.pop()
        if f.clase == "func" and not self.siempre_retorna(f.cuerpo):
            self.aviso(f, f"la función '{f.nombre}' puede terminar sin 'return' "
                          "(en ese caso devuelve 0)")
        self.funcion = None
        self.nodo_funcion = None

    def siempre_retorna(self, sents):
        if not sents:
            return False
        u = sents[-1]
        if isinstance(u, (A.Retornar, A.Detener)):
            return True
        if isinstance(u, A.Bloque):
            return self.siempre_retorna(u.sentencias)
        if isinstance(u, A.Si):
            return (u.sino is not None and self.siempre_retorna(u.sino)
                    and all(self.siempre_retorna(c) for _, c in u.ramas))
        return False

    def nueva_local(self, nombre, t, nodo):
        s = Simbolo(nombre, "local", t, nodo.linea)
        s.slot = self.funcion.reservar(t.tam)
        self.funcion.locales.append(s)
        return s

    # =========================================================== sentencias
    def sentencias(self, lista):
        for s in lista:
            self.sentencia(s)

    def bloque_anidado(self, lista):
        self.ambitos.append({})
        self.sentencias(lista)
        self.ambitos.pop()

    def sentencia(self, s):
        metodo = getattr(self, "s_" + type(s).__name__, None)
        if metodo is None:
            self.error(s, f"sentencia no soportada: {type(s).__name__}")
            return
        metodo(s)

    def s_DeclVar(self, d):
        t = self.resolver_tipo(d.tipo_s)
        s = self.nueva_local(d.nombre, t, d)
        d.simbolo = s
        d.tipo = t
        self.inicializador(d, t)
        self.declarar(s, d)      # se declara después: 'int x = x;' usa la x de afuera

    def inicializador(self, d, t):
        if d.init is None:
            return
        if isinstance(d.init, A.InitLista):
            if not isinstance(t, TArreglo):
                self.error(d, "una lista {...} solo inicializa arreglos")
                return
            planos = []
            elem = t
            while isinstance(elem, TArreglo):
                elem = elem.elem
            if isinstance(elem, TStruct):
                self.error(d, "no se puede inicializar con {...} un arreglo de structs")
                return
            if len(d.init.elementos) > t.tam:
                self.error(d, f"la lista tiene {len(d.init.elementos)} valores y el arreglo "
                              f"solo {t.tam} posiciones")
            for i, e in enumerate(d.init.elementos):
                self.expr(e)
                d.init.elementos[i] = self.convertir(e, elem, "inicializar el arreglo")
                planos.append(d.init.elementos[i])
            d.init.elem_tipo = elem
            return
        if isinstance(d.init, A.Entrada):
            self.entrada(d.init, t)
            return
        self.expr(d.init)
        if isinstance(t, TArreglo):
            self.error(d, "un arreglo se inicializa con una lista {a, b, ...}")
            return
        d.init = self.convertir(d.init, t, f"inicializar '{d.nombre}'")

    def entrada(self, e, t):
        if t.es("int", "char", "float"):
            e.tipo = t
            if t is FLOAT:
                self.usa_fpu = True
        else:
            self.error(e, f"input() lee int, char o float, no {t}")
            e.tipo = INT

    def s_Asignacion(self, a):
        self.expr(a.destino)
        td = a.destino.tipo
        if td is ERROR:
            if not isinstance(a.expr, A.Entrada):
                self.expr(a.expr)
            return
        if not self.es_lvalue(a.destino):
            self.error(a, "el lado izquierdo de la asignación no es una variable, un elemento "
                          "de arreglo ni un campo")
            return
        if isinstance(a.destino, A.Ident) and a.destino.simbolo and a.destino.simbolo.clase == "param" \
                and a.destino.simbolo.por_ref:
            self.error(a, "no se puede reasignar un parámetro array/matrix completo")
            return
        if isinstance(td, TArreglo):
            self.error(a, "no se puede asignar un arreglo completo; asigne sus elementos")
            return
        if isinstance(a.expr, A.Entrada) and a.op == "=":
            self.entrada(a.expr, td)
            return
        self.expr(a.expr)
        if a.op == "=":
            a.expr = self.convertir(a.expr, td, "asignar")
            return
        # x op= e   se analiza como   x = x op e
        op = a.op[0]
        if isinstance(td, (TStruct, TPuntero)) or td.es("string", "bool"):
            self.error(a, f"el operador {a.op} no se aplica a {td}")
            return
        tr = self.tipo_aritmetico(op, td, a.expr.tipo, a)
        if tr is None:
            return
        if tr is FLOAT and td is not FLOAT:
            self.error(a, f"'{a.op}' produciría un float y el destino es {td}; use int(...)")
            return
        a.tipo_op = tr
        if tr is FLOAT:
            a.expr = self.convertir(a.expr, FLOAT, "operar")

    def es_lvalue(self, e):
        if isinstance(e, A.Ident):
            return e.simbolo is not None and e.simbolo.clase in ("global", "local", "param")
        return isinstance(e, (A.Indice, A.Campo, A.Deref))

    def s_ExprSentencia(self, s):
        if not isinstance(s.expr, A.Llamada):
            self.error(s, "esta expresión no tiene efecto (solo las llamadas pueden usarse "
                          "como sentencia)")
            return
        self.expr(s.expr, sentencia=True)

    def condicion(self, e):
        self.expr(e)
        if e.tipo is not None and not es_condicion(e.tipo):
            self.error(e, f"la condición debe ser bool, int o puntero, no {e.tipo}")

    def s_Si(self, s):
        for cond, cuerpo in s.ramas:
            self.condicion(cond)
            self.bloque_anidado(cuerpo)
        if s.sino is not None:
            self.bloque_anidado(s.sino)

    def s_Mientras(self, s):
        self.condicion(s.cond)
        self.ciclos += 1
        self.bloque_anidado(s.cuerpo)
        self.ciclos -= 1

    def s_Para(self, s):
        if self.funcion is None:
            self.error(s, "for solo puede usarse dentro de una función")
            return
        it = s.iterable
        self.ambitos.append({})
        if isinstance(it, A.Llamada) and it.nombre == "range" and "range" not in self.funciones:
            if not 1 <= len(it.args) <= 3:
                self.error(it, "range lleva de 1 a 3 argumentos: range(fin), range(ini, fin) o "
                               "range(ini, fin, paso)")
                it.args = [A.Literal(0, "int", linea=it.linea)]
            for i, a in enumerate(it.args):
                self.expr(a)
                if a.tipo is not None and not es_entero(a.tipo):
                    self.error(a, f"los argumentos de range deben ser enteros, no {a.tipo}")
            args = list(it.args)
            if len(args) == 1:
                args = [A.Literal(0, "int", linea=it.linea)] + args
                self.expr(args[0])
            paso = 1
            if len(args) == 3:
                paso = getattr(args[2], "const", None)
                if not isinstance(paso, int) or paso == 0:
                    self.error(args[2], "el paso de range debe ser una constante entera "
                                        "distinta de 0")
                    paso = 1
            s.modo = "rango"
            s.ini, s.fin, s.paso = args[0], args[1], paso
            telem = INT
        else:
            self.expr(it)
            if not isinstance(it.tipo, TArreglo):
                self.error(it, f"for ... in recorre un array o un range(...), no {it.tipo}")
                self.ambitos.pop()
                return
            s.modo = "arreglo"
            telem = it.tipo.elem
        # variable del ciclo: si ya existe se reutiliza; si no, se declara aquí
        v = self.buscar(s.var)
        if v is not None and v.clase in ("local", "param", "global") and not v.por_ref:
            if v.tipo != telem and not (es_entero(v.tipo) and es_entero(telem)):
                self.error(s, f"la variable del ciclo '{s.var}' es {v.tipo} y los valores "
                              f"recorridos son {telem}")
            v.usado = True
        else:
            v = self.nueva_local(s.var, telem, s)
            self.declarar(v, s)
        s.var_simbolo = v
        s.slot_idx = self.funcion.reservar(1)      # índice o contador oculto
        s.slot_fin = self.funcion.reservar(1)      # límite evaluado una sola vez
        self.ciclos += 1
        self.bloque_anidado(s.cuerpo)
        self.ciclos -= 1
        self.ambitos.pop()

    def s_Romper(self, s):
        if self.ciclos == 0:
            self.error(s, "'break' fuera de un ciclo while/for")

    def s_Continuar(self, s):
        if self.ciclos == 0:
            self.error(s, "'continue' fuera de un ciclo while/for")

    def s_Retornar(self, s):
        f = self.nodo_funcion
        tret = f.simbolo.tipo
        if f.clase == "proc":
            if s.expr is not None:
                self.error(s, f"el procedimiento '{f.nombre}' no devuelve valor; use 'return;'")
            return
        if s.expr is None:
            self.error(s, f"la función '{f.nombre}' debe devolver un {tret}")
            return
        self.expr(s.expr)
        s.expr = self.convertir(s.expr, tret, f"devolver desde '{f.nombre}'")

    def s_Imprimir(self, s):
        for a in s.args:
            self.expr(a)
            t = a.tipo
            if t is None or t is ERROR:
                continue
            if isinstance(t, (TStruct, TArreglo)) or t.es("void"):
                self.error(a, f"print no sabe mostrar un valor de tipo {t}")

    def s_Detener(self, s):
        pass

    def s_Liberar(self, s):
        self.expr(s.expr)
        if s.expr.tipo is not None and not isinstance(s.expr.tipo, TPuntero) \
                and not s.expr.tipo.es("null"):
            self.error(s, f"free recibe un puntero creado con new, no {s.expr.tipo}")
        self.usa_heap = True

    def s_Bloque(self, s):
        self.bloque_anidado(s.sentencias)

    def s_BloqueAsm(self, s):
        from ensamblador import ISA
        for ins in s.instrucciones:
            m = ins.mnemonico
            if m not in MNEMONICOS:
                continue
            tipo = ISA[m][2]
            ops = ins.operando
            if ops is None:
                ops = []
            elif not isinstance(ops, list):
                ops = [ops]
            necesarios = {None: 0, "bloque": 2}.get(tipo, 1)
            if len(ops) != necesarios:
                if necesarios == 0:
                    self.error(ins, f"@asm_{m} no lleva operando")
                else:
                    self.error(ins, f"@asm_{m} necesita {necesarios} operando(s) "
                                    f"({'dirección' if tipo != 'imm' else 'inmediato'})")
                ins.resueltos = [0] * necesarios
                continue
            ins.resueltos = [self.operando_asm(ins, o) for o in ops]

    def operando_asm(self, ins, o):
        if isinstance(o, int):
            return o
        if isinstance(o, tuple):
            nombre = f"{o[0]}::{o[1]}"
            c = self.constantes.get(nombre)
            if c is None:
                self.error(ins, f"constante {nombre} no definida")
                return 0
            v = c.valor
            return float_a_bits(v) if isinstance(v, float) else int(v)
        s = self.buscar(o)
        if s is not None and s.clase == "global":
            s.usado = True
            return s.etiqueta
        if s is not None and s.clase in ("local", "param"):
            self.error(ins, f"en asm solo se pueden nombrar variables globales, funciones o "
                            f"constantes; '{o}' es local")
            return 0
        if o in self.funciones:
            return self.funciones[o].etiqueta
        if o in SIMBOLOS_FPU or o.startswith("V_F") or o in ("V_PRINTU", "V_POW2"):
            self.usa_fpu = True                 # registros y vectores del FPU (fpu.asm)
            return o
        if o in SIMBOLOS_MATE or o.startswith("V_M"):
            self.usa_fpu = self.usa_mate = True  # registros y vectores de mate.inc
            return o
        self.error(ins, f"'{o}' no está definido")
        return 0

    # ========================================================== expresiones
    def expr(self, e, sentencia=False):
        metodo = getattr(self, "e_" + type(e).__name__)
        e.const = None
        metodo(e, sentencia) if isinstance(e, A.Llamada) else metodo(e)
        if e.tipo is None:
            e.tipo = INT
        if e.tipo is FLOAT:
            self.usa_fpu = True
        return e.tipo

    def convertir(self, e, destino, accion):
        """Devuelve e (o una Conversion implícita) compatible con `destino`."""
        t = e.tipo
        if t is None or destino is None or t is ERROR or destino is ERROR:
            return e
        if t == destino:
            return e
        if destino is FLOAT and es_entero(t):
            c = A.Conversion("float", e, linea=e.linea)
            c.tipo = FLOAT
            c.const = float(e.const) if isinstance(e.const, int) else None
            self.usa_fpu = True
            return c
        if es_entero(destino) and es_entero(t):
            return e
        if isinstance(destino, TPuntero) and t.es("null"):
            return e
        if es_entero(destino) and t is FLOAT:
            self.error(e, f"no se puede usar un float para {accion} ({destino}) sin "
                          "conversión explícita; use int(...)")
            return e
        if t.es("void"):
            self.error(e, f"la llamada no devuelve valor y no se puede {accion}")
            return e
        self.error(e, f"tipos incompatibles al {accion}: se esperaba {destino} y se obtuvo {t}")
        return e

    # ----------------------------------------------------------- literales
    def e_Literal(self, e):
        if e.clase == "int":
            e.tipo = INT
            e.const = a_firmado(e.valor)
        elif e.clase == "float":
            e.tipo = FLOAT
            e.const = e.valor
        elif e.clase == "char":
            e.tipo = CHAR
            e.const = e.valor
        elif e.clase == "bool":
            e.tipo = BOOL
            e.const = 1 if e.valor else 0
        elif e.clase == "string":
            e.tipo = STRING
            if e.valor not in self.cadenas:
                self.cadenas[e.valor] = f"dx_str_{len(self.cadenas)}"
            e.etiqueta = self.cadenas[e.valor]
        elif e.clase == "null":
            e.tipo = NULL
            e.const = 0

    def e_Ident(self, e):
        s = self.buscar(e.nombre)
        e.simbolo = s
        if s is None:
            if e.nombre in self.funciones:
                self.error(e, f"'{e.nombre}' es una función; para llamarla use {e.nombre}(...)")
            elif e.nombre in self.structs:
                self.error(e, f"'{e.nombre}' es un tipo, no una variable")
            else:
                self.error(e, f"la variable '{e.nombre}' no ha sido declarada")
            e.tipo = ERROR
            return
        s.usado = True
        e.tipo = s.tipo

    def e_Ambito(self, e):
        nombre = f"{e.modulo}::{e.nombre}"
        c = self.constantes.get(nombre)
        if c is None:
            self.error(e, f"la constante {nombre} no está definida")
            e.tipo = INT
            return
        e.tipo = c.tipo
        e.const = c.valor

    def e_Entrada(self, e):
        e.tipo = INT

    def e_TamanoDe(self, e):
        ts = e.tipo_s
        if ts.base not in BASICOS and ts.base not in self.structs and ts.punteros == 0:
            s = self.buscar(ts.base)
            if s is not None:          # sizeof(variable)
                s.usado = True
                e.tipo = INT
                e.const = s.tipo.tam * 8
                return
        t = self.resolver_tipo(ts)
        e.tipo = INT
        e.const = t.tam * 8

    def e_Nuevo(self, e):
        t = self.resolver_tipo(e.tipo_s)
        e.tipo = TPuntero(t)
        e.palabras = t.tam
        self.usa_heap = True

    def e_Conversion(self, e):
        self.expr(e.expr)
        t = e.expr.tipo
        destino = BASICOS[e.destino]
        if not (es_numerico(t) or t.es("bool")):
            self.error(e, f"no se puede convertir {t} a {destino}")
        e.tipo = destino
        v = e.expr.const
        if v is not None:
            if destino is FLOAT:
                e.const = float(v)
            elif destino is BOOL:
                e.const = 1 if v else 0
            elif isinstance(v, float):
                e.const = int(v) if v == v and abs(v) < 2 ** 63 else 0
            else:
                e.const = v
            if destino is CHAR and isinstance(e.const, int):
                e.const &= 0xFF
        if destino is FLOAT or t is FLOAT:
            self.usa_fpu = True

    # ------------------------------------------------------------ unarias
    def e_Unaria(self, e):
        self.expr(e.expr)
        t = e.expr.tipo
        v = e.expr.const
        if e.op == "-":
            if not es_numerico(t):
                self.error(e, f"el '-' unario no se aplica a {t}")
            e.tipo = FLOAT if t is FLOAT else INT
            if v is not None:
                e.const = -v if isinstance(v, float) else a_firmado(-v)
        elif e.op == "~":
            if not es_entero(t):
                self.error(e, f"'~' se aplica a enteros, no a {t}")
            e.tipo = INT
            if v is not None and isinstance(v, int):
                e.const = a_firmado(~v)
        else:  # '!' y 'not'
            if not es_condicion(t):
                self.error(e, f"'!' se aplica a bool o int, no a {t}")
            e.tipo = BOOL
            if v is not None:
                e.const = 0 if v else 1

    def e_Direccion(self, e):
        self.expr(e.expr)
        if not self.es_lvalue(e.expr):
            self.error(e, "'&' necesita una variable, un campo o un elemento de arreglo")
        elif isinstance(e.expr.tipo, TArreglo):
            self.error(e, "'&' no se aplica a un arreglo completo")
        e.tipo = TPuntero(e.expr.tipo)

    def e_Deref(self, e):
        self.expr(e.expr)
        t = e.expr.tipo
        if not isinstance(t, TPuntero):
            if t is not ERROR:
                self.error(e, f"'*' (desreferencia) necesita un puntero, no {t}")
            e.tipo = ERROR
            return
        e.tipo = t.base

    # ------------------------------------------------------------ binarias
    def tipo_aritmetico(self, op, ta, tb, nodo):
        if op in "+-*/%":
            if not (es_numerico(ta) and es_numerico(tb)):
                self.error(nodo, f"el operador '{op}' no se aplica a {ta} y {tb}")
                return None
            if op == "%" and (ta is FLOAT or tb is FLOAT):
                self.error(nodo, "'%' es solo para enteros")
                return None
            return FLOAT if FLOAT in (ta, tb) else INT
        return None

    def e_Binaria(self, e):
        op = e.op
        self.expr(e.izq)
        self.expr(e.der)
        ta, tb = e.izq.tipo, e.der.tipo
        a, b = e.izq.const, e.der.const
        if ERROR in (ta, tb):
            e.tipo = BOOL if op in ("<", ">", "<=", ">=", "==", "!=", "&&", "||") else ERROR
            return
        if op in ("+", "-", "*", "/", "%"):
            tr = self.tipo_aritmetico(op, ta, tb, e)
            e.tipo = tr or ERROR
            if tr is FLOAT:
                e.izq = self.convertir(e.izq, FLOAT, "operar")
                e.der = self.convertir(e.der, FLOAT, "operar")
            if tr is not None and a is not None and b is not None:
                self.plegar(e, op, float(a) if tr is FLOAT else a, float(b) if tr is FLOAT else b)
        elif op == "**":
            if not (es_numerico(ta) and es_numerico(tb)):
                self.error(e, f"'**' no se aplica a {ta} y {tb}")
                e.tipo = INT
                return
            if ta is FLOAT or tb is FLOAT:
                e.tipo = FLOAT
                e.izq = self.convertir(e.izq, FLOAT, "operar")
                if tb is FLOAT:
                    if b == 0.5:
                        e.modo = "raiz"
                    else:
                        e.modo = "real"
                    self.usa_mate = True
                else:
                    e.modo = "entero"     # x ** n con n entero
            else:
                e.tipo = INT
                e.modo = "ipow"
                if a is not None and b is not None and b >= 0:
                    e.const = a_firmado(pow(a, b, 1 << 64))
        elif op in ("&", "|", "^", "<<", ">>"):
            if not (es_entero(ta) and es_entero(tb)):
                self.error(e, f"'{op}' es un operador de bits: necesita enteros, no {ta} y {tb}")
            e.tipo = INT
            if isinstance(a, int) and isinstance(b, int):
                r = {"&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
                     "<<": lambda: (a << b) if b < 64 else 0,
                     ">>": lambda: a >> b}[op]()
                e.const = a_firmado(r)
        elif op in ("<", ">", "<=", ">=", "==", "!="):
            e.tipo = BOOL
            if es_numerico(ta) and es_numerico(tb):
                if FLOAT in (ta, tb):
                    e.izq = self.convertir(e.izq, FLOAT, "comparar")
                    e.der = self.convertir(e.der, FLOAT, "comparar")
                    e.flotante = True
            elif op in ("==", "!="):
                ok = (ta == tb and (ta.es("bool") or isinstance(ta, TPuntero))) or \
                     (isinstance(ta, TPuntero) and tb.es("null")) or \
                     (isinstance(tb, TPuntero) and ta.es("null")) or \
                     (ta.es("null") and tb.es("null"))
                if not ok:
                    self.error(e, f"no se pueden comparar {ta} y {tb} con '{op}'")
            else:
                self.error(e, f"'{op}' compara números, no {ta} y {tb}")
            if a is not None and b is not None:
                r = {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b,
                     "==": a == b, "!=": a != b}[op]
                e.const = 1 if r else 0
        elif op in ("&&", "||"):
            if not es_condicion(ta) or not es_condicion(tb):
                self.error(e, f"'{op}' combina condiciones (bool o int), no {ta} y {tb}")
            e.tipo = BOOL
            if a is not None and b is not None:
                e.const = 1 if ((a and b) if op == "&&" else (a or b)) else 0
        else:
            self.error(e, f"operador desconocido {op}")
            e.tipo = INT

    def plegar(self, e, op, a, b):
        try:
            if isinstance(a, float):
                e.const = {"+": a + b, "-": a - b, "*": a * b,
                           "/": (a / b) if b != 0 else None}[op]
                return
            if op in "/%" and b == 0:
                self.error(e, "división entre cero en una expresión constante")
                return
            if op == "/":
                q = abs(a) // abs(b)
                r = q if (a >= 0) == (b >= 0) else -q
            elif op == "%":
                r = abs(a) % abs(b)
                r = r if a >= 0 else -r
            else:
                r = {"+": a + b, "-": a - b, "*": a * b}[op]
            e.const = a_firmado(r)
        except Exception:
            e.const = None

    # --------------------------------------------------- acceso a datos
    def e_Indice(self, e):
        self.expr(e.base)
        self.expr(e.indice)
        tb = e.base.tipo
        if tb is ERROR:
            e.tipo = ERROR
            return
        if not isinstance(tb, TArreglo):
            self.error(e, f"solo se pueden indexar array y matrix, no {tb}")
            e.tipo = ERROR
            return
        if not es_entero(e.indice.tipo):
            self.error(e.indice, f"el índice debe ser entero, no {e.indice.tipo}")
        v = e.indice.const
        if isinstance(v, int) and not 0 <= v < tb.n:
            self.error(e, f"índice {v} fuera de rango: el arreglo tiene {tb.n} posiciones "
                          f"(0..{tb.n - 1})")
        e.tipo = tb.elem

    def e_Campo(self, e):
        self.expr(e.base)
        tb = e.base.tipo
        if tb is ERROR:
            e.tipo = ERROR
            return
        if e.flecha:
            if not (isinstance(tb, TPuntero) and isinstance(tb.base, TStruct)):
                self.error(e, f"'->' se usa con punteros a struct, no con {tb}"
                              + (" (use '.')" if isinstance(tb, TStruct) else ""))
                e.tipo = ERROR
                return
            st = tb.base
        else:
            if not isinstance(tb, TStruct):
                self.error(e, f"'.' se usa con structs, no con {tb}"
                              + (" (use '->')" if isinstance(tb, TPuntero) else ""))
                e.tipo = ERROR
                return
            st = tb
        if e.nombre not in st.campos:
            self.error(e, f"el struct {st.nombre} no tiene un campo '{e.nombre}'")
            e.tipo = ERROR
            return
        e.tipo, e.desplazamiento = st.campos[e.nombre]

    # ------------------------------------------------------------ llamadas
    def e_Llamada(self, e, sentencia=False):
        f = self.funciones.get(e.nombre)
        for a in e.args:
            self.expr(a)
        if f is None:
            if e.nombre in BUILTINS:
                return self.predefinida(e)
            if e.nombre == "range":
                self.error(e, "range(...) solo puede usarse en 'for x in range(...)'")
            else:
                self.error(e, f"la función '{e.nombre}' no está definida")
            e.tipo = ERROR
            return
        e.funcion = f
        nodo = f.nodo
        if self.nodo_funcion is not None:
            self.nodo_funcion.llama.add(f.nombre)
        if nodo.interrupcion:
            self.error(e, f"'{e.nombre}' es un manejador de interrupción y no se llama "
                          "directamente")
        if len(e.args) != len(f.params):
            self.error(e, f"'{e.nombre}' espera {len(f.params)} argumento(s) y recibió "
                          f"{len(e.args)}")
        else:
            for i, (a, tp) in enumerate(zip(e.args, f.params)):
                if isinstance(tp, TArreglo):
                    if a.tipo != tp or not self.es_lvalue(a):
                        self.error(a, f"el argumento {i + 1} de '{e.nombre}' debe ser un "
                                      f"{tp} (se pasa por referencia), no {a.tipo}")
                    continue
                e.args[i] = self.convertir(a, tp, f"pasar el argumento {i + 1} a '{e.nombre}'")
        e.tipo = f.tipo
        if f.tipo is VOID and not sentencia:
            self.error(e, f"'{e.nombre}' es un procedimiento y no devuelve valor")
            e.tipo = ERROR

    def predefinida(self, e):
        n = e.nombre
        e.funcion = None
        if len(e.args) != BUILTINS[n]:
            self.error(e, f"{n} espera {BUILTINS[n]} argumento(s) y recibió {len(e.args)}")
            e.tipo = FLOAT if n != "len" else INT
            return
        if n == "len":
            t = e.args[0].tipo
            if not isinstance(t, TArreglo):
                self.error(e, f"len(...) recibe un array o matrix, no {t}")
                e.tipo = INT
                return
            e.tipo = INT
            e.const = t.n
            return
        if n == "abs":
            t = e.args[0].tipo
            if not es_numerico(t):
                self.error(e, f"abs recibe un número, no {t}")
            e.tipo = FLOAT if t is FLOAT else INT
            return
        for i, a in enumerate(e.args):
            if not es_numerico(a.tipo):
                self.error(a, f"{n} recibe números, no {a.tipo}")
            e.args[i] = self.convertir(a, FLOAT, f"pasar a {n}")
        e.tipo = FLOAT
        self.usa_fpu = True
        if n in MATE:
            self.usa_mate = True
        if n == "floor":
            self.usa_mate = True
