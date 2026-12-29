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

## Supersession (deck comment and an unused element, 2026-12-08)

`report.json` is append-only: its `environment.netlist_closure` and the SHA-256 block above pin the deck as it was run, `674f5b984e80d8632bed4b870b35354e69f9dfe1ef58f42b4691bb84bb9309f8`. In that deck the comment above the reference source named two crossing levels, `vbias + 50 mV` and `vbias + 150 mV`; the deck defined `thr_a = vbias + 50 mV` and `thr_m = vbias + 100 mV`, and only `thr_m` is read: neither `input-node.request.json` nor its control references `thr_a`, and `dv_in_mv` is taken at the `thr_m` crossing (Measurements above). Both are corrected (issue #27): the comment names the one level the bench uses, and the line `Bthra thr_a 0 V=v(vbias)+0.05` is removed. The committed deck is now `bed4305225b8f9bff8e484b28175abd42ef34e7397425aa274425c0e8340f0b1`.

Against the pinned deck (`50ede36:sim/input-node/input-node.spice`) the non-comment statements differ by that one removed line, an ideal voltage source on a node with no other connection and no measurement, so no recorded value can depend on it. As a check, one unit (`typical/vbias=0.900_vdd=3.300_viin_na=1000.000_vr2sel=1.000V/27C`: the committed request with that unit kept alone and its process-spread check dropped, which one unit cannot carry) was run locally with both decks (`klt sim --backend local`, ngspice 47): `t_a`, `v_in_at_ramp`, `v_bias_ref` and `dv_in_mv` are identical across the two decks and equal to the committed corner. The grid was not re-run, and that local run is a check, not a record; it is not committed. `klt sim --check` on the committed `report.json` now reports the deck entry (`netlist_closure[0]`) as drifted for this reason alone; the other entries and the verdict are as recorded above, and the SHA-256 block keeps the as-run hash.

## Solver tolerances (issue #67)

`input-node.tol.spice` (the bench deck plus one `.options` line) sets `reltol = 5e-7`, `vntol = 1e-7` V, `abstol = 1e-14` A. Sizing, to resolve 1 uV at the input node: the band is `reltol * |v(i_in)| + vntol`, which is at most `5e-7 * 1.1 + 1e-7 = 0.65 uV` for `vbias` up to 1.1 V. `abstol` is 10 fA, 1e-4 of the smallest input current (100 pA). `input-node.halftol.spice` halves all three for the typical-control halving check.

**Status (2026-12-29): these tolerances still have no recorded run.** Every number above this section, and `values.json`, comes from `report.json` and `input-node.spice`, which sets no tolerances. Whether any of those readings is above or below a solver band is not known; they must not be read as resolved. Row 7 is therefore still described only by the default-tolerance record above, and how many of its readings are above a solver band is not known. `input-node.tol.spice` (SHA-256 `2747ab59a43487d5ac43a6b1ce1e5d7632cbac5dde935ec4911b13b31ad75dd7`) is run by `input-node.tol.request.json`, `input-node.tol.control.request.json` and, halved, `input-node.halftol.control.request.json`, each with `timeout_s = 130`. Their records (`tol.report.json`, `control.tol.report.json`, `control.halftol.report.json`, `values.tol.json`) are not committed: on 2026-12-25 and again on 2026-12-29 the Spot fleet did not launch enough of the jobs for lack of capacity. Issue #67 stays open for them.

## Supersession (switch junction declarations, DR-0007)

`report.json` and `control.report.json` ran on a `design/current_adc_macro.spice` that declared
the three integrator switches' junctions smaller than the layout draws. [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declarations
to the drawn sizes. The reports are not re-run and stay as recorded; every figure above is from
the earlier netlist. The junction leakage is a current into the input node, about 0.1 pA more at
125 °C with the drawn sizes at the one measured corner, against input currents of 100 pA and up,
and no change is claimed either way: nothing here was re-run.
