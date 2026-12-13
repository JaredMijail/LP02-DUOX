/*
 * semantico.c - Implementacion del Analisis Semantico (2 pasadas) para DUOXC
 * Verifica tipos, ambitos, promocion int->float, structs, arrays, matrices,
 * punteros, retornos, ciclos y asignacion de slots de marco de activacion.
 */

#include "semantico.h"
#include <stdarg.h>

static EstadoSemantico *G_SEM = NULL;
static Symbol *G_RUTINA = NULL;
static int G_PROF_CICLO = 0;

static void sem_error(int linea, const char *fmt, ...) {
    va_list ap;
    fprintf(stderr, "[ERROR SEMANTICO] Linea %d: ", linea);
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fprintf(stderr, "\n");
    if (G_SEM) G_SEM->errores++;
}

static void sem_aviso(int linea, const char *fmt, ...) {
    va_list ap;
    fprintf(stderr, "[AVISO SEMANTICO] Linea %d: ", linea);
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fprintf(stderr, "\n");
    if (G_SEM) G_SEM->avisos++;
}

static int evaluar_dim_const(ASTNode *e) {
    if (!e) return 1;
    if (e->kind == AST_LIT_INT) return (int)e->ival;
    if (e->kind == AST_UNOP && e->op == OP_UMINUS && e->c0 && e->c0->kind == AST_LIT_INT) {
        return -(int)e->c0->ival;
    }
    if (e->kind == AST_BINOP && e->c0 && e->c1) {
        int a = evaluar_dim_const(e->c0);
        int b = evaluar_dim_const(e->c1);
        if (e->op == OP_ADD) return a + b;
        if (e->op == OP_SUB) return a - b;
        if (e->op == OP_MUL) return a * b;
    }
    return 8;
}

static Tipo resolver_tipo_declaracion(ASTNode *type_node, ASTNode *dims, int linea) {
    if (!type_node) return crear_tipo_primitivo(TIPO_INT);
    Tipo base = type_node->tipo_decl;
    if (base.base == TIPO_STRUCT && base.nombre_struct[0]) {
        Symbol *st = buscar_struct(base.nombre_struct);
        if (!st) {
            sem_error(linea, "tipo struct '%s' no declarado.", base.nombre_struct);
            return crear_tipo_error();
        }
        base.tamano_bytes = st->tamano_struct > 0 ? st->tamano_struct : 8;
    }
    if (base.base == TIPO_FLOAT) G_SEM->usa_float = true;

    /* Si lleva prefijo array/matrix o dimensiones en el declarador */
    int nd = ast_list_len(dims);
    if (nd == 0 && (base.base == TIPO_ARRAY || base.base == TIPO_MATRIX)) {
        return base;
    }
    if (nd == 1) {
        int cap = evaluar_dim_const(dims);
        if (cap <= 0) {
            sem_error(linea, "la dimension del arreglo debe ser positiva.");
            cap = 1;
        }
        Tipo elem = base;
        if (elem.base == TIPO_ARRAY || elem.base == TIPO_MATRIX) {
            elem.base = base.elem_base != TIPO_DESCONOCIDO ? base.elem_base : TIPO_INT;
            elem.nivel_puntero = base.nivel_puntero;
            strncpy(elem.nombre_struct, base.elem_struct, 63);
            elem.tamano_bytes = 8;
        }
        return crear_tipo_array(elem, cap);
    }
    if (nd >= 2) {
        int f = evaluar_dim_const(dims);
        int c = evaluar_dim_const(dims->next);
        if (f <= 0 || c <= 0) {
            sem_error(linea, "las dimensiones de la matriz deben ser positivas.");
            f = f > 0 ? f : 1;
            c = c > 0 ? c : 1;
        }
        Tipo elem = base;
        if (elem.base == TIPO_ARRAY || elem.base == TIPO_MATRIX) {
            elem.base = base.elem_base != TIPO_DESCONOCIDO ? base.elem_base : TIPO_INT;
            elem.nivel_puntero = base.nivel_puntero;
            strncpy(elem.nombre_struct, base.elem_struct, 63);
            elem.tamano_bytes = 8;
        }
        return crear_tipo_matrix(elem, f, c);
    }
    return base;
}

static Tipo tipo_comun(Tipo a, Tipo b) {
    if (a.base == TIPO_ERROR || b.base == TIPO_ERROR) return crear_tipo_error();
    if (a.base == TIPO_FLOAT || b.base == TIPO_FLOAT) {
        G_SEM->usa_float = true;
        return crear_tipo_primitivo(TIPO_FLOAT);
    }
    return crear_tipo_primitivo(TIPO_INT);
}

static Tipo analizar_expr(ASTNode *n);
static void analizar_stmt(ASTNode *n);

static Tipo analizar_expr(ASTNode *n) {
    if (!n) return crear_tipo_primitivo(TIPO_VOID);
    n->es_lvalue = false;

    switch (n->kind) {
        case AST_LIT_INT:
            n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
            break;
        case AST_LIT_FLOAT:
            G_SEM->usa_float = true;
            n->tipo_eval = crear_tipo_primitivo(TIPO_FLOAT);
            break;
        case AST_LIT_CHAR:
            n->tipo_eval = crear_tipo_primitivo(TIPO_CHAR);
            break;
        case AST_LIT_STR:
            G_SEM->usa_print_str = true;
            n->tipo_eval = crear_tipo_primitivo(TIPO_STRING);
            break;
        case AST_LIT_BOOL:
            n->tipo_eval = crear_tipo_primitivo(TIPO_BOOL);
            break;
        case AST_LIT_NULL:
            n->tipo_eval = crear_tipo_puntero(crear_tipo_primitivo(TIPO_VOID), 1);
            break;

        case AST_IDENT: {
            Symbol *s = buscar_simbolo(n->sval);
            if (!s) {
                sem_error(n->linea, "identificador '%s' no declarado.", n->sval);
                n->tipo_eval = crear_tipo_error();
            } else {
                n->sym = s;
                n->tipo_eval = s->tipo;
                if (s->categoria == SIMBOLO_VAR || s->categoria == SIMBOLO_PARAMETRO) {
                    n->es_lvalue = (s->tipo.base != TIPO_ARRAY && s->tipo.base != TIPO_MATRIX);
                }
            }
            break;
        }

        case AST_INPUT:
            n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
            break;

        case AST_SIZEOF: {
            if (n->flag) {
                Tipo t = resolver_tipo_declaracion(n->c0, NULL, n->linea);
                n->ival = (long long)calcular_tamano_tipo(t);
            } else if (n->c0) {
                Tipo t = analizar_expr(n->c0);
                n->ival = (long long)calcular_tamano_tipo(t);
            }
            n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
            break;
        }

        case AST_INDEX: {
            Tipo tb = analizar_expr(n->c0);
            Tipo ti = analizar_expr(n->c1);
            if (!es_tipo_entero(ti)) {
                sem_error(n->linea, "el indice debe ser de tipo entero.");
            }
            if (tb.base == TIPO_ARRAY && tb.nivel_puntero == 0) {
                Tipo el = crear_tipo_primitivo(tb.elem_base);
                if (tb.elem_base == TIPO_STRUCT) el = crear_tipo_struct(tb.elem_struct);
                n->tipo_eval = el;
                n->es_lvalue = true;
            } else if (tb.base == TIPO_MATRIX && tb.nivel_puntero == 0) {
                /* Primer indice de matrix m[i] devuelve vista de fila (array) */
                Tipo el = crear_tipo_primitivo(tb.elem_base);
                if (tb.elem_base == TIPO_STRUCT) el = crear_tipo_struct(tb.elem_struct);
                Tipo fila = crear_tipo_array(el, tb.dimensiones[1]);
                n->tipo_eval = fila;
                n->es_lvalue = false;
            } else if (tb.nivel_puntero > 0) {
                Tipo el = tb;
                el.nivel_puntero--;
                el.tamano_bytes = calcular_tamano_tipo(el);
                n->tipo_eval = el;
                n->es_lvalue = true;
            } else if (tb.base == TIPO_STRING) {
                n->tipo_eval = crear_tipo_primitivo(TIPO_CHAR);
            } else if (tb.base != TIPO_ERROR) {
                sem_error(n->linea, "la expresion base no es indexable.");
                n->tipo_eval = crear_tipo_error();
            }
            break;
        }

        case AST_MEMBER: {
            Tipo tb = analizar_expr(n->c0);
            bool es_flecha = n->flag;
            if (tb.base == TIPO_ERROR) {
                n->tipo_eval = crear_tipo_error();
                break;
            }
            if (es_flecha) {
                if (tb.base != TIPO_STRUCT || tb.nivel_puntero != 1) {
                    sem_error(n->linea, "el operador '->' requiere un puntero a struct.");
                    n->tipo_eval = crear_tipo_error();
                    break;
                }
            } else {
                if (tb.base != TIPO_STRUCT || tb.nivel_puntero != 0) {
                    sem_error(n->linea, "el operador '.' requiere un valor struct.");
                    n->tipo_eval = crear_tipo_error();
                    break;
                }
            }
            Symbol *st = buscar_struct(tb.nombre_struct);
            CampoStruct *campo = st ? buscar_campo_en_struct(st, n->sval) : NULL;
            if (!campo) {
                sem_error(n->linea, "el struct '%s' no tiene un campo '%s'.", tb.nombre_struct, n->sval);
                n->tipo_eval = crear_tipo_error();
            } else {
                n->tipo_eval = campo->tipo;
                n->es_lvalue = (campo->tipo.base != TIPO_ARRAY && campo->tipo.base != TIPO_MATRIX);
            }
            break;
        }

        case AST_CALL: {
            const char *fname = (n->c0 && n->c0->kind == AST_IDENT) ? n->c0->sval : n->sval;
            Symbol *fn = fname ? buscar_simbolo(fname) : NULL;
            int nargs = 0;
            for (ASTNode *a = n->c1; a; a = a->next) {
                analizar_expr(a);
                nargs++;
            }
            if (!fn) {
                /* Funciones predefinidas de memoria dinamica (estilo C). */
                if (fname && strcmp(fname, "malloc") == 0) {
                    G_SEM->usa_heap = true;
                    if (nargs != 1) {
                        sem_error(n->linea, "malloc esperaba 1 argumento (bytes) y recibio %d.", nargs);
                    } else if (!es_tipo_entero(n->c1->tipo_eval)) {
                        sem_error(n->linea, "malloc requiere un numero entero de bytes.");
                    }
                    n->tipo_eval = crear_tipo_puntero(crear_tipo_primitivo(TIPO_VOID), 1);
                    break;
                }
                if (fname && strcmp(fname, "free") == 0) {
                    G_SEM->usa_heap = true;
                    if (nargs != 1) {
                        sem_error(n->linea, "free esperaba 1 argumento (puntero) y recibio %d.", nargs);
                    } else if (n->c1->tipo_eval.nivel_puntero <= 0) {
                        sem_error(n->linea, "free requiere un puntero.");
                    }
                    n->tipo_eval = crear_tipo_primitivo(TIPO_VOID);
                    break;
                }
                /* Puede ser constructor definido por struct */
                Symbol *st = fname ? buscar_struct(fname) : NULL;
                if (st) {
                    n->tipo_eval = st->tipo;
                    break;
                }
                sem_error(n->linea, "funcion o procedimiento '%s' no declarado.", fname ? fname : "<anon>");
                n->tipo_eval = crear_tipo_error();
                break;
            }
            n->sym = fn;
            if (nargs != fn->num_parametros) {
                sem_error(n->linea, "'%s' esperaba %d argumentos y recibio %d.",
                          fn->nombre, fn->num_parametros, nargs);
            } else {
                ParametroNodo *p = fn->parametros;
                ASTNode *a = n->c1;
                int idx = 1;
                while (p && a) {
                    if (!es_tipo_asignable(p->tipo, a->tipo_eval)) {
                        sem_error(n->linea, "tipo incompatible en argumento %d de '%s'.", idx, fn->nombre);
                    }
                    p = p->siguiente;
                    a = a->next;
                    idx++;
                }
            }
            n->tipo_eval = fn->tipo;
            if (n->tipo_eval.base == TIPO_FLOAT) G_SEM->usa_float = true;
            break;
        }

        case AST_UNOP: {
            Tipo t = analizar_expr(n->c0);
            if (t.base == TIPO_ERROR) {
                n->tipo_eval = t;
                break;
            }
            switch (n->op) {
                case OP_UPLUS:
                case OP_UMINUS:
                    if (!es_tipo_numerico(t)) sem_error(n->linea, "operador unario requiere operando numerico.");
                    n->tipo_eval = t;
                    break;
                case OP_LNOT:
                    n->tipo_eval = crear_tipo_primitivo(TIPO_BOOL);
                    break;
                case OP_BNOT:
                    if (!es_tipo_entero(t)) sem_error(n->linea, "'~' requiere operando entero.");
                    n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
                    break;
                case OP_ADDR:
                    if (!n->c0->es_lvalue && t.base != TIPO_STRUCT && t.base != TIPO_ARRAY) {
                        sem_error(n->linea, "'&' requiere un lvalue asignable.");
                    }
                    n->tipo_eval = crear_tipo_puntero(t, 1);
                    break;
                case OP_DEREF:
                    if (t.nivel_puntero <= 0) {
                        sem_error(n->linea, "'*' requiere un operando de tipo puntero.");
                        n->tipo_eval = crear_tipo_error();
                    } else {
                        Tipo r = t;
                        r.nivel_puntero--;
                        r.tamano_bytes = calcular_tamano_tipo(r);
                        n->tipo_eval = r;
                        n->es_lvalue = true;
                    }
                    break;
                default:
                    n->tipo_eval = t;
                    break;
            }
            break;
        }

        case AST_BINOP: {
            Tipo tl = analizar_expr(n->c0);
            Tipo tr = analizar_expr(n->c1);
            if (tl.base == TIPO_ERROR || tr.base == TIPO_ERROR) {
                n->tipo_eval = crear_tipo_error();
                break;
            }
            switch (n->op) {
                case OP_ADD:
                case OP_SUB:
                case OP_MUL:
                case OP_DIV:
                    if (!es_tipo_numerico(tl) || !es_tipo_numerico(tr)) {
                        sem_error(n->linea, "operador aritmetico requiere operandos numericos.");
                        n->tipo_eval = crear_tipo_error();
                    } else {
                        n->tipo_eval = tipo_comun(tl, tr);
                        if (n->op == OP_DIV && n->tipo_eval.base == TIPO_INT) G_SEM->usa_divs = true;
                    }
                    break;
                case OP_MOD:
                    if (!es_tipo_entero(tl) || !es_tipo_entero(tr)) {
                        sem_error(n->linea, "'%%' requiere operandos enteros.");
                    }
                    G_SEM->usa_divs = true;
                    n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
                    break;
                case OP_POW:
                    if (!es_tipo_numerico(tl) || !es_tipo_numerico(tr)) {
                        sem_error(n->linea, "'**' requiere operandos numericos.");
                        n->tipo_eval = crear_tipo_error();
                    } else if (tl.base == TIPO_FLOAT || tr.base == TIPO_FLOAT) {
                        G_SEM->usa_float = true;
                        G_SEM->usa_math = true;
                        n->tipo_eval = crear_tipo_primitivo(TIPO_FLOAT);
                    } else {
                        G_SEM->usa_ipow = true;
                        n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
                    }
                    break;
                case OP_BAND:
                case OP_BOR:
                case OP_BXOR:
                case OP_SHL:
                case OP_SHR:
                    if (!es_tipo_entero(tl) || !es_tipo_entero(tr)) {
                        sem_error(n->linea, "operador de bits requiere operandos enteros.");
                    }
                    n->tipo_eval = crear_tipo_primitivo(TIPO_INT);
                    break;
                case OP_LT:
                case OP_GT:
                case OP_LE:
                case OP_GE:
                case OP_EQ:
                case OP_NEQ:
                    if (tl.base == TIPO_FLOAT || tr.base == TIPO_FLOAT) {
                        G_SEM->usa_float = true;
                    }
                    n->tipo_eval = crear_tipo_primitivo(TIPO_BOOL);
                    break;
                case OP_LAND:
                case OP_LOR:
                    n->tipo_eval = crear_tipo_primitivo(TIPO_BOOL);
                    break;
                default:
                    n->tipo_eval = tl;
                    break;
            }
            break;
        }

        case AST_ASSIGN: {
            Tipo tl = analizar_expr(n->c0);
            Tipo tr = analizar_expr(n->c1);
            if (!n->c0->es_lvalue) {
                sem_error(n->linea, "el lado izquierdo de la asignacion debe ser un lvalue.");
            }
            if (!es_tipo_asignable(tl, tr)) {
                sem_error(n->linea, "tipos incompatibles en asignacion.");
            }
            if (tl.base == TIPO_INT && tr.base == TIPO_FLOAT) {
                sem_aviso(n->linea, "conversion implicita de float a int (truncamiento).");
                G_SEM->usa_float = true;
            }
            if (tl.base == TIPO_FLOAT || tr.base == TIPO_FLOAT) {
                G_SEM->usa_float = true;
            }
            if ((n->op == OP_DIV_EQ || n->op == OP_MOD_EQ) && tl.base == TIPO_INT) {
                G_SEM->usa_divs = true;
            }
            n->tipo_eval = tl;
            break;
        }

        default:
            n->tipo_eval = crear_tipo_primitivo(TIPO_VOID);
            break;
    }
    return n->tipo_eval;
}

static void analizar_init_list(ASTNode *init, Tipo elem_tipo) {
    if (!init) return;
    if (init->kind == AST_INIT_LIST) {
        for (ASTNode *it = init->c0; it; it = it->next) {
            analizar_init_list(it, elem_tipo);
        }
        return;
    }
    Tipo ti = analizar_expr(init);
    if (elem_tipo.base == TIPO_FLOAT || ti.base == TIPO_FLOAT) {
        G_SEM->usa_float = true;
    }
}

static void analizar_declaracion_local(ASTNode *decl) {
    if (!decl) return;
    ASTNode *type_node = decl->c0;
    for (ASTNode *d = decl->c1; d; d = d->next) {
        Tipo t = resolver_tipo_declaracion(type_node, d->c0, d->linea);
        if (d->ival > 0) {
            t = crear_tipo_puntero(t, (int)d->ival);
        }
        Symbol *sym = insertar_variable(d->sval, t);
        if (!sym) {
            sem_error(d->linea, "redeclaracion de '%s' en el mismo ambito.", d->sval);
        } else {
            d->sym = sym;
            d->tipo_eval = t;
            if (t.base == TIPO_FLOAT || t.elem_base == TIPO_FLOAT) G_SEM->usa_float = true;
        }
        if (d->c1) {
            if (d->c1->kind == AST_INIT_LIST) {
                Tipo elem = crear_tipo_primitivo(t.elem_base != TIPO_DESCONOCIDO ? t.elem_base : t.base);
                analizar_init_list(d->c1, elem);
            } else {
                Tipo ti = analizar_expr(d->c1);
                if (sym && !es_tipo_asignable(t, ti)) {
                    sem_error(d->linea, "inicializador incompatible para '%s'.", d->sval);
                }
                if (t.base == TIPO_INT && ti.base == TIPO_FLOAT) {
                    sem_aviso(d->linea, "conversion implicita de float a int en '%s'.", d->sval);
                    G_SEM->usa_float = true;
                }
            }
        }
    }
}

static void analizar_stmt(ASTNode *n) {
    if (!n) return;
    switch (n->kind) {
        case AST_ANNOTATION:
            analizar_stmt(n->c1);
            break;
        case AST_VAR_DECL:
            analizar_declaracion_local(n);
            break;
        case AST_COMPOUND:
            entrar_ambito();
            for (ASTNode *it = n->c0; it; it = it->next) {
                analizar_stmt(it);
            }
            salir_ambito();
            break;
        case AST_EXPR_STMT:
            analizar_expr(n->c0);
            break;
        case AST_IF:
            analizar_expr(n->c0);
            entrar_ambito();
            for (ASTNode *s = n->c1; s; s = s->next) analizar_stmt(s);
            salir_ambito();
            for (ASTNode *el = n->c2; el; el = el->next) {
                analizar_expr(el->c0);
                entrar_ambito();
                for (ASTNode *s = el->c1; s; s = s->next) analizar_stmt(s);
                salir_ambito();
            }
            if (n->c3) {
                entrar_ambito();
                for (ASTNode *s = n->c3; s; s = s->next) analizar_stmt(s);
                salir_ambito();
            }
            break;
        case AST_WHILE:
            analizar_expr(n->c0);
            G_PROF_CICLO++;
            entrar_ambito();
            for (ASTNode *s = n->c1; s; s = s->next) analizar_stmt(s);
            salir_ambito();
            G_PROF_CICLO--;
            break;
        case AST_FOR_IN: {
            Tipo tcol = analizar_expr(n->c0);
            Tipo telem = crear_tipo_primitivo(TIPO_INT);
            if (tcol.base == TIPO_ARRAY) {
                telem = (tcol.elem_base == TIPO_STRUCT)
                        ? crear_tipo_struct(tcol.elem_struct)
                        : crear_tipo_primitivo(tcol.elem_base);
            } else if (tcol.base == TIPO_MATRIX) {
                Tipo base_el = (tcol.elem_base == TIPO_STRUCT)
                               ? crear_tipo_struct(tcol.elem_struct)
                               : crear_tipo_primitivo(tcol.elem_base);
                telem = crear_tipo_array(base_el, tcol.dimensiones[1]);
            } else if (tcol.base == TIPO_STRING) {
                telem = crear_tipo_primitivo(TIPO_CHAR);
            } else if (tcol.base != TIPO_ERROR) {
                sem_error(n->linea, "'for ... in' requiere un arreglo, matriz o cadena.");
            }
            G_PROF_CICLO++;
            entrar_ambito();
            /* Si la variable ya existe en un ambito externo (ej. int val = 0; for val in fib), reutilizarla; si no, declararla en el ciclo */
            Symbol *var = buscar_simbolo(n->sval);
            if (!var) {
                var = insertar_variable(n->sval, telem);
            }
            n->sym = var;
            n->tipo_eval = telem;
            for (ASTNode *s = n->c1; s; s = s->next) analizar_stmt(s);
            salir_ambito();
            G_PROF_CICLO--;
            break;
        }
        case AST_FOR_C:
            G_PROF_CICLO++;
            entrar_ambito();
            if (n->c0) analizar_stmt(n->c0);
            if (n->c1) analizar_expr(n->c1);
            if (n->c2) analizar_expr(n->c2);
            for (ASTNode *s = n->c3; s; s = s->next) analizar_stmt(s);
            salir_ambito();
            G_PROF_CICLO--;
            break;
        case AST_PRINT:
            for (ASTNode *a = n->c0; a; a = a->next) {
                Tipo ta = analizar_expr(a);
                if (ta.base == TIPO_INT) G_SEM->usa_print_int = true;
                else if (ta.base == TIPO_FLOAT) G_SEM->usa_float = true;
                else if (ta.base == TIPO_STRING) G_SEM->usa_print_str = true;
            }
            break;
        case AST_RETURN:
            if (G_RUTINA) {
                if (G_RUTINA->categoria == SIMBOLO_PROC) {
                    if (n->c0) sem_error(n->linea, "un procedimiento 'proc' no puede retornar un valor.");
                } else {
                    if (!n->c0) {
                        sem_error(n->linea, "la funcion '%s' debe retornar un valor.", G_RUTINA->nombre);
                    } else {
                        Tipo tr = analizar_expr(n->c0);
                        if (!es_tipo_asignable(G_RUTINA->tipo, tr)) {
                            sem_error(n->linea, "tipo de retorno incompatible en '%s'.", G_RUTINA->nombre);
                        } else if (G_RUTINA->tipo.base == TIPO_FLOAT && tr.base != TIPO_FLOAT) {
                            G_SEM->usa_float = true;
                        } else if (G_RUTINA->tipo.base == TIPO_INT && tr.base == TIPO_FLOAT) {
                            sem_aviso(n->linea, "conversion implicita de float a int en retorno de '%s'.",
                                      G_RUTINA->nombre);
                            G_SEM->usa_float = true;
                        }
                    }
                }
            }
            break;
        case AST_BREAK:
        case AST_CONTINUE:
            if (G_PROF_CICLO <= 0) {
                sem_error(n->linea, "'%s' fuera de un ciclo.", n->kind == AST_BREAK ? "break" : "continue");
            }
            break;
        case AST_ASM_BLOCK:
            for (ASTNode *ins = n->c0; ins; ins = ins->next) {
                for (ASTNode *op = ins->c0; op; op = op->next) {
                    analizar_expr(op);
                }
            }
            break;
        case AST_HALT:
        case AST_EMPTY:
            break;
        default:
            break;
    }
}

void semantico_analizar(ASTNode *programa, EstadoSemantico *estado) {
    memset(estado, 0, sizeof(*estado));
    G_SEM = estado;
    G_RUTINA = NULL;
    G_PROF_CICLO = 0;

    if (!programa || programa->kind != AST_PROGRAM) return;

    /* === PASADA 1: Registrar structs, firmas de rutinas y variables globales === */
    for (ASTNode *it = programa->c0; it; it = it->next) {
        ASTNode *cur = it;
        while (cur && cur->kind == AST_ANNOTATION) cur = cur->c1;
        if (!cur) continue;

        if (cur->kind == AST_STRUCT_DECL) {
            bool con_cuerpo = !cur->flag;
            Symbol *st = registrar_tipo_struct(cur->sval, con_cuerpo);
            if (!st) {
                sem_error(cur->linea, "redefinicion de struct '%s'.", cur->sval);
                continue;
            }
            cur->sym = st;
            if (con_cuerpo) {
                for (ASTNode *fd = cur->c0; fd; fd = fd->next) {
                    ASTNode *tn = fd->c0;
                    for (ASTNode *dl = fd->c1; dl; dl = dl->next) {
                        Tipo ft = resolver_tipo_declaracion(tn, dl->c0, dl->linea);
                        if (dl->ival > 0) ft = crear_tipo_puntero(ft, (int)dl->ival);
                        if (!agregar_campo_a_struct(st, dl->sval, ft)) {
                            sem_error(dl->linea, "campo duplicado '%s' en struct '%s'.", dl->sval, cur->sval);
                        }
                    }
                }
            }
        } else if (cur->kind == AST_FUNC_DECL) {
            Symbol *fn = NULL;
            if (cur->is_func) {
                Tipo rt = resolver_tipo_declaracion(cur->c1, NULL, cur->linea);
                if (cur->c1 && cur->c1->ival > 0) rt = crear_tipo_puntero(rt, (int)cur->c1->ival);
                fn = insertar_funcion(cur->sval, rt, cur->flag);
            } else {
                fn = insertar_procedimiento(cur->sval, cur->flag);
            }
            if (!fn) {
                sem_error(cur->linea, "redeclaracion de rutina '%s'.", cur->sval);
                continue;
            }
            cur->sym = fn;
            if (strcmp(cur->sval, "main") == 0) estado->tiene_main = true;

            int off = 8; /* +0..+7 guarda caller dx_FP */
            for (ASTNode *p = cur->c0; p; p = p->next) {
                Tipo pt = resolver_tipo_declaracion(p->c0, p->c1, p->linea);
                if (p->ival > 0) pt = crear_tipo_puntero(pt, (int)p->ival);
                if (pt.base == TIPO_ARRAY || pt.base == TIPO_MATRIX) {
                    /* Arreglos y matrices se pasan por referencia (8 bytes direccion) */
                    pt.tamano_bytes = 8;
                }
                size_t sz = calcular_tamano_tipo(pt);
                if (sz == 0) sz = 8;
                agregar_parametro_a_funcion(fn, p->sval, pt, off);
                off += (int)(((sz + 7) / 8) * 8);
            }
        } else if (cur->kind == AST_VAR_DECL) {
            analizar_declaracion_local(cur);
        }
    }

    /* === PASADA 2: Analizar cuerpos de funciones, sentencias y calcular marcos === */
    for (ASTNode *it = programa->c0; it; it = it->next) {
        ASTNode *cur = it;
        while (cur && cur->kind == AST_ANNOTATION) cur = cur->c1;
        if (!cur) continue;

        if (cur->kind == AST_FUNC_DECL && cur->sym) {
            Symbol *fn = cur->sym;
            G_RUTINA = fn;
            entrar_ambito_rutina();

            /* Insertar parametros en el ambito de la rutina */
            for (ParametroNodo *p = fn->parametros; p; p = p->siguiente) {
                Symbol *ps = insertar_parametro(p->nombre, p->tipo);
                if (!ps) {
                    sem_error(cur->linea, "parametro duplicado '%s' en '%s'.", p->nombre, fn->nombre);
                } else {
                    ps->offset_marco = p->offset_marco;
                }
            }

            if (cur->c2 && cur->c2->kind == AST_COMPOUND) {
                for (ASTNode *s = cur->c2->c0; s; s = s->next) {
                    analizar_stmt(s);
                }
            }

            fn->tamano_marco = obtener_tamano_marco_actual();
            salir_ambito();
            G_RUTINA = NULL;
        } else if (cur->kind != AST_STRUCT_DECL && cur->kind != AST_VAR_DECL) {
            analizar_stmt(cur);
        }
    }

    if (!estado->tiene_main) {
        sem_aviso(1, "no se definio punto de entrada 'proc main()'.");
    }
}
