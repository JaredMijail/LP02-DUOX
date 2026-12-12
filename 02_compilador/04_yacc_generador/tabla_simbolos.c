/*
 * tabla_simbolos.c - Implementacion del Modulo de Tabla de Simbolos y Ambitos
 * Sistema de Procesamiento del Lenguaje (SPL) - Lenguaje DUOXC (DX)
 * Arquitectura Destino: Maquina de Pila DUOX / DUOS de 64 bits
 */

#include "tabla_simbolos.h"

/* --- Registro persistente de tipos struct para el lexer (TOKEN_ID_TIPO) --- */
#define MAX_TIPOS_STRUCT 256
static char tipos_struct_nombres[MAX_TIPOS_STRUCT][64];
static int num_tipos_struct = 0;

static Scope *ambito_actual = NULL;
static int contador_nivel_ambito = 0;

void inicializar_tabla_simbolos(void) {
    destruir_tabla_simbolos();
    contador_nivel_ambito = 0;
    num_tipos_struct = 0;
    entrar_ambito(); /* Nivel 0: ambito global */
}

static void liberar_lista_simbolos(Symbol *head) {
    while (head != NULL) {
        Symbol *temp = head;
        head = head->siguiente;

        ParametroNodo *p = temp->parametros;
        while (p != NULL) {
            ParametroNodo *pt = p;
            p = p->siguiente;
            free(pt);
        }
        CampoStruct *c = temp->campos;
        while (c != NULL) {
            CampoStruct *ct = c;
            c = c->siguiente;
            free(ct);
        }
        free(temp);
    }
}

void destruir_tabla_simbolos(void) {
    while (ambito_actual != NULL) {
        salir_ambito();
    }
}

void entrar_ambito(void) {
    Scope *nuevo = (Scope *)malloc(sizeof(Scope));
    if (!nuevo) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para crear ambito.\n");
        exit(EXIT_FAILURE);
    }
    nuevo->nivel = contador_nivel_ambito++;
    nuevo->simbolos = NULL;
    if (ambito_actual && ambito_actual->nivel >= 1) {
        /* Bloques internos heredan el desplazamiento del marco de la rutina */
        nuevo->offset_marco_actual = ambito_actual->offset_marco_actual;
        nuevo->tamano_marco_max = ambito_actual->tamano_marco_max;
    } else {
        /* Global o inicio de marco: offset +0 guarda FP del llamador */
        nuevo->offset_marco_actual = 8;
        nuevo->tamano_marco_max = 8;
    }
    nuevo->padre = ambito_actual;
    ambito_actual = nuevo;
}

void entrar_ambito_rutina(void) {
    Scope *nuevo = (Scope *)malloc(sizeof(Scope));
    if (!nuevo) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para crear ambito de rutina.\n");
        exit(EXIT_FAILURE);
    }
    nuevo->nivel = contador_nivel_ambito++;
    nuevo->simbolos = NULL;
    nuevo->offset_marco_actual = 8; /* +0..+7 reservado para enlace dinamico (caller dx_FP) */
    nuevo->tamano_marco_max = 8;
    nuevo->padre = ambito_actual;
    ambito_actual = nuevo;
}

void salir_ambito(void) {
    if (ambito_actual == NULL) return;
    Scope *saliente = ambito_actual;
    ambito_actual = saliente->padre;
    contador_nivel_ambito--;
    if (ambito_actual && ambito_actual->nivel >= 1) {
        if (saliente->tamano_marco_max > ambito_actual->tamano_marco_max) {
            ambito_actual->tamano_marco_max = saliente->tamano_marco_max;
        }
        if (saliente->offset_marco_actual > ambito_actual->offset_marco_actual) {
            ambito_actual->offset_marco_actual = saliente->offset_marco_actual;
        }
    }
    liberar_lista_simbolos(saliente->simbolos);
    free(saliente);
}

int obtener_nivel_ambito_actual(void) {
    return ambito_actual ? ambito_actual->nivel : 0;
}

Scope *obtener_ambito_actual(void) {
    return ambito_actual;
}

/* --- Construccion de Tipos --- */

Tipo crear_tipo_primitivo(TipoBase base) {
    Tipo t;
    memset(&t, 0, sizeof(t));
    t.base = base;
    t.elem_base = TIPO_DESCONOCIDO;
    t.tamano_bytes = (base == TIPO_VOID) ? 0 : 8;
    return t;
}

Tipo crear_tipo_puntero(Tipo tipo_base, int incremento_ptr) {
    Tipo t = tipo_base;
    t.nivel_puntero += incremento_ptr;
    t.tamano_bytes = 8; /* Todo puntero ocupa 1 palabra de 64 bits */
    return t;
}

Tipo crear_tipo_struct(const char *nombre_struct) {
    Tipo t;
    memset(&t, 0, sizeof(t));
    t.base = TIPO_STRUCT;
    t.elem_base = TIPO_DESCONOCIDO;
    strncpy(t.nombre_struct, nombre_struct ? nombre_struct : "", 63);
    t.nombre_struct[63] = '\0';
    Symbol *st = buscar_struct(t.nombre_struct);
    t.tamano_bytes = (st && st->tamano_struct > 0) ? st->tamano_struct : 8;
    return t;
}

Tipo crear_tipo_array(Tipo elem, int cap) {
    Tipo t;
    memset(&t, 0, sizeof(t));
    t.base = TIPO_ARRAY;
    t.elem_base = elem.base;
    strncpy(t.elem_struct, elem.nombre_struct, 63);
    t.num_dimensiones = 1;
    t.dimensiones[0] = cap;
    size_t elem_sz = calcular_tamano_tipo(elem);
    if (elem_sz == 0) elem_sz = 8;
    /* Encabezado [capacidad | longitud] (16 bytes) + cap * elem_sz */
    t.tamano_bytes = 16 + (size_t)(cap > 0 ? cap : 1) * elem_sz;
    return t;
}

Tipo crear_tipo_matrix(Tipo elem, int filas, int cols) {
    Tipo t;
    memset(&t, 0, sizeof(t));
    t.base = TIPO_MATRIX;
    t.elem_base = elem.base;
    strncpy(t.elem_struct, elem.nombre_struct, 63);
    t.num_dimensiones = 2;
    t.dimensiones[0] = filas;
    t.dimensiones[1] = cols;
    size_t elem_sz = calcular_tamano_tipo(elem);
    if (elem_sz == 0) elem_sz = 8;
    /* Encabezado [filas | columnas] (16 bytes) + filas * cols * elem_sz */
    t.tamano_bytes = 16 + (size_t)(filas > 0 ? filas : 1) * (size_t)(cols > 0 ? cols : 1) * elem_sz;
    return t;
}

Tipo crear_tipo_error(void) {
    return crear_tipo_primitivo(TIPO_ERROR);
}

size_t calcular_tamano_tipo(Tipo t) {
    if (t.nivel_puntero > 0) return 8;
    if (t.base == TIPO_VOID) return 0;
    if (t.base == TIPO_STRUCT) {
        Symbol *st = buscar_struct(t.nombre_struct);
        if (st && st->tamano_struct > 0) return st->tamano_struct;
        return t.tamano_bytes > 0 ? t.tamano_bytes : 8;
    }
    if (t.base == TIPO_ARRAY || t.base == TIPO_MATRIX) {
        return t.tamano_bytes > 0 ? t.tamano_bytes : 24;
    }
    return 8;
}

bool tipos_iguales(Tipo a, Tipo b) {
    if (a.base == TIPO_ERROR || b.base == TIPO_ERROR) return true;
    if (a.nivel_puntero != b.nivel_puntero) return false;
    if (a.base != b.base) return false;
    if (a.base == TIPO_STRUCT) {
        return strcmp(a.nombre_struct, b.nombre_struct) == 0;
    }
    if (a.base == TIPO_ARRAY || a.base == TIPO_MATRIX) {
        return a.elem_base == b.elem_base;
    }
    return true;
}

bool es_tipo_numerico(Tipo t) {
    if (t.base == TIPO_ERROR) return true;
    if (t.nivel_puntero > 0) return false;
    return (t.base == TIPO_INT || t.base == TIPO_FLOAT || t.base == TIPO_CHAR);
}

bool es_tipo_entero(Tipo t) {
    if (t.base == TIPO_ERROR) return true;
    if (t.nivel_puntero > 0) return false;
    return (t.base == TIPO_INT || t.base == TIPO_CHAR || t.base == TIPO_BOOL);
}

bool es_tipo_asignable(Tipo destino, Tipo origen) {
    if (destino.base == TIPO_ERROR || origen.base == TIPO_ERROR) return true;
    if (tipos_iguales(destino, origen)) return true;
    if (destino.nivel_puntero > 0 && origen.nivel_puntero > 0) {
        return (destino.base == TIPO_VOID || origen.base == TIPO_VOID);
    }
    if (destino.nivel_puntero > 0 && origen.base == TIPO_VOID && origen.nivel_puntero == 1) {
        return true;
    }
    if (destino.nivel_puntero == 0 && origen.nivel_puntero == 0) {
        if ((destino.base == TIPO_INT || destino.base == TIPO_CHAR || destino.base == TIPO_BOOL) &&
            (origen.base == TIPO_INT || origen.base == TIPO_CHAR || origen.base == TIPO_BOOL)) {
            return true;
        }
        if (destino.base == TIPO_FLOAT && es_tipo_entero(origen)) return true;
        if (destino.base == TIPO_INT && origen.base == TIPO_FLOAT) return true;
    }
    return false;
}

const char *tipo_a_str(Tipo t, char *buf, size_t cap) {
    const char *base_s = "unknown";
    switch (t.base) {
        case TIPO_INT:    base_s = "int"; break;
        case TIPO_FLOAT:  base_s = "float"; break;
        case TIPO_CHAR:   base_s = "char"; break;
        case TIPO_BOOL:   base_s = "bool"; break;
        case TIPO_STRING: base_s = "string"; break;
        case TIPO_VOID:   base_s = "void"; break;
        case TIPO_STRUCT: base_s = t.nombre_struct[0] ? t.nombre_struct : "struct"; break;
        case TIPO_ARRAY:  base_s = "array"; break;
        case TIPO_MATRIX: base_s = "matrix"; break;
        case TIPO_ERROR:  base_s = "<error>"; break;
        default:          base_s = "unknown"; break;
    }
    snprintf(buf, cap, "%s", base_s);
    for (int i = 0; i < t.nivel_puntero && strlen(buf) + 2 < cap; i++) {
        strcat(buf, "*");
    }
    return buf;
}

/* --- Slots en Marco de Activacion --- */

int asignar_slot_marco(size_t tamano_bytes) {
    if (!ambito_actual || ambito_actual->nivel == 0) return 0;
    size_t alineado = ((tamano_bytes + 7) / 8) * 8;
    if (alineado == 0) alineado = 8;
    int off = ambito_actual->offset_marco_actual;
    ambito_actual->offset_marco_actual += (int)alineado;
    if (ambito_actual->offset_marco_actual > ambito_actual->tamano_marco_max) {
        ambito_actual->tamano_marco_max = ambito_actual->offset_marco_actual;
    }
    return off;
}

int obtener_tamano_marco_actual(void) {
    return ambito_actual ? ambito_actual->tamano_marco_max : 8;
}

/* --- Insercion de Simbolos --- */

static Symbol *crear_simbolo_base(const char *nombre, CategoriaSimbolo cat, Tipo tipo) {
    Symbol *sym = (Symbol *)calloc(1, sizeof(Symbol));
    if (!sym) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para simbolo '%s'.\n", nombre);
        exit(EXIT_FAILURE);
    }
    strncpy(sym->nombre, nombre, 63);
    sym->nombre[63] = '\0';
    sym->categoria = cat;
    sym->tipo = tipo;
    sym->nivel_ambito = ambito_actual ? ambito_actual->nivel : 0;
    sym->es_global = (sym->nivel_ambito == 0);

    if (cat == SIMBOLO_FUNC || cat == SIMBOLO_PROC) {
        snprintf(sym->etiqueta, sizeof(sym->etiqueta), "dx_f_%s", sym->nombre);
        sym->es_global = true;
    } else if (sym->es_global) {
        snprintf(sym->etiqueta, sizeof(sym->etiqueta), "dx_g_%s", sym->nombre);
    } else if (cat == SIMBOLO_VAR || cat == SIMBOLO_PARAMETRO) {
        size_t sz = calcular_tamano_tipo(tipo);
        sym->offset_marco = asignar_slot_marco(sz);
    }

    sym->siguiente = ambito_actual->simbolos;
    ambito_actual->simbolos = sym;
    return sym;
}

Symbol *insertar_variable(const char *nombre, Tipo tipo) {
    if (buscar_simbolo_ambito_actual(nombre) != NULL) {
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_VAR, tipo);
}

Symbol *insertar_parametro(const char *nombre, Tipo tipo) {
    if (buscar_simbolo_ambito_actual(nombre) != NULL) {
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_PARAMETRO, tipo);
}

Symbol *insertar_funcion(const char *nombre, Tipo tipo_retorno, bool es_interrupt) {
    if (buscar_simbolo(nombre) != NULL) {
        return NULL;
    }
    Symbol *s = crear_simbolo_base(nombre, SIMBOLO_FUNC, tipo_retorno);
    s->es_interrupt = es_interrupt;
    return s;
}

Symbol *insertar_procedimiento(const char *nombre, bool es_interrupt) {
    if (buscar_simbolo(nombre) != NULL) {
        return NULL;
    }
    Symbol *s = crear_simbolo_base(nombre, SIMBOLO_PROC, crear_tipo_primitivo(TIPO_VOID));
    s->es_interrupt = es_interrupt;
    return s;
}

Symbol *registrar_tipo_struct(const char *nombre_struct, bool con_cuerpo) {
    /* Registrar nombre para que el analizador lexico devuelva TOKEN_ID_TIPO */
    bool ya_en_lex = false;
    for (int i = 0; i < num_tipos_struct; i++) {
        if (strcmp(tipos_struct_nombres[i], nombre_struct) == 0) {
            ya_en_lex = true;
            break;
        }
    }
    if (!ya_en_lex && num_tipos_struct < MAX_TIPOS_STRUCT) {
        strncpy(tipos_struct_nombres[num_tipos_struct], nombre_struct, 63);
        tipos_struct_nombres[num_tipos_struct][63] = '\0';
        num_tipos_struct++;
    }

    Symbol *existente = buscar_struct(nombre_struct);
    if (existente) {
        if (con_cuerpo && existente->struct_definido) {
            return NULL; /* Redefinicion */
        }
        if (con_cuerpo) existente->struct_definido = true;
        return existente;
    }

    /* Guardar struct en ambito global */
    Scope *saved = ambito_actual;
    Scope *global_sc = ambito_actual;
    while (global_sc && global_sc->padre) global_sc = global_sc->padre;
    ambito_actual = global_sc;

    Tipo t = crear_tipo_struct(nombre_struct);
    Symbol *st = crear_simbolo_base(nombre_struct, SIMBOLO_STRUCT_TIPO, t);
    st->struct_definido = con_cuerpo;
    st->tamano_struct = 0;

    ambito_actual = saved;
    return st;
}

void agregar_parametro_a_funcion(Symbol *func, const char *nombre_param, Tipo tipo_param, int offset_marco) {
    if (!func || (func->categoria != SIMBOLO_FUNC && func->categoria != SIMBOLO_PROC)) return;
    ParametroNodo *nuevo = (ParametroNodo *)calloc(1, sizeof(ParametroNodo));
    strncpy(nuevo->nombre, nombre_param, 63);
    nuevo->nombre[63] = '\0';
    nuevo->tipo = tipo_param;
    nuevo->offset_marco = offset_marco;
    if (func->parametros == NULL) {
        func->parametros = nuevo;
    } else {
        ParametroNodo *c = func->parametros;
        while (c->siguiente) c = c->siguiente;
        c->siguiente = nuevo;
    }
    func->num_parametros++;
}

CampoStruct *agregar_campo_a_struct(Symbol *st, const char *nombre_campo, Tipo tipo_campo) {
    if (!st || st->categoria != SIMBOLO_STRUCT_TIPO) return NULL;
    if (buscar_campo_en_struct(st, nombre_campo) != NULL) return NULL;
    CampoStruct *nuevo = (CampoStruct *)calloc(1, sizeof(CampoStruct));
    strncpy(nuevo->nombre, nombre_campo, 63);
    nuevo->nombre[63] = '\0';
    nuevo->tipo = tipo_campo;
    nuevo->offset_bytes = (int)st->tamano_struct;
    size_t sz = calcular_tamano_tipo(tipo_campo);
    if (sz == 0) sz = 8;
    st->tamano_struct += sz;
    st->tipo.tamano_bytes = st->tamano_struct;
    st->num_campos++;
    if (st->campos == NULL) {
        st->campos = nuevo;
    } else {
        CampoStruct *c = st->campos;
        while (c->siguiente) c = c->siguiente;
        c->siguiente = nuevo;
    }
    return nuevo;
}

CampoStruct *buscar_campo_en_struct(Symbol *st, const char *nombre_campo) {
    if (!st) return NULL;
    CampoStruct *c = st->campos;
    while (c) {
        if (strcmp(c->nombre, nombre_campo) == 0) return c;
        c = c->siguiente;
    }
    return NULL;
}

Symbol *buscar_simbolo(const char *nombre) {
    Scope *sc = ambito_actual;
    while (sc != NULL) {
        Symbol *s = sc->simbolos;
        while (s != NULL) {
            if (strcmp(s->nombre, nombre) == 0 && s->categoria != SIMBOLO_STRUCT_TIPO) {
                return s;
            }
            s = s->siguiente;
        }
        sc = sc->padre;
    }
    return NULL;
}

Symbol *buscar_simbolo_ambito_actual(const char *nombre) {
    if (!ambito_actual) return NULL;
    Symbol *s = ambito_actual->simbolos;
    while (s != NULL) {
        if (strcmp(s->nombre, nombre) == 0) return s;
        s = s->siguiente;
    }
    return NULL;
}

Symbol *buscar_struct(const char *nombre) {
    Scope *sc = ambito_actual;
    while (sc != NULL) {
        Symbol *s = sc->simbolos;
        while (s != NULL) {
            if (strcmp(s->nombre, nombre) == 0 && s->categoria == SIMBOLO_STRUCT_TIPO) {
                return s;
            }
            s = s->siguiente;
        }
        sc = sc->padre;
    }
    return NULL;
}

bool es_tipo_registrado(const char *nombre) {
    for (int i = 0; i < num_tipos_struct; i++) {
        if (strcmp(tipos_struct_nombres[i], nombre) == 0) return true;
    }
    return buscar_struct(nombre) != NULL;
}

void imprimir_tabla_simbolos(FILE *out) {
    fprintf(out, "\n============== TABLA DE SIMBOLOS DUOXC ==============\n");
    fprintf(out, "%-20s %-14s %-12s %-8s %-14s\n",
            "Nombre", "Categoria", "Tipo", "Ambito", "Ubicacion");
    fprintf(out, "---------------------------------------------------------------------\n");
    Scope *sc = ambito_actual;
    while (sc) {
        Symbol *s = sc->simbolos;
        while (s) {
            char tbuf[32], loc[32];
            const char *cat = "?";
            switch (s->categoria) {
                case SIMBOLO_VAR: cat = "VARIABLE"; break;
                case SIMBOLO_PARAMETRO: cat = "PARAMETRO"; break;
                case SIMBOLO_FUNC: cat = "FUNCION"; break;
                case SIMBOLO_PROC: cat = "PROCEDIMIENTO"; break;
                case SIMBOLO_STRUCT_TIPO: cat = "STRUCT"; break;
                case SIMBOLO_CAMPO_STRUCT: cat = "CAMPO"; break;
            }
            tipo_a_str(s->tipo, tbuf, sizeof(tbuf));
            if (s->categoria == SIMBOLO_STRUCT_TIPO) {
                snprintf(loc, sizeof(loc), "%zu B", s->tamano_struct);
            } else if (s->es_global) {
                snprintf(loc, sizeof(loc), "%s", s->etiqueta);
            } else {
                snprintf(loc, sizeof(loc), "FP+%d", s->offset_marco);
            }
            fprintf(out, "%-20s %-14s %-12s %-8d %-14s\n",
                    s->nombre, cat, tbuf, s->nivel_ambito, loc);
            s = s->siguiente;
        }
        sc = sc->padre;
    }
    fprintf(out, "=====================================================================\n");
}
