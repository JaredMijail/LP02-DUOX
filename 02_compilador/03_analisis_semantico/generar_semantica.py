#!/usr/bin/env python3
"""Genera docs/semantica_duoxc.md y los diagramas UML del inciso d (Taller #02).

    python3 docs/semantica/generar_semantica.py            # Markdown + .mmd
    python3 docs/semantica/generar_semantica.py --render   # además .svg y .png (mmdc)

Lee la especificación de producciones.py, comprueba que cubra exactamente las
producciones de docs/gramatica_duoxc.md, convierte cada acción semántica en un
diagrama de actividad UML (Mermaid) y arma el documento con encabezado.md,
las producciones y pie.md.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
COMP = AQUI.parent
UML = AQUI / "uml"
SALIDA = AQUI / "semantica_duoxc.md"
GRAMATICA = COMP / "02_gramatica_ebnf" / "gramatica_duoxc.md"

sys.path.insert(0, str(AQUI))
from producciones import ESPEC, SECCIONES  # noqa: E402


# --------------------------------------------------------------- gramática
def reglas_ebnf() -> dict[str, str]:
    """Texto de cada producción del bloque ```ebnf de la gramática."""
    texto = GRAMATICA.read_text(encoding="utf-8")
    bloque = re.search(r"```ebnf\n(.*?)```", texto, re.S).group(1)
    bloque = re.sub(r"\(\*.*?\*\)", "", bloque, flags=re.S)
    reglas: dict[str, str] = {}
    actual = None
    for linea in bloque.splitlines():
        m = re.match(r"^(\w+)\s*::=", linea)
        if m:
            actual = m.group(1)
            reglas[actual] = linea.rstrip()
        elif actual and linea.strip():
            reglas[actual] += "\n" + linea.rstrip()
    return reglas


# ------------------------------------------------- diagramas de actividad
def _envolver(texto: str, ancho: int = 34) -> str:
    palabras, lineas, act = texto.split(), [], ""
    for p in palabras:
        if act and len(act) + 1 + len(p) > ancho:
            lineas.append(act)
            act = p
        else:
            act = f"{act} {p}" if act else p
    if act:
        lineas.append(act)
    return "<br/>".join(lineas)


def _esc(texto: str) -> str:
    texto = texto.replace('"', "'").replace("<", "‹").replace(">", "›")
    return _envolver(texto)


class Actividad:
    """Traduce el mini-lenguaje de pasos a un flowchart Mermaid con la
    notación del diagrama de actividad UML."""

    def __init__(self, titulo: str):
        self.titulo = titulo
        self.nodos: list[str] = []
        self.aristas: list[str] = []
        self.n = 0

    def _nuevo(self, forma: str, texto: str = "", clase: str = "") -> str:
        self.n += 1
        nid = f"n{self.n}"
        t = _esc(texto) if texto else " "
        formas = {"accion": f'{nid}("{t}")', "decision": f'{nid}{{"{t}"}}',
                  "union": f'{nid}{{" "}}', "inicio": f'{nid}((" "))',
                  "final": f'{nid}((("  ")))'}
        self.nodos.append(formas[forma] + (f":::{clase}" if clase else ""))
        return nid

    def _unir(self, previos, destino):
        for origen, etiqueta in previos:
            if etiqueta:
                self.aristas.append(f"{origen} -- {etiqueta} --> {destino}")
            else:
                self.aristas.append(f"{origen} --> {destino}")

    def pasos(self, pasos, previos):
        for paso in pasos:
            if not previos:
                break
            previos = self.paso(paso, previos)
        return previos

    def paso(self, paso, previos):
        if isinstance(paso, str):
            nid = self._nuevo("accion", paso)
            self._unir(previos, nid)
            return [(nid, "")]
        clase = paso[0]
        if clase in ("error", "aviso"):
            pref = "error" if clase == "error" else "aviso"
            nid = self._nuevo("accion", f"{pref}: {paso[1]}", clase)
            self._unir(previos, nid)
            return [(nid, "")]
        if clase == "fin":
            self._unir(previos, self.final)
            return []
        if clase == "si":
            _, cond, si, no = paso
            d = self._nuevo("decision", cond)
            self._unir(previos, d)
            salida = self.pasos(si, [(d, "sí")]) + self.pasos(no, [(d, "no")])
            if len(salida) > 1:
                u = self._nuevo("union", clase="union")
                self._unir(salida, u)
                return [(u, "")]
            return salida
        if clase == "cada":
            _, que, cuerpo = paso
            d = self._nuevo("decision", f"¿quedan: {que}?")
            self._unir(previos, d)
            fin_cuerpo = self.pasos(cuerpo, [(d, "sí")])
            self._unir(fin_cuerpo, d)
            return [(d, "no")]
        raise ValueError(f"paso desconocido en {self.titulo}: {paso!r}")

    def mermaid(self, pasos) -> str:
        ini = self._nuevo("inicio", clase="inicio")
        self.final = self._nuevo("final", clase="final")
        salida = self.pasos(pasos, [(ini, "")])
        self._unir(salida, self.final)
        cuerpo = "\n".join("    " + x for x in self.nodos + self.aristas)
        return (f"---\ntitle: \"{self.titulo}\"\n---\nflowchart TD\n{cuerpo}\n"
                "    classDef inicio fill:#000,stroke:#000,color:#000\n"
                "    classDef final fill:#000,stroke:#000,color:#000\n"
                "    classDef union fill:#fff,stroke:#333\n"
                "    classDef error fill:#fde2e1,stroke:#c0392b,color:#7b1d14\n"
                "    classDef aviso fill:#fff4cc,stroke:#b7950b,color:#6e5600\n")


# ---------------------------------------------------- diagramas generales
GENERALES = {
    "secuencia": """---
title: Compilación de un programa DUOXC (diagrama de secuencia)
---
sequenceDiagram
    autonumber
    actor U as Usuario
    participant PP as Preprocesador
    participant LX as Léxico duoxc.l
    participant PS as Sintáctico YACC
    participant SE as Analizador semántico
    participant GC as GeneradorCodigo
    participant AS as Ensamblador
    participant EM as Cargador + emulador
    U->>PP: programa.dx
    PP->>LX: texto sin directivas, marcas #linea
    loop por cada token pedido
        PS->>LX: yylex()
        LX-->>PS: token (ID, ID_TIPO, literal...) + yylval
    end
    PS->>PS: reducir producción y crear NodoAST
    PS-->>SE: AST completo
    SE->>SE: pasada 1: firmas de structs y rutinas
    SE->>SE: pasada 2: ámbitos, tipos, verificaciones
    alt hay errores
        SE-->>U: diagnósticos (archivo:línea)
    else sin errores
        SE->>GC: AST anotado (tipo, lugar)
        GC-->>AS: programa.asm (#include de bibliotecas .lib)
        AS->>AS: macros, enlace de .lib, 2 pasos
        AS-->>EM: .hex
        EM-->>U: salida en consola / visor
    end
""",
    "clases": """---
title: Modelo de clases del análisis semántico y la generación de código
---
classDiagram
    direction LR
    class Analizador {
        -rutina_actual: Simbolo
        -pila_ciclos: list~Ciclo~
        +analizar(ast) bool
        +verificar(nodo)
    }
    class TablaSimbolos {
        -simbolos: Simbolo[512]
        -num_simbolos: int
        -ambitos: list~Ambito~
        +abrir_ambito(clase, nombre)
        +cerrar_ambito()
        +declarar(nombre, cat, tipo) Simbolo
        +buscar_local(nombre) Simbolo
        +resolver(nombre) Simbolo
    }
    class Simbolo {
        +nombre: str
        +categoria: str
        +tipo: Tipo
        +ambito: Ambito
        +linea_decl: int
        +desplazamiento: int
        +etiqueta: str
        +anotaciones: list
        +usado: bool
    }
    class Ambito {
        +clase: str
        +nombre: str
        +padre: Ambito
        +inicio: int
    }
    class Tipo {
        <<abstract>>
        +tamano() int
        +asignable_desde(t) bool
    }
    class TipoEscalar { +nombre: str }
    class TipoArreglo { +elemento: Tipo
        +capacidad: int }
    class TipoMatriz { +elemento: Tipo
        +filas: int
        +columnas: int }
    class TipoStruct { +nombre: str
        +campos: list~Simbolo~
        +completo: bool }
    class TipoPuntero { +apuntado: Tipo }
    class TipoRutina { +parametros: list~Simbolo~
        +retorno: Tipo
        +interrupcion: bool
        +recursiva: bool }
    class NodoAST {
        +produccion: str
        +hijos: list~NodoAST~
        +linea: int
        +tipo: Tipo
        +lugar: Operando
        +codigo: list~str~
        +es_lvalue: bool
        +valor: object
        +termina: bool
    }
    class Operando {
        <<abstract>>
        +texto() str
    }
    class Constante { +valor: int }
    class Directo { +etiqueta: str }
    class Indirecto { +temporal: str }
    class GeneradorCodigo {
        -bibliotecas: set~str~
        -datos: list~str~
        +nueva_etiqueta() str
        +temporal(tipo) Directo
        +nuevo_marco(rutina) Marco
        +emitir(linea)
        +constante_double(v) str
        +constante_cadena(s) str
        +programa() str
    }
    class Marco {
        +rutina: Simbolo
        +celdas: list~str~
        +reservar(simbolo) str
        +liberar_bloque()
        +tamano() int
    }
    class Diagnosticos {
        +error(linea, msg)
        +aviso(linea, msg)
        +hay_errores() bool
    }
    Analizador --> TablaSimbolos
    Analizador --> GeneradorCodigo
    Analizador --> Diagnosticos
    Analizador ..> NodoAST : recorre
    TablaSimbolos "1" *-- "0..512" Simbolo
    TablaSimbolos "1" *-- "1..*" Ambito
    Simbolo --> Tipo
    Simbolo --> Ambito
    Tipo <|-- TipoEscalar
    Tipo <|-- TipoArreglo
    Tipo <|-- TipoMatriz
    Tipo <|-- TipoStruct
    Tipo <|-- TipoPuntero
    Tipo <|-- TipoRutina
    NodoAST --> Tipo
    NodoAST --> Operando
    Operando <|-- Constante
    Operando <|-- Directo
    Operando <|-- Indirecto
    GeneradorCodigo "1" *-- "*" Marco
""",
    "llamada": """---
title: Convención de llamada a una rutina f (diagrama de actividad)
---
flowchart TD
    n0((" ")):::inicio --> a1("evaluar los argumentos, de izquierda a derecha,<br/>en temporales del llamador")
    a1 --> d1{"¿f es recursiva?"}
    d1 -- sí --> a2("RT_GUARDAR f_marco, TAM_f<br/>(copia el marco a la pila de marcos)")
    d1 -- no --> u1{" "}:::union
    a2 --> u1
    u1 --> a3("copiar los argumentos a las celdas<br/>de los parámetros de f")
    a3 --> a4("CALLN f: el hardware apila la dirección de retorno")
    a4 --> a5("f ejecuta su cuerpo; return e:<br/>_rt_ret ← e ; JMP f_fin ; RET")
    a5 --> d2{"¿f es recursiva?"}
    d2 -- sí --> a6("RT_RESTAURAR f_marco, TAM_f<br/>(recupera el marco anterior)")
    d2 -- no --> u2{" "}:::union
    a6 --> u2
    u2 --> d3{"¿f es func?"}
    d3 -- sí --> a7("MOV t, _rt_ret<br/>(el resultado queda en un temporal)")
    d3 -- no --> f1
    a7 --> f1((("  "))):::final
    classDef inicio fill:#000,stroke:#000,color:#000
    classDef final fill:#000,stroke:#000,color:#000
    classDef union fill:#fff,stroke:#333
""",
}

TITULOS = {"secuencia": "Diagrama de secuencia: compilación de un programa",
           "clases": "Diagrama de clases del análisis semántico",
           "llamada": "Diagrama de actividad: convención de llamada"}


def imagen(nombre: str, titulo: str) -> str:
    return (f"![{titulo}](uml/{nombre}.svg)\n\n"
            f"*Figura: {titulo}. Fuente: [`{nombre}.mmd`](uml/{nombre}.mmd).*")


def escapar_tablas(texto: str) -> str:
    """En una fila de tabla, un '|' dentro de `código` debe ir como '\\|'."""
    salida = []
    for linea in texto.splitlines():
        if linea.startswith("|"):
            linea = re.sub(r"`[^`]*`", lambda m: m.group(0).replace("|", r"\|"), linea)
        salida.append(linea)
    return "\n".join(salida)


# -------------------------------------------------------------- documento
def seccion_produccion(num: str, e: dict, regla: str) -> str:
    nt = e["nt"]
    partes = [f"### {num} `{nt}`", "", "```ebnf", regla, "```", "",
              f"**Atributos:** {e['atributos']}", "",
              "**Interpretación semántica.** " + e["interpretacion"].strip(), ""]
    if e["verificaciones"]:
        partes.append("**Verificaciones:**")
        partes.append("")
        partes += [f"* {v}" for v in e["verificaciones"]]
        partes.append("")
    if e["traduccion"]:
        partes += ["**Traducción a DUOS:**", "", "```text", e["traduccion"].rstrip(), "```", ""]
    partes.append(imagen(f"act_{nt}", f"Acción semántica de {nt}"))
    partes.append("")
    return "\n".join(partes)


def main(argv: list[str]) -> int:
    reglas = reglas_ebnf()
    ordenadas = [nt for _, lista in SECCIONES for nt in lista]
    faltan = [nt for nt in reglas if nt not in ESPEC]
    sobran = [nt for nt in ESPEC if nt not in reglas]
    repetidas = {nt for nt in ordenadas if ordenadas.count(nt) > 1}
    sin_seccion = [nt for nt in ESPEC if nt not in ordenadas]
    if faltan or sobran or repetidas or sin_seccion:
        print("Cobertura incorrecta:", dict(faltan=faltan, sobran=sobran,
              repetidas=sorted(repetidas), sin_seccion=sin_seccion))
        return 1

    UML.mkdir(exist_ok=True)
    fuentes: dict[str, str] = dict(GENERALES)
    for nt in ordenadas:
        fuentes[f"act_{nt}"] = Actividad(f"Acción semántica: {nt}").mermaid(ESPEC[nt]["actividad"])
    for nombre, mmd in fuentes.items():
        (UML / f"{nombre}.mmd").write_text(mmd, encoding="utf-8")

    enc = (AQUI / "encabezado.md").read_text(encoding="utf-8")
    enc = enc.replace("@@NPROD@@", str(len(reglas)))
    for nombre, titulo in TITULOS.items():
        enc = enc.replace(f"@@IMG:{nombre}@@", imagen(nombre, titulo))
    cuerpo = [enc.rstrip(), ""]
    for i, (titulo, lista) in enumerate(SECCIONES, 1):
        cuerpo += [f"### 7.{i} {titulo}", ""]
        for j, nt in enumerate(lista, 1):
            cuerpo.append(seccion_produccion(f"7.{i}.{j}", ESPEC[nt], reglas[nt]).replace("### ", "#### ", 1))
    cuerpo.append((AQUI / "pie.md").read_text(encoding="utf-8").rstrip())
    texto = escapar_tablas("\n".join(cuerpo)) + "\n"
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"OK  {len(reglas)} producciones cubiertas; {len(fuentes)} diagramas .mmd; {SALIDA.relative_to(COMP.parent)}")

    if "--render" in argv:
        return renderizar(fuentes)
    return 0


def renderizar(fuentes: dict[str, str]) -> int:
    mmdc = shutil.which("mmdc")
    if not mmdc:
        print("No se encontró mmdc (npm install -g @mermaid-js/mermaid-cli)")
        return 1
    nombres = list(fuentes)
    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / "todos.md"
        md.write_text("\n".join(f"```mermaid\n{fuentes[n]}```\n" for n in nombres), encoding="utf-8")
        for ext, extra in (("svg", []), ("png", ["-s", "2", "-b", "white"])):
            sal = Path(tmp) / f"salida_{ext}.md"
            r = subprocess.run([mmdc, "-i", str(md), "-o", str(sal), "-e", ext, *extra],
                               capture_output=True, text=True)
            if r.returncode:
                print(r.stdout[-2000:], r.stderr[-2000:])
                return 1
            for i, n in enumerate(nombres, 1):
                shutil.move(Path(tmp) / f"salida_{ext}-{i}.{ext}", UML / f"{n}.{ext}")
    print(f"OK  {len(nombres)} diagramas en svg y png: {UML.relative_to(COMP.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
