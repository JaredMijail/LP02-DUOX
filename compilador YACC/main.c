#include <stdio.h>
#include <stdlib.h>
#include "tabla_simbolos.h"
#include "y.tab.h"

extern FILE *yyin;
extern int yyparse(void);
extern int total_errores;

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Uso: %s <archivo_fuente.dx> [archivo_salida.asm]\n", argv[0]);
        return 1;
    }

    FILE *f = fopen(argv[1], "r");
    if (!f) {
        perror("Error al abrir el archivo de entrada .dx");
        return 1;
    }

    yyin = f;
    inicializar_tabla_simbolos();

    printf("====================================================\n");
    printf("   COMPILADOR DUOXC - TALLER #02 (YACC / BISON)\n");
    printf("====================================================\n");
    printf("[+] Archivo fuente: %s\n", argv[1]);
    printf("[+] Iniciando análisis sintáctico, semántico y generación de código...\n\n");

    int res = yyparse();
    fclose(f);

    if (res == 0 && total_errores == 0) {
        printf("\n[ÉXITO] La compilación finalizó sin errores.\n");
        printf("[+] Código ejecutable generado para la arquitectura de pila DUOX.\n");
        return 0;
    } else {
        fprintf(stderr, "\n[FALLO] La compilación finalizó con %d errores.\n", total_errores + (res != 0 ? 1 : 0));
        return 1;
    }
}
