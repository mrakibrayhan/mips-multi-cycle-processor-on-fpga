# an illegal instruction word must stop in the FAULT state
        .text
        li    $s0, 1
        .word 0xFFFFFFFF
        li    $s0, 2
        syscall
