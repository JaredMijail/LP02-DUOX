/* main.c - interfaz de línea de comandos del preprocesador DUOS.
 *
 * Responsabilidades:
 *   1. Interpretar las opciones (-o, -I, -D, -m).
 *   2. Validar que haya exactamente un archivo de entrada.
 *   3. Redirigir la salida del lexer (yyout).
 *   4. Arrancar el procesamiento con pp_iniciar() + yylex().
 *   5. Devolver un código de salida coherente con los diagnósticos.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "pp.h"

/* Símbolos que genera FLEX y que main.c necesita enlazar. */
extern FILE *yyout;
int yylex(void);

/* Texto de ayuda. Se envía a stdout con -h y a stderr ante un uso incorrecto. */
static void uso(FILE *f) {
    fprintf(f,
            "uso: pp [opciones] archivo\n"
            "  -o salida        escribe el resultado en 'salida' (por defecto stdout)\n"
            "  -I dir           agrega 'dir' a la búsqueda de #include <...>\n"
            "  -D NOMBRE[=val]  define una macro antes de procesar\n"
            "  -m               emite marcas #linea N \"archivo\" (las usa el ensamblador)\n"
            "\n"
            "Si un #include pide x y en la ruta de búsqueda hay una biblioteca\n"
            "precompilada x.lib, se emite .BIBLIOTECA \"x.lib\" en lugar del texto.\n");
}

int main(int argc, char **argv) {
    const char *entrada = NULL, *salida = NULL;

    /* --- Análisis de argumentos -----------------------------------------
     * Se recorre argv sin getopt para mantener el programa portable y
     * explícito. Cada opción que requiere valor consume el argumento
     * siguiente. */
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-o") == 0 && i + 1 < argc) {
            salida = argv[++i];
        } else if (strcmp(argv[i], "-I") == 0 && i + 1 < argc) {
            pp_agregar_ruta(argv[++i]);
        } else if (strcmp(argv[i], "-D") == 0 && i + 1 < argc) {
            if (!pp_definir_cli(argv[++i])) {
                fprintf(stderr, "pp: no se pudo definir \"%s\"\n", argv[i]);
                return 2;  /* error de uso/configuración */
            }
        } else if (strcmp(argv[i], "-m") == 0) {
            pp_marcas = 1;
        } else if (strcmp(argv[i], "-h") == 0 || strcmp(argv[i], "--help") == 0) {
            uso(stdout);
            return 0;
        } else if (argv[i][0] == '-') {
            /* Cualquier otra opción es un error de uso. */
            fprintf(stderr, "pp: opción desconocida %s\n", argv[i]);
            uso(stderr);
            return 2;
        } else if (entrada) {
            /* Solo se admite un archivo de entrada. */
            fprintf(stderr, "pp: solo se procesa un archivo de entrada\n");
            return 2;
        } else {
            entrada = argv[i];
        }
    }
    if (!entrada) {
        uso(stderr);
        return 2;
    }

    /* --- Preparación de la salida ---------------------------------------
     * yyout es la variable que usan las acciones de FLEX (emitir()) para
     * escribir. Por defecto es stdout; con -o apunta al archivo abierto. */
    FILE *out = salida ? fopen(salida, "w") : stdout;
    if (!out) {
        fprintf(stderr, "pp: no se puede crear \"%s\"\n", salida);
        return 2;
    }
    yyout = out;

    /* --- Procesamiento ---------------------------------------------------
     * pp_iniciar() abre el archivo y deja su buffer en la pila. yylex()
     * consume buffers hasta vaciar la pila (incluye includes y expansiones). */
    if (!pp_iniciar(entrada))
        return 1;
    yylex();

    if (out != stdout)
        fclose(out);
    if (pp_fallos)
        fprintf(stderr, "pp: %d error(es)\n", pp_fallos);
    macro_liberar();
    return pp_fallos ? 1 : 0;
}
