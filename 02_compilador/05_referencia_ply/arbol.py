"""
arbol.py - Nodos del Árbol de Sintaxis Abstracta (AST) del lenguaje DUOXC.

Las acciones semánticas del analizador sintáctico (sintactico.py) construyen
estos nodos. Después:
  * el analizador semántico (semantico.py) los decora con su tipo (`.tipo`),
    el símbolo al que se refieren (`.simbolo`) y datos de marco de activación;
  * el generador (generador.py) los recorre para emitir código DUOX.

Cada nodo guarda la línea del código fuente donde empieza (`linea`) para los
mensajes de error.
"""


class Nodo:
    campos = ()

    def __init__(self, *args, linea=0):
        for nombre, valor in zip(self.campos, args):
            setattr(self, nombre, valor)
        self.linea = linea
        self.tipo = None          # lo llena el analizador semántico

    def hijos(self):
        for nombre in self.campos:
            yield nombre, getattr(self, nombre)

    def __repr__(self):
        return f"{type(self).__name__}({', '.join(f'{n}={v!r}' for n, v in self.hijos())})"


# --------------------------------------------------------------- tipos
class TipoSint(Nodo):
    """Tipo tal como se escribió: base ('int', 'float', ..., o nombre de struct),
    número de '*' y dimensiones (lista de expresiones; [] = escalar)."""
    campos = ("base", "punteros", "dims")

    def texto(self):
        t = self.base + "*" * self.punteros
        if len(self.dims) == 1:
            t = f"array {t}[]"
        elif len(self.dims) == 2:
            t = f"matrix {t}[][]"
        return t


# ----------------------------------------------------- declaraciones globales
class Programa(Nodo):
    campos = ("decls",)


class DefStruct(Nodo):
    campos = ("nombre", "campos_struct")      # campos_struct: [(TipoSint, nombre, linea)]


class DefConst(Nodo):
    campos = ("modulo", "nombre", "expr")


class Param(Nodo):
    campos = ("tipo_s", "nombre")


class Funcion(Nodo):
    campos = ("clase", "nombre", "params", "tipo_ret", "cuerpo", "interrupcion")


# ------------------------------------------------------------- sentencias
class DeclVar(Nodo):
    campos = ("tipo_s", "nombre", "init")     # init: expr, lista (InitLista) o None


class InitLista(Nodo):
    campos = ("elementos",)


class Asignacion(Nodo):
    campos = ("destino", "op", "expr")        # op: '=', '+=', '-=', ...


class ExprSentencia(Nodo):
    campos = ("expr",)


class Si(Nodo):
    campos = ("ramas", "sino")                # ramas: [(cond, [sentencias])]


class Mientras(Nodo):
    campos = ("cond", "cuerpo")


class Para(Nodo):
    campos = ("var", "iterable", "cuerpo")


class Romper(Nodo):
    campos = ()


class Continuar(Nodo):
    campos = ()


class Retornar(Nodo):
    campos = ("expr",)


class Imprimir(Nodo):
    campos = ("args", "salto")


class Detener(Nodo):
    campos = ()


class Liberar(Nodo):
    campos = ("expr",)


class Bloque(Nodo):
    campos = ("sentencias",)


class BloqueAsm(Nodo):
    campos = ("instrucciones",)               # [InstrAsm]


class InstrAsm(Nodo):
    campos = ("mnemonico", "operando")        # operando: None, int, str o (mod, nombre)


# ------------------------------------------------------------ expresiones
class Literal(Nodo):
    campos = ("valor", "clase")               # clase: int float char bool string null


class Ident(Nodo):
    campos = ("nombre",)


class Ambito(Nodo):
    campos = ("modulo", "nombre")             # DUOX::PROGRAMA_BASE


class Binaria(Nodo):
    campos = ("op", "izq", "der")


class Unaria(Nodo):
    campos = ("op", "expr")                   # '-', '~', '!', 'not'


class Llamada(Nodo):
    campos = ("nombre", "args")


class Indice(Nodo):
    campos = ("base", "indice")


class Campo(Nodo):
    campos = ("base", "nombre", "flecha")     # flecha=True para '->'


class Direccion(Nodo):
    campos = ("expr",)                        # &x


class Deref(Nodo):
    campos = ("expr",)                        # *p


class Nuevo(Nodo):
    campos = ("tipo_s",)                      # new T


class TamanoDe(Nodo):
    campos = ("tipo_s",)                      # sizeof(T)


class Conversion(Nodo):
    campos = ("destino", "expr")              # int(x), float(x), char(x)


class Entrada(Nodo):
    campos = ()                               # input()


# ----------------------------------------------------------- impresión
def volcar(nodo, sangria=0, salida=None):
    """Representación indentada del AST (opción --ast del compilador)."""
    if salida is None:
        salida = []
    pre = "  " * sangria
    if isinstance(nodo, list):
        for x in nodo:
            volcar(x, sangria, salida)
        return salida
    if isinstance(nodo, tuple):
        salida.append(pre + "(")
        for x in nodo:
            volcar(x, sangria + 1, salida)
        salida.append(pre + ")")
        return salida
    if not isinstance(nodo, Nodo):
        salida.append(pre + repr(nodo))
        return salida
    if isinstance(nodo, TipoSint):
        salida.append(pre + f"Tipo {nodo.texto()}")
        return salida
    simples = []
    compuestos = []
    for n, v in nodo.hijos():
        if isinstance(v, (Nodo, list, tuple)) and v != []:
            compuestos.append((n, v))
        else:
            simples.append(f"{n}={v!r}")
    extra = f" : {nodo.tipo}" if nodo.tipo is not None and not isinstance(nodo, Programa) else ""
    salida.append(pre + f"{type(nodo).__name__}({', '.join(simples)}){extra}  [l.{nodo.linea}]")
    for n, v in compuestos:
        salida.append(pre + f"  .{n}:")
        volcar(v, sangria + 2, salida)
    return salida
