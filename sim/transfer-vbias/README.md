# Transfer at the `vbias` ends (0.9 V and 1.1 V): fleet run record

`current_adc_macro` on the committed transfer deck (`../transfer/transfer.spice`, unchanged) at `vbias` 0.9 V and 1.1 V: the 1.0 V grid's 5 processes x 3 temperatures x 3 supplies x 5 input currents, at both `vbias` ends, plus 10 nA on R2 (the bottom of R2, which the 1.0 V grid does not hold): 540 units in one `klt sim` request. The measured trip times then go through the counter model `rtl/current_adc_ctrl.sv` in a mixed check, so this record turns the ramps into counts at the two corners that bind spec Rows 3 and 10 and Row 1's high-`K` end. Issue #69; DR-0006 §5 "`vbias` scope".

**No floor is measured at 0.9 V or 1.1 V and no current is recorded here.** The floor grid is at 1.0 V only (out of scope); every reading below is a count, and no 1.0 V floor reading is attached to any unit.

Recorded results here are append-only. The requests are written by `../gen_bench_requests.py`; `values.json` is reduced from `report.json` by `../summarize_benches.py`; `reports/<rid>/` is the mixed check's record, written by `run_mixed_check_vbias.py`.

## Results in brief

| Question | R1 | R2 | Verdict |
|---|---|---|---|
| Row 3 candidate: 1 LSB `<= 2.2 %` of the reading at the top of a range, `vbias` 1.1 V, 19.8 MHz. Needs a count of at least 46 (`1 / 45` = 2.222 %) | 52 counts, 1.92 % | 47 counts, 2.13 % | **Met** at the simulated counts, R2 by one count |
| The same, with Row 3's own worst-case terms on the swing (a −1 % trip divider, 15 mV amplifier + 3.8 mV comparator offset; `DR-0002-calc.py`), which the deck does not simulate | 47 counts, 2.13 % | 43 counts, 2.33 % | **Missed** on R2, by 3 counts; met on R1 by one |
| Row 10 (RATIFIED): the largest in-range count, `vbias` 0.9 V, 20.2 MHz, against the 15-bit limit of 32,767 | 15,266 | 15,656 | **Met**, 2.15x and 2.09x inside 32,767 |
| The same, with Row 10's high-`K` terms on the swing (a +1 % trip divider, the offsets with it) | 15,883 | 16,288 | **Met**, 2.06x and 2.01x inside 32,767 |

The Row 3 miss is a miss of the DRAFT candidate under the row's own worst-case arithmetic, not of a ratified bound. Row 3's text is unchanged and the row stays DRAFT; what the simulation leaves out is listed under "What these counts leave out".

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
| Output | `report.json`, `control.report.json`, `values.json`; mixed check `reports/20261226-060716-18fa4922/`; the macro-drift probe `macro-drift.probe.request.json`, `macro-drift.old-macro.report.json`, `macro-drift.new-macro.report.json` (under "klt sim --check") |
| Coverage | 540 of 540 units `pass`; 0 failed, 0 errored, 0 inconclusive. Request status `pass_partial` because `t_trip_sim` is optional and absent at the 90 units at 100 pA, whose trip falls after the deck's 1.2 ms run, as at 1.0 V |

## Measurements

As in `../transfer/README.md`: after a 2 us reset, `amp_out` is timed through `vbias + 50 mV` (`t_a`) and `vbias + 120 mV` (`t_b`); `ramp_v_per_s = 0.07 V / (t_b - t_a)`. `t_trip_sim` is the time `amp_out` crosses `v_trip` (absent where the 1.2 ms run ends first). `C_nom * slope / iin` uses 0.7702 pF (R1) and 7.702 pF (R2) nominal. `t_trip_pred_s = t_a + (vdd / 2 - vbias - 0.05 V) / ramp`, the trip time extrapolated from the window slope at the unit's own `vbias`; at 100 pA it is the only trip time and is labelled extrapolated.

## Results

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

- `C_nom * slope / iin` is 0.906 .. 1.138 at both `vbias` ends, the band the 1.0 V record holds (0.906 .. 1.136): the ratio does not depend on `vbias`, as it should not, since it reads the capacitor and amplifier against a nominal C.
- The trip time follows the swing. Against the 1.0 V record at the same corner, `t_trip` is x 1.123 .. 1.210 at 0.9 V (ideal swing ratio 1.123 at 3.63 V to 1.206 at 2.97 V) and x 0.790 .. 0.877 at 1.1 V (ideal 0.794 to 0.877), except at 1 uA on R2 (x 1.125 .. 1.243 and x 0.753 .. 0.875), where the trip is 2.4 .. 7.6 us against a 100 ns maximum timestep.
- Extrapolated against simulated trip time where both exist: at most 0.29 % on R1 (1 and 10 nA) and 0.26 % on R2 (10 and 100 nA), 8.0 % at 1 uA on R2 for the timestep reason above. The mixed check uses the simulated time wherever it exists and the extrapolated one only at 100 pA.
- 10 nA on R2 is new: 405 .. 775 us at 0.9 V and 266 .. 605 us at 1.1 V, so the bottom of R2 counts 8,090 .. 15,500 at 0.9 V, inside the counter.

## Counts: the mixed check at these `vbias`

`test_mixed_check_vbias.py` (cocotb 2.1.0 on Icarus 13, through the klt pinned in `layout/toolchain.json`, `0.9.3.dev6665+g7ccd86879437`, as every record-writing runner does since #85) feeds every unit's trip time into `rtl/current_adc_ctrl.sv` through the helpers of `tb/test_current_adc_ctrl.py`, with the deck-to-controller mapping of `../mixed-check/test_mixed_check.py` imported unmodified: `t_trip = t_trip_sim - 2.0 us` from the `rst_sw` release, `comp_out` raised `t_trip` after the release, `count` read at `done`. `T_count` is 500 ns on R1 and 50 ns on R2 at the nominal 20 MHz `clk`. Run through `klt functional-verification` by `run_mixed_check_vbias.py`, which writes `reports/<rid>/`.

Record `reports/20261226-060716-18fa4922/`: bench **PASS**, 8 of 8 tests, 540 units, **0 saturated**. Every unit lands on the controller model the 1.0 V record states, `ceil((ceil(tau) + 2) / 10)` on R1 and `max(1, ceil(tau) - 1)` on R2 with `tau = t_trip / T_clk`: `count - t_trip / T_count` is +0.201 .. +1.190 on R1 and −0.996 .. −0.008 on R2 (the 1.0 V record: +0.208 .. +1.192 and −0.988 .. −0.007). `f_out` emitted exactly `count` pulses at every unit. No reading carries a floor or a current (`reading` is `count` everywhere; `floor_reading` says there is none at this `vbias`).

### Binding cases

Per range, the lowest top-of-range count at 1.1 V, where the swing is smallest, at Row 9's slow clock; and the highest bottom-of-range count at 0.9 V, where it is largest, at Row 9's fast clock. Both are picked by trip time, so the corner is named. Expected count is `t_trip / T_count`; the controller count is what the RTL reports for that trip.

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
| R1 | 52.527 | 52.527 x 0.99 = 52.001 | 52 | 1.92 % | met, 6 counts over 46 |
| R2 | 48.090 | 48.090 x 0.99 = 47.609 | 47 | 2.13 % | met, 1 count over 46 |

The controller's count beside it is 53 on R1 and 47 on R2; on R2 the two agree and the margin is one count either way.

### Row 10: the largest in-range count, 0.9 V

| Range | Controller count at 20 MHz | At 20.2 MHz | `32,767 / count` | Verdict |
|---|---|---|---|---|
| R1 (100 pA, extrapolated) | 15116 | 15267 | 2.15x | met |
| R2 (10 nA) | 15500 | 15655 | 2.09x | met |

`target-spec.md` Row 10 names 16,110 at 0.9 V and 20 MHz, 16,271 at 20.2 MHz; the simulated maxima are lower because the deck trips at an ideal `vdd / 2` (next section).

### What these counts leave out

The deck trips at an ideal `vdd / 2`: the trip divider is simulated at its nominal ratio (no mismatch), the comparator is strobed by nothing (`comp_clk` is 0, `amp_out` is watched against `v_trip`), and no amplifier or comparator offset is applied. Row 3's binding case in `target-spec.md` assumes all three, and `DR-0002-calc.py` applies them to the swing: at the low-`K` corner a −1 % trip-divider ratio and 15 mV amplifier + 3.8 mV comparator offset against the swing, at the high-`K` corner a +1 % ratio and the offsets with it. Since the count is proportional to the swing, the same scaling applies to the simulated counts. At both binding corners the ideal swing is `vdd / 2 - vbias`:

| Case | Ideal swing | Swing with the row's terms | Ratio | Count with the row's terms | 1 LSB | Verdict |
|---|---|---|---|---|---|---|
| R1 top, 2.97 V, 1.1 V (Row 3) | 0.385 V | 1.485 x 0.99 − 1.1 − 0.0188 = 0.35135 V | 0.9126 | 52.001 x 0.9126 = 47.456, 47 | 2.13 % | met, 1 count over 46 |
| R2 top, 2.97 V, 1.1 V (Row 3) | 0.385 V | 0.35135 V | 0.9126 | 47.609 x 0.9126 = 43.448, **43** | **2.33 %** | **missed, 3 counts under 46** |
| R1 bottom, 3.63 V, 0.9 V (Row 10) | 0.915 V | 1.815 x 1.01 − 0.9 + 0.0188 = 0.95195 V | 1.0404 | 15,883 | | met, 2.06x |
| R2 bottom, 3.63 V, 0.9 V (Row 10) | 0.915 V | 0.95195 V | 1.0404 | 16,288 | | met, 2.01x |

So, read against Row 3's candidate:

- **At the simulated, ideal-trip counts the candidate is met on both ranges**, R2 by one count.
- **With the terms the row itself assumes, R2 misses**: 43 counts, 2.33 %, against `<= 2.2 %`. R1 holds at 47, by one count. This is a miss of the DRAFT candidate under the row's own arithmetic; the spec row text is unchanged and the row stays DRAFT. It is not a simulation of those terms: no run here measures the divider's ratio error or the offsets, and the comparator's offset at `V_trip` is itself an open item of the row.
- The terms one at a time on R2's 47.609: the −1 % divider alone (1.485 x 0.99 − 1.1 = 0.37015 V, x 0.9614) gives 45.77, 45 counts, 2.22 %; the 18.8 mV of offset alone (0.3662 V, x 0.9512) gives 45.28, 45 counts, 2.22 %. Either by itself is under 46. On R1 each alone gives 49 (2.04 %) and both 47.

For Row 10 the terms go the other way and the limit still holds with 2.01x to spare; the ratified 15-bit counter is not overflowed by 100 pA at 0.9 V high-`K`, nor by 10 nA on R2 at 0.9 V high-`K`, under that arithmetic.

### Negative controls

- **A trip later than the window saturates** (`test_late_trip_saturates`, passed): on each range a trip just inside the 32,768-clock window reads as a count with a count-derived current (R1 32,766, R2 32,764; `ovf` = 0), and a trip driven after the window reads `count` = 32,767, `ovf` = 1, 32,768 count clocks and no count-derived current, and stays so when the late `comp_out` arrives. The runner refuses a record where this is not so, and one where a transfer unit saturates without exactly that reading.
- **Trips fed 2 count clocks late** (`mixed_check.control.fv_request.json`, `MIXED_CHECK_CONTROL=trip_late_by_2_counts`): the model is left alone, so every count test must fail, and does: `control.fv_response.json` status `fail`, 6 of 8 tests, each count test at its first unit with `count` exactly 2 above the model (8,766 for 8,764 at 100 pA; 893 for 891 at 1 nA; 92 for 90 at 10 nA on R1; 8,992 for 8,990 at 10 nA on R2; 898 for 896 at 100 nA; 89 for 87 at 1 uA). `test_inputs` and `test_late_trip_saturates` drive no unit trip and pass. The runner refuses a record unless the control fails in exactly this way.
- **Process axis** (`transfer-vbias.control.request.json`, 4 units on the fleet): the same measurements at every corner on the typical model sections with the process names kept (`typical`, `ff`; 3.3 V, 27 C, 100 nA on R2; both `vbias`). Its cross-process spread check (`ramp_v_per_s_process_spread`, a `derive` over the `process` axis, minimum 0.001) must fail, and does: `control.report.json` status `fail`, that check `fail` in both `vbias` groups with a spread of 0.0, every corner `pass`. The grid request carries the same check and it passes.

## klt sim --check

`klt sim --check` on `report.json` and on `control.report.json` reports `status: drifted`, `diagnosis: indeterminate`. Two of the three repo-side `environment.netlist_closure` entries (the deck, `243d1f78..`, and `design/vendor/comparator.spice`, `0df618e7..`) are `OK`; the third, `design/current_adc_macro.spice`, is `DRIFTED`: both reports ran the macro at `97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69`, and the tree now holds `95f1685362cf3683d542fbc0208c4871ac1b0c1a79b62d8cf6614f55fc5ea8ab`. The edit landed on `main` after the grid had run (PR #80, DR-0007): the three integration switches' junctions `ad`/`as` 0.75p to 1p and `pd`/`ps` 3.5u to 4u, so that the schematic declares the junctions the layout draws. The fourth include, `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice`, is resolved by the executing host and is accepted on the report's PDK stamp, as in `../transfer/README.md`.

**The drift does not move a count.** `macro-drift.probe.request.json` is the grid request cut to its four binding corners (both Row 3 corners, the Row 10 corner on R2, and the Row 10 corner on R1 at 100 pA) without the process-axis check, run locally (`--backend local`, ngspice 47 on the dispatch host, `klt 0.10.13.dev46+gddcbf117d7a3`) against a copy of the tree with the macro at each hash: `macro-drift.old-macro.report.json` carries `97a3fe38..` and `macro-drift.new-macro.report.json` `95f16853..` in `environment.netlist_closure[1]`, the deck and comparator entries being equal. The old-macro run reproduces the fleet's `t_trip_sim` at its three simulated corners to all ten digits recorded. Between the two macros the trip time moves by at most 0.0018 % (`ss`, 3.63 V, 125 C, 10 nA on R2: 777.041589 to 777.027840 us), 0.0008 % at the R1 Row 3 corner and 0.0002 % at the R2 one: under 0.001 counts at every binding case, against a one-count margin. The counts in this record therefore stand for the macro as committed; the grid was not re-run, and a record that re-runs it supersedes this one.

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
736157ef2bdcfe91f50307f17f3bbf66043876c57138410a19d2a0652fa28daa  test_mixed_check_vbias.py
320fedffc1ee7d9edc85dd750ad501dd457a180ffa278169a098ba54edc6ff2f  run_mixed_check_vbias.py
2e1a2181c80586aef361cbee79eef597a87012a44711b4e17355e38cab956672  mixed_check.fv_request.json
91993b7ece544ca345aa9ff187a37590faa1da8b9c758a567444a1766ed49196  mixed_check.control.fv_request.json
50304befaede6f91e2ee31e3f37817a971e7279452aff6d0d07e5d0167c894c7  reports/20261226-060716-18fa4922/values.json
```

The record's own files, as its `record.md` lists them:

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  reports/20261226-060716-18fa4922/control/build_icarus.log
583cb4723f5c33bdef5e52ae9121906bf803365ce6de2a39cb4ca69713687599  reports/20261226-060716-18fa4922/control/results_icarus.xml
6066f7188823bcf54fc2fd09f4fa8e8a4edd11eb4396a77b123ce0302b194887  reports/20261226-060716-18fa4922/control/test_icarus.log
87c21fab92fa1cce787b8f382dad829f235d4e7952c8996ca0ccbfd7720547ef  reports/20261226-060716-18fa4922/control.fv_response.json
7c1bce6d63e85b0fa85c8138ec74494a2403f685151a950d73491804402ed715  reports/20261226-060716-18fa4922/control.results_icarus.xml
b1ca2efe82f64875a00b00a62a22aef67ce79b1940155e57ec76b8bd487d848a  reports/20261226-060716-18fa4922/fv_response.json
6063389693e103954544b176634890c9144a823b5dea63ce8daa9689249c868a  reports/20261226-060716-18fa4922/results_icarus.xml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  reports/20261226-060716-18fa4922/run/build_icarus.log
62257fbb30003a4e32280c74db6f45cbbe5971dd28e512220ca1272a6cd8d814  reports/20261226-060716-18fa4922/run/results_icarus.xml
e98a7f8512529c19d5b0dbf7d1b85f05a6b5de00737d201b4a14309c1f22aa3d  reports/20261226-060716-18fa4922/run/test_icarus.log
```

`record.md` itself carries the input digests.
