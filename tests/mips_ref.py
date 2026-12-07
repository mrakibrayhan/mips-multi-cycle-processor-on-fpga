#!/usr/bin/env python3
"""
mips_ref.py - independent reference model of the MIPS-MC integer subset (no RTL knowledge in the ALU part).

It decodes the machine words of program.hex directly (it does not use the assembler), executes them with the architectural
rules of MIPS32 (no branch delay slot, jal / jalr link = address + 8, memory map ROM 0x0 / RAM 0x10000000), and counts clock
cycles with the multi-cycle FSM of Harris & Harris section 7.4 as documented in controller_mips_mc.v:

    class                         states (after FETCH, DECODE)              cycles
    R-type ALU / shift / nop      EXECUTE, ALUWB                                4
    I-type ALU                    IEXECUTE, IWB                                 4
    lw lh lhu lb lbu              MEMADR, MEMREAD, MEMWB                        5
    sw sh sb                      MEMADR, MEMWRITE                              4
    beq bne blez bgtz bltz bgez   BRANCH                                        3
    j                             JUMP                                          3
    jal jalr                      LINK, JLWB                                    4
    jr                            JR                                            3
    mult multu mthi mtlo mfhi mflo  MULT / MTHL / MFWB                          3
    mul (SPECIAL2)                MULT, MFWB                                    4
    div divu                      DIV, DIVLOOP x 32                            35
    syscall break                 (HALT)                                        2   (counted up to the halt)
    taken branch to itself        BRANCH (then HALT)                            3
    illegal word / bad jr target  (FAULT)                                       2

Usage: mips_ref.py program.hex [data.hex]   -> prints the same lines as tb_mips_mc.v (RESULT, R, HI, LO, M).
"""
import sys

M = 0xFFFFFFFF
RAM = 0x10000000


def s32(x):
    x &= M
    return x - (1 << 32) if x & 0x80000000 else x


def sext16(x):
    x &= 0xFFFF
    return x - 0x10000 if x & 0x8000 else x


def run(rom, ram_init, rom_words=128, ram_words=32, limit=2_000_000):
    rom = (list(rom) + [0] * rom_words)[:rom_words]
    ram = (list(ram_init) + [0] * ram_words)[:ram_words]
    r = [0] * 32
    hi = lo = 0
    pc = 0
    cycles = ins = 0
    status = "timeout"

    def rd_word(a):
        a &= M
        if a >> 28 == 0:
            return rom[(a >> 2) % rom_words]
        if a >> 28 == 1:
            return ram[(a >> 2) % ram_words]
        return 0

    def load(a, size, signed):
        w = rd_word(a)
        if size == 4:
            return w
        if size == 2:
            h = (w >> (16 if a & 2 else 0)) & 0xFFFF
            return (h - 0x10000 if (signed and h & 0x8000) else h) & M
        b = (w >> (8 * (a & 3))) & 0xFF
        return (b - 0x100 if (signed and b & 0x80) else b) & M

    def store(a, v, size):
        if a >> 28 != 1:
            return
        i = (a >> 2) % ram_words
        w = ram[i]
        if size == 4:
            w = v & M
        elif size == 2:
            sh = 16 if a & 2 else 0
            w = (w & ~(0xFFFF << sh)) | ((v & 0xFFFF) << sh)
        else:
            sh = 8 * (a & 3)
            w = (w & ~(0xFF << sh)) | ((v & 0xFF) << sh)
        ram[i] = w & M

    for _ in range(limit):
        w = rd_word(pc)
        op, rs, rt, rdn, sh, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
        imm = sext16(w)
        npc = (pc + 4) & M
        a, b = r[rs], r[rt]
        cyc = None
        wr = None  # (reg, value)

        def fault():
            nonlocal status
            status = "fault"

        if w == 0:
            cyc = 4
        elif op == 0:
            if fn in (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x2A, 0x2B) and sh == 0:
                v = {0x20: a + b, 0x21: a + b, 0x22: a - b, 0x23: a - b, 0x24: a & b, 0x25: a | b, 0x26: a ^ b,
                     0x27: ~(a | b), 0x2A: int(s32(a) < s32(b)), 0x2B: int(a < b)}[fn]
                wr, cyc = (rdn, v), 4
            elif fn in (0, 2, 3) and rs == 0:
                v = {0: b << sh, 2: b >> sh, 3: s32(b) >> sh}[fn]
                wr, cyc = (rdn, v), 4
            elif fn in (4, 6, 7) and sh == 0:
                s = a & 31
                v = {4: b << s, 6: b >> s, 7: s32(b) >> s}[fn]
                wr, cyc = (rdn, v), 4
            elif fn == 8 and rt == 0 and rdn == 0 and sh == 0:
                if a & 3:
                    cyc, status = 2, "fault"
                else:
                    npc, cyc = a, 3
            elif fn == 9 and rt == 0 and sh == 0:
                if a & 3:
                    cyc, status = 2, "fault"
                else:
                    wr, npc, cyc = (rdn, (pc + 8) & M), a, 4
            elif fn in (0x0C, 0x0D):
                cyc, status = 2, "halt"
            elif fn in (0x10, 0x12) and rs == 0 and rt == 0 and sh == 0:
                wr, cyc = (rdn, hi if fn == 0x10 else lo), 3
            elif fn in (0x11, 0x13) and rt == 0 and rdn == 0 and sh == 0:
                if fn == 0x11:
                    hi = a
                else:
                    lo = a
                cyc = 3
            elif fn in (0x18, 0x19) and rdn == 0 and sh == 0:
                p = (s32(a) * s32(b)) if fn == 0x18 else (a * b)
                p &= (1 << 64) - 1
                hi, lo, cyc = p >> 32, p & M, 3
            elif fn in (0x1A, 0x1B) and rdn == 0 and sh == 0:
                if fn == 0x1A:
                    x, y = s32(a), s32(b)
                    if y == 0:
                        q, rem = 0, 0       # architecturally undefined; not used by the tests
                    else:
                        q = abs(x) // abs(y) * (1 if (x < 0) == (y < 0) else -1)
                        rem = x - q * y
                else:
                    q, rem = (a // b, a % b) if b else (0, 0)
                hi, lo, cyc = rem & M, q & M, 35
            else:
                cyc, status = 2, "fault"
        elif op == 0x1C and fn == 2 and sh == 0:
            wr, cyc = (rdn, (s32(a) * s32(b)) & M), 4
        elif op in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E):
            v = {0x08: a + imm, 0x09: a + imm, 0x0A: int(s32(a) < imm), 0x0B: int(a < (imm & M)),
                 0x0C: a & (w & 0xFFFF), 0x0D: a | (w & 0xFFFF), 0x0E: a ^ (w & 0xFFFF)}[op]
            wr, cyc = (rt, v), 4
        elif op == 0x0F and rs == 0:
            wr, cyc = (rt, (w & 0xFFFF) << 16), 4
        elif op in (0x20, 0x21, 0x23, 0x24, 0x25):
            size, sg = {0x20: (1, 1), 0x21: (2, 1), 0x23: (4, 0), 0x24: (1, 0), 0x25: (2, 0)}[op]
            wr, cyc = (rt, load((a + imm) & M, size, sg)), 5
        elif op in (0x28, 0x29, 0x2B):
            store((a + imm) & M, b, {0x28: 1, 0x29: 2, 0x2B: 4}[op])
            cyc = 4
        elif op in (4, 5, 6, 7, 1):
            ok = {4: a == b, 5: a != b, 6: s32(a) <= 0, 7: s32(a) > 0}.get(op)
            if op == 1:
                if rt not in (0, 1):
                    cyc, status = 2, "fault"
                else:
                    ok = s32(a) < 0 if rt == 0 else s32(a) >= 0
            if cyc is None:
                if op in (6, 7) and rt != 0:
                    cyc, status = 2, "fault"
                else:
                    cyc = 3
                    if ok:
                        if (w & 0xFFFF) == 0xFFFF:
                            status = "halt"
                            npc = pc
                        else:
                            npc = (pc + 4 + (imm << 2)) & M
        elif op == 2:
            npc, cyc = ((pc + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2), 3
        elif op == 3:
            wr, npc, cyc = (31, (pc + 8) & M), ((pc + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2), 4
        else:
            cyc, status = 2, "fault"
        cycles += cyc
        ins += 1
        if status in ("halt", "fault"):
            # PC after the stop: FETCH advanced it (syscall / fault); a halting branch keeps its own address
            pc = npc if status == "halt" and npc == pc else (pc + 4) & M
            break
        if wr and wr[0] != 0:
            r[wr[0]] = wr[1] & M
        pc = npc
    return dict(status=status, ins=ins, cycles=cycles, pc=pc, r=r, hi=hi, lo=lo, ram=ram)


def read_hex(path):
    return [int(l.strip(), 16) for l in open(path) if l.strip()] if path else []


def dump(res):
    print("RESULT halted=%d fault=%d timeout=%d instructions=%d cycles=%d pc=%08x" % (
        res["status"] == "halt", res["status"] == "fault", res["status"] == "timeout", res["ins"], res["cycles"], res["pc"]))
    for i, v in enumerate(res["r"]):
        print("R %d %08x" % (i, v))
    print("HI %08x" % res["hi"])
    print("LO %08x" % res["lo"])
    for i, v in enumerate(res["ram"]):
        print("M %d %08x" % (i, v))


if __name__ == "__main__":
    dump(run(read_hex(sys.argv[1]), read_hex(sys.argv[2]) if len(sys.argv) > 2 else []))
