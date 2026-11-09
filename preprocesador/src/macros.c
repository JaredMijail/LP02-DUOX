/* macros.c - tabla de macros del preprocesador DUOS.
 *
 * Implementa un diccionario nombre -> definición mediante una lista enlazada
 * simple. Se eligió lista (y no hash) por simplicidad: los fuentes del taller
 * manejan pocas macros y la búsqueda lineal es despreciable frente al costo de
 * lexar el archivo.
 *
 * Formato de una entrada (ver pp.h):
 *   - macro objeto      : nparams == -1, cuerpo libre.
 *   - macro con params  : nparams >= 0, params[0..nparams-1] con los nombres.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "pp.h"

/* Cabeza de la lista enlazada. El orden es LIFO: la última definición queda
 * al frente. La búsqueda recorre desde aquí. */
static Macro *tabla = NULL;

/* Busca una macro por nombre. Búsqueda lineal O(n). */
Macro *macro_buscar(const char *nombre) {
    for (Macro *m = tabla; m; m = m->sig)
        if (strcmp(m->nombre, nombre) == 0)
            return m;
    return NULL;
}

/* Libera todos los recursos de un nodo (incluidos sus parámetros). */
static void liberar(Macro *m) {
    free(m->nombre);
    free(m->cuerpo);
    for (int i = 0; i < m->nparams; i++)
        free(m->params[i]);
    free(m);
}

/* Define o redefine una macro.
 *
 * Casos:
 *   - No existe: se inserta al frente de la lista (retorno 0).
 *   - Existe con el mismo cuerpo y parámetros: no se toca (retorno 1).
 *   - Existe con otro contenido: se reemplaza in situ (retorno 2). Se
 *     reutiliza el nodo para que los punteros ya obtenidos sigan siendo
 *     válidos (por ejemplo, el que usa el frame de expansión en curso).
 *   - Falla malloc: retorno -1.
 */
int macro_definir(const char *nombre, char **params, int nparams, const char *cuerpo) {
    Macro *nueva = calloc(1, sizeof *nueva);
    if (!nueva)
        return -1;
    nueva->nombre = strdup(nombre);
    nueva->cuerpo = strdup(cuerpo);
    nueva->nparams = nparams;
    for (int i = 0; i < nparams; i++)
        nueva->params[i] = strdup(params[i]);
    if (!nueva->nombre || !nueva->cuerpo)
        return -1;

    Macro *vieja = macro_buscar(nombre);
    if (!vieja) {
        /* Definición nueva: insertar al frente. */
        nueva->sig = tabla;
        tabla = nueva;
        return 0;
    }

    /* ¿Es exactamente la misma definición? Entonces no hay nada que hacer. */
    int igual = vieja->nparams == nparams && strcmp(vieja->cuerpo, cuerpo) == 0;
    for (int i = 0; igual && i < nparams; i++)
        igual = strcmp(vieja->params[i], params[i]) == 0;
    if (igual) {
        liberar(nueva);
        return 1;
    }

    /* Redefinición distinta: conservar el nodo y cambiar su contenido. */
    char *nombre_viejo = vieja->nombre;
    free(vieja->cuerpo);
    for (int i = 0; i < vieja->nparams; i++)
        free(vieja->params[i]);
    *vieja = *nueva;
    vieja->nombre = nombre_viejo;  /* el nombre no cambia; se evita copiarlo */
    free(nueva);
    return 2;
}

/* Elimina una macro (#undef).
 * Se usa un puntero a puntero para poder desenlazar sin un caso especial para
 * la cabeza de la lista. */
int macro_borrar(const char *nombre) {
    for (Macro **p = &tabla; *p; p = &(*p)->sig) {
        if (strcmp((*p)->nombre, nombre) == 0) {
            Macro *m = *p;
            *p = m->sig;
            liberar(m);
            return 1;
        }
    }
    return 0;
}

/* Vacía la tabla completa. Se llama al final de main() para liberar memoria
 * (útil con analizadores de fugas, aunque el proceso termine igual). */
void macro_liberar(void) {
    while (tabla) {
        Macro *m = tabla;
        tabla = m->sig;
        liberar(m);
    }
}
