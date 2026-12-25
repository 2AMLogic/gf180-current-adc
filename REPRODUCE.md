# Reproducing the recorded results

Commands run from the repository root of a clean checkout. Each section says what
the run needs and whether it compares with a committed record or writes a new one.
Committed records are append-only evidence: compare a fresh run with them, do not
overwrite them.

## From a clean checkout, without the PDK

These need `uv`, `jq`, `git` and `python3`; the cocotb runs also need Icarus
Verilog (`iverilog`). `uv` fetches the klt build pinned in
[`layout/toolchain.json`](layout/toolchain.json), so the first run needs network
access.

| Result | Command | What it shows |
|---|---|---|
| Signoff records, analog DRC and LVS input hashes, tier report | `signoff/run_signoff.sh` | exit 0 is no drift. DRC is re-hashed and not re-run; the command-backed CI-run check of the item 10 attestations is carried, not re-run |
| The gate's detection of drift | `python3 signoff/test_signoff_gate.py` | the gate fails on each mutation it lists |
| Analog DRC, deck re-run | `klt drc --check layout/reports/current_adc_macro.drc.json --rerun` with the pinned klt | the curated deck reproduces the report. See [`signoff/README.md`](signoff/README.md), "Reproduce" |
| Analog LVS comparison | the command in [`signoff/README.md`](signoff/README.md), "Reproduce" | the comparison is byte-identical to `signoff/evidence/item4-analog.lvs.json` |
| Analog layout and its views | `uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py --out <scratch>` | compare the files in `<scratch>` with [`layout/build/`](layout/README.md) |
| Controller cocotb bench | `ci/run_fv_request.sh pass tb/current_adc_ctrl.fv_request.json` | the bench passes; writes no record |
| Mixed check, and its negative control | `ci/run_fv_request.sh pass sim/mixed-check/mixed_check.fv_request.json` and `ci/run_fv_request.sh fail sim/mixed-check/mixed_check.control.fv_request.json` | the check passes and the control fails; writes no record |
| `values.json` of the floor, transfer, input-node and comparator benches | `python3 sim/summarize_benches.py`, then `git diff` | the reduction of the committed reports, not a re-simulation |
| Figures derived in the spec and DR-0001 to DR-0004 | `python3 spec/decision-records/DR-0002-calc.py` | arithmetic from the stated inputs |

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs the gate, the
detection test, the two cocotb requests and the bench reducer's test.

The cocotb runs above do not write the append-only records. The runners that do
are `tb/run_functional.py` (which also runs the mutation pass) and
`sim/mixed-check/run_mixed_check.py`; they need a klt with the
`functional-verification` command and Icarus Verilog.

## Not reproducible from a clean checkout alone

All of these need the gf180mcuD PDK (open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, installed for example with `ciel`).

| Result | Also needs | How |
|---|---|---|
| Analog bench reports: `sim/floor/`, `sim/transfer/`, `sim/input-node/`, `sim/comparator/` | the Spot batch fleet (or ngspice and much more local time) | each directory's README gives its requests, klt version and invocation |
| Amplifier open loop, `sim/amp-open-loop/` | the batch fleet | [`sim/amp-open-loop/README.md`](sim/amp-open-loop/README.md) |
| Switch leakage, `sim/switch-leakage/` | ngspice for the typical-corner record, the batch fleet for the grids | [`sim/switch-leakage/README.md`](sim/switch-leakage/README.md) |
| Closed-loop probe, `sim/reports/analog_verification.json` | ngspice | `python3 sim/verify_analog_ngspice.py`, which overwrites the report |
| Native foundry DRC, `layout/reports/current_adc_macro.foundry_drc.json` | standalone KLayout | the arguments the record lists; [`signoff/README.md`](signoff/README.md) states its limits |
| Full layout verification | standalone KLayout, Icarus Verilog, a klt with `drc`, `lvs` and `socket-check` | `uv run --no-project --with klayout==0.30.14 python -I layout/verify_current_adc.py`, which overwrites the DRC and LVS reports |
| Synthesis and place-and-route responses, `flow/reports/` | Yosys, OpenROAD | [`flow/README.md`](flow/README.md). The netlist is not byte-stable across tool versions |
| The CI run cited by the item 10 attestations | network access to the GitHub API | `python3 -I signoff/check_ci_run.py --run 51775883513 --sha fe617ac0bd67a1f6789f83a10866dbb8e5c4d383` |

Nothing has been measured in silicon; `measurements/` is empty.
