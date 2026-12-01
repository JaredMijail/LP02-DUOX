/* pp.l - preprocesador del SPL de DUOS (especificación FLEX).
 *
 * Entrada : fuente de texto (.spl / .asm) con directivas y macros.
 * Salida  : el mismo texto sin directivas y con las macros expandidas.
 *
 * Idea general
 * ------------
 *  1. Las directivas se reconocen solo al inicio de línea (^) para no
 *     confundirlas con texto normal.
 *  2. Cada archivo incluido y cada cuerpo de macro expandido se procesa desde
 *     un buffer propio de FLEX. La pila `pila` guarda el frame anterior y
 *     `<<EOF>>` lo restaura. Así se resuelven #include y expansiones anidadas
 *     sin recursión de funciones.
 *  3. La tabla de macros vive en macros.c. Aquí solo se consulta para decidir
 *     si un identificador se emite tal cual o se sustituye.
 *  4. El estado condicional (#ifdef/#ifndef) es una pila aparte que decide si
 *     el texto se emite/expande (ACTIVO) o se descarta.
 *
 * Convenciones
 * ------------
 *   dir_*        acción de una directiva.
 *   emitir()     copia el lexema actual a la salida si el bloque está activo.
 *   contar()     actualiza el número de línea del frame en curso.
 *   errorf()/aviso() reportan con el archivo y línea del frame en curso.
 */
%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <stdarg.h>
#include <limits.h>
#include <unistd.h>
#include "pp.h"

/* Cotas de las estructuras de control. */
#define MAX_PILA    256   /* frames simultáneos (archivos + expansiones) */
#define MAX_COND    128   /* bloques condicionales anidados */
#define MAX_RUTAS    16   /* directorios -I */
#define MAX_ANIDAR   32   /* profundidad máxima de #include */
#define MAX_ACTIVAS  64   /* macros expandiéndose simultáneamente */

/* Un frame representa "de dónde estoy leyendo ahora": el archivo principal,
 * un archivo incluido o el cuerpo de una macro en expansión. */
typedef enum { F_ARCHIVO, F_EXPANSION } TipoFuente;

typedef struct {
    struct yy_buffer_state *buf; /* buffer de FLEX asociado al frame */
    FILE *archivo;               /* descriptor abierto (solo F_ARCHIVO) */
    TipoFuente tipo;             /* archivo o expansión de macro */
    char *nombre;                /* nombre visible en los diagnósticos */
    char *dir;                   /* directorio para resolver #include relativos */
    const char *activa;          /* macro en expansión (solo F_EXPANSION) */
    int linea;                   /* línea actual dentro de este frame */
    int cond_al_entrar;          /* ncond al entrar; detecta bloques sin cerrar */
} Fuente;

/* Estado global del procesador (un solo archivo de entrada por ejecución). */
static Fuente pila[MAX_PILA];        /* pila de fuentes (frame actual = tope) */
static int tope = -1;                /* índice del frame actual; -1 = vacía */
static const char *activas[MAX_ACTIVAS]; /* macros que se están expandiendo */
static int nactivas = 0;
static char *rutas[MAX_RUTAS];       /* directorios de búsqueda (-I) */
static int nrutas = 0;
/* Pila de condicionales. `padre` indica si el bloque contenedor estaba activo
 * al abrir este; así un #ifdef dentro de una rama inactiva no se activa. */
static struct { int padre, rama, visto_else, linea; } cond[MAX_COND];
static int ncond = 0;
static int anidados = 0;             /* profundidad actual de #include */

int pp_fallos = 0;                   /* errores acumulados (código de salida) */
int pp_marcas = 0;                   /* -m: emitir marcas #linea para el ensamblador */
static int en_columna0 = 1;          /* ¿lo último que se emitió fue un '\n'? */
#define MAX_BIBLIOTECAS 32
static char *bibliotecas[MAX_BIBLIOTECAS]; /* bibliotecas ya enlazadas (rutas reales) */
static int nbibliotecas = 0;

/* Un bloque está activo si no hay condicionales o si tanto el padre como la
 * rama actual del bloque de cima lo están. */
#define ACTIVO (ncond == 0 || (cond[ncond - 1].padre && cond[ncond - 1].rama))

static void emitir(void);
static void salida(const char *);
static void marca(void);
static int  incluir_biblioteca(const char *, int);
static void contar(const char *);
static void errorf(const char *, ...);
static void aviso(const char *, ...);
static void empujar(struct yy_buffer_state *, TipoFuente, char *, char *, const char *, FILE *, int);
static void desempujar(void);
static void expandir(const char *, const char *);
static int  activa(const char *);
static void incluir(const char *, int);
static char *dir_de(const char *);
static void dir_include(const char *);
static void dir_define(const char *);
static void dir_undef(const char *);
static void dir_cond(const char *, int, int);
static void dir_else(void);
static void dir_endif(void);
static void dir_error(const char *);
static void identificador(const char *);
static void llamada(const char *, size_t);
static int  leer_argumentos(char *, size_t);
static int  separar_args(char *, char **, int);
static char *sustituir(const Macro *, char **, int);
static char *recortar(const char *, const char *);
static char *sin_continuaciones(const char *);
%}

%option noyywrap nodefault nounput 8bit

    /* --- Patrones reutilizables -----------------------------------------
     * Se definen una vez y se referencian como {NOMBRE} en las reglas. */
  /* blancos horizontales */
ESP      [ \t]
  /* fin de línea Unix o Windows */
NL       \r?\n
  /* identificador estilo C */
NOMBRE   [A-Za-z_][A-Za-z0-9_]*
  /* cadena simple: sin saltos; se copia literal */
CADENA   \"[^\"\n]*\"
  /* ruta entre <...> para #include */
ANGULO   "<"[^>\n]*">"
  /* comentario opcional al final de directiva */
COMENT   ({ESP}*(";"|\/\/)[^\n]*)?
  /* cuerpo de #define; \ + NL continúa */
CUERPO   ([^\\\n]|\\{NL}|\\[^\n])*
  /* (a, b) opcional */
PARAMS   \({ESP}*({NOMBRE}{ESP}*(,{ESP}*{NOMBRE}{ESP}*)*)?\)

    /* Palabras clave de directivas, insensibles a mayúsculas/minúsculas.
     * FLEX no tiene flag "case-insensitive", así que se escribe cada letra como
     * una clase [Xx]. */
INCLUDE  [Ii][Nn][Cc][Ll][Uu][Dd][Ee]
DEFINE   [Dd][Ee][Ff][Ii][Nn][Ee]
UNDEF    [Uu][Nn][Dd][Ee][Ff]
IFDEF    [Ii][Ff][Dd][Ee][Ff]
IFNDEF   [Ii][Ff][Nn][Dd][Ee][Ff]
ELSE     [Ee][Ll][Ss][Ee]
ENDIF    [Ee][Nn][Dd][Ii][Ff]
ERROR    [Ee][Rr][Rr][Oo][Rr]

%%
  /* --------------------------------------------------------------------
   * REGLAS DE DIRECTIVAS
   * Todas van ancladas con ^ y toleran blancos delante. No emiten texto:
   * solo cambian el estado (tabla de macros, pila de fuentes o pila de
   * condicionales).
   * -------------------------------------------------------------------- */
^{ESP}*"#"{ESP}*{INCLUDE}{ESP}+({CADENA}|{ANGULO}){COMENT}{ESP}*{NL}?   { contar(yytext); dir_include(yytext); marca(); }
^{ESP}*"."{ESP}*{INCLUDE}{ESP}+({CADENA}|{ANGULO}){COMENT}{ESP}*{NL}?   { contar(yytext); dir_include(yytext); marca(); }
^{ESP}*"#"{ESP}*{DEFINE}{ESP}+{NOMBRE}{PARAMS}?([ \t]+{CUERPO})?{NL}?   { dir_define(yytext); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{UNDEF}{ESP}+{NOMBRE}{COMENT}{ESP}*{NL}?                { dir_undef(yytext); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{IFDEF}{ESP}+{NOMBRE}{COMENT}{ESP}*{NL}?                { dir_cond(yytext, 5, 0); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{IFNDEF}{ESP}+{NOMBRE}{COMENT}{ESP}*{NL}?               { dir_cond(yytext, 6, 1); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{ELSE}{COMENT}{ESP}*{NL}?                               { dir_else(); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{ENDIF}{COMENT}{ESP}*{NL}?                              { dir_endif(); contar(yytext); marca(); }
^{ESP}*"#"{ESP}*{ERROR}{ESP}+[^\n]*{NL}?                                { dir_error(yytext); contar(yytext); marca(); }
  /* Cualquier otra #directiva se reporta (solo si el bloque está activo). */
^{ESP}*"#"{ESP}*{NOMBRE}[^\n]*{NL}?                                     { if (ACTIVO) errorf("directiva no soportada: %.*s", (int)strcspn(yytext, "\r\n"), yytext); contar(yytext); marca(); }
  /* Directivas del ensamblador (.WORD, .DOUBLE, ...): no son del
   * preprocesador, así que se copian a la salida. */
^{ESP}*"."[A-Za-z_][A-Za-z0-9_]*                                        { emitir(); }

  /* --------------------------------------------------------------------
   * REGLAS DE TEXTO NORMAL
   * -------------------------------------------------------------------- */
  /* Posible llamada a macro con parámetros: NOMBRE seguido de '(' (con
   * blancos opcionales). Si NOMBRE no es macro, llamada() lo emite igual. */
{NOMBRE}{ESP}*"("   { llamada(yytext, (size_t)(strcspn(yytext, " \t("))); }
  /* Identificador suelto: puede ser macro objeto o texto normal. */
{NOMBRE}            { identificador(yytext); }
  /* Literales y comentarios: se copian tal cual, sin expandir macros. */
{CADENA}            { emitir(); }
"'"([^'\\\n]|\\.)*"'"   { emitir(); }
";"[^\n]*           { emitir(); }
"//"[^\n]*          { emitir(); }
"/*"([^*]|\*+[^*/])*\*+"/"  { emitir(); contar(yytext); }
  /* Saltos de línea, blancos y cualquier otro carácter. */
{NL}                { emitir(); contar(yytext); }
[ \t\r]+            { emitir(); }
.                   { emitir(); }
  /* Fin de un buffer: si queda un frame anterior, se desapila y el lexer
   * continúa en él; si no, termina la ejecución. */
<<EOF>>             { if (tope <= 0) { if (ncond) errorf("faltó #endif (el #if de la línea %d quedó abierto)", cond[ncond - 1].linea); yyterminate(); } desempujar(); if (tope < 0) yyterminate(); }

%%
/* ======================================================================
 * UTILIDADES BÁSICAS
 * ==================================================================== */

/* Suma al frame actual las líneas contenidas en `s`.
 * Se llama con el lexema de cada regla que puede incluir saltos de línea
 * (directivas, NL, comentarios de bloque). */
static void contar(const char *s) {
    if (tope < 0)
        return;
    for (; *s; s++)
        if (*s == '\n')
            pila[tope].linea++;
}

/* Reporta un error con el formato "archivo:línea: error: mensaje".
 * Usa el frame de cima, de modo que el diagnóstico apunta al archivo
 * incluido y no al que lo incluye. Incrementa pp_fallos. */
static void errorf(const char *fmt, ...) {
    va_list ap;
    if (tope >= 0)
        fprintf(stderr, "%s:%d: error: ", pila[tope].nombre, pila[tope].linea);
    else
        fprintf(stderr, "pp: error: ");
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
    pp_fallos++;
}

/* Igual que errorf(), pero no incrementa pp_fallos: es solo una advertencia
 * (por ejemplo, redefinir una macro con otro cuerpo). */
static void aviso(const char *fmt, ...) {
    va_list ap;
    if (tope >= 0)
        fprintf(stderr, "%s:%d: aviso: ", pila[tope].nombre, pila[tope].linea);
    else
        fprintf(stderr, "pp: aviso: ");
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
}

/* Copia el lexema actual a la salida, pero solo si el bloque condicional
 * está activo. Es el único punto por el que el texto llega a yyout. */
static void emitir(void) {
    if (ACTIVO)
        salida(yytext);
}

/* Escribe texto en la salida y recuerda si quedó al inicio de una línea
 * (las marcas #linea solo se pueden poner en una línea propia). */
static void salida(const char *t) {
    size_t n = strlen(t);
    if (n == 0)
        return;
    fputs(t, yyout);
    en_columna0 = t[n - 1] == '\n';
}

/* Con -m, deja en la salida una línea
 *     #linea N "archivo"
 * que dice de qué archivo y línea viene la PRÓXIMA línea emitida. Se pone
 * después de cada directiva (que consume líneas sin emitirlas), al entrar y
 * salir de un #include y tras una expansión que se tragó saltos de línea.
 * Así el ensamblador informa errores con el archivo y la línea originales. */
static void marca(void) {
    if (!pp_marcas || !ACTIVO)
        return;
    int i = tope;
    while (i >= 0 && pila[i].tipo != F_ARCHIVO)
        i--;
    if (i < 0)
        return;
    if (!en_columna0)
        salida("\n");
    fprintf(yyout, "#linea %d \"%s\"\n", pila[i].linea, pila[i].nombre);
    en_columna0 = 1;
}

/* ======================================================================
 * PILA DE FUENTES
 * ==================================================================== */

/* Apila un buffer nuevo y pasa a leer de él.
 * Guarda el estado necesario para restaurarlo al llegar a su EOF. */
static void empujar(struct yy_buffer_state *buf, TipoFuente tipo, char *nombre, char *dir,
                    const char *act, FILE *archivo, int linea) {
    if (tope + 1 >= MAX_PILA) {
        errorf("demasiados niveles de inclusión o expansión");
        return;
    }
    tope++;
    pila[tope].buf = buf;
    pila[tope].archivo = archivo;
    pila[tope].tipo = tipo;
    pila[tope].nombre = nombre;
    pila[tope].dir = dir;
    pila[tope].activa = act;
    pila[tope].linea = linea;
    pila[tope].cond_al_entrar = ncond;
    yy_switch_to_buffer(buf);
}

/* Cierra el frame de cima y vuelve al anterior.
 * Verifica que el frame no deje condicionales abiertos; libera archivo,
 * buffer y cadenas, y restaura el buffer de FLEX del frame previo. */
static void desempujar(void) {
    Fuente *f = &pila[tope];
    if (ncond != f->cond_al_entrar) {
        errorf("%s terminó con %d bloque(s) condicional(es) sin cerrar",
               f->nombre, ncond - f->cond_al_entrar);
        ncond = f->cond_al_entrar;
    }
    if (f->tipo == F_ARCHIVO) {
        if (f->archivo)
            fclose(f->archivo);
        anidados--;
    } else if (nactivas > 0) {
        nactivas--;
    }
    yy_delete_buffer(f->buf);
    free(f->nombre);
    free(f->dir);
    int era_archivo = f->tipo == F_ARCHIVO;
    tope--;
    if (tope >= 0) {
        yy_switch_to_buffer(pila[tope].buf);
        if (era_archivo || en_columna0)
            marca();
    }
}

/* ¿La macro `nombre` ya se está expandiendo? Sirve para cortar la recursión
 * (por ejemplo, #define A A). */
static int activa(const char *nombre) {
    for (int i = 0; i < nactivas; i++)
        if (strcmp(activas[i], nombre) == 0)
            return 1;
    return 0;
}

/* Expande una macro: apila su texto como un buffer nuevo.
 * `texto` es el cuerpo ya sustituido; `macro` es el nombre para el control
 * de recursión y para los diagnósticos. */
static void expandir(const char *texto, const char *macro) {
    if (nactivas >= MAX_ACTIVAS || tope + 1 >= MAX_PILA) {
        errorf("expansión de %s demasiado profunda", macro);
        return;
    }
    char *nombre = malloc(strlen(macro) + 16);
    if (!nombre) {
        errorf("sin memoria");
        return;
    }
    sprintf(nombre, "expansión de %s", macro);
    struct yy_buffer_state *b = yy_scan_string(texto);
    empujar(b, F_EXPANSION, nombre, strdup(tope >= 0 ? pila[tope].dir : "."), macro,
            NULL, tope >= 0 ? pila[tope].linea : 1);
    activas[nactivas++] = macro;
}

/* ======================================================================
 * RESOLUCIÓN DE #include
 * ==================================================================== */

/* Devuelve una copia del directorio de `ruta` ("." si no tiene '/').
 * Solo se considera el separador '/'. */
static char *dir_de(const char *ruta) {
    const char *barra = strrchr(ruta, '/');
    if (!barra)
        return strdup(".");
    size_t n = (size_t)(barra - ruta);
    if (n == 0)
        n = 1;
    char *d = malloc(n + 1);
    if (!d)
        return NULL;
    memcpy(d, ruta, n);
    d[n] = 0;
    return d;
}

/* Construye "dir/nombre" en memoria nueva. */
static char *unir(const char *dir, const char *nombre) {
    size_t n = strlen(dir) + strlen(nombre) + 2;
    char *r = malloc(n);
    if (r)
        snprintf(r, n, "%s/%s", dir, nombre);
    return r;
}

/* Intenta abrir `dir/pedido`. Si lo logra, deja en *resuelto la ruta usada
 * (para diagnósticos y para resolver includes relativos al archivo). */
static FILE *buscar(const char *dir, const char *pedido, char **resuelto) {
    char *ruta = unir(dir, pedido);
    if (!ruta)
        return NULL;
    FILE *f = fopen(ruta, "r");
    if (f)
        *resuelto = ruta;
    else
        free(ruta);
    return f;
}

/* ----------------------------------------------------------------------
 * BIBLIOTECAS PRECOMPILADAS
 *
 * Las bibliotecas del lenguaje (macros, fpu, mate, estructuras) se
 * distribuyen ya ensambladas en archivos .lib (formato DUOS-LIB, ver
 * docs/bibliotecas.md). Para #include <x>, #include "x.inc" o .INCLUDE
 * "x.asm", si en la ruta de búsqueda existe x.lib, el preprocesador NO
 * copia texto: deja en la salida una sola línea
 *     .BIBLIOTECA "ruta/real/x.lib"
 * y el ensamblador es quien carga la biblioteca y la une al programa
 * (la reubica y resuelve sus símbolos). Cada biblioteca se pide una vez.
 * -------------------------------------------------------------------- */

/* "../asm/macros.inc" -> "macros.lib" (nombre base sin extensión). */
static char *nombre_biblioteca(const char *pedido) {
    const char *base = strrchr(pedido, '/');
    base = base ? base + 1 : pedido;
    size_t n = strcspn(base, ".");
    char *r = malloc(n + 5);
    if (!r)
        return NULL;
    memcpy(r, base, n);
    strcpy(r + n, ".lib");
    return r;
}

static int existe(const char *ruta) {
    FILE *f = fopen(ruta, "r");
    if (!f)
        return 0;
    fclose(f);
    return 1;
}

/* Si `pedido` corresponde a una biblioteca precompilada, emite la línea
 * .BIBLIOTECA y devuelve 1. Si no, devuelve 0 y se incluye el texto. */
static int incluir_biblioteca(const char *pedido, int angular) {
    char *lib = nombre_biblioteca(pedido);
    if (!lib)
        return 0;
    char *encontrada = NULL;
    if (!angular && tope >= 0) {
        char *r = unir(pila[tope].dir, lib);
        if (r && existe(r)) encontrada = r; else free(r);
    }
    for (int i = 0; !encontrada && i < nrutas; i++) {
        char *r = unir(rutas[i], lib);
        if (r && existe(r)) encontrada = r; else free(r);
    }
    free(lib);
    if (!encontrada)
        return 0;
    char real[PATH_MAX];
    const char *ruta = realpath(encontrada, real) ? real : encontrada;
    for (int i = 0; i < nbibliotecas; i++)
        if (strcmp(bibliotecas[i], ruta) == 0) {
            free(encontrada);
            return 1;                     /* ya enlazada: no se repite */
        }
    if (nbibliotecas < MAX_BIBLIOTECAS)
        bibliotecas[nbibliotecas++] = strdup(ruta);
    if (!en_columna0)
        salida("\n");
    fprintf(yyout, ".BIBLIOTECA \"%s\"\n", ruta);
    en_columna0 = 1;
    free(encontrada);
    return 1;
}

/* Resuelve y apila un archivo incluido.
 *
 * Orden de búsqueda para "...":
 *   1. ruta absoluta;
 *   2. directorio del archivo que incluye;
 *   3. directorios -I;
 *   4. ruta relativa al directorio de trabajo.
 * Para <...> solo se consultan los -I. */
static void incluir(const char *pedido, int angular) {
    if (anidados >= MAX_ANIDAR) {
        errorf("profundidad de #include excedida (%d)", MAX_ANIDAR);
        return;
    }
    if (incluir_biblioteca(pedido, angular))
        return;
    char *resuelto = NULL;
    FILE *f = NULL;

    if (!angular && pedido[0] == '/') {
        f = fopen(pedido, "r");
        if (f)
            resuelto = strdup(pedido);
    }
    if (!f && !angular && tope >= 0)
        f = buscar(pila[tope].dir, pedido, &resuelto);
    for (int i = 0; !f && i < nrutas; i++)
        f = buscar(rutas[i], pedido, &resuelto);
    if (!f && !angular) {
        f = fopen(pedido, "r");
        if (f)
            resuelto = strdup(pedido);
    }
    if (!f) {
        errorf("no se encontró el archivo incluido \"%s\"", pedido);
        return;
    }
    struct yy_buffer_state *b = yy_create_buffer(f, YY_BUF_SIZE);
    empujar(b, F_ARCHIVO, resuelto, dir_de(resuelto), NULL, f, 1);
    anidados++;
}

/* ======================================================================
 * DIRECTIVAS
 * ==================================================================== */

/* Avanza sobre espacios y tabulaciones. */
static const char *salta_blancos(const char *p) {
    while (*p == ' ' || *p == '\t')
        p++;
    return p;
}

/* Copia en `destino` el identificador que empieza en `p` y devuelve su
 * longitud. El llamador ya garantiza (por la regla FLEX) que el primer
 * carácter es válido. */
static int lee_nombre(const char *p, char *destino, size_t max) {
    size_t n = 0;
    while ((isalnum((unsigned char)*p) || *p == '_') && n + 1 < max)
        destino[n++] = *p++;
    destino[n] = 0;
    return (int)n;
}

/* #include "archivo" o .INCLUDE "archivo".
 * Localiza el delimitador ("..." o <...>), extrae el nombre y delega en
 * incluir(). Si el bloque está inactivo, no hace nada. */
static void dir_include(const char *linea) {
    if (!ACTIVO)
        return;
    const char *p = strchr(linea, '"');
    char cierra = '"';
    int angular = 0;
    if (!p) {
        p = strchr(linea, '<');
        cierra = '>';
        angular = 1;
    }
    if (!p) {
        errorf("falta el nombre del archivo en #include");
        return;
    }
    const char *q = strchr(p + 1, cierra);
    if (!q) {
        errorf("falta '%c' en #include", cierra);
        return;
    }
    size_t n = (size_t)(q - p - 1);
    char pedido[1024];
    if (n >= sizeof pedido) {
        errorf("nombre de archivo demasiado largo");
        return;
    }
    memcpy(pedido, p + 1, n);
    pedido[n] = 0;
    incluir(pedido, angular);
}

/* #define NOMBRE[(params)] cuerpo
 *
 * Recorre la línea a mano (la regla FLEX ya validó la forma general):
 *   1. salta '#', blancos y la palabra "define";
 *   2. lee el nombre;
 *   3. si sigue un '(' sin blancos intermedios, parsea los parámetros;
 *   4. el resto de la línea es el cuerpo, al que se quitan las
 *      continuaciones "\<salto>";
 *   5. delega en macro_definir() y avisa si la redefinición cambia el cuerpo. */
static void dir_define(const char *linea) {
    if (!ACTIVO)
        return;
    const char *p = salta_blancos(linea);
    p = salta_blancos(p + 1);          /* '#', '.', etc. */
    p += 6;                            /* "define" */
    p = salta_blancos(p);

    char nombre[128];
    if (!lee_nombre(p, nombre, sizeof nombre)) {
        errorf("falta el nombre en #define");
        return;
    }
    p += strlen(nombre);

    char *params[PP_MAX_PARAMS];
    int nparams = -1;                  /* por defecto: macro objeto */
    for (int i = 0; i < PP_MAX_PARAMS; i++)
        params[i] = NULL;

    /* Lista de parámetros formales, si existe. */
    if (*p == '(') {
        nparams = 0;
        p++;
        for (;;) {
            p = salta_blancos(p);
            if (*p == ')') {
                p++;
                break;
            }
            if (*p == ',') {
                p++;
                continue;
            }
            if (!*p) {
                errorf("falta ')' en los parámetros de %s", nombre);
                return;
            }
            const char *ini = p;
            while (isalnum((unsigned char)*p) || *p == '_')
                p++;
            if (p == ini) {
                errorf("parámetro inválido en %s", nombre);
                return;
            }
            if (nparams >= PP_MAX_PARAMS) {
                errorf("%s tiene demasiados parámetros", nombre);
                return;
            }
            /* No se permiten parámetros repetidos. */
            for (int i = 0; i < nparams; i++)
                if (strlen(params[i]) == (size_t)(p - ini)
                    && strncmp(params[i], ini, (size_t)(p - ini)) == 0) {
                    errorf("parámetro repetido %.*s en %s", (int)(p - ini), ini, nombre);
                    return;
                }
            params[nparams++] = recortar(ini, p);
        }
    }
    p = salta_blancos(p);
    char *cuerpo = sin_continuaciones(p);   /* cuerpo sin "\" de continuación */
    if (!cuerpo) {
        errorf("sin memoria");
        return;
    }

    int r = macro_definir(nombre, params, nparams, cuerpo);
    for (int i = 0; i < nparams; i++)
        free(params[i]);
    free(cuerpo);
    if (r < 0)
        errorf("sin memoria al definir %s", nombre);
    else if (r == 2)
        aviso("%s redefinida con otro cuerpo", nombre);
}

/* #undef NOMBRE: extrae el nombre y lo elimina de la tabla. */
static void dir_undef(const char *linea) {
    if (!ACTIVO)
        return;
    const char *p = salta_blancos(linea);
    p = salta_blancos(p + 1);
    p += 5;                            /* "undef" */
    p = salta_blancos(p);
    char nombre[128];
    if (!lee_nombre(p, nombre, sizeof nombre)) {
        errorf("falta el nombre en #undef");
        return;
    }
    macro_borrar(nombre);
}

/* #ifdef / #ifndef.
 * `largo_kw` es la longitud de la palabra clave (5 o 6) y `negar` indica si
 * la condición se invierte. Guarda el estado del bloque en la pila.
 *
 * Importante: `padre` se calcula con ACTIVO *antes* de apilar. Así, un
 * #ifdef que aparece dentro de una rama inactiva queda también inactivo. */
static void dir_cond(const char *linea, int largo_kw, int negar) {
    const char *p = salta_blancos(linea);
    p = salta_blancos(p + 1);
    p += largo_kw;
    p = salta_blancos(p);
    char nombre[128];
    if (!lee_nombre(p, nombre, sizeof nombre)) {
        errorf("falta el nombre en #ifdef/#ifndef");
        return;
    }
    int existe = macro_buscar(nombre) != NULL;
    if (ncond >= MAX_COND) {
        errorf("demasiados bloques condicionales anidados");
        return;
    }
    cond[ncond].padre = ACTIVO;
    cond[ncond].rama = negar ? !existe : existe;
    cond[ncond].visto_else = 0;
    cond[ncond].linea = pila[tope].linea;
    ncond++;
}

/* #else: invierte la rama del bloque de cima. Solo una vez por bloque. */
static void dir_else(void) {
    if (ncond == 0) {
        errorf("#else sin #if");
        return;
    }
    if (cond[ncond - 1].visto_else) {
        errorf("#else repetido");
        return;
    }
    cond[ncond - 1].visto_else = 1;
    cond[ncond - 1].rama = !cond[ncond - 1].rama;
}

/* #endif: cierra el bloque de cima. */
static void dir_endif(void) {
    if (ncond == 0) {
        errorf("#endif sin #if");
        return;
    }
    ncond--;
}

/* #error mensaje: reporta el texto que sigue a la palabra clave.
 * Si el bloque está inactivo, se ignora (igual que en C). */
static void dir_error(const char *linea) {
    if (!ACTIVO)
        return;
    const char *p = salta_blancos(linea);
    p = salta_blancos(p + 1);
    p += 5;                            /* "error" */
    char *msg = recortar(p, p + strlen(p));
    errorf("%s", msg ? msg : "");
    free(msg);
}

/* ======================================================================
 * EXPANSIÓN DE MACROS
 * ==================================================================== */

/* Maneja un identificador suelto.
 * Si es macro objeto y no está activa, apila su cuerpo; si no, lo emite. */
static void identificador(const char *nombre) {
    if (!ACTIVO)
        return;
    Macro *m = macro_buscar(nombre);
    if (!m || m->nparams >= 0 || activa(nombre)) {
        salida(yytext);
        return;
    }
    expandir(m->cuerpo, m->nombre);
}

/* Maneja "NOMBRE(" (posible llamada a macro con parámetros).
 * `texto` es el lexema completo y `largo` la longitud del nombre.
 *
 * Casos:
 *   - No es macro o está activa: se emite tal cual.
 *   - Es macro objeto seguida de '(': se expande el cuerpo y se reinyecta
 *     el paréntesis (y lo que siga en el lexema).
 *   - Es macro con parámetros: se leen los argumentos del flujo, se separan,
 *     se sustituyen en el cuerpo y se apila el resultado. */
static void llamada(const char *texto, size_t largo) {
    if (!ACTIVO)
        return;
    char nombre[128];
    size_t n = largo < sizeof nombre - 1 ? largo : sizeof nombre - 1;
    memcpy(nombre, texto, n);
    nombre[n] = 0;

    Macro *m = macro_buscar(nombre);
    if (!m || activa(nombre)) {
        salida(yytext);
        return;
    }
    if (m->nparams < 0) {
        /* macro objeto seguida de '(': se expande y se reinyecta el paréntesis */
        const char *cola = texto + largo;
        size_t cap = strlen(m->cuerpo) + strlen(cola) + 1;
        char *todo = malloc(cap);
        if (!todo) {
            errorf("sin memoria");
            return;
        }
        snprintf(todo, cap, "%s%s", m->cuerpo, cola);
        expandir(todo, m->nombre);
        free(todo);
        return;
    }

    /* Macro con parámetros: el resto de la llamada se lee directamente del
     * flujo con input(), porque los argumentos pueden ocupar varias líneas. */
    char args_texto[PP_MAX_TEXTO];
    if (leer_argumentos(args_texto, sizeof args_texto) < 0)
        return;
    char *args[PP_MAX_PARAMS];
    int nargs = separar_args(args_texto, args, PP_MAX_PARAMS);
    if (nargs < 0) {
        errorf("demasiados argumentos en %s", nombre);
        return;
    }
    if (nargs != m->nparams) {
        errorf("%s espera %d argumento(s) y recibió %d", nombre, m->nparams, nargs);
        return;
    }
    char *res = sustituir(m, args, nargs);
    if (!res) {
        errorf("sin memoria al expandir %s", nombre);
        return;
    }
    expandir(res, m->nombre);
    free(res);
}

/* Lee del flujo actual el texto entre paréntesis de una llamada.
 * El '(' inicial ya lo consumió la regla FLEX, por eso prof empieza en 1.
 * Respeta paréntesis anidados y cadenas (con escapes) para no cortar en una
 * coma o ')' que pertenezca a un argumento. Cuenta las líneas consumidas.
 * Devuelve 0, o -1 si falta el ')' o el texto excede el buffer. */
static int leer_argumentos(char *buf, size_t max) {
    int prof = 1, i = 0, c, en_cad = 0, esc = 0;
    while ((c = input()) != 0 && c != EOF) {
        if (c == '\n' && tope >= 0)
            pila[tope].linea++;
        if ((size_t)i + 2 >= max) {
            errorf("argumentos demasiado largos");
            return -1;
        }
        if (en_cad) {
            buf[i++] = (char)c;
            if (esc)
                esc = 0;
            else if (c == '\\')
                esc = 1;
            else if (c == '"')
                en_cad = 0;
            continue;
        }
        if (c == '"') {
            en_cad = 1;
            buf[i++] = (char)c;
            continue;
        }
        if (c == '(') {
            prof++;
        } else if (c == ')') {
            if (--prof == 0) {       /* paréntesis de cierre de la llamada */
                buf[i] = 0;
                return 0;
            }
        }
        buf[i++] = (char)c;
    }
    errorf("falta ')' en la llamada a la macro");
    return -1;
}

/* Divide `texto` por comas de nivel 1 (ignora las que están dentro de
 * paréntesis o de cadenas) y recorta cada argumento. Devuelve el número de
 * argumentos, 0 si la lista está vacía, o -1 si hay demasiados/sin memoria. */
static int separar_args(char *texto, char **args, int max) {
    char *p = texto;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')
        p++;
    if (!*p)
        return 0;

    int n = 0, prof = 0, en_cad = 0, esc = 0;
    char *ini = texto;
    for (p = texto;; p++) {
        char c = *p;
        if (en_cad) {
            if (esc)
                esc = 0;
            else if (c == '\\')
                esc = 1;
            else if (c == '"')
                en_cad = 0;
            continue;
        }
        if (c == '"') {
            en_cad = 1;
            continue;
        }
        if (c == '(') {
            prof++;
        } else if (c == ')' && prof > 0) {
            prof--;
        } else if ((c == ',' && prof == 0) || c == 0) {
            if (n >= max)
                return -1;
            args[n] = recortar(ini, p);
            if (!args[n])
                return -1;
            n++;
            ini = p + 1;
            if (c == 0)
                break;
        }
    }
    return n;
}

/* Construye el cuerpo de la macro reemplazando cada parámetro formal por su
 * argumento. Recorre el cuerpo identificador a identificador, de modo que
 * solo sustituye coincidencias completas (no subcadenas).
 *
 * Los argumentos se insertan sin pre-expandir: el texto resultante se
 * reescanea como un buffer nuevo y allí se expanden las macros que contenga.
 * El buffer crece con realloc si el cuerpo sustituido es más largo. */
static char *sustituir(const Macro *m, char **args, int nargs) {
    size_t cap = strlen(m->cuerpo) + 32, len = 0;
    char *res = malloc(cap);
    if (!res)
        return NULL;
    for (const char *p = m->cuerpo; *p;) {
        size_t n;
        const char *txt = p;
        int k = -1;
        if (isalpha((unsigned char)*p) || *p == '_') {
            const char *q = p;
            while (isalnum((unsigned char)*q) || *q == '_')
                q++;
            for (int i = 0; i < nargs && i < m->nparams; i++)
                if (strlen(m->params[i]) == (size_t)(q - p)
                    && strncmp(m->params[i], p, (size_t)(q - p)) == 0) {
                    k = i;
                    break;
                }
            n = (size_t)(q - p);
            if (k >= 0) {
                txt = args[k];
                n = strlen(args[k]);
            }
            p = q;
        } else {
            n = 1;
            p++;
        }
        if (len + n + 1 > cap) {
            cap = (len + n + 1) * 2;
            char *nuevo = realloc(res, cap);
            if (!nuevo) {
                free(res);
                return NULL;
            }
            res = nuevo;
        }
        memcpy(res + len, txt, n);
        len += n;
    }
    res[len] = 0;
    return res;
}

/* Devuelve una copia de [ini, fin) sin blancos en los extremos. */
static char *recortar(const char *ini, const char *fin) {
    while (ini < fin && isspace((unsigned char)*ini))
        ini++;
    while (fin > ini && isspace((unsigned char)fin[-1]))
        fin--;
    size_t n = (size_t)(fin - ini);
    char *s = malloc(n + 1);
    if (!s)
        return NULL;
    memcpy(s, ini, n);
    s[n] = 0;
    return s;
}

/* Elimina las secuencias "\<salto>" (continuación de línea) y los blancos
 * finales. Se usa para unir el cuerpo de un #define multilínea. */
static char *sin_continuaciones(const char *s) {
    size_t n = strlen(s), len = 0;
    char *r = malloc(n + 1);
    if (!r)
        return NULL;
    for (size_t i = 0; i < n; i++) {
        if (s[i] == '\\' && s[i + 1] == '\n') {
            i++;
            continue;
        }
        if (s[i] == '\\' && s[i + 1] == '\r' && s[i + 2] == '\n') {
            i += 2;
            continue;
        }
        r[len++] = s[i];
    }
    while (len && isspace((unsigned char)r[len - 1]))
        len--;
    r[len] = 0;
    return r;
}

/* ======================================================================
 * ARRANQUE (llamado desde main.c)
 * ==================================================================== */

/* Registra un directorio -I (máximo MAX_RUTAS). */
void pp_agregar_ruta(const char *dir) {
    if (nrutas < MAX_RUTAS)
        rutas[nrutas++] = strdup(dir);
}

/* Define una macro desde la línea de comandos.
 * Acepta "NOMBRE" (cuerpo "1") o "NOMBRE=valor". */
int pp_definir_cli(const char *definicion) {
    char *copia = strdup(definicion);
    if (!copia)
        return 0;
    char *igual = strchr(copia, '=');
    if (igual)
        *igual++ = 0;
    int r = macro_definir(copia, NULL, -1, igual ? igual : "1");
    free(copia);
    return r >= 0;
}

/* Abre el archivo de entrada, crea su buffer y lo apila como primer frame. */
int pp_iniciar(const char *ruta) {
    FILE *f = fopen(ruta, "r");
    if (!f) {
        fprintf(stderr, "pp: no se puede abrir \"%s\"\n", ruta);
        pp_fallos++;
        return 0;
    }
    struct yy_buffer_state *b = yy_create_buffer(f, YY_BUF_SIZE);
    empujar(b, F_ARCHIVO, strdup(ruta), dir_de(ruta), NULL, f, 1);
    anidados++;
    marca();
    return 1;
}
