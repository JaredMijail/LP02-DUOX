# Makefile - compilación del preprocesador DUOS (FLEX + C).
#
# Flujo:
#   src/pp.l  --flex-->  build/lex.yy.c  --cc-->  pp
#   src/macros.c y src/main.c se compilan junto con el código generado.

# Herramientas y opciones. CC/CFLAGS se pueden sobrescribir desde el entorno:
#   make CC=clang CFLAGS="-std=c99 -g"
CC      ?= cc
CFLAGS  ?= -std=gnu11 -O2 -Wall -Wextra

# Ejecutable final.
BIN      = pp
# Directorio de artefactos intermedios.
BUILD    = build
# Código C generado por FLEX.
GEN      = $(BUILD)/lex.yy.c
# Fuentes C que complementan al lexer.
OBJETOS  = src/macros.c src/main.c

all: $(BIN)

# Crea el directorio de build una sola vez (target de orden con |).
$(BUILD):
	mkdir -p $(BUILD)

# Regenera el lexer si cambian la especificación o la interfaz común.
$(GEN): src/pp.l src/pp.h | $(BUILD)
	flex -o $@ $<

# Enlaza el lexer generado con la tabla de macros y la CLI.
# -Isrc permite que lex.yy.c encuentre "pp.h".
$(BIN): $(GEN) $(OBJETOS) src/pp.h
	$(CC) $(CFLAGS) -Isrc -o $@ $(GEN) $(OBJETOS)

# Ejecuta la batería de pruebas (requiere python3 y el ejecutable pp).
test: $(BIN)
	python3 pruebas/ejecutar.py

clean:
	rm -rf $(BUILD) $(BIN)

.PHONY: all test clean
