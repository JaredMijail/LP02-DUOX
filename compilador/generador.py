"""
generador.py - Generación de código ensamblador DUOX a partir del AST decorado.

Modelo de ejecución (ver README.md, sección "Modelo de ejecución"):

* La máquina DUOS solo tiene dos registros de trabajo (TOS, NOS), así que
  todas las expresiones se evalúan "de memoria a memoria": cada resultado
  intermedio va a un TEMPORAL del marco de la función.

* Las funciones son recursivas: cada llamada crea un MARCO DE ACTIVACIÓN en
  una pila de software (crece hacia arriba desde el final del programa),
  apuntado por dx_FP (marco actual) y dx_SPS (tope). La dirección de retorno
  la guardan las instrucciones nativas CALL/RET en la pila de hardware.

* Acceso indirecto a memoria. El ISA no tiene LOAD/STORE con dirección en un
  registro, pero sí LOAD_OFF/STORE_OFF, que acceden a MEM[BP + desplazamiento]
  con el desplazamiento tomado de TOS. En el núcleo 0, BP vale 0xFFFF y no
  cambia, así que para leer MEM[d] basta con calcular d - 0xFFFF en TOS
  (aritmética modular de 64 bits) y ejecutar LOAD_OFF:
        <d en TOS> ; PUSH 0xFFFF ; SUB ; LOAD_OFF
  Con eso se implementan las variables locales (MEM[FP + k]), los arreglos
  (MEM[base + i*8]), los campos por puntero (p->x) y la memoria dinámica.

* Punto flotante: servicios del FPU IEEE 754 de fpu.asm (INT 16..29) y, para
  sqrt/sin/cos/exp/ln/pow/floor, las subrutinas de mate.inc (INT 2..7).

El archivo generado usa SOLO instrucciones nativas antes de incluir
macros.inc/mate.inc (que redefinen CALL como llamada por vector). Después
de la inclusión van el arranque del FPU y unos envoltorios que usan macros.
"""
import os

import arbol as A
from semantico import (TArreglo, TStruct, TPuntero, FLOAT, CHAR, BOOL, STRING, INT,
                       float_a_bits, MASK64)

BP = 0xFFFF             # BP del núcleo 0 (config.Global.STACK_TOP)
TOPE_HEAP = 0xF000      # el montículo crece hacia abajo desde aquí
MAX_PROF = 400          # profundidad máxima de llamadas (pila de hardware: 4 KB)
BIT63 = 1 << 63

PUERTO_INT, PUERTO_FLOAT, PUERTO_CHAR = 0xD0, 0xD1, 0xD2

MATE_VECTOR = {"sqrt": "V_MSQRT", "exp": "V_MEXP", "ln": "V_MLN", "log": "V_MLN",
               "sin": "V_MSIN", "cos": "V_MCOS"}


# ============================================================ operandos
class Imm:
    """Valor inmediato: entero (se emite con PUSH) o expresión simbólica."""
    def __init__(self, valor):
        self.valor = valor

    def texto(self):
        if isinstance(self.valor, int):
            return str(self.valor & MASK64)
        return self.valor


class LGlobal:
    def __init__(self, etiqueta, off=0):
        self.etiqueta, self.off = etiqueta, off

    def mas(self, b):
        return LGlobal(self.etiqueta, self.off + b)

    def texto(self):
        return self.etiqueta + (f"+{self.off}" if self.off else "")


class LFrame:
    def __init__(self, off):
        self.off = off          # bytes desde FP

    def mas(self, b):
        return LFrame(self.off + b)


class LInd:
    def __init__(self, base, off=0):
        self.base, self.off = base, off     # base: ubicación que guarda una dirección

    def mas(self, b):
        return LInd(self.base, self.off + b)


def es_ubicacion(x):
    return isinstance(x, (LGlobal, LFrame, LInd))


class Generador:
    def __init__(self, sem, ruta_salida, fuente_lineas, ruta_asm):
        self.sem = sem
        self.lineas = []
        self.n_etq = 0
        self.fuente = fuente_lineas
        self.ruta_salida = ruta_salida
        self.ruta_asm = ruta_asm            # carpeta con macros.inc, mate.inc, fpu.asm
        self.rt = set()                     # rutinas de tiempo de ejecución usadas
        self.errores_rt = set()
        self.cadenas_usadas = set()
        self.envoltorios = set()
        self.ciclos = []
        self.ultima_linea = None

    # ------------------------------------------------------------ emisión
    def emit(self, s, comentario=None):
        self.lineas.append("    " + s + (f"    ; {comentario}" if comentario else ""))

    def etiqueta(self, e):
        self.lineas.append(f"{e}:")

    def nueva(self, pref="L"):
        self.n_etq += 1
        return f"dx_{pref}{self.n_etq}"

    def comentario_fuente(self, nodo):
        n = getattr(nodo, "linea", 0)
        if n and n != self.ultima_linea and 0 < n <= len(self.fuente):
            self.ultima_linea = n
            txt = self.fuente[n - 1].strip().replace("\t", " ")
            self.lineas.append(f"; ---- {n}: {txt}")

    # ------------------------------------------------- carga y almacenamiento
    def cargar(self, op):
        """TOS <- valor del operando (NOS queda con basura)."""
        if isinstance(op, Imm):
            self.emit(f"PUSH {op.texto()}")
        elif isinstance(op, LGlobal):
            self.emit(f"LOAD {op.texto()}")
        elif isinstance(op, LFrame):
            self.emit("LOAD dx_FP")
            self.emit(f"PUSH {BP - op.off}", f"FP+{op.off} - BP")
            self.emit("SUB")
            self.emit("LOAD_OFF")
        elif isinstance(op, LInd):
            self.cargar(op.base)
            self.emit(f"PUSH {BP - op.off}")
            self.emit("SUB")
            self.emit("LOAD_OFF")
        else:
            raise TypeError(op)

    def guardar(self, loc):
        """MEM[loc] <- TOS."""
        if isinstance(loc, LGlobal):
            self.emit(f"STORE {loc.texto()}")
            return
        self.emit("STORE dx_R2")
        if isinstance(loc, LFrame):
            self.emit("LOAD dx_FP")
            self.emit(f"PUSH {BP - loc.off}", f"FP+{loc.off} - BP")
        elif isinstance(loc, LInd):
            self.cargar(loc.base)
            self.emit(f"PUSH {BP - loc.off}")
        else:
            raise TypeError(loc)
        self.emit("SUB")
        self.emit("LOAD dx_R2")
        self.emit("SWAP")
        self.emit("STORE_OFF")

    def direccion(self, loc):
        """TOS <- dirección de la ubicación."""
        if isinstance(loc, LGlobal):
            self.emit(f"PUSH {loc.texto()}")
        elif isinstance(loc, LFrame):
            self.emit("LOAD dx_FP")
            self.emit(f"PUSH {loc.off}")
            self.emit("ADD")
        elif isinstance(loc, LInd):
            self.cargar(loc.base)
            if loc.off:
                self.emit(f"PUSH {loc.off}")
                self.emit("ADD")

    def mover(self, op, loc):
        if op is loc or (isinstance(op, LGlobal) and isinstance(loc, LGlobal)
                         and op.texto() == loc.texto()):
            return
        self.cargar(op)
        self.guardar(loc)

    def copiar(self, src, dst, palabras):
        for k in range(palabras):
            self.mover(src.mas(8 * k), dst.mas(8 * k))

    def poner_ceros(self, loc, palabras):
        if palabras <= 6:
            for k in range(palabras):
                self.emit("PUSH 0")
                self.guardar(loc.mas(8 * k))
            return
        self.rt.add("zero")
        self.direccion(loc)
        self.emit("STORE dx_rt_za")
        self.emit(f"PUSH {palabras}")
        self.emit("STORE dx_rt_zb")
        self.emit("CALL dx_rt_zero")

    def operandos(self, a, b):
        """Deja TOS = b y NOS = a (orden que esperan SUB, SHL, SHR)."""
        if isinstance(b, (Imm, LGlobal)):
            self.cargar(a)
            self.cargar(b)
        else:
            self.cargar(b)
            self.emit("STORE dx_R1")
            self.cargar(a)
            self.emit("LOAD dx_R1")

    def error_rt(self, clase, linea):
        self.errores_rt.add(clase)
        self.emit(f"PUSH {linea}")
        self.emit("STORE dx_ERRL")
        self.emit(f"JMP dx_err_{clase}")

    # --------------------------------------------------------------- temporales
    def marco(self, off):
        """Ubicación de la palabra `off` (bytes) del marco de la función actual:
        en la pila de marcos si la función es recursiva; si no, en su bloque
        estático (acceso directo con LOAD/STORE)."""
        if self.estatico:
            return LGlobal(self.bloque, off)
        return LFrame(off)

    def temp(self):
        slot = self.base_temps + self.n_temps
        self.n_temps += 1
        self.max_temps = max(self.max_temps, self.n_temps)
        return self.marco(8 * slot)

    def a_ubicacion(self, op):
        if es_ubicacion(op):
            return op
        t = self.temp()
        self.mover(op, t)
        return t

    def ubicacion_simbolo(self, s):
        if s.clase == "global":
            return LGlobal(s.etiqueta)
        if s.por_ref:
            return LInd(self.marco(8 * s.slot))
        return self.marco(8 * s.slot)

    # ================================================================ programa
    def generar(self, prog):
        sem = self.sem
        cab = []
        cab.append("; " + "=" * 70)
        cab.append(f";  Código DUOX generado por duoxc a partir de {os.path.basename(self.ruta_salida)}")
        cab.append(";  Modelo: marcos de activación en pila de software (dx_FP, dx_SPS),")
        cab.append(";  acceso indirecto con LOAD_OFF/STORE_OFF (BP = 0xFFFF), FPU IEEE 754.")
        cab.append("; " + "=" * 70)
        self.lineas = cab
        if sem.usa_fpu:
            self.emit("JMP dx_arranque", "instala el FPU y vuelve a dx_inicio")
        self.etiqueta("dx_inicio")
        self.emit("PUSH __FIN_IMAGEN")   # después del programa y de las bibliotecas .lib
        self.emit("STORE dx_SPS", "pila de marcos: desde el final del programa")
        self.emit("STORE dx_FP")
        self.emit(f"PUSH {TOPE_HEAP}")
        self.emit("STORE dx_HEAP", "montículo: crece hacia abajo")
        self.emit("PUSH 0")
        self.emit("STORE dx_LIBRE")
        self.emit("STORE dx_PROF")
        self.recursivas = self.funciones_recursivas(prog)
        self.bloques = []
        inits = [d for d in sem.inits_globales if d.init is not None]
        if inits:
            self.emit("CALL dx_init", "inicializa las variables globales")
        self.emit("CALL dx_f_main")
        self.emit("HALT")

        if inits:
            self.funcion_init(inits)
        for d in prog.decls:
            if isinstance(d, A.Funcion) and getattr(d, "info", None):
                self.funcion(d)
        self.rutinas()
        self.datos()
        self.cola()
        return "\n".join(self.lineas) + "\n"

    # ------------------------------------------------------------- funciones
    def prologo(self, nombre_marco, linea=0):
        self.emit("LOAD dx_FP")
        self.guardar(LInd(LGlobal("dx_SPS")))
        self.emit("LOAD dx_SPS", "marco[0] <- FP del llamador")
        self.emit("STORE dx_FP")
        self.emit(f"PUSH dx_fs_{nombre_marco}")
        self.emit("ADD")
        self.emit("STORE dx_SPS", "SPS <- FP + tamaño del marco")
        self.emit("LOAD dx_HEAP")
        self.emit("SUB", "SPS - HEAP")
        ok = self.nueva("ok")
        self.emit(f"JLT {ok}")
        self.error_rt("pila", linea)
        self.etiqueta(ok)
        self.emit("LOAD dx_PROF")
        self.emit("PUSH 1")
        self.emit("ADD")
        self.emit("STORE dx_PROF")
        self.emit(f"PUSH {MAX_PROF}")
        self.emit("SUB")
        ok2 = self.nueva("ok")
        self.emit(f"JLT {ok2}")
        self.error_rt("pila", linea)
        self.etiqueta(ok2)

    def epilogo(self, retorno):
        self.emit("LOAD dx_FP")
        self.emit("STORE dx_SPS", "libera el marco")
        self.cargar(LFrame(0))
        self.emit("STORE dx_FP", "restaura el FP del llamador")
        self.emit("LOAD dx_PROF")
        self.emit("PUSH 1")
        self.emit("SUB")
        self.emit("STORE dx_PROF")
        self.emit(retorno)

    def funcion(self, f):
        info = f.info
        nombre = f.nombre
        self.lineas.append("")
        self.lineas.append("; " + "-" * 70)
        params = ", ".join(f"{p.nombre}@{8 * p.slot}" for p in info.params)
        self.lineas.append(f";  {f.clase} {nombre}({params})   línea {f.linea}")
        self.lineas.append("; " + "-" * 70)
        self.base_temps = info.proximo_slot
        self.n_temps = 0
        self.max_temps = 0
        self.fin = f"dx_fin_{nombre}"
        self.funcion_actual = f
        self.estatico = nombre not in self.recursivas
        self.bloque = f"dx_m_{nombre}"
        self.lineas.append(";  marco " + ("ESTÁTICO en " + self.bloque + " (no es recursiva)"
                                          if self.estatico else "en la pila de marcos (recursiva)"))
        self.etiqueta(info.simbolo.etiqueta)
        if not self.estatico:
            self.prologo(nombre, f.linea)
        for s in f.cuerpo:
            self.sentencia(s)
        if f.clase == "func" and not self.sem.siempre_retorna(f.cuerpo):
            self.emit("PUSH 0")
            self.emit("STORE dx_RV", "sin return: devuelve 0")
        self.etiqueta(self.fin)
        retorno = "IRET" if f.interrupcion else "RET"
        palabras = self.base_temps + self.max_temps
        if self.estatico:
            self.emit(retorno)
            self.bloques.append((self.bloque, palabras, f"{info.proximo_slot} palabras + "
                                 f"{self.max_temps} temporales de {nombre}"))
        else:
            self.epilogo(retorno)
            self.lineas.append(f".EQU dx_fs_{nombre}, {8 * palabras}"
                               f"    ; marco: {info.proximo_slot} palabras + {self.max_temps} temporales")

    def funcion_init(self, inits):
        self.lineas.append("")
        self.lineas.append(";  inicialización de variables globales")
        self.base_temps = 1
        self.n_temps = 0
        self.max_temps = 0
        self.fin = "dx_fin_init"
        self.estatico = True
        self.bloque = "dx_m_init"
        self.etiqueta("dx_init")
        for d in inits:
            self.n_temps = 0
            self.comentario_fuente(d)
            self.inicializar(d, LGlobal(d.simbolo.etiqueta))
        self.etiqueta(self.fin)
        self.emit("RET")
        self.bloques.append((self.bloque, 1 + self.max_temps, "temporales de la inicialización"))

    def funciones_recursivas(self, prog):
        """Funciones que pertenecen a un ciclo del grafo de llamadas (pueden
        estar activas más de una vez a la vez) y necesitan marco en la pila."""
        grafo = {d.nombre: d.llama for d in prog.decls
                 if isinstance(d, A.Funcion) and getattr(d, "info", None)}
        recursivas = set()
        for f in grafo:
            vistos, pila = set(), list(grafo[f])
            while pila:
                g = pila.pop()
                if g == f:
                    recursivas.add(f)
                    break
                if g in vistos or g not in grafo:
                    continue
                vistos.add(g)
                pila.extend(grafo[g])
        return recursivas

    # ============================================================ sentencias
    def sentencia(self, s):
        self.n_temps = 0
        if not isinstance(s, (A.Bloque,)):
            self.comentario_fuente(s)
        getattr(self, "s_" + type(s).__name__)(s)

    def s_DeclVar(self, d):
        self.inicializar(d, self.ubicacion_simbolo(d.simbolo))

    def inicializar(self, d, loc):
        t = d.tipo
        if d.init is None:
            self.poner_ceros(loc, t.tam)
            return
        if isinstance(d.init, A.InitLista):
            n = len(d.init.elementos)
            if n < t.tam:
                self.poner_ceros(loc.mas(8 * n), t.tam - n)
            for i, e in enumerate(d.init.elementos):
                self.n_temps = 0
                op = self.expr(e)
                self.mover(op, loc.mas(8 * i))
            return
        if isinstance(t, TStruct):
            src = self.expr(d.init)
            self.copiar(src, loc, t.tam)
            return
        op = self.expr(d.init, destino=loc)
        self.mover(op, loc)

    def s_Asignacion(self, a):
        td = a.destino.tipo
        if a.op == "=":
            if isinstance(td, TStruct):
                src = self.expr(a.expr)
                dst = self.expr(a.destino)
                self.copiar(src, dst, td.tam)
                return
            if isinstance(a.destino, A.Ident):
                loc = self.ubicacion_simbolo(a.destino.simbolo)
                op = self.expr(a.expr, destino=loc)
                self.mover(op, loc)
                return
            op = self.expr(a.expr)
            if es_ubicacion(op) and not isinstance(op, LGlobal) and self.contiene_llamada(a.destino):
                op = self.a_ubicacion_fija(op)
            loc = self.expr(a.destino)
            self.mover(op, loc)
            return
        loc = self.expr(a.destino)
        b = self.expr(a.expr)
        op = a.op[0]
        if getattr(a, "tipo_op", INT) is FLOAT:
            self.op_flotante(op, loc, b, loc)
        else:
            self.op_entera(op, loc, b, loc, a.linea)

    def a_ubicacion_fija(self, op):
        t = self.temp()
        self.mover(op, t)
        return t

    def s_ExprSentencia(self, s):
        self.expr(s.expr, sentencia=True)

    def s_Si(self, s):
        fin = self.nueva("fi")
        for cond, cuerpo in s.ramas:
            sig = self.nueva("elif")
            self.n_temps = 0
            self.condicion(cond, sig, False)
            for x in cuerpo:
                self.sentencia(x)
            self.emit(f"JMP {fin}")
            self.etiqueta(sig)
        if s.sino:
            for x in s.sino:
                self.sentencia(x)
        self.etiqueta(fin)

    def s_Mientras(self, s):
        ini, fin = self.nueva("while"), self.nueva("done")
        self.etiqueta(ini)
        self.n_temps = 0
        self.condicion(s.cond, fin, False)
        self.ciclos.append((ini, fin))
        for x in s.cuerpo:
            self.sentencia(x)
        self.ciclos.pop()
        self.emit(f"JMP {ini}")
        self.etiqueta(fin)

    def s_Para(self, s):
        ini, cont, fin = self.nueva("for"), self.nueva("sig"), self.nueva("done")
        var = self.ubicacion_simbolo(s.var_simbolo)
        idx, lim = self.marco(8 * s.slot_idx), self.marco(8 * s.slot_fin)
        if s.modo == "rango":
            op = self.expr(s.ini)
            self.mover(op, idx)
            self.n_temps = 0
            op = self.expr(s.fin)
            self.mover(op, lim)
            self.etiqueta(ini)
            dentro = self.nueva("c")
            self.operandos(idx, lim)
            self.emit("SUB")
            self.emit(f"{'JLT' if s.paso > 0 else 'JGT'} {dentro}",
                      "i < fin" if s.paso > 0 else "i > fin")
            self.emit(f"JMP {fin}")
            self.etiqueta(dentro)
            self.mover(idx, var)
        else:
            tipo = s.iterable.tipo
            base = self.expr(s.iterable)
            self.direccion(base)
            self.guardar(lim)                    # dirección del arreglo (fija)
            self.emit("PUSH 0")
            self.guardar(idx)
            self.etiqueta(ini)
            self.cargar(idx)
            self.emit(f"PUSH {tipo.n}")
            self.emit("SUB")
            sig = self.nueva("c")
            self.emit(f"JLT {sig}")
            self.emit(f"JMP {fin}")
            self.etiqueta(sig)
            self.n_temps = 0
            t = self.temp()
            self.cargar(idx)
            self.emit(f"PUSH {8 * tipo.elem.tam}")
            self.emit("MUL")
            self.emit("STORE dx_R1")
            self.cargar(lim)
            self.emit("LOAD dx_R1")
            self.emit("ADD")
            self.guardar(t)
            self.copiar(LInd(t), var, tipo.elem.tam)
        self.ciclos.append((cont, fin))
        for x in s.cuerpo:
            self.sentencia(x)
        self.ciclos.pop()
        self.etiqueta(cont)
        if s.modo == "rango":
            self.cargar(idx)
            self.emit(f"PUSH {s.paso & MASK64}")
            self.emit("ADD")
            self.guardar(idx)
        else:
            self.cargar(idx)
            self.emit("PUSH 1")
            self.emit("ADD")
            self.guardar(idx)
        self.emit(f"JMP {ini}")
        self.etiqueta(fin)

    def s_Romper(self, s):
        self.emit(f"JMP {self.ciclos[-1][1]}", "break")

    def s_Continuar(self, s):
        self.emit(f"JMP {self.ciclos[-1][0]}", "continue")

    def s_Retornar(self, s):
        if s.expr is not None:
            rv = LGlobal("dx_RV")
            op = self.expr(s.expr, destino=rv)   # el resultado se escribe al final
            self.mover(op, rv)
        self.emit(f"JMP {self.fin}")

    def s_Detener(self, s):
        self.emit("HALT")

    def s_Liberar(self, s):
        self.rt.add("free")
        op = self.expr(s.expr)
        self.cargar(op)
        self.emit("STORE dx_A")
        self.emit("CALL dx_rt_free")

    def s_Bloque(self, s):
        for x in s.sentencias:
            self.sentencia(x)

    def s_BloqueAsm(self, s):
        self.lineas.append("; >>> asm inline")
        for ins in s.instrucciones:
            ops = getattr(ins, "resueltos", [])
            txt = ", ".join(o if isinstance(o, str) else str(o & MASK64) for o in ops)
            self.emit(f"{ins.mnemonico} {txt}".strip())
        self.lineas.append("; <<< fin asm")

    def s_Imprimir(self, s):
        for a in s.args:
            self.n_temps = 0
            t = a.tipo
            if isinstance(a, A.Literal) and a.clase == "string":
                if len(a.valor) <= 2:
                    self.texto(a.valor)
                else:
                    self.rt.add("print_str")
                    self.cadenas_usadas.add(a.valor)
                    self.emit(f"PUSH {a.etiqueta}")
                    self.emit("STORE dx_A")
                    self.emit("CALL dx_rt_print_str")
                continue
            op = self.expr(a)
            if t is FLOAT:
                self.cargar(op)
                self.emit("STORE FA")
                self.emit("PUSH V_FPRINT")
                self.emit("INT")
            elif t is CHAR:
                self.cargar(op)
                self.emit("OUT")
            elif t is BOOL:
                f, e = self.nueva("f"), self.nueva("e")
                self.cargar(op)
                self.emit("PUSH 0")
                self.emit("SUB")
                self.emit(f"JZ {f}")
                self.texto("true")
                self.emit(f"JMP {e}")
                self.etiqueta(f)
                self.texto("false")
                self.etiqueta(e)
            elif t is STRING:
                self.rt.add("print_str")
                self.cargar(op)
                self.emit("STORE dx_A")
                self.emit("CALL dx_rt_print_str")
            else:
                self.rt.add("print_int")
                self.cargar(op)
                self.emit("STORE dx_A")
                self.emit("CALL dx_rt_print_int")
        if s.salto:
            self.emit("PUSH 10")
            self.emit("OUT")

    def texto(self, cadena):
        for c in cadena:
            o = ord(c)
            self.emit(f"PUSH {o if o < 256 else 63}", repr(c) if c.isprintable() and c not in ";'\"" else None)
            self.emit("OUT")

    # ============================================================ condiciones
    NEGAR = {"<": ">=", ">=": "<", ">": "<=", "<=": ">", "==": "!=", "!=": "=="}
    SALTOS = {"<": ["JLT"], ">": ["JGT"], "<=": ["JLT", "JZ"], ">=": ["JGT", "JZ"],
              "==": ["JZ"], "!=": ["JNZ"]}
    FCMP = {"<": {1}, ">": {2}, "<=": {0, 1}, ">=": {0, 2}, "==": {0}, "!=": {1, 2, 3}}

    def condicion(self, e, destino, si_verdadera):
        """Salta a `destino` si el valor de verdad de e es `si_verdadera`."""
        c = getattr(e, "const", None)
        if c is not None and not isinstance(e.tipo, TPuntero):
            if bool(c) == si_verdadera:
                self.emit(f"JMP {destino}")
            return
        if isinstance(e, A.Unaria) and e.op == "!":
            return self.condicion(e.expr, destino, not si_verdadera)
        if isinstance(e, A.Binaria) and e.op in ("&&", "||"):
            y = e.op == "&&"
            if y != si_verdadera:
                # (a && b) falsa  -> a falsa o b falsa ;  (a || b) verdadera -> a o b
                self.condicion(e.izq, destino, si_verdadera)
                self.condicion(e.der, destino, si_verdadera)
            else:
                salir = self.nueva("cc")
                self.condicion(e.izq, salir, not si_verdadera)
                self.condicion(e.der, destino, si_verdadera)
                self.etiqueta(salir)
            return
        if isinstance(e, A.Binaria) and e.op in self.SALTOS:
            op = e.op if si_verdadera else self.NEGAR[e.op]
            a = self.expr(e.izq)
            b = self.expr(e.der)
            if getattr(e, "flotante", False):
                self.cargar(a)
                self.emit("STORE FA")
                self.cargar(b)
                self.emit("STORE FB")
                self.emit("PUSH V_FCMP")
                self.emit("INT")
                for v in sorted(self.FCMP[op]):
                    self.emit("LOAD FR")
                    self.emit(f"PUSH {v}")
                    self.emit("SUB")
                    self.emit(f"JZ {destino}")
                return
            self.operandos(a, b)
            self.emit("SUB")
            for j in self.SALTOS[op]:
                self.emit(f"{j} {destino}")
            return
        op = self.expr(e)
        self.cargar(op)
        self.emit("PUSH 0")
        self.emit("SUB")
        self.emit(f"{'JNZ' if si_verdadera else 'JZ'} {destino}")

    def booleano(self, e, destino):
        dst = destino or self.temp()
        f, fin = self.nueva("f"), self.nueva("b")
        self.condicion(e, f, False)
        self.emit("PUSH 1")
        self.emit(f"JMP {fin}")
        self.etiqueta(f)
        self.emit("PUSH 0")
        self.etiqueta(fin)
        self.guardar(dst)
        return dst

    # ============================================================ expresiones
    def expr(self, e, destino=None, sentencia=False):
        c = getattr(e, "const", None)
        if c is not None and not isinstance(e.tipo, (TArreglo, TStruct)):
            if isinstance(c, float) or e.tipo is FLOAT:
                return Imm(float_a_bits(float(c)))
            return Imm(int(c))
        metodo = getattr(self, "e_" + type(e).__name__)
        if isinstance(e, A.Llamada):
            return metodo(e, destino, sentencia)
        return metodo(e, destino)

    def contiene_llamada(self, e):
        if isinstance(e, (A.Llamada, A.Entrada, A.Nuevo)):
            return True
        if isinstance(e, A.Nodo):
            for _, v in e.hijos():
                if isinstance(v, A.Nodo) and self.contiene_llamada(v):
                    return True
                if isinstance(v, list) and any(isinstance(x, A.Nodo) and self.contiene_llamada(x)
                                               for x in v):
                    return True
        return False

    def e_Literal(self, e, destino):
        if e.clase == "string":
            self.cadenas_usadas.add(e.valor)
            return Imm(e.etiqueta)
        return Imm(e.const or 0)

    def e_Ident(self, e, destino):
        return self.ubicacion_simbolo(e.simbolo)

    def e_Entrada(self, e, destino):
        dst = destino or self.temp()
        puerto = {"float": PUERTO_FLOAT, "char": PUERTO_CHAR}.get(e.tipo.nombre, PUERTO_INT)
        self.emit(f"PUSH {puerto}")
        self.emit("IN_PORT", "lee el siguiente valor de la entrada estándar")
        self.guardar(dst)
        return dst

    def e_Nuevo(self, e, destino):
        self.rt.add("new")
        dst = destino or self.temp()
        self.emit(f"PUSH {e.palabras}")
        self.emit("STORE dx_A")
        self.emit("CALL dx_rt_new")
        self.emit("LOAD dx_RT")
        self.guardar(dst)
        return dst

    def e_Direccion(self, e, destino):
        loc = self.expr(e.expr)
        dst = destino or self.temp()
        self.direccion(loc)
        self.guardar(dst)
        return dst

    def puntero(self, e, linea):
        """Evalúa un puntero, verifica que no sea null y lo deja en una ubicación."""
        op = self.a_ubicacion(self.expr(e))
        ok = self.nueva("ok")
        self.cargar(op)
        self.emit("PUSH 0")
        self.emit("SUB")
        self.emit(f"JNZ {ok}")
        self.error_rt("nulo", linea)
        self.etiqueta(ok)
        return op

    def e_Deref(self, e, destino):
        return LInd(self.puntero(e.expr, e.linea))

    def e_Campo(self, e, destino):
        off = 8 * e.desplazamiento
        if e.flecha:
            return LInd(self.puntero(e.base, e.linea), off)
        return self.expr(e.base).mas(off)

    def e_Indice(self, e, destino):
        base = self.expr(e.base)
        tb = e.base.tipo
        tam = 8 * tb.elem.tam
        i = self.expr(e.indice)
        if isinstance(i, Imm) and isinstance(i.valor, int):
            return base.mas(tam * i.valor)
        # verificación de límites en tiempo de ejecución
        err, ok = self.nueva("err"), self.nueva("ok")
        self.cargar(i)
        self.emit("PUSH 63")
        self.emit("SHR")
        self.emit(f"JNZ {err}", "índice negativo")
        self.cargar(i)
        self.emit(f"PUSH {tb.n}")
        self.emit("SUB")
        self.emit(f"JLT {ok}")
        self.etiqueta(err)
        self.error_rt("indice", e.linea)
        self.etiqueta(ok)
        t = self.temp()
        self.cargar(i)
        self.emit(f"PUSH {tam}")
        self.emit("MUL")
        self.emit("STORE dx_R1")
        self.direccion(base)
        self.emit("LOAD dx_R1")
        self.emit("ADD")
        self.guardar(t)
        return LInd(t)

    def e_Conversion(self, e, destino):
        t0 = e.expr.tipo
        op = self.expr(e.expr)
        d = e.tipo
        if d is FLOAT:
            if t0 is FLOAT:
                return op
            dst = destino or self.temp()
            self.cargar(op)
            self.emit("STORE FA")
            self.emit("PUSH V_FI2F")
            self.emit("INT")
            self.emit("LOAD FR")
            self.guardar(dst)
            return dst
        if d is BOOL:
            dst = destino or self.temp()
            self.cargar(op)
            if t0 is FLOAT:
                self.emit(f"PUSH {BIT63 - 1}")
                self.emit("AND", "quita el signo: -0.0 también es falso")
            self.emit("PUSH 0")
            self.emit("SUB")
            f, fin = self.nueva("f"), self.nueva("b")
            self.emit(f"JZ {f}")
            self.emit("PUSH 1")
            self.emit(f"JMP {fin}")
            self.etiqueta(f)
            self.emit("PUSH 0")
            self.etiqueta(fin)
            self.guardar(dst)
            return dst
        # int o char
        if t0 is FLOAT:
            dst = destino or self.temp()
            self.cargar(op)
            self.emit("STORE FA")
            self.emit("PUSH V_FF2I")
            self.emit("INT")
            self.emit("LOAD FR")
            if d is CHAR:
                self.emit("PUSH 255")
                self.emit("AND")
            self.guardar(dst)
            return dst
        if d is CHAR and t0 is not CHAR:
            dst = destino or self.temp()
            self.cargar(op)
            self.emit("PUSH 255")
            self.emit("AND")
            self.guardar(dst)
            return dst
        return op

    def e_Unaria(self, e, destino):
        if e.op == "!":
            return self.booleano(e, destino)
        op = self.expr(e.expr)
        dst = destino or self.temp()
        if e.op == "-":
            if e.tipo is FLOAT:
                self.cargar(op)
                self.emit(f"PUSH {BIT63}")
                self.emit("XOR", "cambia el bit de signo")
            else:
                self.operandos(Imm(0), op)
                self.emit("SUB", "0 - x")
        else:  # '~'
            self.cargar(op)
            self.emit("NOT")
        self.guardar(dst)
        return dst

    def e_Binaria(self, e, destino):
        op = e.op
        if op in self.SALTOS or op in ("&&", "||"):
            return self.booleano(e, destino)
        a = self.expr(e.izq)
        b = self.expr(e.der)
        if op == "**":
            return self.potencia(e, a, b, destino)
        if e.tipo is FLOAT:
            dst = destino or self.temp()
            self.op_flotante(op, a, b, dst)
            return dst
        dst = destino or self.temp()
        self.op_entera(op, a, b, dst, e.linea)
        return dst

    def op_flotante(self, op, a, b, dst):
        vec = {"+": "V_FADD", "-": "V_FSUB", "*": "V_FMUL", "/": "V_FDIV"}[op]
        self.cargar(a)
        self.emit("STORE FA")
        self.cargar(b)
        self.emit("STORE FB")
        self.emit(f"PUSH {vec}")
        self.emit("INT", f"FPU: FR <- FA {op} FB")
        self.emit("LOAD FR")
        self.guardar(dst)

    NATIVAS = {"+": "ADD", "-": "SUB", "*": "MUL", "&": "AND", "|": "OR", "^": "XOR",
               "<<": "SHL"}

    def op_entera(self, op, a, b, dst, linea):
        if op in self.NATIVAS:
            self.operandos(a, b)
            self.emit(self.NATIVAS[op])
            self.guardar(dst)
            return
        rutina = {"/": "divs", "%": "mods", ">>": "sar"}[op]
        self.rt.add(rutina)
        self.cargar(a)
        self.emit("STORE dx_A")
        self.cargar(b)
        self.emit("STORE dx_B")
        if op in "/%":
            self.emit(f"PUSH {linea}")
            self.emit("STORE dx_ERRL")
            self.errores_rt.add("div0")
        self.emit(f"CALL dx_rt_{rutina}")
        self.emit("LOAD dx_RT")
        self.guardar(dst)

    def potencia(self, e, a, b, destino):
        dst = destino or self.temp()
        modo = e.modo
        if modo == "ipow":
            self.rt.add("ipow")
            self.cargar(a)
            self.emit("STORE dx_A")
            self.cargar(b)
            self.emit("STORE dx_B")
            self.emit("CALL dx_rt_ipow")
            self.emit("LOAD dx_RT")
        elif modo == "entero":
            self.rt.add("fpowi")
            self.cargar(a)
            self.emit("STORE dx_FX")
            self.cargar(b)
            self.emit("STORE dx_B")
            self.emit("CALL dx_rt_fpowi")
            self.emit("LOAD dx_FY")
        elif modo == "raiz":
            self.cargar(a)
            self.emit("STORE MT_A")
            self.emit("PUSH V_MSQRT")
            self.emit("INT", "x ** 0.5 = raíz cuadrada (Herón)")
            self.emit("LOAD MT_R")
        else:
            self.envoltorios.add("fpow")
            self.cargar(a)
            self.emit("STORE dx_FX")
            self.cargar(b)
            self.emit("STORE dx_FX2")
            self.emit("CALL dx_rt_fpow", "x ** y = e^(y ln x)")
            self.emit("LOAD dx_FY")
        self.guardar(dst)
        return dst

    # --------------------------------------------------------------- llamadas
    def e_Llamada(self, e, destino, sentencia=False):
        if e.funcion is None:
            return self.predefinida(e, destino)
        f = e.funcion
        info = f.nodo.info
        ops = []
        for i, (arg, sp) in enumerate(zip(e.args, info.params)):
            if sp.por_ref:
                loc = self.expr(arg)
                t = self.temp()
                self.direccion(loc)
                self.guardar(t)
                ops.append(t)
                continue
            op = self.expr(arg)
            resto = e.args[i + 1:]
            if es_ubicacion(op) and not isinstance(sp.tipo, TStruct) \
                    and any(self.contiene_llamada(x) for x in resto):
                op = self.a_ubicacion_fija(op)
            ops.append(op)
        # copia de argumentos al marco nuevo (que empieza en dx_SPS)
        estatica = f.nombre not in self.recursivas
        for op, sp in zip(ops, info.params):
            if estatica:
                dst = LGlobal(f"dx_m_{f.nombre}", 8 * sp.slot)
            else:
                dst = LInd(LGlobal("dx_SPS"), 8 * sp.slot)
            if isinstance(sp.tipo, TStruct):
                self.copiar(op, dst, sp.tipo.tam)
            else:
                self.mover(op, dst)
        self.emit(f"CALL {f.etiqueta}")
        if f.tipo.es("void"):
            return Imm(0)
        dst = destino or self.temp()
        self.emit("LOAD dx_RV")
        self.guardar(dst)
        return dst

    def predefinida(self, e, destino):
        n = e.nombre
        dst = destino or self.temp()
        x = self.expr(e.args[0])
        if n == "abs":
            if e.tipo is FLOAT:
                self.cargar(x)
                self.emit(f"PUSH {BIT63 - 1}")
                self.emit("AND")
            else:
                pos, fin = self.nueva("pos"), self.nueva("abs")
                self.cargar(x)
                self.emit("PUSH 63")
                self.emit("SHR")
                self.emit(f"JZ {pos}")
                self.operandos(Imm(0), x)
                self.emit("SUB")
                self.emit(f"JMP {fin}")
                self.etiqueta(pos)
                self.cargar(x)
                self.etiqueta(fin)
            self.guardar(dst)
            return dst
        if n in MATE_VECTOR:
            self.cargar(x)
            self.emit("STORE MT_A")
            self.emit(f"PUSH {MATE_VECTOR[n]}")
            self.emit("INT", f"mate.inc: {n}")
            self.emit("LOAD MT_R")
            self.guardar(dst)
            return dst
        if n == "tan":
            s = self.temp()
            self.cargar(x)
            self.emit("STORE MT_A")
            self.emit("PUSH V_MSIN")
            self.emit("INT")
            self.emit("LOAD MT_R")
            self.guardar(s)
            self.cargar(x)
            self.emit("STORE MT_A")
            self.emit("PUSH V_MCOS")
            self.emit("INT")
            self.emit("LOAD MT_R")
            self.emit("STORE FB")
            self.cargar(s)
            self.emit("STORE FA")
            self.emit("PUSH V_FDIV")
            self.emit("INT", "tan = sen / cos")
            self.emit("LOAD FR")
            self.guardar(dst)
            return dst
        if n == "floor":
            self.envoltorios.add("floor")
            self.cargar(x)
            self.emit("STORE dx_FX")
            self.emit("CALL dx_rt_floor")
            self.emit("LOAD dx_FY")
            self.guardar(dst)
            return dst
        if n == "pow":
            y = self.expr(e.args[1])
            self.envoltorios.add("fpow")
            self.cargar(x)
            self.emit("STORE dx_FX")
            self.cargar(y)
            self.emit("STORE dx_FX2")
            self.emit("CALL dx_rt_fpow")
            self.emit("LOAD dx_FY")
            self.guardar(dst)
            return dst
        raise ValueError(n)

    # ===================================================== rutinas de soporte
    def rutina(self, nombre):
        self.lineas.append("")
        self.etiqueta(f"dx_rt_{nombre}")

    def rutinas(self):
        L = self.lineas
        L.append("")
        L.append("; " + "=" * 70)
        L.append(";  Rutinas de soporte en tiempo de ejecución (solo instrucciones nativas)")
        L.append("; " + "=" * 70)
        rt = self.rt
        if "new" in rt:
            rt.add("zero")
        if rt & {"divs", "mods"}:
            self.errores_rt.add("div0")
        if "new" in rt:
            self.errores_rt.add("memoria")
        if self.errores_rt:
            rt.add("print_int")
            rt.add("print_str")
        g = LGlobal
        if "divs" in rt or "mods" in rt:
            for nombre, q in (("divs", True), ("mods", False)):
                if nombre not in rt:
                    continue
                self.rutina(nombre)
                L.append(f";  dx_RT <- dx_A {'/' if q else '%'} dx_B con signo (truncado hacia cero, como C)")
                ok = self.nueva("ok")
                self.emit("LOAD dx_B")
                self.emit("PUSH 0")
                self.emit("SUB")
                self.emit(f"JNZ {ok}")
                self.emit("JMP dx_err_div0")
                self.etiqueta(ok)
                self.valor_absoluto("dx_A", "dx_rt_ma", "dx_rt_sa")
                self.valor_absoluto("dx_B", "dx_rt_mb", "dx_rt_sb")
                self.emit("LOAD dx_rt_mb")
                self.emit("LOAD dx_rt_ma")
                self.emit("DIV" if q else "MOD", "sin signo: |a| (op) |b|")
                self.emit("STORE dx_RT")
                pos = self.nueva("pos")
                if q:
                    self.emit("LOAD dx_rt_sa")
                    self.emit("LOAD dx_rt_sb")
                    self.emit("SUB")
                else:
                    self.emit("LOAD dx_rt_sa")
                    self.emit("PUSH 0")
                    self.emit("SUB")
                self.emit(f"JZ {pos}")
                self.emit("PUSH 0")
                self.emit("LOAD dx_RT")
                self.emit("SUB")
                self.emit("STORE dx_RT")
                self.etiqueta(pos)
                self.emit("RET")
        if "sar" in rt:
            self.rutina("sar")
            L.append(";  dx_RT <- dx_A >> dx_B  (desplazamiento aritmético: conserva el signo)")
            neg = self.nueva("neg")
            self.emit("LOAD dx_A")
            self.emit("PUSH 63")
            self.emit("SHR")
            self.emit(f"JNZ {neg}")
            self.emit("LOAD dx_A")
            self.emit("LOAD dx_B")
            self.emit("SHR")
            self.emit("STORE dx_RT")
            self.emit("RET")
            self.etiqueta(neg)
            self.emit("LOAD dx_A")
            self.emit("NOT")
            self.emit("LOAD dx_B")
            self.emit("SHR")
            self.emit("NOT", "~((~a) >> b)")
            self.emit("STORE dx_RT")
            self.emit("RET")
        if "ipow" in rt:
            self.rutina("ipow")
            L.append(";  dx_RT <- dx_A ** dx_B  (elevar al cuadrado y multiplicar; exponente < 0 -> 0)")
            ini, lp, sq, fin = (self.nueva(x) for x in ("ini", "lp", "sq", "fin"))
            self.emit("LOAD dx_B")
            self.emit("PUSH 63")
            self.emit("SHR")
            self.emit(f"JZ {ini}")
            self.emit("PUSH 0")
            self.emit("STORE dx_RT")
            self.emit("RET")
            self.etiqueta(ini)
            self.emit("PUSH 1")
            self.emit("STORE dx_RT")
            self.emit("LOAD dx_A")
            self.emit("STORE dx_rt_b")
            self.emit("LOAD dx_B")
            self.emit("STORE dx_rt_e")
            self.etiqueta(lp)
            self.emit("LOAD dx_rt_e")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {fin}")
            self.emit("PUSH 2")
            self.emit("LOAD dx_rt_e")
            self.emit("MOD")
            self.emit(f"JZ {sq}")
            self.emit("LOAD dx_RT")
            self.emit("LOAD dx_rt_b")
            self.emit("MUL")
            self.emit("STORE dx_RT")
            self.etiqueta(sq)
            self.emit("LOAD dx_rt_b")
            self.emit("LOAD dx_rt_b")
            self.emit("MUL")
            self.emit("STORE dx_rt_b")
            self.emit("PUSH 2")
            self.emit("LOAD dx_rt_e")
            self.emit("DIV")
            self.emit("STORE dx_rt_e")
            self.emit(f"JMP {lp}")
            self.etiqueta(fin)
            self.emit("RET")
        if "fpowi" in rt:
            self.rutina("fpowi")
            L.append(";  dx_FY <- dx_FX ** dx_B  (float elevado a entero, con el FPU)")
            lp, sq, fin, pos = (self.nueva(x) for x in ("lp", "sq", "fin", "pos"))
            self.valor_absoluto("dx_B", "dx_rt_e", "dx_rt_sa")
            self.emit(f"PUSH {float_a_bits(1.0)}")
            self.emit("STORE dx_FY", "1.0")
            self.emit("LOAD dx_FX")
            self.emit("STORE dx_rt_b")
            self.etiqueta(lp)
            self.emit("LOAD dx_rt_e")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {fin}")
            self.emit("PUSH 2")
            self.emit("LOAD dx_rt_e")
            self.emit("MOD")
            self.emit(f"JZ {sq}")
            self.fmul("dx_FY", "dx_rt_b", "dx_FY")
            self.etiqueta(sq)
            self.fmul("dx_rt_b", "dx_rt_b", "dx_rt_b")
            self.emit("PUSH 2")
            self.emit("LOAD dx_rt_e")
            self.emit("DIV")
            self.emit("STORE dx_rt_e")
            self.emit(f"JMP {lp}")
            self.etiqueta(fin)
            self.emit("LOAD dx_rt_sa")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {pos}")
            self.emit(f"PUSH {float_a_bits(1.0)}")
            self.emit("STORE FA")
            self.emit("LOAD dx_FY")
            self.emit("STORE FB")
            self.emit("PUSH V_FDIV")
            self.emit("INT", "exponente negativo: 1 / x^n")
            self.emit("LOAD FR")
            self.emit("STORE dx_FY")
            self.etiqueta(pos)
            self.emit("RET")
        if "print_int" in rt:
            self.rutina("print_int")
            L.append(";  imprime dx_A como entero con signo de 64 bits")
            pos, dig, lp, sale = (self.nueva(x) for x in ("pos", "dig", "lp", "out"))
            self.emit("LOAD dx_A")
            self.emit("PUSH 63")
            self.emit("SHR")
            self.emit(f"JZ {pos}")
            self.emit("PUSH 45")
            self.emit("OUT", "-")
            self.emit("PUSH 0")
            self.emit("LOAD dx_A")
            self.emit("SUB")
            self.emit("STORE dx_rt_m")
            self.emit(f"JMP {dig}")
            self.etiqueta(pos)
            self.emit("LOAD dx_A")
            self.emit("STORE dx_rt_m")
            self.etiqueta(dig)
            self.emit("PUSH 0")
            self.emit("STORE dx_rt_n")
            self.etiqueta(lp)
            self.emit("PUSH 10")
            self.emit("LOAD dx_rt_m")
            self.emit("MOD")
            self.emit("PUSH 48")
            self.emit("ADD")
            self.emit("STORE dx_rt_d", "dígito = m % 10 + '0'")
            self.digito_en_buffer()
            self.emit("LOAD dx_rt_d")
            self.guardar(LInd(g("dx_rt_p")))
            self.emit("PUSH 10")
            self.emit("LOAD dx_rt_m")
            self.emit("DIV")
            self.emit("STORE dx_rt_m")
            self.emit("LOAD dx_rt_n")
            self.emit("PUSH 1")
            self.emit("ADD")
            self.emit("STORE dx_rt_n")
            self.emit("LOAD dx_rt_m")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JNZ {lp}")
            self.etiqueta(sale)
            self.emit("LOAD dx_rt_n")
            self.emit("PUSH 1")
            self.emit("SUB")
            self.emit("STORE dx_rt_n")
            self.digito_en_buffer()
            self.cargar(LInd(g("dx_rt_p")))
            self.emit("OUT")
            self.emit("LOAD dx_rt_n")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JNZ {sale}")
            self.emit("RET")
        if "print_str" in rt:
            self.rutina("print_str")
            L.append(";  imprime la cadena de dirección dx_A: 8 caracteres por palabra, el")
            L.append(";  primero en el byte más significativo; termina en un byte 0")
            pal, byte, sig, fin, nul = (self.nueva(x) for x in ("pal", "byte", "sig", "fin", "nul"))
            self.emit("LOAD dx_A")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {nul}")
            self.emit("LOAD dx_A")
            self.emit("STORE dx_rt_p")
            self.etiqueta(pal)
            self.cargar(LInd(g("dx_rt_p")))
            self.emit("STORE dx_rt_m", "palabra actual")
            self.emit("PUSH 56")
            self.emit("STORE dx_rt_n", "desplazamiento del byte")
            self.etiqueta(byte)
            self.emit("LOAD dx_rt_m")
            self.emit("LOAD dx_rt_n")
            self.emit("SHR")
            self.emit("PUSH 255")
            self.emit("AND", "c = (palabra >> k) & 0xFF")
            self.emit(f"JZ {fin}")
            self.emit("OUT")
            self.emit("LOAD dx_rt_n")
            self.emit("PUSH 8")
            self.emit("SUB")
            self.emit("STORE dx_rt_n")
            self.emit(f"JLT {sig}")
            self.emit(f"JMP {byte}")
            self.etiqueta(sig)
            self.emit("LOAD dx_rt_p")
            self.emit("PUSH 8")
            self.emit("ADD")
            self.emit("STORE dx_rt_p")
            self.emit(f"JMP {pal}")
            self.etiqueta(nul)
            self.emit('PRINTS "null"')
            self.etiqueta(fin)
            self.emit("RET")
        if "new" in rt:
            self.rutina("new")
            L.append(";  dx_RT <- bloque de dx_A palabras (primer ajuste en la lista libre; si no,")
            L.append(";  se toma del montículo). Bloque: [tamaño][datos...]; libre: datos[0] = siguiente")
            bus, sig, nuevo, l1, l2, ok, listo = (self.nueva(x) for x in
                                                  ("bus", "sig", "nuevo", "l1", "l2", "ok", "listo"))
            self.emit("PUSH 0")
            self.emit("STORE dx_rt_prev")
            self.emit("LOAD dx_LIBRE")
            self.emit("STORE dx_rt_cur")
            self.etiqueta(bus)
            self.emit("LOAD dx_rt_cur")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {nuevo}")
            self.cargar(LInd(g("dx_rt_cur")))
            self.emit("LOAD dx_A")
            self.emit("SUB", "tamaño - pedido")
            self.emit(f"JLT {sig}")
            self.cargar(LInd(g("dx_rt_cur"), 8))
            self.emit("STORE dx_rt_t", "siguiente libre")
            self.emit("LOAD dx_rt_prev")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JNZ {l1}")
            self.emit("LOAD dx_rt_t")
            self.emit("STORE dx_LIBRE")
            self.emit(f"JMP {l2}")
            self.etiqueta(l1)
            self.emit("LOAD dx_rt_t")
            self.guardar(LInd(g("dx_rt_prev"), 8))
            self.etiqueta(l2)
            self.emit("LOAD dx_rt_cur")
            self.emit("PUSH 8")
            self.emit("ADD")
            self.emit("STORE dx_RT")
            self.emit(f"JMP {listo}")
            self.etiqueta(sig)
            self.emit("LOAD dx_rt_cur")
            self.emit("STORE dx_rt_prev")
            self.cargar(LInd(g("dx_rt_cur"), 8))
            self.emit("STORE dx_rt_cur")
            self.emit(f"JMP {bus}")
            self.etiqueta(nuevo)
            self.emit("LOAD dx_A")
            self.emit("PUSH 1")
            self.emit("ADD")
            self.emit("PUSH 8")
            self.emit("MUL")
            self.emit("STORE dx_rt_t")
            self.emit("LOAD dx_HEAP")
            self.emit("LOAD dx_rt_t")
            self.emit("SUB")
            self.emit("STORE dx_HEAP")
            self.emit("LOAD dx_SPS")
            self.emit("SUB", "HEAP - SPS")
            self.emit(f"JGT {ok}")
            self.emit("JMP dx_err_memoria")
            self.etiqueta(ok)
            self.emit("LOAD dx_A")
            self.guardar(LInd(g("dx_HEAP")))
            self.emit("LOAD dx_HEAP")
            self.emit("PUSH 8")
            self.emit("ADD")
            self.emit("STORE dx_RT")
            self.etiqueta(listo)
            self.emit("LOAD dx_RT")
            self.emit("STORE dx_rt_za")
            self.emit("LOAD dx_A")
            self.emit("STORE dx_rt_zb")
            self.emit("CALL dx_rt_zero", "new devuelve memoria en cero")
            self.emit("RET")
        if "free" in rt:
            self.rutina("free")
            L.append(";  devuelve a la lista libre el bloque de dx_A (free(null) no hace nada)")
            fin = self.nueva("fin")
            self.emit("LOAD dx_A")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {fin}")
            self.emit("LOAD dx_LIBRE")
            self.guardar(LInd(g("dx_A")))
            self.emit("LOAD dx_A")
            self.emit("PUSH 8")
            self.emit("SUB")
            self.emit("STORE dx_LIBRE")
            self.etiqueta(fin)
            self.emit("RET")
        if "zero" in rt:
            self.rutina("zero")
            L.append(";  pone en cero dx_rt_zb palabras desde la dirección dx_rt_za")
            lp, fin = self.nueva("lp"), self.nueva("fin")
            self.etiqueta(lp)
            self.emit("LOAD dx_rt_zb")
            self.emit("PUSH 0")
            self.emit("SUB")
            self.emit(f"JZ {fin}")
            self.emit("PUSH 0")
            self.guardar(LInd(g("dx_rt_za")))
            self.emit("LOAD dx_rt_za")
            self.emit("PUSH 8")
            self.emit("ADD")
            self.emit("STORE dx_rt_za")
            self.emit("LOAD dx_rt_zb")
            self.emit("PUSH 1")
            self.emit("SUB")
            self.emit("STORE dx_rt_zb")
            self.emit(f"JMP {lp}")
            self.etiqueta(fin)
            self.emit("RET")
        mensajes = {
            "indice": "indice fuera de rango",
            "div0": "division entre cero",
            "nulo": "acceso a traves de un puntero null",
            "memoria": "memoria dinamica agotada (new)",
            "pila": "desbordamiento de pila (recursion demasiado profunda)",
        }
        if self.errores_rt:
            rt.add("print_str")
            L.append("")
            L.append(";  errores en tiempo de ejecución: imprimen el mensaje y la línea, y detienen")
            for clase in sorted(self.errores_rt):
                self.etiqueta(f"dx_err_{clase}")
                self.emit(f"PUSH {self.cadena_interna(': ' + mensajes[clase] + chr(10))}")
                self.emit("JMP dx_err_comun")
            self.etiqueta("dx_err_comun")
            self.emit("STORE dx_rt_t")
            self.emit(f"PUSH {self.cadena_interna(chr(10) + '[Error de ejecucion] linea ')}")
            self.emit("STORE dx_A")
            self.emit("CALL dx_rt_print_str")
            self.emit("LOAD dx_ERRL")
            self.emit("STORE dx_A")
            self.emit("CALL dx_rt_print_int")
            self.emit("LOAD dx_rt_t")
            self.emit("STORE dx_A")
            self.emit("CALL dx_rt_print_str")
            self.emit("HALT")

    def cadena_interna(self, texto):
        """Etiqueta de una cadena constante del compilador (mensajes de error)."""
        if texto not in self.sem.cadenas:
            self.sem.cadenas[texto] = f"dx_str_{len(self.sem.cadenas)}"
        self.cadenas_usadas.add(texto)
        return self.sem.cadenas[texto]

    def valor_absoluto(self, x, m, s):
        """m <- |x| ; s <- 1 si x < 0, si no 0 (variables globales)."""
        pos, fin = self.nueva("pos"), self.nueva("abs")
        self.emit(f"LOAD {x}")
        self.emit("PUSH 63")
        self.emit("SHR")
        self.emit(f"STORE {s}")
        self.emit(f"JZ {pos}")
        self.emit("PUSH 0")
        self.emit(f"LOAD {x}")
        self.emit("SUB")
        self.emit(f"STORE {m}")
        self.emit(f"JMP {fin}")
        self.etiqueta(pos)
        self.emit(f"LOAD {x}")
        self.emit(f"STORE {m}")
        self.etiqueta(fin)

    def fmul(self, d, a, b):
        self.emit(f"LOAD {a}")
        self.emit("STORE FA")
        self.emit(f"LOAD {b}")
        self.emit("STORE FB")
        self.emit("PUSH V_FMUL")
        self.emit("INT")
        self.emit("LOAD FR")
        self.emit(f"STORE {d}")

    def digito_en_buffer(self):
        self.emit("LOAD dx_rt_n")
        self.emit("PUSH 8")
        self.emit("MUL")
        self.emit("PUSH dx_rt_buf")
        self.emit("ADD")
        self.emit("STORE dx_rt_p", "p <- buf + 8 n")

    # ================================================================== datos
    def datos(self):
        L = self.lineas
        L.append("")
        L.append("; " + "=" * 70)
        L.append(";  Datos: registros del compilador, variables globales y cadenas")
        L.append("; " + "=" * 70)
        L.append(".EQU dx_BP, 0xFFFF            ; BP del núcleo 0 (base de LOAD_OFF/STORE_OFF)")
        L.append(".VAR dx_FP, dx_SPS, dx_HEAP, dx_LIBRE, dx_PROF, dx_RV, dx_R1, dx_R2")
        L.append(".VAR dx_A, dx_B, dx_RT, dx_ERRL, dx_FX, dx_FX2, dx_FY")
        L.append(".VAR dx_rt_ma, dx_rt_mb, dx_rt_sa, dx_rt_sb, dx_rt_b, dx_rt_e, dx_rt_m, dx_rt_n")
        L.append(".VAR dx_rt_d, dx_rt_p, dx_rt_t, dx_rt_cur, dx_rt_prev, dx_rt_za, dx_rt_zb")
        L.append("dx_rt_buf: .WORD " + ", ".join(["0"] * 21))
        for etq, palabras, desc in self.bloques:
            L.append(f"{etq}: .WORD {', '.join(['0'] * palabras)}    ; marco estático: {desc}")
        for s in self.sem.globales:
            ceros = ", ".join(["0"] * s.tipo.tam)
            L.append(f"{s.etiqueta}: .WORD {ceros}    ; {s.tipo} {s.nombre}")
        for texto, etq in self.sem.cadenas.items():
            if texto not in self.cadenas_usadas:
                continue
            b = bytes(ord(c) if ord(c) < 256 else 63 for c in texto) + b"\0"
            b += b"\0" * (-len(b) % 8)
            palabras = [f"0x{int.from_bytes(b[i:i + 8], 'big'):016X}" for i in range(0, len(b), 8)]
            vista = texto.replace("\n", "\\n").replace(";", ",")
            L.append(f"{etq}: .WORD {', '.join(palabras)}    ; {vista[:40]!r}")

    def cola(self):
        L = self.lineas
        sem = self.sem
        if sem.usa_fpu:
            try:
                rel = os.path.relpath(self.ruta_asm, os.path.dirname(os.path.abspath(self.ruta_salida)))
            except ValueError:          # Windows: salida en otra unidad
                rel = os.path.abspath(self.ruta_asm)
            rel = rel.replace("\\", "/")
            L.append("")
            L.append("; " + "=" * 70)
            L.append(";  Librerías de la máquina DUOS (a partir de aquí CALL es la macro por vector)")
            L.append("; " + "=" * 70)
            L.append(f'.INCLUDE "{rel}/{"mate.inc" if sem.usa_mate else "macros.inc"}"')
            self.etiqueta("dx_arranque")
            self.emit("MATE_INSTALL" if sem.usa_mate else "FPU_INSTALL")
            self.emit("SET FPREC, 6", "decimales al imprimir un float")
            self.emit("JMP dx_inicio")
            if "floor" in self.envoltorios:
                self.etiqueta("dx_rt_floor")
                self.emit("FFLOORV dx_FY, dx_FX")
                self.emit("RET")
            if "fpow" in self.envoltorios:
                self.etiqueta("dx_rt_fpow")
                self.emit("FPOTV dx_FY, dx_FX, dx_FX2")
                self.emit("RET")
            if sem.usa_mate:
                self.emit("MATE_RUTINAS")
            L.append(f'.INCLUDE "{rel}/fpu.asm"')
        L.append("")
        self.etiqueta("dx_fin_programa")
        L.append(";  aquí empieza la pila de marcos (crece hacia arriba); el montículo baja desde 0xF000")
