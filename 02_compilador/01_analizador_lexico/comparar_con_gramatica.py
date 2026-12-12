#!/usr/bin/env python3
"""
Taller #02, inciso b: el analizador léxico FLEX (duoxc_lex) entrega los
terminales que espera la gramática E-BNF (docs/gramatica_duoxc.md).

Para cada programa de docs/pruebas_gramatica/casos/ y para test_programa.dx,
corre ./duoxc_lex, traduce cada token a su terminal de la gramática y lo
compara con la secuencia que acepta el validador de la gramática
(docs/pruebas_gramatica/validar_gramatica.py). Deben ser iguales, incluido
ID_TIPO para los nombres ya declarados con struct. El caso con un carácter
que no pertenece al lenguaje debe dar error léxico en los dos.

Uso (después de `make`):
    python3 AnalizadorLexico/comparar_con_gramatica.py
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
COMP = AQUI.parent
RAIZ = AQUI.parents[1]
GRAM_DIR = COMP / "02_gramatica_ebnf" / "pruebas_gramatica"
CASOS = GRAM_DIR / "casos"

# código del token en duoxc.l -> terminal de la gramática; los demás tokens
# (palabras reservadas, operadores, delimitadores) son su propio lexema
TERMINAL = {300: "ID", 307: "ID_TIPO", 301: "DEC_INT", 302: "HEX_INT",
            303: "BIN_INT", 304: "FLOAT", 305: "CHAR", 306: "STRING"}
LINEA_TOKEN = re.compile(r'\[L\s*\d+\] \[ID (\d+)\] \[[^\]]*\] "(.*)"$')


def tokens_flex(programa: Path):
    """(terminales, errores léxicos) según duoxc_lex."""
    r = subprocess.run([str(AQUI / "duoxc_lex"), str(programa)],
                       capture_output=True, text=True)
    terminales = []
    for linea in r.stdout.splitlines():
        m = LINEA_TOKEN.match(linea)
        if m:
            terminales.append(TERMINAL.get(int(m.group(1)), m.group(2)))
    errores = re.search(r"Errores léxicos detectados\s+: (\d+)", r.stdout)
    return terminales, int(errores.group(1)) if errores else -1


def main() -> int:
    ruta = GRAM_DIR / "validar_gramatica.py"
    spec = importlib.util.spec_from_file_location("validar_gramatica", ruta)
    vg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vg)

    programas = sorted(CASOS.rglob("*.dx")) + [AQUI / "test_programa.dx"]
    fallos = 0
    for programa in programas:
        flex, errores = tokens_flex(programa)
        try:
            esperado = [t.tipo for t in vg.Lexer(programa.read_text(encoding="utf-8")).tokenizar()]
        except vg.ErrorLexico:
            esperado = None
        nombre = programa.relative_to(RAIZ)
        if esperado is None:
            ok = errores > 0
            detalle = "error léxico en ambos" if ok else "duoxc_lex no reportó el error"
        else:
            ok = errores == 0 and flex == esperado
            detalle = (f"{len(flex)} tokens iguales, {flex.count('ID_TIPO')} ID_TIPO" if ok else
                       f"{errores} errores; difiere en el token "
                       f"{next((i for i, (a, b) in enumerate(zip(flex, esperado)) if a != b), min(len(flex), len(esperado)))}")
        print(f"  {'OK   ' if ok else 'FALLO'}  {nombre}: {detalle}")
        fallos += not ok
    print(f"\nResultado: {len(programas) - fallos}/{len(programas)} programas con los "
          f"mismos terminales que la gramática")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
