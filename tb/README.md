# tb — Digital Controller Functional Verification & Mutation Suite (`klt functional-verification`)

Canonical digital functional-verification and mutation-testing harness for `rtl/current_adc_ctrl.sv` (issue #6, following `CLAUDE.md` "Harness bootstrap" and pinned `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89`, `design/sar-logic/tb/`).

- `current_adc_ctrl.fv_request.json`: `klt functional-verification` request (`engine: "icarus"`, `hdl_toplevel: "current_adc_ctrl"`, `random_seed: 6`).
- `test_current_adc_ctrl.py`: Cocotb 2.x bench exercising ratified digital rows (Rows 8–10, `spec/target-spec.md` §4, `DR-0002` §4) plus proposed ports (`DR-0004` `f_out`, `DR-0005` `rst_n`/`busy`):
  - `test_start_and_done_hold`: rising-edge `start`, `done == 0` while busy, `count`/`ovf` hold until next `start`.
  - `test_width_exact_counts`: 15-bit unsigned `count == N` and `ovf == 0` for `N in {1, 100, 10000, 16271, 32767}`.
  - `test_overflow_and_row8_ceiling`: `ovf` and `done` rise on the `32,768`-th count clock on both R2 (`clk`) and R1 (`clk/10`); worst-case R1 overflow at `19.8 MHz` (`T_clk = 50.505 ns`) completes in `16.55 ms <= 20.0 ms` (Row 8).
  - `test_restart_during_conversion`: mid-conversion `start` rising edge abandons active run with no stale `count` or `ovf`.
  - `test_range_select`: `range[1:0]` sampled at `start` rising edge only; `00` = `clk/10`, `01` = `clk`, `11` behaves as `10`.
- `current_adc_ctrl.mutation_proposals.json`: 7 byte-exact RTL mutation proposals covering every behaviour above (`0` survivors).
- `run_functional.py`: Executes baseline + `--mutations` via `klt functional-verification` and writes an append-only record under `tb/reports/<rid>/`.

> **Relationship to `verification/`**: `tb/` is the canonical `klt functional-verification` digital controller bench prescribed by `CLAUDE.md` and issue #6 (`hdl_toplevel: "current_adc_ctrl"`). `verification/` is an auxiliary mixed-signal SystemVerilog behavioral-integrator smoke wrapper (`tb_current_adc.sv` + `test_current_adc.py`).
