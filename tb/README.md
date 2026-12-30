# tb — Digital Controller Functional Verification & Mutation Suite (`klt functional-verification`)

Canonical digital functional-verification and mutation-testing harness for `rtl/current_adc_ctrl.sv` (issue #6, following `CLAUDE.md` "Harness bootstrap" and pinned `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89`, `design/sar-logic/tb/`).

- `current_adc_ctrl.fv_request.json`: `klt functional-verification` request (`engine: "icarus"`, `hdl_toplevel: "current_adc_ctrl"`, `random_seed: 6`).
- `test_current_adc_ctrl.py`: Cocotb 2.x bench exercising ratified digital rows (Rows 8–10, `spec/target-spec.md` §4, `DR-0002` §4) plus proposed ports (`DR-0004` `f_out`, `DR-0005` `rst_n`/`busy`):
  - `test_start_and_done_hold`: rising-edge `start`, `done == 0` while busy, `count`/`ovf` hold until next `start`.
  - `test_width_exact_counts`: 15-bit unsigned `count == N` and `ovf == 0` for `N in {1, 100, 10000, 16271, 32767}` on R2 (`clk`) and for `N in {1, 32767}` on R1 (`clk/10`).
  - `test_overflow_and_row8_ceiling`: `ovf` and `done` rise on the `32,768`-th count clock on both R2 (`clk`) and R1 (`clk/10`); worst-case R1 overflow at `19.8 MHz` (`T_clk = 50,506 ps`, 19.7996 MHz) measured start-to-done and checked `<= 20.0 ms` (Row 8).
  - `test_sampled_overflow_boundary`: drives the comparator output 1 ns before and after 32,768 R2 count periods from integrator release, 1 ns before the corresponding R1 boundary (not yet synchronized at the decision), and two `clk` periods plus 1 ns before it (synchronized trip and saturation on the same decision). Checks the pulse total and latched result, including the final high phase on R2.
  - `test_restart_during_conversion`: mid-conversion `start` rising edge abandons the active run with no stale `count`, `ovf` or `done`; driven from a held saturated result, from INTEGRATE on both ranges, and from the RESET phase.
  - `test_range_select`: `range[1:0]` sampled at `start` rising edge only; `00` = `clk/10`, `01` = `clk`, `11` behaves as `10`.
- `current_adc_ctrl.mutation_proposals.json`: 36 byte-exact RTL mutation proposals, each tagged in `category` with the behaviour it breaks (`start`, `done`, `overflow`, `width`, `restart`, `range_select`).
- `run_functional.py`: Executes baseline + `--mutations` via `klt functional-verification` at the commit pinned in `layout/toolchain.json` (through `uvx`, the build `ci/run_fv_request.sh` runs, never a klt installed on the host) and writes an append-only record under `tb/reports/<rid>/` (`fv_response.json`, `results_icarus.xml`, `mutation_response.json`, `record.md`, plus `run/` and `mut/`: the results XML and build/test transcripts those reports name, each built mutant's transcript at `mut/mutants/mutant_<#>.log`, kept byte-exact as `klt` wrote them so every recorded `sha256` verifies and no `log_path` dangles). The record derives the survivor count from each proposal's own status, groups the kill table by behaviour, names any survivor, and copies the bench's `MEASURE` lines (Row 8 readings) out of the test log, and is refused if a report names an artifact the record does not carry or one that no longer hashes to its recorded digest. `sim/mixed-check/run_mixed_check.py` imports the klt resolution, the klt launch (`_run_fv`, which takes the request path it runs), the path redaction, the artifact keeping and the record verification from here (issue #88), and `sim/transfer-vbias/run_mixed_check_vbias.py` imports the same six in place of its own launch (issue #95), so the three record writers launch klt through one function.

The [six-test controller record](reports/20261230-030203-df35f09e/record.md) includes the 32,768th-decision case. Of the six tests, only
`test_sampled_overflow_boundary` caught the R1 saturation-priority mutant
(#36). All 36 mutants were killed.

## Bench hardening (2026-12-08)

The first bench (record `20261207-235104-6ce20e9d`, 7/7 killed) could not fail for a `start` edge that kept a stale `ovf`: `rtl/current_adc_ctrl.sv:143` mutated to `ovf <= ovf` survived it, because the bench only read `ovf` after a new trip, which cleared it. The bench now checks `done`, `ovf` and `count` on every `start` edge itself and on every `clk` of the RESET phase that follows, holds each result against the reading taken on the `done` edge, bounds every wait, and derives the R1 overflow wait from the Row 8 budget. The RTL is unchanged.
