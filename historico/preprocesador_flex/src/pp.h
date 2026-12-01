/* pp.h - interfaz común del preprocesador DUOS.
 *
 * Este encabezado es el contrato entre el código generado por FLEX (pp.l) y
 * el resto del programa (macros.c, main.c). Aquí viven:
 *   - la representación de una macro,
 *   - las capacidades máximas,
 *   - la API que usan el lexer y la línea de comandos.
 */
#ifndef PP_H
#define PP_H

#include <stddef.h>

/* Límites de la implementación. Son cotas fijas para evitar reservar memoria
 * dinámica en las estructuras de control (parámetros y texto de argumentos). */
#define PP_MAX_PARAMS  16   /* parámetros formales por macro */
#define PP_MAX_TEXTO   8192 /* tamaño máximo del texto de argumentos de una llamada */

/* Una macro de la tabla.
 *
 * La tabla es una lista enlazada simple; cada nodo guarda:
 *   - nombre   : identificador tal como se escribió en #define.
 *   - nparams  : -1 para macro objeto; >= 0 para macro con parámetros.
 *   - params[] : nombres de los parámetros formales (solo si nparams >= 0).
 *   - cuerpo   : texto que se inyecta al expandir (sin el salto de línea).
 *   - sig      : siguiente nodo de la lista.
 */
typedef struct Macro {
    char  *nombre;
    int    nparams;                  /* -1 = macro objeto; >= 0 = con parámetros */
    char  *params[PP_MAX_PARAMS];
    char  *cuerpo;
    struct Macro *sig;
} Macro;

/* Contador global de errores. main.c lo usa para decidir el código de salida. */
extern int pp_fallos;

/* -m: emitir marcas "#linea N \"archivo\"" para que el ensamblador sepa
 * de qué archivo y línea viene cada línea preprocesada. */
extern int pp_marcas;

/* --- Tabla de macros (macros.c) ----------------------------------------- */

/* Devuelve el nodo con ese nombre o NULL si no existe. */
Macro *macro_buscar(const char *nombre);

/* Define o redefine una macro.
 * Retorno: 0 = nueva, 1 = redefinición idéntica, 2 = redefinición distinta,
 *          -1 = sin memoria. */
int    macro_definir(const char *nombre, char **params, int nparams, const char *cuerpo);

/* Elimina la macro (#undef). Retorno: 1 si existía, 0 si no. */
int    macro_borrar(const char *nombre);

/* Libera todos los nodos de la tabla (se llama al terminar). */
void   macro_liberar(void);

/* --- Configuración y arranque (pp.l) ------------------------------------ */

/* Agrega un directorio a la búsqueda de #include <...> (-I). */
void   pp_agregar_ruta(const char *dir);

/* Define una macro desde la línea de comandos (-D NOMBRE[=valor]).
 * Retorno: 1 si se pudo definir, 0 si no. */
int    pp_definir_cli(const char *definicion);

/* Abre el archivo de entrada y apila su primer buffer de FLEX.
 * Retorno: 1 si se abrió, 0 si falló. */
int    pp_iniciar(const char *ruta);

#endif
