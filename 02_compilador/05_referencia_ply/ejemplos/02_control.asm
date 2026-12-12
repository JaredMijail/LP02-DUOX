; ======================================================================
;  Código DUOX generado por duoxc a partir de 02_control.asm
;  Modelo: marcos de activación en pila de software (dx_FP, dx_SPS),
;  acceso indirecto con LOAD_OFF/STORE_OFF (BP = 0xFFFF), FPU IEEE 754.
; ======================================================================
dx_inicio:
    PUSH dx_fin_programa
    STORE dx_SPS    ; pila de marcos: desde el final del programa
    STORE dx_FP
    PUSH 61440
    STORE dx_HEAP    ; montículo: crece hacia abajo
    PUSH 0
    STORE dx_LIBRE
    STORE dx_PROF
    CALL dx_f_main
    HALT

; ----------------------------------------------------------------------
;  func factorial(n@8)   línea 7
; ----------------------------------------------------------------------
;  marco en la pila de marcos (recursiva)
dx_f_factorial:
    LOAD dx_FP
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_SPS    ; marco[0] <- FP del llamador
    STORE dx_FP
    PUSH dx_fs_factorial
    ADD
    STORE dx_SPS    ; SPS <- FP + tamaño del marco
    LOAD dx_HEAP
    SUB    ; SPS - HEAP
    JLT dx_ok1
    PUSH 7
    STORE dx_ERRL
    JMP dx_err_pila
dx_ok1:
    LOAD dx_PROF
    PUSH 1
    ADD
    STORE dx_PROF
    PUSH 400
    SUB
    JLT dx_ok2
    PUSH 7
    STORE dx_ERRL
    JMP dx_err_pila
dx_ok2:
; ---- 8: if n <= 1 do
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    JGT dx_elif4
; ---- 9: return 1;
    PUSH 1
    STORE dx_RV
    JMP dx_fin_factorial
    JMP dx_fi3
dx_elif4:
dx_fi3:
; ---- 11: return n * factorial(n - 1);
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_FP
    PUSH 65519    ; FP+16 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65519    ; FP+16 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_factorial
    LOAD dx_RV
    STORE dx_R2
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD_OFF
    STORE dx_R1
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    LOAD dx_R1
    MUL
    STORE dx_RV
    JMP dx_fin_factorial
dx_fin_factorial:
    LOAD dx_FP
    STORE dx_SPS    ; libera el marco
    LOAD dx_FP
    PUSH 65535    ; FP+0 - BP
    SUB
    LOAD_OFF
    STORE dx_FP    ; restaura el FP del llamador
    LOAD dx_PROF
    PUSH 1
    SUB
    STORE dx_PROF
    RET
.EQU dx_fs_factorial, 32    ; marco: 2 palabras + 2 temporales

; ----------------------------------------------------------------------
;  func fibonacci(n@8)   línea 14
; ----------------------------------------------------------------------
;  marco ESTÁTICO en dx_m_fibonacci (no es recursiva)
dx_f_fibonacci:
; ---- 15: int a = 0;
    PUSH 0
    STORE dx_m_fibonacci+16
; ---- 16: int b = 1;
    PUSH 1
    STORE dx_m_fibonacci+24
; ---- 17: for i in range(n) do
    PUSH 0
    STORE dx_m_fibonacci+40
    LOAD dx_m_fibonacci+8
    STORE dx_m_fibonacci+48
dx_for5:
    LOAD dx_m_fibonacci+40
    LOAD dx_m_fibonacci+48
    SUB
    JLT dx_c8    ; i < fin
    JMP dx_done7
dx_c8:
    LOAD dx_m_fibonacci+40
    STORE dx_m_fibonacci+32
; ---- 18: int t = a + b;
    LOAD dx_m_fibonacci+16
    LOAD dx_m_fibonacci+24
    ADD
    STORE dx_m_fibonacci+56
; ---- 19: a = b;
    LOAD dx_m_fibonacci+24
    STORE dx_m_fibonacci+16
; ---- 20: b = t;
    LOAD dx_m_fibonacci+56
    STORE dx_m_fibonacci+24
dx_sig6:
    LOAD dx_m_fibonacci+40
    PUSH 1
    ADD
    STORE dx_m_fibonacci+40
    JMP dx_for5
dx_done7:
; ---- 22: return a;
    LOAD dx_m_fibonacci+16
    STORE dx_RV
    JMP dx_fin_fibonacci
dx_fin_fibonacci:
    RET

; ----------------------------------------------------------------------
;  func mcd(a@8, b@16)   línea 25
; ----------------------------------------------------------------------
;  marco ESTÁTICO en dx_m_mcd (no es recursiva)
dx_f_mcd:
; ---- 26: while b != 0 do
dx_while9:
    LOAD dx_m_mcd+16
    PUSH 0
    SUB
    JZ dx_done10
; ---- 27: int r = a % b;
    LOAD dx_m_mcd+8
    STORE dx_A
    LOAD dx_m_mcd+16
    STORE dx_B
    PUSH 27
    STORE dx_ERRL
    CALL dx_rt_mods
    LOAD dx_RT
    STORE dx_m_mcd+24
; ---- 28: a = b;
    LOAD dx_m_mcd+16
    STORE dx_m_mcd+8
; ---- 29: b = r;
    LOAD dx_m_mcd+24
    STORE dx_m_mcd+16
    JMP dx_while9
dx_done10:
; ---- 31: return a;
    LOAD dx_m_mcd+8
    STORE dx_RV
    JMP dx_fin_mcd
dx_fin_mcd:
    RET

; ----------------------------------------------------------------------
;  func ackermann(m@8, n@16)   línea 34
; ----------------------------------------------------------------------
;  marco en la pila de marcos (recursiva)
dx_f_ackermann:
    LOAD dx_FP
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_SPS    ; marco[0] <- FP del llamador
    STORE dx_FP
    PUSH dx_fs_ackermann
    ADD
    STORE dx_SPS    ; SPS <- FP + tamaño del marco
    LOAD dx_HEAP
    SUB    ; SPS - HEAP
    JLT dx_ok11
    PUSH 34
    STORE dx_ERRL
    JMP dx_err_pila
dx_ok11:
    LOAD dx_PROF
    PUSH 1
    ADD
    STORE dx_PROF
    PUSH 400
    SUB
    JLT dx_ok12
    PUSH 34
    STORE dx_ERRL
    JMP dx_err_pila
dx_ok12:
; ---- 35: if m == 0 do
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    PUSH 0
    SUB
    JNZ dx_elif14
; ---- 36: return n + 1;
    LOAD dx_FP
    PUSH 65519    ; FP+16 - BP
    SUB
    LOAD_OFF
    PUSH 1
    ADD
    STORE dx_RV
    JMP dx_fin_ackermann
    JMP dx_fi13
dx_elif14:
    LOAD dx_FP
    PUSH 65519    ; FP+16 - BP
    SUB
    LOAD_OFF
    PUSH 0
    SUB
    JNZ dx_elif15
; ---- 38: return ackermann(m - 1, 1);
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 1
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65519
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_ackermann
    LOAD dx_RV
    STORE dx_RV
    JMP dx_fin_ackermann
    JMP dx_fi13
dx_elif15:
; ---- 40: return ackermann(m - 1, ackermann(m, n - 1));
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65511    ; FP+24 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_FP
    PUSH 65503    ; FP+32 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65519    ; FP+16 - BP
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_FP
    PUSH 65495    ; FP+40 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65527    ; FP+8 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65495    ; FP+40 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65519
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_ackermann
    LOAD dx_RV
    STORE dx_R2
    LOAD dx_FP
    PUSH 65487    ; FP+48 - BP
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65503    ; FP+32 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 65487    ; FP+48 - BP
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65519
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_ackermann
    LOAD dx_RV
    STORE dx_RV
    JMP dx_fin_ackermann
dx_fi13:
dx_fin_ackermann:
    LOAD dx_FP
    STORE dx_SPS    ; libera el marco
    LOAD dx_FP
    PUSH 65535    ; FP+0 - BP
    SUB
    LOAD_OFF
    STORE dx_FP    ; restaura el FP del llamador
    LOAD dx_PROF
    PUSH 1
    SUB
    STORE dx_PROF
    RET
.EQU dx_fs_ackermann, 56    ; marco: 3 palabras + 4 temporales

; ----------------------------------------------------------------------
;  func es_primo(n@8)   línea 44
; ----------------------------------------------------------------------
;  marco ESTÁTICO en dx_m_es_primo (no es recursiva)
dx_f_es_primo:
; ---- 45: if n < 2 do return false; fi
    LOAD dx_m_es_primo+8
    PUSH 2
    SUB
    JGT dx_elif17
    JZ dx_elif17
    PUSH 0
    STORE dx_RV
    JMP dx_fin_es_primo
    JMP dx_fi16
dx_elif17:
dx_fi16:
; ---- 46: int d = 2;
    PUSH 2
    STORE dx_m_es_primo+16
; ---- 47: while d * d <= n do
dx_while18:
    LOAD dx_m_es_primo+16
    LOAD dx_m_es_primo+16
    MUL
    STORE dx_m_es_primo+24
    LOAD dx_m_es_primo+24
    LOAD dx_m_es_primo+8
    SUB
    JGT dx_done19
; ---- 48: if n % d == 0 do
    LOAD dx_m_es_primo+8
    STORE dx_A
    LOAD dx_m_es_primo+16
    STORE dx_B
    PUSH 48
    STORE dx_ERRL
    CALL dx_rt_mods
    LOAD dx_RT
    STORE dx_m_es_primo+24
    LOAD dx_m_es_primo+24
    PUSH 0
    SUB
    JNZ dx_elif21
; ---- 49: return false;
    PUSH 0
    STORE dx_RV
    JMP dx_fin_es_primo
    JMP dx_fi20
dx_elif21:
dx_fi20:
; ---- 51: d += 1;
    LOAD dx_m_es_primo+16
    PUSH 1
    ADD
    STORE dx_m_es_primo+16
    JMP dx_while18
dx_done19:
; ---- 53: return true;
    PUSH 1
    STORE dx_RV
    JMP dx_fin_es_primo
dx_fin_es_primo:
    RET

; ----------------------------------------------------------------------
;  proc clasificar(n@8)   línea 56
; ----------------------------------------------------------------------
;  marco ESTÁTICO en dx_m_clasificar (no es recursiva)
dx_f_clasificar:
; ---- 57: print(n, " es ");
    LOAD dx_m_clasificar+8
    STORE dx_A
    CALL dx_rt_print_int
    PUSH dx_str_0
    STORE dx_A
    CALL dx_rt_print_str
; ---- 58: if n < 0 do
    LOAD dx_m_clasificar+8
    PUSH 0
    SUB
    JGT dx_elif23
    JZ dx_elif23
; ---- 59: println("negativo");
    PUSH dx_str_1
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 10
    OUT
    JMP dx_fi22
dx_elif23:
    LOAD dx_m_clasificar+8
    PUSH 0
    SUB
    JNZ dx_elif24
; ---- 61: println("cero");
    PUSH dx_str_2
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 10
    OUT
    JMP dx_fi22
dx_elif24:
    LOAD dx_m_clasificar+8
    STORE dx_A
    PUSH 2
    STORE dx_B
    PUSH 62
    STORE dx_ERRL
    CALL dx_rt_mods
    LOAD dx_RT
    STORE dx_m_clasificar+16
    LOAD dx_m_clasificar+16
    PUSH 0
    SUB
    JNZ dx_elif25
; ---- 63: println("positivo par");
    PUSH dx_str_3
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 10
    OUT
    JMP dx_fi22
dx_elif25:
; ---- 65: println("positivo impar");
    PUSH dx_str_4
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 10
    OUT
dx_fi22:
dx_fin_clasificar:
    RET

; ----------------------------------------------------------------------
;  proc main()   línea 69
; ----------------------------------------------------------------------
;  marco ESTÁTICO en dx_m_main (no es recursiva)
dx_f_main:
; ---- 70: print("factorial: ");
    PUSH dx_str_5
    STORE dx_A
    CALL dx_rt_print_str
; ---- 71: for i in range(0, 11) do
    PUSH 0
    STORE dx_m_main+16
    PUSH 11
    STORE dx_m_main+24
dx_for26:
    LOAD dx_m_main+16
    LOAD dx_m_main+24
    SUB
    JLT dx_c29    ; i < fin
    JMP dx_done28
dx_c29:
    LOAD dx_m_main+16
    STORE dx_m_main+8
; ---- 72: print(factorial(i), " ");
    LOAD dx_m_main+8
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_factorial
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 32    ; ' '
    OUT
dx_sig27:
    LOAD dx_m_main+16
    PUSH 1
    ADD
    STORE dx_m_main+16
    JMP dx_for26
dx_done28:
; ---- 74: println();
    PUSH 10
    OUT
; ---- 76: print("fibonacci: ");
    PUSH dx_str_7
    STORE dx_A
    CALL dx_rt_print_str
; ---- 77: for i in range(15) do
    PUSH 0
    STORE dx_m_main+40
    PUSH 15
    STORE dx_m_main+48
dx_for30:
    LOAD dx_m_main+40
    LOAD dx_m_main+48
    SUB
    JLT dx_c33    ; i < fin
    JMP dx_done32
dx_c33:
    LOAD dx_m_main+40
    STORE dx_m_main+32
; ---- 78: print(fibonacci(i), " ");
    LOAD dx_m_main+32
    STORE dx_m_fibonacci+8
    CALL dx_f_fibonacci
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 32    ; ' '
    OUT
dx_sig31:
    LOAD dx_m_main+40
    PUSH 1
    ADD
    STORE dx_m_main+40
    JMP dx_for30
dx_done32:
; ---- 80: println();
    PUSH 10
    OUT
; ---- 81: println("fibonacci(90) = ", fibonacci(90));
    PUSH dx_str_8
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 90
    STORE dx_m_fibonacci+8
    CALL dx_f_fibonacci
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 10
    OUT
; ---- 83: println("mcd(1071, 462) = ", mcd(1071, 462));
    PUSH dx_str_9
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 1071
    STORE dx_m_mcd+8
    PUSH 462
    STORE dx_m_mcd+16
    CALL dx_f_mcd
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 10
    OUT
; ---- 84: println("ackermann(2, 3) = ", ackermann(2, 3));
    PUSH dx_str_10
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 2
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65527
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 3
    STORE dx_R2
    LOAD dx_SPS
    PUSH 65519
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_ackermann
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 10
    OUT
; ---- 87: print("primos: ");
    PUSH dx_str_11
    STORE dx_A
    CALL dx_rt_print_str
; ---- 88: int n = 0;
    PUSH 0
    STORE dx_m_main+56
; ---- 89: while true do
dx_while34:
; ---- 90: n += 1;
    LOAD dx_m_main+56
    PUSH 1
    ADD
    STORE dx_m_main+56
; ---- 91: if n >= 60 do
    LOAD dx_m_main+56
    PUSH 60
    SUB
    JLT dx_elif37
; ---- 92: break;
    JMP dx_done35    ; break
    JMP dx_fi36
dx_elif37:
dx_fi36:
; ---- 94: if not es_primo(n) do
    LOAD dx_m_main+56
    STORE dx_m_es_primo+8
    CALL dx_f_es_primo
    LOAD dx_RV
    STORE dx_m_main+88
    LOAD dx_m_main+88
    PUSH 0
    SUB
    JNZ dx_elif39
; ---- 95: continue;
    JMP dx_while34    ; continue
    JMP dx_fi38
dx_elif39:
dx_fi38:
; ---- 97: print(n, " ");
    LOAD dx_m_main+56
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 32    ; ' '
    OUT
    JMP dx_while34
dx_done35:
; ---- 99: println();
    PUSH 10
    OUT
; ---- 102: print("cuenta regresiva: ");
    PUSH dx_str_12
    STORE dx_A
    CALL dx_rt_print_str
; ---- 103: for k in range(10, 0, -2) do
    PUSH 10
    STORE dx_m_main+72
    PUSH 0
    STORE dx_m_main+80
dx_for40:
    LOAD dx_m_main+72
    LOAD dx_m_main+80
    SUB
    JGT dx_c43    ; i > fin
    JMP dx_done42
dx_c43:
    LOAD dx_m_main+72
    STORE dx_m_main+64
; ---- 104: print(k, " ");
    LOAD dx_m_main+64
    STORE dx_A
    CALL dx_rt_print_int
    PUSH 32    ; ' '
    OUT
dx_sig41:
    LOAD dx_m_main+72
    PUSH 18446744073709551614
    ADD
    STORE dx_m_main+72
    JMP dx_for40
dx_done42:
; ---- 106: println("despegue");
    PUSH dx_str_13
    STORE dx_A
    CALL dx_rt_print_str
    PUSH 10
    OUT
; ---- 108: clasificar(-7);
    PUSH 18446744073709551609
    STORE dx_m_clasificar+8
    CALL dx_f_clasificar
; ---- 109: clasificar(0);
    PUSH 0
    STORE dx_m_clasificar+8
    CALL dx_f_clasificar
; ---- 110: clasificar(42);
    PUSH 42
    STORE dx_m_clasificar+8
    CALL dx_f_clasificar
; ---- 111: clasificar(15);
    PUSH 15
    STORE dx_m_clasificar+8
    CALL dx_f_clasificar
dx_fin_main:
    RET

; ======================================================================
;  Rutinas de soporte en tiempo de ejecución (solo instrucciones nativas)
; ======================================================================

dx_rt_mods:
;  dx_RT <- dx_A % dx_B con signo (truncado hacia cero, como C)
    LOAD dx_B
    PUSH 0
    SUB
    JNZ dx_ok44
    JMP dx_err_div0
dx_ok44:
    LOAD dx_A
    PUSH 63
    SHR
    STORE dx_rt_sa
    JZ dx_pos45
    PUSH 0
    LOAD dx_A
    SUB
    STORE dx_rt_ma
    JMP dx_abs46
dx_pos45:
    LOAD dx_A
    STORE dx_rt_ma
dx_abs46:
    LOAD dx_B
    PUSH 63
    SHR
    STORE dx_rt_sb
    JZ dx_pos47
    PUSH 0
    LOAD dx_B
    SUB
    STORE dx_rt_mb
    JMP dx_abs48
dx_pos47:
    LOAD dx_B
    STORE dx_rt_mb
dx_abs48:
    LOAD dx_rt_mb
    LOAD dx_rt_ma
    MOD    ; sin signo: |a| (op) |b|
    STORE dx_RT
    LOAD dx_rt_sa
    PUSH 0
    SUB
    JZ dx_pos49
    PUSH 0
    LOAD dx_RT
    SUB
    STORE dx_RT
dx_pos49:
    RET

dx_rt_print_int:
;  imprime dx_A como entero con signo de 64 bits
    LOAD dx_A
    PUSH 63
    SHR
    JZ dx_pos50
    PUSH 45
    OUT    ; -
    PUSH 0
    LOAD dx_A
    SUB
    STORE dx_rt_m
    JMP dx_dig51
dx_pos50:
    LOAD dx_A
    STORE dx_rt_m
dx_dig51:
    PUSH 0
    STORE dx_rt_n
dx_lp52:
    PUSH 10
    LOAD dx_rt_m
    MOD
    PUSH 48
    ADD
    STORE dx_rt_d    ; dígito = m % 10 + '0'
    LOAD dx_rt_n
    PUSH 8
    MUL
    PUSH dx_rt_buf
    ADD
    STORE dx_rt_p    ; p <- buf + 8 n
    LOAD dx_rt_d
    STORE dx_R2
    LOAD dx_rt_p
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 10
    LOAD dx_rt_m
    DIV
    STORE dx_rt_m
    LOAD dx_rt_n
    PUSH 1
    ADD
    STORE dx_rt_n
    LOAD dx_rt_m
    PUSH 0
    SUB
    JNZ dx_lp52
dx_out53:
    LOAD dx_rt_n
    PUSH 1
    SUB
    STORE dx_rt_n
    LOAD dx_rt_n
    PUSH 8
    MUL
    PUSH dx_rt_buf
    ADD
    STORE dx_rt_p    ; p <- buf + 8 n
    LOAD dx_rt_p
    PUSH 65535
    SUB
    LOAD_OFF
    OUT
    LOAD dx_rt_n
    PUSH 0
    SUB
    JNZ dx_out53
    RET

dx_rt_print_str:
;  imprime la cadena de dirección dx_A: 8 caracteres por palabra, el
;  primero en el byte más significativo; termina en un byte 0
    LOAD dx_A
    PUSH 0
    SUB
    JZ dx_nul58
    LOAD dx_A
    STORE dx_rt_p
dx_pal54:
    LOAD dx_rt_p
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_rt_m    ; palabra actual
    PUSH 56
    STORE dx_rt_n    ; desplazamiento del byte
dx_byte55:
    LOAD dx_rt_m
    LOAD dx_rt_n
    SHR
    PUSH 255
    AND    ; c = (palabra >> k) & 0xFF
    JZ dx_fin57
    OUT
    LOAD dx_rt_n
    PUSH 8
    SUB
    STORE dx_rt_n
    JLT dx_sig56
    JMP dx_byte55
dx_sig56:
    LOAD dx_rt_p
    PUSH 8
    ADD
    STORE dx_rt_p
    JMP dx_pal54
dx_nul58:
    PRINTS "null"
dx_fin57:
    RET

;  errores en tiempo de ejecución: imprimen el mensaje y la línea, y detienen
dx_err_div0:
    PUSH dx_str_14
    JMP dx_err_comun
dx_err_pila:
    PUSH dx_str_15
    JMP dx_err_comun
dx_err_comun:
    STORE dx_rt_t
    PUSH dx_str_16
    STORE dx_A
    CALL dx_rt_print_str
    LOAD dx_ERRL
    STORE dx_A
    CALL dx_rt_print_int
    LOAD dx_rt_t
    STORE dx_A
    CALL dx_rt_print_str
    HALT

; ======================================================================
;  Datos: registros del compilador, variables globales y cadenas
; ======================================================================
.EQU dx_BP, 0xFFFF            ; BP del núcleo 0 (base de LOAD_OFF/STORE_OFF)
.VAR dx_FP, dx_SPS, dx_HEAP, dx_LIBRE, dx_PROF, dx_RV, dx_R1, dx_R2
.VAR dx_A, dx_B, dx_RT, dx_ERRL, dx_FX, dx_FX2, dx_FY
.VAR dx_rt_ma, dx_rt_mb, dx_rt_sa, dx_rt_sb, dx_rt_b, dx_rt_e, dx_rt_m, dx_rt_n
.VAR dx_rt_d, dx_rt_p, dx_rt_t, dx_rt_cur, dx_rt_prev, dx_rt_za, dx_rt_zb
dx_rt_buf: .WORD 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
dx_m_fibonacci: .WORD 0, 0, 0, 0, 0, 0, 0, 0    ; marco estático: 8 palabras + 0 temporales de fibonacci
dx_m_mcd: .WORD 0, 0, 0, 0    ; marco estático: 4 palabras + 0 temporales de mcd
dx_m_es_primo: .WORD 0, 0, 0, 0    ; marco estático: 3 palabras + 1 temporales de es_primo
dx_m_clasificar: .WORD 0, 0, 0    ; marco estático: 2 palabras + 1 temporales de clasificar
dx_m_main: .WORD 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0    ; marco estático: 11 palabras + 1 temporales de main
dx_str_0: .WORD 0x2065732000000000    ; ' es '
dx_str_1: .WORD 0x6E6567617469766F, 0x0000000000000000    ; 'negativo'
dx_str_2: .WORD 0x6365726F00000000    ; 'cero'
dx_str_3: .WORD 0x706F73697469766F, 0x2070617200000000    ; 'positivo par'
dx_str_4: .WORD 0x706F73697469766F, 0x20696D7061720000    ; 'positivo impar'
dx_str_5: .WORD 0x666163746F726961, 0x6C3A200000000000    ; 'factorial: '
dx_str_7: .WORD 0x6669626F6E616363, 0x693A200000000000    ; 'fibonacci: '
dx_str_8: .WORD 0x6669626F6E616363, 0x6928393029203D20, 0x0000000000000000    ; 'fibonacci(90) = '
dx_str_9: .WORD 0x6D63642831303731, 0x2C2034363229203D, 0x2000000000000000    ; 'mcd(1071, 462) = '
dx_str_10: .WORD 0x61636B65726D616E, 0x6E28322C20332920, 0x3D20000000000000    ; 'ackermann(2, 3) = '
dx_str_11: .WORD 0x7072696D6F733A20, 0x0000000000000000    ; 'primos: '
dx_str_12: .WORD 0x6375656E74612072, 0x6567726573697661, 0x3A20000000000000    ; 'cuenta regresiva: '
dx_str_13: .WORD 0x6465737065677565, 0x0000000000000000    ; 'despegue'
dx_str_14: .WORD 0x3A20646976697369, 0x6F6E20656E747265, 0x206365726F0A0000    ; ': division entre cero\\n'
dx_str_15: .WORD 0x3A20646573626F72, 0x64616D69656E746F, 0x2064652070696C61, 0x2028726563757273, 0x696F6E2064656D61, 0x736961646F207072, 0x6F66756E6461290A, 0x0000000000000000    ; ': desbordamiento de pila (recursion dema'
dx_str_16: .WORD 0x0A5B4572726F7220, 0x646520656A656375, 0x63696F6E5D206C69, 0x6E65612000000000    ; '\\n[Error de ejecucion] linea '

dx_fin_programa:
;  aquí empieza la pila de marcos (crece hacia arriba); el montículo baja desde 0xF000
