"""
Lanzador gráfico de programas DUOS.

Permite elegir un archivo .dx, .asm o .hex, muestra cada fase del proceso
y abre el visor cuando el programa queda cargado.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
COMPILADOR_DIR = os.path.join(RAIZ, "02_compilador", "04_yacc_generador")
CARGADOR_DIR = os.path.join(RAIZ, "04_cargador")
ENSAMBLADOR_PATH = os.path.join(RAIZ, "03_ensamblador", "ensamblador.py")
EJECUTAR_PATH = os.path.join(CARGADOR_DIR, "ejecutar.py")
PREPROCESADOR_PATH = os.path.join(RAIZ, "01_preprocesador", "pp.py")
BIBLIOTECAS_PATH = os.path.join(RAIZ, "03_ensamblador", "bibliotecas")
if CARGADOR_DIR not in sys.path:
    sys.path.insert(0, CARGADOR_DIR)
RECURSOS = os.path.join(AQUI, "recursos")
LOGO_PATH = os.path.join(RECURSOS, "identidad", "LOGO DUOS.png")
VISOR_PATH = os.path.join(RECURSOS, "identidad", "Visor.png")

ROJO = "#a72608"
OLIVA = "#8a9c6e"
VERDE_CLARO = "#dde2c6"
VERDE_PALE = "#e6eed6"
PANEL = "#fbfcf7"
BORDER = "#d8dec9"
TEXTO = "#38402d"
MUTE = "#69785a"
BLANCO = "#ffffff"
FUENTE = ("Crimson Text", 11)
FUENTE_B = ("Crimson Text", 11, "bold")
FUENTE_IDENTIDAD = ("Unica One", 11, "bold")


def _ruta_compilador() -> str:
    nombre = "duoxc_compiler.exe" if sys.platform == "win32" else "duoxc_compiler"
    return os.path.join(COMPILADOR_DIR, nombre)


def _ruta_msys(path: str) -> str:
    """Convierte una ruta Windows a la forma usada por bash de MSYS2."""
    ruta = path.replace("\\", "/")
    if len(ruta) >= 2 and ruta[1] == ":":
        return "/" + ruta[0].lower() + ruta[2:]
    return ruta


def construir_compilador() -> str:
    """Construye duoxc_compiler si no existe."""
    compilador = _ruta_compilador()
    if os.path.isfile(compilador):
        return compilador

    bash = r"C:\msys64\usr\bin\bash.exe"
    if sys.platform == "win32" and os.path.isfile(bash):
        comando = (
            "export PATH=/mingw64/bin:$PATH; "
            f"cd {shlex.quote(_ruta_msys(COMPILADOR_DIR))} && make -s"
        )
        resultado = subprocess.run(
            [bash, "-lc", comando], capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
    else:
        resultado = subprocess.run(
            ["make", "-s"], cwd=COMPILADOR_DIR, capture_output=True,
            text=True, encoding="utf-8", errors="replace",
        )
    salida = (resultado.stdout + resultado.stderr).strip()
    if resultado.returncode != 0 or not os.path.isfile(compilador):
        raise RuntimeError(
            "No se pudo construir duoxc_compiler.\n"
            + (salida or "Comprueba que GCC, Flex, Bison y Make estén instalados.")
        )
    return compilador


def compilar_dx(ruta_dx: str, destino: str | None = None) -> str:
    """Compila .dx y devuelve la ruta del .asm generado."""
    compilador = construir_compilador()
    ruta_asm = destino or os.path.splitext(ruta_dx)[0] + ".asm"
    resultado = subprocess.run(
        [compilador, ruta_dx, ruta_asm], capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    salida = (resultado.stdout + resultado.stderr).strip()
    if resultado.returncode != 0 or not os.path.isfile(ruta_asm):
        raise RuntimeError(salida or "El compilador DUOXC no generó el archivo .asm.")
    return ruta_asm


class DatosEnsamblador:
    """Metadatos serializados por el proceso ensamblador."""

    def __init__(self, datos: dict):
        self._datos = datos

    def filas(self, codigo: bytes) -> list:
        filas = []
        for fila in self._datos["filas"]:
            fila = dict(fila)
            fila["bytes"] = bytes.fromhex(fila["bytes"])
            filas.append(fila)
        return filas

    def etiquetas(self) -> dict:
        return {int(k): v for k, v in self._datos["etiquetas"].items()}

    def tabla_simbolos(self) -> list:
        return [tuple(fila) for fila in self._datos["tabla"]]


def _proceso(args: list[str]) -> tuple[int, str]:
    """Inicia un proceso independiente y devuelve PID y salida."""
    proceso = subprocess.Popen(
        args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    salida, _ = proceso.communicate()
    if proceso.returncode != 0:
        raise RuntimeError(salida.strip() or f"Proceso terminado con código "
                           f"{proceso.returncode}.")
    return proceso.pid, salida


def _redondear_rect(canvas: tk.Canvas, x1: int, y1: int, x2: int, y2: int,
                    radio: int, **kwargs) -> int:
    puntos = [
        x1 + radio, y1, x2 - radio, y1, x2, y1, x2, y1 + radio,
        x2, y2 - radio, x2, y2, x2 - radio, y2, x1 + radio, y2,
        x1, y2, x1, y2 - radio, x1, y1 + radio, x1, y1,
    ]
    return canvas.create_polygon(puntos, smooth=True, splinesteps=24, **kwargs)


class Lanzador:
    PASOS = (
        ("archivo", "Archivo seleccionado"),
        ("preprocesar", "Preprocesar fuente"),
        ("compilar", "Compilar DUOXC"),
        ("ensamblar", "Ensamblar programa"),
        ("cargar", "Cargar máquina virtual"),
        ("visor", "Abrir visor"),
    )

    def __init__(self, raiz: tk.Tk):
        self.raiz = raiz
        self.ruta = ""
        self.resultado = None
        self._visor_listo = False
        self._construir()

    def _construir(self):
        import visor
        visor._cargar_fuentes()
        self.raiz.title("DUOS — Lanzador de programas")
        self.raiz.geometry("940x680")
        self.raiz.minsize(820, 620)
        self.raiz.configure(bg=VERDE_PALE)

        estilo = ttk.Style(self.raiz)
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure(".", background=VERDE_PALE, foreground=TEXTO,
                         font=FUENTE)
        estilo.configure("Card.TFrame", background=PANEL)
        estilo.configure("Card.TLabel", background=PANEL, foreground=TEXTO,
                         font=FUENTE)
        estilo.configure("Muted.TLabel", background=PANEL, foreground=MUTE,
                         font=FUENTE)

        encabezado = tk.Frame(self.raiz, bg=VERDE_PALE, height=170)
        encabezado.pack(fill=tk.X)
        encabezado.pack_propagate(False)
        self.logo_img = tk.PhotoImage(file=LOGO_PATH)
        self.visor_img = tk.PhotoImage(file=VISOR_PATH)
        tk.Label(encabezado, image=self.logo_img, bg=VERDE_PALE,
                 borderwidth=0).pack(side=tk.LEFT, padx=(26, 10), pady=8)
        ident = tk.Frame(encabezado, bg=VERDE_PALE)
        ident.pack(side=tk.LEFT, fill=tk.Y, pady=18)
        tk.Label(ident, image=self.visor_img, bg=VERDE_PALE,
                 borderwidth=0).pack(anchor=tk.W)
        tk.Label(ident, text="Lanzador de programas", bg=VERDE_PALE,
                 fg=ROJO, font=FUENTE_IDENTIDAD).pack(anchor=tk.W, pady=(10, 0))
        tk.Label(ident, text="Elige, compila, ensambla y ejecuta",
                 bg=VERDE_PALE, fg=MUTE, font=FUENTE_B).pack(anchor=tk.W)

        contenido = tk.Frame(self.raiz, bg=VERDE_PALE)
        contenido.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 22))
        izquierda = tk.Frame(contenido, bg=VERDE_PALE)
        izquierda.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))
        derecha = tk.Frame(contenido, bg=VERDE_PALE)
        derecha.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(12, 0))

        archivo = tk.Canvas(izquierda, bg=VERDE_PALE, highlightthickness=0,
                            height=220)
        self._archivo_canvas = archivo
        archivo.pack(fill=tk.X)
        _redondear_rect(archivo, 2, 2, 436, 218, 24,
                        fill=PANEL, outline=BORDER)
        archivo.create_text(26, 26, anchor=tk.NW, text="1 · ELIGE TU PROGRAMA",
                            fill=ROJO, font=FUENTE_IDENTIDAD)
        archivo.create_text(26, 58, anchor=tk.NW,
                            text="Selecciona un archivo .dx, .asm o .hex",
                            fill=MUTE, font=FUENTE)
        self.archivo_label = archivo.create_text(
            26, 86, anchor=tk.NW, text="Ningún archivo seleccionado",
            fill=TEXTO, font=FUENTE_B)
        self.b_seleccionar = tk.Button(
            archivo, text="Seleccionar archivo", command=self.seleccionar,
            bg=ROJO, fg=BLANCO, activebackground=OLIVA,
            activeforeground=BLANCO, relief=tk.FLAT, bd=0,
            font=FUENTE_IDENTIDAD, padx=16, pady=9, cursor="hand2",
        )
        archivo.create_window(26, 128, anchor=tk.NW, window=self.b_seleccionar)
        self.b_ejecutar = tk.Button(
            archivo, text="Compilar programa", command=self.ejecutar,
            bg=OLIVA, fg=BLANCO, activebackground=ROJO,
            activeforeground=BLANCO, relief=tk.FLAT, bd=0,
            font=FUENTE_IDENTIDAD, padx=16, pady=9, cursor="hand2",
            state=tk.DISABLED,
        )
        archivo.create_window(226, 128, anchor=tk.NW, window=self.b_ejecutar)

        self.img_abrir_visor = tk.PhotoImage(
            file=os.path.join(RECURSOS, "abrir-visor.png"))
        self.b_visor = tk.Button(
            archivo, image=self.img_abrir_visor, command=self.abrir_visor,
            bg=VERDE_PALE, activebackground=VERDE_PALE,
            relief=tk.FLAT, bd=0, highlightthickness=0,
            cursor="hand2", state=tk.DISABLED,
        )
        archivo.create_window(26, 174, anchor=tk.NW, window=self.b_visor)

        proceso = tk.Canvas(izquierda, bg=VERDE_PALE, highlightthickness=0,
                            height=350)
        self._proceso_canvas = proceso
        proceso.pack(fill=tk.BOTH, expand=True, pady=(14, 0))
        _redondear_rect(proceso, 2, 2, 436, 348, 24,
                        fill=PANEL, outline=BORDER)
        proceso.create_text(26, 24, anchor=tk.NW, text="2 · PROCESO",
                            fill=ROJO, font=FUENTE_IDENTIDAD)
        self.pasos = {}
        for i, (clave, texto) in enumerate(self.PASOS):
            y = 68 + i * 48
            circulo = proceso.create_oval(26, y, 50, y + 24,
                                          fill=VERDE_CLARO, outline="")
            circulo_texto = proceso.create_text(
                38, y + 12, text="·", fill=MUTE, font=FUENTE_B)
            etiqueta = proceso.create_text(64, y + 12, anchor=tk.W,
                                           text=texto, fill=MUTE,
                                           font=FUENTE_B)
            self.pasos[clave] = (circulo, circulo_texto, etiqueta)

        log_canvas = tk.Canvas(derecha, bg=VERDE_PALE, highlightthickness=0)
        log_canvas.pack(fill=tk.BOTH, expand=True)
        _redondear_rect(log_canvas, 2, 2, 436, 542, 24,
                        fill=PANEL, outline=BORDER)
        log_canvas.create_text(26, 24, anchor=tk.NW, text="3 · DETALLE",
                               fill=ROJO, font=FUENTE_IDENTIDAD)
        self.log = tk.Text(
            log_canvas, height=20, font=FUENTE, bg=PANEL, fg=TEXTO,
            relief=tk.FLAT, highlightthickness=0, wrap=tk.WORD,
            padx=14, pady=10,
        )
        log_canvas.create_window(26, 58, anchor=tk.NW, window=self.log,
                                 width=384, height=456)
        self.log.insert("1.0", "Selecciona un programa para iniciar.\n")
        self.log.configure(state=tk.DISABLED)

        self.raiz.bind("<Return>", lambda _e: self.ejecutar())

    def seleccionar(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona un programa DUOS",
            filetypes=[
                ("Programas DUOS", "*.dx *.asm *.hex"),
                ("DUOXC", "*.dx"),
                ("Ensamblador", "*.asm"),
                ("Código hexadecimal", "*.hex"),
            ],
        )
        if not ruta:
            return
        ext = os.path.splitext(ruta)[1].lower()
        if ext not in (".dx", ".asm", ".hex"):
            messagebox.showwarning(
                "DUOS", "Selecciona un archivo .dx, .asm o .hex.")
            return
        self.ruta = ruta
        self.resultado = None
        self._visor_listo = False
        self.b_ejecutar.configure(state=tk.NORMAL)
        self.b_visor.configure(state=tk.DISABLED)
        self._archivo_canvas.itemconfigure(
            self.archivo_label, text=os.path.basename(ruta))
        self._mensaje(f"Archivo seleccionado: {ruta}\n")
        for clave, _texto in self.PASOS:
            self._paso(clave, "pendiente")
        self._paso("archivo", "ok")

    def abrir_visor(self):
        if not self._visor_listo or self.resultado is None:
            messagebox.showwarning(
                "DUOS", "Completa el proceso antes de abrir el visor.")
            return
        self._paso("visor", "activo")
        self._mensaje("El usuario indicó abrir el visor.\n")
        self.raiz.destroy()

    def _paso(self, clave: str, estado: str):
        circulo, circulo_texto, etiqueta = self.pasos[clave]
        if estado == "ok":
            color, texto = OLIVA, "✓"
        elif estado == "activo":
            color, texto = ROJO, "●"
        else:
            color, texto = VERDE_CLARO, "·"
        self._proceso_canvas.itemconfigure(circulo, fill=color)
        self._proceso_canvas.itemconfigure(circulo_texto, text=texto,
                                           fill=BLANCO if estado != "pendiente" else MUTE)
        self._proceso_canvas.itemconfigure(
            etiqueta, fill=ROJO if estado == "activo" else TEXTO)

    def _mensaje(self, texto: str):
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, texto)
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)
        self.raiz.update_idletasks()

    def ejecutar(self):
        if not self.ruta:
            messagebox.showwarning("DUOS", "Selecciona un programa primero.")
            return
        self.b_ejecutar.configure(state=tk.DISABLED)
        self.b_visor.configure(state=tk.DISABLED)
        self.resultado = None
        self._visor_listo = False
        self._paso("visor", "pendiente")
        self._mensaje("\nIniciando proceso...\n")
        try:
            ext = os.path.splitext(self.ruta)[1].lower()
            if ext not in (".dx", ".asm", ".hex"):
                raise ValueError("Formato no soportado: usa .dx, .asm o .hex.")
            titulo = os.path.basename(self.ruta)
            with tempfile.TemporaryDirectory(prefix="duos_") as tmp:
                ruta_asm = self.ruta
                ruta_preprocesada = self.ruta
                if ext != ".hex":
                    ruta_preprocesada = os.path.join(
                        tmp, "programa.pp" + (".dx" if ext == ".dx" else ".asm"))
                    self._paso("preprocesar", "activo")
                    self._mensaje("Proceso preprocesador independiente (pp.py)...\n")
                    args = [sys.executable, PREPROCESADOR_PATH, "-o",
                            ruta_preprocesada, "-I", BIBLIOTECAS_PATH, self.ruta]
                    if ext == ".asm":
                        args.insert(2, "-m")
                    pid, salida = _proceso(args)
                    self._mensaje(f"  PID preprocesador: {pid}\n{salida}")
                    self._paso("preprocesar", "ok")
                else:
                    self._paso("preprocesar", "ok")
                    self._mensaje("Se omite preprocesado: el archivo ya es .hex.\n")

                if ext == ".dx":
                    self._paso("compilar", "activo")
                    self._mensaje("Compilando DUOXC...\n")
                    ruta_asm = compilar_dx(
                        ruta_preprocesada, os.path.join(tmp, "programa.asm"))
                    self._paso("compilar", "ok")
                    self._mensaje(f"  .asm generado: {ruta_asm}\n")
                    ruta_asm_preprocesado = os.path.join(
                        tmp, "programa.pp.asm")
                    self._mensaje(
                        "Preprocesando el .asm generado para el ensamblador...\n")
                    pid, salida = _proceso([
                        sys.executable, PREPROCESADOR_PATH, "-m", "-o",
                        ruta_asm_preprocesado, "-I", BIBLIOTECAS_PATH,
                        ruta_asm,
                    ])
                    self._mensaje(f"  PID preprocesador: {pid}\n{salida}")
                    ruta_asm = ruta_asm_preprocesado
                else:
                    ruta_asm = ruta_preprocesada
                    self._paso("compilar", "ok")
                    self._mensaje(
                        "Se omite compilación: el archivo ya está en ensamblador.\n")

                ruta_hex = self.ruta
                ens = None
                if ext != ".hex":
                    ruta_hex = os.path.join(tmp, "programa.hex")
                    manifest = os.path.join(tmp, "ensamblador.json")
                    self._paso("ensamblar", "activo")
                    self._mensaje("Proceso ensamblador independiente...\n")
                    pid, salida = _proceso([
                        sys.executable, ENSAMBLADOR_PATH, ruta_asm,
                        "-o", ruta_hex, "--manifest", manifest,
                        "--sin-preprocesar",
                    ])
                    self._mensaje(f"  PID ensamblador: {pid}\n{salida}")
                    with open(manifest, encoding="utf-8") as f:
                        ens = DatosEnsamblador(json.load(f))
                    self._paso("ensamblar", "ok")
                else:
                    self._paso("ensamblar", "ok")
                    self._mensaje("Se omite ensamblado: el archivo ya es .hex.\n")

                snapshot = os.path.join(tmp, "cargador.json")
                self._paso("cargar", "activo")
                self._mensaje("Proceso cargador independiente...\n")
                pid, salida = _proceso([
                    sys.executable, EJECUTAR_PATH, ruta_hex,
                    "--cargar", "--snapshot", snapshot,
                ])
                self._mensaje(f"  PID cargador: {pid}\n{salida}")
                with open(snapshot, encoding="utf-8") as f:
                    datos_cargador = json.load(f)
                with open(ruta_hex, encoding="utf-8") as f:
                    codigo = bytes.fromhex("".join(f.read().split()))
                self._paso("cargar", "ok")

                self.resultado = (codigo, ens, titulo, datos_cargador)
                self._visor_listo = True
                self._paso("visor", "ok")
                self._mensaje(
                    "\nProceso completo. El visor está listo.\n"
                    "Pulsa «Abrir visor» cuando quieras continuar.\n")
                self.b_visor.configure(state=tk.NORMAL)
                self.b_ejecutar.configure(state=tk.NORMAL)
        except Exception as e:                    # noqa: BLE001
            self._mensaje(f"\nERROR: {e}\n")
            messagebox.showerror("DUOS — Error", str(e))
            self.b_ejecutar.configure(state=tk.NORMAL)


def abrir() -> None:
    raiz = tk.Tk()
    app = Lanzador(raiz)
    raiz.mainloop()
    if app.resultado is not None:
        import visor
        codigo, ens, titulo, snapshot = app.resultado
        visor.abrir(codigo, ens, titulo, snapshot)
