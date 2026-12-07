# rtl — Synthesizable Digital Controller (`current_adc_ctrl`)

Synthesizable SystemVerilog conversion FSM and 15-bit saturating counter driving the pad-free `current_adc_macro` analog hard macro.

## Pinned Pattern Reference

Digital controller + `klt functional-verification` / mutation-testing structure taken by pinned reference (not file copy) from:
- **`2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89`** (`design/sar-logic/`, recorded in `reuse.lock.json` and `CLAUDE.md`).

## Port List (`rtl/current_adc_ctrl.sv`)

The block has no serial interface (`spec/target-spec.md` §4, `DR-0003`, `DR-0004` §1.3). Every port of `current_adc_ctrl` traces to an authoritative spec section, decision record, or internal `current_adc_macro` socket pin:

| Port | Dir | Width | Domain / Role | Authority |
|---|---|---|---|---|
| `clk` | `input` | 1 | `20 MHz ± 1 %` conversion & counter clock | `spec/target-spec.md` §4, Row 9 |
| `rst_n` | `input` | 1 | Active-low digital controller reset (`rst_sw = 1`, `done/ovf/count = 0`) | `DR-0005` (`Status: proposed`) |
| `start` | `input` | 1 | Rising-edge conversion trigger (idle or mid-conversion restart); latches `range[1:0]` | `spec/target-spec.md` §4, `DR-0005`, `#6` |
| `range` | `input` | 2 | Range select (`00` = R1 `/10`, `01` = R2 `/1`, `10`/`11` = R3 draft `/1` with `11` treated as `10`) | `spec/target-spec.md` §4, `DR-0002` §4 |
| `done` | `output` | 1 | Conversion complete (`count` and `ovf` valid and held until next `start` rising edge) | `spec/target-spec.md` §4 |
| `ovf` | `output` | 1 | Below-floor overflow flag (rises on the `32,768`-th count clock when no trip occurred) | `spec/target-spec.md` §4, Row 10 |
| `count` | `output` | 15 | Unsigned cycle count (`1 .. 32,767`; saturates at `32,767` with `ovf = 1` on `32,768`-th pulse) | `spec/target-spec.md` §4, Row 10, `DR-0002` §4 |
| `f_out` | `output` | 1 | Conversion pulse train (`1` pulse per count clock during conversion; `N` pulses == `count`, `32,768` on `ovf`) | `DR-0004` §2.2 (`Status: proposed`) |
| `busy` | `output` | 1 | Active-high conversion-in-progress status (`state != ST_IDLE`) | `DR-0005` (`Status: proposed`) |
| `rst_sw` | `output` | 1 | Internal macro integrator reset switch gate (`1` = discharge to `vbias`, `0` = integrate) | `layout/build/current_adc_macro.socket.json` |
| `range_r2` | `output` | 1 | Internal macro MIM capacitor bank select (`0` = R1 `0.7706 pF`, `1` = R2 `7.7058 pF`) | `layout/build/current_adc_macro.socket.json` |
| `comp_clk` | `output` | 1 | Internal macro StrongARM comparator regeneration & reset-clear clock | `layout/build/current_adc_macro.socket.json` |
| `comp_out` | `input` | 1 | **Internal comparator-trip input** from `current_adc_macro` (not a die pad; 2-FF `ASYNC_REG` synchronized inside `current_adc_ctrl`) | `layout/build/current_adc_macro.socket.json`, `#6` |
| `comp_outb` | `input` | 1 | Internal complementary comparator latch output from `current_adc_macro` (not a die pad; tied off cleanly for lint) | `layout/build/current_adc_macro.socket.json` |

## Key Implementation Notes

- **Internal comparator-trip input (`comp_out`)**: Driven by `comparator_dut`'s NOR SR latch inside `current_adc_macro` and synchronized by a 2-FF `ASYNC_REG` chain (`comp_meta_q -> comp_sync_q`) before fanning out to the FSM, counter, and switch controls.
- **Latency cancellation (`R2_HEADSTART = 3`)**: On R2 (`count` clock = `clk`), releasing `rst_sw` 3 `clk` cycles before enabling `r2_active_q` cancels the fixed comparator + 2-FF synchronizer pipeline latency so `count` carries no additive offset while `f_out` pulses remain strictly equal to `count`.
- **Glitch-free R2 pulse gating**: `r2_gate_neg_q` captures `r2_active_q` on `negedge clk` (while `clk == 0`), so `r2_pulse = clk & r2_gate_neg_q` emits runt-free full half-period pulses without combinational clock-inverter races.
