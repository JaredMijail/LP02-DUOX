/*
 * ast.h - Arbol de Sintaxis Abstracta (AST) para DUOXC
 * Construido por las acciones semanticas de duoxc.y (Bison/YACC).
 */

#ifndef AST_H
#define AST_H

#include "tabla_simbolos.h"

typedef enum {
    AST_PROGRAM,
    AST_ANNOTATION,
    AST_STRUCT_DECL,
    AST_FIELD_DECL,
    AST_FUNC_DECL,
    AST_PARAM,
    AST_VAR_DECL,
    AST_DECLARATOR,
    AST_COMPOUND,
    AST_IF,
    AST_ELIF,
    AST_WHILE,
    AST_FOR_IN,
    AST_FOR_C,
    AST_RETURN,
    AST_BREAK,
    AST_CONTINUE,
    AST_HALT,
    AST_EMPTY,
    AST_PRINT,
    AST_ASM_BLOCK,
    AST_ASM_INSTR,
    AST_EXPR_STMT,
    AST_ASSIGN,
    AST_BINOP,
    AST_UNOP,
    AST_INDEX,
    AST_MEMBER,
    AST_CALL,
    AST_NEW,
    AST_SIZEOF,
    AST_INPUT,
    AST_IDENT,
    AST_LIT_INT,
    AST_LIT_FLOAT,
    AST_LIT_CHAR,
    AST_LIT_STR,
    AST_LIT_BOOL,
    AST_LIT_NULL,
    AST_INIT_LIST,
    AST_TYPE_NODE
} ASTKind;

typedef enum {
    OP_ASSIGN, OP_PLUS_EQ, OP_MINUS_EQ, OP_MUL_EQ, OP_DIV_EQ, OP_MOD_EQ,
    OP_LOR, OP_LAND, OP_BOR, OP_BXOR, OP_BAND,
    OP_EQ, OP_NEQ, OP_LT, OP_GT, OP_LE, OP_GE,
    OP_SHL, OP_SHR, OP_ADD, OP_SUB, OP_MUL, OP_DIV, OP_MOD, OP_POW,
    OP_UPLUS, OP_UMINUS, OP_LNOT, OP_BNOT, OP_ADDR, OP_DEREF, OP_FREE
} OpKind;

typedef struct ASTNode {
    ASTKind kind;
    int linea;
    OpKind op;
    bool flag;              /* Ej: es_println, es_interrupt, es_flecha (->), sizeof_tipo */
    bool is_func;
    long long ival;
    double fval;
    char *sval;             /* Nombre, cadena o mnemonico ASM */
    Tipo tipo_decl;         /* Tipo sintactico para declaraciones/params/retorno */
    Tipo tipo_eval;         /* Tipo semantico deducido en semantico.c */
    bool es_lvalue;
    Symbol *sym;            /* Simbolo asociado tras resolucion semantica */

    struct ASTNode *c0;
    struct ASTNode *c1;
    struct ASTNode *c2;
    struct ASTNode *c3;
    struct ASTNode *next;   /* Lista enlazada de elementos hermanos */
} ASTNode;

ASTNode *ast_new(ASTKind kind, int linea);
ASTNode *ast_list_append(ASTNode *head, ASTNode *item);
int ast_list_len(ASTNode *head);
char *ast_strdup(const char *s);
char *ast_concat_scope(const char *a, const char *b);
void ast_free(ASTNode *node);

#endif /* AST_H */
