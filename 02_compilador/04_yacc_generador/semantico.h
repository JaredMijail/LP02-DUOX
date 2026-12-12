/*
 * semantico.h - Analizador Semantico de dos pasadas para DUOXC
 */

#ifndef SEMANTICO_H
#define SEMANTICO_H

#include "ast.h"
#include "tabla_simbolos.h"

typedef struct {
    int errores;
    int avisos;
    bool tiene_main;
    bool usa_float;
    bool usa_math;
    bool usa_heap;
    bool usa_print_int;
    bool usa_print_str;
    bool usa_divs;
    bool usa_ipow;
} EstadoSemantico;

void semantico_analizar(ASTNode *programa, EstadoSemantico *estado);

#endif /* SEMANTICO_H */
