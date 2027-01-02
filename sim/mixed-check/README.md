# Mixed check: trip time into counter model: run record

One end-to-end run (issue #7): the trip time of every transfer unit (`../transfer/values.json`: `current_adc_macro` at 100 pA to 1 uA, 5 process corners x 3 temperatures x 3 supplies, 225 units) is fed into the counter model `rtl/current_adc_ctrl.sv` through `klt functional-verification`, and the controller's `count` is recorded against the expected count `t_trip / T_count`. Inputs under the zero-input floor are run to saturation. Digital only: this bench runs no SPICE, adds no analog bench, and changes no RTL or spec row.

Recorded results here are append-only. `run_mixed_check.py` runs the request and its negative control and writes `reports/<rid>/`; `values.json` is the reading of the latest record, one entry per unit.

| Field | Value |
|---|---|
| Bench | `test_mixed_check.py`: cocotb 2.0.1 on Icarus 13, driving `rtl/current_adc_ctrl.sv` through the helpers of `tb/test_current_adc_ctrl.py` (unmodified) |
| Requests | `mixed_check.fv_request.json` (the run), `mixed_check.control.fv_request.json` (negative control) |
| Inputs | `../transfer/values.json` (`a150af27..`), `../floor/values.json` (`b3227d11..`), `rtl/current_adc_ctrl.sv` (`9190a7b3..`), `tb/test_current_adc_ctrl.py` (`423ae804..`); full digests in `record.md` |
| Client | this host's `klt 0.10.1.dev1253+g1d4c078e31e7` (`provenance.klt_version` in each report); a local run, about 4 minutes |
| Invocation | `python3 sim/mixed-check/run_mixed_check.py` |
| Date | 2026-12-08 |
| Record | `reports/20261208-122108-0dd3233b/`: `record.md`, `fv_response.json`, `results_icarus.xml`, `run/`, `control.fv_response.json`, `control.results_icarus.xml`, `control/`, `values.json` |
| Output | `values.json`: 229 readings, 225 values and 4 below floor |
| Calibration | uncalibrated |

## Mapping

The transfer deck holds `rst_sw` closed for 2 us (`Vrstu` PWL 2u to 2.01u) and its `.meas` times are absolute, so `t_trip = t_trip_sim - 2.0 us`. At 100 pA the deck's 1.2 ms run ends before the trip and `t_trip_sim` is absent (45 of 45); `t_trip_pred_s` is used there and the reading is labelled extrapolated. The controller's `rst_sw` release is the `clk` that ends its RESET phase; `comp_out` is raised `t_trip` after that `clk`, where the deck's `amp_out` crosses `v_trip`, and `count` is read when `done` rises. `T_count` is 500 ns on R1 (100 pA, 1 nA, 10 nA) and 50 ns on R2 (100 nA, 1 uA) at the nominal 20 MHz `clk`; the expected count is `t_trip / T_count`. The bench also checks `f_out` emitted exactly `count` pulses and that the reading is the count.

## Results

Count and expected count per injected current over all 45 corners; `i_from_count / i_in` is the count-derived current over the injected current (Uncalibrated, below):

| Input | Range | Trip time | Expected count | Count | Count - expected | `i_from_count / i_in` |
|---|---|---|---|---|---|---|
| 100 pA | R1 | extrapolated | 6479.4 .. 13430.6 | 6480 .. 13431 | +0.208 .. +1.157 | 0.935 .. 1.153 |
| 1 nA | R1 | simulated | 661.8 .. 1367.2 | 662 .. 1368 | +0.220 .. +1.192 | 0.918 .. 1.129 |
| 10 nA | R1 | simulated | 66.3 .. 137.0 | 67 .. 138 | +0.299 .. +1.164 | 0.910 .. 1.121 |
| 100 nA | R2 | simulated | 667.6 .. 1377.0 | 667 .. 1377 | -0.988 .. -0.007 | 0.912 .. 1.120 |
| 1 uA | R2 | simulated | 62.5 .. 135.5 | 62 .. 135 | -0.996 .. -0.027 | 0.930 .. 1.205 |

**The offset observed.** `count` is not `t_trip / T_count`: it reads +0.208 .. +1.192 counts above it on R1 and 0.996 counts below to 0.007 below on R2. Every one of the 225 units lands exactly on one model: `count = ceil((ceil(tau) + 2) / 10)` on R1 and `max(1, ceil(tau) - 1)` on R2, with `tau = t_trip / T_clk`. The bench asserts that model per unit and the runner refuses a record where `count - expected` leaves `[0.2, 1.3)` on R1 or `(-1, 0]` on R2. The mechanism is in the RTL: a `comp_out` rising `tau` clk after the release is sampled at clk `ceil(tau)` and reaches the FSM through the 2-FF synchronizer two clk later. R1 decides at the end of each 10-clk period, so a trip anywhere in a period counts that period and the two synchronizer clk can carry the decision into the next one: +0.2 to +1.3 counts. R2 decides on every clk, and `R2_HEADSTART = 3` releases the integrator 3 clk before the first count clock, one more than the 2 clk the synchronizer adds when `comp_out` arrives by itself: 0 to 1 counts below. The deck has no strobe, so the comparator's own clocking edge, which the RTL header counts as the third clk, is not in this run. Against the reading the offset is at most 0.02 % of the count at 100 pA, 0.18 % at 1 nA, 1.7 % at 10 nA (the top of R1), 0.15 % at 100 nA and 1.6 % at 1 uA (the top of R2): a fraction of one count clock. It is stated here, not corrected in the data.

**Below floor.** Every injected current is above the floor: the largest clocks-running floor reading at a transfer corner is 0.5498 pA (ss, 125 C, 3.3 V) and 100 pA is 182x it, so none of the 225 can exercise the rule. Four inputs the floor bench puts under its 8 fA resolution are run on the controller instead: zero input on R1 and on R2, half the resolution (4 fA) and the largest measured floor reading (0.5498 pA) on R1. With the nominal capacitance and swing their trip would come at 125 s and 0.91 s, far past the 16.384 ms (R1) and 1.638 ms (R2) saturation windows, so no trip is driven and each saturates: `count = 32,767`, `ovf = 1`, 32,768 count clocks, reading **"below floor"**. `values.json` carries no current for any of them. The runner refuses a record in which a below-floor reading carries a count-derived current or a value reading lacks one.

**Uncalibrated.** The count-derived current is `i_from_count = C_nom x (vdd / 2 - vbias) / (count x T_count)` with `C_nom` the nominal 0.7702 pF (x10 on R2). It is **uncalibrated**: nothing here is calibrated against the external reference current, and no accuracy is claimed. Over the corners `i_from_count / i_in` is 0.91 .. 1.15 from 100 pA to 100 nA and 0.93 .. 1.21 at 1 uA. That is the integration capacitor's and amplifier's corner spread, which the transfer bench reads as `C_nom * slope / iin` (0.906 .. 1.136), passed through the count with up to 1.2 counts of quantization (at most 1.7 % at the top of a range, 0.02 % at the bottom); at 1 uA it also carries the 4.4 % by which that bench's simulated and extrapolated trip times disagree (its README). The corner's own trip swing is used, so the supply tracking of `V_trip` (Row 4b) is not in these figures either. An accuracy figure exists only after calibration against the external reference current (spec §3), which this run does not perform; every value reading in `values.json` says so (`reading: "value (uncalibrated)"`, `calibration: "uncalibrated"`).

## Negative control

`mixed_check.control.fv_request.json` is the same request with `MIXED_CHECK_CONTROL=trip_late_by_2_counts`: the bench feeds every trip 2 count clocks late and leaves the model alone. Each per-current test must fail, and does: `control.fv_response.json` status `fail`, 5 of 7 tests failed, each at its first unit with `count` exactly 2 above the model (7,248 for 7,246 at 100 pA; 740 for 738 at 1 nA; 77 for 75 at 10 nA; 744 for 742 at 100 nA; 73 for 71 at 1 uA). `test_inputs` and `test_below_floor_inputs` drive no trip and pass. The runner refuses a record unless the control fails in exactly this way, so the check is shown to see a 2-count error in the trip time it is fed.

## klt functional-verification --check

`klt functional-verification <request> --check <report>` on both committed reports reports `match` for `provenance.request_sha256`, `environment.sources[0].sha256` and `provenance.input.content_hash` (exit 0). The check covers the request and the RTL only; the two testbench modules and the two `values.json` inputs are pinned by the SHA-256 blocks below and in `record.md`.

## Notes

- The trip reaches the controller as `comp_out` rising at the crossing time. The comparator's strobe, offset and delay (`../comparator/`) are not in this run.
- The deck releases `rst_sw` over 2.0 to 2.01 us; the 2.0 us knee, also the `.meas` `TD`, is the reference. The 10 ns release ramp is 0.02 (R1) and 0.2 (R2) of a count clock and is not modelled.
- Per unit, `values.json` also carries the floor bench's clocks-running reading at the same corner (`floor_a`, `floor_reading`), which is a value at 59 of the 90 floor units and "below floor" at the rest.
- The 100 pA conversions are 6,480 to 13,431 counts, inside the 15-bit counter; the 100 pA test takes about 2 minutes and the whole record with its control about 4 minutes on this host.
- Conversion time (Row 8) and quantization (Row 3) are not graded here. This is a harness check that the analog and digital bench sets compose into one reading.
- Nothing is calibrated and no accuracy claim is made.

## SHA-256

```
06e6fb442ab5da76e6061111aadd0ce2043bacb24cb8ff90ab20811163322dc5  mixed_check.fv_request.json
0244c9e503bf2bf43847669dba0dbc6bac4a50c894ce9ce5e50241f0a2d37208  mixed_check.control.fv_request.json
c6ba35e5539abcf5c1eccc61693853f56c1e9da0f9f20948a2cd7ba005829bb0  test_mixed_check.py
5a928dd9b0c2b8bdf29bafed3946954bf27f077f67d4abeb69a366c3626882a6  run_mixed_check.py
45eaa7424603964451baba3b7e882a41b29b51fde02e20aab5481450c1b60b97  values.json
```

The record's own files, as `record.md` lists them:

```
4bbdd11e9b5f72c0de8c744d64c0c603d9ce25bf56582dd7efa4c6dd90589205  reports/20261208-122108-0dd3233b/record.md
33cf02b30d16d8339f3a94c7bd06a53f6eddf9eca05df75adc5ba229f12b5a7b  reports/20261208-122108-0dd3233b/fv_response.json
59e8e5f0d24010b48f8e404c0e043cae60a3920e5d73f7d25713c450d90e2840  reports/20261208-122108-0dd3233b/results_icarus.xml
e11f797e29bc91ecd57176d573bf503aa33e0147a34c71e75b1eacd09189134b  reports/20261208-122108-0dd3233b/control.fv_response.json
5c1c74e80df4a0bb0385810fd2a658215dd4e57be33a10d614c3fcf0fd9f1ba3  reports/20261208-122108-0dd3233b/control.results_icarus.xml
7a40b0eb2b816e7214116e15ea2c2b0f06fbad40849e07a1c9402cfd56a93641  reports/20261208-122108-0dd3233b/run/results_icarus.xml
278641ce04da9c18e03aa42a19d4095a935a7576db18f71a64c51c67918ec841  reports/20261208-122108-0dd3233b/run/test_icarus.log
49516ea5e8c380b0b20a4cb7acee56e63b57058633a3a980cd29c788319c97f2  reports/20261208-122108-0dd3233b/control/results_icarus.xml
e5c5511dfcf7594d975a1c8636475373c30a5aba122710bad7af9c79d9f92840  reports/20261208-122108-0dd3233b/control/test_icarus.log
```

## Supersession (bench scripts, 2026-12-10)

`reports/20261208-122108-0dd3233b/` is append-only: the SHA-256 block above and `record.md` pin `test_mixed_check.py` and `run_mixed_check.py` as they were run, `c6ba35e5539abcf5c1eccc61693853f56c1e9da0f9f20948a2cd7ba005829bb0` and `5a928dd9b0c2b8bdf29bafed3946954bf27f077f67d4abeb69a366c3626882a6`. Both then held the nominal capacitance as their own literal. They now import it from `sim/nominal_values.py` (issue #41), where `C_R1` and the R2 unit count are defined once for every sim script; the committed files are now `b8b950a0eea7c149a40dbb29bcdc65da9e855fdf00536cfe124e19ff02fe3c6f` and `325544160d83c41914fa16a6cac7b67136eec364001be3a52d2bfd1566a30e0f`.

No recorded value can move: `C_R1` is the same number, and `C_R2` is ten times it, bit for bit the `7.702e-12` the scripts held before, so every `i_from_count` is computed from the same two numbers. As a check, the runner was run locally with the changed scripts and its record directed to scratch (`klt 0.10.2.dev16+g0836c1ddaae3`, Icarus 13.0, cocotb 2.0.1): 7 of 7 tests pass, the control fails 5 of 7 each by exactly +2 counts, and all 229 readings and `c_nominal_f` equal those of the committed `values.json`. Outside `record` and `inputs` the two files are equal: a record written from now on also hashes `sim/nominal_values.py`, since the bench reads it. The record was not re-run for the repository, that local run is a check and not a record, and the SHA-256 block keeps the as-run hashes.

## Supersession (test_mixed_check.py, 2026-12-11)

`test_mixed_check.py` (previously `b8b950a0eea7c149a40dbb29bcdc65da9e855fdf00536cfe124e19ff02fe3c6f` after issue #41; as-run `c6ba35e5539abcf5c1eccc61693853f56c1e9da0f9f20948a2cd7ba005829bb0`) now also imports `FLOOR_RES_A` from `sim/nominal_values.py` (issue #44) instead of holding its own 8 fA literal; `test_mixed_check.py` is now `51cff9fa7fe96f9d234ee9ddc09af8d03fcc14c5ba15130af04808982f362939` (`sim/nominal_values.py` is `dda26f47b6b4156169c2f9ac7ebda17722808c8e09ed593fc94a0d14f806355c`; `run_mixed_check.py` is unchanged at `325544160d83c41914fa16a6cac7b67136eec364001be3a52d2bfd1566a30e0f`).

No recorded value moves: `FLOOR_RES_A` is bit for bit the same 8 fA float. As a check, the runner was run locally with the changed scripts and its record directed to scratch (`klt 0.10.2.dev221+gad09cb5d3ac7`, Icarus 13.0, cocotb 2.0.1): 7 of 7 tests pass, the control fails 5 of 7 each by exactly +2 counts, and all 229 readings and `c_nominal_f` equal those of the committed `values.json` (only `record` and `inputs` differ). The record was not re-run for the repository, that local run is a check and not a record, and `reports/20261208-122108-0dd3233b/` and the SHA-256 block above remain untouched.

## Supersession (run_mixed_check.py, 2026-12-26)

`run_mixed_check.py` (as-run `5a928dd9b0c2b8bdf29bafed3946954bf27f077f67d4abeb69a366c3626882a6`; `325544160d83c41914fa16a6cac7b67136eec364001be3a52d2bfd1566a30e0f` after issue #41) now runs the klt pinned in `layout/toolchain.json` through `uvx`, the build `ci/run_fv_request.sh` runs, instead of whichever klt the host has (issue #82). `uvx` is therefore needed on `PATH`, and a first run fetches the pinned commit. Under that build (cocotb 2.1.0; 2.0.1 in the committed record) a failed test's `error_message` carries the assert's own text on a second line after the count line, where the committed control report carries the count line alone. The control check now reads the first line of that message, and the record's control table keeps a multi-line message on one row. The Markdown summary takes the klt version from the baseline report's provenance. `run_mixed_check.py` is now `9b50aa89056b60ead3304539da838d4db34b7f75de24cb830b1d736bf10d05f2`.

No recorded value moves: the check is still the count against the model, 2 apart. As a check, the runner was run in a scratch clone under the pinned klt (`klt 0.9.3.dev6665+g7ccd86879437`, Icarus 13.0, cocotb 2.1.0), with both reports' `provenance.klt_git_commit` equal to `klt_last_verified_commit`: 7 of 7 tests pass, the control fails 5 of 7 each by exactly +2 counts, and all 229 readings and `c_nominal_f` equal those of the committed `values.json` (only `record` and `inputs` differ, the inputs as the paragraph above records). The record was not re-run for the repository, that run is a check and not a record, and `reports/20261208-122108-0dd3233b/` and the SHA-256 block above remain untouched.

## Supersession (klt launch, 2026-12-26)

`run_mixed_check.py` (as-run `5a928dd9b0c2b8bdf29bafed3946954bf27f077f67d4abeb69a366c3626882a6`; `9b50aa89056b60ead3304539da838d4db34b7f75de24cb830b1d736bf10d05f2` after issue #82; `f2009719f0a5d41e1e5ccb244debe7e721e89b37af4e29aa55f8786c7e049833` after issue #69 added the `sim/transfer_timing.py` input) no longer carries its own klt launch. It imports `_run_fv` from `tb/run_functional.py`, beside the klt resolution, redaction, artifact keeping and record verification it already imported from there, and that function now takes the request path as an argument, so the run, its control and the controller's baseline and mutation calls launch klt through one function (issue #88). The launch is the same as both writers' own functions were: `PYTHONPATH` is dropped, the report is parsed on a nonzero exit too so the failing control can be inspected, and empty stdout exits with klt's own stderr. `run_mixed_check.py` is now `1307344c210d8d56abb754b8b7c9b64f329257074c640c8c55f6d1654ffa213a`.

No recorded value moves: with `klt` replaced by a stub, each of the four calls (the controller's baseline and mutation calls, this bench's run and control) hands the old and the new launch the same argument list, working directory and environment, and both reach the same outcome on a passing, a failing, an empty, a blank and a malformed stdout (20 of 20 cases). As a check, the runner was run in a scratch clone under the pinned klt (`klt 0.9.3.dev6665+g7ccd86879437`, Icarus 13.0, cocotb 2.1.0), with both reports' `provenance.klt_git_commit` equal to `klt_last_verified_commit`: 7 of 7 tests pass, the control fails 5 of 7 each by exactly +2 counts, and all 229 readings and `c_nominal_f` equal those of the committed `values.json` (only `record` and `inputs` differ: `test_mixed_check.py`, changed since the record by issues #41, #44 and #69, and `sim/nominal_values.py` and `sim/transfer_timing.py`, inputs the committed record did not hash). `ci/test_fv_record_provenance.py`, which runs both writers, passes for each. The record was not re-run for the repository, that run is a check and not a record, and `reports/20261208-122108-0dd3233b/` and the SHA-256 block above remain untouched.

## Supersession (test_mixed_check.py, 2027-01-02)

`test_mixed_check.py` (as-run `c6ba35e5539abcf5c1eccc61693853f56c1e9da0f9f20948a2cd7ba005829bb0`; `93e9ce624aa98e60be57023f808175056df8dc45bcd20e5033f187b08488d77a` after issue #69) no longer reads `sim/transfer/values.json` and `sim/floor/values.json` at import. Each is read once, when a test first needs it, so the `vbias` replay (`../transfer-vbias/test_mixed_check_vbias.py`), which imports this module for its timing and count helpers and has readings of its own, runs without either file (issue #111). `test_mixed_check.py` is now `6883fed45bb67f524bcdba89e5deaec7880def7164d9399517ac41b8b7e9f258`.

No recorded value moves. As a check, both runners were run in scratch clones under the pinned klt (`klt 0.9.3.dev6665+g7ccd86879437`, Icarus 13.0, cocotb 2.1.0), the replay's clone without the two files. This bench: 7 of 7 tests pass, the control fails 5 of 7 each by exactly +2 counts, and all 229 readings equal those of the committed `values.json`. The replay: 8 of 8 tests pass, the control fails 6 of 8 each by exactly +2 counts, and all 544 readings, the binding cases and the verdicts equal those of `../transfer-vbias/reports/20261226-114432-be65ba90/values.json`. In both, only `record` and `inputs` differ. Those runs are checks and not records; the committed records and the SHA-256 block above remain untouched.
