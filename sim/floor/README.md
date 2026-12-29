# Zero-input floor with comparator kickback: fleet run record

Equivalent input current of `current_adc_macro` with nothing at `i_in`, R1 range, over 5 process corners x 3 temperatures (-40, 27, 125 C) x 3 supplies (2.97, 3.3, 3.63 V), each with the strobe clock stopped and running at 2 MHz: 90 units in one `klt sim` request. Feeds spec Rows 5 and 6 ([DR-0002](../../spec/decision-records/DR-0002-range-and-floor.md) §2.5).

Recorded results here are append-only. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`.

| Field | Value |
|---|---|
| Netlist | `floor.spice` (includes `design/current_adc_macro.spice` and, through it, `design/vendor/comparator.spice`; no `.control`) |
| Requests | `floor.request.json` (PVT grid), `floor.control.request.json` (negative control) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`report.json` `provenance.pdk`) |
| Engine | ngspice 47, `batch` backend (`aws-batch-fleet`); grid jobs `klt-sim-5c4bbdf22d28`, `klt-sim-e44ea4e2672c`, `klt-sim-d39caa1d86eb`, `klt-sim-8dbe861c5e56`; control job `klt-sim-7b05345fcad3` (`environment.remote`) |
| Client | `klayout-tools==0.10.0` via `uvx` (`runner_klt_version = 0.10.0`, `runner_compatibility = match` in each report). This host's own `klt` is 0.10.1.dev1191; it was used for `--dry-run`, local single-unit probes and `--check` only. PR #10 recorded the fleet runner refusing a 0.10 client at 0.9.x; at this date the runner is 0.10.0 and accepts it. |
| Invocation | `uvx --from "klayout-tools==0.10.0" klt sim --batch-set <requests> --max-in-flight 2 --capacity-retries 3 --wait-for-capacity 600 --max-units-per-job 25 --portable-paths -o <dir>` |
| Date | 2026-12-08 |
| Netlist level | schematic only; no extracted (PEX) run |
| Output | `report.json`, `control.report.json`, `values.json` |

## Measurements

The integrator is reset for 2 us, released, and `amp_out` is read at 12 us and 112 us (same clock phase). `i_in_floor = C_R1 * (v_b - v_a) / 100 us` with `C_R1 = 0.7702 pF` nominal. A positive value is current drawn out of `i_in` (the input direction). `.options gmin=1e-18` is set in the deck (see Notes). The clocks-running unit is the strobe at 2 MHz and `vdd` amplitude on `comp_clk`, so the comparator's kickback onto `amp_out` is in the reading; the clocks-stopped unit of the same corner isolates leakage. Kickback = clocks-running minus clocks-stopped of the same corner.

## Results

Bench resolution: 8 fA (one ngspice `vntol`, 1 uV, over the 100 us window across `C_R1`). **A reading under 8 fA is "below floor", never a value**; `values.json` carries `reading` for each unit.

| T | Clocks stopped (leakage) | Clocks running (leakage + kickback) | Kickback (running - stopped) |
|---|---|---|---|
| -40 C | below floor, 15 of 15 points (<= 5.0 aA) | 1 of 15 below floor (never a value); the other 14, 8.7 fA .. 213 fA | 1 of 15 below floor; the other 14, 8.7 fA .. 213 fA |
| 27 C | below floor, 15 of 15 points (<= 3.4 aA) | 22 fA .. 189 fA | 22 fA .. 189 fA |
| 125 C | 0.346 .. 0.421 pA | 0.363 .. 0.550 pA | 11 fA .. 204 fA |

Against the DRAFT candidates (Row 5, 27 C: <= 10 pA; Row 6, 125 C: <= 50 pA total with <= 10 pA as the extracted-simulation gate): the schematic-level reading is at most 0.19 pA at 27 C and 0.55 pA at 125 C with clocks and strobe running. The 40 pA Row 6 reserve for depletion-region generation the model does not carry is **not** exercised here, and this bench says nothing about it. Kickback with clocks running is now a number: at most 0.21 pA at any point. This is a schematic result, labelled so; the extracted figure for the Row 6 gate is not produced by this bench.

## Negative control

`floor.control.request.json` repeats the same measurements with every corner on the typical model sections and the process names kept. Its cross-process spread check (`*_process_spread`, a `derive` over the `process` axis) must fail, and does: `control.report.json` status `fail`, that check `fail`, every corner `pass`. The grid request carries the same check and it passes, so the check tells a real process axis from a collapsed one.

## klt sim --check

The three repo-side `environment.netlist_closure` entries (the deck, `design/current_adc_macro.spice`, `design/vendor/comparator.spice`) are `OK`. The verdict is `indeterminate`, not `pass`, because the fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and its content is not recorded; `sim/amp-open-loop/report.json` and `sim/switch-leakage/ffss/report.json` give the same verdict. The macro does not simulate without that file (it carries the PDK `.param`s), so this closure cannot be made fully hashable from this repo. `--check` also prints `[DRIFTED] environment.netlist_identity` with `expected: None, actual: None` on these reports. Both are listed as tool gaps in the PR.

## Notes

- **gmin.** With ngspice's default `gmin` (1e-12 S) the first fleet run read 1.8 .. 2.6 pA at every corner and temperature with clocks stopped. A local probe at `typical`, 125 C, clocks stopped read 2.38 pA at the default and 0.38 pA at `gmin = 1e-16`, so that figure was the simulator's own shunt, not leakage. That run was replaced (superseded, not edited in place: the deck now sets `gmin = 1e-18`); its report is not kept in this directory.
- **Superseded, 2026-12-10.** The -40 C running and kickback cells of the Results table earlier gave a range whose lower bound was the one clocks-running unit that reads below floor (4.352e-15 A, under the 8 fA bench resolution). A below-floor reading is not a number, so that bound was wrong. The cells now span only the 14 readings (8.679e-15 A .. 2.130e-13 A, from `values.json`, which is unchanged). Restated in DR-0006 (PR #39).
- Accuracy claims apply only after calibration against the external reference current; none is made here. `C_R1` is the nominal capacitance, so the conversion carries the MIM corner spread (about +/-10 %, see the transfer bench) on the 125 C values.
- One window of 100 us at R1 only. R2 (larger `C`) and the amplifier input offset's effect on the leakage operating point are not covered.
- The comparator sits on `amp_out`, not `i_in`; its kickback reaches `i_in` through the integration capacitor and the amplifier's correction, which is why it is read as drift of `amp_out` rather than as a direct `i_in` current.

## SHA-256

```
76fff6ac32b39b2d0481dec766200653c48522eb4e2de40b5cdd4f1d46e8d310  control.report.json
8aac4ddbb5b520a0c2b25ddaebc6abd38506723ece2da71f2abe7a971ec4c8cf  floor.control.request.json
432984cb7f2b0eff521e9f6e32dd5fee63cb2e033f2c4d1f51eb0d5d596e716a  floor.request.json
bc3526540b84c2803cd33e6884b2c71da314bfa1853ed2709c0eac36c3067384  floor.spice
5b10dd5cbfce0e3e0bf4405a1677b3022aed7641beca5009be9e2e1d0f558c4b  report.json
b3227d11b7b7df43cd6a84b4994dc116480960aa63d53443084fda4ea3e4a2d2  values.json
```

## Solver tolerances (issue #67)

`floor.tol.spice` (the bench deck plus one `.options` line) sets `reltol = 5e-7`, `vntol = 1e-7` V, `abstol = 1e-15` A. Sizing, from the 8 fA bench resolution: ngspice's convergence band on a node at `V` volts is `reltol * |V| + vntol`. With the readout node near `vbias = 1 V` that is `5e-7 * 1 + 1e-7 = 0.6 uV`. Referred to input current over the 100 us window, `0.7702 pF * 0.6 uV / 100 us = 4.6 fA`, under 8 fA. `abstol` is 1 fA, also under 8 fA. At ngspice's defaults (`1e-3`, `1 uV`, `1 pA`) the same band is about 1 mV, or 7.7 pA. `floor.halftol.spice` halves all three for the typical-control halving check. The 8 fA "below floor" rule is unchanged.

**Status (2026-12-29): the tightened-tolerance result for this bench is the issue #70 record, cited here. No report was recorded in this directory.** Everything above this section, and `values.json`, still comes from `report.json` and `floor.spice`, which sets no tolerances.

### Tightened-tolerance result: the issue #70 record

The record is [`../pex/reports/floor-schematic.report.json`](../pex/reports/floor-schematic.report.json) and [`floor-schematic.1.report.json`](../pex/reports/floor-schematic.1.report.json) (fleet runs, 2026-12-26; clients and jobs in [`../pex/README.md`](../pex/README.md)). A unit's reading is the earliest passing one of the two.

Why it is cited instead of re-run:

- Its deck, `../pex/floor-schematic.spice`, has the same non-comment lines as `floor.tol.spice`, and its 90 units are those of `floor.tol.request.json`. It ran the macro as DR-0007 corrected it, which is the one in the tree.
- The halving deck of its check, `../pex/floor-check-schematic.spice`, matches `floor.halftol.spice` the same way.
- A re-run was attempted on 2026-12-29 and did not complete: the fleet was at its capacity limits. Its partial reports are not committed.

It has no `values.tol.json`: `../summarize_benches.py` reads a `tol.report.json` in this directory, and there is none. The counts below apply that script's band rule (`reading_band`) to the two reports.

**Of 90 units: 30 readings are above their solver band, 59 are not, and 1 failed.** The band is 4.64 fA to 4.66 fA.

| T | Clocks | Readings | `i_in_floor` | Above band | Below the 8 fA floor |
|---|---|---|---|---|---|
| -40 C | stopped | 15 | below floor | 0 | 15 |
| -40 C | running | 14 (1 failed) | below floor | 0 | 14 |
| 27 C | stopped | 15 | below floor | 0 | 15 |
| 27 C | running | 15 | below floor | 0 | 15 |
| 125 C | stopped | 15 | 0.427 .. 0.519 pA | 15 | 0 |
| 125 C | running | 15 | 0.427 .. 0.519 pA | 15 | 0 |

The failed unit is `fs/vbias=1.000_vclkhi=2.970_vdd=2.970V/-40C`: ngspice aborted the transient (singular matrix, then timestep too small). No value is claimed for it, and no tolerance was loosened.

Kickback (running minus stopped) is under 1 fA in magnitude in every pair that has both readings (14 at -40 C, 15 each at 27 C and 125 C), which is inside the band: none is resolved.

**Halving.** At typical, 125 C, 3.3 V, halving all three tolerances moves the reading by 2e-21 A with clocks stopped and 4.4e-19 A with clocks running (`../pex/reports/floor-check-schematic.report.json`), against a band of 4.65 fA. This covers two units at 125 C only. It is not the 27 C typical control that `floor.halftol.control.request.json` asks for, which has no record, and neither has `floor.tol.control.request.json`.

**What this changes in the reading of the Results table.** The record does not reproduce the clocks-running and kickback figures at -40 C and 27 C (up to 213 fA): it reads those units below floor. Those figures should not be quoted as resolved kickback. The two records differ in both netlist (DR-0007) and tolerances, so the difference at -40 C and 27 C is not attributed to either alone. One unit separates the two: at typical, 125 C, 3.3 V, `report.json` (default tolerances) reads a 69 fA kickback, while the #70 local run on the same pre-DR-0007 macro (`97a3fe38…`) at the tightened tolerances reads 0.37977 pA both stopped and running ([`../pex/README.md`](../pex/README.md), "The typical-corner record of 2026-12-25"). There the 69 fA did not survive the tightened tolerances. The table above stays as recorded.

**Rows 5 and 6 (both DRAFT; no bound changes).** Schematic level, R1 only:

- Row 5 (27 C, candidate `<= 10 pA`): all 30 units read below the 8 fA floor, clocks stopped and running.
- Row 6 (125 C, candidate `<= 50 pA` total, `<= 10 pA` extracted-simulation gate): at most 0.519 pA on the schematic. The gate itself is read on the extracted netlist in `../pex/`. The 40 pA reserve for generation the model does not carry is not exercised.

DR-0006 quotes the earlier figures. It is ratified and is not edited; restating it needs a new decision record.

```
253d2e43da5b19395ef19aa010b7b6cc2d1ec96c8f5ed52a5ee10235e3ad5027  ../pex/reports/floor-schematic.report.json
80580a368fa774b9ffbde9b000f9d37dd4f108d9a7837419d2c8b165bd7b9db0  ../pex/reports/floor-schematic.1.report.json
802908db39193574795e06ecd6aa55768bcff0c7d3ff8521ebb992ba5045f38c  ../pex/reports/floor-check-schematic.report.json
```

## Supersession (switch junction declarations, DR-0007)

Every reading in this record was taken on a `design/current_adc_macro.spice` that declared the
three switches' junctions at 0.75 µm² and 3.5 µm. The layout draws them at 1.0 µm² and 4.0 µm,
and [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declarations to the drawn sizes, so the macro in the tree is no longer the one
`report.json` ran on. The reports are not re-run and stay as recorded.

What is known about the difference is one corner, measured on the issue #70 record
([`../pex/README.md`](../pex/README.md)): typical, 125 °C, 3.3 V, R1, at the tightened
tolerances. There the extracted netlist, and the schematic as corrected, read 0.468 pA with the
clocks stopped, against the 0.380 pA this record's declarations give. So the 125 °C row of the
Results table (0.346 pA to 0.421 pA stopped, 0.363 pA to 0.550 pA running) is low at that unit
by 23 %. **The ratio at the other fourteen 125 °C units, at the other supplies and processes, and
at 27 °C and −40 °C, is not measured**, nor is the Row 6 gate on the corrected schematic. No
figure in this file is restated.
