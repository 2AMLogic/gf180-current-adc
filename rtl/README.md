# rtl — Synthesizable Digital Controller & Run-3 `CS_N_AUX` Peripheral Wrapper

Synthesizable SystemVerilog RTL driving the pad-free `current_adc_macro` analog hard macro:

- `current_adc_ctrl.sv`: Synchronous conversion FSM with 2-FF `ASYNC_REG` metastability synchronizer on `comp_out`, `/10` R1 clock divider (`2 MHz` @ `20 MHz`), CTS-safe negedge-enabled `/1` R2 clock gate (`clk & r2_gate_neg_q`), `15-bit` unsigned saturating counter (`count[14:0]` + `ovf` saturating at `32,767` on the `32,768`-th count clock), comparator SR-latch reset clear strobe, and glitch-free `f_out` pulse output (`DR-0004` §2.2: `1` pulse per count clock during a conversion, `N` pulses == `count`, stopping at `32,768` pulses on overflow).
- `current_adc_aux_regs.sv`: Drop-in `gf180-ws-run3` `CS_N_AUX` (`spi_reg_bridge.sv`) 7-bit register wrapper (`0x30..0x34`, `ID = 0xC1`) exposing `!busy`-guarded `CTRL` (`START`, `RANGE[1:0]`), 2-FF synchronized `STATUS`, `COUNT_LO`, `COUNT_HI`, and `f_out` (for `freq_counter.osc_in[k]`).
