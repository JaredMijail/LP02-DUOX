%{
#ifndef _POSIX_C_SOURCE
#  define _POSIX_C_SOURCE 200809L
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tabla_simbolos.h"
#include "ast.h"
#include "y.tab.h"

extern int yylineno;
int total_errores = 0;
int total_tokens = 0;

void reporte_error(const char *msg, const char *lexema) {
    fprintf(stderr, "[ERROR LEXICO] Linea %d: %s '%s'\n", yylineno, msg, lexema);
    total_errores++;
}

static long long parse_hex_literal(const char *txt) {
    return (long long)strtoull(txt, NULL, 16);
}

static long long parse_bin_literal(const char *txt) {
    return (long long)strtoull(txt + 2, NULL, 2);
}

static int unescape_char(const char *s, int *adv) {
    if (s[0] != '\\') {
        *adv = 1;
        return (unsigned char)s[0];
    }
    *adv = 2;
    switch (s[1]) {
        case 'n':  return '\n';
        case 't':  return '\t';
        case 'r':  return '\r';
        case '0':  return '\0';
        case '\\': return '\\';
        case '\'': return '\'';
        case '"':  return '"';
        case 'a':  return '\a';
        case 'b':  return '\b';
        case 'f':  return '\f';
        case 'v':  return '\v';
        case 'x': {
            char hex[3] = {0, 0, 0};
            int k = 0;
            while (k < 2 && ((s[2 + k] >= '0' && s[2 + k] <= '9') ||
                             (s[2 + k] >= 'a' && s[2 + k] <= 'f') ||
                             (s[2 + k] >= 'A' && s[2 + k] <= 'F'))) {
                hex[k] = s[2 + k];
                k++;
            }
            *adv = 2 + k;
            return (int)strtol(hex, NULL, 16);
        }
        default:
            return (unsigned char)s[1];
    }
}

static char *unquote_string(const char *yy) {
    size_t n = strlen(yy);
    char *out = (char *)malloc(n + 1);
    size_t j = 0;
    size_t i = 1;
    while (i + 1 < n) {
        int adv = 1;
        out[j++] = (char)unescape_char(yy + i, &adv);
        i += (size_t)adv;
    }
    out[j] = '\0';
    return out;
}
%}

%option noyywrap
%option yylineno
%option noinput
%option nounput

%x COMMENT_ML

/* Definiciones Regulares (alineadas con AnalizadorLexico/duoxc.l) */
DIGIT       [0-9]
HEX_DIGIT   [0-9A-Fa-f]
BIN_DIGIT   [01]
LETTER      [a-zA-Z]
UNDERSCORE  [_]
ALNUM       [a-zA-Z0-9_]
ID          ({LETTER}|{UNDERSCORE})({ALNUM})*
INT_DEC     0|[1-9]{DIGIT}*
INT_HEX     0[xX]{HEX_DIGIT}+
INT_BIN     0[bB]{BIN_DIGIT}+
EXP_PART    [eE][+-]?{DIGIT}+
FLOAT_NUM   ({DIGIT}+\.{DIGIT}*{EXP_PART}?|\.{DIGIT}+{EXP_PART}?|{DIGIT}+{EXP_PART})
ESC_SEQ     \\([ntrfvab0\\'"]|x{HEX_DIGIT}{1,2})
CHAR_LIT    '({ESC_SEQ}|[^'\\\n])'
STR_LIT     \"({ESC_SEQ}|[^"\\\n])*\"

%%

[ \t\r\f\v]+    /* Ignorar espacios horizontales */
\n              /* Ignorar saltos de linea (yylineno se actualiza) */

"//"[^\n]*      /* Comentario de linea */

"/*"                  { BEGIN(COMMENT_ML); }
<COMMENT_ML>[^*\n]+   { }
<COMMENT_ML>"*"+[^*/\n]* { }
<COMMENT_ML>\n        { }
<COMMENT_ML>"*"+"/"   { BEGIN(INITIAL); }
<COMMENT_ML><<EOF>>   {
    reporte_error("Comentario multilinea no cerrado antes del fin de archivo", "/*");
    BEGIN(INITIAL);
    return 0;
}

    /* Palabras Reservadas (38 keywords de docs/gramatica_duoxc.md) */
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

    /* 48 Mnemónicos Inline DUOX (@asm_...) según docs/ISA_CPU.md */
"@asm_NOP"          { total_tokens++; return TOKEN_ASM_NOP; }
"@asm_ADD"          { total_tokens++; return TOKEN_ASM_ADD; }
"@asm_SUB"          { total_tokens++; return TOKEN_ASM_SUB; }
"@asm_MUL"          { total_tokens++; return TOKEN_ASM_MUL; }
"@asm_DIV"          { total_tokens++; return TOKEN_ASM_DIV; }
"@asm_MOD"          { total_tokens++; return TOKEN_ASM_MOD; }
"@asm_AND"          { total_tokens++; return TOKEN_ASM_AND; }
"@asm_OR"           { total_tokens++; return TOKEN_ASM_OR; }
"@asm_XOR"          { total_tokens++; return TOKEN_ASM_XOR; }
"@asm_NOT"          { total_tokens++; return TOKEN_ASM_NOT; }
"@asm_SHL"          { total_tokens++; return TOKEN_ASM_SHL; }
"@asm_SHR"          { total_tokens++; return TOKEN_ASM_SHR; }
"@asm_PUSH"         { total_tokens++; return TOKEN_ASM_PUSH; }
"@asm_POP"          { total_tokens++; return TOKEN_ASM_POP; }
"@asm_DUP"          { total_tokens++; return TOKEN_ASM_DUP; }
"@asm_SWAP"         { total_tokens++; return TOKEN_ASM_SWAP; }
"@asm_LOAD_OFF"     { total_tokens++; return TOKEN_ASM_LOAD_OFF; }
"@asm_STORE_OFF"    { total_tokens++; return TOKEN_ASM_STORE_OFF; }
"@asm_LOAD_IMM"     { total_tokens++; return TOKEN_ASM_LOAD_IMM; }
"@asm_LOAD"         { total_tokens++; return TOKEN_ASM_LOAD; }
"@asm_STORE"        { total_tokens++; return TOKEN_ASM_STORE; }
"@asm_JMP"          { total_tokens++; return TOKEN_ASM_JMP; }
"@asm_JZ"           { total_tokens++; return TOKEN_ASM_JZ; }
"@asm_JNZ"          { total_tokens++; return TOKEN_ASM_JNZ; }
"@asm_JGT"          { total_tokens++; return TOKEN_ASM_JGT; }
"@asm_JLT"          { total_tokens++; return TOKEN_ASM_JLT; }
"@asm_CALL"         { total_tokens++; return TOKEN_ASM_CALL; }
"@asm_RET"          { total_tokens++; return TOKEN_ASM_RET; }
"@asm_HALT"         { total_tokens++; return TOKEN_ASM_HALT; }
"@asm_CORE_START"   { total_tokens++; return TOKEN_ASM_CORE_START; }
"@asm_CORE_YIELD"   { total_tokens++; return TOKEN_ASM_CORE_YIELD; }
"@asm_GET_CORE"     { total_tokens++; return TOKEN_ASM_GET_CORE; }
"@asm_LOCK"         { total_tokens++; return TOKEN_ASM_LOCK; }
"@asm_UNLOCK"       { total_tokens++; return TOKEN_ASM_UNLOCK; }
"@asm_IN_PORT"      { total_tokens++; return TOKEN_ASM_IN_PORT; }
"@asm_OUT_PORT"     { total_tokens++; return TOKEN_ASM_OUT_PORT; }
"@asm_NET_SEND"     { total_tokens++; return TOKEN_ASM_NET_SEND; }
"@asm_NET_RECV"     { total_tokens++; return TOKEN_ASM_NET_RECV; }
"@asm_NET_STAT"     { total_tokens++; return TOKEN_ASM_NET_STAT; }
"@asm_OUT"          { total_tokens++; return TOKEN_ASM_OUT; }
"@asm_CACHE_FLUSH"  { total_tokens++; return TOKEN_ASM_CACHE_FLUSH; }
"@asm_MEM_COPY"     { total_tokens++; return TOKEN_ASM_MEM_COPY; }
"@asm_SET_FLAGS"    { total_tokens++; return TOKEN_ASM_SET_FLAGS; }
"@asm_GET_FLAGS"    { total_tokens++; return TOKEN_ASM_GET_FLAGS; }
"@asm_INT"          { total_tokens++; return TOKEN_ASM_INT; }
"@asm_IRET"         { total_tokens++; return TOKEN_ASM_IRET; }
"@asm_EI"           { total_tokens++; return TOKEN_ASM_EI; }
"@asm_DI"           { total_tokens++; return TOKEN_ASM_DI; }

    /* Identificadores y distincion dinamica ID vs ID_TIPO (Inciso b) */
{ID} {
    total_tokens++;
    yylval.sval = ast_strdup(yytext);
    if (es_tipo_registrado(yytext)) {
        return TOKEN_ID_TIPO;
    }
    return TOKEN_ID;
}

    /* Literales (FLOAT antes que INT_DEC para respetar puntos y exponentes) */
{FLOAT_NUM} { total_tokens++; yylval.fval = strtod(yytext, NULL); return TOKEN_LIT_FLOAT; }
{INT_HEX}   { total_tokens++; yylval.ival = parse_hex_literal(yytext); return TOKEN_LIT_HEX; }
{INT_BIN}   { total_tokens++; yylval.ival = parse_bin_literal(yytext); return TOKEN_LIT_BIN; }
{INT_DEC}   { total_tokens++; yylval.ival = strtoll(yytext, NULL, 10); return TOKEN_LIT_INT; }
{CHAR_LIT}  {
    int adv = 1;
    total_tokens++;
    yylval.ival = unescape_char(yytext + 1, &adv);
    return TOKEN_LIT_CHAR;
}
{STR_LIT}   {
    total_tokens++;
    yylval.sval = unquote_string(yytext);
    return TOKEN_LIT_STR;
}

    /* Operadores Complejos (2 caracteres primero) */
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
"::"        { total_tokens++; return TOKEN_DCOLON; }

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
";"         { total_tokens++; return TOKEN_SEMICOLON; }
","         { total_tokens++; return TOKEN_COMMA; }
":"         { total_tokens++; return TOKEN_COLON; }
"@"         { total_tokens++; return TOKEN_AT; }

.           { reporte_error("Caracter no reconocido en el vocabulario", yytext); }

%%
