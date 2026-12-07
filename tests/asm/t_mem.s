# Loads and stores: word / half / byte, signed and unsigned, ROM data port, unmapped region
        .data
w0:     .word 0x11223344
w1:     .word 0x80FF7F01
        .text
        la    $s0, w0
        lw    $t0, 0($s0)
        lw    $t1, 4($s0)
        lb    $t2, 0($s0)
        lb    $t3, 3($s0)
        lb    $t4, 4($s0)
        lb    $t5, 7($s0)
        lbu   $t6, 7($s0)
        lh    $t7, 4($s0)
        lh    $t8, 6($s0)
        lhu   $t9, 6($s0)
        li    $a0, 0xA5
        sb    $a0, 8($s0)
        li    $a0, 0x5A
        sb    $a0, 9($s0)
        li    $a0, 0xC3
        sb    $a0, 10($s0)
        li    $a0, 0x3C
        sb    $a0, 11($s0)
        li    $a1, 0xBEEF
        sh    $a1, 12($s0)
        li    $a1, 0x1234
        sh    $a1, 14($s0)
        li    $a2, 0xCAFEBABE
        sw    $a2, 16($s0)
        lw    $s1, 8($s0)
        lw    $s2, 12($s0)
        lw    $s3, 16($s0)
        lw    $s4, 0($zero)             # ROM word 0 through the ROM data port
        lui   $s6, 0x2000               # 0x20000000 is not mapped
        lw    $s5, 0($s6)               # unmapped read returns 0
        sw    $a2, 0($s6)               # unmapped write is ignored
        syscall
