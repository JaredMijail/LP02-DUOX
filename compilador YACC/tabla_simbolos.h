/*
 * tabla_simbolos.h - Modulo de Tabla de Simbolos, Tipos y Ambitos
 * Sistema de Procesamiento del Lenguaje (SPL) - Lenguaje DUOXC (DX)
 * Arquitectura Destino: Maquina de Pila DUOX / DUOS de 64 bits
 */

#ifndef TABLA_SIMBOLOS_H
#define TABLA_SIMBOLOS_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stddef.h>

/* --- Tipos de Datos Primitivos y Compuestos --- */
typedef enum {
    TIPO_INT,
    TIPO_FLOAT,
    TIPO_CHAR,
    TIPO_BOOL,
    TIPO_STRING,
    TIPO_VOID,
    TIPO_STRUCT,
    TIPO_ARRAY,
    TIPO_MATRIX,
    TIPO_ERROR,
    TIPO_DESCONOCIDO
} TipoBase;

typedef struct Tipo {
    TipoBase base;
    TipoBase elem_base;         /* Tipo de elemento para array/matrix */
    char elem_struct[64];       /* Si elem_base == TIPO_STRUCT */
    int nivel_puntero;          /* 0: valor directo, 1: *, 2: **, etc. */
    char nombre_struct[64];     /* Si base == TIPO_STRUCT */
    int num_dimensiones;        /* 1 para array, 2 para matrix */
    int dimensiones[4];         /* Tamanos declarados */
    size_t tamano_bytes;        /* Tamano total en bytes (multiplo de 8) */
} Tipo;

/* --- Categoria del Simbolo --- */
typedef enum {
    SIMBOLO_VAR,
    SIMBOLO_PARAMETRO,
    SIMBOLO_FUNC,
    SIMBOLO_PROC,
    SIMBOLO_STRUCT_TIPO,
    SIMBOLO_CAMPO_STRUCT
} CategoriaSimbolo;

/* --- Nodo de Parametro para Funciones/Procedimientos --- */
typedef struct ParametroNodo {
    char nombre[64];
    Tipo tipo;
    int offset_marco;
    struct ParametroNodo *siguiente;
} ParametroNodo;

/* --- Nodo de Campo para Estructuras (TDA) --- */
typedef struct CampoStruct {
    char nombre[64];
    Tipo tipo;
    int offset_bytes;
    struct CampoStruct *siguiente;
} CampoStruct;

/* --- Estructura Principal del Simbolo --- */
typedef struct Symbol {
    char nombre[64];
    CategoriaSimbolo categoria;
    Tipo tipo;
    int nivel_ambito;
    bool es_global;
    bool es_interrupt;
    bool struct_definido;

    /* Ubicacion en Arquitectura DUOX */
    int offset_marco;           /* Desplazamiento desde dx_FP en bytes (+8, +16...) */
    char etiqueta[96];          /* Etiqueta ensamblador para globales/rutinas */
    int tamano_marco;           /* Tamano total del marco de activacion (solo rutinas) */

    /* Informacion de Funciones / Procedimientos */
    ParametroNodo *parametros;
    int num_parametros;

    /* Informacion de Estructuras */
    CampoStruct *campos;
    int num_campos;
    size_t tamano_struct;

    struct Symbol *siguiente;
} Symbol;

/* --- Estructura de Ambito (Scope) --- */
typedef struct Scope {
    int nivel;
    Symbol *simbolos;
    int offset_marco_actual;    /* Siguiente desplazamiento libre en bytes dentro del marco */
    int tamano_marco_max;       /* Maximo tamano requerido por este marco de rutina */
    struct Scope *padre;
} Scope;

/* --- Ciclo de vida de la Tabla --- */
void inicializar_tabla_simbolos(void);
void destruir_tabla_simbolos(void);

/* Gestion de Ambitos */
void entrar_ambito(void);
void entrar_ambito_rutina(void);
void salir_ambito(void);
int obtener_nivel_ambito_actual(void);
Scope *obtener_ambito_actual(void);

/* Construccion y Consulta de Tipos */
Tipo crear_tipo_primitivo(TipoBase base);
Tipo crear_tipo_puntero(Tipo tipo_base, int incremento_ptr);
Tipo crear_tipo_struct(const char *nombre_struct);
Tipo crear_tipo_array(Tipo elem, int cap);
Tipo crear_tipo_matrix(Tipo elem, int filas, int cols);
Tipo crear_tipo_error(void);

size_t calcular_tamano_tipo(Tipo t);
bool tipos_iguales(Tipo a, Tipo b);
bool es_tipo_numerico(Tipo t);
bool es_tipo_entero(Tipo t);
bool es_tipo_asignable(Tipo destino, Tipo origen);
const char *tipo_a_str(Tipo t, char *buf, size_t cap);

/* Insercion y Busqueda */
Symbol *insertar_variable(const char *nombre, Tipo tipo);
Symbol *insertar_parametro(const char *nombre, Tipo tipo);
Symbol *insertar_funcion(const char *nombre, Tipo tipo_retorno, bool es_interrupt);
Symbol *insertar_procedimiento(const char *nombre, bool es_interrupt);
Symbol *registrar_tipo_struct(const char *nombre_struct, bool con_cuerpo);

void agregar_parametro_a_funcion(Symbol *func, const char *nombre_param, Tipo tipo_param, int offset_marco);
CampoStruct *agregar_campo_a_struct(Symbol *st, const char *nombre_campo, Tipo tipo_campo);
CampoStruct *buscar_campo_en_struct(Symbol *st, const char *nombre_campo);

Symbol *buscar_simbolo(const char *nombre);
Symbol *buscar_simbolo_ambito_actual(const char *nombre);
Symbol *buscar_struct(const char *nombre);
bool es_tipo_registrado(const char *nombre);

/* Reservas en Marco de Activacion */
int asignar_slot_marco(size_t tamano_bytes);
int obtener_tamano_marco_actual(void);

/* Diagnostico */
void imprimir_tabla_simbolos(FILE *out);

#endif /* TABLA_SIMBOLOS_H */
