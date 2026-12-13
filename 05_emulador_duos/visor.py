"""
Visor de la máquina DUOS en Tkinter: muestra cómo cambia el estado interno
mientras corre un programa (Taller: "ver la máquina por dentro").

    ┌ barra: Paso (F10) · Ejecutar/Pausa (F5) · Hasta HALT · Reiniciar · Interrupción
    ├ listado del programa ──────────────┐ registros PC IR TOS NOS SP BP
    │ (la fila amarilla es la próxima     │ banderas del PSW y núcleo
    │  instrucción; las grises son código │ última instrucción y su efecto
    │  de bibliotecas precompiladas;      │ pila en memoria (desde SP)
    │  doble clic = punto de parada)      │ variables del programa
    └─────────────────────────────────────┴ consola de la máquina

Cada vez que se ejecuta una instrucción se resaltan en amarillo los
registros, banderas, palabras de la pila y variables que cambiaron, y se
describe el efecto ("TOS 0x0 → 0x5", "MEM[x] ...", "salto a ...").

Uso:
    python3 ejecutar.py asm/heron.asm --visor
    python3 visor.py asm/heron.asm          (lo mismo)
"""
from __future__ import annotations

import os
import struct
import sys
import tkinter as tk
from tkinter import messagebox, ttk

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
for _d in (AQUI, os.path.join(RAIZ, "03_ensamblador"), os.path.join(RAIZ, "04_cargador")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from config import Global                      # noqa: E402
import monticulo                                # noqa: E402
from ensamblador import BASE, ISA              # noqa: E402
from ejecutar import nueva_maquina             # noqa: E402

MASK64 = (1 << 64) - 1
AMARILLO = "#fff2a8"
FUENTE = ("TkFixedFont", 10)
FUENTE_B = ("TkFixedFont", 10, "bold")

# opcode -> (mnemónico, tamaño, tipo de operando)
OPCODES = {}
for _m, (_op, _tam, _tipo) in ISA.items():
    if _m != "LDI":
        OPCODES[_op] = (_m, _tam, _tipo)


def desensamblar(codigo: bytes, base: int = BASE) -> list:
    """Filas del listado a partir de código sin fuente (un .hex). Los datos
    se ven como instrucciones: no hay forma de distinguirlos sin el .asm."""
    filas, i = [], 0
    while i < len(codigo):
        op = codigo[i]
        if op in OPCODES:
            m, tam, tipo = OPCODES[op]
            if i + tam > len(codigo):
                tam, txt = len(codigo) - i, f".BYTE 0x{op:02X}"
            elif tipo == "bloque":
                a = int.from_bytes(codigo[i + 1:i + 9], "big")
                b = int.from_bytes(codigo[i + 9:i + 17], "big")
                txt = f"{m} 0x{a:04X}, 0x{b:04X}"
            elif tipo:
                txt = f"{m} 0x{int.from_bytes(codigo[i + 1:i + 9], 'big'):X}"
            else:
                txt = m
        else:
            tam, txt = 1, f".BYTE 0x{op:02X}"
        filas.append(dict(dir=base + i, bytes=bytes(codigo[i:i + tam]), texto=txt,
                          origen="", nivel=0, biblioteca=None))
        i += tam
    return filas


def _con_signo(v: int) -> int:
    v &= MASK64
    return v - (1 << 64) if v >> 63 else v


def _como_double(v: int) -> str:
    try:
        return f"{struct.unpack('>d', (v & MASK64).to_bytes(8, 'big'))[0]:.15g}"
    except (OverflowError, struct.error):
        return "-"


class Visor:
    REGISTROS = ("PC", "IR", "TOS", "NOS", "SP", "BP")
    BANDERAS = ("C", "Z", "N", "V", "I", "LOCK")

    def __init__(self, raiz: tk.Tk, codigo: bytes, ens=None, titulo: str = "programa"):
        self.raiz, self.codigo, self.ens = raiz, bytes(codigo), ens
        raiz.title(f"Máquina DUOS — {titulo}")
        raiz.geometry("1340x820")
        raiz.minsize(1100, 680)

        if ens is not None:
            self.filas = sorted(ens.filas(self.codigo), key=lambda f: f["dir"])
            self.etq = ens.etiquetas()
            tabla = ens.tabla_simbolos()
            self.simbolos = {n: v for n, v, _c, _o in tabla}
            self.variables = [(n, v, c) for n, v, c, _o in tabla if c == "dato"]
        else:
            self.filas = desensamblar(self.codigo)
            self.etq, self.variables, self.simbolos = {}, [], {}
        self.texto_dir = {f["dir"]: f["texto"] for f in self.filas}
        self.nombre_dir = {v: n for n, v, _c in self.variables}
        for d, n in self.etq.items():
            self.nombre_dir.setdefault(d, n)

        self.paradas: set = set()
        self.corriendo = False
        self.heap_sig = None
        self.heap_bloques = []
        self.heap_errores = []
        self._construir()
        self.reiniciar()

    # ------------------------------------------------------------ interfaz
    def _construir(self):
        estilo = ttk.Style(self.raiz)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("Treeview", font=FUENTE, rowheight=19)
        estilo.configure("Treeview.Heading", font=("TkDefaultFont", 9, "bold"))

        barra = ttk.Frame(self.raiz, padding=(6, 4))
        barra.pack(side=tk.TOP, fill=tk.X)
        ttk.Button(barra, text="Paso (F10)", command=self.paso).pack(side=tk.LEFT)
        self.b_correr = ttk.Button(barra, text="Ejecutar (F5)", command=self.alternar)
        self.b_correr.pack(side=tk.LEFT, padx=4)
        ttk.Button(barra, text="Hasta HALT", command=self.hasta_halt).pack(side=tk.LEFT)
        ttk.Button(barra, text="Reiniciar", command=self.reiniciar).pack(side=tk.LEFT, padx=4)
        ttk.Button(barra, text="Interrupción de teclado",
                   command=self.interrumpir).pack(side=tk.LEFT)
        ttk.Label(barra, text="   instrucciones por refresco:").pack(side=tk.LEFT)
        self.velocidad = tk.IntVar(value=1)
        ttk.Scale(barra, from_=1, to=2000, variable=self.velocidad, length=180,
                  command=lambda _v: self.l_vel.config(text=str(self.velocidad.get()))
                  ).pack(side=tk.LEFT, padx=4)
        self.l_vel = ttk.Label(barra, text="1", width=5)
        self.l_vel.pack(side=tk.LEFT)
        self.estado = ttk.Label(barra, text="", font=FUENTE_B)
        self.estado.pack(side=tk.RIGHT)

        cuerpo = ttk.PanedWindow(self.raiz, orient=tk.HORIZONTAL)
        cuerpo.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        # --- listado
        izq = ttk.Frame(cuerpo)
        cuerpo.add(izq, weight=3)
        ttk.Label(izq, text="Programa en memoria  (doble clic: punto de parada · gris: "
                            "biblioteca precompilada)").pack(anchor=tk.W)
        cols = ("dir", "bytes", "instr", "origen")
        self.lista = ttk.Treeview(izq, columns=cols, show="headings", selectmode="browse")
        for c, t, w in (("dir", "Dir", 48), ("bytes", "Bytes", 190),
                        ("instr", "Instrucción", 230), ("origen", "Origen", 145)):
            self.lista.heading(c, text=t, anchor=tk.W)
            self.lista.column(c, width=w, anchor=tk.W, stretch=(c == "instr"))
        sb = ttk.Scrollbar(izq, orient=tk.VERTICAL, command=self.lista.yview)
        self.lista.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.lista.pack(fill=tk.BOTH, expand=True)
        self.lista.tag_configure("pc", background="#ffd54f")
        self.lista.tag_configure("etq", foreground="#1a5fb4", font=FUENTE_B)
        self.lista.tag_configure("lib", foreground="#777777")
        self.lista.tag_configure("parada", background="#f6b0b0")
        self.lista.bind("<Double-1>", self._alternar_parada)
        self.iid_dir = {}
        lib_actual = None
        for k, f in enumerate(self.filas):
            if f["biblioteca"] != lib_actual:
                lib_actual = f["biblioteca"]
                if lib_actual:
                    self.lista.insert("", tk.END, values=("", "", f"; ── biblioteca precompilada "
                                      f"{lib_actual}.lib ──", ""), tags=("lib",))
            if f["dir"] in self.etq:
                self.lista.insert("", tk.END, values=("", "", self.etq[f["dir"]] + ":", ""),
                                  tags=("etq",))
            iid = f"f{k}"
            self.iid_dir.setdefault(f["dir"], iid)
            self.lista.insert("", tk.END, iid=iid, values=(
                f"{f['dir']:04X}", f["bytes"][:9].hex(" ").upper() + (" …" if len(f["bytes"]) > 9 else ""),
                "  " * f["nivel"] + f["texto"], f["origen"]),
                tags=("lib",) if f["biblioteca"] else ())

        # --- panel de estado
        der = ttk.Frame(cuerpo)
        cuerpo.add(der, weight=2)

        reg = ttk.LabelFrame(der, text="Registros del núcleo en curso", padding=6)
        reg.pack(fill=tk.X)
        self.l_reg = {}
        for k, r in enumerate(self.REGISTROS):
            ttk.Label(reg, text=r, font=FUENTE_B, width=4).grid(row=k, column=0, sticky=tk.W)
            lbl = tk.Label(reg, text="", font=FUENTE, anchor=tk.W, width=58, bg="white",
                           relief=tk.GROOVE, padx=4)
            lbl.grid(row=k, column=1, sticky=tk.W, pady=1)
            self.l_reg[r] = lbl

        psw = ttk.LabelFrame(der, text="PSW (banderas) y núcleos", padding=6)
        psw.pack(fill=tk.X, pady=(6, 0))
        self.l_flag = {}
        for k, b in enumerate(self.BANDERAS):
            lbl = tk.Label(psw, text="", font=FUENTE_B, width=7, relief=tk.GROOVE, bg="white")
            lbl.grid(row=0, column=k, padx=2)
            self.l_flag[b] = lbl
        self.l_nucleo = ttk.Label(psw, text="", font=FUENTE)
        self.l_nucleo.grid(row=1, column=0, columnspan=6, sticky=tk.W, pady=(4, 0))

        ult = ttk.LabelFrame(der, text="Última instrucción ejecutada y su efecto", padding=6)
        ult.pack(fill=tk.X, pady=(6, 0))
        self.t_efecto = tk.Text(ult, height=5, font=FUENTE, wrap=tk.WORD, bg="#fbfbf4",
                                relief=tk.FLAT)
        self.t_efecto.pack(fill=tk.X)

        cuaderno = ttk.Notebook(der)
        cuaderno.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # --- pestaña: pila y variables
        abajo = ttk.Frame(cuaderno)
        cuaderno.add(abajo, text="Pila y variables")
        pil = ttk.LabelFrame(abajo, text="Pila en memoria (desde SP)", padding=4)
        pil.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.pila = ttk.Treeview(pil, columns=("dir", "valor"), show="headings", height=8)
        self.pila.heading("dir", text="Dir", anchor=tk.W)
        self.pila.heading("valor", text="Palabra", anchor=tk.W)
        self.pila.column("dir", width=80, anchor=tk.W)
        self.pila.column("valor", width=170, anchor=tk.W)
        self.pila.tag_configure("cambio", background=AMARILLO)
        self.pila.pack(fill=tk.BOTH, expand=True)

        var = ttk.LabelFrame(abajo, text="Variables del programa", padding=4)
        var.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))
        self.vars = ttk.Treeview(var, columns=("nombre", "dir", "ent", "dbl"),
                                 show="headings", height=8)
        for c, t, w in (("nombre", "Nombre", 70), ("dir", "Dir", 44),
                        ("ent", "Entero", 165), ("dbl", "Como double", 105)):
            self.vars.heading(c, text=t, anchor=tk.W)
            self.vars.column(c, width=w, anchor=tk.W)
        sbv = ttk.Scrollbar(var, orient=tk.VERTICAL, command=self.vars.yview)
        self.vars.configure(yscrollcommand=sbv.set)
        sbv.pack(side=tk.RIGHT, fill=tk.Y)
        self.vars.tag_configure("cambio", background=AMARILLO)
        self.vars.pack(fill=tk.BOTH, expand=True)
        for n, v, _c in self.variables:
            self.vars.insert("", tk.END, iid=f"v{v}", values=(n, f"{v:04X}", "", ""))

        # --- pestaña: montículo
        tab_heap = ttk.Frame(cuaderno)
        cuaderno.add(tab_heap, text="Montículo (heap)")
        self.heap_resumen = ttk.Label(tab_heap, text="", font=FUENTE_B, anchor=tk.W,
                                      justify=tk.LEFT)
        self.heap_resumen.pack(fill=tk.X, padx=4, pady=(4, 2))
        self.heap_canvas = tk.Canvas(tab_heap, height=92, bg="#f7f7f7",
                                     highlightthickness=0)
        self.heap_canvas.pack(fill=tk.X, padx=4)
        self.heap_canvas.bind("<Configure>", lambda _e: self._dibujar_monticulo())
        self.heap_nota = ttk.Label(tab_heap, text="", font=FUENTE, foreground="#555555",
                                   anchor=tk.W)
        self.heap_nota.pack(fill=tk.X, padx=4, pady=(2, 2))
        cols_h = ("dir", "fin", "estado", "palabras", "bytes", "payload", "next", "prev")
        self.heap_tabla = ttk.Treeview(tab_heap, columns=cols_h, show="headings", height=7)
        for c, t, w in (("dir", "Dir", 58), ("fin", "Fin", 58), ("estado", "Estado", 62),
                        ("palabras", "Pal.", 42), ("bytes", "Bytes", 48),
                        ("payload", "Payload", 58), ("next", "Next libre", 62),
                        ("prev", "Prev libre", 62)):
            self.heap_tabla.heading(c, text=t, anchor=tk.W)
            self.heap_tabla.column(c, width=w, anchor=tk.W, stretch=(c == "estado"))
        sbh = ttk.Scrollbar(tab_heap, orient=tk.VERTICAL, command=self.heap_tabla.yview)
        self.heap_tabla.configure(yscrollcommand=sbh.set)
        sbh.pack(side=tk.RIGHT, fill=tk.Y)
        self.heap_tabla.pack(fill=tk.BOTH, expand=True, padx=(4, 0), pady=(0, 4))
        self.heap_tabla.tag_configure("ocupado", background="#ffe0e0")
        self.heap_tabla.tag_configure("libre", background="#dcf5dc")
        self.heap_tabla.tag_configure("ultimo", background=AMARILLO)

        con = ttk.LabelFrame(der, text="Consola de la máquina (OUT)", padding=4)
        con.pack(fill=tk.BOTH, expand=False, pady=(6, 0))
        self.consola = tk.Text(con, height=7, font=FUENTE, bg="#101418", fg="#d8f5d0",
                               insertbackground="white")
        self.consola.pack(fill=tk.BOTH, expand=True)

        self.raiz.bind("<F10>", lambda _e: self.paso())
        self.raiz.bind("<F5>", lambda _e: self.alternar())

    # ---------------------------------------------------------- máquina
    def _capturar(self, *args, **_kw):
        """Recibe los print del emulador: solo guarda los errores de hardware."""
        if args and isinstance(args[0], str) and "Error" in args[0]:
            self.errores.append(args[0].strip())

    def reiniciar(self):
        self.corriendo = False
        self.b_correr.config(text="Ejecutar (F5)")
        self.errores = []
        self.emu = nueva_maquina(self.codigo, silencio=True, destino=self._capturar)
        self.pasos = 0
        self.terminado = False
        self._motivo = None
        self.heap_sig = None
        self.heap_bloques = []
        self.antes = self._foto()
        self._efecto("Máquina reiniciada: mini-SO cargado y programa en "
                     f"0x{Global.PROGRAMA_BASE:04X}. Pulse Paso (F10) o Ejecutar (F5).")
        self.consola.delete("1.0", tk.END)
        self._refrescar(self.antes)

    def _foto(self) -> dict:
        e = self.emu
        return dict(PC=e.PC, TOS=e.TOS & MASK64, NOS=e.NOS & MASK64, SP=e.SP, BP=e.BP,
                    PSW=dict(e.PSW), nucleo=e._nucleo, halt=e.halt)

    def _un_paso(self) -> bool:
        return self.emu.paso()

    def paso(self, detallado: bool = True) -> bool:
        """Ejecuta una instrucción. Devuelve False si la máquina se detuvo."""
        e = self.emu
        self._motivo = None
        if self.terminado:
            self._detener("La máquina está detenida (HALT). Use Reiniciar.")
            return False
        antes = self._foto()
        pc, ir = e.PC, e.ram[e.PC] if 0 <= e.PC < Global.RAM_SIZE else 0
        ram = bytes(e.ram) if detallado else None
        vals = self._leer_variables() if detallado else None
        salida_antes = e.salida
        vivo = self._un_paso()
        self.pasos += 1
        if detallado:
            self._describir(pc, ir, antes, ram, salida_antes)
            self._refrescar(antes, vals)
        if self.errores:
            self.terminado = True
            self._detener("Error de hardware: " + self.errores[-1])
            if not detallado:
                self._refrescar(antes)
            return False
        if not vivo:
            self.terminado = True
            self._detener(f"HALT tras {self.pasos:,} instrucciones.")
            if not detallado:
                self._describir(pc, ir, antes, None, salida_antes)
                self._refrescar(antes)
            return False
        return True

    def _detener(self, motivo: str):
        self._motivo = motivo
        self.corriendo = False
        self.b_correr.config(text="Ejecutar (F5)")
        self.estado.config(text=motivo)

    def alternar(self):
        if self.corriendo:
            self._detener(f"Pausa tras {self.pasos:,} instrucciones.")
            return
        self.corriendo = True
        self.b_correr.config(text="Pausa (F5)")
        self._tick()

    def _tick(self):
        """Ejecuta un tramo de instrucciones y se vuelve a programar. Un punto
        de parada detiene la máquina ANTES de ejecutar esa instrucción."""
        if not self.corriendo:
            return
        n = max(1, int(self.velocidad.get()))
        for k in range(n):
            ultimo = k == n - 1
            if not self.paso(detallado=ultimo):
                return
            if self.emu.PC in self.paradas:
                self._detener(f"Punto de parada en 0x{self.emu.PC:04X}.")
                if not ultimo:
                    self._refrescar(self._foto())
                return
        self.raiz.after(60 if n == 1 else 1, self._tick)

    def hasta_halt(self):
        """Corre a toda velocidad (refrescando de vez en cuando) hasta HALT o
        hasta un punto de parada."""
        self.corriendo = True
        self.b_correr.config(text="Pausa (F5)")

        def tramo():
            if not self.corriendo:
                return
            for _ in range(20000):
                if not self.paso(detallado=False):
                    return
                if self.emu.PC in self.paradas:
                    self._detener(f"Punto de parada en 0x{self.emu.PC:04X}.")
                    self._refrescar(self._foto())
                    return
            self._refrescar(self._foto())
            self.raiz.after(1, tramo)
        tramo()

    def interrumpir(self):
        self.emu.interrupt_pending = True
        self.estado.config(text="Interrupción pendiente: se atiende en el próximo ciclo "
                                "si PSW.I = 1.")

    def _alternar_parada(self, _ev):
        iid = self.lista.focus()
        if not iid.startswith("f"):
            return
        d = self.filas[int(iid[1:])]["dir"]
        tags = set(self.lista.item(iid, "tags"))
        if d in self.paradas:
            self.paradas.discard(d)
            tags.discard("parada")
        else:
            self.paradas.add(d)
            tags.add("parada")
        self.lista.item(iid, tags=tuple(tags))

    # ------------------------------------------------------------ vista
    def _nombre(self, d: int) -> str:
        n = self.nombre_dir.get(d)
        return f" ({n})" if n else ""

    def _describir(self, pc: int, ir: int, antes: dict, ram_antes, salida_antes: str = ""):
        e = self.emu
        m = OPCODES.get(ir, (f"?? 0x{ir:02X}", 1, None))
        instr = self.texto_dir.get(pc, m[0])
        lineas = [f"[{self.pasos:,}] 0x{pc:04X}  {instr}   (opcode 0x{ir:02X}, núcleo "
                  f"{antes['nucleo']})"]
        cambios = []
        for r in ("TOS", "NOS", "SP", "BP"):
            a, d = antes[r], (getattr(e, r) & MASK64 if r in ("TOS", "NOS") else getattr(e, r))
            if a != d and e._nucleo == antes["nucleo"]:
                cambios.append(f"{r} 0x{a:X} → 0x{d:X}")
        for b in self.BANDERAS:
            a, d = antes["PSW"].get(b, 0), e.PSW.get(b, 0)
            if a != d and e._nucleo == antes["nucleo"]:
                cambios.append(f"{b} {a}→{d}")
        if ram_antes is not None:
            for a0 in self._palabras_escritas(ram_antes, pc, ir)[:4]:
                v_ant = int.from_bytes(ram_antes[a0:a0 + 8], "big")
                v_nue = int.from_bytes(e.ram[a0:a0 + 8], "big")
                cambios.append(f"MEM[0x{a0:04X}{self._nombre(a0)}] 0x{v_ant:X} → 0x{v_nue:X}")
        sig = pc + m[1]
        if e._nucleo == antes["nucleo"] and e.PC != sig and not e.halt:
            cambios.append(f"salto a 0x{e.PC:04X}{self._nombre(e.PC)}")
        if e._nucleo != antes["nucleo"]:
            cambios.append(f"cambio al núcleo {e._nucleo}")
        if len(e.salida) > len(salida_antes):
            cambios.append(f"consola += {e.salida[len(salida_antes):]!r}")
        if e.halt and ir == 0x27:
            cambios.append("HALT: el núcleo se detiene")
        lineas.append("; ".join(cambios) if cambios else "sin cambios visibles en registros "
                                                         "ni memoria")
        self._efecto("\n".join(lineas))

    def _palabras_escritas(self, ram_antes, pc: int, ir: int) -> list:
        """Direcciones de las palabras de 64 bits que cambió la instrucción.
        Una escritura en A cambia algunos bytes de [A, A+8): de los bytes
        cambiados (primero F, último L) se deduce A en [L-7, F], prefiriendo
        el operando de STORE, una variable conocida o el SP."""
        nueva, e = self.emu.ram, self.emu
        if ir == 0x15:                                   # STORE dir: se conoce A
            candidatos = [int.from_bytes(ram_antes[pc + 1:pc + 9], "big")]
        else:
            candidatos = []
        conocidas = (set(candidatos) | set(self.nombre_dir) | {e.BP}
                     | {e.SP + 8 * j for j in range(4)})       # palabras recién apiladas
        grupos, k, n = [], 0, len(nueva)
        while k < n and len(grupos) < 8:
            if nueva[k] != ram_antes[k]:
                f = ultimo = k
                while k < n and k - ultimo < 8:
                    if nueva[k] != ram_antes[k]:
                        ultimo = k
                    if k - f >= 7:
                        break
                    k += 1
                grupos.append((f, ultimo))
            k += 1
        salida = []
        for f, ultimo in grupos:
            a = next((c for c in sorted(conocidas) if ultimo - 7 <= c <= f), f)
            if a not in salida:
                salida.append(a)
        return salida

    def _efecto(self, txt: str):
        self.t_efecto.delete("1.0", tk.END)
        self.t_efecto.insert("1.0", txt)

    def _leer_variables(self) -> dict:
        ram = self.emu.ram
        return {d: int.from_bytes(ram[d:d + 8], "big") for _n, d, _c in self.variables}

    # --------------------------------------------------------- montículo
    def _simbolo(self, nombre: str) -> int | None:
        return self.simbolos.get(nombre)

    def _actualizar_monticulo(self):
        """Lee el estado del heap desde la RAM y refresca la pestaña."""
        base = self._simbolo("dx_MM_BASE")
        if base is None:
            self.heap_resumen.config(text="Este programa no usa el gestor de memoria "
                                         "(dx_mm_malloc / dx_mm_free).")
            self.heap_nota.config(text="Compile un programa que use malloc/free.")
            self.heap_tabla.delete(*self.heap_tabla.get_children())
            self.heap_canvas.delete("all")
            self.heap_canvas.create_text(10, 20, anchor=tk.W,
                                         text="sin montículo", fill="#777777")
            self.heap_sig = None
            return

        base = int.from_bytes(self.emu.ram[base:base + 8], "big")
        libre = self.emu.leer_mem(self._simbolo("dx_MM_LIBRE"))
        op = self.emu.leer_mem(self._simbolo("dx_MM_OP")) if self._simbolo("dx_MM_OP") else 0
        op_dir = self.emu.leer_mem(self._simbolo("dx_MM_OP_DIR")) if self._simbolo("dx_MM_OP_DIR") else 0
        op_pal = self.emu.leer_mem(self._simbolo("dx_MM_OP_PAL")) if self._simbolo("dx_MM_OP_PAL") else 0
        bloques, errores = monticulo.analizar(self.emu.ram, base)
        firma = (base, libre, op, op_dir, op_pal,
                 tuple((b.dir, b.header) for b in bloques), tuple(errores))
        if firma == self.heap_sig:
            return
        self.heap_sig = firma
        self.heap_bloques, self.heap_errores = bloques, errores

        est = monticulo.resumen(bloques)
        texto_op = {1: "malloc", 2: "free"}.get(op, "-")
        if op_dir:
            texto_op += f"  bloque 0x{op_dir:04X} ({op_pal} palabra(s))"
        self.heap_resumen.config(
            text=(f"base 0x{base:04X} · tope 0x{monticulo.TOPE:04X} · "
                  f"{est['bloques']} bloque(s) · "
                  f"payload libre {est['bytes_libres']} B en {est['libres']} bloque(s) · "
                  f"payload usado {est['bytes_usados']} B · "
                  f"mayor libre {est['mayor_libre']} palabra(s) · "
                  f"fragmentación {est['fragmentacion']:.1f}%\n"
                  f"última operación: {texto_op} · "
                  f"cabeza de la lista libre: "
                  f"{('0x%04X' % libre) if libre else 'null'}")
        )
        self.heap_nota.config(
            text=("Los bloques ocupados se pintan en rojo y los libres en verde; "
                  "la franja oscura de cada extremo es cabecera/pie. "
                  + ("ERRORES: " + " | ".join(errores) if errores else ""))
        )

        self.heap_tabla.delete(*self.heap_tabla.get_children())
        for i, b in enumerate(bloques):
            tags = ["ocupado" if b.usado else "libre"]
            if op_dir and b.dir <= op_dir < b.fin:
                tags.append("ultimo")
            self.heap_tabla.insert("", tk.END, iid=f"h{i}", values=(
                f"{b.dir:04X}", f"{b.fin:04X}", b.estado,
                str(b.tam_palabras), str(b.bytes), f"{b.payload:04X}",
                f"{b.next_libre:04X}" if b.next_libre else "-",
                f"{b.prev_libre:04X}" if b.prev_libre else "-"),
                tags=tuple(tags))
        self._dibujar_monticulo()

    def _dibujar_monticulo(self):
        """Dibuja una barra proporcional al tramo gestionado del montículo."""
        c = self.heap_canvas
        c.delete("all")
        self.heap_bloques = getattr(self, "heap_bloques", [])
        if not self.heap_bloques:
            c.create_text(10, 24, anchor=tk.W, text="montículo vacío",
                          fill="#777777", font=FUENTE)
            return
        ancho = max(200, c.winfo_width() - 8)
        alto = 58
        x0, y0 = 4, 4
        base, tope = self.heap_bloques[0].dir, monticulo.TOPE
        tramo = max(1, tope - base)
        x = x0
        for i, b in enumerate(self.heap_bloques):
            w = max(2.0, (b.bytes / tramo) * (ancho - 2))
            color = "#e57373" if b.usado else "#81c784"
            c.create_rectangle(x, y0, x + w, y0 + alto, fill=color,
                               outline="#333333")
            # cabecera y pie, si hay espacio
            if w >= 10:
                c.create_rectangle(x, y0, x + min(3.0, w / 3), y0 + alto,
                                   fill="#555555", outline="")
                c.create_rectangle(x + max(0, w - 3), y0, x + w, y0 + alto,
                                   fill="#555555", outline="")
            if w >= 52:
                etiqueta = f"0x{b.dir:04X}\n{b.estado}\n{b.tam_palabras} pal."
                c.create_text(x + w / 2, y0 + alto / 2, text=etiqueta,
                              fill="white", font=("TkDefaultFont", 8, "bold"))
            x += w
        c.create_text(x0, y0 + alto + 8, anchor=tk.W,
                      text=f"0x{base:04X} (base)  →  crece hacia abajo  ←  0x{tope:04X} (tope)",
                      fill="#444444", font=FUENTE)
        if self.heap_errores:
            c.create_text(x0, y0 + alto + 26, anchor=tk.W,
                          text="Error de formato: " + self.heap_errores[0],
                          fill="#b00020", font=FUENTE)

    def _refrescar(self, antes: dict, vals_antes: dict | None = None):
        """Muestra el estado actual. Se resalta lo que cambió respecto de
        `antes` (registros) y `vals_antes` (variables): la última instrucción."""
        e = self.emu
        ahora = self._foto()
        mismo = antes["nucleo"] == ahora["nucleo"]
        ir = e.ram[e.PC] if 0 <= e.PC < Global.RAM_SIZE else 0
        valores = {
            "PC": f"0x{e.PC:04X}{self._nombre(e.PC)}",
            "IR": f"0x{ir:02X}  {self.texto_dir.get(e.PC, OPCODES.get(ir, ('?',))[0])}",
            "TOS": f"0x{ahora['TOS']:016X}  = {_con_signo(ahora['TOS'])}",
            "NOS": f"0x{ahora['NOS']:016X}  = {_con_signo(ahora['NOS'])}",
            "SP": f"0x{e.SP:04X}",
            "BP": f"0x{e.BP:04X}",
        }
        for r, txt in valores.items():
            cambio = r in ("TOS", "NOS", "SP", "BP") and mismo and antes[r] != ahora[r]
            self.l_reg[r].config(text=txt, bg=AMARILLO if cambio else "white")
        for b in self.BANDERAS:
            v = e.PSW.get(b, 0)
            cambio = mismo and antes["PSW"].get(b, 0) != v
            self.l_flag[b].config(text=f"{b}={v}",
                                  bg=AMARILLO if cambio else ("#c8f0c8" if v else "white"))
        act = [k for k in (0, 1) if e._activos[k]]
        self.l_nucleo.config(text=f"Núcleo en curso: {e._nucleo} (CORE_ID={e.PSW.get('CORE_ID', 0)})"
                                  f" · activos: {act} · instrucciones: {self.pasos:,}"
                                  + ("  · DETENIDO" if e.halt else ""))
        # listado: fila de la próxima instrucción
        for iid in self.lista.tag_has("pc"):
            self.lista.item(iid, tags=tuple(t for t in self.lista.item(iid, "tags") if t != "pc"))
        iid = self.iid_dir.get(e.PC)
        if iid:
            self.lista.item(iid, tags=tuple(self.lista.item(iid, "tags")) + ("pc",))
            # la próxima instrucción queda siempre a la vista, con contexto arriba
            n = len(self.lista.get_children())
            self.lista.yview_moveto(max(0, self.lista.index(iid) - 8) / max(1, n))
            texto = f"Próxima: 0x{e.PC:04X}"
        elif not e.halt:
            texto = f"PC=0x{e.PC:04X}: rutina del mini-SO (fuera del programa)"
        else:
            texto = ""
        self.estado.config(text=self._motivo or texto)
        # pila en memoria
        self.pila.delete(*self.pila.get_children())
        sp_ant = antes["SP"]
        for k in range(16):
            d = e.SP + 8 * k
            if d + 8 > Global.RAM_SIZE:
                break
            v = e.leer_mem(d) if hasattr(e, "leer_mem") else 0
            marca = " ←SP" if k == 0 else (" ←BP" if d == e.BP else "")
            cambio = mismo and (d < sp_ant)
            self.pila.insert("", tk.END, values=(f"{d:04X}{marca}", f"0x{v:X}"),
                             tags=("cambio",) if cambio else ())
        if not self.pila.get_children():
            self.pila.insert("", tk.END, values=(f"{e.SP:04X} ←SP", "(pila vacía)"))
        # variables
        previo = vals_antes or {}
        for n, d, _c in self.variables:
            v = int.from_bytes(e.ram[d:d + 8], "big")
            self.vars.item(f"v{d}", values=(n, f"{d:04X}", str(_con_signo(v)), _como_double(v)),
                           tags=("cambio",) if d in previo and previo[d] != v else ())
        # consola
        texto = e.salida
        actual = self.consola.get("1.0", "end-1c")
        if texto != actual:
            if texto.startswith(actual):
                self.consola.insert(tk.END, texto[len(actual):])
            else:
                self.consola.delete("1.0", tk.END)
                self.consola.insert("1.0", texto)
            self.consola.see(tk.END)
        self._actualizar_monticulo()


def abrir(codigo: bytes, ens=None, titulo: str = "programa") -> None:
    raiz = tk.Tk()
    try:
        Visor(raiz, codigo, ens, titulo)
    except Exception as e:                      # noqa: BLE001
        messagebox.showerror("Visor DUOS", str(e))
        raise
    raiz.mainloop()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    import ejecutar
    ejecutar.main(sys.argv[1:] + ["--visor"])
