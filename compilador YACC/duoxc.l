%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tabla_simbolos.h"
#include "y.tab.h"

extern int yylineno;
int total_errores = 0;
int total_tokens = 0;

void reporte_error(const char *msg, const char *lexema) {
    fprintf(stderr, "[ERROR LÉXICO] Línea %d: %s '%s'\n", yylineno, msg, lexema);
    total_errores++;
}
%}

%option noyywrap
%option yylineno

%x COMMENT_ML

/* Definiciones Regulares */
DIGIT       [0-9]
LETTER      [a-zA-Z]
UNDERSCORE  [_]
ALNUM       [a-zA-Z0-9_]
ID          ({LETTER}|{UNDERSCORE})({ALNUM})*
INT_DEC     0|[1-9]{DIGIT}*
INT_HEX     0[xX][0-9A-Fa-f]+
INT_BIN     0[bB][01]+
FLOAT_NUM   {DIGIT}+\.{DIGIT}*([eE][+-]?{DIGIT}+)?|\.{DIGIT}+([eE][+-]?{DIGIT}+)?|{DIGIT}+[eE][+-]?{DIGIT}+
CHAR_LIT    '(\\.|[^\\'\n])'
STR_LIT     \"(\\.|[^\\"\n])*\"

%%

[ \t\r]+    /* Ignorar espacios horizontales */
\n          /* Ignorar saltos de línea (yylineno cuenta atómicamente) */

"//"        { char c; while((c = input()) != '\n' && c != 0 && c != EOF); }

"/*"        { BEGIN(COMMENT_ML); }
<COMMENT_ML>"*/"    { BEGIN(INITIAL); }
<COMMENT_ML>\n      { }
<COMMENT_ML>.       { }
<COMMENT_ML><<EOF>> { reporte_error("Comentario multilínea no cerrado antes del fin de archivo", "/*"); BEGIN(INITIAL); return 0; }

/* Palabras Reservadas */
"if"        { total_tokens++; return TOKEN_KW_IF; }
"elif"      { total_tokens++; return TOKEN_KW_ELIF; }
"else"      { total_tokens++; return TOKEN_KW_ELSE; }
"fi"        { total_tokens++; return TOKEN_KW_FI; }
"while"     { total_tokens++; return TOKEN_KW_WHILE; }
"do"        { total_tokens++; return TOKEN_KW_DO; }
"done"      { total_tokens++; return TOKEN_KW_DONE; }
"for"       { total_tokens++; return TOKEN_KW_FOR; }
"in"        { total_tokens++; return TOKEN_KW_IN; }
"break"     { total_tokens++; return TOKEN_KW_BREAK; }
"continue"  { total_tokens++; return TOKEN_KW_CONTINUE; }
"return"    { total_tokens++; return TOKEN_KW_RETURN; }
"halt"      { total_tokens++; return TOKEN_KW_HALT; }

"int"       { total_tokens++; return TOKEN_KW_INT; }
"float"     { total_tokens++; return TOKEN_KW_FLOAT; }
"char"      { total_tokens++; return TOKEN_KW_CHAR; }
"bool"      { total_tokens++; return TOKEN_KW_BOOL; }
"string"    { total_tokens++; return TOKEN_KW_STRING; }
"void"      { total_tokens++; return TOKEN_KW_VOID; }
"struct"    { total_tokens++; return TOKEN_KW_STRUCT; }
"array"     { total_tokens++; return TOKEN_KW_ARRAY; }
"matrix"    { total_tokens++; return TOKEN_KW_MATRIX; }

"true"      { total_tokens++; yylval.ival = 1; return TOKEN_KW_TRUE; }
"false"     { total_tokens++; yylval.ival = 0; return TOKEN_KW_FALSE; }
"null"      { total_tokens++; yylval.ival = 0; return TOKEN_KW_NULL; }

"print"     { total_tokens++; return TOKEN_KW_PRINT; }
"println"   { total_tokens++; return TOKEN_KW_PRINTLN; }
"input"     { total_tokens++; return TOKEN_KW_INPUT; }

"func"      { total_tokens++; return TOKEN_KW_FUNC; }
"proc"      { total_tokens++; return TOKEN_KW_PROC; }
"asm"       { total_tokens++; return TOKEN_KW_ASM; }
"interrupt" { total_tokens++; return TOKEN_KW_INTERRUPT; }

"and"       { total_tokens++; return TOKEN_KW_AND; }
"or"        { total_tokens++; return TOKEN_KW_OR; }
"not"       { total_tokens++; return TOKEN_KW_NOT; }
"new"       { total_tokens++; return TOKEN_KW_NEW; }
"free"      { total_tokens++; return TOKEN_KW_FREE; }
"sizeof"    { total_tokens++; return TOKEN_KW_SIZEOF; }

/* Opcodes Inline DUOX (@asm_...) */
"@asm_NOP"         { total_tokens++; return TOKEN_ASM_NOP; }
"@asm_ADD"         { total_tokens++; return TOKEN_ASM_ADD; }
"@asm_SUB"         { total_tokens++; return TOKEN_ASM_SUB; }
"@asm_MUL"         { total_tokens++; return TOKEN_ASM_MUL; }
"@asm_DIV"         { total_tokens++; return TOKEN_ASM_DIV; }
"@asm_MOD"         { total_tokens++; return TOKEN_ASM_MOD; }
"@asm_PUSH"        { total_tokens++; return TOKEN_ASM_PUSH; }
"@asm_POP"         { total_tokens++; return TOKEN_ASM_POP; }
"@asm_DUP"         { total_tokens++; return TOKEN_ASM_DUP; }
"@asm_SWAP"        { total_tokens++; return TOKEN_ASM_SWAP; }
"@asm_LOAD"        { total_tokens++; return TOKEN_ASM_LOAD; }
"@asm_STORE"       { total_tokens++; return TOKEN_ASM_STORE; }
"@asm_LOAD_OFF"    { total_tokens++; return TOKEN_ASM_LOAD_OFF; }
"@asm_STORE_OFF"   { total_tokens++; return TOKEN_ASM_STORE_OFF; }
"@asm_LOAD_IMM"    { total_tokens++; return TOKEN_ASM_LOAD_IMM; }
"@asm_JMP"         { total_tokens++; return TOKEN_ASM_JMP; }
"@asm_JZ"          { total_tokens++; return TOKEN_ASM_JZ; }
"@asm_JNZ"         { total_tokens++; return TOKEN_ASM_JNZ; }
"@asm_JGT"         { total_tokens++; return TOKEN_ASM_JGT; }
"@asm_JLT"         { total_tokens++; return TOKEN_ASM_JLT; }
"@asm_CALL"        { total_tokens++; return TOKEN_ASM_CALL; }
"@asm_RET"         { total_tokens++; return TOKEN_ASM_RET; }
"@asm_GET_CORE"    { total_tokens++; return TOKEN_ASM_GET_CORE; }
"@asm_LOCK"        { total_tokens++; return TOKEN_ASM_LOCK; }
"@asm_UNLOCK"      { total_tokens++; return TOKEN_ASM_UNLOCK; }
"@asm_CORE_START"  { total_tokens++; return TOKEN_ASM_CORE_START; }
"@asm_CORE_YIELD"  { total_tokens++; return TOKEN_ASM_CORE_YIELD; }
"@asm_INT"         { total_tokens++; return TOKEN_ASM_INT; }
"@asm_IRET"        { total_tokens++; return TOKEN_ASM_IRET; }
"@asm_EI"          { total_tokens++; return TOKEN_ASM_EI; }
"@asm_DI"          { total_tokens++; return TOKEN_ASM_DI; }

/* Identificadores y distinción ID vs ID_TIPO */
{ID} {
    total_tokens++;
    yylval.sval = strdup(yytext);
    if (es_tipo_registrado(yytext)) {
        return TOKEN_ID_TIPO;
    }
    return TOKEN_ID;
}

/* Literales */
{INT_DEC}   { total_tokens++; yylval.ival = (int)strtol(yytext, NULL, 10); return TOKEN_LIT_INT; }
{INT_HEX}   { total_tokens++; yylval.ival = (int)strtol(yytext, NULL, 16); return TOKEN_LIT_HEX; }
{INT_BIN}   { total_tokens++; yylval.ival = (int)strtol(yytext + 2, NULL, 2); return TOKEN_LIT_BIN; }
{FLOAT_NUM} { total_tokens++; yylval.fval = atof(yytext); return TOKEN_LIT_FLOAT; }
{CHAR_LIT}  { total_tokens++; yylval.ival = yytext[1]; return TOKEN_LIT_CHAR; }
{STR_LIT}   { total_tokens++; yylval.sval = strdup(yytext); return TOKEN_LIT_STR; }

/* Operadores Complejos */
"**"        { total_tokens++; return TOKEN_OP_POW; }
"=="        { total_tokens++; return TOKEN_OP_EQ; }
"!="        { total_tokens++; return TOKEN_OP_NEQ; }
"<="        { total_tokens++; return TOKEN_OP_LE; }
">="        { total_tokens++; return TOKEN_OP_GE; }
"&&"        { total_tokens++; return TOKEN_OP_LAND; }
"||"        { total_tokens++; return TOKEN_OP_LOR; }
"<<"        { total_tokens++; return TOKEN_OP_SHL; }
">>"        { total_tokens++; return TOKEN_OP_SHR; }
"+="        { total_tokens++; return TOKEN_OP_PLUS_EQ; }
"-="        { total_tokens++; return TOKEN_OP_MINUS_EQ; }
"*="        { total_tokens++; return TOKEN_OP_MUL_EQ; }
"/="        { total_tokens++; return TOKEN_OP_DIV_EQ; }
"%="        { total_tokens++; return TOKEN_OP_MOD_EQ; }
"->"        { total_tokens++; return TOKEN_OP_ARROW; }
"::"        { total_tokens++; return TOKEN_OP_SCOPE; }

/* Operadores Simples y Delimitadores */
"+"         { total_tokens++; return TOKEN_OP_PLUS; }
"-"         { total_tokens++; return TOKEN_OP_MINUS; }
"*"         { total_tokens++; return TOKEN_OP_MUL; }
"/"         { total_tokens++; return TOKEN_OP_DIV; }
"%"         { total_tokens++; return TOKEN_OP_MOD; }
"="         { total_tokens++; return TOKEN_OP_ASSIGN; }
"<"         { total_tokens++; return TOKEN_OP_LT; }
">"         { total_tokens++; return TOKEN_OP_GT; }
"!"         { total_tokens++; return TOKEN_OP_LNOT; }
"&"         { total_tokens++; return TOKEN_OP_AMP; }
"|"         { total_tokens++; return TOKEN_OP_BOR; }
"^"         { total_tokens++; return TOKEN_OP_BXOR; }
"~"         { total_tokens++; return TOKEN_OP_BNOT; }
"."         { total_tokens++; return TOKEN_OP_DOT; }

"("         { total_tokens++; return TOKEN_LPAREN; }
")"         { total_tokens++; return TOKEN_RPAREN; }
"{"         { total_tokens++; return TOKEN_LBRACE; }
"}"         { total_tokens++; return TOKEN_RBRACE; }
"["         { total_tokens++; return TOKEN_LBRACKET; }
"]"         { total_tokens++; return TOKEN_RBRACKET; }
";"         { total_tokens++; return TOKEN_SEMI; }
","         { total_tokens++; return TOKEN_COMMA; }
":"         { total_tokens++; return TOKEN_COLON; }
"@"         { total_tokens++; return TOKEN_AT; }

.           { reporte_error("Carácter no reconocido en el vocabulario", yytext); }

%%
