/*
 * generador.c - Generacion de Codigo Ensamblador DUOX (64 bits)
 *
 * Emite instrucciones nativas del ISA DUOX (docs/ISA_CPU.md) antes de incluir
 * las bibliotecas precompiladas (<macros>, <fpu>, <mate>), evitando que las macros
 * CALL/JLT/JGT tapen los mnemonicos nativos.
 *
 * Modelo de ejecucion:
 *   - Marcos de activacion en pila de software (dx_FP, dx_SPS).
 *   - Acceso indirecto a memoria mediante BP = 0xFFFF (65535):
 *         <dir en TOS> ; PUSH 65535 ; SUB ; LOAD_OFF
 *   - Aritmetica IEEE 754 binary64 mediante servicios FPU (INT 16..29) y mate.lib.
 */

#include "generador.h"
#include <stdarg.h>

#define MAX_STRINGS 256
#define MAX_FLOATS  256

typedef struct {
    char label[32];
    char *texto;
} StrConst;

typedef struct {
    char label[32];
    double valor;
} FltConst;

static FILE *OUT = NULL;
static EstadoSemantico *G_EST = NULL;
static int lbl_seq = 0;

static StrConst str_table[MAX_STRINGS];
static int num_strings = 0;

static FltConst flt_table[MAX_FLOATS];
static int num_floats = 0;

/* Contexto por funcion para temporales, retorno y saltos de ciclo */
static int cur_temp_cursor = 8;
static int cur_frame_max = 8;
static char cur_fin_label[96];
static Tipo cur_ret_type;

#define MAX_LOOP_NEST 32
static char loop_break_lbl[MAX_LOOP_NEST][32];
static char loop_cont_lbl[MAX_LOOP_NEST][32];
static int loop_sp = 0;

static void emit(const char *fmt, ...) {
    va_list ap;
    fprintf(OUT, "    ");
    va_start(ap, fmt);
    vfprintf(OUT, fmt, ap);
    va_end(ap);
    fprintf(OUT, "\n");
}

static void emit_lbl(const char *lbl) {
    fprintf(OUT, "%s:\n", lbl);
}

static void nueva_lbl(char *buf, size_t cap, const char *pref) {
    snprintf(buf, cap, "dx_%s_%d", pref, ++lbl_seq);
}

static int alloc_temp(void) {
    int off = cur_temp_cursor;
    cur_temp_cursor += 8;
    if (cur_temp_cursor > cur_frame_max) {
        cur_frame_max = cur_temp_cursor;
    }
    return off;
}

static const char *intern_string(const char *s) {
    for (int i = 0; i < num_strings; i++) {
        if (strcmp(str_table[i].texto, s) == 0) return str_table[i].label;
    }
    if (num_strings >= MAX_STRINGS) return "dx_str_0";
    snprintf(str_table[num_strings].label, 32, "dx_str_%d", num_strings);
    str_table[num_strings].texto = ast_strdup(s);
    return str_table[num_strings++].label;
}

static const char *intern_float(double v) {
    for (int i = 0; i < num_floats; i++) {
        if (flt_table[i].valor == v) return flt_table[i].label;
    }
    if (num_floats >= MAX_FLOATS) return "dx_flt_0";
    snprintf(flt_table[num_floats].label, 32, "dx_flt_%d", num_floats);
    flt_table[num_floats].valor = v;
    return flt_table[num_floats++].label;
}

/* Deja en TOS la direccion absoluta MEM[dx_FP + off] */
static void emit_frame_addr(int off) {
    emit("LOAD dx_FP");
    if (off != 0) {
        emit("PUSH %d", off);
        emit("ADD");
    }
}

/* Lee palabra en [dx_FP + off] hacia TOS */
static void emit_load_frame(int off) {
    emit_frame_addr(off);
    emit("PUSH 65535");
    emit("SUB");
    emit("LOAD_OFF");
}

/* Escribe dx_R2 en [dx_FP + off] */
static void emit_store_r2_frame(int off) {
    emit_frame_addr(off);
    emit("PUSH 65535");
    emit("SUB");
    emit("LOAD dx_R2");
    emit("SWAP");
    emit("STORE_OFF");
}

/* Escribe TOS en [dx_FP + off] */
static void emit_store_tos_frame(int off) {
    emit("STORE dx_R2");
    emit_store_r2_frame(off);
}

/* Lee palabra en direccion guardada en slot tmp_addr hacia TOS */
static void emit_load_indirect_slot(int tmp_addr) {
    emit_load_frame(tmp_addr);
    emit("PUSH 65535");
    emit("SUB");
    emit("LOAD_OFF");
}

/* Escribe dx_R2 en direccion guardada en slot tmp_addr */
static void emit_store_r2_indirect_slot(int tmp_addr) {
    emit_load_frame(tmp_addr);
    emit("PUSH 65535");
    emit("SUB");
    emit("LOAD dx_R2");
    emit("SWAP");
    emit("STORE_OFF");
}

/* Prototipos */
static int gen_lvalue_addr(ASTNode *n);
static int gen_expr(ASTNode *n);
static void gen_stmt(ASTNode *n);

/* Evalua una expresion convirtiendo int->float si target_float es true */
static int gen_expr_as(ASTNode *n, bool target_float) {
    int slot = gen_expr(n);
    if (target_float && n->tipo_eval.base != TIPO_FLOAT && n->tipo_eval.nivel_puntero == 0) {
        int fslot = alloc_temp();
        emit_load_frame(slot);
        emit("STORE dx_FA");
        emit("CALL dx_rt_fi2f");
        emit("LOAD dx_FR");
        emit_store_tos_frame(fslot);
        return fslot;
    }
    if (!target_float && n->tipo_eval.base == TIPO_FLOAT && n->tipo_eval.nivel_puntero == 0) {
        int islot = alloc_temp();
        emit_load_frame(slot);
        emit("STORE dx_FA");
        emit("CALL dx_rt_ff2i");
        emit("LOAD dx_FR");
        emit_store_tos_frame(islot);
        return islot;
    }
    return slot;
}

/* Escribe dx_R2 en etiqueta_global + off bytes (acceso indirecto BP=0xFFFF) */
static void emit_store_r2_global_off(const char *etiqueta, int off) {
    emit("PUSH %s", etiqueta);
    if (off != 0) {
        emit("PUSH %d", off);
        emit("ADD");
    }
    emit("PUSH 65535");
    emit("SUB");
    emit("LOAD dx_R2");
    emit("SWAP");
    emit("STORE_OFF");
}

/* Inicializa recursivamente elementos planos o anidados ({...}) desde offset base */
static void emit_init_list_elems(ASTNode *init, bool elem_float, const char *global_lbl,
                                 int base_off, int max_elems, int *idx) {
    if (!init || *idx >= max_elems) return;
    if (init->kind == AST_INIT_LIST) {
        for (ASTNode *it = init->c0; it && *idx < max_elems; it = it->next) {
            emit_init_list_elems(it, elem_float, global_lbl, base_off, max_elems, idx);
        }
        return;
    }
    int vs = gen_expr_as(init, elem_float);
    emit_load_frame(vs);
    emit("STORE dx_R2");
    if (global_lbl) {
        emit_store_r2_global_off(global_lbl, base_off + (*idx) * 8);
    } else {
        emit_store_r2_frame(base_off + (*idx) * 8);
    }
    (*idx)++;
}

/* Devuelve slot temporal que contiene la direccion en RAM del lvalue */
static int gen_lvalue_addr(ASTNode *n) {
    int addr_slot = alloc_temp();
    if (!n) return addr_slot;

    if (n->kind == AST_IDENT && n->sym) {
        if (n->sym->es_global) {
            emit("PUSH %s", n->sym->etiqueta);
        } else {
            emit_frame_addr(n->sym->offset_marco);
        }
        emit_store_tos_frame(addr_slot);
        return addr_slot;
    }

    if (n->kind == AST_UNOP && n->op == OP_DEREF) {
        return gen_expr(n->c0);
    }

    if (n->kind == AST_MEMBER) {
        int base_slot;
        if (n->flag) {
            /* p->campo: evaluar p */
            base_slot = gen_expr(n->c0);
        } else {
            /* s.campo: obtener direccion de s */
            base_slot = gen_lvalue_addr(n->c0);
        }
        Symbol *st = buscar_struct(n->c0->tipo_eval.nombre_struct);
        CampoStruct *campo = st ? buscar_campo_en_struct(st, n->sval) : NULL;
        int off = campo ? campo->offset_bytes : 0;
        emit_load_frame(base_slot);
        if (off != 0) {
            emit("PUSH %d", off);
            emit("ADD");
        }
        emit_store_tos_frame(addr_slot);
        return addr_slot;
    }

    if (n->kind == AST_INDEX) {
        /* Arreglo o matriz (2D: n->c0 es otro AST_INDEX sobre matrix) */
        if (n->c0->kind == AST_INDEX && n->c0->c0->tipo_eval.base == TIPO_MATRIX) {
            ASTNode *mat = n->c0->c0;
            bool es_almacenado = (mat->kind == AST_MEMBER) ||
                                 (mat->kind == AST_IDENT && mat->sym &&
                                  mat->sym->tipo.base == TIPO_MATRIX &&
                                  mat->sym->categoria != SIMBOLO_PARAMETRO);
            int base_slot = es_almacenado ? gen_lvalue_addr(mat) : gen_expr(mat);
            int i_slot = gen_expr(n->c0->c1);
            int j_slot = gen_expr(n->c1);
            int cols = mat->tipo_eval.dimensiones[1] > 0 ? mat->tipo_eval.dimensiones[1] : 1;
            /* direccion = base + 16 + (i * cols + j) * 8 (max 2 registros TOS/NOS) */
            emit_load_frame(i_slot);
            emit("PUSH %d", cols);
            emit("MUL");
            emit("STORE dx_R1");
            emit_load_frame(j_slot);
            emit("LOAD dx_R1");
            emit("ADD");
            emit("PUSH 8");
            emit("MUL");
            emit("PUSH 16");
            emit("ADD");
            emit("STORE dx_R1");
            emit_load_frame(base_slot);
            emit("LOAD dx_R1");
            emit("ADD");
            emit_store_tos_frame(addr_slot);
            return addr_slot;
        } else {
            ASTNode *arr = n->c0;
            bool es_almacenado = (arr->kind == AST_MEMBER &&
                                  (arr->tipo_eval.base == TIPO_ARRAY || arr->tipo_eval.base == TIPO_MATRIX)) ||
                                 (arr->kind == AST_IDENT && arr->sym &&
                                  arr->tipo_eval.base == TIPO_ARRAY &&
                                  arr->sym->categoria != SIMBOLO_PARAMETRO);
            int base_slot = es_almacenado ? gen_lvalue_addr(arr) : gen_expr(arr);
            int idx_slot = gen_expr(n->c1);
            int header = (n->c0->tipo_eval.nivel_puntero > 0) ? 0 : 16;
            emit_load_frame(idx_slot);
            emit("PUSH 8");
            emit("MUL");
            if (header > 0) {
                emit("PUSH %d", header);
                emit("ADD");
            }
            emit("STORE dx_R1");
            emit_load_frame(base_slot);
            emit("LOAD dx_R1");
            emit("ADD");
            emit_store_tos_frame(addr_slot);
            return addr_slot;
        }
    }

    return addr_slot;
}

static int gen_expr(ASTNode *n) {
    int slot = alloc_temp();
    if (!n) return slot;

    switch (n->kind) {
        case AST_LIT_INT:
        case AST_LIT_CHAR:
        case AST_LIT_BOOL:
            emit("PUSH %lld", n->ival);
            emit_store_tos_frame(slot);
            break;

        case AST_LIT_NULL:
            emit("PUSH 0");
            emit_store_tos_frame(slot);
            break;

        case AST_LIT_FLOAT: {
            const char *fl = intern_float(n->fval);
            emit("LOAD %s", fl);
            emit_store_tos_frame(slot);
            break;
        }

        case AST_LIT_STR: {
            const char *sl = intern_string(n->sval ? n->sval : "");
            emit("PUSH %s", sl);
            emit_store_tos_frame(slot);
            break;
        }

        case AST_IDENT:
            if (!n->sym) {
                emit("PUSH 0");
                emit_store_tos_frame(slot);
            } else if (n->sym->tipo.base == TIPO_ARRAY || n->sym->tipo.base == TIPO_MATRIX) {
                /* Un arreglo/matriz como expresion entrega su direccion base */
                if (n->sym->es_global) emit("PUSH %s", n->sym->etiqueta);
                else if (n->sym->categoria == SIMBOLO_PARAMETRO) emit_load_frame(n->sym->offset_marco);
                else emit_frame_addr(n->sym->offset_marco);
                emit_store_tos_frame(slot);
            } else if (n->sym->es_global) {
                emit("LOAD %s", n->sym->etiqueta);
                emit_store_tos_frame(slot);
            } else {
                emit_load_frame(n->sym->offset_marco);
                emit_store_tos_frame(slot);
            }
            break;

        case AST_SIZEOF:
            emit("PUSH %lld", n->ival > 0 ? n->ival : 8LL);
            emit_store_tos_frame(slot);
            break;

        case AST_INPUT:
            emit("PUSH 208"); /* Puerto 0xD0 */
            emit("IN_PORT");
            emit_store_tos_frame(slot);
            break;

        case AST_INDEX:
        case AST_MEMBER: {
            int addr = gen_lvalue_addr(n);
            emit_load_indirect_slot(addr);
            emit_store_tos_frame(slot);
            break;
        }

        case AST_UNOP:
            if (n->op == OP_ADDR) {
                return gen_lvalue_addr(n->c0);
            } else if (n->op == OP_DEREF) {
                int ptr = gen_expr(n->c0);
                emit_load_indirect_slot(ptr);
                emit_store_tos_frame(slot);
            } else {
                int v = gen_expr(n->c0);
                if (n->op == OP_UPLUS) {
                    return v;
                } else if (n->op == OP_UMINUS) {
                    if (n->tipo_eval.base == TIPO_FLOAT) {
                        emit_load_frame(v);
                        emit("STORE dx_FA");
                        emit("CALL dx_rt_fneg");
                        emit("LOAD dx_FR");
                    } else {
                        emit_load_frame(v);
                        emit("STORE dx_R1");
                        emit("PUSH 0");
                        emit("LOAD dx_R1");
                        emit("SUB");
                    }
                    emit_store_tos_frame(slot);
                } else if (n->op == OP_BNOT) {
                    emit_load_frame(v);
                    emit("NOT");
                    emit_store_tos_frame(slot);
                } else if (n->op == OP_LNOT) {
                    char lf[32], le[32];
                    nueva_lbl(lf, sizeof(lf), "not_f");
                    nueva_lbl(le, sizeof(le), "not_e");
                    emit_load_frame(v);
                    emit("PUSH 0");
                    emit("SUB");
                    emit("JZ %s", lf);
                    emit("PUSH 0");
                    emit("JMP %s", le);
                    emit_lbl(lf);
                    emit("PUSH 1");
                    emit_lbl(le);
                    emit_store_tos_frame(slot);
                }
            }
            break;

        case AST_ASSIGN: {
            int rslot = gen_expr_as(n->c1, n->tipo_eval.base == TIPO_FLOAT);
            int laddr = gen_lvalue_addr(n->c0);
            if (n->op == OP_ASSIGN) {
                emit_load_frame(rslot);
                emit("STORE dx_R2");
                emit_store_r2_indirect_slot(laddr);
                emit("LOAD dx_R2");
                emit_store_tos_frame(slot);
            } else {
                int cur = alloc_temp();
                emit_load_indirect_slot(laddr);
                emit_store_tos_frame(cur);
                if (n->tipo_eval.base == TIPO_FLOAT) {
                    emit_load_frame(cur);
                    emit("STORE dx_FA");
                    emit_load_frame(rslot);
                    emit("STORE dx_FB");
                    if (n->op == OP_PLUS_EQ) emit("CALL dx_rt_fadd");
                    else if (n->op == OP_MINUS_EQ) emit("CALL dx_rt_fsub");
                    else if (n->op == OP_MUL_EQ) emit("CALL dx_rt_fmul");
                    else if (n->op == OP_DIV_EQ) emit("CALL dx_rt_fdiv");
                    emit("LOAD dx_FR");
                } else {
                    if (n->op == OP_DIV_EQ || n->op == OP_MOD_EQ) {
                        emit_load_frame(cur);
                        emit("STORE dx_R1");
                        emit_load_frame(rslot);
                        emit("STORE dx_R2");
                        emit(n->op == OP_DIV_EQ ? "CALL dx_rt_divs" : "CALL dx_rt_mods");
                        emit("LOAD dx_RV");
                    } else {
                        emit_load_frame(rslot);
                        emit("STORE dx_R1");
                        emit_load_frame(cur);
                        emit("LOAD dx_R1");
                        if (n->op == OP_PLUS_EQ) emit("ADD");
                        else if (n->op == OP_MINUS_EQ) emit("SUB");
                        else if (n->op == OP_MUL_EQ) emit("MUL");
                    }
                }
                emit("STORE dx_R2");
                emit_store_r2_indirect_slot(laddr);
                emit("LOAD dx_R2");
                emit_store_tos_frame(slot);
            }
            break;
        }

        case AST_BINOP: {
            /* Cortocircuito para && y || */
            if (n->op == OP_LAND || n->op == OP_LOR) {
                char lsc[32], lend[32];
                nueva_lbl(lsc, sizeof(lsc), "sc");
                nueva_lbl(lend, sizeof(lend), "sce");
                int ls = gen_expr(n->c0);
                emit_load_frame(ls);
                emit("PUSH 0");
                emit("SUB");
                if (n->op == OP_LAND) {
                    emit("JZ %s", lsc);
                    int rs = gen_expr(n->c1);
                    emit_load_frame(rs);
                    emit("PUSH 0");
                    emit("SUB");
                    emit("JZ %s", lsc);
                    emit("PUSH 1");
                    emit("JMP %s", lend);
                    emit_lbl(lsc);
                    emit("PUSH 0");
                    emit_lbl(lend);
                } else {
                    emit("JNZ %s", lsc);
                    int rs = gen_expr(n->c1);
                    emit_load_frame(rs);
                    emit("PUSH 0");
                    emit("SUB");
                    emit("JNZ %s", lsc);
                    emit("PUSH 0");
                    emit("JMP %s", lend);
                    emit_lbl(lsc);
                    emit("PUSH 1");
                    emit_lbl(lend);
                }
                emit_store_tos_frame(slot);
                break;
            }

            bool is_flt = (n->c0->tipo_eval.base == TIPO_FLOAT || n->c1->tipo_eval.base == TIPO_FLOAT);

            if (n->op == OP_POW && is_flt) {
                /* Optimizacion IEEE 754: x ** 0.5 usa raiz cuadrada exacta (Heron), x ** 2.0 usa x*x */
                if (n->c1->kind == AST_LIT_FLOAT && n->c1->fval == 0.5) {
                    int ls = gen_expr_as(n->c0, true);
                    emit_load_frame(ls);
                    emit("STORE dx_FA");
                    emit("CALL dx_rt_fsqrt");
                    emit("LOAD dx_FR");
                    emit_store_tos_frame(slot);
                    break;
                }
                if (n->c1->kind == AST_LIT_FLOAT && n->c1->fval == 2.0) {
                    int ls = gen_expr_as(n->c0, true);
                    emit_load_frame(ls);
                    emit("STORE dx_FA");
                    emit("STORE dx_FB");
                    emit("CALL dx_rt_fmul");
                    emit("LOAD dx_FR");
                    emit_store_tos_frame(slot);
                    break;
                }
                int ls = gen_expr_as(n->c0, true);
                int rs = gen_expr_as(n->c1, true);
                emit_load_frame(ls);
                emit("STORE dx_FA");
                emit_load_frame(rs);
                emit("STORE dx_FB");
                emit("CALL dx_rt_fpow");
                emit("LOAD dx_FR");
                emit_store_tos_frame(slot);
                break;
            }

            if (is_flt) {
                int ls = gen_expr_as(n->c0, true);
                int rs = gen_expr_as(n->c1, true);
                emit_load_frame(ls);
                emit("STORE dx_FA");
                emit_load_frame(rs);
                emit("STORE dx_FB");
                if (n->op == OP_ADD) { emit("CALL dx_rt_fadd"); emit("LOAD dx_FR"); }
                else if (n->op == OP_SUB) { emit("CALL dx_rt_fsub"); emit("LOAD dx_FR"); }
                else if (n->op == OP_MUL) { emit("CALL dx_rt_fmul"); emit("LOAD dx_FR"); }
                else if (n->op == OP_DIV) { emit("CALL dx_rt_fdiv"); emit("LOAD dx_FR"); }
                else {
                    /* Comparacion float: dx_FR = 0 (=), 1 (<), 2 (>), 3 (NaN) */
                    char lt[32], le[32];
                    nueva_lbl(lt, sizeof(lt), "fcmp_t");
                    nueva_lbl(le, sizeof(le), "fcmp_e");
                    emit("CALL dx_rt_fcmp");
                    emit("LOAD dx_FR");
                    if (n->op == OP_EQ) {
                        emit("PUSH 0"); emit("SUB"); emit("JZ %s", lt);
                    } else if (n->op == OP_NEQ) {
                        emit("PUSH 0"); emit("SUB"); emit("JNZ %s", lt);
                    } else if (n->op == OP_LT) {
                        emit("PUSH 1"); emit("SUB"); emit("JZ %s", lt);
                    } else if (n->op == OP_GT) {
                        emit("PUSH 2"); emit("SUB"); emit("JZ %s", lt);
                    } else if (n->op == OP_LE) {
                        emit("PUSH 0"); emit("SUB"); emit("JZ %s", lt);
                        emit("LOAD dx_FR"); emit("PUSH 1"); emit("SUB"); emit("JZ %s", lt);
                    } else if (n->op == OP_GE) {
                        emit("PUSH 0"); emit("SUB"); emit("JZ %s", lt);
                        emit("LOAD dx_FR"); emit("PUSH 2"); emit("SUB"); emit("JZ %s", lt);
                    }
                    emit("PUSH 0");
                    emit("JMP %s", le);
                    emit_lbl(lt);
                    emit("PUSH 1");
                    emit_lbl(le);
                }
                emit_store_tos_frame(slot);
                break;
            }

            /* Operaciones enteras */
            int ls = gen_expr(n->c0);
            int rs = gen_expr(n->c1);
            if (n->op == OP_DIV || n->op == OP_MOD || n->op == OP_POW) {
                emit_load_frame(ls);
                emit("STORE dx_R1");
                emit_load_frame(rs);
                emit("STORE dx_R2");
                if (n->op == OP_DIV) emit("CALL dx_rt_divs");
                else if (n->op == OP_MOD) emit("CALL dx_rt_mods");
                else emit("CALL dx_rt_ipow");
                emit("LOAD dx_RV");
                emit_store_tos_frame(slot);
            } else if (n->op >= OP_EQ && n->op <= OP_GE) {
                char lt[32], le[32];
                nueva_lbl(lt, sizeof(lt), "cmp_t");
                nueva_lbl(le, sizeof(le), "cmp_e");
                emit_load_frame(rs);
                emit("STORE dx_R1");
                emit_load_frame(ls);
                emit("LOAD dx_R1");
                emit("SUB");
                if (n->op == OP_EQ) emit("JZ %s", lt);
                else if (n->op == OP_NEQ) emit("JNZ %s", lt);
                else if (n->op == OP_LT) emit("JLT %s", lt);
                else if (n->op == OP_GT) emit("JGT %s", lt);
                else if (n->op == OP_LE) { emit("JLT %s", lt); emit("JZ %s", lt); }
                else if (n->op == OP_GE) { emit("JGT %s", lt); emit("JZ %s", lt); }
                emit("PUSH 0");
                emit("JMP %s", le);
                emit_lbl(lt);
                emit("PUSH 1");
                emit_lbl(le);
                emit_store_tos_frame(slot);
            } else {
                emit_load_frame(rs);
                emit("STORE dx_R1");
                emit_load_frame(ls);
                emit("LOAD dx_R1");
                switch (n->op) {
                    case OP_ADD: emit("ADD"); break;
                    case OP_SUB: emit("SUB"); break;
                    case OP_MUL: emit("MUL"); break;
                    case OP_BAND: emit("AND"); break;
                    case OP_BOR:  emit("OR"); break;
                    case OP_BXOR: emit("XOR"); break;
                    case OP_SHL:  emit("SHL"); break;
                    case OP_SHR:  emit("SHR"); break;
                    default: break;
                }
                emit_store_tos_frame(slot);
            }
            break;
        }

        case AST_CALL: {
            Symbol *fn = n->sym;
            const char *fname = (n->c0 && n->c0->kind == AST_IDENT) ? n->c0->sval : n->sval;
            if (!fn && fname && strcmp(fname, "malloc") == 0) {
                if (n->c1) {
                    int arg = gen_expr(n->c1);
                    emit_load_frame(arg);
                } else {
                    emit("PUSH 0");
                }
                emit("STORE dx_MM_SIZE");
                emit("LOAD dx_SPS");
                emit("STORE dx_MM_STACK");
                emit("CALL dx_mm_malloc");
                emit("LOAD dx_MM_RES");
                emit_store_tos_frame(slot);
                break;
            }
            if (!fn && fname && strcmp(fname, "free") == 0) {
                if (n->c1) {
                    int arg = gen_expr(n->c1);
                    emit_load_frame(arg);
                } else {
                    emit("PUSH 0");
                }
                emit("STORE dx_MM_ARG");
                emit("CALL dx_mm_free");
                char libre_ok[32];
                nueva_lbl(libre_ok, sizeof(libre_ok), "free_ok");
                emit("LOAD dx_MM_STATUS");
                emit("PUSH 0");
                emit("SUB");
                emit("JZ %s", libre_ok);
                emit("PUSH %s", intern_string("\n[Error] free: puntero invalido o "
                                              "doble free\n"));
                emit("STORE dx_R1");
                emit("CALL dx_rt_print_str");
                emit("HALT");
                emit_lbl(libre_ok);
                emit("PUSH 0");
                emit_store_tos_frame(slot);
                break;
            }
            if (!fn) {
                emit("PUSH 0");
                emit_store_tos_frame(slot);
                break;
            }
            /* Evaluar todos los argumentos en temporales propios antes de copiar al marco nuevo */
            int arg_slots[32];
            int nargs = 0;
            ParametroNodo *p = fn->parametros;
            for (ASTNode *a = n->c1; a && nargs < 32; a = a->next) {
                bool want_flt = (p && p->tipo.base == TIPO_FLOAT && p->tipo.nivel_puntero == 0);
                if (p && p->tipo.base == TIPO_STRUCT && p->tipo.nivel_puntero == 0) {
                    arg_slots[nargs++] = gen_lvalue_addr(a);
                } else {
                    arg_slots[nargs++] = gen_expr_as(a, want_flt);
                }
                if (p) p = p->siguiente;
            }
            /* Copiar argumentos al nuevo marco ubicado en MEM[dx_SPS + offset_marco] */
            p = fn->parametros;
            for (int i = 0; i < nargs && p; i++, p = p->siguiente) {
                if (p->tipo.base == TIPO_STRUCT && p->tipo.nivel_puntero == 0) {
                    size_t words = calcular_tamano_tipo(p->tipo) / 8;
                    if (words == 0) words = 1;
                    for (size_t w = 0; w < words; w++) {
                        /* Leer palabra w del struct fuente */
                        emit_load_frame(arg_slots[i]);
                        if (w > 0) { emit("PUSH %zu", w * 8); emit("ADD"); }
                        emit("PUSH 65535");
                        emit("SUB");
                        emit("LOAD_OFF");
                        emit("STORE dx_R2");
                        /* Escribir en MEM[dx_SPS + p->offset_marco + w*8] */
                        emit("LOAD dx_SPS");
                        emit("PUSH %d", p->offset_marco + (int)(w * 8));
                        emit("ADD");
                        emit("PUSH 65535");
                        emit("SUB");
                        emit("LOAD dx_R2");
                        emit("SWAP");
                        emit("STORE_OFF");
                    }
                } else {
                    emit_load_frame(arg_slots[i]);
                    emit("STORE dx_R2");
                    emit("LOAD dx_SPS");
                    emit("PUSH %d", p->offset_marco);
                    emit("ADD");
                    emit("PUSH 65535");
                    emit("SUB");
                    emit("LOAD dx_R2");
                    emit("SWAP");
                    emit("STORE_OFF");
                }
            }
            emit("CALL %s", fn->etiqueta);
            emit("LOAD dx_RV");
            emit_store_tos_frame(slot);
            break;
        }

        default:
            break;
    }
    return slot;
}

static void gen_var_decl(ASTNode *decl) {
    for (ASTNode *d = decl->c1; d; d = d->next) {
        Symbol *s = d->sym;
        if (!s || s->es_global) continue;
        if (s->tipo.base == TIPO_ARRAY) {
            int cap = s->tipo.dimensiones[0] > 0 ? s->tipo.dimensiones[0] : 1;
            /* Escribir encabezado [cap, cap] */
            emit("PUSH %d", cap);
            emit("STORE dx_R2");
            emit_store_r2_frame(s->offset_marco);
            emit_store_r2_frame(s->offset_marco + 8);
            if (d->c1 && d->c1->kind == AST_INIT_LIST) {
                int idx = 0;
                emit_init_list_elems(d->c1, s->tipo.elem_base == TIPO_FLOAT,
                                     NULL, s->offset_marco + 16, cap, &idx);
            }
        } else if (s->tipo.base == TIPO_MATRIX) {
            int filas = s->tipo.dimensiones[0] > 0 ? s->tipo.dimensiones[0] : 1;
            int cols  = s->tipo.dimensiones[1] > 0 ? s->tipo.dimensiones[1] : 1;
            emit("PUSH %d", filas);
            emit("STORE dx_R2");
            emit_store_r2_frame(s->offset_marco);
            emit("PUSH %d", cols);
            emit("STORE dx_R2");
            emit_store_r2_frame(s->offset_marco + 8);
            if (d->c1 && d->c1->kind == AST_INIT_LIST) {
                int idx = 0;
                emit_init_list_elems(d->c1, s->tipo.elem_base == TIPO_FLOAT,
                                     NULL, s->offset_marco + 16, filas * cols, &idx);
            }
        } else if (d->c1) {
            int vs = gen_expr_as(d->c1, s->tipo.base == TIPO_FLOAT);
            emit_load_frame(vs);
            emit("STORE dx_R2");
            emit_store_r2_frame(s->offset_marco);
        }
    }
}

static void gen_stmt(ASTNode *n) {
    if (!n) return;
    switch (n->kind) {
        case AST_ANNOTATION:
            gen_stmt(n->c1);
            break;
        case AST_VAR_DECL:
            gen_var_decl(n);
            break;
        case AST_COMPOUND:
            for (ASTNode *s = n->c0; s; s = s->next) gen_stmt(s);
            break;
        case AST_EXPR_STMT:
            gen_expr(n->c0);
            break;

        case AST_IF: {
            char lend[32], lnext[32];
            nueva_lbl(lend, sizeof(lend), "fi");
            nueva_lbl(lnext, sizeof(lnext), "elif");
            int cs = gen_expr(n->c0);
            emit_load_frame(cs);
            emit("PUSH 0");
            emit("SUB");
            emit("JZ %s", lnext);
            for (ASTNode *s = n->c1; s; s = s->next) gen_stmt(s);
            emit("JMP %s", lend);
            emit_lbl(lnext);
            for (ASTNode *el = n->c2; el; el = el->next) {
                char lnx2[32];
                nueva_lbl(lnx2, sizeof(lnx2), "elif");
                int ec = gen_expr(el->c0);
                emit_load_frame(ec);
                emit("PUSH 0");
                emit("SUB");
                emit("JZ %s", lnx2);
                for (ASTNode *s = el->c1; s; s = s->next) gen_stmt(s);
                emit("JMP %s", lend);
                emit_lbl(lnx2);
            }
            for (ASTNode *s = n->c3; s; s = s->next) gen_stmt(s);
            emit_lbl(lend);
            break;
        }

        case AST_WHILE: {
            char lstart[32], lend[32];
            nueva_lbl(lstart, sizeof(lstart), "while");
            nueva_lbl(lend, sizeof(lend), "done");
            if (loop_sp < MAX_LOOP_NEST) {
                strcpy(loop_cont_lbl[loop_sp], lstart);
                strcpy(loop_break_lbl[loop_sp], lend);
                loop_sp++;
            }
            emit_lbl(lstart);
            int cs = gen_expr(n->c0);
            emit_load_frame(cs);
            emit("PUSH 0");
            emit("SUB");
            emit("JZ %s", lend);
            for (ASTNode *s = n->c1; s; s = s->next) gen_stmt(s);
            emit("JMP %s", lstart);
            emit_lbl(lend);
            if (loop_sp > 0) loop_sp--;
            break;
        }

        case AST_FOR_IN: {
            char lstart[32], lstep[32], lend[32];
            nueva_lbl(lstart, sizeof(lstart), "for");
            nueva_lbl(lstep, sizeof(lstep), "fstep");
            nueva_lbl(lend, sizeof(lend), "fdone");
            int base_slot = gen_expr(n->c0);
            int idx_slot = alloc_temp();
            int len_slot = alloc_temp();
            /* longitud en MEM[base + 8] */
            emit_load_frame(base_slot);
            emit("PUSH 8");
            emit("ADD");
            emit("PUSH 65535");
            emit("SUB");
            emit("LOAD_OFF");
            emit_store_tos_frame(len_slot);
            emit("PUSH 0");
            emit_store_tos_frame(idx_slot);

            if (loop_sp < MAX_LOOP_NEST) {
                strcpy(loop_cont_lbl[loop_sp], lstep);
                strcpy(loop_break_lbl[loop_sp], lend);
                loop_sp++;
            }
            char lok[40];
            snprintf(lok, sizeof(lok), "%s_ok", lstart);
            emit_lbl(lstart);
            emit_load_frame(len_slot);
            emit("STORE dx_R1");
            emit_load_frame(idx_slot);
            emit("LOAD dx_R1");
            emit("SUB");
            emit("JLT %s", lok);
            emit("JMP %s", lend);
            emit_lbl(lok);

            /* Cargar elemento base + 16 + idx*8 en variable de iteracion */
            emit_load_frame(idx_slot);
            emit("PUSH 8");
            emit("MUL");
            emit("PUSH 16");
            emit("ADD");
            emit("STORE dx_R1");
            emit_load_frame(base_slot);
            emit("LOAD dx_R1");
            emit("ADD");
            emit("PUSH 65535");
            emit("SUB");
            emit("LOAD_OFF");
            emit("STORE dx_R2");
            if (n->sym) {
                if (n->sym->es_global) {
                    emit("LOAD dx_R2");
                    emit("STORE %s", n->sym->etiqueta);
                } else {
                    emit_store_r2_frame(n->sym->offset_marco);
                }
            }

            for (ASTNode *s = n->c1; s; s = s->next) gen_stmt(s);

            emit_lbl(lstep);
            emit_load_frame(idx_slot);
            emit("PUSH 1");
            emit("ADD");
            emit_store_tos_frame(idx_slot);
            emit("JMP %s", lstart);
            emit_lbl(lend);
            if (loop_sp > 0) loop_sp--;
            break;
        }

        case AST_FOR_C: {
            char lcond[32], lstep[32], lend[32];
            nueva_lbl(lcond, sizeof(lcond), "fc_c");
            nueva_lbl(lstep, sizeof(lstep), "fc_s");
            nueva_lbl(lend, sizeof(lend), "fc_e");
            if (n->c0) gen_stmt(n->c0);
            if (loop_sp < MAX_LOOP_NEST) {
                strcpy(loop_cont_lbl[loop_sp], lstep);
                strcpy(loop_break_lbl[loop_sp], lend);
                loop_sp++;
            }
            emit_lbl(lcond);
            if (n->c1) {
                int cs = gen_expr(n->c1);
                emit_load_frame(cs);
                emit("PUSH 0");
                emit("SUB");
                emit("JZ %s", lend);
            }
            for (ASTNode *s = n->c3; s; s = s->next) gen_stmt(s);
            emit_lbl(lstep);
            if (n->c2) gen_expr(n->c2);
            emit("JMP %s", lcond);
            emit_lbl(lend);
            if (loop_sp > 0) loop_sp--;
            break;
        }

        case AST_BREAK:
            if (loop_sp > 0) emit("JMP %s", loop_break_lbl[loop_sp - 1]);
            break;

        case AST_CONTINUE:
            if (loop_sp > 0) emit("JMP %s", loop_cont_lbl[loop_sp - 1]);
            break;

        case AST_RETURN:
            if (n->c0) {
                bool ret_flt = (cur_ret_type.base == TIPO_FLOAT && cur_ret_type.nivel_puntero == 0);
                int vs = gen_expr_as(n->c0, ret_flt);
                emit_load_frame(vs);
                emit("STORE dx_RV");
            }
            emit("JMP %s", cur_fin_label);
            break;

        case AST_HALT:
            emit("HALT");
            break;

        case AST_PRINT:
            for (ASTNode *a = n->c0; a; a = a->next) {
                int vs = gen_expr(a);
                if (a->tipo_eval.base == TIPO_STRING) {
                    emit_load_frame(vs);
                    emit("STORE dx_R1");
                    emit("CALL dx_rt_print_str");
                } else if (a->tipo_eval.base == TIPO_FLOAT) {
                    emit_load_frame(vs);
                    emit("STORE dx_FA");
                    emit("CALL dx_rt_fprint");
                } else if (a->tipo_eval.base == TIPO_CHAR) {
                    emit_load_frame(vs);
                    emit("OUT");
                } else if (a->tipo_eval.base == TIPO_BOOL) {
                    char lf[32], le[32];
                    nueva_lbl(lf, sizeof(lf), "pf");
                    nueva_lbl(le, sizeof(le), "pe");
                    const char *st = intern_string("true");
                    const char *sf = intern_string("false");
                    emit_load_frame(vs);
                    emit("PUSH 0");
                    emit("SUB");
                    emit("JZ %s", lf);
                    emit("PUSH %s", st);
                    emit("STORE dx_R1");
                    emit("CALL dx_rt_print_str");
                    emit("JMP %s", le);
                    emit_lbl(lf);
                    emit("PUSH %s", sf);
                    emit("STORE dx_R1");
                    emit("CALL dx_rt_print_str");
                    emit_lbl(le);
                } else {
                    emit_load_frame(vs);
                    emit("STORE dx_R1");
                    emit("CALL dx_rt_print_int");
                }
            }
            if (n->flag) {
                emit("PUSH 10");
                emit("OUT");
            }
            break;

        case AST_ASM_BLOCK:
            for (ASTNode *ins = n->c0; ins; ins = ins->next) {
                const char *mn = ins->sval ? ins->sval : "NOP";
                if (strncmp(mn, "@asm_", 5) == 0) mn += 5;
                if (!ins->c0) {
                    emit("%s", mn);
                } else {
                    fprintf(OUT, "    %s ", mn);
                    for (ASTNode *op = ins->c0; op; op = op->next) {
                        if (op != ins->c0) fprintf(OUT, ", ");
                        if (op->kind == AST_LIT_INT || op->kind == AST_LIT_CHAR || op->kind == AST_LIT_BOOL) {
                            fprintf(OUT, "%lld", op->ival);
                        } else if (op->kind == AST_LIT_FLOAT) {
                            fprintf(OUT, "%s", intern_float(op->fval));
                        } else if (op->kind == AST_IDENT && op->sym) {
                            fprintf(OUT, "%s", op->sym->etiqueta);
                        } else if (op->kind == AST_IDENT && op->sval) {
                            fprintf(OUT, "%s", op->sval);
                        } else {
                            fprintf(OUT, "0");
                        }
                    }
                    fprintf(OUT, "\n");
                }
            }
            break;

        case AST_EMPTY:
        default:
            break;
    }
}

static void emit_runtime_helpers(EstadoSemantico *est) {
    /* Rutinas nativas en ensamblador DUOX */
    if (est->usa_print_str) {
        fprintf(OUT,
            "dx_rt_print_str:\n"
            "    LOAD dx_R1\n"
            "    PUSH 65535\n"
            "    SUB\n"
            "    LOAD_OFF\n"
            "    STORE dx_R2\n"
            "    PUSH 0\n"
            "    STORE dx_R3\n"
            "dx_ps_loop:\n"
            "    LOAD dx_R3\n"
            "    LOAD dx_R2\n"
            "    SUB\n"
            "    JLT dx_ps_body\n"
            "    RET\n"
            "dx_ps_body:\n"
            "    LOAD dx_R3\n"
            "    PUSH 8\n"
            "    MUL\n"
            "    PUSH 8\n"
            "    ADD\n"
            "    LOAD dx_R1\n"
            "    ADD\n"
            "    PUSH 65535\n"
            "    SUB\n"
            "    LOAD_OFF\n"
            "    OUT\n"
            "    LOAD dx_R3\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R3\n"
            "    JMP dx_ps_loop\n"
        );
    }

    if (est->usa_print_int) {
        fprintf(OUT,
            "dx_rt_print_int:\n"
            "    LOAD dx_R1\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JNZ dx_pi_nz\n"
            "    PUSH 48\n"
            "    OUT\n"
            "    RET\n"
            "dx_pi_nz:\n"
            "    JLT dx_pi_neg\n"
            "    JMP dx_pi_pos\n"
            "dx_pi_neg:\n"
            "    PUSH 45\n"
            "    OUT\n"
            "    LOAD dx_R1\n"
            "    NOT\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R1\n"
            "dx_pi_pos:\n"
            "    PUSH 0\n"
            "    STORE dx_R2\n"
            "dx_pi_div:\n"
            "    LOAD dx_R1\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JZ dx_pi_out\n"
            "    PUSH 10\n"
            "    LOAD dx_R1\n"
            "    MOD\n"
            "    PUSH 48\n"
            "    ADD\n"
            "    STORE dx_R3\n"
            "    LOAD dx_R2\n"
            "    PUSH 8\n"
            "    MUL\n"
            "    PUSH dx_dig_buf\n"
            "    ADD\n"
            "    PUSH 65535\n"
            "    SUB\n"
            "    LOAD dx_R3\n"
            "    SWAP\n"
            "    STORE_OFF\n"
            "    LOAD dx_R2\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R2\n"
            "    PUSH 10\n"
            "    LOAD dx_R1\n"
            "    DIV\n"
            "    STORE dx_R1\n"
            "    JMP dx_pi_div\n"
            "dx_pi_out:\n"
            "    LOAD dx_R2\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JZ dx_pi_fin\n"
            "    LOAD dx_R2\n"
            "    PUSH 1\n"
            "    SUB\n"
            "    STORE dx_R2\n"
            "    LOAD dx_R2\n"
            "    PUSH 8\n"
            "    MUL\n"
            "    PUSH dx_dig_buf\n"
            "    ADD\n"
            "    PUSH 65535\n"
            "    SUB\n"
            "    LOAD_OFF\n"
            "    OUT\n"
            "    JMP dx_pi_out\n"
            "dx_pi_fin:\n"
            "    RET\n"
        );
    }

    if (est->usa_divs) {
        fprintf(OUT,
            "dx_rt_divs:\n"
            "    LOAD dx_R1\n"
            "    PUSH 63\n"
            "    SHR\n"
            "    STORE dx_R3\n"
            "    JZ dx_ds_p1\n"
            "    LOAD dx_R1\n"
            "    NOT\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R1\n"
            "dx_ds_p1:\n"
            "    LOAD dx_R2\n"
            "    PUSH 63\n"
            "    SHR\n"
            "    STORE dx_R4\n"
            "    JZ dx_ds_p2\n"
            "    LOAD dx_R2\n"
            "    NOT\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R2\n"
            "dx_ds_p2:\n"
            "    LOAD dx_R3\n"
            "    LOAD dx_R4\n"
            "    XOR\n"
            "    STORE dx_R3\n"
            "    LOAD dx_R2\n"
            "    LOAD dx_R1\n"
            "    DIV\n"
            "    STORE dx_RV\n"
            "    LOAD dx_R3\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JZ dx_ds_ok\n"
            "    PUSH 0\n"
            "    LOAD dx_RV\n"
            "    SUB\n"
            "    STORE dx_RV\n"
            "dx_ds_ok:\n"
            "    RET\n"
            "dx_rt_mods:\n"
            "    LOAD dx_R1\n"
            "    PUSH 63\n"
            "    SHR\n"
            "    STORE dx_R3\n"
            "    JZ dx_ms_p1\n"
            "    LOAD dx_R1\n"
            "    NOT\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R1\n"
            "dx_ms_p1:\n"
            "    LOAD dx_R2\n"
            "    PUSH 63\n"
            "    SHR\n"
            "    JZ dx_ms_p2\n"
            "    LOAD dx_R2\n"
            "    NOT\n"
            "    PUSH 1\n"
            "    ADD\n"
            "    STORE dx_R2\n"
            "dx_ms_p2:\n"
            "    LOAD dx_R2\n"
            "    LOAD dx_R1\n"
            "    MOD\n"
            "    STORE dx_RV\n"
            "    LOAD dx_R3\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JZ dx_ms_ok\n"
            "    PUSH 0\n"
            "    LOAD dx_RV\n"
            "    SUB\n"
            "    STORE dx_RV\n"
            "dx_ms_ok:\n"
            "    RET\n"
        );
    }

    if (est->usa_ipow) {
        fprintf(OUT,
            "dx_rt_ipow:\n"
            "    PUSH 1\n"
            "    STORE dx_RV\n"
            "dx_ip_loop:\n"
            "    LOAD dx_R2\n"
            "    PUSH 0\n"
            "    SUB\n"
            "    JZ dx_ip_fin\n"
            "    LOAD dx_RV\n"
            "    LOAD dx_R1\n"
            "    MUL\n"
            "    STORE dx_RV\n"
            "    LOAD dx_R2\n"
            "    PUSH 1\n"
            "    SUB\n"
            "    STORE dx_R2\n"
            "    JMP dx_ip_loop\n"
            "dx_ip_fin:\n"
            "    RET\n"
        );
    }

}

void generar_codigo_duox(ASTNode *programa, EstadoSemantico *estado, FILE *out) {
    OUT = out;
    G_EST = estado;
    lbl_seq = 0;
    num_strings = 0;
    num_floats = 0;
    loop_sp = 0;

    fprintf(OUT,
        "; ======================================================================\n"
        "; Codigo ensamblador DUOX (64 bits) generado por duoxc_compiler (YACC)\n"
        "; ======================================================================\n"
    );

    fprintf(OUT, "dx_inicio:\n");
    emit("PUSH __FIN_IMAGEN");
    emit("STORE dx_SPS");
    emit("STORE dx_FP");
    if (estado->usa_float || estado->usa_math) {
        emit("CALL dx_init_fpu");
    }
    if (estado->usa_heap) {
        estado->usa_print_str = 1;   /* lo usa el diagnóstico pila/montículo */
    }
    cur_temp_cursor = 8;
    cur_frame_max = 8;
    cur_ret_type = crear_tipo_primitivo(TIPO_VOID);
    for (ASTNode *it = programa->c0; it; it = it->next) {
        ASTNode *cur = it;
        while (cur && cur->kind == AST_ANNOTATION) cur = cur->c1;
        if (cur && cur->kind == AST_VAR_DECL) {
            for (ASTNode *d = cur->c1; d; d = d->next) {
                Symbol *s = d->sym;
                if (!s) continue;
                if (s->tipo.base == TIPO_ARRAY) {
                    int cap = s->tipo.dimensiones[0] > 0 ? s->tipo.dimensiones[0] : 1;
                    emit("PUSH %d", cap);
                    emit("STORE %s", s->etiqueta);
                    emit("STORE dx_R2");
                    emit_store_r2_global_off(s->etiqueta, 8);
                    if (d->c1 && d->c1->kind == AST_INIT_LIST) {
                        int idx = 0;
                        emit_init_list_elems(d->c1, s->tipo.elem_base == TIPO_FLOAT,
                                             s->etiqueta, 16, cap, &idx);
                    }
                } else if (s->tipo.base == TIPO_MATRIX) {
                    int filas = s->tipo.dimensiones[0] > 0 ? s->tipo.dimensiones[0] : 1;
                    int cols  = s->tipo.dimensiones[1] > 0 ? s->tipo.dimensiones[1] : 1;
                    emit("PUSH %d", filas);
                    emit("STORE %s", s->etiqueta);
                    emit("PUSH %d", cols);
                    emit("STORE dx_R2");
                    emit_store_r2_global_off(s->etiqueta, 8);
                    if (d->c1 && d->c1->kind == AST_INIT_LIST) {
                        int idx = 0;
                        emit_init_list_elems(d->c1, s->tipo.elem_base == TIPO_FLOAT,
                                             s->etiqueta, 16, filas * cols, &idx);
                    }
                } else if (d->c1 && d->c1->kind != AST_INIT_LIST) {
                    int vs = gen_expr_as(d->c1, s->tipo.base == TIPO_FLOAT && s->tipo.nivel_puntero == 0);
                    emit_load_frame(vs);
                    emit("STORE %s", s->etiqueta);
                }
            }
        }
    }
    if (cur_frame_max > 8) {
        emit("LOAD dx_FP");
        emit("PUSH %d", cur_frame_max);
        emit("ADD");
        emit("STORE dx_SPS");
    }
    if (estado->tiene_main) {
        emit("CALL dx_f_main");
    }
    emit("HALT");

    /* Emitir rutinas definidas por el usuario */
    for (ASTNode *it = programa->c0; it; it = it->next) {
        ASTNode *cur = it;
        while (cur && cur->kind == AST_ANNOTATION) cur = cur->c1;
        if (!cur || cur->kind != AST_FUNC_DECL || !cur->sym) continue;

        Symbol *fn = cur->sym;
        cur_temp_cursor = fn->tamano_marco > 8 ? fn->tamano_marco : 8;
        cur_frame_max = cur_temp_cursor;
        cur_ret_type = fn->tipo;
        snprintf(cur_fin_label, sizeof(cur_fin_label), "dx_fin_%s", fn->nombre);

        fprintf(OUT, "\n");
        emit_lbl(fn->etiqueta);
        /* Prologo: guardar caller dx_FP, actualizar dx_FP y dx_SPS */
        emit("LOAD dx_SPS");
        emit("PUSH 65535");
        emit("SUB");
        emit("LOAD dx_FP");
        emit("SWAP");
        emit("STORE_OFF");
        emit("LOAD dx_SPS");
        emit("STORE dx_FP");
        emit("PUSH dx_fs_%s", fn->nombre);
        emit("ADD");
        emit("STORE dx_SPS");

        if (G_EST->usa_heap) {
            /* La pila de marcos crece hacia arriba y el montículo hacia abajo:
               este control evita que un marco nuevo invada los bloques del heap. */
            char ok[32];
            nueva_lbl(ok, sizeof(ok), "heap_ok");
            emit("LOAD dx_SPS");
            emit("PUSH 256");
            emit("ADD");
            emit("LOAD dx_MM_BASE");
            emit("SUB");
            emit("JLT %s", ok);
            emit("PUSH %s", intern_string("\n[Error] desbordamiento de pila: "
                                          "la pila invade el monticulo\n"));
            emit("STORE dx_R1");
            emit("CALL dx_rt_print_str");
            emit("HALT");
            emit_lbl(ok);
        }

        if (cur->c2 && cur->c2->kind == AST_COMPOUND) {
            for (ASTNode *s = cur->c2->c0; s; s = s->next) {
                gen_stmt(s);
            }
        }

        emit_lbl(cur_fin_label);
        emit("LOAD dx_FP");
        emit("STORE dx_SPS");
        emit("LOAD dx_FP");
        emit("PUSH 65535");
        emit("SUB");
        emit("LOAD_OFF");
        emit("STORE dx_FP");
        emit(fn->es_interrupt ? "IRET" : "RET");
        fprintf(OUT, ".EQU dx_fs_%s, %d\n", fn->nombre, cur_frame_max);
    }

    fprintf(OUT, "\n; --- Rutinas de soporte ---\n");
    emit_runtime_helpers(estado);

    fprintf(OUT, "\n; --- Area de datos ---\n");
    fprintf(OUT, ".VAR dx_FP, dx_SPS, dx_RV, dx_R1, dx_R2, dx_R3, dx_R4\n");
    if (estado->usa_float || estado->usa_math) {
        fprintf(OUT, ".VAR dx_FA, dx_FB, dx_FR\n");
    }
    for (ASTNode *it = programa->c0; it; it = it->next) {
        ASTNode *cur = it;
        while (cur && cur->kind == AST_ANNOTATION) cur = cur->c1;
        if (cur && cur->kind == AST_VAR_DECL) {
            for (ASTNode *d = cur->c1; d; d = d->next) {
                if (d->sym && d->sym->es_global) {
                    size_t words = calcular_tamano_tipo(d->sym->tipo) / 8;
                    if (words <= 1) {
                        fprintf(OUT, ".VAR %s\n", d->sym->etiqueta);
                    } else {
                        fprintf(OUT, "%s: .WORD 0", d->sym->etiqueta);
                        for (size_t w = 1; w < words; w++) fprintf(OUT, ", 0");
                        fprintf(OUT, "\n");
                    }
                }
            }
        }
    }
    if (estado->usa_print_int) {
        fprintf(OUT, "dx_dig_buf: .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0\n");
    }
    for (int i = 0; i < num_floats; i++) {
        fprintf(OUT, "%s: .DOUBLE %.17g\n", flt_table[i].label, flt_table[i].valor);
    }
    for (int i = 0; i < num_strings; i++) {
        const char *s = str_table[i].texto;
        size_t len = strlen(s);
        fprintf(OUT, "%s: .WORD %zu", str_table[i].label, len);
        for (size_t k = 0; k < len; k++) {
            fprintf(OUT, ", %u", (unsigned char)s[k]);
        }
        fprintf(OUT, "\n");
    }

    /* Envolver bibliotecas al final (despues del codigo nativo) si hay punto flotante */
    if (estado->usa_float || estado->usa_math) {
        fprintf(OUT,
            "\n; --- Bibliotecas FPU IEEE 754 y Matematica ---\n"
            "#include <macros>\n"
            "#include <fpu>\n"
            "#include <mate>\n\n"
            "dx_init_fpu:\n"
            "    MATE_INSTALL\n"
            "    SET FPREC, 6\n"
            "    RET\n"
            "dx_rt_fadd:\n"
            "    FADDV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fsub:\n"
            "    FSUBV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fmul:\n"
            "    FMULV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fdiv:\n"
            "    FDIVV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fcmp:\n"
            "    FCMPV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fi2f:\n"
            "    I2FV dx_FR, dx_FA\n"
            "    RET\n"
            "dx_rt_ff2i:\n"
            "    F2IV dx_FR, dx_FA\n"
            "    RET\n"
            "dx_rt_fneg:\n"
            "    FNEGV dx_FR, dx_FA\n"
            "    RET\n"
            "dx_rt_fsqrt:\n"
            "    FSQRTV dx_FR, dx_FA\n"
            "    RET\n"
            "dx_rt_fpow:\n"
            "    FPOTV dx_FR, dx_FA, dx_FB\n"
            "    RET\n"
            "dx_rt_fprint:\n"
            "    FPRINTV dx_FA\n"
            "    RET\n"
        );
    }

    if (estado->usa_heap) {
        fprintf(OUT,
            "\n; --- Gestor manual del monticulo (malloc/free) ---\n"
            "#include <memoria>\n"
        );
    }

    fprintf(OUT, "dx_fin_programa:\n");

    for (int i = 0; i < num_strings; i++) free(str_table[i].texto);
}
