dx_inicio:
    PUSH dx_fin_programa
    STORE dx_SPS
    STORE dx_FP
    PUSH 61440
    STORE dx_HEAP
    CALL dx_f_main
    HALT

dx_f_factorial:
    LOAD dx_SPS
    PUSH 65535
    SUB
    LOAD dx_FP
    SWAP
    STORE_OFF
    LOAD dx_SPS
    STORE dx_FP
    PUSH dx_fs_factorial
    ADD
    STORE dx_SPS
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    JLT dx_le_t
    JZ dx_le_t
    PUSH 0
    JMP dx_le_e
dx_le_t:
    PUSH 1
dx_le_e:
    PUSH 0
    SUB
    JZ dx_else_1
    PUSH 1
    STORE dx_RV
    JMP dx_fin_factorial
dx_else_1:
    LOAD dx_FP
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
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
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    STORE dx_R2
    LOAD dx_SPS
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_factorial
    LOAD dx_RV
    STORE dx_R2
    LOAD dx_FP
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    ; ls * rs usando dx_R1 para respetar 2 registros TOS/NOS
    LOAD dx_FP
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    LOAD dx_FP
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    LOAD dx_R1
    MUL
    STORE dx_RV
    JMP dx_fin_factorial
dx_fin_factorial:
    LOAD dx_FP
    STORE dx_SPS
    LOAD dx_FP
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_FP
    RET
.EQU dx_fs_factorial, 32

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
    PUSH 6
    STORE dx_R2
    LOAD dx_SPS
    PUSH 8
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    CALL dx_f_factorial
    LOAD dx_RV
    STORE dx_R2
    LOAD dx_FP
    PUSH 16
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
    PUSH 16
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    CALL dx_rt_print_int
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
.EQU dx_fs_main, 24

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
dx_dig_buf: .WORD 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
dx_str_0: .WORD 15, 70, 97, 99, 116, 111, 114, 105, 97, 108, 32, 100, 101, 32, 54, 58
dx_fin_programa:
