# ==============================================================================
# MAKEFILE - COMPILADOR DUOXC (TALLER #02 - SINTACTICO, SEMANTICO Y GENERADOR)
# Arquitectura Target: DUOX / DUOS Stack Machine (64-bit)
# ==============================================================================

CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -g -D_POSIX_C_SOURCE=200809L
FLEX = flex
BISON = bison -d -v

TARGET = duoxc_compiler
OBJS = y.tab.o lex.yy.o tabla_simbolos.o ast.o semantico.o generador.o main.o

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $(OBJS)
	@echo "Compilador DUOXC listo: ./$(TARGET)"

y.tab.c y.tab.h: duoxc.y
	$(BISON) -o y.tab.c duoxc.y

lex.yy.c: duoxc.l y.tab.h
	$(FLEX) -o lex.yy.c duoxc.l

tabla_simbolos.o: tabla_simbolos.c tabla_simbolos.h
	$(CC) $(CFLAGS) -c tabla_simbolos.c

ast.o: ast.c ast.h tabla_simbolos.h
	$(CC) $(CFLAGS) -c ast.c

semantico.o: semantico.c semantico.h ast.h tabla_simbolos.h
	$(CC) $(CFLAGS) -c semantico.c

generador.o: generador.c generador.h ast.h semantico.h tabla_simbolos.h
	$(CC) $(CFLAGS) -c generador.c

y.tab.o: y.tab.c tabla_simbolos.h ast.h
	$(CC) $(CFLAGS) -c y.tab.c

lex.yy.o: lex.yy.c y.tab.h tabla_simbolos.h ast.h
	$(CC) $(CFLAGS) -c lex.yy.c

main.o: main.c y.tab.h tabla_simbolos.h ast.h semantico.h generador.h
	$(CC) $(CFLAGS) -c main.c

clean:
	rm -f $(OBJS) $(TARGET) lex.yy.c y.tab.c y.tab.h y.output pruebas/*.asm

test: $(TARGET)
	./$(TARGET) pruebas/prueba1_euclides.dx pruebas/salida_euclides.asm
	./$(TARGET) pruebas/prueba2_factorial_recursivo.dx pruebas/salida_factorial.asm
	./$(TARGET) pruebas/prueba3_punto_flotante_fpu.dx pruebas/salida_fpu.asm
	./$(TARGET) pruebas/prueba4_estructuras_tda.dx pruebas/salida_tda.asm
	./$(TARGET) pruebas/prueba5_arreglos_matrices.dx pruebas/salida_arreglos.asm
	./$(TARGET) pruebas/prueba6_memoria_dinamica.dx pruebas/salida_memoria.asm

.PHONY: all clean test
