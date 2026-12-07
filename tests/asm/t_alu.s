# ALU, immediate and shift instructions (all values chosen to expose sign / zero extension)
        .text
        li    $t0, 100
        li    $t1, -7
        add   $s0, $t0, $t1
        sub   $s1, $t0, $t1
        addu  $s2, $t0, $t1
        subu  $s3, $t1, $t0
        and   $s4, $t0, $t1
        or    $s5, $t0, $t1
        xor   $s6, $t0, $t1
        nor   $s7, $t0, $t1
        slt   $t2, $t1, $t0
        sltu  $t3, $t1, $t0
        slti  $t4, $t1, -3
        sltiu $t5, $t1, -3
        sltiu $t6, $t0, 50
        andi  $t7, $t0, 0xF0
        ori   $t8, $t0, 0x8001
        xori  $t9, $t0, 0xFFFF
        lui   $a0, 0xABCD
        ori   $a0, $a0, 0x1234
        sll   $a1, $a0, 4
        srl   $a2, $a0, 4
        sra   $a3, $a0, 4
        li    $v0, 3
        sllv  $v1, $t0, $v0
        srlv  $k0, $a0, $v0
        srav  $k1, $a0, $v0
        addi  $gp, $zero, -32768
        addiu $sp, $zero, 32767
        add   $zero, $t0, $t1          # write to $0 must be ignored
        nop
        syscall
