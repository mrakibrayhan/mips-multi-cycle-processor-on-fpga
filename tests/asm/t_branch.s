# all six branch types taken and not taken, a loop, jal / jr, jalr, and halt by "b ." (branch to itself)
        .text
        li    $s0, 0
        li    $t0, 1
        li    $t9, 11
loop:   add   $s0, $s0, $t0             # s0 = 1 + 2 + ... + 10 = 55
        addi  $t0, $t0, 1
        bne   $t0, $t9, loop
        li    $s1, 0
        li    $t1, -1
        li    $t2, 0
        li    $t3, 1
        beq   $t2, $zero, b1
        j     fail
b1:     ori   $s1, $s1, 1
        bne   $t3, $zero, b2
        j     fail
b2:     ori   $s1, $s1, 2
        bltz  $t1, b3
        j     fail
b3:     ori   $s1, $s1, 4
        bgez  $t2, b4
        j     fail
b4:     ori   $s1, $s1, 8
        bgtz  $t3, b5
        j     fail
b5:     ori   $s1, $s1, 16
        blez  $t2, b6
        j     fail
b6:     ori   $s1, $s1, 32
        bne   $t2, $zero, fail          # six branches that must NOT be taken
        beq   $t3, $zero, fail
        bltz  $t2, fail
        bgez  $t1, fail
        bgtz  $t2, fail
        blez  $t3, fail
        ori   $s1, $s1, 64
        li    $a0, 10
        jal   fibf
        nop
        move  $s2, $v0                  # fib(10) = 55
        la    $t4, fibf
        li    $a0, 12
        jalr  $t4
        nop
        move  $s3, $v0                  # fib(12) = 144
        j     done
fail:   li    $s7, 0xDEAD
        syscall
done:   b     .
fibf:   li    $v0, 0
        li    $v1, 1
fl:     beq   $a0, $zero, fe
        add   $t5, $v0, $v1
        move  $v0, $v1
        move  $v1, $t5
        addi  $a0, $a0, -1
        b     fl
fe:     jr    $ra
