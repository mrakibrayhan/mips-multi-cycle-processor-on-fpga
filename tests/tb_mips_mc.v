// tb_mips_mc.v - self-contained testbench for cpu_core_mips_mc (run by run_tests.py).
// Reads program.hex / data.hex from the current directory (the core's default INIT_FILE / DATA_FILE),
// holds reset for 40 clocks (the register file clears itself while reset is high), runs until halt or fault
// (200,000-cycle timeout) and prints one RESULT line, 32 registers, HI/LO and the 32 RAM words.
`timescale 1ns/1ps
module tb_mips_mc;
  reg clk = 0, rst = 1;
  wire halted, fault, retire, zero, view_rdy, tr_regw, tr_memw, tr_hiw, tr_low;
  wire [31:0] pc, instr, hi, lo, dbg_val, tr_wd, tr_adr, tr_mdata;
  wire [4:0] state, tr_wa;
  wire [1:0] tr_msize;
  cpu_core_mips_mc #(.DBG_EN(0)) dut (
    .clk(clk), .rst(rst), .halted(halted), .fault(fault), .retire(retire), .pc(pc), .instr(instr), .hi(hi), .lo(lo),
    .state(state), .zero(zero), .freeze(1'b0), .view_rdy(view_rdy), .dbg_idx(6'd0), .dbg_val(dbg_val),
    .tr_regw(tr_regw), .tr_wa(tr_wa), .tr_wd(tr_wd), .tr_memw(tr_memw), .tr_adr(tr_adr), .tr_mdata(tr_mdata),
    .tr_msize(tr_msize), .tr_hiw(tr_hiw), .tr_low(tr_low));
  always #5 clk = ~clk;                       // 100 MHz in simulation; only cycle counts matter

  integer cycles = 0, retires = 0, n, i;
  always @(posedge clk) if (!rst && !halted && !fault) begin
    cycles  <= cycles + 1;
    if (retire) retires <= retires + 1;
  end

  initial begin
    repeat (40) @(posedge clk);
    rst <= 0;
    for (n = 0; n < 200000 && !halted && !fault; n = n + 1) @(posedge clk);
    repeat (3) @(posedge clk);
    $display("RESULT halted=%0d fault=%0d timeout=%0d instructions=%0d cycles=%0d pc=%h",
             halted, fault, (!halted && !fault), retires, cycles, pc);
    for (i = 0; i < 32; i = i + 1) $display("R %0d %h", i, dut.dp.rf.rf1[i]);
    $display("HI %h", hi);
    $display("LO %h", lo);
    for (i = 0; i < 32; i = i + 1) $display("M %0d %h", i, dut.mem.ram[i]);
    $finish;
  end
endmodule
