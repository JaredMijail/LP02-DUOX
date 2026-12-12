"""
sintactico.py - Analizador sintáctico de DUOXC con PLY (yacc.py, LALR(1)).

Cada función p_* es una regla de la gramática libre de contexto (en su
docstring, en notación BNF) y su cuerpo es la ACCIÓN SEMÁNTICA que se ejecuta
al reducir esa regla: construye el nodo correspondiente del AST (arbol.py),
igual que $$ = ... en un archivo .y de YACC/Bison.

Gramática (resumen; la completa está en las reglas de abajo y en README.md):

  programa      -> decl_global*
  decl_global   -> def_struct | def_funcion | decl_var | def_const
  def_funcion   -> 'func' ID '(' params ')' ':' tipo_ret bloque
                 | 'proc' ID '(' params ')' bloque
                 | 'interrupt' 'proc' ID '(' ')' bloque
  sentencia     -> decl_var | asignacion ';' | llamada ';' | si | mientras | para
                 | 'return' [expr] ';' | 'break' ';' | 'continue' ';' | imprimir
                 | 'halt' ';' | 'free' '(' expr ')' ';' | bloque_asm | bloque
  si            -> 'if' expr 'do' sentencias ('elif' expr 'do' sentencias)*
                   ['else' sentencias] 'fi'
  mientras      -> 'while' expr 'do' sentencias 'done'
  para          -> 'for' ID 'in' expr 'do' sentencias 'done'
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "03_ensamblador"))

import ply.yacc as yacc  # noqa: E402

import arbol as A  # noqa: E402
from lexico import LexicoDUOXC, tokens  # noqa: E402,F401


class SintacticoDUOXC:
    tokens = tokens

    # Precedencia y asociatividad (de menor a mayor), como %left/%right de YACC
    precedence = (
        ("left", "KW_OR", "OP_LOR"),
        ("left", "KW_AND", "OP_LAND"),
        ("right", "KW_NOT"),
        ("nonassoc", "OP_EQ", "OP_NEQ", "OP_LT", "OP_GT", "OP_LE", "OP_GE"),
        ("left", "OP_BOR"),
        ("left", "OP_BXOR"),
        ("left", "OP_BAND"),
        ("left", "OP_SHL", "OP_SHR"),
        ("left", "OP_PLUS", "OP_MINUS"),
        ("left", "OP_MUL", "OP_DIV", "OP_MOD"),
        ("right", "UNARIO"),
        ("right", "OP_POW"),
    )

    def __init__(self, errores, depurar=False):
        self.errores = errores
        self.lexico = LexicoDUOXC(errores)
        self.parser = yacc.yacc(module=self, start="programa", debug=depurar,
                                errorlog=yacc.NullLogger() if not depurar else yacc.PlyLogger(sys.stderr),
                                debugfile=os.path.join(AQUI, "parser.out"))

    def analizar(self, texto):
        self.lexico.lexer.lineno = 1
        return self.parser.parse(texto, lexer=self.lexico.lexer, tracking=True)

    # ================================================================ programa
    def p_programa(self, p):
        "programa : decls_globales"
        p[0] = A.Programa(p[1], linea=1)

    def p_decls_globales(self, p):
        """decls_globales : decls_globales decl_global
                          | empty"""
        if len(p) == 2:
            p[0] = []
        else:
            p[0] = p[1] + ([p[2]] if p[2] is not None else [])

    def p_decl_global(self, p):
        """decl_global : def_struct
                       | def_funcion
                       | decl_var
                       | def_const"""
        p[0] = p[1]

    def p_decl_global_error(self, p):
        "decl_global : error SEMI"
        p[0] = None

    def p_empty(self, p):
        "empty :"
        p[0] = None

    # ------------------------------------------------------- constantes ::
    def p_def_const(self, p):
        "def_const : ID DCOLON ID OP_ASSIGN expr SEMI"
        p[0] = A.DefConst(p[1], p[3], p[5], linea=p.lineno(1))

    # ----------------------------------------------------------- structs
    def p_def_struct(self, p):
        """def_struct : KW_STRUCT ID LBRACE campos RBRACE SEMI
                      | KW_STRUCT ID LBRACE campos RBRACE"""
        p[0] = A.DefStruct(p[2], p[4], linea=p.lineno(1))

    def p_campos(self, p):
        """campos : campos campo
                  | campo"""
        p[0] = p[1] + [p[2]] if len(p) == 3 else [p[1]]

    def p_campo(self, p):
        "campo : tipo ID SEMI"
        p[0] = (p[1], p[2], p.lineno(2))

    def p_campo_arreglo(self, p):
        "campo : KW_ARRAY tipo ID dims SEMI"
        p[2].dims = p[4]
        p[0] = (p[2], p[3], p.lineno(3))

    # ------------------------------------------------------------ tipos
    def p_tipo_base(self, p):
        """tipo_base : KW_INT
                     | KW_FLOAT
                     | KW_CHAR
                     | KW_BOOL
                     | KW_STRING
                     | ID"""
        p[0] = A.TipoSint(p[1], 0, [], linea=p.lineno(1))

    def p_tipo(self, p):
        """tipo : tipo_base
                | tipo OP_MUL"""
        if len(p) == 3:
            p[1].punteros += 1
        p[0] = p[1]

    def p_tipo_ret(self, p):
        """tipo_ret : tipo
                    | KW_VOID"""
        p[0] = p[1] if isinstance(p[1], A.TipoSint) else A.TipoSint("void", 0, [],
                                                                     linea=p.lineno(1))

    def p_dims(self, p):
        """dims : OP_LBRACKET expr OP_RBRACKET
                | OP_LBRACKET expr OP_RBRACKET OP_LBRACKET expr OP_RBRACKET"""
        p[0] = [p[2]] if len(p) == 4 else [p[2], p[5]]

    # --------------------------------------------------------- funciones
    def p_def_funcion(self, p):
        "def_funcion : KW_FUNC ID LPAREN params RPAREN COLON tipo_ret bloque"
        p[0] = A.Funcion("func", p[2], p[4], p[7], p[8].sentencias, False, linea=p.lineno(1))

    def p_def_procedimiento(self, p):
        "def_funcion : KW_PROC ID LPAREN params RPAREN bloque"
        p[0] = A.Funcion("proc", p[2], p[4], A.TipoSint("void", 0, []), p[6].sentencias, False,
                         linea=p.lineno(1))

    def p_def_interrupcion(self, p):
        "def_funcion : KW_INTERRUPT KW_PROC ID LPAREN RPAREN bloque"
        p[0] = A.Funcion("proc", p[3], [], A.TipoSint("void", 0, []), p[6].sentencias, True,
                         linea=p.lineno(1))

    def p_params(self, p):
        """params : lista_params
                  | empty"""
        p[0] = p[1] or []

    def p_lista_params(self, p):
        """lista_params : lista_params COMMA param
                        | param"""
        p[0] = p[1] + [p[3]] if len(p) == 4 else [p[1]]

    def p_param(self, p):
        "param : tipo ID"
        p[0] = A.Param(p[1], p[2], linea=p.lineno(2))

    def p_param_arreglo(self, p):
        """param : KW_ARRAY tipo ID dims
                 | KW_MATRIX tipo ID dims"""
        p[2].dims = p[4]
        if p[1] == "matrix" and len(p[4]) != 2:
            self.errores.append(f"línea {p.lineno(1)}: error sintáctico: una matrix lleva "
                                "dos dimensiones [filas][columnas]")
        p[0] = A.Param(p[2], p[3], linea=p.lineno(3))

    def p_bloque(self, p):
        "bloque : LBRACE sentencias RBRACE"
        p[0] = A.Bloque(p[2], linea=p.lineno(1))

    # ======================================================== sentencias
    def p_sentencias(self, p):
        """sentencias : sentencias sentencia
                      | empty"""
        if len(p) == 2:
            p[0] = []
        else:
            p[0] = p[1] + ([p[2]] if p[2] is not None else [])

    def p_sentencia(self, p):
        """sentencia : decl_var
                     | si
                     | mientras
                     | para
                     | imprimir
                     | bloque_asm
                     | bloque"""
        p[0] = p[1]

    def p_sentencia_error(self, p):
        "sentencia : error SEMI"
        p[0] = None

    # ------------------------------------------------ declaración de variables
    def p_decl_var(self, p):
        """decl_var : tipo ID SEMI
                    | tipo ID OP_ASSIGN expr SEMI"""
        p[0] = A.DeclVar(p[1], p[2], p[4] if len(p) == 6 else None, linea=p.lineno(2))

    def p_decl_arreglo(self, p):
        """decl_var : KW_ARRAY tipo ID dims SEMI
                    | KW_ARRAY tipo ID dims OP_ASSIGN LBRACE lista_expr RBRACE SEMI
                    | KW_MATRIX tipo ID dims SEMI
                    | KW_MATRIX tipo ID dims OP_ASSIGN LBRACE lista_expr RBRACE SEMI"""
        p[2].dims = p[4]
        if p[1] == "matrix" and len(p[4]) != 2:
            self.errores.append(f"línea {p.lineno(1)}: error sintáctico: una matrix lleva "
                                "dos dimensiones [filas][columnas]")
        if p[1] == "array" and len(p[4]) != 1:
            self.errores.append(f"línea {p.lineno(1)}: error sintáctico: un array lleva una "
                                "dimensión; use matrix para dos")
        init = A.InitLista(p[7], linea=p.lineno(6)) if len(p) == 10 else None
        p[0] = A.DeclVar(p[2], p[3], init, linea=p.lineno(3))

    # ---------------------------------------------------------- asignación
    def p_sentencia_asignacion(self, p):
        """sentencia : destino OP_ASSIGN expr SEMI
                     | destino OP_PLUS_EQ expr SEMI
                     | destino OP_MINUS_EQ expr SEMI
                     | destino OP_MUL_EQ expr SEMI
                     | destino OP_DIV_EQ expr SEMI
                     | destino OP_MOD_EQ expr SEMI"""
        p[0] = A.Asignacion(p[1], p[2], p[3], linea=p.lineno(2))

    def p_destino(self, p):
        """destino : postfija
                   | OP_MUL unaria %prec UNARIO"""
        p[0] = p[1] if len(p) == 2 else A.Deref(p[2], linea=p.lineno(1))

    def p_sentencia_expr(self, p):
        "sentencia : postfija SEMI"
        p[0] = A.ExprSentencia(p[1], linea=p[1].linea)

    # ------------------------------------------------------ control de flujo
    def p_si(self, p):
        "si : KW_IF expr KW_DO sentencias ramas_elif rama_else KW_FI"
        p[0] = A.Si([(p[2], p[4])] + p[5], p[6], linea=p.lineno(1))

    def p_ramas_elif(self, p):
        """ramas_elif : ramas_elif KW_ELIF expr KW_DO sentencias
                      | empty"""
        p[0] = [] if len(p) == 2 else p[1] + [(p[3], p[5])]

    def p_rama_else(self, p):
        """rama_else : KW_ELSE sentencias
                     | empty"""
        p[0] = p[2] if len(p) == 3 else None

    def p_mientras(self, p):
        "mientras : KW_WHILE expr KW_DO sentencias KW_DONE"
        p[0] = A.Mientras(p[2], p[4], linea=p.lineno(1))

    def p_para(self, p):
        "para : KW_FOR ID KW_IN expr KW_DO sentencias KW_DONE"
        p[0] = A.Para(p[2], p[4], p[6], linea=p.lineno(1))

    def p_sentencia_salto(self, p):
        """sentencia : KW_BREAK SEMI
                     | KW_CONTINUE SEMI
                     | KW_HALT SEMI"""
        clase = {"break": A.Romper, "continue": A.Continuar, "halt": A.Detener}[p[1]]
        p[0] = clase(linea=p.lineno(1))

    def p_sentencia_return(self, p):
        """sentencia : KW_RETURN expr SEMI
                     | KW_RETURN SEMI"""
        p[0] = A.Retornar(p[2] if len(p) == 4 else None, linea=p.lineno(1))

    def p_sentencia_free(self, p):
        "sentencia : KW_FREE LPAREN expr RPAREN SEMI"
        p[0] = A.Liberar(p[3], linea=p.lineno(1))

    # ------------------------------------------------------------- E/S
    def p_imprimir(self, p):
        """imprimir : KW_PRINT LPAREN args RPAREN SEMI
                    | KW_PRINTLN LPAREN args RPAREN SEMI"""
        p[0] = A.Imprimir(p[3], p[1] == "println", linea=p.lineno(1))

    # ------------------------------------------------------ ensamblador inline
    def p_bloque_asm(self, p):
        "bloque_asm : KW_ASM LBRACE instrs_asm RBRACE"
        p[0] = A.BloqueAsm(p[3], linea=p.lineno(1))

    def p_instrs_asm(self, p):
        """instrs_asm : instrs_asm instr_asm
                      | empty"""
        p[0] = [] if len(p) == 2 else p[1] + [p[2]]

    def p_instr_asm(self, p):
        """instr_asm : ASM_INSTR
                     | ASM_INSTR operando_asm"""
        p[0] = A.InstrAsm(p[1], p[2] if len(p) == 3 else None, linea=p.lineno(1))

    def p_instr_asm_bloque(self, p):
        "instr_asm : ASM_INSTR operando_asm COMMA operando_asm"
        p[0] = A.InstrAsm(p[1], [p[2], p[4]], linea=p.lineno(1))

    def p_operando_asm(self, p):
        """operando_asm : LIT_INT
                        | LIT_HEX
                        | LIT_BIN
                        | LIT_CHAR
                        | OP_MINUS LIT_INT
                        | ID
                        | ID DCOLON ID"""
        if len(p) == 3:
            p[0] = -p[2]
        elif len(p) == 4:
            p[0] = (p[1], p[3])
        else:
            p[0] = p[1]

    # ======================================================== expresiones
    def p_expr_binaria(self, p):
        """expr : expr KW_OR expr
                | expr OP_LOR expr
                | expr KW_AND expr
                | expr OP_LAND expr
                | expr OP_EQ expr
                | expr OP_NEQ expr
                | expr OP_LT expr
                | expr OP_GT expr
                | expr OP_LE expr
                | expr OP_GE expr
                | expr OP_BOR expr
                | expr OP_BXOR expr
                | expr OP_BAND expr
                | expr OP_SHL expr
                | expr OP_SHR expr
                | expr OP_PLUS expr
                | expr OP_MINUS expr
                | expr OP_MUL expr
                | expr OP_DIV expr
                | expr OP_MOD expr"""
        op = {"or": "||", "and": "&&"}.get(p[2], p[2])
        p[0] = A.Binaria(op, p[1], p[3], linea=p.lineno(2))

    def p_expr_not(self, p):
        "expr : KW_NOT expr"
        p[0] = A.Unaria("!", p[2], linea=p.lineno(1))

    def p_expr_unaria(self, p):
        "expr : unaria"
        p[0] = p[1]

    def p_unaria(self, p):
        """unaria : OP_MINUS unaria %prec UNARIO
                  | OP_PLUS unaria %prec UNARIO
                  | OP_BNOT unaria %prec UNARIO
                  | OP_LNOT unaria %prec UNARIO"""
        if p[1] == "+":
            p[0] = p[2]
        else:
            p[0] = A.Unaria(p[1], p[2], linea=p.lineno(1))

    def p_unaria_direccion(self, p):
        "unaria : OP_BAND unaria %prec UNARIO"
        p[0] = A.Direccion(p[2], linea=p.lineno(1))

    def p_unaria_deref(self, p):
        "unaria : OP_MUL unaria %prec UNARIO"
        p[0] = A.Deref(p[2], linea=p.lineno(1))

    def p_unaria_potencia(self, p):
        """unaria : potencia"""
        p[0] = p[1]

    def p_potencia(self, p):
        """potencia : postfija OP_POW unaria
                    | postfija"""
        p[0] = p[1] if len(p) == 2 else A.Binaria("**", p[1], p[3], linea=p.lineno(2))

    # ------------------------------------------------------------ postfijas
    def p_postfija_primaria(self, p):
        "postfija : primaria"
        p[0] = p[1]

    def p_postfija_indice(self, p):
        "postfija : postfija OP_LBRACKET expr OP_RBRACKET"
        p[0] = A.Indice(p[1], p[3], linea=p.lineno(2))

    def p_postfija_campo(self, p):
        """postfija : postfija OP_DOT ID
                    | postfija OP_ARROW ID"""
        p[0] = A.Campo(p[1], p[3], p[2] == "->", linea=p.lineno(2))

    def p_postfija_llamada(self, p):
        "postfija : ID LPAREN args RPAREN"
        p[0] = A.Llamada(p[1], p[3], linea=p.lineno(1))

    def p_args(self, p):
        """args : lista_expr
                | empty"""
        p[0] = p[1] or []

    def p_lista_expr(self, p):
        """lista_expr : lista_expr COMMA expr
                      | expr"""
        p[0] = p[1] + [p[3]] if len(p) == 4 else [p[1]]

    # ------------------------------------------------------------ primarias
    def p_primaria_id(self, p):
        "primaria : ID"
        p[0] = A.Ident(p[1], linea=p.lineno(1))

    def p_primaria_ambito(self, p):
        "primaria : ID DCOLON ID"
        p[0] = A.Ambito(p[1], p[3], linea=p.lineno(1))

    def p_primaria_parentesis(self, p):
        "primaria : LPAREN expr RPAREN"
        p[0] = p[2]

    def p_primaria_entero(self, p):
        """primaria : LIT_INT
                    | LIT_HEX
                    | LIT_BIN"""
        p[0] = A.Literal(p[1], "int", linea=p.lineno(1))

    def p_primaria_flotante(self, p):
        "primaria : LIT_FLOAT"
        p[0] = A.Literal(p[1], "float", linea=p.lineno(1))

    def p_primaria_caracter(self, p):
        "primaria : LIT_CHAR"
        p[0] = A.Literal(p[1], "char", linea=p.lineno(1))

    def p_primaria_cadena(self, p):
        "primaria : LIT_STR"
        p[0] = A.Literal(p[1], "string", linea=p.lineno(1))

    def p_primaria_booleana(self, p):
        """primaria : KW_TRUE
                    | KW_FALSE"""
        p[0] = A.Literal(p[1] == "true", "bool", linea=p.lineno(1))

    def p_primaria_null(self, p):
        "primaria : KW_NULL"
        p[0] = A.Literal(0, "null", linea=p.lineno(1))

    def p_primaria_input(self, p):
        "primaria : KW_INPUT LPAREN RPAREN"
        p[0] = A.Entrada(linea=p.lineno(1))

    def p_primaria_new(self, p):
        "primaria : KW_NEW tipo_base"
        p[0] = A.Nuevo(p[2], linea=p.lineno(1))

    def p_primaria_sizeof(self, p):
        "primaria : KW_SIZEOF LPAREN tipo RPAREN"
        p[0] = A.TamanoDe(p[3], linea=p.lineno(1))

    def p_primaria_conversion(self, p):
        """primaria : KW_INT LPAREN expr RPAREN
                    | KW_FLOAT LPAREN expr RPAREN
                    | KW_CHAR LPAREN expr RPAREN
                    | KW_BOOL LPAREN expr RPAREN"""
        p[0] = A.Conversion(p[1], p[3], linea=p.lineno(1))

    # ------------------------------------------------------------- errores
    def p_error(self, p):
        if p is None:
            self.errores.append("fin de archivo: error sintáctico: el programa termina de "
                                "forma inesperada (¿falta '}', 'fi' o 'done'?)")
            return
        valor = p.value if p.type not in ("LIT_STR",) else f'"{p.value}"'
        pista = ""
        previo = self.lexico.anterior
        if previo is not None and previo.lineno < p.lineno and previo.type not in (
                "SEMI", "LBRACE", "RBRACE", "KW_DO", "KW_ELSE", "KW_FI", "KW_DONE"):
            pista = f" (¿falta ';' al final de la línea {previo.lineno}?)"
        self.errores.append(f"línea {p.lineno}: error sintáctico cerca de '{valor}' "
                            f"(token {p.type}){pista}")
