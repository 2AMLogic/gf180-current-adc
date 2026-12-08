# Input-node voltage across the input range: fleet run record

`v(i_in) - vbias` while the integrator ramps, for 100 pA to 1 uA, `vbias` 0.9 V and 1.1 V, at 3 process corners (typical, ss, ff) x 5 (temperature, supply) points (2.97 V at -40/125 C, 3.3 V at 27 C, 3.63 V at -40/125 C): 150 units in one `klt sim` request. Feeds spec Row 7 (DRAFT candidate: `vbias +/- 50 mV`).

Recorded results here are append-only. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`.

| Field | Value |
|---|---|
| Netlist | `input-node.spice` (includes `design/current_adc_macro.spice` and, through it, `design/vendor/comparator.spice`; no `.control`) |
| Requests | `input-node.request.json` (PVT grid), `input-node.control.request.json` (negative control) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`report.json` `provenance.pdk`) |
| Engine | ngspice 47, `batch` backend (`aws-batch-fleet`); grid jobs `klt-sim-d087535072c3`, `klt-sim-f0ba061626d7`, `klt-sim-9c1646c31775`, `klt-sim-4930bb4dd5b1`, `klt-sim-71f842945fcc`, `klt-sim-f13460b8dbb9`; control job `klt-sim-9834a72619b2` (`environment.remote`) |
| Client | `klayout-tools==0.10.0` via `uvx` (`runner_klt_version = 0.10.0`, `runner_compatibility = match` in each report). This host's own `klt` is 0.10.1.dev1191; it was used for `--dry-run`, local single-unit probes and `--check` only. PR #10 recorded the fleet runner refusing a 0.10 client at 0.9.x; at this date the runner is 0.10.0 and accepts it. |
| Invocation | `uvx --from "klayout-tools==0.10.0" klt sim --batch-set <requests> --max-in-flight 2 --capacity-retries 3 --wait-for-capacity 600 --max-units-per-job 25 --portable-paths -o <dir>` |
| Date | 2026-12-08 |
| Netlist level | schematic only; no extracted (PEX) run |
| Output | `report.json`, `control.report.json`, `values.json` |

## Measurements

`dv_in_mv = (v(i_in) at the moment amp_out crosses vbias + 100 mV) - vbias`, in mV. This is the steady-state ramp only; reset-switch injection and the first strobe are outside it.

## Results

| Input | `v(i_in) - vbias` over 30 units each |
|---|---|
| 100 pA | -0.007 .. +0.003 mV |
| 1 nA | -0.029 .. +0.015 mV |
| 10 nA | -0.163 .. +0.010 mV |
| 100 nA | -0.215 .. +0.158 mV |
| 1 uA | -1.486 .. -0.662 mV |

Every unit is within 1.5 mV of `vbias`, inside the Row 7 candidate of +/- 50 mV with margin. That is the loop error of the ramp only; amplifier input offset is not in this number (the simulated amplifier has no mismatch), so it does not substitute for the Row 7 offset allowance.

## Negative control

`input-node.control.request.json` repeats the same measurements with every corner on the typical model sections and the process names kept. Its cross-process spread check (`*_process_spread`, a `derive` over the `process` axis) must fail, and does: `control.report.json` status `fail`, that check `fail`, every corner `pass`. The grid request carries the same check and it passes, so the check tells a real process axis from a collapsed one.

## klt sim --check

The three repo-side `environment.netlist_closure` entries (the deck, `design/current_adc_macro.spice`, `design/vendor/comparator.spice`) are `OK`. The verdict is `indeterminate`, not `pass`, because the fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and its content is not recorded; `sim/amp-open-loop/report.json` and `sim/switch-leakage/ffss/report.json` give the same verdict. The macro does not simulate without that file (it carries the PDK `.param`s), so this closure cannot be made fully hashable from this repo. `--check` also prints `[DRIFTED] environment.netlist_identity` with `expected: None, actual: None` on these reports. Both are listed as tool gaps in the PR.

## Notes

- Typical, ss and ff only (not fs/sf) and five (T, supply) points, not the full 45-point grid, to bound the unit count; the process-axis check groups on each point.
- Reset-switch injection and strobe-time transients on `i_in` are not measured here (Row 7's remaining uncomputed terms).
- The transient started from reset at `vbias`; no case of the amplifier railing was seen (all 150 units reached the crossing).

## SHA-256

```
a675542c48accf0f0368f0fdd79011c54effed608182b67b27ff7c6fee7966b3  control.report.json
6d653a0e31609ac710fb4fb542bbaf8df24f180a5b2a84dc6b7283633600e8e3  input-node.control.request.json
a12ead89907bbe4e5ae080c8b700f94992f1c9614361512680482e1f7093f029  input-node.request.json
674f5b984e80d8632bed4b870b35354e69f9dfe1ef58f42b4691bb84bb9309f8  input-node.spice
2fc88bbd86a25a511c7b2314a01de65a61dcf88dcc6ff640e0dc6d12c842a1c1  report.json
c70ef28c5e70112e582be759782cd57486dc08b6a49d4d1c0f613ef80917cf32  values.json
```
