# Record 20261208-064001-7c9e6d9e (`current_adc_ctrl` functional verification & mutation testing)

- **Record ID**: `20261208-064001-7c9e6d9e.current_adc_ctrl.functional_verification`
- **Verdict**: **PASS** — `5/5` cocotb tests passed; mutation testing killed **`35/35`** valid mutants (`survived_count = 0`, `rejected_count = 0`, score `1.0`).
- **Pattern provenance**: `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/`).

## Supersedes

`20261208-053808-1d355af5` -- its reports named per-mutant transcripts and run artifacts that the harness deleted before the record was committed (issue #23), so no kill could be read back and no recorded sha256 checked; same RTL, bench and proposals, and this record carries those artifacts

## Per-Test Results (`results_icarus.xml`)

| Test | Status | Sim time (ns) |
|---|---|---|
| `test_start_and_done_hold` | passed | 7375.0 |
| `test_width_exact_counts` | passed | 19349300.0 |
| `test_overflow_and_row8_ceiling` | passed | 18210190.8 |
| `test_restart_during_conversion` | passed | 1683225.0 |
| `test_range_select` | passed | 24425.0 |

## Measurements (`MEASURE` lines from the cocotb test log)

- MEASURE: R2 overflow at 19.8 MHz: start-to-done 1.6559 ms (Row 8 bound 20.0 ms)
- MEASURE: R1 overflow at 19.8 MHz (Row 8 worst case): start-to-done 16.5506 ms (Row 8 bound 20.0 ms)

## Mutation Kill Table by Behaviour (`tb/current_adc_ctrl.mutation_proposals.json`)

| Behaviour | # | Location | Status | Killed by |
|---|---|---|---|---|
| `start` | 1 | `rtl/current_adc_ctrl.sv:151` | killed | `test_start_and_done_hold` |
| `start` | 2 | `rtl/current_adc_ctrl.sv:149` | killed | `test_start_and_done_hold` |
| `start` | 3 | `rtl/current_adc_ctrl.sv:170` | killed | `test_start_and_done_hold` |
| `done` | 4 | `rtl/current_adc_ctrl.sv:204` | killed | `test_start_and_done_hold` |
| `done` | 5 | `rtl/current_adc_ctrl.sv:228` | killed | `test_width_exact_counts` |
| `done` | 6 | `rtl/current_adc_ctrl.sv:158` | killed | `test_start_and_done_hold` |
| `done` | 7 | `rtl/current_adc_ctrl.sv:158` | killed | `test_start_and_done_hold` |
| `done` | 8 | `rtl/current_adc_ctrl.sv:209` | killed | `test_start_and_done_hold` |
| `overflow` | 9 | `rtl/current_adc_ctrl.sv:192` | killed | `test_width_exact_counts` |
| `overflow` | 10 | `rtl/current_adc_ctrl.sv:196` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 11 | `rtl/current_adc_ctrl.sv:195` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 12 | `rtl/current_adc_ctrl.sv:197` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 13 | `rtl/current_adc_ctrl.sv:219` | killed | `test_width_exact_counts` |
| `overflow` | 14 | `rtl/current_adc_ctrl.sv:221` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 15 | `rtl/current_adc_ctrl.sv:220` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 16 | `rtl/current_adc_ctrl.sv:222` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 17 | `rtl/current_adc_ctrl.sv:158` | killed | `test_overflow_and_row8_ceiling` |
| `overflow` | 18 | `rtl/current_adc_ctrl.sv:203` | killed | `test_start_and_done_hold` |
| `overflow` | 19 | `rtl/current_adc_ctrl.sv:216` | killed | `test_width_exact_counts` |
| `width` | 20 | `rtl/current_adc_ctrl.sv:202` | killed | `test_start_and_done_hold` |
| `width` | 21 | `rtl/current_adc_ctrl.sv:209` | killed | `test_start_and_done_hold` |
| `width` | 22 | `rtl/current_adc_ctrl.sv:189` | killed | `test_start_and_done_hold` |
| `width` | 23 | `rtl/current_adc_ctrl.sv:226` | killed | `test_width_exact_counts` |
| `width` | 24 | `rtl/current_adc_ctrl.sv:232` | killed | `test_width_exact_counts` |
| `restart` | 25 | `rtl/current_adc_ctrl.sv:136` | killed | `test_restart_during_conversion` |
| `restart` | 26 | `rtl/current_adc_ctrl.sv:142` | killed | `test_start_and_done_hold` |
| `restart` | 27 | `rtl/current_adc_ctrl.sv:143` | killed | `test_overflow_and_row8_ceiling` |
| `restart` | 28 | `rtl/current_adc_ctrl.sv:144` | killed | `test_start_and_done_hold` |
| `restart` | 29 | `rtl/current_adc_ctrl.sv:145` | killed | `test_start_and_done_hold` |
| `restart` | 30 | `rtl/current_adc_ctrl.sv:146` | killed | `test_restart_during_conversion` |
| `restart` | 31 | `rtl/current_adc_ctrl.sv:147` | killed | `test_restart_during_conversion` |
| `range_select` | 32 | `rtl/current_adc_ctrl.sv:141` | killed | `test_restart_during_conversion` |
| `range_select` | 33 | `rtl/current_adc_ctrl.sv:190` | killed | `test_start_and_done_hold` |
| `range_select` | 34 | `rtl/current_adc_ctrl.sv:216` | killed | `test_width_exact_counts` |
| `range_select` | 35 | `rtl/current_adc_ctrl.sv:184` | killed | `test_range_select` |

| Behaviour | Proposals | Killed | Survived |
|---|---|---|---|
| `start` | 3 | 3 | 0 |
| `done` | 5 | 5 | 0 |
| `overflow` | 11 | 11 | 0 |
| `width` | 5 | 5 | 0 |
| `restart` | 7 | 7 | 0 |
| `range_select` | 4 | 4 | 0 |

## Survivors

None: every valid proposal was killed (derived from the per-proposal statuses above).

## Artifacts (`run/`, `mut/`)

Every artifact the two reports name is kept byte-exact as `klt` wrote it, so each recorded `sha256` verifies against the file it names: 3 under `run/` (the baseline behind `fv_response.json`) and 38 under `mut/` (the mutation run behind `mutation_response.json`). Each built mutant's own transcript is the `log_path` it names, `mut/mutants/mutant_<#>.log`. The top-level `results_icarus.xml` is the host-path-redacted reading copy of `run/results_icarus.xml`; build products are not kept.

- **Tool versions**: `klt 0.10.1.dev1163+g5cdd0cf3b9dc`; `icarus` `13.0`; cocotb `2.0.1`; `random_seed = 6`
- **RTL under test**: `9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7`
- **Base commit at run start**: `7c9e6d9e126bb80677557f6c432eb6db8af3f576`
- **Timestamp (UTC)**: `2026-12-08T06:40:01Z`
- **Reproduce**: `python3 tb/run_functional.py`
