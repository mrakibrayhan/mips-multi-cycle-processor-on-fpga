# MIPS-compatible multi-cycle processor on FPGA (MIPS-MC)

A MIPS-compatible multi-cycle processor implemented in Verilog and tested on the RZ-EasyFPGA A2.2 board (Intel Cyclone IV E EP4CE6E22C8).

> **Status:** complete, verified in RTL simulation (`tests/`) and tested on hardware. Compiles with Intel Quartus Prime Lite.

## At a glance

| Item | Value |
|---|---|
| ISA | MIPS-compatible (MIPS32 integer subset: ALU, shifts, loads/stores, branches/jumps, MUL and HI/LO multiply, divide; no delay slot; `FEATURES` parameter selects instruction groups) |
| Microarchitecture | multi-cycle, textbook Harris & Harris design (section 7.4): one memory, a Moore FSM with 22 states, one instruction takes 3 to 5 clock cycles (35 for `div`) |
| Language | Verilog / SystemVerilog |
| Board | RZ-EasyFPGA A2.2 (Intel Cyclone IV E EP4CE6E22C8, 6,272 LEs, 30 M9K) |
| Tool | Intel Quartus Prime Lite (built with 25.1std) |
| Top-level entity | `top_cpu_mips_mc` |
| Board clock | 50 MHz input divided by 4 = 12.5 MHz CPU clock |

## Memory system
Synchronous-read M9K memories: dual-port ROM (1 M9K), byte-enable RAM (1 M9K), register file (2 M9K copies). Board build: 128-word ROM, 32-word RAM.

## Repository contents
- `alu_mips.v`
- `aludec_mips.v`
- `controller_mips_mc.v`
- `cpu_core_mips_mc.v`
- `datapath_mips_mc.v`
- `debounce.v`
- `decoder_mips.v`
- `div_mips_mc.v`
- `mem_mips_mc.sv`
- `mul_mips_mc.v`
- `regfile_mips_mc.v`
- `seg7_decoder.v`
- `seg7_display.v`
- `snapshot_mips_mc.v`
- `top_cpu_mips_mc.v`
- `timing_constraints.sdc`
- `program.hex`
- `data.hex`
- `MIPS_Multi_Cycle_Cpu.qpf`
- `MIPS_Multi_Cycle_Cpu.qsf`
- `assembler_mips.py`
- `tests/` (testbench, reference model, assembly tests, `run_tests.py`)

- `LICENSE`, `.gitignore`, `README.md`

## Build (Quartus)
1. Install Intel Quartus Prime Lite (the Cyclone IV E family is included).
2. Open `MIPS_Multi_Cycle_Cpu.qpf`.
3. Processing > Start Compilation.
4. Programmer: load `output_files/MIPS_Multi_Cycle_Cpu.sof` (not stored in the repository; see Releases for a ready-made `.sof`).

The `.qsf` already contains the device (`EP4CE6E22C8`), the pin assignments and the file list.

## Run on the board
- **KEY[3]** = reset (the CPU also stays in reset until KEY[2] is pressed once). **KEY[2]** = run.
- LEDG (active low = lit): [0] fault, [1] started, [2] ALU zero, [3] halted.
- Stop rule: `syscall`, `break`, or a taken branch to itself (`b .`, i.e. `beq $zero, $zero, .`) halts. A `j .` does **not** halt: it is an ordinary jump and loops forever. An illegal instruction, or a `jr`/`jalr` to an address that is not a multiple of 4, = fault.
- The program is loaded from `program.hex`, the initial RAM from `data.hex`, both when the FPGA is programmed. Reset does not reload the RAM; program the FPGA again to restore it.
- **Snapshot / debug:** when the program halts, or when the ISSP source bit is set, the CPU is frozen and registers and RAM words are copied into small RAMs. Read them in Quartus with *Tools > In-System Memory Content Editor*; read counters and status with *Tools > In-System Sources and Probes Editor*. CPI = cycle counter / instruction counter.

## Writing your own program
`assembler_mips.py` (Python 3, no extra packages) turns an assembly file into the `program.hex` that the CPU loads when the FPGA is programmed:
```
python assembler_mips.py prog.s -o program.hex --core mc
```
Copy the new `program.hex` (and `data.hex` if the assembler wrote one) into the Quartus project folder and compile again. Run `python assembler_mips.py --help` for all options. The cores have no branch delay slot: put a `nop` after every `jal` / `jalr` (or use `--auto-nop`), because the return address is PC + 8.

## Instruction set and cycles per instruction
Instruction groups (the `FEATURES` parameter, 7 bits, switches them on and off):

| Bit | Group | Instructions |
|---|---|---|
| base | always on | `add sub and or slt addi lw sw beq j syscall break nop` |
| 0 | ALU | `addu subu xor nor sltu addiu slti sltiu andi ori xori lui` |
| 1 | SHIFT | `sll srl sra sllv srlv srav` |
| 2 | BR | `bne blez bgtz bltz bgez` |
| 3 | JUMP | `jal jr jalr` |
| 4 | MEMX | `lb lbu lh lhu sb sh` |
| 5 | MUL | `mult multu mfhi mflo mthi mtlo` and the MIPS32 `mul` |
| 6 | DIV | `div divu` |

Clock cycles per instruction (counted from the FSM in `controller_mips_mc.v`, and checked against the RTL by `tests/run_tests.py`):

| Instruction class | Cycles |
|---|---|
| R-type ALU, shifts, `nop`; I-type ALU | 4 |
| `lw lh lhu lb lbu` | 5 |
| `sw sh sb` | 4 |
| `beq bne blez bgtz bltz bgez` (taken or not) | 3 |
| `j`, `jr` | 3 |
| `jal`, `jalr` | 4 |
| `mult multu mfhi mflo mthi mtlo` | 3 |
| `mul` | 4 |
| `div`, `divu` (32-step divider) | 35 |

`jal`/`jalr` write PC + 8 to the link register (there is no delay slot).

## Tests
`tests/run_tests.py` needs Python 3 and Icarus Verilog (`iverilog`, `vvp`):
```
cd tests
python3 run_tests.py
```
It runs 7 programs on the real RTL (`tb_mips_mc.v`): the Harris & Harris test program in `program.hex`, and six assembly tests in `tests/asm/` (ALU and shifts, loads and stores, multiply/divide, branches and calls, and two programs that must end in the fault state). Each result is compared with an independent reference model (`mips_ref.py`), which decodes the machine words itself and uses its own cycle counts. A test passes only if the stop reason, instruction count, cycle count, final PC, all 32 registers, HI, LO and all 32 RAM words are identical. A few registers are also compared with values worked out by hand. All 7 pass; the table is in `tests/RESULTS.md`.

The Harris & Harris program (`program.hex`) takes 18 instructions and 70 cycles and halts at PC 0x4C. The same counts were read from the snapshot RAMs on the board.

As a check of the tests themselves, 8 deliberately wrong versions of the RTL (wrong `slt` sign, `sra` without sign extension, inverted `sltu`, no halt on a branch to itself, `bne` illegal, `lb`/`lh` not sign-extended, a lost upper halfword in `sh`, an inverted divider compare) were each caught by at least one test; an unchanged copy still passed.

## Results from the comparison study
This core is the multi-cycle MIPS core of a controlled comparison of nine cores (MIPS, RISC-V and Arm integer subsets, each single-cycle, multi-cycle and pipelined), all built from the same textbook template. The study's RTL, scripts and raw data are in [mips-riscv-arm-3x3-fpga](https://github.com/mrakibrayhan/mips-riscv-arm-3x3-fpga) (Zenodo, all versions: [10.5281/zenodo.24186066](https://doi.org/10.5281/zenodo.24186066)). The numbers below are from that study. They use the CPU-only wrapper (no board extras), Cyclone IV E EP4CE6, Quartus 25.1std, Aggressive Area, a 4,096-word ROM and a 1,024-word RAM for CoreMark. The board build in this repository has extra logic (snapshot RAMs, ISSP, counters, clock divider), so its LE count is higher.

| Item | MIPS-MC |
|---|---|
| Logic elements (mean of 10 fitter seeds) | 1,409 ± 2 |
| Fmax, slow 85 °C model (10 seeds) | 47.1 ± 0.7 MHz |
| M9K blocks / multipliers | 22 (5 with the small memories) / 8 nine-bit |
| CPI on CoreMark (GCC -O2) | 3.97 |
| CoreMark/MHz, as compiled / without the NOPs after branches | 0.766 / 0.834 |
| CoreMark per kLE at Fmax (as compiled / without NOPs) | 25.6 / 27.9 |
| Board, 12.5 MHz: CoreMark cycles per iteration (as compiled) | 1,304,706, equal to the RTL simulation |
| Board power, RUN minus HOLD | 2.6 mA, 3.1 mW at 1.2 V |
| SkyWater 130 nm (synthesis only): area / Fmax | 0.0988 mm² / 102.5 MHz |

Cost of single features on the FPGA (logic elements saved and Fmax change when the feature is removed): shifter 388 LEs, Fmax +5.6 MHz; multiplier 258 LEs, 2.2 MHz lower (within the seed noise); byte and halfword access 92 LEs; ALU extensions 101 LEs. The divider adds 283 LEs and no CoreMark cycles.

Notes: the CoreMark runs are simulated and board cycle counts, not an EEMBC-certified score. "Without the NOPs after branches" removes the NOP that GCC puts after every branch for the MIPS ABI; this core has no delay slot, so that NOP only costs cycles.

## Limitations
- Subset ISA, no interrupts, no caches, no MMU, no floating point.
- Board build memory is small (128 instruction words, 32 data words).

## Related repositories
This is one of the individual processor projects on FPGA (MIPS-compatible, RISC-V and Arm-compatible, each as single-cycle, multi-cycle and pipelined):
- [mips-single-cycle-processor-on-fpga](https://github.com/mrakibrayhan/mips-single-cycle-processor-on-fpga)
- [mips-pipelined-processor-on-fpga](https://github.com/mrakibrayhan/mips-pipelined-processor-on-fpga)
- [mips-riscv-arm-3x3-fpga](https://github.com/mrakibrayhan/mips-riscv-arm-3x3-fpga): the nine cores together with the scripts and data of the comparison study

## License
MIT, see `LICENSE`.

## Trademarks
MIPS is a trademark of MIPS Technologies, Inc.; this project is an independent, educational, MIPS-*compatible* design and is not affiliated with or endorsed by them.

## Author
Md. Rakib Rayhan, Dept. of ECE, North South University. Research Assistant, Microprocessor, Embedded Systems and IoT Lab (MESIL).
