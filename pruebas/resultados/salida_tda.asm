dx_inicio:
    PUSH dx_fin_programa
    PUSH 21504
    ADD
    STORE dx_SPS
    STORE dx_FP
    PUSH 61440
    STORE dx_HEAP
    CALL dx_init_fpu
    CALL dx_f_main
    HALT

dx_f_area_rectangulo:
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_FP
    SWAP
    STORE_OFF
    LOAD dx_SPS
    STORE dx_FP
    PUSH dx_fs_area
    ADD
    STORE dx_SPS
    LOAD dx_FP
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FA
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FB
    CALL dx_rt_fsub
    LOAD dx_FR
    STORE dx_R2
    LOAD dx_FP
    PUSH 40
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 32
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FA
    LOAD dx_FP
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FB
    CALL dx_rt_fsub
    LOAD dx_FR
    STORE dx_R2
    LOAD dx_FP
    PUSH 48
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 40
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FA
    LOAD dx_FP
    PUSH 48
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FB
    CALL dx_rt_fmul
    LOAD dx_FR
    STORE dx_RV
    JMP dx_fin_area
dx_fin_area:
    LOAD dx_FP
    STORE dx_SPS
    LOAD dx_FP
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FP
    RET
.EQU dx_fs_area, 56

dx_f_main:
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_FP
    SWAP
    STORE_OFF
    LOAD dx_SPS
    STORE dx_FP
    PUSH dx_fs_main
    ADD
    STORE dx_SPS
    LOAD dx_flt_1
    STORE dx_R2
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_flt_2
    STORE dx_R2
    LOAD dx_FP
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 24
    ADD
    STORE dx_R2
    LOAD dx_FP
    PUSH 40
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 40
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 65535
    SUB
    LOAD dx_flt_5
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 40
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD dx_flt_6
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 32
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_SPS
    PUSH 32
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_area_rectangulo
    LOAD dx_RV
    STORE dx_R2
    LOAD dx_FP
    PUSH 48
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH dx_str_0
    STORE dx_R1
    CALL dx_rt_print_str
    PUSH 10
    OUT
    LOAD dx_FP
    PUSH 48
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FA
    CALL dx_rt_fprint
    PUSH 10
    OUT
dx_fin_main:
    LOAD dx_FP
    STORE dx_SPS
    LOAD dx_FP
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FP
    RET
.EQU dx_fs_main, 64

dx_rt_print_str:
    LOAD dx_R1
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    PUSH 0
    STORE dx_R3
dx_ps_loop:
    LOAD dx_R3
    LOAD dx_R2
    SUB
    JLT dx_ps_body
    RET
dx_ps_body:
    LOAD dx_R3
    PUSH 8
    MUL
    PUSH 8
    ADD
    LOAD dx_R1
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    OUT
    LOAD dx_R3
    PUSH 1
    ADD
    STORE dx_R3
    JMP dx_ps_loop

dx_rt_print_int:
    LOAD dx_R1
    PUSH 0
    SUB
    JNZ dx_pi_nz
    PUSH 48
    OUT
    RET
dx_pi_nz:
    JLT dx_pi_neg
    JMP dx_pi_pos
dx_pi_neg:
    PUSH 45
    OUT
    LOAD dx_R1
    NOT
    PUSH 1
    ADD
    STORE dx_R1
dx_pi_pos:
    PUSH 0
    STORE dx_R2
dx_pi_div:
    LOAD dx_R1
    PUSH 0
    SUB
    JZ dx_pi_out
    PUSH 10
    LOAD dx_R1
    MOD
    PUSH 48
    ADD
    STORE dx_R3
    LOAD dx_R2
    PUSH 8
    MUL
    PUSH dx_dig_buf
    ADD
    PUSH 65535
    SUB
    LOAD dx_R3
    SWAP
    STORE_OFF
    LOAD dx_R2
    PUSH 1
    ADD
    STORE dx_R2
    PUSH 10
    LOAD dx_R1
    DIV
    STORE dx_R1
    JMP dx_pi_div
dx_pi_out:
    LOAD dx_R2
    PUSH 0
    SUB
    JZ dx_pi_fin
    LOAD dx_R2
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_R2
    PUSH 8
    MUL
    PUSH dx_dig_buf
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    OUT
    JMP dx_pi_out
dx_pi_fin:
    RET

.VAR dx_FP, dx_SPS, dx_HEAP, dx_RV, dx_R1, dx_R2, dx_R3
.VAR dx_FA, dx_FB, dx_FR
dx_dig_buf: .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
dx_flt_1: .DOUBLE 1.0
dx_flt_2: .DOUBLE 2.0
dx_flt_5: .DOUBLE 5.0
dx_flt_6: .DOUBLE 6.0
dx_str_0: .WORD 20, 65, 114, 101, 97, 32, 100, 101, 108, 32, 114, 101, 99, 116, 97, 110, 103, 117, 108, 111, 58
#include <macros>
#include <fpu>
#include <mate>
dx_init_fpu:
    MATE_INSTALL
    SET FPREC, 6
    RET
dx_rt_fsub:
    FSUBV dx_FR, dx_FA, dx_FB
    RET
dx_rt_fmul:
    FMULV dx_FR, dx_FA, dx_FB
    RET
dx_rt_fprint:
    FPRINTV dx_FA
    RET
dx_fin_programa:
