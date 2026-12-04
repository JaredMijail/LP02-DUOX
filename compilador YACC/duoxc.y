%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tabla_simbolos.h"

extern int yylex(void);
extern int yylineno;
extern char *yytext;
void yyerror(const char *s);

/* Contador global de etiquetas para saltos */
static int label_counter = 0;
int nuevo_label(void) { return ++label_counter; }

/* Emisión simple de código ensamblador DUOX */
void emitir(const char *op, const char *arg) {
    if (arg && strlen(arg) > 0) {
        printf("    %-15s %s\n", op, arg);
    } else {
        printf("    %s\n", op);
    }
}

void emitir_label(int lbl) {
    printf("L%d:\n", lbl);
}

void emitir_nombre_label(const char *name) {
    printf("%s:\n", name);
}

%}

/* Declaración de la unión semántica */
%union {
    int ival;
    double fval;
    char *sval;
    int label;
}

/* --- TOKENS (Iniciando en 258 para interoperabilidad con Bison/Yacc) --- */

/* Palabras clave */
%token TOKEN_KW_IF TOKEN_KW_ELIF TOKEN_KW_ELSE TOKEN_KW_FI
%token TOKEN_KW_WHILE TOKEN_KW_DO TOKEN_KW_DONE TOKEN_KW_FOR TOKEN_KW_IN
%token TOKEN_KW_BREAK TOKEN_KW_CONTINUE TOKEN_KW_RETURN TOKEN_KW_HALT
%token TOKEN_KW_INT TOKEN_KW_FLOAT TOKEN_KW_CHAR TOKEN_KW_BOOL TOKEN_KW_STRING TOKEN_KW_VOID
%token TOKEN_KW_STRUCT TOKEN_KW_ARRAY TOKEN_KW_MATRIX
%token TOKEN_KW_TRUE TOKEN_KW_FALSE TOKEN_KW_NULL
%token TOKEN_KW_PRINT TOKEN_KW_PRINTLN TOKEN_KW_INPUT
%token TOKEN_KW_FUNC TOKEN_KW_PROC TOKEN_KW_ASM TOKEN_KW_INTERRUPT
%token TOKEN_KW_AND TOKEN_KW_OR TOKEN_KW_NOT TOKEN_KW_NEW TOKEN_KW_FREE TOKEN_KW_SIZEOF

/* Literales e Identificadores */
%token <sval> TOKEN_ID TOKEN_ID_TIPO TOKEN_LIT_STR
%token <ival> TOKEN_LIT_INT TOKEN_LIT_HEX TOKEN_LIT_BIN TOKEN_LIT_CHAR
%token <fval> TOKEN_LIT_FLOAT

/* Operadores de Asignación y Puntuación */
%token TOKEN_OP_ASSIGN TOKEN_OP_PLUS_EQ TOKEN_OP_MINUS_EQ TOKEN_OP_MUL_EQ TOKEN_OP_DIV_EQ TOKEN_OP_MOD_EQ
%token TOKEN_OP_LOR TOKEN_OP_LAND TOKEN_OP_BOR TOKEN_OP_BXOR TOKEN_OP_BAND
%token TOKEN_OP_EQ TOKEN_OP_NEQ TOKEN_OP_LT TOKEN_OP_GT TOKEN_OP_LE TOKEN_OP_GE
%token TOKEN_OP_SHL TOKEN_OP_SHR TOKEN_OP_PLUS TOKEN_OP_MINUS TOKEN_OP_MUL TOKEN_OP_DIV TOKEN_OP_MOD
%token TOKEN_OP_POW TOKEN_OP_LNOT TOKEN_OP_BNOT TOKEN_OP_AMP TOKEN_OP_DOT TOKEN_OP_ARROW
%token TOKEN_LPAREN TOKEN_RPAREN TOKEN_LBRACKET TOKEN_RBRACKET TOKEN_LBRACE TOKEN_RBRACE
%token TOKEN_SEMICOLON TOKEN_COMMA TOKEN_COLON TOKEN_DCOLON TOKEN_AT

/* Opcodes Inline DUOX (@asm_...) */
%token TOKEN_ASM_NOP TOKEN_ASM_ADD TOKEN_ASM_SUB TOKEN_ASM_MUL TOKEN_ASM_DIV TOKEN_ASM_MOD
%token TOKEN_ASM_AND TOKEN_ASM_OR TOKEN_ASM_XOR TOKEN_ASM_NOT TOKEN_ASM_SHL TOKEN_ASM_SHR
%token TOKEN_ASM_PUSH TOKEN_ASM_POP TOKEN_ASM_DUP TOKEN_ASM_SWAP
%token TOKEN_ASM_LOAD_OFF TOKEN_ASM_STORE_OFF TOKEN_ASM_LOAD_IMM TOKEN_ASM_LOAD TOKEN_ASM_STORE
%token TOKEN_ASM_JMP TOKEN_ASM_JZ TOKEN_ASM_JNZ TOKEN_ASM_JGT TOKEN_ASM_JLT TOKEN_ASM_CALL TOKEN_ASM_RET TOKEN_ASM_HALT
%token TOKEN_ASM_CORE_START TOKEN_ASM_CORE_YIELD TOKEN_ASM_GET_CORE TOKEN_ASM_LOCK TOKEN_ASM_UNLOCK
%token TOKEN_ASM_IN_PORT TOKEN_ASM_OUT_PORT TOKEN_ASM_NET_SEND TOKEN_ASM_NET_RECV TOKEN_ASM_NET_STAT TOKEN_ASM_OUT
%token TOKEN_ASM_CACHE_FLUSH TOKEN_ASM_MEM_COPY TOKEN_ASM_SET_FLAGS TOKEN_ASM_GET_FLAGS
%token TOKEN_ASM_INT TOKEN_ASM_IRET TOKEN_ASM_EI TOKEN_ASM_DI

/* --- Precedencia y Asociatividad (Según Sección 4 de gramatica_duoxc.md) --- */
%right TOKEN_OP_ASSIGN TOKEN_OP_PLUS_EQ TOKEN_OP_MINUS_EQ TOKEN_OP_MUL_EQ TOKEN_OP_DIV_EQ TOKEN_OP_MOD_EQ
%left  TOKEN_OP_LOR TOKEN_KW_OR
%left  TOKEN_OP_LAND TOKEN_KW_AND
%left  TOKEN_OP_BOR
%left  TOKEN_OP_BXOR
%left  TOKEN_OP_BAND
%left  TOKEN_OP_EQ TOKEN_OP_NEQ
%left  TOKEN_OP_LT TOKEN_OP_GT TOKEN_OP_LE TOKEN_OP_GE
%left  TOKEN_OP_SHL TOKEN_OP_SHR
%left  TOKEN_OP_PLUS TOKEN_OP_MINUS
%left  TOKEN_OP_MUL TOKEN_OP_DIV TOKEN_OP_MOD
%right TOKEN_OP_POW
%right UNARY TOKEN_OP_LNOT TOKEN_KW_NOT TOKEN_OP_BNOT TOKEN_OP_AMP TOKEN_KW_FREE
%left  TOKEN_OP_DOT TOKEN_OP_ARROW TOKEN_LBRACKET TOKEN_LPAREN

%type <label> elifBranch

%%

/* ==================================================================
   Programa y unidades de nivel superior
   ================================================================== */

program:
    /* vacío */
    | program topLevelItem
    ;

topLevelItem:
    annotation topLevelItem
    | structDeclaration
    | routineDefinition
    | declaration
    | statement
    ;

annotation:
    TOKEN_AT qualifiedName
    | TOKEN_AT qualifiedName TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    ;

/* ==================================================================
   Tipos y declaraciones
   ================================================================== */

typeSpec:
    optArrayMatrixPrefix baseType
    ;

optArrayMatrixPrefix:
    /* vacío */
    | optArrayMatrixPrefix TOKEN_KW_ARRAY
    | optArrayMatrixPrefix TOKEN_KW_MATRIX
    ;

typeRef:
    typeSpec optPointers
    ;

optPointers:
    /* vacío */
    | optPointers TOKEN_OP_MUL
    ;

baseType:
    scalarType
    | definedType
    | TOKEN_KW_STRUCT structName
    ;

scalarType:
    TOKEN_KW_INT
    | TOKEN_KW_FLOAT
    | TOKEN_KW_CHAR
    | TOKEN_KW_BOOL
    | TOKEN_KW_STRING
    | TOKEN_KW_VOID
    ;

definedType:
    TOKEN_ID_TIPO
    | TOKEN_ID_TIPO TOKEN_DCOLON identifier
    ;

structName:
    identifier
    | TOKEN_ID_TIPO
    | identifier TOKEN_DCOLON identifier
    | TOKEN_ID_TIPO TOKEN_DCOLON identifier
    ;

qualifiedName:
    identifier
    | qualifiedName TOKEN_DCOLON identifier
    ;

identifier:
    TOKEN_ID
    ;

structDeclaration:
    TOKEN_KW_STRUCT structName structBody
    | TOKEN_KW_STRUCT structName TOKEN_SEMICOLON
    ;

structBody:
    TOKEN_LBRACE fieldDeclarationList TOKEN_RBRACE optSemicolon
    {
        /* Registro del struct como nuevo tipo reconocido */
        registrar_tipo_struct($<sval>-1 ? $<sval>-1 : "AnonStruct");
    }
    ;

fieldDeclarationList:
    /* vacío */
    | fieldDeclarationList fieldDeclaration
    ;

fieldDeclaration:
    typeSpec declaratorList TOKEN_SEMICOLON
    ;

declaration:
    typeSpec declaratorList TOKEN_SEMICOLON
    ;

declaratorList:
    declarator
    | declaratorList TOKEN_COMMA declarator
    ;

declarator:
    optPointers identifier optArrayDimensions optInitializer
    {
        insertar_variable($2, TIPO_INT);
    }
    ;

optArrayDimensions:
    /* vacío */
    | arrayDimensions
    ;

arrayDimensions:
    TOKEN_LBRACKET expression TOKEN_RBRACKET
    | arrayDimensions TOKEN_LBRACKET expression TOKEN_RBRACKET
    ;

optInitializer:
    /* vacío */
    | TOKEN_OP_ASSIGN initializer
    ;

initializer:
    expression
    | TOKEN_LBRACE optInitializerList TOKEN_RBRACE
    ;

optInitializerList:
    /* vacío */
    | initializerList
    ;

initializerList:
    initializer
    | initializerList TOKEN_COMMA initializer
    ;

/* ==================================================================
   Subprogramas
   ================================================================== */

routineDefinition:
    optInterrupt routineHeader compoundStatement
    {
        emitir("RET", NULL);
        salir_ambito();
    }
    ;

optInterrupt:
    /* vacío */
    | TOKEN_KW_INTERRUPT
    ;

routineHeader:
    TOKEN_KW_FUNC identifier TOKEN_LPAREN optParameterList TOKEN_RPAREN TOKEN_COLON typeRef
    {
        insertar_funcion($2, TIPO_INT);
        emitir_nombre_label($2);
        entrar_ambito();
    }
    | TOKEN_KW_PROC identifier TOKEN_LPAREN optParameterList TOKEN_RPAREN
    {
        insertar_funcion($2, TIPO_VOID);
        emitir_nombre_label($2);
        entrar_ambito();
    }
    ;

optParameterList:
    /* vacío */
    | parameterList
    ;

parameterList:
    parameter
    | parameterList TOKEN_COMMA parameter
    ;

parameter:
    typeSpec parameterDeclarator optDefaultParam
    ;

optDefaultParam:
    /* vacío */
    | TOKEN_OP_ASSIGN expression
    ;

parameterDeclarator:
    optPointers identifier optParamArrayDimensions
    {
        insertar_parametro($2, TIPO_INT);
    }
    ;

optParamArrayDimensions:
    /* vacío */
    | optParamArrayDimensions TOKEN_LBRACKET optExpression TOKEN_RBRACKET
    ;

optExpression:
    /* vacío */
    | expression
    ;

/* ==================================================================
   Sentencias
   ================================================================== */

statement:
    compoundStatement
    | ifStatement
    | whileStatement
    | forStatement
    | printStatement
    | asmBlock
    | TOKEN_KW_BREAK TOKEN_SEMICOLON { emitir("/* break */", NULL); }
    | TOKEN_KW_CONTINUE TOKEN_SEMICOLON { emitir("/* continue */", NULL); }
    | TOKEN_KW_RETURN optExpression TOKEN_SEMICOLON { emitir("RET", NULL); }
    | TOKEN_KW_HALT TOKEN_SEMICOLON { emitir("HALT", NULL); }
    | expressionStatement
    | emptyStatement
    ;

statementList:
    /* vacío */
    | statementList blockItem
    ;

blockItem:
    annotation blockItem
    | declaration
    | statement
    ;

compoundStatement:
    TOKEN_LBRACE { entrar_ambito(); } statementList TOKEN_RBRACE { salir_ambito(); }
    ;

expressionStatement:
    expression TOKEN_SEMICOLON
    ;

emptyStatement:
    TOKEN_SEMICOLON
    ;

/* --- Control de flujo: IF / WHILE / FOR --- */

ifStatement:
    TOKEN_KW_IF expression TOKEN_KW_DO
    {
        int lbl_next = nuevo_label();
        emitir("JZ", label_to_str(lbl_next));
        $<label>$ = lbl_next;
    }
    statementList
    {
        int lbl_end = nuevo_label();
        emitir("JMP", label_to_str(lbl_end));
        emitir_label($<label>4);
        $<label>$ = lbl_end;
    }
    optElifList optElseBranch TOKEN_KW_FI
    {
        emitir_label($<label>6);
    }
    ;

optElifList:
    /* vacío */
    | optElifList elifBranch
    ;

elifBranch:
    TOKEN_KW_ELIF expression TOKEN_KW_DO
    {
        int lbl_next = nuevo_label();
        emitir("JZ", label_to_str(lbl_next));
        $<label>$ = lbl_next;
    }
    statementList
    {
        int lbl_end = nuevo_label();
        emitir("JMP", label_to_str(lbl_end));
        emitir_label($<label>4);
        $$ = lbl_end;
    }
    ;

optElseBranch:
    /* vacío */
    | TOKEN_KW_ELSE statementList
    ;

whileStatement:
    TOKEN_KW_WHILE
    {
        int lbl_start = nuevo_label();
        emitir_label(lbl_start);
        $<label>$ = lbl_start;
    }
    expression TOKEN_KW_DO
    {
        int lbl_end = nuevo_label();
        emitir("JZ", label_to_str(lbl_end));
        $<label>$ = lbl_end;
    }
    statementList TOKEN_KW_DONE
    {
        emitir("JMP", label_to_str($<label>2));
        emitir_label($<label>5);
    }
    ;

forStatement:
    TOKEN_KW_FOR forHeader TOKEN_KW_DO statementList TOKEN_KW_DONE
    ;

forHeader:
    identifier TOKEN_KW_IN expression
    | TOKEN_LPAREN optForInit TOKEN_SEMICOLON optExpression TOKEN_SEMICOLON optExpression TOKEN_RPAREN
    ;

optForInit:
    /* vacío */
    | typeSpec declaratorList
    | expression
    ;

printStatement:
    TOKEN_KW_PRINT TOKEN_LPAREN optArgumentList TOKEN_RPAREN TOKEN_SEMICOLON
    {
        emitir("OUT", NULL);
    }
    | TOKEN_KW_PRINTLN TOKEN_LPAREN optArgumentList TOKEN_RPAREN TOKEN_SEMICOLON
    {
        emitir("OUT", NULL);
        emitir("LOAD_IMM", "10"); /* Newline ASCII */
        emitir("OUT", NULL);
    }
    ;

/* ==================================================================
   Ensamblador inline (48 instrucciones nativas de DUOX)
   ================================================================== */

asmBlock:
    TOKEN_KW_ASM TOKEN_LBRACE asmInstructionList TOKEN_RBRACE optSemicolon
    ;

asmInstructionList:
    /* vacío */
    | asmInstructionList asmInstruction
    ;

asmInstruction:
    asmOpcode optAsmOperandList optSemicolon
    ;

optAsmOperandList:
    /* vacío */
    | argumentList
    ;

optSemicolon:
    /* vacío */
    | TOKEN_SEMICOLON
    ;

asmOpcode:
    TOKEN_ASM_NOP            { emitir("NOP", NULL); }
    | TOKEN_ASM_ADD          { emitir("ADD", NULL); }
    | TOKEN_ASM_SUB          { emitir("SUB", NULL); }
    | TOKEN_ASM_MUL          { emitir("MUL", NULL); }
    | TOKEN_ASM_DIV          { emitir("DIV", NULL); }
    | TOKEN_ASM_MOD          { emitir("MOD", NULL); }
    | TOKEN_ASM_AND          { emitir("AND", NULL); }
    | TOKEN_ASM_OR           { emitir("OR", NULL); }
    | TOKEN_ASM_XOR          { emitir("XOR", NULL); }
    | TOKEN_ASM_NOT          { emitir("NOT", NULL); }
    | TOKEN_ASM_SHL          { emitir("SHL", NULL); }
    | TOKEN_ASM_SHR          { emitir("SHR", NULL); }
    | TOKEN_ASM_PUSH         { emitir("PUSH", NULL); }
    | TOKEN_ASM_POP          { emitir("POP", NULL); }
    | TOKEN_ASM_DUP          { emitir("DUP", NULL); }
    | TOKEN_ASM_SWAP         { emitir("SWAP", NULL); }
    | TOKEN_ASM_LOAD_OFF     { emitir("LOAD_OFF", NULL); }
    | TOKEN_ASM_STORE_OFF    { emitir("STORE_OFF", NULL); }
    | TOKEN_ASM_LOAD_IMM     { emitir("LOAD_IMM", NULL); }
    | TOKEN_ASM_LOAD         { emitir("LOAD", NULL); }
    | TOKEN_ASM_STORE        { emitir("STORE", NULL); }
    | TOKEN_ASM_JMP          { emitir("JMP", NULL); }
    | TOKEN_ASM_JZ           { emitir("JZ", NULL); }
    | TOKEN_ASM_JNZ          { emitir("JNZ", NULL); }
    | TOKEN_ASM_JGT          { emitir("JGT", NULL); }
    | TOKEN_ASM_JLT          { emitir("JLT", NULL); }
    | TOKEN_ASM_CALL         { emitir("CALL", NULL); }
    | TOKEN_ASM_RET          { emitir("RET", NULL); }
    | TOKEN_ASM_HALT         { emitir("HALT", NULL); }
    | TOKEN_ASM_CORE_START   { emitir("CORE_START", NULL); }
    | TOKEN_ASM_CORE_YIELD   { emitir("CORE_YIELD", NULL); }
    | TOKEN_ASM_GET_CORE     { emitir("GET_CORE", NULL); }
    | TOKEN_ASM_LOCK         { emitir("LOCK", NULL); }
    | TOKEN_ASM_UNLOCK       { emitir("UNLOCK", NULL); }
    | TOKEN_ASM_IN_PORT      { emitir("IN_PORT", NULL); }
    | TOKEN_ASM_OUT_PORT     { emitir("OUT_PORT", NULL); }
    | TOKEN_ASM_NET_SEND     { emitir("NET_SEND", NULL); }
    | TOKEN_ASM_NET_RECV     { emitir("NET_RECV", NULL); }
    | TOKEN_ASM_NET_STAT     { emitir("NET_STAT", NULL); }
    | TOKEN_ASM_OUT          { emitir("OUT", NULL); }
    | TOKEN_ASM_CACHE_FLUSH  { emitir("CACHE_FLUSH", NULL); }
    | TOKEN_ASM_MEM_COPY     { emitir("MEM_COPY", NULL); }
    | TOKEN_ASM_SET_FLAGS    { emitir("SET_FLAGS", NULL); }
    | TOKEN_ASM_GET_FLAGS    { emitir("GET_FLAGS", NULL); }
    | TOKEN_ASM_INT          { emitir("INT", NULL); }
    | TOKEN_ASM_IRET         { emitir("IRET", NULL); }
    | TOKEN_ASM_EI           { emitir("EI", NULL); }
    | TOKEN_ASM_DI           { emitir("DI", NULL); }
    ;

/* ==================================================================
   Expresiones
   ================================================================== */

expression:
    assignmentExpression
    ;

assignmentExpression:
    logicalOrExpression
    | postfixExpression TOKEN_OP_ASSIGN assignmentExpression
    {
        /* En pila DUOX: TOS es valor, asigna a lvalue */
        emitir("/* assign = */", NULL);
    }
    | postfixExpression TOKEN_OP_PLUS_EQ assignmentExpression
    {
        emitir("ADD", NULL);
    }
    | postfixExpression TOKEN_OP_MINUS_EQ assignmentExpression
    {
        emitir("SUB", NULL);
    }
    | postfixExpression TOKEN_OP_MUL_EQ assignmentExpression
    {
        emitir("MUL", NULL);
    }
    | postfixExpression TOKEN_OP_DIV_EQ assignmentExpression
    {
        emitir("DIV", NULL);
    }
    ;

logicalOrExpression:
    logicalAndExpression
    | logicalOrExpression TOKEN_OP_LOR logicalAndExpression   { emitir("OR", NULL); }
    | logicalOrExpression TOKEN_KW_OR logicalAndExpression    { emitir("OR", NULL); }
    ;

logicalAndExpression:
    bitwiseOrExpression
    | logicalAndExpression TOKEN_OP_LAND bitwiseOrExpression  { emitir("AND", NULL); }
    | logicalAndExpression TOKEN_KW_AND bitwiseOrExpression   { emitir("AND", NULL); }
    ;

bitwiseOrExpression:
    bitwiseXorExpression
    | bitwiseOrExpression TOKEN_OP_BOR bitwiseXorExpression   { emitir("OR", NULL); }
    ;

bitwiseXorExpression:
    bitwiseAndExpression
    | bitwiseXorExpression TOKEN_OP_BXOR bitwiseAndExpression { emitir("XOR", NULL); }
    ;

bitwiseAndExpression:
    equalityExpression
    | bitwiseAndExpression TOKEN_OP_BAND equalityExpression   { emitir("AND", NULL); }
    ;

equalityExpression:
    relationalExpression
    | equalityExpression TOKEN_OP_EQ relationalExpression
    {
        emitir("SUB", NULL);
        /* Si resta == 0, flags.Z = 1 */
    }
    | equalityExpression TOKEN_OP_NEQ relationalExpression
    {
        emitir("SUB", NULL);
    }
    ;

relationalExpression:
    shiftExpression
    | relationalExpression TOKEN_OP_LT shiftExpression { emitir("/* < */", NULL); }
    | relationalExpression TOKEN_OP_GT shiftExpression { emitir("/* > */", NULL); }
    | relationalExpression TOKEN_OP_LE shiftExpression { emitir("/* <= */", NULL); }
    | relationalExpression TOKEN_OP_GE shiftExpression { emitir("/* >= */", NULL); }
    ;

shiftExpression:
    additiveExpression
    | shiftExpression TOKEN_OP_SHL additiveExpression { emitir("SHL", NULL); }
    | shiftExpression TOKEN_OP_SHR additiveExpression { emitir("SHR", NULL); }
    ;

additiveExpression:
    multiplicativeExpression
    | additiveExpression TOKEN_OP_PLUS multiplicativeExpression  { emitir("ADD", NULL); }
    | additiveExpression TOKEN_OP_MINUS multiplicativeExpression { emitir("SUB", NULL); }
    ;

multiplicativeExpression:
    unaryExpression
    | multiplicativeExpression TOKEN_OP_MUL unaryExpression  { emitir("MUL", NULL); }
    | multiplicativeExpression TOKEN_OP_DIV unaryExpression  { emitir("DIV", NULL); }
    | multiplicativeExpression TOKEN_OP_MOD unaryExpression  { emitir("MOD", NULL); }
    ;

unaryExpression:
    primaryExpression
    | TOKEN_OP_PLUS unaryExpression %prec UNARY
    | TOKEN_OP_MINUS unaryExpression %prec UNARY { emitir("LOAD_IMM", "-1"); emitir("MUL", NULL); }
    | TOKEN_OP_LNOT unaryExpression %prec UNARY  { emitir("NOT", NULL); }
    | TOKEN_KW_NOT unaryExpression %prec UNARY   { emitir("NOT", NULL); }
    | TOKEN_OP_BNOT unaryExpression %prec UNARY  { emitir("NOT", NULL); }
    | TOKEN_OP_AMP unaryExpression %prec UNARY
    | TOKEN_OP_MUL unaryExpression %prec UNARY   { emitir("LOAD", NULL); }
    | TOKEN_KW_FREE unaryExpression %prec UNARY
    | powerExpression
    ;

powerExpression:
    postfixExpression
    | postfixExpression TOKEN_OP_POW unaryExpression
    {
        /* Invocación a subrutina Pow o FPU Vector 18 */
        emitir("PUSH", "18");
        emitir("INT", "18");
    }
    ;

postfixExpression:
    primaryExpression
    | postfixExpression TOKEN_LBRACKET expression TOKEN_RBRACKET
    | postfixExpression TOKEN_OP_DOT identifier
    | postfixExpression TOKEN_OP_ARROW identifier
    | postfixExpression TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    {
        emitir("CALL", "subrutina");
    }
    ;

primaryExpression:
    literal
    | qualifiedName
    {
        Symbol *s = buscar_simbolo($1);
        if (s) {
            if (s->es_local) {
                char buf[32];
                sprintf(buf, "%d", s->offset_bp);
                emitir("LOAD_OFF", buf);
            } else {
                emitir("LOAD", s->nombre);
            }
        } else {
            emitir("LOAD", $1);
        }
    }
    | constructorExpression
    | TOKEN_LPAREN expression TOKEN_RPAREN
    | TOKEN_KW_NEW typeSpec optNewDimensions optNewArgs
    | TOKEN_KW_SIZEOF TOKEN_LPAREN sizeofOperand TOKEN_RPAREN
    {
        emitir("LOAD_IMM", "8"); /* 8 bytes (64 bits) por defecto */
    }
    | TOKEN_KW_INPUT TOKEN_LPAREN optExpression TOKEN_RPAREN
    {
        emitir("IN_PORT", "0");
    }
    ;

optNewDimensions:
    /* vacío */
    | TOKEN_LBRACKET expression TOKEN_RBRACKET
    ;

optNewArgs:
    /* vacío */
    | TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    ;

constructorExpression:
    definedType TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    ;

sizeofOperand:
    expression
    | typeRef
    ;

literal:
    intLiteral
    | floatLiteral
    | charLiteral
    | stringLiteral
    | booleanLiteral
    | TOKEN_KW_NULL { emitir("LOAD_IMM", "0"); }
    ;

intLiteral:
    TOKEN_LIT_INT {
        char buf[32];
        sprintf(buf, "%d", $1);
        emitir("LOAD_IMM", buf);
    }
    | TOKEN_LIT_HEX {
        char buf[32];
        sprintf(buf, "0x%X", $1);
        emitir("LOAD_IMM", buf);
    }
    | TOKEN_LIT_BIN {
        char buf[32];
        sprintf(buf, "%d", $1);
        emitir("LOAD_IMM", buf);
    }
    ;

floatLiteral:
    TOKEN_LIT_FLOAT {
        /* Para float IEEE 754 empuja dirección o constante */
        char buf[64];
        sprintf(buf, "%f", $1);
        emitir("LOAD_IMM", buf);
    }
    ;

charLiteral:
    TOKEN_LIT_CHAR {
        char buf[32];
        sprintf(buf, "%d", $1);
        emitir("LOAD_IMM", buf);
    }
    ;

stringLiteral:
    TOKEN_LIT_STR {
        emitir("LOAD_STR", $1);
    }
    ;

booleanLiteral:
    TOKEN_KW_TRUE  { emitir("LOAD_IMM", "1"); }
    | TOKEN_KW_FALSE { emitir("LOAD_IMM", "0"); }
    ;

optArgumentList:
    /* vacío */
    | argumentList
    ;

argumentList:
    expression
    | argumentList TOKEN_COMMA expression
    ;

%%

char* label_to_str(int lbl) {
    static char buf[16];
    sprintf(buf, "L%d", lbl);
    return buf;
}

void yyerror(const char *s) {
    fprintf(stderr, "[ERROR SINTÁCTICO] Línea %d cerca de '%s': %s\n", yylineno, yytext, s);
}
