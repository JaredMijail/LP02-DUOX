%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tabla_simbolos.h"
#include "ast.h"

extern int yylex(void);
extern int yylineno;
extern char *yytext;
extern int total_errores;
void yyerror(const char *s);

ASTNode *raiz_ast = NULL;
%}

%union {
    long long ival;
    double fval;
    char *sval;
    int opval;
    Tipo tipo;
    ASTNode *node;
}

/* --- TOKENS (Iniciando en 258 para interoperabilidad Bison/Yacc) --- */

/* Palabras clave */
%token TOKEN_KW_IF TOKEN_KW_ELIF TOKEN_KW_ELSE TOKEN_KW_FI
%token TOKEN_KW_WHILE TOKEN_KW_DO TOKEN_KW_DONE TOKEN_KW_FOR TOKEN_KW_IN
%token TOKEN_KW_BREAK TOKEN_KW_CONTINUE TOKEN_KW_RETURN TOKEN_KW_HALT
%token TOKEN_KW_INT TOKEN_KW_FLOAT TOKEN_KW_CHAR TOKEN_KW_BOOL TOKEN_KW_STRING TOKEN_KW_VOID
%token TOKEN_KW_STRUCT TOKEN_KW_ARRAY TOKEN_KW_MATRIX
%token <ival> TOKEN_KW_TRUE TOKEN_KW_FALSE TOKEN_KW_NULL
%token TOKEN_KW_PRINT TOKEN_KW_PRINTLN TOKEN_KW_INPUT
%token TOKEN_KW_FUNC TOKEN_KW_PROC TOKEN_KW_ASM TOKEN_KW_INTERRUPT
%token TOKEN_KW_AND TOKEN_KW_OR TOKEN_KW_NOT TOKEN_KW_NEW TOKEN_KW_FREE TOKEN_KW_SIZEOF

/* Literales e Identificadores */
%token <sval> TOKEN_ID TOKEN_ID_TIPO TOKEN_LIT_STR
%token <ival> TOKEN_LIT_INT TOKEN_LIT_HEX TOKEN_LIT_BIN TOKEN_LIT_CHAR
%token <fval> TOKEN_LIT_FLOAT

/* Operadores y Delimitadores */
%token TOKEN_OP_ASSIGN TOKEN_OP_PLUS_EQ TOKEN_OP_MINUS_EQ TOKEN_OP_MUL_EQ TOKEN_OP_DIV_EQ TOKEN_OP_MOD_EQ
%token TOKEN_OP_LOR TOKEN_OP_LAND TOKEN_OP_BOR TOKEN_OP_BXOR
%token TOKEN_OP_EQ TOKEN_OP_NEQ TOKEN_OP_LT TOKEN_OP_GT TOKEN_OP_LE TOKEN_OP_GE
%token TOKEN_OP_SHL TOKEN_OP_SHR TOKEN_OP_PLUS TOKEN_OP_MINUS TOKEN_OP_MUL TOKEN_OP_DIV TOKEN_OP_MOD
%token TOKEN_OP_POW TOKEN_OP_LNOT TOKEN_OP_BNOT TOKEN_OP_AMP TOKEN_OP_DOT TOKEN_OP_ARROW
%token TOKEN_LPAREN TOKEN_RPAREN TOKEN_LBRACKET TOKEN_RBRACKET TOKEN_LBRACE TOKEN_RBRACE
%token TOKEN_SEMICOLON TOKEN_COMMA TOKEN_COLON TOKEN_DCOLON TOKEN_AT

/* 48 Opcodes Inline DUOX (@asm_...) */
%token TOKEN_ASM_NOP TOKEN_ASM_ADD TOKEN_ASM_SUB TOKEN_ASM_MUL TOKEN_ASM_DIV TOKEN_ASM_MOD
%token TOKEN_ASM_AND TOKEN_ASM_OR TOKEN_ASM_XOR TOKEN_ASM_NOT TOKEN_ASM_SHL TOKEN_ASM_SHR
%token TOKEN_ASM_PUSH TOKEN_ASM_POP TOKEN_ASM_DUP TOKEN_ASM_SWAP
%token TOKEN_ASM_LOAD_OFF TOKEN_ASM_STORE_OFF TOKEN_ASM_LOAD_IMM TOKEN_ASM_LOAD TOKEN_ASM_STORE
%token TOKEN_ASM_JMP TOKEN_ASM_JZ TOKEN_ASM_JNZ TOKEN_ASM_JGT TOKEN_ASM_JLT TOKEN_ASM_CALL TOKEN_ASM_RET TOKEN_ASM_HALT
%token TOKEN_ASM_CORE_START TOKEN_ASM_CORE_YIELD TOKEN_ASM_GET_CORE TOKEN_ASM_LOCK TOKEN_ASM_UNLOCK
%token TOKEN_ASM_IN_PORT TOKEN_ASM_OUT_PORT TOKEN_ASM_NET_SEND TOKEN_ASM_NET_RECV TOKEN_ASM_NET_STAT TOKEN_ASM_OUT
%token TOKEN_ASM_CACHE_FLUSH TOKEN_ASM_MEM_COPY TOKEN_ASM_SET_FLAGS TOKEN_ASM_GET_FLAGS
%token TOKEN_ASM_INT TOKEN_ASM_IRET TOKEN_ASM_EI TOKEN_ASM_DI

/* Tipos de No Terminales */
%type <sval> identifier qualifiedName definedType structName asmOpcode
%type <ival> optPointers optInterrupt
%type <opval> assignmentOperator
%type <tipo> scalarType baseType arrayMatrixPrefix typeSpec typeRef
%type <node> program topLevelItemList topLevelItem annotation
%type <node> structDeclaration structBody fieldDeclarationList fieldDeclaration
%type <node> declaration declaratorList declarator optArrayDimensions arrayDimensions
%type <node> optInitializer initializer initializerList optInitializerList
%type <node> routineDefinition functionDefinition procedureDefinition
%type <node> optParameterList parameterList parameter parameterDeclarator optParamArrayDimensions optDefaultParam
%type <node> statement statementList blockItem compoundStatement expressionStatement emptyStatement
%type <node> ifStatement optElifList elifBranch optElseBranch whileStatement forStatement forHeader forInit declarationWithoutSemi printStatement
%type <node> asmBlock asmInstructionList asmInstruction optAsmOperandList
%type <node> expression assignmentExpression logicalOrExpression logicalAndExpression
%type <node> bitwiseOrExpression bitwiseXorExpression bitwiseAndExpression
%type <node> equalityExpression relationalExpression shiftExpression additiveExpression multiplicativeExpression
%type <node> unaryExpression powerExpression postfixExpression primaryExpression
%type <node> constructorExpression sizeofOperand optNewDimensions optNewArgs
%type <node> literal intLiteral floatLiteral charLiteral stringLiteral booleanLiteral
%type <node> optExpression optArgumentList argumentList

%start program

%%

/* ==================================================================
   1. Programa y unidades de nivel superior
   ================================================================== */

program:
    topLevelItemList
    {
        ASTNode *p = ast_new(AST_PROGRAM, 1);
        p->c0 = $1;
        raiz_ast = p;
        $$ = p;
    }
    ;

topLevelItemList:
    /* vacio */
    { $$ = NULL; }
    | topLevelItemList topLevelItem
    { $$ = ast_list_append($1, $2); }
    ;

topLevelItem:
    annotation topLevelItem
    {
        $1->c1 = $2;
        $$ = $1;
    }
    | structDeclaration { $$ = $1; }
    | routineDefinition { $$ = $1; }
    | declaration       { $$ = $1; }
    | statement         { $$ = $1; }
    ;

annotation:
    TOKEN_AT qualifiedName
    {
        ASTNode *n = ast_new(AST_ANNOTATION, yylineno);
        n->sval = $2;
        $$ = n;
    }
    | TOKEN_AT qualifiedName TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_ANNOTATION, yylineno);
        n->sval = $2;
        n->c0 = $4;
        $$ = n;
    }
    ;

/* ==================================================================
   2. Tipos y declaraciones
   ================================================================== */

typeSpec:
    baseType
    { $$ = $1; }
    | arrayMatrixPrefix baseType
    {
        Tipo res = $2;
        res.elem_base = $2.base;
        if ($2.base == TIPO_STRUCT) {
            strncpy(res.elem_struct, $2.nombre_struct, 63);
        }
        res.base = $1.base;
        $$ = res;
    }
    ;

arrayMatrixPrefix:
    TOKEN_KW_ARRAY
    { $$ = crear_tipo_primitivo(TIPO_ARRAY); }
    | TOKEN_KW_MATRIX
    { $$ = crear_tipo_primitivo(TIPO_MATRIX); }
    | arrayMatrixPrefix TOKEN_KW_ARRAY
    { $$ = $1; }
    | arrayMatrixPrefix TOKEN_KW_MATRIX
    { $$ = crear_tipo_primitivo(TIPO_MATRIX); }
    ;

typeRef:
    typeSpec optPointers
    {
        Tipo t = $1;
        if ($2 > 0) t = crear_tipo_puntero(t, (int)$2);
        $$ = t;
    }
    ;

optPointers:
    /* vacio */
    { $$ = 0; }
    | optPointers TOKEN_OP_MUL
    { $$ = $1 + 1; }
    ;

baseType:
    scalarType
    { $$ = $1; }
    | definedType
    {
        $$ = crear_tipo_struct($1);
        free($1);
    }
    | TOKEN_KW_STRUCT structName
    {
        $$ = crear_tipo_struct($2);
        free($2);
    }
    ;

scalarType:
    TOKEN_KW_INT    { $$ = crear_tipo_primitivo(TIPO_INT); }
    | TOKEN_KW_FLOAT  { $$ = crear_tipo_primitivo(TIPO_FLOAT); }
    | TOKEN_KW_CHAR   { $$ = crear_tipo_primitivo(TIPO_CHAR); }
    | TOKEN_KW_BOOL   { $$ = crear_tipo_primitivo(TIPO_BOOL); }
    | TOKEN_KW_STRING { $$ = crear_tipo_primitivo(TIPO_STRING); }
    | TOKEN_KW_VOID   { $$ = crear_tipo_primitivo(TIPO_VOID); }
    ;

definedType:
    TOKEN_ID_TIPO
    { $$ = $1; }
    | definedType TOKEN_DCOLON identifier
    {
        $$ = ast_concat_scope($1, $3);
        free($1);
        free($3);
    }
    ;

structName:
    identifier
    { $$ = $1; }
    | TOKEN_ID_TIPO
    { $$ = $1; }
    | structName TOKEN_DCOLON identifier
    {
        $$ = ast_concat_scope($1, $3);
        free($1);
        free($3);
    }
    ;

qualifiedName:
    identifier
    { $$ = $1; }
    | qualifiedName TOKEN_DCOLON identifier
    {
        $$ = ast_concat_scope($1, $3);
        free($1);
        free($3);
    }
    ;

identifier:
    TOKEN_ID
    { $$ = $1; }
    ;

structDeclaration:
    TOKEN_KW_STRUCT structName
    {
        /* Registra tipo inmediatamente para que duoxc.l devuelva TOKEN_ID_TIPO */
        registrar_tipo_struct($2, false);
    }
    structBody
    {
        ASTNode *n = ast_new(AST_STRUCT_DECL, yylineno);
        n->sval = $2;
        n->c0 = $4;
        n->flag = false; /* Tiene cuerpo */
        $$ = n;
    }
    | TOKEN_KW_STRUCT structName TOKEN_SEMICOLON
    {
        registrar_tipo_struct($2, false);
        ASTNode *n = ast_new(AST_STRUCT_DECL, yylineno);
        n->sval = $2;
        n->flag = true; /* Declaracion adelantada */
        $$ = n;
    }
    ;

structBody:
    TOKEN_LBRACE fieldDeclarationList TOKEN_RBRACE optSemicolon
    { $$ = $2; }
    ;

fieldDeclarationList:
    /* vacio */
    { $$ = NULL; }
    | fieldDeclarationList fieldDeclaration
    { $$ = ast_list_append($1, $2); }
    ;

fieldDeclaration:
    typeSpec declaratorList TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_FIELD_DECL, yylineno);
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $1;
        n->c0 = tn;
        n->c1 = $2;
        $$ = n;
    }
    ;

declaration:
    typeSpec declaratorList TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_VAR_DECL, yylineno);
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $1;
        n->c0 = tn;
        n->c1 = $2;
        $$ = n;
    }
    ;

declaratorList:
    declarator
    { $$ = $1; }
    | declaratorList TOKEN_COMMA declarator
    { $$ = ast_list_append($1, $3); }
    ;

declarator:
    optPointers identifier optArrayDimensions optInitializer
    {
        ASTNode *n = ast_new(AST_DECLARATOR, yylineno);
        n->ival = $1;
        n->sval = $2;
        n->c0 = $3;
        n->c1 = $4;
        $$ = n;
    }
    ;

optArrayDimensions:
    /* vacio */
    { $$ = NULL; }
    | arrayDimensions
    { $$ = $1; }
    ;

arrayDimensions:
    TOKEN_LBRACKET expression TOKEN_RBRACKET
    { $$ = $2; }
    | arrayDimensions TOKEN_LBRACKET expression TOKEN_RBRACKET
    { $$ = ast_list_append($1, $3); }
    ;

optInitializer:
    /* vacio */
    { $$ = NULL; }
    | TOKEN_OP_ASSIGN initializer
    { $$ = $2; }
    ;

initializer:
    expression
    { $$ = $1; }
    | TOKEN_LBRACE optInitializerList TOKEN_RBRACE
    {
        ASTNode *n = ast_new(AST_INIT_LIST, yylineno);
        n->c0 = $2;
        $$ = n;
    }
    ;

optInitializerList:
    /* vacio */
    { $$ = NULL; }
    | initializerList
    { $$ = $1; }
    ;

initializerList:
    initializer
    { $$ = $1; }
    | initializerList TOKEN_COMMA initializer
    { $$ = ast_list_append($1, $3); }
    ;

/* ==================================================================
   3. Subprogramas
   ================================================================== */

routineDefinition:
    optInterrupt functionDefinition
    {
        $2->flag = ($1 != 0);
        $$ = $2;
    }
    | optInterrupt procedureDefinition
    {
        $2->flag = ($1 != 0);
        $$ = $2;
    }
    ;

optInterrupt:
    /* vacio */
    { $$ = 0; }
    | TOKEN_KW_INTERRUPT
    { $$ = 1; }
    ;

functionDefinition:
    TOKEN_KW_FUNC identifier TOKEN_LPAREN optParameterList TOKEN_RPAREN TOKEN_COLON typeRef compoundStatement
    {
        ASTNode *n = ast_new(AST_FUNC_DECL, yylineno);
        ASTNode *rt = ast_new(AST_TYPE_NODE, yylineno);
        rt->tipo_decl = $7;
        n->is_func = true;
        n->sval = $2;
        n->c0 = $4;
        n->c1 = rt;
        n->c2 = $8;
        $$ = n;
    }
    ;

procedureDefinition:
    TOKEN_KW_PROC identifier TOKEN_LPAREN optParameterList TOKEN_RPAREN compoundStatement
    {
        ASTNode *n = ast_new(AST_FUNC_DECL, yylineno);
        n->is_func = false;
        n->sval = $2;
        n->c0 = $4;
        n->c2 = $6;
        $$ = n;
    }
    ;

optParameterList:
    /* vacio */
    { $$ = NULL; }
    | parameterList
    { $$ = $1; }
    ;

parameterList:
    parameter
    { $$ = $1; }
    | parameterList TOKEN_COMMA parameter
    { $$ = ast_list_append($1, $3); }
    ;

parameter:
    typeSpec parameterDeclarator optDefaultParam
    {
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $1;
        $2->c0 = tn;
        $2->c2 = $3;
        $$ = $2;
    }
    ;

optDefaultParam:
    /* vacio */
    { $$ = NULL; }
    | TOKEN_OP_ASSIGN expression
    { $$ = $2; }
    ;

parameterDeclarator:
    optPointers identifier optParamArrayDimensions
    {
        ASTNode *n = ast_new(AST_PARAM, yylineno);
        n->ival = $1;
        n->sval = $2;
        n->c1 = $3;
        $$ = n;
    }
    ;

optParamArrayDimensions:
    /* vacio */
    { $$ = NULL; }
    | optParamArrayDimensions TOKEN_LBRACKET optExpression TOKEN_RBRACKET
    {
        ASTNode *d = $3 ? $3 : ast_new(AST_LIT_INT, yylineno);
        $$ = ast_list_append($1, d);
    }
    ;

optExpression:
    /* vacio */
    { $$ = NULL; }
    | expression
    { $$ = $1; }
    ;

/* ==================================================================
   4. Sentencias
   ================================================================== */

statement:
    compoundStatement    { $$ = $1; }
    | ifStatement        { $$ = $1; }
    | whileStatement     { $$ = $1; }
    | forStatement       { $$ = $1; }
    | printStatement     { $$ = $1; }
    | asmBlock           { $$ = $1; }
    | TOKEN_KW_BREAK TOKEN_SEMICOLON    { $$ = ast_new(AST_BREAK, yylineno); }
    | TOKEN_KW_CONTINUE TOKEN_SEMICOLON { $$ = ast_new(AST_CONTINUE, yylineno); }
    | TOKEN_KW_RETURN optExpression TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_RETURN, yylineno);
        n->c0 = $2;
        $$ = n;
    }
    | TOKEN_KW_HALT TOKEN_SEMICOLON     { $$ = ast_new(AST_HALT, yylineno); }
    | expressionStatement { $$ = $1; }
    | emptyStatement     { $$ = $1; }
    ;

statementList:
    /* vacio */
    { $$ = NULL; }
    | statementList blockItem
    { $$ = ast_list_append($1, $2); }
    ;

blockItem:
    annotation blockItem
    {
        $1->c1 = $2;
        $$ = $1;
    }
    | declaration { $$ = $1; }
    | statement   { $$ = $1; }
    ;

compoundStatement:
    TOKEN_LBRACE statementList TOKEN_RBRACE
    {
        ASTNode *n = ast_new(AST_COMPOUND, yylineno);
        n->c0 = $2;
        $$ = n;
    }
    ;

expressionStatement:
    expression TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_EXPR_STMT, yylineno);
        n->c0 = $1;
        $$ = n;
    }
    ;

emptyStatement:
    TOKEN_SEMICOLON
    { $$ = ast_new(AST_EMPTY, yylineno); }
    ;

/* --- Control de flujo: IF / WHILE / FOR --- */

ifStatement:
    TOKEN_KW_IF expression TOKEN_KW_DO statementList optElifList optElseBranch TOKEN_KW_FI
    {
        ASTNode *n = ast_new(AST_IF, yylineno);
        n->c0 = $2;
        n->c1 = $4;
        n->c2 = $5;
        n->c3 = $6;
        $$ = n;
    }
    ;

optElifList:
    /* vacio */
    { $$ = NULL; }
    | optElifList elifBranch
    { $$ = ast_list_append($1, $2); }
    ;

elifBranch:
    TOKEN_KW_ELIF expression TOKEN_KW_DO statementList
    {
        ASTNode *n = ast_new(AST_ELIF, yylineno);
        n->c0 = $2;
        n->c1 = $4;
        $$ = n;
    }
    ;

optElseBranch:
    /* vacio */
    { $$ = NULL; }
    | TOKEN_KW_ELSE statementList
    { $$ = $2; }
    ;

whileStatement:
    TOKEN_KW_WHILE expression TOKEN_KW_DO statementList TOKEN_KW_DONE
    {
        ASTNode *n = ast_new(AST_WHILE, yylineno);
        n->c0 = $2;
        n->c1 = $4;
        $$ = n;
    }
    ;

forStatement:
    TOKEN_KW_FOR forHeader TOKEN_KW_DO statementList TOKEN_KW_DONE
    {
        if ($2->kind == AST_FOR_IN) {
            $2->c1 = $4;
        } else {
            $2->c3 = $4;
        }
        $$ = $2;
    }
    ;

forHeader:
    identifier TOKEN_KW_IN expression
    {
        ASTNode *n = ast_new(AST_FOR_IN, yylineno);
        n->sval = $1;
        n->c0 = $3;
        $$ = n;
    }
    | TOKEN_LPAREN forInit TOKEN_SEMICOLON optExpression TOKEN_SEMICOLON optExpression TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_FOR_C, yylineno);
        n->c0 = $2;
        n->c1 = $4;
        n->c2 = $6;
        $$ = n;
    }
    | TOKEN_LPAREN TOKEN_SEMICOLON optExpression TOKEN_SEMICOLON optExpression TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_FOR_C, yylineno);
        n->c1 = $3;
        n->c2 = $5;
        $$ = n;
    }
    ;

forInit:
    declarationWithoutSemi
    { $$ = $1; }
    | expression
    {
        ASTNode *n = ast_new(AST_EXPR_STMT, yylineno);
        n->c0 = $1;
        $$ = n;
    }
    ;

declarationWithoutSemi:
    typeSpec declaratorList
    {
        ASTNode *n = ast_new(AST_VAR_DECL, yylineno);
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $1;
        n->c0 = tn;
        n->c1 = $2;
        $$ = n;
    }
    ;

printStatement:
    TOKEN_KW_PRINT TOKEN_LPAREN optArgumentList TOKEN_RPAREN TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_PRINT, yylineno);
        n->flag = false;
        n->c0 = $3;
        $$ = n;
    }
    | TOKEN_KW_PRINTLN TOKEN_LPAREN optArgumentList TOKEN_RPAREN TOKEN_SEMICOLON
    {
        ASTNode *n = ast_new(AST_PRINT, yylineno);
        n->flag = true;
        n->c0 = $3;
        $$ = n;
    }
    ;

/* ==================================================================
   5. Ensamblador inline (48 instrucciones nativas de DUOX)
   ================================================================== */

asmBlock:
    TOKEN_KW_ASM TOKEN_LBRACE asmInstructionList TOKEN_RBRACE optSemicolon
    {
        ASTNode *n = ast_new(AST_ASM_BLOCK, yylineno);
        n->c0 = $3;
        $$ = n;
    }
    ;

asmInstructionList:
    /* vacio */
    { $$ = NULL; }
    | asmInstructionList asmInstruction
    { $$ = ast_list_append($1, $2); }
    ;

asmInstruction:
    asmOpcode optAsmOperandList optSemicolon
    {
        ASTNode *n = ast_new(AST_ASM_INSTR, yylineno);
        n->sval = $1;
        n->c0 = $2;
        $$ = n;
    }
    ;

optAsmOperandList:
    /* vacio */
    { $$ = NULL; }
    | argumentList
    { $$ = $1; }
    ;

optSemicolon:
    /* vacio */
    | TOKEN_SEMICOLON
    ;

asmOpcode:
    TOKEN_ASM_NOP           { $$ = ast_strdup("@asm_NOP"); }
    | TOKEN_ASM_ADD         { $$ = ast_strdup("@asm_ADD"); }
    | TOKEN_ASM_SUB         { $$ = ast_strdup("@asm_SUB"); }
    | TOKEN_ASM_MUL         { $$ = ast_strdup("@asm_MUL"); }
    | TOKEN_ASM_DIV         { $$ = ast_strdup("@asm_DIV"); }
    | TOKEN_ASM_MOD         { $$ = ast_strdup("@asm_MOD"); }
    | TOKEN_ASM_AND         { $$ = ast_strdup("@asm_AND"); }
    | TOKEN_ASM_OR          { $$ = ast_strdup("@asm_OR"); }
    | TOKEN_ASM_XOR         { $$ = ast_strdup("@asm_XOR"); }
    | TOKEN_ASM_NOT         { $$ = ast_strdup("@asm_NOT"); }
    | TOKEN_ASM_SHL         { $$ = ast_strdup("@asm_SHL"); }
    | TOKEN_ASM_SHR         { $$ = ast_strdup("@asm_SHR"); }
    | TOKEN_ASM_PUSH        { $$ = ast_strdup("@asm_PUSH"); }
    | TOKEN_ASM_POP         { $$ = ast_strdup("@asm_POP"); }
    | TOKEN_ASM_DUP         { $$ = ast_strdup("@asm_DUP"); }
    | TOKEN_ASM_SWAP        { $$ = ast_strdup("@asm_SWAP"); }
    | TOKEN_ASM_LOAD_OFF    { $$ = ast_strdup("@asm_LOAD_OFF"); }
    | TOKEN_ASM_STORE_OFF   { $$ = ast_strdup("@asm_STORE_OFF"); }
    | TOKEN_ASM_LOAD_IMM    { $$ = ast_strdup("@asm_LOAD_IMM"); }
    | TOKEN_ASM_LOAD        { $$ = ast_strdup("@asm_LOAD"); }
    | TOKEN_ASM_STORE       { $$ = ast_strdup("@asm_STORE"); }
    | TOKEN_ASM_JMP         { $$ = ast_strdup("@asm_JMP"); }
    | TOKEN_ASM_JZ          { $$ = ast_strdup("@asm_JZ"); }
    | TOKEN_ASM_JNZ         { $$ = ast_strdup("@asm_JNZ"); }
    | TOKEN_ASM_JGT         { $$ = ast_strdup("@asm_JGT"); }
    | TOKEN_ASM_JLT         { $$ = ast_strdup("@asm_JLT"); }
    | TOKEN_ASM_CALL        { $$ = ast_strdup("@asm_CALL"); }
    | TOKEN_ASM_RET         { $$ = ast_strdup("@asm_RET"); }
    | TOKEN_ASM_HALT        { $$ = ast_strdup("@asm_HALT"); }
    | TOKEN_ASM_CORE_START  { $$ = ast_strdup("@asm_CORE_START"); }
    | TOKEN_ASM_CORE_YIELD  { $$ = ast_strdup("@asm_CORE_YIELD"); }
    | TOKEN_ASM_GET_CORE    { $$ = ast_strdup("@asm_GET_CORE"); }
    | TOKEN_ASM_LOCK        { $$ = ast_strdup("@asm_LOCK"); }
    | TOKEN_ASM_UNLOCK      { $$ = ast_strdup("@asm_UNLOCK"); }
    | TOKEN_ASM_IN_PORT     { $$ = ast_strdup("@asm_IN_PORT"); }
    | TOKEN_ASM_OUT_PORT    { $$ = ast_strdup("@asm_OUT_PORT"); }
    | TOKEN_ASM_NET_SEND    { $$ = ast_strdup("@asm_NET_SEND"); }
    | TOKEN_ASM_NET_RECV    { $$ = ast_strdup("@asm_NET_RECV"); }
    | TOKEN_ASM_NET_STAT    { $$ = ast_strdup("@asm_NET_STAT"); }
    | TOKEN_ASM_OUT         { $$ = ast_strdup("@asm_OUT"); }
    | TOKEN_ASM_CACHE_FLUSH { $$ = ast_strdup("@asm_CACHE_FLUSH"); }
    | TOKEN_ASM_MEM_COPY    { $$ = ast_strdup("@asm_MEM_COPY"); }
    | TOKEN_ASM_SET_FLAGS   { $$ = ast_strdup("@asm_SET_FLAGS"); }
    | TOKEN_ASM_GET_FLAGS   { $$ = ast_strdup("@asm_GET_FLAGS"); }
    | TOKEN_ASM_INT         { $$ = ast_strdup("@asm_INT"); }
    | TOKEN_ASM_IRET        { $$ = ast_strdup("@asm_IRET"); }
    | TOKEN_ASM_EI          { $$ = ast_strdup("@asm_EI"); }
    | TOKEN_ASM_DI          { $$ = ast_strdup("@asm_DI"); }
    ;

/* ==================================================================
   6. Expresiones (14 niveles de precedencia, sin conflictos)
   ================================================================== */

expression:
    assignmentExpression { $$ = $1; }
    ;

assignmentExpression:
    logicalOrExpression
    { $$ = $1; }
    | logicalOrExpression assignmentOperator assignmentExpression
    {
        ASTNode *n = ast_new(AST_ASSIGN, yylineno);
        n->op = (OpKind)$2;
        n->c0 = $1;
        n->c1 = $3;
        $$ = n;
    }
    ;

assignmentOperator:
    TOKEN_OP_ASSIGN      { $$ = OP_ASSIGN; }
    | TOKEN_OP_PLUS_EQ   { $$ = OP_PLUS_EQ; }
    | TOKEN_OP_MINUS_EQ  { $$ = OP_MINUS_EQ; }
    | TOKEN_OP_MUL_EQ    { $$ = OP_MUL_EQ; }
    | TOKEN_OP_DIV_EQ    { $$ = OP_DIV_EQ; }
    | TOKEN_OP_MOD_EQ    { $$ = OP_MOD_EQ; }
    ;

logicalOrExpression:
    logicalAndExpression { $$ = $1; }
    | logicalOrExpression TOKEN_OP_LOR logicalAndExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LOR; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | logicalOrExpression TOKEN_KW_OR logicalAndExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LOR; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

logicalAndExpression:
    bitwiseOrExpression { $$ = $1; }
    | logicalAndExpression TOKEN_OP_LAND bitwiseOrExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LAND; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | logicalAndExpression TOKEN_KW_AND bitwiseOrExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LAND; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

bitwiseOrExpression:
    bitwiseXorExpression { $$ = $1; }
    | bitwiseOrExpression TOKEN_OP_BOR bitwiseXorExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_BOR; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

bitwiseXorExpression:
    bitwiseAndExpression { $$ = $1; }
    | bitwiseXorExpression TOKEN_OP_BXOR bitwiseAndExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_BXOR; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

bitwiseAndExpression:
    equalityExpression { $$ = $1; }
    | bitwiseAndExpression TOKEN_OP_AMP equalityExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_BAND; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

equalityExpression:
    relationalExpression { $$ = $1; }
    | equalityExpression TOKEN_OP_EQ relationalExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_EQ; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | equalityExpression TOKEN_OP_NEQ relationalExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_NEQ; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

relationalExpression:
    shiftExpression { $$ = $1; }
    | relationalExpression TOKEN_OP_LT shiftExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LT; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | relationalExpression TOKEN_OP_GT shiftExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_GT; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | relationalExpression TOKEN_OP_LE shiftExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_LE; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | relationalExpression TOKEN_OP_GE shiftExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_GE; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

shiftExpression:
    additiveExpression { $$ = $1; }
    | shiftExpression TOKEN_OP_SHL additiveExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_SHL; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | shiftExpression TOKEN_OP_SHR additiveExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_SHR; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

additiveExpression:
    multiplicativeExpression { $$ = $1; }
    | additiveExpression TOKEN_OP_PLUS multiplicativeExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_ADD; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | additiveExpression TOKEN_OP_MINUS multiplicativeExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_SUB; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

multiplicativeExpression:
    unaryExpression { $$ = $1; }
    | multiplicativeExpression TOKEN_OP_MUL unaryExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_MUL; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | multiplicativeExpression TOKEN_OP_DIV unaryExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_DIV; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | multiplicativeExpression TOKEN_OP_MOD unaryExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_MOD; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

unaryExpression:
    powerExpression { $$ = $1; }
    | TOKEN_OP_PLUS unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_UPLUS; n->c0 = $2; $$ = n;
    }
    | TOKEN_OP_MINUS unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_UMINUS; n->c0 = $2; $$ = n;
    }
    | TOKEN_OP_LNOT unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_LNOT; n->c0 = $2; $$ = n;
    }
    | TOKEN_KW_NOT unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_LNOT; n->c0 = $2; $$ = n;
    }
    | TOKEN_OP_BNOT unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_BNOT; n->c0 = $2; $$ = n;
    }
    | TOKEN_OP_AMP unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_ADDR; n->c0 = $2; $$ = n;
    }
    | TOKEN_OP_MUL unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_DEREF; n->c0 = $2; $$ = n;
    }
    | TOKEN_KW_FREE unaryExpression
    {
        ASTNode *n = ast_new(AST_UNOP, yylineno);
        n->op = OP_FREE; n->c0 = $2; $$ = n;
    }
    ;

powerExpression:
    postfixExpression { $$ = $1; }
    | postfixExpression TOKEN_OP_POW unaryExpression
    {
        ASTNode *n = ast_new(AST_BINOP, yylineno);
        n->op = OP_POW; n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

postfixExpression:
    primaryExpression { $$ = $1; }
    | postfixExpression TOKEN_LBRACKET expression TOKEN_RBRACKET
    {
        ASTNode *n = ast_new(AST_INDEX, yylineno);
        n->c0 = $1; n->c1 = $3; $$ = n;
    }
    | postfixExpression TOKEN_OP_DOT identifier
    {
        ASTNode *n = ast_new(AST_MEMBER, yylineno);
        n->flag = false; n->c0 = $1; n->sval = $3; $$ = n;
    }
    | postfixExpression TOKEN_OP_ARROW identifier
    {
        ASTNode *n = ast_new(AST_MEMBER, yylineno);
        n->flag = true; n->c0 = $1; n->sval = $3; $$ = n;
    }
    | postfixExpression TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_CALL, yylineno);
        n->c0 = $1; n->c1 = $3; $$ = n;
    }
    ;

primaryExpression:
    literal { $$ = $1; }
    | qualifiedName
    {
        ASTNode *n = ast_new(AST_IDENT, yylineno);
        n->sval = $1;
        $$ = n;
    }
    | constructorExpression { $$ = $1; }
    | TOKEN_LPAREN expression TOKEN_RPAREN { $$ = $2; }
    | TOKEN_KW_NEW typeSpec optNewDimensions optNewArgs
    {
        ASTNode *n = ast_new(AST_NEW, yylineno);
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $2;
        n->c0 = tn;
        n->c1 = $3;
        n->c2 = $4;
        $$ = n;
    }
    | TOKEN_KW_SIZEOF TOKEN_LPAREN sizeofOperand TOKEN_RPAREN
    { $$ = $3; }
    | TOKEN_KW_INPUT TOKEN_LPAREN optExpression TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_INPUT, yylineno);
        n->c0 = $3;
        $$ = n;
    }
    ;

optNewDimensions:
    /* vacio */
    { $$ = NULL; }
    | TOKEN_LBRACKET expression TOKEN_RBRACKET
    { $$ = $2; }
    ;

optNewArgs:
    /* vacio */
    { $$ = NULL; }
    | TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    { $$ = $2; }
    ;

constructorExpression:
    definedType TOKEN_LPAREN optArgumentList TOKEN_RPAREN
    {
        ASTNode *n = ast_new(AST_CALL, yylineno);
        n->sval = $1;
        n->c1 = $3;
        $$ = n;
    }
    ;

sizeofOperand:
    expression
    {
        ASTNode *n = ast_new(AST_SIZEOF, yylineno);
        n->flag = false;
        n->c0 = $1;
        $$ = n;
    }
    | typeRef
    {
        ASTNode *n = ast_new(AST_SIZEOF, yylineno);
        ASTNode *tn = ast_new(AST_TYPE_NODE, yylineno);
        tn->tipo_decl = $1;
        n->flag = true;
        n->c0 = tn;
        $$ = n;
    }
    ;

literal:
    intLiteral       { $$ = $1; }
    | floatLiteral   { $$ = $1; }
    | charLiteral    { $$ = $1; }
    | stringLiteral  { $$ = $1; }
    | booleanLiteral { $$ = $1; }
    | TOKEN_KW_NULL  { $$ = ast_new(AST_LIT_NULL, yylineno); }
    ;

intLiteral:
    TOKEN_LIT_INT
    { ASTNode *n = ast_new(AST_LIT_INT, yylineno); n->ival = $1; $$ = n; }
    | TOKEN_LIT_HEX
    { ASTNode *n = ast_new(AST_LIT_INT, yylineno); n->ival = $1; $$ = n; }
    | TOKEN_LIT_BIN
    { ASTNode *n = ast_new(AST_LIT_INT, yylineno); n->ival = $1; $$ = n; }
    ;

floatLiteral:
    TOKEN_LIT_FLOAT
    { ASTNode *n = ast_new(AST_LIT_FLOAT, yylineno); n->fval = $1; $$ = n; }
    ;

charLiteral:
    TOKEN_LIT_CHAR
    { ASTNode *n = ast_new(AST_LIT_CHAR, yylineno); n->ival = $1; $$ = n; }
    ;

stringLiteral:
    TOKEN_LIT_STR
    { ASTNode *n = ast_new(AST_LIT_STR, yylineno); n->sval = $1; $$ = n; }
    ;

booleanLiteral:
    TOKEN_KW_TRUE
    { ASTNode *n = ast_new(AST_LIT_BOOL, yylineno); n->ival = 1; $$ = n; }
    | TOKEN_KW_FALSE
    { ASTNode *n = ast_new(AST_LIT_BOOL, yylineno); n->ival = 0; $$ = n; }
    ;

optArgumentList:
    /* vacio */
    { $$ = NULL; }
    | argumentList
    { $$ = $1; }
    ;

argumentList:
    expression
    { $$ = $1; }
    | argumentList TOKEN_COMMA expression
    { $$ = ast_list_append($1, $3); }
    ;

%%

void yyerror(const char *s) {
    fprintf(stderr, "[ERROR SINTACTICO] Linea %d cerca de '%s': %s\n", yylineno, yytext, s);
    total_errores++;
}
