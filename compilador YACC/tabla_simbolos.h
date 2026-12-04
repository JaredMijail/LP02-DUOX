/*
 * tabla_simbolos.h - Módulo de Tabla de Símbolos y Gestión de Ámbitos
 * Sistema de Procesamiento del Lenguaje (SPL) - Lenguaje DUOXC (DX)
 * Arquitectura Destino: Máquina de Pila DUOX / DUOS de 64 bits
 */

#ifndef TABLA_SIMBOLOS_H
#define TABLA_SIMBOLOS_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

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
    TIPO_DESCONOCIDO
} TipoBase;

typedef struct Tipo {
    TipoBase base;
    int nivel_puntero;          /* 0: valor directo, 1: *, 2: **, etc. */
    char nombre_struct[64];     /* Si base == TIPO_STRUCT */
    int num_dimensiones;        /* Para ARRAY y MATRIX */
    int dimensiones[4];        /* Tamaños de las dimensiones */
    size_t tamano_bytes;        /* Tamaño en memoria de 64 bits (palabras de 8 bytes) */
} Tipo;

/* --- Categoría del Símbolo --- */
typedef enum {
    SIMBOLO_VAR,
    SIMBOLO_PARAMETRO,
    SIMBOLO_FUNC,
    SIMBOLO_PROC,
    SIMBOLO_STRUCT_TIPO,
    SIMBOLO_CAMPO_STRUCT
} CategoriaSimbolo;

/* --- Nodo de Parámetro para Funciones --- */
typedef struct ParametroNodo {
    char nombre[64];
    Tipo tipo;
    struct ParametroNodo *siguiente;
} ParametroNodo;

/* --- Estructura Principal del Símbolo --- */
typedef struct Symbol {
    char nombre[64];
    CategoriaSimbolo categoria;
    Tipo tipo;
    int nivel_ambito;
    bool es_global;
    
    /* Ubicación en Memoria DUOX */
    int offset_bp;              /* Desplazamiento relativo a BP para locales (-8, -16...) y params (+16, +24...) */
    unsigned int direccion_ram; /* Dirección absoluta para globales (base 0x1000) */
    
    /* Información adicional para Funciones/Procedimientos */
    ParametroNodo *parametros;
    int num_parametros;
    
    /* Lista Enlazada en la Tabla de Símbolos */
    struct Symbol *siguiente;
} Symbol;

/* --- Estructura de Ámbito (Scope) --- */
typedef struct Scope {
    int nivel;
    Symbol *simbolos;           /* Lista enlazada de símbolos en este ámbito */
    int offset_local_actual;    /* Contador acumulado de offset relativo a BP (ej. -8, -16...) */
    struct Scope *padre;
} Scope;

/* --- Funciones del Módulo de Tabla de Símbolos --- */

void inicializar_tabla_simbolos(void);
void destruir_tabla_simbolos(void);

/* Gestión de Ámbitos */
void entrar_ambito(void);
void salir_ambito(void);
int obtener_nivel_ambito_actual(void);

/* Creación de Objetos Tipo */
Tipo crear_tipo_primitivo(TipoBase base);
Tipo crear_tipo_puntero(Tipo tipo_base, int nivel_puntero);
Tipo crear_tipo_struct(const char *nombre_struct);

/* Inserción y Búsqueda de Símbolos */
Symbol* insertar_variable(const char *nombre, Tipo tipo);
Symbol* insertar_parametro(const char *nombre, Tipo tipo);
Symbol* insertar_funcion(const char *nombre, Tipo tipo_retorno);
Symbol* insertar_procedimiento(const char *nombre);
Symbol* registrar_tipo_struct(const char *nombre_struct);

void agregar_parametro_a_funcion(Symbol *func, const char *nombre_param, Tipo tipo_param);

Symbol* buscar_simbolo(const char *nombre);
Symbol* buscar_simbolo_ambito_actual(const char *nombre);
bool es_tipo_registrado(const char *nombre);

/* Asignación de Direcciones / Offsets DUOX */
int obtener_siguiente_offset_local(size_t tamano_bytes);
unsigned int obtener_siguiente_direccion_global(size_t tamano_bytes);

/* Funciones de Diagnóstico y Depuración */
void imprimir_tabla_simbolos(void);

#endif /* TABLA_SIMBOLOS_H */
