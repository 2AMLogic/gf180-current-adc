# Record 20261207-235104-6ce20e9d (`current_adc_ctrl` functional verification & mutation testing)

- **Record ID**: `20261207-235104-6ce20e9d.current_adc_ctrl.functional_verification`
- **Verdict**: **PASS** — `5/5` cocotb tests passed; mutation testing killed **`7/7`** valid mutants (`survived_count = 0`, score `1.0`).
- **Pattern provenance**: `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/`).

## Per-Test Results (`results_icarus.xml`)

| Test | Status | Sim time (ns) |
|---|---|---|
| `test_start_and_done_hold` | passed | 2950.0 |
| `test_width_exact_counts` | passed | 2962750.0 |
| `test_overflow_and_row8_ceiling` | passed | 18207160.5 |
| `test_restart_during_conversion` | passed | 1655300.0 |
| `test_range_select` | passed | 14700.0 |

## Per-Behaviour Mutation Kill Table (`current_adc_ctrl.mutation_proposals.json`)

| # | Location | Status | Killed by |
|---|---|---|---|
| 1 | `rtl/current_adc_ctrl.sv:136` | killed | `-` |
| 2 | `rtl/current_adc_ctrl.sv:141` | killed | `-` |
| 3 | `rtl/current_adc_ctrl.sv:189` | killed | `-` |
| 4 | `rtl/current_adc_ctrl.sv:192` | killed | `-` |
| 5 | `rtl/current_adc_ctrl.sv:204` | killed | `-` |
| 6 | `rtl/current_adc_ctrl.sv:216` | killed | `-` |
| 7 | `rtl/current_adc_ctrl.sv:219` | killed | `-` |

- **Survivors**: `0` (`survived_count = 0`).
- **Tool versions**: `klt 0.10.0`; `icarus` `13.0`; cocotb `2.1.0`; `random_seed = 6`.
- **Base commit at run start**: `6ce20e9d9c96f8ace5c3a70b3d950eae9e81b8b3`
- **Timestamp (UTC)**: `2026-12-07T23:51:04Z`
- **Reproduce**: `python3 tb/run_functional.py`
