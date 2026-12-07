#!/usr/bin/env python3
"""
run_tests.py - regression for the MIPS-MC core.  Needs Python 3 and Icarus Verilog (iverilog + vvp).

    cd tests && python3 run_tests.py            # prints the table and exits 1 if anything differs
    python3 run_tests.py --markdown RESULTS.md  # also writes the table

For every test the program is (1) assembled with ../assembler_mips.py --core mc, (2) simulated on the real RTL
(tb_mips_mc.v), and (3) executed by the independent reference model mips_ref.py.  The test passes only if the stop reason,
instruction count, cycle count, PC, all 32 registers, HI, LO and all 32 RAM words are identical.  The first test is the
Harris & Harris test program shipped as ../program.hex.  A second block of checks compares a few registers with values
worked out by hand (so a bug common to the model and the RTL is still caught).
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
import mips_ref

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = ["cpu_core_mips_mc.v", "controller_mips_mc.v", "decoder_mips.v", "aludec_mips.v", "datapath_mips_mc.v", "alu_mips.v",
       "mul_mips_mc.v", "div_mips_mc.v", "regfile_mips_mc.v", "mem_mips_mc.sv"]

# values worked out by hand (register name -> expected)
HAND = {
    "t_alu": {16: 93, 17: 107, 19: (-107) & 0xFFFFFFFF, 10: 1, 11: 0, 12: 1, 13: 1, 14: 0, 15: 0x60, 24: 0x8065, 25: 0xFF9B,
              4: 0xABCD1234, 5: 0xBCD12340, 6: 0x0ABCD123, 7: 0xFABCD123, 3: 800, 0: 0},
    "t_mem": {8: 0x11223344, 9: 0x80FF7F01, 10: 0x44, 11: 0x11, 12: 0x01, 13: 0xFFFFFF80, 14: 0x80, 15: 0x7F01,
              24: 0xFFFF80FF, 25: 0x80FF, 17: 0x3CC35AA5, 18: 0x1234BEEF, 19: 0xCAFEBABE, 21: 0},
    "t_muldiv": {16: 0xFFFFFFFF, 17: (-35) & 0xFFFFFFFF, 18: 6, 19: (0xFFFFFFFB * 7) & 0xFFFFFFFF, 31: 0,
                 15: (-14) & 0xFFFFFFFF, 24: (-2) & 0xFFFFFFFF, 6: 14, 7: 2},
    "t_branch": {16: 55, 17: 127, 18: 55, 19: 144, 23: 0},
}


def sh(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def parse(out):
    d = {"r": [0] * 32, "ram": [0] * 32}
    for line in out.splitlines():
        p = line.split()
        if line.startswith("RESULT"):
            kv = dict(x.split("=") for x in p[1:])
            d.update(halted=int(kv["halted"]), fault=int(kv["fault"]), timeout=int(kv["timeout"]),
                     ins=int(kv["instructions"]), cycles=int(kv["cycles"]), pc=int(kv["pc"], 16))
        elif p and p[0] == "R":
            d["r"][int(p[1])] = int(p[2], 16)
        elif p and p[0] == "M":
            d["ram"][int(p[1])] = int(p[2], 16)
        elif p and p[0] in ("HI", "LO"):
            d[p[0].lower()] = int(p[1], 16)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markdown")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    exe = os.path.join(tmp, "sim.vvp")
    r = sh(["iverilog", "-g2012", "-o", exe, os.path.join(HERE, "tb_mips_mc.v")] + [os.path.join(ROOT, f) for f in SRC])
    if r.returncode:
        print(r.stderr); return 2
    tests = [("hh_program (../program.hex)", os.path.join(ROOT, "program.hex"), os.path.join(ROOT, "data.hex"), "hh")]
    asm_dir = os.path.join(HERE, "asm")
    for f in sorted(os.listdir(asm_dir)):
        if f.endswith(".s"):
            tests.append((f[:-2], os.path.join(asm_dir, f), None, f[:-2]))
    rows, ok_all = [], True
    for name, src, data, key in tests:
        wd = os.path.join(tmp, key); os.makedirs(wd)
        if src.endswith(".s"):
            r = sh([sys.executable, os.path.join(ROOT, "assembler_mips.py"), src, "-o", "program.hex", "--core", "mc"], cwd=wd)
            if r.returncode:
                print(name, "ASSEMBLE FAILED", r.stderr); return 2
            if not os.path.exists(os.path.join(wd, "data.hex")):
                open(os.path.join(wd, "data.hex"), "w").write("00000000\n" * 32)
        else:
            shutil.copy(src, os.path.join(wd, "program.hex")); shutil.copy(data, os.path.join(wd, "data.hex"))
        rtl = parse(sh(["vvp", exe], cwd=wd).stdout)
        ref = mips_ref.run(mips_ref.read_hex(os.path.join(wd, "program.hex")), mips_ref.read_hex(os.path.join(wd, "data.hex")))
        stop = "halt" if rtl["halted"] else "fault" if rtl["fault"] else "timeout"
        same = (stop == ref["status"] and rtl["ins"] == ref["ins"] and rtl["cycles"] == ref["cycles"] and rtl["pc"] == ref["pc"]
                and rtl["r"] == ref["r"] and rtl["hi"] == ref["hi"] and rtl["lo"] == ref["lo"] and rtl["ram"] == ref["ram"])
        hand_ok = all(rtl["r"][i] == v for i, v in HAND.get(key, {}).items())
        ok = same and hand_ok
        ok_all &= ok
        rows.append((name, stop, rtl["ins"], rtl["cycles"], rtl["cycles"] / rtl["ins"], "%08x" % rtl["pc"],
                     "yes" if same else "NO", ("yes" if hand_ok else "NO") if key in HAND else "-"))
        if not same:
            for k in ("ins", "cycles", "pc", "hi", "lo"):
                print("  ", name, k, "rtl", rtl.get(k), "ref", ref.get({"ins": "ins"}.get(k, k)))
            for i in range(32):
                if rtl["r"][i] != ref["r"][i]:
                    print("  ", name, "r%d rtl %08x ref %08x" % (i, rtl["r"][i], ref["r"][i]))
    hdr = ("test", "stop", "instr", "cycles", "CPI", "final PC", "RTL = model", "hand values")
    fmt = "%-28s %-6s %6s %7s %6s %9s %12s %12s"
    lines = [fmt % hdr] + [fmt % (n, s, i, c, "%.3f" % p, pc, e, h) for n, s, i, c, p, pc, e, h in rows]
    print("\n".join(lines))
    print("ALL PASS" if ok_all else "FAILURES")
    if a.markdown:
        with open(a.markdown, "w") as f:
            f.write("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n")
            for n, s, i, c, p, pc, e, h in rows:
                f.write("| %s | %s | %d | %d | %.3f | `%s` | %s | %s |\n" % (n, s, i, c, p, pc, e, h))
    shutil.rmtree(tmp)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
