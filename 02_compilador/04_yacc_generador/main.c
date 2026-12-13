#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tabla_simbolos.h"
#include "ast.h"
#include "semantico.h"
#include "generador.h"
#include "y.tab.h"

extern FILE *yyin;
extern int yyparse(void);
extern int total_errores;
extern ASTNode *raiz_ast;

static void derivar_ruta_asm(const char *src, char *dst, size_t cap) {
    const char *dot = strrchr(src, '.');
    size_t len = dot ? (size_t)(dot - src) : strlen(src);
    if (len + 5 > cap) len = cap - 5;
    memcpy(dst, src, len);
    memcpy(dst + len, ".asm", 5);
}

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Uso: %s <archivo_fuente.dx> [archivo_salida.asm] [--tabla]\n", argv[0]);
        return 1;
    }

    const char *ruta_entrada = argv[1];
    char ruta_salida[512];
    bool mostrar_tabla = false;

    if (argc >= 3 && argv[2][0] != '-') {
        snprintf(ruta_salida, sizeof(ruta_salida), "%s", argv[2]);
    } else {
        derivar_ruta_asm(ruta_entrada, ruta_salida, sizeof(ruta_salida));
    }
    for (int i = 2; i < argc; i++) {
        if (strcmp(argv[i], "--tabla") == 0) mostrar_tabla = true;
    }

    FILE *f = fopen(ruta_entrada, "r");
    if (!f) {
        perror("Error al abrir el archivo fuente .dx");
        return 1;
    }

    yyin = f;
    inicializar_tabla_simbolos();

    fprintf(stderr, "====================================================\n");
    fprintf(stderr, "   COMPILADOR DUOXC - TALLERES #02/#03 (YACC / BISON)\n");
    fprintf(stderr, "====================================================\n");
    fprintf(stderr, "[+] Fuente: %s\n", ruta_entrada);

    int res = yyparse();
    fclose(f);

    if (res != 0 || total_errores > 0 || !raiz_ast) {
        fprintf(stderr, "[FALLO] Errores lexicos/sintacticos detectados: %d\n",
                total_errores + (res != 0 ? 1 : 0));
        destruir_tabla_simbolos();
        return 1;
    }

    EstadoSemantico estado;
    semantico_analizar(raiz_ast, &estado);

    if (mostrar_tabla) {
        imprimir_tabla_simbolos(stderr);
    }

    if (estado.errores > 0) {
        fprintf(stderr, "[FALLO] Errores semanticos detectados: %d\n", estado.errores);
        ast_free(raiz_ast);
        destruir_tabla_simbolos();
        return 2;
    }

    FILE *out = (strcmp(ruta_salida, "-") == 0) ? stdout : fopen(ruta_salida, "w");
    if (!out) {
        perror("Error al crear el archivo de salida .asm");
        ast_free(raiz_ast);
        destruir_tabla_simbolos();
        return 1;
    }

    generar_codigo_duox(raiz_ast, &estado, out);
    if (out != stdout) fclose(out);

    fprintf(stderr, "[EXITO] Ensamblador DUOX generado en: %s\n", ruta_salida);
    ast_free(raiz_ast);
    destruir_tabla_simbolos();
    return 0;
}
