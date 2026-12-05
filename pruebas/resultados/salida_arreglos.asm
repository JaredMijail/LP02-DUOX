dx_inicio:
    PUSH dx_fin_programa
    STORE dx_SPS
    STORE dx_FP
    PUSH 61440
    STORE dx_HEAP
    CALL dx_f_main
    HALT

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
    PUSH 10
    STORE dx_R2
    LOAD dx_FP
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
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 0
    STORE dx_R2
    LOAD dx_FP
    PUSH 24
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 1
    STORE dx_R2
    LOAD dx_FP
    PUSH 32
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 2
    STORE dx_R2
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
dx_while_1:
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 10
    SUB
    JLT dx_w_ok
    JMP dx_w_end
dx_w_ok:
    ; fib[i - 1]
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 1
    SUB
    PUSH 8
    MUL
    PUSH 24
    ADD
    STORE dx_R1
    LOAD dx_FP
    LOAD dx_R1
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_FP
    PUSH 192
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    ; fib[i - 2]
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 2
    SUB
    PUSH 8
    MUL
    PUSH 24
    ADD
    STORE dx_R1
    LOAD dx_FP
    LOAD dx_R1
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    ; fib[i-1] + fib[i-2]
    LOAD dx_FP
    PUSH 192
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    LOAD dx_R1
    ADD
    STORE dx_R2
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 8
    MUL
    PUSH 24
    ADD
    STORE dx_R1
    LOAD dx_FP
    LOAD dx_R1
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    ; i += 1
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 1
    ADD
    STORE dx_R2
    LOAD dx_FP
    PUSH 104
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    JMP dx_while_1
dx_w_end:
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
    STORE dx_R2
    LOAD dx_FP
    PUSH 184
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 0
    STORE dx_R2
    LOAD dx_FP
    PUSH 176
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
dx_for_1:
    LOAD dx_FP
    PUSH 184
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    LOAD dx_FP
    PUSH 176
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    LOAD dx_R1
    SUB
    JLT dx_for_1_ok
    JMP dx_fdone_1
dx_for_1_ok:
    LOAD dx_FP
    PUSH 176
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 8
    MUL
    PUSH 24
    ADD
    STORE dx_R1
    LOAD dx_FP
    LOAD dx_R1
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R2
    LOAD dx_FP
    PUSH 112
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 112
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    CALL dx_rt_print_int
    PUSH 32
    OUT
    LOAD dx_FP
    PUSH 176
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    PUSH 1
    ADD
    STORE dx_R2
    LOAD dx_FP
    PUSH 176
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    JMP dx_for_1
dx_fdone_1:
    PUSH 10
    OUT
    PUSH 1
    STORE dx_R2
    LOAD dx_FP
    PUSH 136
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH 4
    STORE dx_R2
    LOAD dx_FP
    PUSH 160
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    LOAD dx_FP
    PUSH 160
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    STORE dx_R1
    LOAD dx_FP
    PUSH 136
    ADD
    PUSH 65535
    SUB
    LOAD_OFF
    LOAD dx_R1
    ADD
    STORE dx_R2
    LOAD dx_FP
    PUSH 168
    ADD
    PUSH 65535
    SUB
    LOAD dx_R2
    SWAP
    STORE_OFF
    PUSH dx_str_1
    STORE dx_R1
    CALL dx_rt_print_str
    PUSH 10
    OUT
    LOAD dx_FP
    PUSH 168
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
.EQU dx_fs_main, 208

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
dx_str_0: .WORD 33, 83, 101, 114, 105, 101, 32, 100, 101, 32, 70, 105, 98, 111, 110, 97, 99, 99, 105, 32, 40, 49, 48, 32, 116, 101, 114, 109, 105, 110, 111, 115, 41, 58
dx_str_1: .WORD 17, 84, 114, 97, 122, 97, 32, 109, 97, 116, 114, 105, 122, 32, 50, 120, 50, 58
dx_fin_programa:
