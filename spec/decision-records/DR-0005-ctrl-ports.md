# DR-0005: Digital controller reset, busy status, and mid-conversion restart

- **Status**: proposed
- **Date**: 2026-12-07
- **Decided by**: Builder/Doctor agent, PR #19 (`Part of #6`), reconciling
  `rtl/current_adc_ctrl.sv` boundary ports with [`spec/target-spec.md`](../target-spec.md) §4
  and issue #6's restart criterion.
- **Related**: [`spec/target-spec.md`](../target-spec.md) §4 (block port list),
  [DR-0002](DR-0002-range-and-floor.md) §4 (counter width, divider, saturation),
  [DR-0003](DR-0003-reuse.md) §5 (controller reuse pattern from `gf180-sar-adc`),
  [DR-0004](DR-0004-die-interface.md) §2.2 (`f_out` pulse output).

## Context

[`spec/target-spec.md`](../target-spec.md) §4 defines the block's functional
control and readout signals (`clk`, `start`, `range[1:0]`, `done`, `ovf`,
`count[14:0]`), and [DR-0004](DR-0004-die-interface.md) (`Status: proposed`)
adds `f_out` for the shared Run 3 die counter. Neither §4 nor DR-0001..DR-0004
names a digital reset input or an active-conversion status output, while issue
#6 notes:

- No `reset` pin exists in the ratified §4 table; "reset during a conversion"
  means a new rising edge on `start` while a conversion is running abandons the
  active run and begins a fresh conversion with no stale `count` or `ovf`.
- Adding a hardware reset port (or any port outside §4 and DR-0004) requires a
  decision record rather than silent addition.

In standard-cell ASIC synthesis and static timing analysis (`gf180mcu_fd_sc_mcu7t5v0`
on the shared Run 3 die), sequential flip-flops (`state`, `count`, `done`, `ovf`,
`rst_sw`, `r1_pulse_q`, `r2_active_q`, `r2_gate_neg_q`, `comp_meta_q`,
`comp_sync_q`) cannot rely on simulation-only `initial` blocks to power up in a
deterministic idle state (`rst_sw = 1`, `f_out = 0`, `done = 0`). Likewise,
because `done` holds `1` after a conversion until the next `start` rising edge
(and is `0` both before the first conversion and during an active conversion),
die-level integration logic benefits from a direct combinational `busy` flag
(`state != ST_IDLE`).

## 1. Decision

1. **Proposed digital controller ports (`rst_n`, `busy`)**:
   - `rst_n` (`input`, active-low digital reset): initializes all sequential
     elements of `current_adc_ctrl` to `ST_IDLE` (`rst_sw = 1`, `f_out = 0`,
     `comp_clk = 0`, `done = 0`, `ovf = 0`, `count = 15'd0`). Connected at die
     level to the digital core reset net; adds no die bond pad and no serial
     interface.
   - `busy` (`output`, active-high conversion-in-progress status):
     combinational `state != ST_IDLE` (`1` throughout `ST_RESET` and
     `ST_INTEGRATE`, `0` in `ST_IDLE`). Adds no control path and does not alter
     `done`, `ovf`, `count[14:0]`, or `f_out`.
2. **Mid-conversion `start` rising-edge restart (`#6`)**:
   - Independently of `rst_n`, a rising edge on `start` (`start & ~start_d`) in
     **any** controller state (`ST_IDLE`, `ST_RESET`, or `ST_INTEGRATE`)
     immediately abandons any in-progress conversion, closes `rst_sw <= 1'b1`,
     stops count-clock pulses (`r1_pulse_q <= 1'b0`, `r2_active_q <= 1'b0`),
     clears `done <= 1'b0`, `ovf <= 1'b0`, and `count <= 15'd0`, re-samples
     `range[1:0]` at that rising edge, and begins a full `RESET_CYCLES`
     integrator discharge (`ST_RESET`) before integrating the new conversion.
   - Changing `range[1:0]` while converting *without* a rising edge on `start`
     has no effect.

## 2. Spec impact

- **No ratified row or numerical bound in [`spec/target-spec.md`](../target-spec.md)
  is relaxed or modified.**
- When ratified, `rst_n` and `busy` are appended to [`spec/target-spec.md`](../target-spec.md)
  §4 alongside DR-0004's `f_out`, and the mid-conversion `start` restart rule
  is stated explicitly under `start`.
