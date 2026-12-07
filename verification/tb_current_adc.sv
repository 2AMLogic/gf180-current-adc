// SPDX-License-Identifier: Apache-2.0
//
// Mixed-signal verification harness for `current_adc_ctrl`, `current_adc_aux_regs`,
// and a SPICE-calibrated real-number behavioral model of `current_adc_macro`
// (C_R1 = 0.7706 pF, C_R2 = 7.7058 pF, V_trip = VDD/2, I_floor = 0.4 pA, plus
// `comparator_dut`'s true StrongARM + NOR SR latch memory).

`timescale 1ns/1ps
`default_nettype none

module current_adc_macro_behav (
    input  wire       rst_sw,
    input  wire       range_r2,
    input  wire       comp_clk,
    output logic      comp_out,
    output logic      comp_outb,
    input  real       i_in_amps,
    input  real       vbias_v,
    input  real       vdd_v,
    input  real       i_leak_amps,
    output real       v_amp_out
);

    localparam real C_R1_F = 0.770578e-12;
    localparam real C_R2_F = 7.705783e-12;

    real last_t_s;
    real v_ramp;
    real v_trip;

    logic prev_rst_sw;

    function automatic void update_ramp();
        real now_s;
        real dt_s;
        real c_eff;
        now_s = $realtime * 1.0e-9;
        dt_s  = now_s - last_t_s;
        if (dt_s < 0.0) dt_s = 0.0;
        c_eff = range_r2 ? C_R2_F : C_R1_F;
        if (rst_sw || prev_rst_sw) begin
            // While rst_sw is high (and right up to its falling edge), capacitor is held at vbias
            v_ramp = vbias_v;
        end else if (dt_s > 0.0) begin
            v_ramp = v_ramp + ((i_in_amps + i_leak_amps) * dt_s) / c_eff;
            if (v_ramp > vdd_v) v_ramp = vdd_v;
            if (v_ramp < 0.0)   v_ramp = 0.0;
        end
        prev_rst_sw = rst_sw;
        last_t_s    = now_s;
        v_amp_out   = v_ramp;
        v_trip      = 0.5 * vdd_v;
    endfunction

    initial begin
        last_t_s    = 0.0;
        prev_rst_sw = 1'b1;
        v_ramp      = 1.0;
        v_amp_out = 1.0;
        v_trip    = 1.65;
        // Intentionally initialize SR latch to `1` to verify `RESET` phase clears it!
        comp_out  = 1'b1;
        comp_outb = 1'b0;
    end

    always @(rst_sw or range_r2 or i_in_amps or vbias_v or vdd_v or i_leak_amps) begin
        update_ramp();
    end

    // `comparator_dut` StrongARM + NOR SR output latch: evaluates ONLY on posedge comp_clk
    // and holds its decision while comp_clk == 0!
    always @(posedge comp_clk) begin
        update_ramp();
        if (v_ramp >= v_trip) begin
            comp_out  <= #2.0 1'b1;
            comp_outb <= #2.0 1'b0;
        end else begin
            comp_out  <= #2.0 1'b0;
            comp_outb <= #2.0 1'b1;
        end
    end

endmodule

module tb_current_adc (
    input  wire        clk,
    input  wire        rst_n,

    // Direct block-level controller stimulus/outputs
    input  wire        start,
    input  wire  [1:0] range,
    output wire        done,
    output wire        ovf,
    output wire [14:0] count,
    output wire        f_out,
    output wire        busy,

    // Run-3 `CS_N_AUX` peripheral wrapper stimulus/outputs
    input  wire  [6:0] reg_addr,
    input  wire  [7:0] reg_wdata,
    input  wire        reg_we,
    output wire  [7:0] reg_rdata,
    output wire        aux_f_out,
    output wire        aux_done,
    output wire        aux_ovf,
    output wire [14:0] aux_count,

    // Select which controller drives the shared analog macro (`0` = direct, `1` = aux_regs)
    input  wire        use_aux_bus,

    // Scaled integer analog stimulus from cocotb:
    //   `i_in_fa`  : input current in femtoamperes (e.g., 1_250_000 = 1.25 nA)
    //   `vbias_mv` : vbias in millivolts (default 1000 = 1.000 V)
    //   `vdd_mv`   : VDD supply in millivolts (default 3300 = 3.300 V)
    //   `ileak_fa` : parasitic floor leakage in femtoamperes (default 400 = 0.4 pA)
    input  wire [63:0] i_in_fa,
    input  wire [15:0] vbias_mv,
    input  wire [15:0] vdd_mv,
    input  wire [31:0] ileak_fa,

    // Hardware pulse-counter verification probe on `active_f_out`
    input  wire        clr_pulse_cnt,
    output logic [17:0] fout_pulse_cnt
);

    wire direct_rst_sw, direct_range_r2, direct_comp_clk;
    wire aux_rst_sw, aux_range_r2, aux_comp_clk;
    wire comp_out, comp_outb;

    current_adc_ctrl #(
        .RESET_CYCLES (16)
    ) i_direct_ctrl (
        .clk       (clk),
        .rst_n     (rst_n),
        .start     (start),
        .range     (range),
        .done      (done),
        .ovf       (ovf),
        .count     (count),
        .f_out     (f_out),
        .busy      (busy),
        .rst_sw    (direct_rst_sw),
        .range_r2  (direct_range_r2),
        .comp_clk  (direct_comp_clk),
        .comp_out  (comp_out),
        .comp_outb (comp_outb)
    );

    current_adc_aux_regs #(
        .RESET_CYCLES (16)
    ) i_aux_regs (
        .clk       (clk),
        .rst_n     (rst_n),
        .addr      (reg_addr),
        .wdata     (reg_wdata),
        .we        (reg_we),
        .rdata     (reg_rdata),
        .f_out     (aux_f_out),
        .done      (aux_done),
        .ovf       (aux_ovf),
        .count     (aux_count),
        .rst_sw    (aux_rst_sw),
        .range_r2  (aux_range_r2),
        .comp_clk  (aux_comp_clk),
        .comp_out  (comp_out),
        .comp_outb (comp_outb)
    );

    wire macro_rst_sw   = use_aux_bus ? aux_rst_sw   : direct_rst_sw;
    wire macro_range_r2 = use_aux_bus ? aux_range_r2 : direct_range_r2;
    wire macro_comp_clk = use_aux_bus ? aux_comp_clk : direct_comp_clk;
    wire active_f_out   = use_aux_bus ? aux_f_out    : f_out;

    real i_in_amps, vbias_v, vdd_v, i_leak_amps, v_amp_out;
    always @(*) begin
        i_in_amps   = $itor(i_in_fa)  * 1.0e-15;
        vbias_v     = $itor(vbias_mv) * 1.0e-3;
        vdd_v       = $itor(vdd_mv)   * 1.0e-3;
        i_leak_amps = $itor(ileak_fa) * 1.0e-15;
    end

    current_adc_macro_behav i_macro (
        .rst_sw      (macro_rst_sw),
        .range_r2    (macro_range_r2),
        .comp_clk    (macro_comp_clk),
        .comp_out    (comp_out),
        .comp_outb   (comp_outb),
        .i_in_amps   (i_in_amps),
        .vbias_v     (vbias_v),
        .vdd_v       (vdd_v),
        .i_leak_amps (i_leak_amps),
        .v_amp_out   (v_amp_out)
    );

    // Exact rising-edge pulse counter on `active_f_out` (mimics `gf180-ws-run3` `freq_counter`)
    always @(posedge active_f_out or posedge clr_pulse_cnt) begin
        if (clr_pulse_cnt) begin
            fout_pulse_cnt <= 18'd0;
        end else begin
            fout_pulse_cnt <= fout_pulse_cnt + 18'd1;
        end
    end

endmodule

`default_nettype wire
