"""
lexico.py - Analizador léxico de DUOXC con PLY (lex.py).

Es la traducción a PLY de la especificación FLEX de AnalizadorLexico/duoxc.l
(Taller #01): mismo vocabulario, mismas expresiones regulares y mismos nombres
de tokens (sin el prefijo TOKEN_). La única diferencia es que los 48
mnemónicos inline (@asm_ADD, @asm_PUSH, ...) llegan al parser como un solo
token ASM_INSTR cuyo valor es el mnemónico; el analizador sintáctico no
necesita distinguirlos y el semántico valida su formato.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "03_ensamblador"))

import ply.lex as lex  # noqa: E402  (PLY incluido en 03_ensamblador/ply)

# ------------------------------------------------ palabras reservadas (35)
reservadas = {
    "if": "KW_IF", "elif": "KW_ELIF", "else": "KW_ELSE", "fi": "KW_FI",
    "while": "KW_WHILE", "do": "KW_DO", "done": "KW_DONE", "for": "KW_FOR",
    "in": "KW_IN", "break": "KW_BREAK", "continue": "KW_CONTINUE",
    "return": "KW_RETURN",
    "int": "KW_INT", "float": "KW_FLOAT", "char": "KW_CHAR", "bool": "KW_BOOL",
    "string": "KW_STRING", "void": "KW_VOID", "struct": "KW_STRUCT",
    "array": "KW_ARRAY", "matrix": "KW_MATRIX",
    "true": "KW_TRUE", "false": "KW_FALSE", "null": "KW_NULL",
    "print": "KW_PRINT", "println": "KW_PRINTLN", "input": "KW_INPUT",
    "func": "KW_FUNC", "proc": "KW_PROC",
    "asm": "KW_ASM", "interrupt": "KW_INTERRUPT", "halt": "KW_HALT",
    "and": "KW_AND", "or": "KW_OR", "not": "KW_NOT",
    "new": "KW_NEW", "free": "KW_FREE", "sizeof": "KW_SIZEOF",
}

# Los 48 mnemónicos nativos de la máquina DUOX (docs/ISA_CPU.md)
MNEMONICOS = {
    "NOP", "ADD", "SUB", "MUL", "DIV", "MOD", "AND", "OR", "XOR", "NOT", "SHL", "SHR",
    "PUSH", "POP", "DUP", "SWAP", "LOAD", "STORE", "LOAD_OFF", "STORE_OFF", "LOAD_IMM",
    "JMP", "JZ", "JNZ", "JGT", "JLT", "CALL", "RET", "HALT",
    "GET_CORE", "LOCK", "UNLOCK", "CORE_START", "CORE_YIELD",
    "IN_PORT", "OUT_PORT", "NET_SEND", "NET_RECV", "NET_STAT", "OUT",
    "CACHE_FLUSH", "MEM_COPY", "SET_FLAGS", "GET_FLAGS", "INT", "IRET", "EI", "DI",
}

tokens = list(sorted(set(reservadas.values()))) + [
    "ID", "LIT_INT", "LIT_HEX", "LIT_BIN", "LIT_FLOAT", "LIT_CHAR", "LIT_STR",
    "OP_PLUS", "OP_MINUS", "OP_MUL", "OP_DIV", "OP_MOD", "OP_POW",
    "OP_EQ", "OP_NEQ", "OP_LT", "OP_GT", "OP_LE", "OP_GE",
    "OP_LAND", "OP_LOR", "OP_LNOT",
    "OP_BAND", "OP_BOR", "OP_BXOR", "OP_BNOT", "OP_SHL", "OP_SHR",
    "OP_ASSIGN", "OP_PLUS_EQ", "OP_MINUS_EQ", "OP_MUL_EQ", "OP_DIV_EQ", "OP_MOD_EQ",
    "OP_DOT", "OP_ARROW", "OP_LBRACKET", "OP_RBRACKET",
    "LPAREN", "RPAREN", "LBRACE", "RBRACE", "SEMI", "COMMA", "COLON", "DCOLON",
    "ARROW_FAT", "AT", "ASM_INSTR",
]

# --------------------------------------------------- definiciones regulares
DIGIT = r"[0-9]"
EXP_PART = r"[eE][+-]?[0-9]+"
FLOAT_NUM = rf"({DIGIT}+\.{DIGIT}*({EXP_PART})?|\.{DIGIT}+({EXP_PART})?|{DIGIT}+{EXP_PART})"
ESC_SEQ = r"\\([ntrfvab0\\'\"]|x[0-9A-Fa-f]{1,2})"

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "f": "\f", "v": "\v", "a": "\a", "b": "\b",
           "0": "\0", "\\": "\\", "'": "'", '"': '"'}


def decodificar(cuerpo: str) -> str:
    """Interpreta las secuencias de escape de un literal de carácter o cadena."""
    fuera, i = [], 0
    while i < len(cuerpo):
        c = cuerpo[i]
        if c == "\\" and i + 1 < len(cuerpo):
            s = cuerpo[i + 1]
            if s == "x":
                j = i + 2
                while j < len(cuerpo) and j < i + 4 and cuerpo[j] in "0123456789abcdefABCDEF":
                    j += 1
                fuera.append(chr(int(cuerpo[i + 2:j], 16)))
                i = j
                continue
            fuera.append(ESCAPES.get(s, s))
            i += 2
            continue
        fuera.append(c)
        i += 1
    return "".join(fuera)


class LexicoDUOXC:
    tokens = tokens

    def __init__(self, errores):
        self.errores = errores          # lista compartida de mensajes de error
        self.lexer = lex.lex(module=self, reflags=0)
        self.anterior = None            # token previo al último (para pistas de error)
        self.ultimo = None
        siguiente = self.lexer.token

        def token():
            tok = siguiente()
            self.anterior, self.ultimo = self.ultimo, tok
            return tok
        self.lexer.token = token

    # ------------------------------------------------------- comentarios
    def t_COMENTARIO_LINEA(self, t):
        r"//[^\n]*"
        pass

    def t_COMENTARIO_ML(self, t):
        r"/\*(.|\n)*?\*/"
        t.lexer.lineno += t.value.count("\n")

    def t_COMENTARIO_SIN_CERRAR(self, t):
        r"/\*(.|\n)*"
        self.errores.append(f"línea {t.lexer.lineno}: error léxico: comentario multilínea "
                            "sin cerrar (falta */)")
        t.lexer.lineno += t.value.count("\n")

    t_ignore = " \t\r\f\v"

    def t_newline(self, t):
        r"\n+"
        t.lexer.lineno += len(t.value)

    # ------------------------------------------------------- literales
    @lex.TOKEN(r'"(' + ESC_SEQ + r'|[^"\\\n])*"')
    def t_LIT_STR(self, t):
        t.value = decodificar(t.value[1:-1])
        return t

    def t_STR_SIN_CERRAR(self, t):
        r'"[^"\n]*\n'
        self.errores.append(f"línea {t.lexer.lineno}: error léxico: cadena sin cerrar "
                            "(falta comilla doble)")
        t.lexer.lineno += 1

    @lex.TOKEN(r"'(" + ESC_SEQ + r"|[^'\\\n])'")
    def t_LIT_CHAR(self, t):
        t.value = ord(decodificar(t.value[1:-1]))
        return t

    @lex.TOKEN(FLOAT_NUM)
    def t_LIT_FLOAT(self, t):
        t.value = float(t.value)
        return t

    def t_LIT_BIN(self, t):
        r"0[bB][01]+"
        t.value = int(t.value[2:], 2)
        return t

    def t_LIT_HEX(self, t):
        r"0[xX][0-9A-Fa-f]+"
        t.value = int(t.value[2:], 16)
        return t

    def t_LIT_INT(self, t):
        r"0|[1-9][0-9]*"
        t.value = int(t.value)
        return t

    # ------------------------------------------ mnemónicos inline e ID
    def t_ASM_INSTR(self, t):
        r"@asm_[a-zA-Z_][a-zA-Z0-9_]*"
        mnem = t.value[5:].upper()
        if mnem not in MNEMONICOS:
            self.errores.append(f"línea {t.lexer.lineno}: error léxico: '{t.value}' no es "
                                "un mnemónico de la máquina DUOX")
        t.value = mnem
        return t

    def t_ID(self, t):
        r"[a-zA-Z_][a-zA-Z0-9_]*"
        t.type = reservadas.get(t.value, "ID")
        return t

    # ------------------------------------------------------- operadores
    t_OP_PLUS_EQ = r"\+="
    t_OP_MINUS_EQ = r"-="
    t_OP_MUL_EQ = r"\*="
    t_OP_DIV_EQ = r"/="
    t_OP_MOD_EQ = r"%="
    t_OP_EQ = r"=="
    t_OP_NEQ = r"!="
    t_OP_LE = r"<="
    t_OP_GE = r">="
    t_OP_LAND = r"&&"
    t_OP_LOR = r"\|\|"
    t_OP_SHL = r"<<"
    t_OP_SHR = r">>"
    t_OP_POW = r"\*\*"
    t_OP_ARROW = r"->"
    t_ARROW_FAT = r"=>"
    t_OP_LT = r"<"
    t_OP_GT = r">"
    t_OP_ASSIGN = r"="
    t_OP_PLUS = r"\+"
    t_OP_MINUS = r"-"
    t_OP_MUL = r"\*"
    t_OP_DIV = r"/"
    t_OP_MOD = r"%"
    t_OP_BAND = r"&"
    t_OP_BOR = r"\|"
    t_OP_BXOR = r"\^"
    t_OP_BNOT = r"~"
    t_OP_LNOT = r"!"
    t_LPAREN = r"\("
    t_RPAREN = r"\)"
    t_LBRACE = r"\{"
    t_RBRACE = r"\}"
    t_OP_LBRACKET = r"\["
    t_OP_RBRACKET = r"\]"
    t_SEMI = r";"
    t_COMMA = r","
    t_DCOLON = r"::"
    t_COLON = r":"
    t_OP_DOT = r"\."
    t_AT = r"@"

    def t_error(self, t):
        self.errores.append(f"línea {t.lexer.lineno}: error léxico: carácter '{t.value[0]}' "
                            "no reconocido en el vocabulario de DUOXC")
        t.lexer.skip(1)


def listar_tokens(texto: str):
    """Devuelve [(tipo, valor, línea)] y la lista de errores (opción --tokens)."""
    errores = []
    lx = LexicoDUOXC(errores)
    lx.lexer.input(texto)
    salida = []
    while True:
        tok = lx.lexer.token()
        if not tok:
            break
        salida.append((tok.type, tok.value, tok.lineno))
    return salida, errores
