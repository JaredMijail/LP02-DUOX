; Programa mínimo para las pruebas automáticas del FPU:
; el script de pruebas escribe FA, FB y OPV en memoria, ejecuta y lee FR.
#include <macros>
#include <fpu>            ; biblioteca precompilada: el código del FPU va después del programa
    FPU_INSTALL
    LOAD OPV
    INT
    HALT
.VAR OPV
