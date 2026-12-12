"""
duoxc.py - Compilador del lenguaje DUOXC para la máquina DUOX/DUOS (Taller #02).

Cadena completa del SPL:

   fuente .dx --[preprocesador pp, opcional]--> análisis léxico (PLY lex)
      --> análisis sintáctico LALR(1) con acciones semánticas (PLY yacc) --> AST
      --> análisis semántico (tabla de símbolos, tipos, marcos)
      --> generación de código ensamblador DUOX (.asm)
      --> ensamblador del proyecto (.hex, .lst) --> cargador en 0x1000 --> emulador

Uso:
    python3 duoxc.py programa.dx                 compila: programa.asm, .hex y .lst
    python3 duoxc.py programa.dx -r              compila y ejecuta en el emulador DUOS
    python3 duoxc.py programa.dx -r --entrada "5 3.5"   valores para input()
    python3 duoxc.py programa.dx -o dir/salida.asm

Opciones de diagnóstico:
    --tokens     lista los tokens (análisis léxico)
    --ast        muestra el árbol de sintaxis abstracta decorado con tipos
    --tabla      muestra la tabla de símbolos y los marcos de activación
    --pp         pasa primero el fuente por el preprocesador (preprocesador/pp)
    --gramatica  escribe parser.out (tabla LALR de PLY) junto al compilador
    -q           silencioso: solo la salida del programa

Códigos de salida: 0 bien, 1 error léxico/sintáctico, 2 error semántico,
3 error de ensamblado, 4 error en ejecución (HALT por error).
"""
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
ENS = os.path.join(RAIZ, "03_ensamblador")
CARG = os.path.join(RAIZ, "04_cargador")
EMU = os.path.join(RAIZ, "05_emulador_duos")
ASM = os.path.join(ENS, "asm")
sys.path.insert(0, AQUI)
sys.path.insert(0, ENS)
sys.path.insert(0, CARG)
sys.path.insert(0, EMU)

import arbol  # noqa: E402
from lexico import listar_tokens  # noqa: E402
from sintactico import SintacticoDUOXC  # noqa: E402
from semantico import AnalizadorSemantico, float_a_bits  # noqa: E402
from generador import Generador, PUERTO_INT, PUERTO_FLOAT, PUERTO_CHAR  # noqa: E402


class ErrorCompilacion(Exception):
    def __init__(self, mensajes, codigo):
        super().__init__("\n".join(mensajes))
        self.mensajes = mensajes
        self.codigo = codigo


def compilar(texto, ruta_asm, ver_ast=False, ver_tabla=False, gramatica=False, log=print):
    """Compila el texto fuente y escribe el .asm. Devuelve (sem, avisos)."""
    errores, avisos = [], []
    parser = SintacticoDUOXC(errores, depurar=gramatica)
    prog = parser.analizar(texto)
    if errores or prog is None:
        raise ErrorCompilacion(errores or ["error sintáctico"], 1)
    sem = AnalizadorSemantico(errores, avisos)
    sem.analizar(prog)
    for a in avisos:
        log(a)
    if ver_ast:
        log("\n".join(arbol.volcar(prog)))
    if errores:
        if ver_tabla:
            log(tabla_simbolos(sem))
        raise ErrorCompilacion(errores, 2)
    gen = Generador(sem, ruta_asm, texto.splitlines(), ASM)
    codigo = gen.generar(prog)
    if ver_tabla:
        log(tabla_simbolos(sem, gen.recursivas))
    with open(ruta_asm, "w", encoding="utf-8") as f:
        f.write(codigo)
    return sem, avisos


def tabla_simbolos(sem, recursivas=None):
    filas = ["", "TABLA DE SÍMBOLOS", "=" * 72]
    if sem.structs:
        filas.append("Tipos (struct):")
        for t in sem.structs.values():
            campos = ", ".join(f"{n}: {ct} @{8 * off}" for n, (ct, off) in t.campos.items())
            filas.append(f"  {t.nombre:<16} {t.tam} palabra(s)  {{ {campos} }}")
    if sem.constantes:
        filas.append("Constantes:")
        for c in sem.constantes.values():
            filas.append(f"  {c.nombre:<24} {c.tipo} = {c.valor}")
    if sem.globales:
        filas.append("Variables globales:")
        for s in sem.globales:
            filas.append(f"  {s.nombre:<16} {str(s.tipo):<22} etiqueta {s.etiqueta}")
    filas.append("Funciones:")
    for f in sem.funciones.values():
        info = f.nodo.info
        if recursivas is None:
            marco = ""
        elif f.nombre in recursivas:
            marco = "   marco en la pila (recursiva)"
        else:
            marco = f"   marco estático dx_m_{f.nombre}"
        filas.append(f"  {f.nodo.clase} {f.nombre}({', '.join(str(t) for t in f.params)})"
                     f" : {f.tipo}   [{f.etiqueta}]{marco}")
        for s in info.params + info.locales:
            ref = " (por referencia)" if s.por_ref else ""
            filas.append(f"      {s.clase:<6} {s.nombre:<14} {str(s.tipo):<22} marco+{8 * s.slot}{ref}")
    return "\n".join(filas)


def tamano_imagen(ruta_asm):
    """Dirección final del programa según el paso 1 del ensamblador (o None)."""
    from ensamblador import Ensamblador
    try:
        ens = Ensamblador()
        ens.incluidos.add(os.path.abspath(ruta_asm))
        ens._paso1(ens._expandir(ens._leer(ruta_asm)))
        return ens.fin
    except Exception:
        return None


def preprocesar(ruta, texto):
    pp_dir = os.path.join(RAIZ, "01_preprocesador")
    pp = os.path.join(pp_dir, "pp")
    if not os.path.exists(pp):
        r = subprocess.run(["make", "-C", pp_dir],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(pp):
            raise ErrorCompilacion(["no se pudo construir el preprocesador (requiere flex y gcc)"], 1)
    r = subprocess.run([pp, "-I", os.path.dirname(os.path.abspath(ruta)), ruta],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise ErrorCompilacion(["[preprocesador] " + r.stderr.strip()], 1)
    return r.stdout


# ================================================================ ejecución
class Entrada(dict):
    """Puertos de E/S del emulador. Los puertos 0xD0 (int), 0xD1 (float) y 0xD2
    (char) entregan, en cada IN_PORT, el siguiente valor de la entrada del
    programa (--entrada o teclado). No se modifica el emulador: solo se le
    asigna este diccionario como emu.puertos."""

    def __init__(self, valores, volcar):
        super().__init__()
        self.valores = list(valores)
        self.volcar = volcar

    def _siguiente(self):
        if not self.valores:
            self.volcar()
            try:
                linea = input()
            except EOFError:
                linea = ""
            self.valores.extend(linea.split() or ["0"])
        return self.valores.pop(0)

    def get(self, puerto, defecto=0):
        if puerto in (PUERTO_INT, PUERTO_FLOAT, PUERTO_CHAR):
            tok = self._siguiente()
            try:
                if puerto == PUERTO_FLOAT:
                    return float_a_bits(float(tok))
                if puerto == PUERTO_CHAR:
                    return ord(tok[0])
                return int(tok, 0) & ((1 << 64) - 1)
            except ValueError:
                print(f"\n[entrada] '{tok}' no es un número válido; se usa 0", file=sys.stderr)
                return 0
        return super().get(puerto, defecto)


def ejecutar(codigo, entradas, log=print, max_pasos=200_000_000):
    from ejecutar import nueva_maquina
    emu = nueva_maquina(bytes(codigo))
    mostrado = [0]

    def volcar():
        nuevo = emu.salida[mostrado[0]:]
        if nuevo:
            sys.stdout.write(nuevo)
            sys.stdout.flush()
            mostrado[0] = len(emu.salida)

    emu.puertos = Entrada(entradas, volcar)
    t0 = time.time()
    pasos = 0
    paso = emu.paso
    while pasos < max_pasos and paso():
        pasos += 1
        if pasos % 200_000 == 0:
            volcar()
    volcar()
    if emu.salida and not emu.salida.endswith("\n"):
        print()
    if pasos >= max_pasos:
        log(f"[DUOS] se detuvo tras {pasos:,} instrucciones sin llegar a HALT")
    else:
        log(f"[DUOS] HALT tras {pasos + 1:,} instrucciones en {time.time() - t0:.1f} s")
    return emu


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    banderas = {a for a in argv if a.startswith("-")}
    args, i = [], 0
    salida = None
    entrada = []
    while i < len(argv):
        a = argv[i]
        if a == "-o":
            salida = argv[i + 1]
            i += 2
            continue
        if a == "--entrada":
            entrada = argv[i + 1].split()
            i += 2
            continue
        if not a.startswith("-"):
            args.append(a)
        i += 1
    if not args:
        print("falta el archivo fuente .dx")
        return 1
    fuente = args[0]
    silencio = "-q" in banderas

    def log(m):
        if not silencio:
            print(m)

    def err(m):
        print(m, file=sys.stderr if silencio else sys.stdout)

    with open(fuente, encoding="utf-8") as f:
        texto = f.read()
    if salida is None:
        salida = os.path.splitext(fuente)[0] + ".asm"
    try:
        if "--pp" in banderas:
            texto = preprocesar(fuente, texto)
        if "--tokens" in banderas:
            toks, errs = listar_tokens(texto)
            for t, v, ln in toks:
                log(f"  l.{ln:<4} {t:<14} {v!r}")
            log(f"  {len(toks)} tokens, {len(errs)} errores léxicos")
        sem, avisos = compilar(texto, salida, "--ast" in banderas, "--tabla" in banderas,
                               "--gramatica" in banderas, log=err)
    except ErrorCompilacion as e:
        for m in e.mensajes:
            err(m)
        err(f"[duoxc] compilación fallida: {len(e.mensajes)} error(es)")
        return e.codigo
    log(f"[duoxc] {fuente} -> {salida}")

    from ensamblador import ensamblar_archivo, a_hex, ErrorEnsamblador
    try:
        codigo, _sim, ens = ensamblar_archivo(salida)
    except ErrorEnsamblador as e:
        fin = tamano_imagen(salida)
        if fin is not None and fin > 0xF000:
            err(f"[duoxc] el programa generado ocupa {fin - 0x1000} bytes (hasta 0x{fin:04X}) y "
                "no cabe en la zona de programa de la máquina (0x1000-0xEFFF); simplifíquelo "
                "o reduzca los arreglos globales")
        else:
            err(f"[ensamblador] {e}")
        return 3
    raiz = os.path.splitext(salida)[0]
    with open(raiz + ".hex", "w") as f:
        f.write(a_hex(codigo))
    with open(raiz + ".lst", "w", encoding="utf-8") as f:
        f.write(ens.listado(codigo) + "\n")
    fin = 0x1000 + len(codigo)
    log(f"[ensamblador] {len(codigo)} bytes en 0x1000-0x{fin - 1:04X} -> "
        f"{os.path.basename(raiz)}.hex / .lst  (pila de marcos y montículo: "
        f"{0xF000 - fin} bytes libres)")
    if "-r" in banderas or "--ejecutar" in banderas:
        log("=" * 72)
        emu = ejecutar(codigo, entrada, log=log)
        if "[Error de ejecucion]" in emu.salida:
            return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
