# Transfer: input current to ramp rate and trip time: fleet run record

`current_adc_macro` with a DC input current from 100 pA to 1 uA (R1 for 100 pA .. 10 nA, R2 for 100 nA and 1 uA) at 5 process corners x 3 temperatures x 3 supplies: 225 units in one `klt sim` request. Feeds spec Row 1. No strobe: the comparator input is watched as `amp_out` against `v_trip`.

Recorded results here are append-only. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`.

| Field | Value |
|---|---|
| Netlist | `transfer.spice` (includes `design/current_adc_macro.spice` and, through it, `design/vendor/comparator.spice`; no `.control`) |
| Requests | `transfer.request.json` (PVT grid), `transfer.control.request.json` (negative control) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`report.json` `provenance.pdk`) |
| Engine | ngspice 47, `batch` backend (`aws-batch-fleet`); grid jobs `klt-sim-95eb826bfc4e`, `klt-sim-425978bb22b7`, `klt-sim-89a55bf4ea2c`, `klt-sim-cd724422e85e`, `klt-sim-22bf9a9d66ee`, `klt-sim-1da1e3bff26f`, `klt-sim-51a6b61051d9`, `klt-sim-e387b7434be8`, `klt-sim-c8666c096c8d`; control job `klt-sim-d062e15c49ce` (`environment.remote`) |
| Client | `klayout-tools==0.10.0` via `uvx` (`runner_klt_version = 0.10.0`, `runner_compatibility = match` in each report). This host's own `klt` is 0.10.1.dev1191; it was used for `--dry-run`, local single-unit probes and `--check` only. PR #10 recorded the fleet runner refusing a 0.10 client at 0.9.x; at this date the runner is 0.10.0 and accepts it. |
| Invocation | `uvx --from "klayout-tools==0.10.0" klt sim --batch-set <requests> --max-in-flight 2 --capacity-retries 3 --wait-for-capacity 600 --max-units-per-job 25 --portable-paths -o <dir>` |
| Date | 2026-12-08 |
| Netlist level | schematic only; no extracted (PEX) run |
| Output | `report.json`, `control.report.json`, `values.json` |

## Measurements

After a 2 us reset, `amp_out` is timed through `vbias + 50 mV` (`t_a`) and `vbias + 120 mV` (`t_b`); `ramp_v_per_s = 0.07 V / (t_b - t_a)`. `t_trip_sim` is the time `amp_out` crosses `v_trip` (optional: absent where the run, 1.2 ms, ends first). The README's `C_nom * slope / iin` uses 0.7702 pF (R1) and 7.702 pF (R2) nominal, `vbias = 1.0 V`.

## Results

Ratio of the nominal-capacitance ramp rate to the programmed current, and the trip time, over all 45 corners per current:

| Input | `C_nom * slope / iin` | Simulated trip time | Trip time from window slope (extrapolated) |
|---|---|---|---|
| 100 pA (R1) | 0.927 .. 1.136 | not reached in 1.2 ms (45 of 45; `t_trip_sim` absent, request status `pass_partial`) | 3.24 .. 6.72 ms |
| 1 nA (R1) | 0.910 .. 1.114 | 333 .. 686 us | 333 .. 686 us |
| 10 nA (R1) | 0.907 .. 1.113 | 35.2 .. 70.5 us | 35.1 .. 70.5 us |
| 100 nA (R2) | 0.907 .. 1.115 | 35.4 .. 70.9 us | 35.4 .. 70.9 us |
| 1 uA (R2) | 0.906 .. 1.113 | 5.13 .. 8.78 us | 5.12 .. 8.76 us |

The ramp is linear to the trip point wherever the trip was simulated: extrapolated and simulated trip times agree to <= 0.4 % on R1 (<= 0.08 % at 1 nA, <= 0.38 % at 10 nA) and to <= 0.41 % at 100 nA on R2, rising to 4.4 % at 1 uA on R2, where the 5 .. 9 us trip is timed against a 100 ns maximum timestep. The 100 pA extrapolation sits on R1, so the R1 figure (<= 0.4 %) is the one that supports it. The ratio's +/- 10 % spread is the integration capacitor's corner spread and the amplifier at each corner, read against a nominal C; it is not an accuracy figure, and no accuracy claim is made before calibration against the external reference current.

## Negative control

`transfer.control.request.json` repeats the same measurements with every corner on the typical model sections and the process names kept. Its cross-process spread check (`*_process_spread`, a `derive` over the `process` axis) must fail, and does: `control.report.json` status `fail`, that check `fail`, every corner `pass`. The grid request carries the same check and it passes, so the check tells a real process axis from a collapsed one.

## klt sim --check

The three repo-side `environment.netlist_closure` entries (the deck, `design/current_adc_macro.spice`, `design/vendor/comparator.spice`) are `OK`. The verdict is `indeterminate`, not `pass`, because the fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and its content is not recorded; `sim/amp-open-loop/report.json` and `sim/switch-leakage/ffss/report.json` give the same verdict. The macro does not simulate without that file (it carries the PDK `.param`s), so this closure cannot be made fully hashable from this repo. `--check` also prints `[DRIFTED] environment.netlist_identity` with `expected: None, actual: None` on these reports. Both are listed as tool gaps in the PR.

## Notes

- 100 pA is covered by the window slope only (a full trip at R1 takes 3 .. 7 ms, longer than the run); the extrapolated trip time is labelled as such.
- Conversion time (Row 8) is a counter and clock property and is not graded here.
- `t_a`'s `TD` is 2.0 us so the reset release is not mistaken for the ramp. The first fleet run used a 0.15 V upper level and a 2.1 us delay; at 100 pA the upper level was not reached in 1.2 ms and at 1 uA one corner's lower level was not found after the 2.1 us delay, so that run was superseded by this one and is not kept.

## SHA-256

```
f402ca368c5e20a19023d682cfd31196ea7a307da28359c2558eb5f220f164e0  control.report.json
05c7b1bf88403f826bce1ef52be1e7be49d7d3ee5cc018d5637791cfc65bb64e  report.json
9bcf53f2409140d92af04e1faf826dac685a6579b7812b264848c18c8be379f8  transfer.control.request.json
aa9c80225b9786299aff7238016abfe6e60b9abe91bdfe78e092f63ec91bd599  transfer.request.json
0f614a7dc0cd58327e7693d729cb9bddeb5d7aab88c9518427cc7efc14b5a838  transfer.spice
a150af274f2f805e2620207322d548f97240df411e94dd120bd4289afc302bce  values.json
```

## Supersession (deck header comment, 2026-12-08)

`report.json` is append-only: its `environment.netlist_closure` and the SHA-256 block above pin the deck as it was run, `0f614a7dc0cd58327e7693d729cb9bddeb5d7aab88c9518427cc7efc14b5a838`. That deck's header comment (line 2) said `amp_out` is timed through `vbias+150 mV` for the slope, while the deck defines `thr_b = vbias + 120 mV`, as the Measurements section and the request's `0.07` numerator (120 − 50 mV) already say. The comment is corrected (issue #27) and a comment naming the `0.07` dependency on `thr_b − thr_a` is added; the committed deck is now `243d1f782016372a95c90af6791745503a1ecb764278185658caeae964e53fb4`.

The delta is comment lines only: the non-comment SPICE statements are identical to the pinned deck (`50ede36:sim/transfer/transfer.spice`), so the recorded results stand for the corrected deck. The grid was not re-run. `klt sim --check` on the committed `report.json` now reports the deck entry (`netlist_closure[0]`) as drifted for this reason alone; the other entries and the verdict are as recorded above, and the SHA-256 block keeps the as-run hash.

## Supersession (switch junction declarations, DR-0007)

`report.json` and `control.report.json` ran on a `design/current_adc_macro.spice` that declared
the three switches' junctions smaller than the layout draws. [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declarations to the
drawn sizes. The reports are not re-run and stay as recorded; every ramp and trip time above is
from the earlier netlist. The one extracted unit of issue #70 that compares with this record
(`../pex/comparison.json`, `transfer`) therefore compares the layout as drawn against the
earlier schematic. At the one corner where the junctions were measured (typical, 125 °C) they
move the leakage by about 0.1 pA, against ramp currents of 100 pA and up, and no change is
claimed either way: nothing here was re-run.
