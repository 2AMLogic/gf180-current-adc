# rtl — Synthesizable Digital Controller

Synthesizable SystemVerilog RTL driving the pad-free `current_adc_macro` analog hard macro:

- `current_adc_ctrl.sv`: Synchronous conversion FSM with 2-FF `ASYNC_REG` metastability synchronizer on `comp_out`, `/10` R1 clock divider (`2 MHz` @ `20 MHz`), CTS-safe negedge-enabled `/1` R2 clock gate (`clk & r2_gate_neg_q`), `15-bit` unsigned saturating counter (`count[14:0]` + `ovf` saturating at `32,767` on the `32,768`-th count clock), comparator SR-latch reset clear strobe, and glitch-free `f_out` pulse output (`DR-0004` §2.2: `1` pulse per count clock during a conversion, `N` pulses == `count`, stopping at `32,768` pulses on overflow).
- The block has no serial interface (`spec/target-spec.md` §4, DR-0003, DR-0004 §1.3); the register wrapper was removed. `R2_HEADSTART` cancels the fixed comparator-synchronizer latency on R2 so `count` carries no additive offset while `f_out` pulses still equal `count`.
