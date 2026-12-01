# preprocesador.py - bosquejo histórico del preprocesador con PLY.
#
# IMPORTANTE: este archivo NO forma parte del build ni de las pruebas.
# La implementación vigente es la de FLEX + C en src/ (pp.l, macros.c,
# main.c, pp.h). Este bosquejo se conserva solo como referencia de las
# primeras clases y está incompleto:
#   - no implementa #include ni la expansión de macros;
#   - t_DEFINE no retorna token;
#   - parseFile() llama a lexer.input() sin el texto de entrada;
#   - usa una expresión regular limitada para #include/#define.
# Su intención era reconocer directivas y guardarlas en un diccionario.

import ply.lex as lex
import os  # noqa: F401  (importado en el bosquejo original; no se usa)


class Preprocesador:
    def __init__(self, programa):
        # `lex.lex(object=self)` construye el lexer a partir de los atributos
        # t_* de esta clase. `programa` sería el archivo de entrada.
        self.lexer = lex.lex(object=self)
        self.macros = {}      # nombre -> valor (solo macros objeto simples)
        self.includes = {}    # reservado para #include (no implementado)
        self.libraries = set()
        self.programa = programa

    # Tokens que el bosquejo pretendía reconocer.
    tokens = (
        'INCLUDE',
        'DEFINE',
        'MACRO'
        )

    # --- Reglas léxicas de PLY -------------------------------------------
    # t_INCLUDE: "#include <archivo>" (solo rutas entre <>).
    t_INCLUDE = r'\#include\s+<([a-zA-Z_.]|[0-9])+.?[a-z]+>'

    # Regla de ejemplo para números (no usada por el preprocesador actual).
    def t_NUMBER(self, t):
        r'\d+'
        t.value = int(t.value)
        return t

    # t_DEFINE: "#define NOMBRE valor" con valor numérico o cadena.
    # Observación: no retorna `t`, por lo que PLY no emite el token.
    def t_DEFINE(self, t):
        r'\#define\s+[A-Z_]+\s+([0-9]+|\"([a-zA-Z]+|[0-9])+\")'

    # Mantiene el número de línea del lexer.
    def t_newline(self, t):
        r'\n+'
        t.lexer.lineno += len(t.value)

    # Caracteres ignorados.
    t_ignore = ' \t'

    # Manejo de errores léxicos: informa y avanza un carácter.
    def t_error(self, t):
        print("Illegal character '%s'" % t.value[0])
        t.lexer.skip(1)

    def parseFile(self):
        # Recorría el archivo línea a línea buscando directivas.
        # Incompleto: `lexer.input()` necesita el texto a analizar.
        for line in self.programa:
            if line[0] == "#":
                token = self.lexer.input()
                print(token)
            else:
                continue

    # --- API mínima de macros --------------------------------------------
    def addMacro(self, var, val):
        self.macros[var] = val

    def get(self, var):
        return self.macros.get(var)


# Script de prueba del bosquejo: carga programa.txt y ejecuta el lexer.
file = open("programa.txt", "r")

pre = Preprocesador(file)
lexe = pre.lexer

# Give the lexer some input

pre.parseFile()
print(pre.macros)
