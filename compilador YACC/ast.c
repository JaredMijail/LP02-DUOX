/*
 * ast.c - Implementacion de nodos y listas del AST de DUOXC
 */

#include "ast.h"

char *ast_strdup(const char *s) {
    if (!s) return NULL;
    size_t len = strlen(s);
    char *p = (char *)malloc(len + 1);
    if (!p) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente.\n");
        exit(EXIT_FAILURE);
    }
    memcpy(p, s, len + 1);
    return p;
}

char *ast_concat_scope(const char *a, const char *b) {
    if (!a) return ast_strdup(b);
    if (!b) return ast_strdup(a);
    size_t la = strlen(a), lb = strlen(b);
    char *p = (char *)malloc(la + 2 + lb + 1);
    if (!p) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente.\n");
        exit(EXIT_FAILURE);
    }
    sprintf(p, "%s::%s", a, b);
    return p;
}

ASTNode *ast_new(ASTKind kind, int linea) {
    ASTNode *n = (ASTNode *)calloc(1, sizeof(ASTNode));
    if (!n) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para nodo AST.\n");
        exit(EXIT_FAILURE);
    }
    n->kind = kind;
    n->linea = linea;
    n->tipo_decl = crear_tipo_primitivo(TIPO_DESCONOCIDO);
    n->tipo_eval = crear_tipo_primitivo(TIPO_DESCONOCIDO);
    return n;
}

ASTNode *ast_list_append(ASTNode *head, ASTNode *item) {
    if (!item) return head;
    if (!head) return item;
    ASTNode *c = head;
    while (c->next) c = c->next;
    c->next = item;
    return head;
}

int ast_list_len(ASTNode *head) {
    int n = 0;
    while (head) {
        n++;
        head = head->next;
    }
    return n;
}

void ast_free(ASTNode *node) {
    while (node) {
        ASTNode *nxt = node->next;
        ast_free(node->c0);
        ast_free(node->c1);
        ast_free(node->c2);
        ast_free(node->c3);
        free(node->sval);
        free(node);
        node = nxt;
    }
}
