# mult / multu / mul / mfhi / mflo / mthi / mtlo / div / divu with negative operands
        .text
        li    $t0, -5
        li    $t1, 7
        li    $t2, 0x12345678
        li    $t3, 0x9ABCDEF0
        mult  $t0, $t1
        mfhi  $s0
        mflo  $s1
        multu $t0, $t1
        mfhi  $s2
        mflo  $s3
        mult  $t2, $t3
        mfhi  $s4
        mflo  $s5
        mul   $s6, $t2, $t3
        mthi  $t0
        mtlo  $t1
        mfhi  $s7
        mflo  $t4
        li    $t5, -100
        li    $t6, 7
        div   $t5, $t6
        mflo  $t7
        mfhi  $t8
        divu  $t5, $t6
        mflo  $t9
        mfhi  $a0
        li    $a1, 100
        div   $a1, $t6
        mflo  $a2
        mfhi  $a3
        break
