# Comparator offset and delay across the V_trip band: fleet run record

`comparator_dut` (vendored from `gf180-comparator` at `cc289f9b5237be377ef2224008f7a524d99616d4`, `design/vendor/comparator.spice`) on the macro's own bias generator, at 5 process corners x 3 temperatures and, for each supply, `V_trip = vdd / 2` plus the pinned 1.65 V point: (2.97 V: 1.485, 1.65), (3.3 V: 1.65), (3.63 V: 1.65, 1.815) = 75 units in one `klt sim` request. Feeds the [DR-0003](../../spec/decision-records/DR-0003-reuse.md) §3 supply-extreme gate.

Recorded results here are append-only. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`.

| Field | Value |
|---|---|
| Netlist | `comparator.spice` (includes `design/current_adc_macro.spice` and, through it, `design/vendor/comparator.spice`; no `.control`) |
| Requests | `comparator.request.json` (PVT grid), `comparator.control.request.json` (negative control) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`report.json` `provenance.pdk`) |
| Engine | ngspice 47, `batch` backend (`aws-batch-fleet`); grid jobs `klt-sim-d123037e6d2d`, `klt-sim-bac67acb7446`, `klt-sim-3056fb0bea57`; control job `klt-sim-404de8444e99` (`environment.remote`) |
| Client | `klayout-tools==0.10.0` via `uvx` (`runner_klt_version = 0.10.0`, `runner_compatibility = match` in each report). This host's own `klt` is 0.10.1.dev1191; it was used for `--dry-run`, local single-unit probes and `--check` only. PR #10 recorded the fleet runner refusing a 0.10 client at 0.9.x; at this date the runner is 0.10.0 and accepts it. |
| Invocation | `uvx --from "klayout-tools==0.10.0" klt sim --batch-set <requests> --max-in-flight 2 --capacity-retries 3 --wait-for-capacity 600 --max-units-per-job 25 --portable-paths -o <dir>` |
| Date | 2026-12-08 |
| Netlist level | schematic only; no extracted (PEX) run |
| Output | `report.json`, `control.report.json`, `values.json` |

## Measurements

A 10 MHz strobe; `vinp = vinn + dv`, `dv` ramping -10 mV .. +10 mV over 50 us. `offset_v` is `dv` at the first strobe whose decision is high (resolution one strobe, 0.04 mV; a decision before 0.3 us is ignored as start-up). `delay_s` is clock-to-`dout` at 50 % of `vdd` with `dv` stepping from -50 mV to +50 mV (strobe after the step).

## Results

| `vdd` | `V_trip` | offset (15 corners) | delay (15 corners) |
|---|---|---|---|
| 2.97 V | 1.485 V (band edge) | +0.004 .. +0.044 mV | 0.591 .. 1.266 ns |
| 2.97 V | 1.65 V (pinned) | +0.004 .. +0.044 mV | 0.591 .. 1.266 ns |
| 3.3 V | 1.65 V (pinned = band mid) | +0.004 .. +0.044 mV | 0.543 .. 1.125 ns |
| 3.63 V | 1.65 V (pinned) | +0.004 .. +0.044 mV | 0.509 .. 1.034 ns |
| 3.63 V | 1.815 V (band edge) | +0.004 .. +0.044 mV | 0.509 .. 1.034 ns |

Every offset is inside one or two 0.04 mV strobe steps of zero: with no device mismatch the systematic offset is below the bench resolution, and that is all this bench shows. Random offset needs a Monte Carlo request and is not in this record. Delay moves with supply and corner and, at fixed supply, barely with `V_trip`: against the pinned 1.65 V, the band edge differs by at most 0.0555 % at 2.97 V (1.485 V) and 0.1665 % at 3.63 V (1.815 V), each over 15 corners. So across the band the grid covers, 1.485 V to 1.815 V, the delay stays within 0.17 % of its value at the pinned point; the grid holds no input common mode outside that band, so the delay's response to one is not in this record.

## Negative control

`comparator.control.request.json` repeats the same measurements with every corner on the typical model sections and the process names kept. Its cross-process spread check (`*_process_spread`, a `derive` over the `process` axis) must fail, and does: `control.report.json` status `fail`, that check `fail`, every corner `pass`. The grid request carries the same check and it passes, so the check tells a real process axis from a collapsed one.

## klt sim --check

The three repo-side `environment.netlist_closure` entries (the deck, `design/current_adc_macro.spice`, `design/vendor/comparator.spice`) are `OK`. The verdict is `indeterminate`, not `pass`, because the fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and its content is not recorded; `sim/amp-open-loop/report.json` and `sim/switch-leakage/ffss/report.json` give the same verdict. The macro does not simulate without that file (it carries the PDK `.param`s), so this closure cannot be made fully hashable from this repo. `--check` also prints `[DRIFTED] environment.netlist_identity` with `expected: None, actual: None` on these reports. Both are listed as tool gaps in the PR.

## Notes

- This is whole-comparator behaviour at the band edges the supply implies; the ratified pin remains `dut_vcm = 1.65 V` and a redesign needs a decision record.
- A first fleet run measured the first rise of `dout`, which at several corners was the first strobe at 10 ns (before the ramp), giving an offset of -10.08 mV that was a start-up decision, not an offset. It is superseded by this run (`t_tg` ignores events before 0.3 us); its report is not kept.
- **Correction (2026-12-08, issue #27), superseding two statements in the Results paragraph as first recorded.** The paragraph said the 1.485 V against 1.65 V delay difference was "under 0.1 %", and then "The bench does respond to the input common mode: local single-unit probes at typical, 27 C, 3.3 V (not committed) gave delay 0.797 ns at `vinn` = 0.6 V, 0.760 ns at 1.0 V and 1.65 V, 0.765 ns at 2.6 V." The first holds for that pair only: at 3.63 V, 1.815 V against 1.65 V reaches 0.1665 % over the same 15 corners (re-derived from `values.json`), so the bound is now stated per supply. The second rested on probes whose deck and report are not in the repository, so it could not be re-derived; those delays are withdrawn as evidence, and the paragraph now states only what the committed grid shows. No report, request or `values.json` changed.

## SHA-256

```
7ececc2d094dbe36d380a6b819ad472078a7d40ecdcbd7905e173692d72992ec  comparator.control.request.json
82e1dba1224e83f920c83073b99f4e1eef1b3357590b77babc7c7f8512e29bec  comparator.request.json
3b011e5c0440d1b7e6c1ed5573e8a2fb627438337da4f1d13c3f61b2313c3626  comparator.spice
cdab50132c75ec2bc0dc9175aa33b776bfdee46f97d8d6b53abd387ff6d3643a  control.report.json
783566be893db43f3f27102c9dda210dd744faa0a4725e072bde809c405b2736  report.json
ec180394102b7990458fbb7813e098d26bc362b820318671da7c78009c680827  values.json
```

## Solver tolerances (issue #67)

`comparator.tol.spice` (the bench deck plus one `.options` line) sets `reltol = 1e-6`, `vntol = 1e-7` V, `abstol = 1e-13` A. Sizing, from the 4 uV smallest recorded offset: the band referred to the input common mode `V_trip` is `reltol * V_trip + vntol`, which is `1.59 uV` at 1.485 V, `1.75 uV` at 1.65 V and `1.92 uV` at 1.815 V. The margin under 4 uV is therefore only about a factor of 2. `abstol` is a current tolerance, does not enter this voltage band, and is set ten times under the 1 pA default. `comparator.halftol.spice` halves all three for the typical-control halving check. Tolerances do not change the 0.04 mV strobe step, which remains the limit on the offset reading.

**Status (2026-12-25): these tolerances have no recorded run yet.** Every number above this section, and `values.json`, comes from `report.json` and `comparator.spice`, which sets no tolerances and which this change leaves untouched. Whether any of those readings is above or below a solver band is not known; they must not be read as resolved by this change. `comparator.tol.spice` (SHA-256 `0babc038275aafdb6751478cfbbceedbe121d38f8ef3ad4a62635cc51d60faf9`) is run by `comparator.tol.request.json`, `comparator.tol.control.request.json` and, halved, `comparator.halftol.control.request.json`, each with `timeout_s = 130`. Their records (`tol.report.json`, `control.tol.report.json`, `control.halftol.report.json`, `values.tol.json`) are not committed: on 2026-12-25 the Spot fleet refused to launch the jobs for lack of capacity. Issue #67 stays open for them.

## Supersession (switch junction declarations, DR-0007)

`report.json` and `control.report.json` ran on a `design/current_adc_macro.spice` that declared
the three integrator switches' junctions smaller than the layout draws. [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declarations
to the drawn sizes. The reports are not re-run and stay as recorded; every figure above is from
the earlier netlist. The switches' junctions sit on the integrator nets, not inside the
comparator, and no change is claimed either way: nothing here was re-run.
