# Transfer at the `vbias` ends (0.9 V and 1.1 V): fleet run record

`current_adc_macro` on the committed transfer deck (`../transfer/transfer.spice`, unchanged) at `vbias` 0.9 V and 1.1 V: the 1.0 V grid's 5 processes x 3 temperatures x 3 supplies x 5 input currents, at both `vbias` ends, plus 10 nA on R2 (the bottom of R2, which the 1.0 V grid does not hold): 540 units in one `klt sim` request. The measured trip times then go through the counter model `rtl/current_adc_ctrl.sv` in a mixed check, so this record turns the ramps into counts at the two corners that bind spec Rows 3 and 10 and Row 1's high-`K` end. Issue #69; DR-0006 §5 "`vbias` scope".

**No floor is measured at 0.9 V or 1.1 V and no current is recorded here.** The floor grid is at 1.0 V only (out of scope); every reading below is a count, and no 1.0 V floor reading is attached to any unit.

Each mixed-check run adds an immutable record. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`; `reports/<rid>/` is the mixed check's record, written by `run_mixed_check_vbias.py`.

## Results in brief

All grid extrema below use the fleet macro (`97a3fe38…`). Row 3 grades the floor of the continuous count against 46. Row 10 grades the controller count and overflow flag at the fast clock. Each linear estimate is selected independently over the full set of eligible corners.

| Case | R1 | R2 | Result |
|---|---|---|---|
| Row 3, nominal divider, 1.1 V, 19.8 MHz | 52 counts at the grid timestep (1.92 %) | 47 counts (2.13 %) | Both meet the DRAFT candidate of 2.2 %. A finer-step check at the R1 binding corner floors to 51. |
| Row 3, linear estimate with low-`K` terms | 47 counts (2.13 %) | 43 counts (2.33 %) | Estimate meets on R1 and misses on R2. A shifted-threshold probe on R2 floors to 42. |
| Row 10, nominal divider, 0.9 V, 20.2 MHz | 15,267 | 15,655 | Both fit within 32,767, by factors of 2.15 and 2.09. |
| Row 10, linear estimate with high-`K` terms | 15,883 | 16,288 | Both projected controller counts fit, by factors of 2.06 and 2.01. |

The grid measures trips at the nominal divider and extrapolates the 100 pA trips beyond its transient. The row-term estimates assume the full time after reset release scales with swing. The shifted-threshold and timestep checks below show the uncertainty in using that assumption to assign an integer margin. Row 3 remains DRAFT.

| Field | Value |
|---|---|
| Netlist | `../transfer/transfer.spice` (includes `design/current_adc_macro.spice` and, through it, `design/vendor/comparator.spice`; no `.control`), as committed, `243d1f78..` |
| Requests | `transfer-vbias.request.json` (the grid, 540 units), `transfer-vbias.control.request.json` (negative control, 4 units) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`report.json` `provenance.pdk.version`) |
| Engine | ngspice 47, `batch` backend (`aws-batch-fleet`, Spot); grid job `klt-sim-49d81592224d` on `m6i.4xlarge`, `us-east-1`, 188 s, 8 workers (`environment.remote`); control job `klt-sim-375486caced6`, `m6i.4xlarge`, 25 s |
| Client | `klt 0.10.13.dev46+gddcbf117d7a3`, the dispatch host's own; the fleet runner is `0.10.0` and reports `runner_compatibility = match` |
| Invocation | `klt sim sim/transfer-vbias/transfer-vbias.request.json --max-units-per-job 540 --wait-for-capacity 600 --portable-paths -o <dir>`, then the control request with `--wait-for-capacity 3000` |
| Capacity | the grid's launch was refused 3 times (`batch_no_capacity`, shared vCPU budget) and admitted on the 4th attempt after 181 s of the 600 s wait; the control's was refused 6 times and admitted after 1,332 s of its 3,000 s wait (`environment.remote.capacity_wait` in each report). The first control job, `klt-sim-5d07458a4705`, exhausted a 600 s wait without launching and was resubmitted; nothing ran under it |
| Date | 2026-12-26 |
| Netlist level | schematic only; no extracted (PEX) run |
| Output | `report.json`, `control.report.json`, `values.json`; mixed check [`reports/20261226-114432-be65ba90/record.md`](reports/20261226-114432-be65ba90/record.md); the macro-drift probe `macro-drift.probe.request.json`, `macro-drift.old-macro.report.json`, `macro-drift.new-macro.report.json` (under "klt sim --check") |
| Coverage | 540 of 540 units `pass`; 0 failed, 0 errored, 0 inconclusive. Request status `pass_partial` because `t_trip_sim` is optional and absent at the 90 units at 100 pA, whose trip falls after the deck's 1.2 ms run, as at 1.0 V |

## Measurements

As in `../transfer/README.md`: after a 2 us reset, `amp_out` is timed through `vbias + 50 mV` (`t_a`) and `vbias + 120 mV` (`t_b`); `ramp_v_per_s = 0.07 V / (t_b - t_a)`. `t_trip_sim` is the time `amp_out` crosses `v_trip` (absent where the 1.2 ms run ends first). `C_nom * slope / iin` uses 0.7702 pF (R1) and 7.702 pF (R2) nominal. `t_trip_pred_s = t_a + (vdd / 2 - vbias - 0.05 V) / ramp`, the trip time extrapolated from the window slope at the unit's own `vbias`; the reducer and the mixed checks accept this fallback only on R1 at 100 pA when the absolute prediction exceeds the 1.2 ms transient stop. A missing in-window crossing fails with its corner ID. The 2 us reset interval is subtracted after the window check.

## Results

The reducer checks the report verdict, every requested operating point, and all 108 groups of the process-spread measurement before publishing `values.json`. Each group must pass the request's 0.001 minimum, with enough spread in the recorded corner slopes to meet that limit. The RTL replay verifies its saved inputs against this reduction before using the trip times.

Per range, current and `vbias`, over 45 corners each (5 processes x 3 temperatures x 3 supplies). Count columns are the mixed check's (below); `1 LSB` is one count over the controller's count.

| Range | Input | `vbias` | `C_nom * slope / iin` | Trip time | Expected count `t_trip / T_count` | Controller count | 1 LSB |
|---|---|---|---|---|---|---|---|
| R1 | 100 pA | 0.9 V | 0.925 .. 1.134 | 3.921 .. 7.557 ms (extrapolated) | 7842.1 .. 15114.8 | 7,843 .. 15,116 | 0.007 .. 0.013 % |
| R1 | 100 pA | 1.1 V | 0.929 .. 1.138 | 2.561 .. 5.877 ms (extrapolated) | 5122.1 .. 11753.1 | 5,123 .. 11,754 | 0.009 .. 0.020 % |
| R1 | 1 nA | 0.9 V | 0.910 .. 1.114 | 400 .. 768 us | 799.6 .. 1535.9 | 800 .. 1,537 | 0.065 .. 0.125 % |
| R1 | 1 nA | 1.1 V | 0.910 .. 1.114 | 262 .. 599 us | 524.1 .. 1198.5 | 525 .. 1,199 | 0.083 .. 0.190 % |
| R1 | 10 nA | 0.9 V | 0.908 .. 1.113 | 40.06 .. 76.94 us | 80.1 .. 153.9 | 81 .. 155 | 0.645 .. 1.235 % |
| R1 | 10 nA | 1.1 V | 0.907 .. 1.115 | 26.26 .. 60.06 us | 52.5 .. 120.1 | 53 .. 121 | 0.826 .. 1.887 % |
| R2 | 10 nA | 0.9 V | 0.908 .. 1.112 | 405 .. 775 us | 8090.5 .. 15500.8 | 8,090 .. 15,500 | 0.006 .. 0.012 % |
| R2 | 10 nA | 1.1 V | 0.908 .. 1.113 | 266 .. 605 us | 5321.3 .. 12108.6 | 5,321 .. 12,108 | 0.008 .. 0.019 % |
| R2 | 100 nA | 0.9 V | 0.907 .. 1.112 | 40.34 .. 77.33 us | 806.8 .. 1546.7 | 806 .. 1,546 | 0.065 .. 0.124 % |
| R2 | 100 nA | 1.1 V | 0.906 .. 1.115 | 26.42 .. 60.36 us | 528.4 .. 1207.3 | 528 .. 1,207 | 0.083 .. 0.189 % |
| R2 | 1 uA | 0.9 V | 0.906 .. 1.112 | 3.840 .. 7.630 us | 76.8 .. 152.6 | 76 .. 152 | 0.658 .. 1.316 % |
| R2 | 1 uA | 1.1 V | 0.906 .. 1.129 | 2.405 .. 5.918 us | 48.1 .. 118.4 | 48 .. 118 | 0.847 .. 2.083 % |

- The overall `C_nom * slope / iin` ranges are similar across bias voltages (0.906 .. 1.134 at 0.9 V, 0.906 .. 1.136 at 1.0 V and 0.906 .. 1.138 at 1.1 V). At 1 µA on R2 (`ss`, 2.97 V supply, 125 °C), raising `vbias` from 0.9 V to 1.1 V increases the measured window slope from 121,355 to 141,712 V/s. With current and nominal capacitance fixed, the ratio rises from 0.93468 to 1.09146, a 16.77 % increase at this corner.
- The trip time follows the swing. Against the 1.0 V record at the same corner, `t_trip` is x 1.123 .. 1.210 at 0.9 V (ideal swing ratio 1.123 at 3.63 V to 1.206 at 2.97 V) and x 0.790 .. 0.877 at 1.1 V (ideal 0.794 to 0.877), except at 1 uA on R2 (x 1.125 .. 1.243 and x 0.753 .. 0.875), where the trip is 2.4 .. 7.6 us against a 100 ns maximum timestep.
- Comparing elapsed times **after reset release**, the relative prediction error is `abs(t_trip_pred_s − t_trip_sim) / (t_trip_sim − 2 us)`. It reaches 0.305 % on R1 (1 and 10 nA) and 0.277 % on R2 at 10 and 100 nA. At 1 µA on R2 the largest error is **13.8 %** (`ss`, 2.97 V, 1.1 V bias, 125 °C): 2.3980 µs predicted against 2.7818 µs observed. A 10 ns maximum-step probe retained a 13.6 % error. The mixed check uses the observed crossing here. [Targeted ngspice probes on PR #87](https://github.com/2AMLogic/gf180-current-adc/pull/87#issuecomment-8087444369).
- 10 nA on R2 is new: 405 .. 775 us at 0.9 V and 266 .. 605 us at 1.1 V, so the bottom of R2 counts 8,090 .. 15,500 at 0.9 V, inside the counter.

## Counts: the mixed check at these `vbias`

`test_mixed_check_vbias.py` (cocotb 2.1.0 on Icarus 13, through the klt pinned in `layout/toolchain.json`, `0.9.3.dev6665+g7ccd86879437`, as every record-writing runner does since #85) feeds every unit's trip time into `rtl/current_adc_ctrl.sv` through the helpers of `tb/test_current_adc_ctrl.py`, with the shared trip selection in `../transfer_timing.py` and the timing model from `../mixed-check/test_mixed_check.py`: `t_trip = t_trip_sim - 2.0 us` from the `rst_sw` release, `comp_out` raised `t_trip` after the release, `count` read at `done`. `T_count` is 500 ns on R1 and 50 ns on R2 at the nominal 20 MHz `clk`. Run through `klt functional-verification` by `run_mixed_check_vbias.py`, which writes `reports/<rid>/`.

The [current mixed-check record](reports/20261226-114432-be65ba90/record.md) supersedes [the earlier replay](reports/20261226-110517-3840956f/record.md) and adds the analog report and grid checks to the recorded inputs. Bench **PASS**, 8 of 8 tests, 540 units, **0 saturated**. Every unit lands on the controller model the 1.0 V record states, `ceil((ceil(tau) + 2) / 10)` on R1 and `max(1, ceil(tau) - 1)` on R2 with `tau = t_trip / T_clk`: `count - t_trip / T_count` is +0.201 .. +1.190 on R1 and −0.996 .. −0.008 on R2 (the 1.0 V record: +0.208 .. +1.192 and −0.988 .. −0.007). `f_out` emitted exactly `count` pulses at every unit. No reading carries a floor or a current (`reading` is `count` everywhere; `floor_reading` says there is none at this `vbias`).

### Binding cases

Per range, the lowest top-of-range count at 1.1 V, where the swing is smallest, at Row 9's slow clock; and the highest bottom-of-range count at 0.9 V, where it is largest, at Row 9's fast clock. For the nominal divider, both are picked by release-to-trip time. The continuous expected count is `t_trip / T_count`. The controller column gives the RTL reading at 20 MHz and the same controller timing model evaluated at the clock limit.

| Range | Case | Corner | `t_trip` | At 20 MHz: expected / controller | Clock (Row 9) | At that clock: expected / controller |
|---|---|---|---|---|---|---|
| R1 | min top-of-range, 10 nA, 1.1 V | `ff`, 2.97 V, 125 C | 26.2633 us | 52.527 / 53 | 19.8 MHz (x 0.99) | 52.001 / 53 |
| R2 | min top-of-range, 1 uA, 1.1 V | `ff`, 2.97 V, 125 C | 2.4045 us | 48.090 / 48 | 19.8 MHz (x 0.99) | 47.609 / 47 |
| R1 | max bottom-of-range, 100 pA, 0.9 V | `ss`, 3.63 V, 27 C (extrapolated) | 7557.4151 us | 15114.83 / 15116 | 20.2 MHz (x 1.01) | 15265.98 / 15267 |
| R2 | max bottom-of-range, 10 nA, 0.9 V | `ss`, 3.63 V, 125 C | 775.0416 us | 15500.83 / 15500 | 20.2 MHz (x 1.01) | 15655.84 / 15655 |

The clock arithmetic (Row 9, `20 MHz +/- 1 %`): the count is `t_trip x f_count`, so it scales with the clock frequency. A slow clock (19.8 MHz) gives the fewest counts, the top-of-range case, `N x 0.99`; a fast one (20.2 MHz) the most, the bottom-of-range case, `N x 1.01`.

### Row 3: 1 LSB at the top of a range, 1.1 V

The candidate needs `N_top >= 46`, since `1 / 45` = 2.222 % > 2.2 % and `1 / 46` = 2.174 %. Judged, as `target-spec.md` judges it, on the floored ideal count:

| Range | Ideal count at 20 MHz | At 19.8 MHz | Floored | 1 LSB | Verdict |
|---|---|---|---|---|---|
| R1 | 52.527 | 52.527 x 0.99 = 52.001 | 52 | 1.92 % | met at the grid timestep |
| R2 | 48.090 | 48.090 x 0.99 = 47.609 | 47 | 2.13 % | met, 1 count over 46 |

At the R1 binding corner, reducing the maximum transient step from 100 ns to 5 ns moved the continuous slow-clock count from 52.00129 to 51.99408. The floor changed from 52 to 51 (1.96 %). Both exceed 46, but the integer margin at that corner depends on timestep. At the grid timestep the controller model gives 53 on R1 and 47 on R2. [Targeted ngspice probes on PR #87](https://github.com/2AMLogic/gf180-current-adc/pull/87#issuecomment-8087444369).

### Row 10: the largest in-range count, 0.9 V

| Range | Controller count at 20 MHz | At 20.2 MHz | `32,767 / count` | Verdict |
|---|---|---|---|---|
| R1 (100 pA, extrapolated) | 15116 | 15267 | 2.15x | met |
| R2 (10 nA) | 15500 | 15655 | 2.09x | met |

The corresponding continuous counts at 20.2 MHz are 15,265.98 and 15,655.84. The table uses the controller timing model for the limit check. `target-spec.md` Row 10 names 16,110 at 0.9 V and 20 MHz, and 16,271 at 20.2 MHz.

### Linear estimates for the divider and offset terms

The deck watches `amp_out` cross the nominal divider voltage `vdd / 2`. The comparator clock is held at zero. Row 3 includes divider mismatch and amplifier and comparator offsets that this deck does not apply. The estimate follows the swing terms in `DR-0002-calc.py`. Start with `S = vdd / 2 − vbias`. For Row 3 subtract `0.01 × vdd / 2 + 15 mV + 3.8 mV` from `S`. For Row 10 add the same terms. Multiply the release-to-trip time by `S_shifted / S` and apply the clock tolerance.

The runner evaluates this estimate at every eligible corner before selecting its minimum or maximum. Each `binding_cases` entry in the record's `values.json` names the nominal-divider corner and gives the independently selected corner in `linear_swing_estimate.corner_id`. On the fleet grid they coincide. The `row3_linear_estimate` verdict uses the floor of the continuous estimate. The `counter_limit_linear_estimate` verdict applies the controller timing model to the estimated trip.

| Case | Ideal swing | Shifted swing | Ratio | Estimated count at clock limit | Result under the linear assumption |
|---|---|---|---|---|---|
| R1 top, 2.97 V, 1.1 V | 0.385 V | 0.35135 V | 0.9126 | 47.456, floor 47 | meets 46 (2.13 %) |
| R2 top, 2.97 V, 1.1 V | 0.385 V | 0.35135 V | 0.9126 | 43.448, floor 43 | misses 46 (2.33 %) |
| R1 bottom, 3.63 V, 0.9 V | 0.915 V | 0.95195 V | 1.0404 | 15,882.46, controller 15,883 | fits in 15 bits |
| R2 bottom, 3.63 V, 0.9 V | 0.915 V | 0.95195 V | 1.0404 | 16,288.06, controller 16,288 | fits in 15 bits |

At the R2 top corner, the fleet macro's ramp starts at 1.12196 V at reset release, above the assumed 1.1 V. Measuring the crossing at the shifted threshold of 1.45135 V gives an absolute time of 4.168212 µs. The slow-clock count is `(4.168212 − 2) × 19.8 = 42.9306`, floor **42**. Both this probe and the swing estimate miss the Row 3 candidate. The probe measures a threshold shift at one corner. A grid with divider mismatch, offsets and comparator strobes would be needed to measure their combined integer margin. [Targeted ngspice probes on PR #87](https://github.com/2AMLogic/gf180-current-adc/pull/87#issuecomment-8087444369).

### Negative controls

- **A trip later than the window saturates** (`test_late_trip_saturates`, passed): on each range a trip just inside the 32,768-clock window reads as a count with a count-derived current (R1 32,766, R2 32,764; `ovf` = 0), and a trip driven after the window reads `count` = 32,767, `ovf` = 1, 32,768 count clocks and no count-derived current, and stays so when the late `comp_out` arrives. The runner refuses a record where this is not so, and one where a transfer unit saturates without exactly that reading.
- **Trips fed two count clocks late** (`mixed_check.control.fv_request.json`). Each count test first drives the same short reference conversion in its baseline and control runs. The reference has headroom for the two added clocks and uses the same RTL comparison as the grid. All six control comparisons fail with `ovf = 0`, the observed count two above the model, and one pulse per observed count. Both other tests pass. This leaves a grid reading of 32,767 with `ovf = 0` available for the fast-clock overflow check. `python3 sim/transfer-vbias/test_transfer_limits.py` exercises this boundary on a disposable copy and also checks missing crossings and reordered extrema.
- **Process axis** (`transfer-vbias.control.request.json`, 4 units on the fleet): the same measurements at every corner on the typical model sections with the process names kept (`typical`, `ff`; 3.3 V, 27 C, 100 nA on R2; both `vbias`). Its cross-process spread check (`ramp_v_per_s_process_spread`, a `derive` over the `process` axis, minimum 0.001) must fail, and does: `control.report.json` status `fail`, that check `fail` in both `vbias` groups with a spread of 0.0, every corner `pass`. The grid request carries the same check and it passes.

## klt sim --check

`klt sim --check` on `report.json` and on `control.report.json` reports `status: drifted`, `diagnosis: indeterminate`. Two of the three repo-side `environment.netlist_closure` entries (the deck, `243d1f78..`, and `design/vendor/comparator.spice`, `0df618e7..`) are `OK`; the third, `design/current_adc_macro.spice`, is `DRIFTED`: both reports ran the macro at `97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69`, and the tree now holds `95f1685362cf3683d542fbc0208c4871ac1b0c1a79b62d8cf6614f55fc5ea8ab`. The edit landed on `main` after the grid had run (PR #80, DR-0007): the three integration switches' junctions `ad`/`as` 0.75p to 1p and `pd`/`ps` 3.5u to 4u, so that the schematic declares the junctions the layout draws. The fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and is accepted on the report's PDK stamp, as in `../transfer/README.md`.

The two local ngspice 47 probe reports use the same deck, comparator, and four corners. `macro-drift.old-macro.report.json` uses the fleet macro; its three observed crossings reproduce the fleet values to the recorded precision. `macro-drift.new-macro.report.json` uses the current macro. At 100 pA the comparison uses the same window-slope extrapolation for both.

| Fleet binding corner | Trip after reset, fleet macro (µs) | Current macro (µs) | Change in continuous count at 20 MHz |
|---|---:|---:|---:|
| R1 top | 26.263276 | 26.263043 | −0.00047 |
| R2 top | 2.404506 | 2.404496 | −0.00020 |
| R1 bottom, extrapolated | 7,557.415070 | 7,557.411611 | −0.00692 |
| R2 bottom | 775.041589 | 775.027840 | −0.27498 |

The R2 bottom trip moved by 13.748862 ns. At 20.2 MHz its high-`K` linear estimate crosses an integer boundary. The controller model gives **16,288** on the fleet macro and **16,287** on the current macro. The R1 bottom estimate gives 15,883 on both. Both probed bottom corners retain headroom. The 540-unit grid, its extrema, and the mixed-check replay apply to the fleet macro. Current-macro evidence covers only these four probes.

## Notes

- No floor at 0.9 V or 1.1 V: the floor grid is at 1.0 V only. The 1.0 V floor is not attached to any unit here, and no reading says "below floor" at these `vbias`. That every injected current is above the floor is argued from the 1.0 V record only (the largest clocks-running floor reading there is 0.5498 pA, and the smallest current here is 100 pA), not measured at these `vbias`.
- 100 pA is covered by the window slope only (a full trip at R1 takes 2.6 .. 7.6 ms, longer than the run); its trip time and count are labelled extrapolated. The bottom-of-range count on R1 is therefore an extrapolated one; on R2 (10 nA) it is simulated.
- Nothing is calibrated and no accuracy claim is made. Readings are counts.
- Conversion time (Row 8) is a counter and clock property and is not graded here.
- The grid ran as one 540-unit job whose conservative serial bound (64,920 s) is above the fleet's 3,600 s whole-job ceiling under `job_ceiling_check: warn`; the job actually ran 188 s. A `klt sim` run of this size should pass `--max-units-per-job 29` to be inside the ceiling by the bound, at the cost of 19 launches on a capacity-bound fleet.
- The deck releases `rst_sw` over 2.0 to 2.01 us; the 2.0 us knee, also the `.meas` `TD`, is the reference. The 10 ns release ramp is 0.02 (R1) and 0.2 (R2) of a count clock and is not modelled.
- DR-0006 §5 "`vbias` scope" says no grid covers Row 3's binding worst case at 1.1 V or Row 1's high-`K` overflow at 0.9 V. This record covers the transfer half of that at the ideal trip; the floor half is still open. Superseding that text is a spec record, not this README's.

## SHA-256

```
f6abc547b8ec0e4b259d059ebf473a58191eb6bdca8da618b50868fb2c9d0474  report.json
395807487a664e70676106cb922069b36e7abfde9c72d1b41d262702df3f7e3b  control.report.json
b203099ea72515e517cd5f3c547bdfab583bce09fc13bd521242b534fdad4357  values.json
e984b4b7df38b0743e39b0cce761002785ce493e51b1d5eb211f2d81882eb73c  transfer-vbias.request.json
74745caa5209a336be170a73c4a70e78a00d47782927074ebc04b9aef2c1df74  transfer-vbias.control.request.json
1456c2eaf3fd9b07c3aed013688650e43801541e584878931fe2a185f15e3332  macro-drift.old-macro.report.json
6ba5372a270c3e73eb6bff672d4c2f3d19e3750467de3d7c969f378d7b80f86a  macro-drift.new-macro.report.json
dec5dbd789d1742b08dbf89cc8a53881f6421ae3001eb562b0d6dfdd36dd9c50  macro-drift.probe.request.json
```

The [current mixed-check record](reports/20261226-114432-be65ba90/record.md) lists the digests of its inputs, both RTL reports, transcripts, and readings. The [initial record](reports/20261226-060716-18fa4922/record.md) and [first replay](reports/20261226-110517-3840956f/record.md) retain their original input digests.

## Supersession (klt launch, 2026-12-26)

`run_mixed_check_vbias.py` (as-run `320fedffc1ee7d9edc85dd750ad501dd457a180ffa278169a098ba54edc6ff2f` for the initial record; `49855685c36ade3d7f49934b9cf1785c3a4bd966fc3b80faa28b4c315ec8f6e9` for the first replay; `c2bdcc7ed9b4f89dbd0a01fd4aacb19c914843e7f6cc3cac07a27f4122096226` for the current record) no longer carries its own klt launch. It imports `_run_fv` from `tb/run_functional.py`, beside the klt resolution, redaction, artifact keeping and record verification it already imported from there, so its run and its control launch klt through the same function as the controller's baseline and mutation calls and the mixed check's run and control (issue #95). The launch is the same as the replay's own function was: `PYTHONPATH` is dropped, the report is parsed on a nonzero exit too so the failing control can be inspected, and empty stdout exits with klt's own stderr. At the merge of #96, `run_mixed_check_vbias.py` had SHA-256 `677cb7c6e50056809d0bbb5879b1065135eda9ffcc5d79b00c4c299673e8172f`. Because the launch arguments and environment policy now live in `tb/run_functional.py`, the runner also lists that file in its inputs: future records pin its digest in `values.json` and `record.md`, and an edit to it during a run refuses the record. The earlier records do not list it.

No recorded value moves: with `klt` replaced by a recorder, each of the replay's two calls hands the old and the new launch the same argument list, working directory, filtered environment and subprocess options, and both reach the same outcome on a passing, a failing, an empty, a blank and a malformed stdout (10 of 10 paired cases). As a check, the runner was run against this bench's committed inputs under the pinned klt (`klt 0.9.3.dev6665+g7ccd86879437`, Icarus 13.0, cocotb 2.1.0), with both reports' `provenance.klt_git_commit` equal to `klt_last_verified_commit`: 8 of 8 tests pass, the control fails 6 of 8 each by exactly +2 counts, and all 544 readings, the binding cases and the verdicts equal those of the committed `values.json` (only `record` and `inputs` differ: this runner, `sim/mixed-check/run_mixed_check.py` since issue #88 and `sim/gen_bench_requests.py` since issue #86; that check predates the added `tb/run_functional.py` input). `test_transfer_limits.py` passes 4 of 4, including the replay on a disposable copy with its required control failure and the last valid count. The record was not re-run for the repository, that run is a check and not a record, and `reports/20261226-114432-be65ba90/` and the SHA-256 block above remain untouched.

Since #90, the replay also records the digest of `sim/solver_options.py`, which the bench reducer imports, in both `values.json` and `record.md`.
