# Makefile - Tarea 33: libreria DUOXDS
#
#   make pp            compila el preprocesador del repositorio
#   make humo          prueba minima de la libreria
#   make experimentos  ejecuta los 14 casos y verifica contra Python
#   make pdf           genera el documento de codigo, el completo y los PDF
#   make todo          pp + experimentos + pdf
#   make limpiar       borra artefactos generados

PYTHON ?= python3
PP     := ../preprocesador/pp

.PHONY: todo pp humo experimentos pdf limpiar

todo: pp experimentos pdf

pp:
	$(MAKE) -C ../preprocesador

humo: pp
	$(PYTHON) scripts/correr.py src/apps/humo.asm --nombre humo

experimentos: pp
	$(PYTHON) scripts/experimentos.py

pdf:
	$(PYTHON) scripts/generar_documentos.py

limpiar:
	rm -rf build/experimentos build/*.asm build/*.hex build/*.lst
	rm -rf ../src/lp02_duox/bin/humo.* ../src/lp02_duox/bin/prueba_mezclas8.*
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
