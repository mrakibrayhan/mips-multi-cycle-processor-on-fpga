# jr to a misaligned address must stop in the FAULT state
        .text
        li    $t0, 2
        jr    $t0
        syscall
