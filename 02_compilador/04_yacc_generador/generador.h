/*
 * generador.h - Generador de Codigo Ensamblador DUOX (64 bits)
 */

#ifndef GENERADOR_H
#define GENERADOR_H

#include "ast.h"
#include "semantico.h"

void generar_codigo_duox(ASTNode *programa, EstadoSemantico *estado, FILE *out);

#endif /* GENERADOR_H */
