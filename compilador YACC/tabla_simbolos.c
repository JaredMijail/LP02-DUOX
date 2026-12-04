/*
 * tabla_simbolos.c - Implementación del Módulo de Tabla de Símbolos y Ámbitos
 * Sistema de Procesamiento del Lenguaje (SPL) - Lenguaje DUOXC (DX)
 * Arquitectura Destino: Máquina de Pila DUOX / DUOS de 64 bits
 */

#include "tabla_simbolos.h"

/* --- Variables de Estado Global del Módulo --- */
static Scope *ambito_actual = NULL;
static int contador_nivel_ambito = 0;
static unsigned int direccion_global_actual = 0x1000; /* Dirección Base RAM en DUOX */

/* --- Inicialización y Destrucción --- */

void inicializar_tabla_simbolos(void) {
    contador_nivel_ambito = 0;
    direccion_global_actual = 0x1000;
    ambito_actual = NULL;
    
    /* Crear el Ámbito Global (Nivel 0) */
    entrar_ambito();
}

static void liberar_lista_simbolos(Symbol *head) {
    while (head != NULL) {
        Symbol *temp = head;
        head = head->siguiente;
        
        /* Liberar lista de parámetros si aplica */
        ParametroNodo *p = temp->parametros;
        while (p != NULL) {
            ParametroNodo *p_temp = p;
            p = p->siguiente;
            free(p_temp);
        }
        
        free(temp);
    }
}

void destruir_tabla_simbolos(void) {
    while (ambito_actual != NULL) {
        salir_ambito();
    }
}

/* --- Gestión de Ámbitos --- */

void entrar_ambito(void) {
    Scope *nuevo_ambito = (Scope*) malloc(sizeof(Scope));
    if (!nuevo_ambito) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para crear ámbito.\n");
        exit(EXIT_FAILURE);
    }
    
    nuevo_ambito->nivel = contador_nivel_ambito++;
    nuevo_ambito->simbolos = NULL;
    nuevo_ambito->offset_local_actual = 0; /* Reinicia en 0 para cada nuevo frame de función */
    nuevo_ambito->padre = ambito_actual;
    
    ambito_actual = nuevo_ambito;
}

void salir_ambito(void) {
    if (ambito_actual == NULL) return;
    
    Scope *ambito_a_eliminar = ambito_actual;
    ambito_actual = ambito_actual->padre;
    contador_nivel_ambito--;
    
    liberar_lista_simbolos(ambito_a_eliminar->simbolos);
    free(ambito_a_eliminar);
}

int obtener_nivel_ambito_actual(void) {
    return ambito_actual ? ambito_actual->nivel : 0;
}

/* --- Creación de Objetos Tipo --- */

Tipo crear_tipo_primitivo(TipoBase base) {
    Tipo t;
    t.base = base;
    t.nivel_puntero = 0;
    t.nombre_struct[0] = '\0';
    t.num_dimensiones = 0;
    t.tamano_bytes = 8; /* Palabra nativa de 64 bits en DUOX */
    return t;
}

Tipo crear_tipo_puntero(Tipo tipo_base, int nivel_puntero) {
    Tipo t = tipo_base;
    t.nivel_puntero = nivel_puntero;
    t.tamano_bytes = 8; /* Todo puntero ocupa 8 bytes en arquitectura de 64 bits */
    return t;
}

Tipo crear_tipo_struct(const char *nombre_struct) {
    Tipo t;
    t.base = TIPO_STRUCT;
    t.nivel_puntero = 0;
    strncpy(t.nombre_struct, nombre_struct, 63);
    t.nombre_struct[63] = '\0';
    t.num_dimensiones = 0;
    t.tamano_bytes = 8; /* Tamaño por defecto o calculado en análisis semántico */
    return t;
}

/* --- Direccionamiento y Offsets DUOX --- */

int obtener_siguiente_offset_local(size_t tamano_bytes) {
    if (!ambito_actual) return -8;
    /* Redondear a múltiplo de 8 bytes (palabra de 64 bits) */
    size_t tamano_alineado = ((tamano_bytes + 7) / 8) * 8;
    if (tamano_alineado == 0) tamano_alineado = 8;
    
    ambito_actual->offset_local_actual -= (int)tamano_alineado;
    return ambito_actual->offset_local_actual;
}

unsigned int obtener_siguiente_direccion_global(size_t tamano_bytes) {
    size_t tamano_alineado = ((tamano_bytes + 7) / 8) * 8;
    if (tamano_alineado == 0) tamano_alineado = 8;
    
    unsigned int dir_asignada = direccion_global_actual;
    direccion_global_actual += (unsigned int)tamano_alineado;
    return dir_asignada;
}

/* --- Inserción de Símbolos --- */

static Symbol* crear_simbolo_base(const char *nombre, CategoriaSimbolo cat, Tipo tipo) {
    Symbol *sym = (Symbol*) malloc(sizeof(Symbol));
    if (!sym) {
        fprintf(stderr, "[ERROR FATAL] Memoria insuficiente para crear símbolo '%s'.\n", nombre);
        exit(EXIT_FAILURE);
    }
    
    strncpy(sym->nombre, nombre, 63);
    sym->nombre[63] = '\0';
    sym->categoria = cat;
    sym->tipo = tipo;
    sym->nivel_ambito = ambito_actual->nivel;
    sym->es_global = (ambito_actual->nivel == 0);
    sym->parametros = NULL;
    sym->num_parametros = 0;
    sym->siguiente = NULL;
    
    if (sym->es_global) {
        sym->direccion_ram = obtener_siguiente_direccion_global(tipo.tamano_bytes);
        sym->offset_bp = 0;
    } else {
        sym->direccion_ram = 0;
        if (cat == SIMBOLO_PARAMETRO) {
            /* Los parámetros se encuentran sobre BP (+16, +24...) */
            sym->offset_bp = 16 + (ambito_actual->offset_local_actual >= 0 ? 0 : 0); 
        } else {
            sym->offset_bp = obtener_siguiente_offset_local(tipo.tamano_bytes);
        }
    }
    
    /* Insertar al inicio de la lista del ámbito actual */
    sym->siguiente = ambito_actual->simbolos;
    ambito_actual->simbolos = sym;
    
    return sym;
}

Symbol* insertar_variable(const char *nombre, Tipo tipo) {
    if (buscar_simbolo_ambito_actual(nombre) != NULL) {
        fprintf(stderr, "[ERROR SEMÁNTICO] Redeclaración de variable '%s' en el mismo ámbito.\n", nombre);
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_VAR, tipo);
}

Symbol* insertar_parametro(const char *nombre, Tipo tipo) {
    if (buscar_simbolo_ambito_actual(nombre) != NULL) {
        fprintf(stderr, "[ERROR SEMÁNTICO] Redeclaración del parámetro '%s'.\n", nombre);
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_PARAMETRO, tipo);
}

Symbol* insertar_funcion(const char *nombre, Tipo tipo_retorno) {
    if (buscar_simbolo(nombre) != NULL) {
        fprintf(stderr, "[ERROR SEMÁNTICO] Redeclaración de función o identificador '%s'.\n", nombre);
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_FUNC, tipo_retorno);
}

Symbol* insertar_procedimiento(const char *nombre) {
    if (buscar_simbolo(nombre) != NULL) {
        fprintf(stderr, "[ERROR SEMÁNTICO] Redeclaración de procedimiento o identificador '%s'.\n", nombre);
        return NULL;
    }
    return crear_simbolo_base(nombre, SIMBOLO_PROC, crear_tipo_primitivo(TIPO_VOID));
}

Symbol* registrar_tipo_struct(const char *nombre_struct) {
    if (buscar_simbolo(nombre_struct) != NULL) {
        fprintf(stderr, "[ERROR SEMÁNTICO] Nombre de tipo 'struct %s' ya registrado previamente.\n", nombre_struct);
        return NULL;
    }
    Tipo tipo_struct = crear_tipo_struct(nombre_struct);
    return crear_simbolo_base(nombre_struct, SIMBOLO_STRUCT_TIPO, tipo_struct);
}

void agregar_parametro_a_funcion(Symbol *func, const char *nombre_param, Tipo tipo_param) {
    if (!func || (func->categoria != SIMBOLO_FUNC && func->categoria != SIMBOLO_PROC)) return;
    
    ParametroNodo *nuevo_param = (ParametroNodo*) malloc(sizeof(ParametroNodo));
    strncpy(nuevo_param->nombre, nombre_param, 63);
    nuevo_param->nombre[63] = '\0';
    nuevo_param->tipo = tipo_param;
    nuevo_param->siguiente = NULL;
    
    if (func->parametros == NULL) {
        func->parametros = nuevo_param;
    } else {
        ParametroNodo *curr = func->parametros;
        while (curr->siguiente != NULL) {
            curr = curr->siguiente;
        }
        curr->siguiente = nuevo_param;
    }
    func->num_parametros++;
}

/* --- Búsqueda de Símbolos --- */

Symbol* buscar_simbolo(const char *nombre) {
    Scope *curr_scope = ambito_actual;
    while (curr_scope != NULL) {
        Symbol *sym = curr_scope->simbolos;
        while (sym != NULL) {
            if (strcmp(sym->nombre, nombre) == 0) {
                return sym;
            }
            sym = sym->siguiente;
        }
        curr_scope = curr_scope->padre;
    }
    return NULL;
}

Symbol* buscar_simbolo_ambito_actual(const char *nombre) {
    if (ambito_actual == NULL) return NULL;
    
    Symbol *sym = ambito_actual->simbolos;
    while (sym != NULL) {
        if (strcmp(sym->nombre, nombre) == 0) {
            return sym;
        }
        sym = sym->siguiente;
    }
    return NULL;
}

bool es_tipo_registrado(const char *nombre) {
    Symbol *sym = buscar_simbolo(nombre);
    return (sym != NULL && sym->categoria == SIMBOLO_STRUCT_TIPO);
}

/* --- Impresión / Depuración de la Tabla --- */

void imprimir_tabla_simbolos(void) {
    printf("\n============== TABLA DE SÍMBOLOS DUOXC (ÁMBITO ACTUAL: %d) ==============\n",
           obtener_nivel_ambito_actual());
    printf("%-20s %-15s %-12s %-10s %-12s %-12s\n", 
           "Nombre", "Categoría", "Tipo", "Ámbito", "Es Global", "Dirección/Offset");
    printf("----------------------------------------------------------------------------------\n");
    
    Scope *curr_scope = ambito_actual;
    while (curr_scope != NULL) {
        Symbol *sym = curr_scope->simbolos;
        while (sym != NULL) {
            const char *cat_str = "DESCONOCIDO";
            switch (sym->categoria) {
                case SIMBOLO_VAR: cat_str = "VARIABLE"; break;
                case SIMBOLO_PARAMETRO: cat_str = "PARAMETRO"; break;
                case SIMBOLO_FUNC: cat_str = "FUNCION"; break;
                case SIMBOLO_PROC: cat_str = "PROCEDIMIENTO"; break;
                case SIMBOLO_STRUCT_TIPO: cat_str = "TIPO_STRUCT"; break;
                case SIMBOLO_CAMPO_STRUCT: cat_str = "CAMPO_STRUCT"; break;
            }
            
            const char *tipo_str = "INT";
            switch (sym->tipo.base) {
                case TIPO_INT: tipo_str = "int"; break;
                case TIPO_FLOAT: tipo_str = "float"; break;
                case TIPO_CHAR: tipo_str = "char"; break;
                case TIPO_BOOL: tipo_str = "bool"; break;
                case TIPO_STRING: tipo_str = "string"; break;
                case TIPO_VOID: tipo_str = "void"; break;
                case TIPO_STRUCT: tipo_str = sym->tipo.nombre_struct; break;
                case TIPO_ARRAY: tipo_str = "array"; break;
                case TIPO_MATRIX: tipo_str = "matrix"; break;
                default: tipo_str = "unknown"; break;
            }
            
            char loc_str[32];
            if (sym->es_global) {
                snprintf(loc_str, sizeof(loc_str), "RAM 0x%04X", sym->direccion_ram);
            } else {
                snprintf(loc_str, sizeof(loc_str), "BP%+d", sym->offset_bp);
            }
            
            printf("%-20s %-15s %-12s %-10d %-12s %-12s\n",
                   sym->nombre, cat_str, tipo_str, sym->nivel_ambito,
                   sym->es_global ? "SI" : "NO", loc_str);
                   
            sym = sym->siguiente;
        }
        curr_scope = curr_scope->padre;
    }
    printf("================================--------------------------------------------------\n\n");
}
