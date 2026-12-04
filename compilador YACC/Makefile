# ==============================================================================
# MAKEFILE - COMPILADOR DUOXC (TALLER #02 - SINTÁCTICO, SEMÁNTICO Y GENERADOR)
# Arquitectura Target: DUOX / DUOS Stack Machine (64-bit)
# ==============================================================================

CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -g
FLEX = flex
BISON = bison -d -v

TARGET = duoxc_compiler
OBJS = y.tab.o lex.yy.o tabla_simbolos.o main.o

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $(OBJS)
	@echo "===================================================="
	@echo " Compilador DUOXC listo: ./$(TARGET)"
	@echo "===================================================="

y.tab.c y.tab.h: duoxc.y
	$(BISON) duoxc.y

lex.yy.c: duoxc.l y.tab.h
	$(FLEX) duoxc.l

tabla_simbolos.o: tabla_simbolos.c tabla_simbolos.h
	$(CC) $(CFLAGS) -c tabla_simbolos.c

y.tab.o: y.tab.c tabla_simbolos.h
	$(CC) $(CFLAGS) -c y.tab.c

lex.yy.o: lex.yy.c y.tab.h tabla_simbolos.h
	$(CC) $(CFLAGS) -c lex.yy.c

main.o: main.c y.tab.h tabla_simbolos.h
	$(CC) $(CFLAGS) -c main.c

clean:
	rm -f $(OBJS) $(TARGET) lex.yy.c y.tab.c y.tab.h y.output *.asm
	@echo "Limpieza completada."

test: $(TARGET)
	./$(TARGET) test_programa.dx salida.asm

.PHONY: all clean test
