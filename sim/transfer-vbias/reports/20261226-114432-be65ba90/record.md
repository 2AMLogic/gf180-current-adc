# Record 20261226-114432-be65ba90 (mixed check at `vbias` 0.9 V and 1.1 V)

- **Record ID**: `20261226-114432-be65ba90.mixed_check_vbias.counts`
- **Verdict**: bench **PASS** (`8/8` tests, 540 units, 0 saturated). Spec figures: see the binding cases.
- **Negative control**: `trip_late_by_2_counts` fails `6/8` tests, each count test by +2 counts on its reference conversion.
- **Calibration**: **uncalibrated**. Readings are counts; no current and no floor is recorded at these `vbias`.

Supersedes `20261226-110517-3840956f.mixed_check_vbias.counts`. This replay verifies the analog report, its 108 process-spread groups and all 540 requested operating points before grading the RTL counts.

## Binding cases (expected count `t_trip / T_count` / controller count)

The fleet macro trips at the nominal divider. The RTL count is measured at 20 MHz. The last column
uses the controller timing model at the clock limit. Row 3 uses the floor of the continuous count.
A floor close to an integer can change with the transient timestep.

| Range | Case | Input | vbias | Corner | t_trip (us) | At 20 MHz | Clock | At clock limit |
|---|---|---|---|---|---|---|---|---|
| R1 | min top-of-range | 10 nA | 1.1 V | `ff/vbias=1.100_vdd=2.970_viin_na=10.000_vr2sel=0.000V/125C` | 26.2633 | 52.527 / 53 | x0.99 | 52.00129 / 53 |
| R1 | max bottom-of-range | 0.1 nA | 0.9 V | `ss/vbias=0.900_vdd=3.630_viin_na=0.100_vr2sel=0.000V/27C` | 7557.4151 | 15114.830 / 15116 | x1.01 | 15265.97844 / 15267 |
| R2 | min top-of-range | 1000 nA | 1.1 V | `ff/vbias=1.100_vdd=2.970_viin_na=1000.000_vr2sel=1.000V/125C` | 2.4045 | 48.090 / 48 | x0.99 | 47.60922 / 47 |
| R2 | max bottom-of-range | 10 nA | 0.9 V | `ss/vbias=0.900_vdd=3.630_viin_na=10.000_vr2sel=1.000V/125C` | 775.0416 | 15500.832 / 15500 | x1.01 | 15655.84010 / 15655 |

### Linear estimates with the row terms

At each eligible corner, scale the release-to-trip time by the ratio of shifted to ideal swing.
The shift combines the 1 % divider term and 15 mV + 3.8 mV offsets from DR-0002. Select the
extreme after scaling. Startup voltage and curvature can change the count at a shifted threshold.
The projected integer margins below have that limitation.

| Range | Case | Corner of estimate | Ideal swing (V) | Shifted swing (V) | Continuous count at clock limit | Floor (Row 3) | Controller count (Row 10) | ovf |
|---|---|---|---|---|---|---|---|---|
| R1 | min top-of-range | `ff/vbias=1.100_vdd=2.970_viin_na=10.000_vr2sel=0.000V/125C` | 0.38500 | 0.35135 | 47.456 | 47 | 48 | 0 |
| R1 | max bottom-of-range | `ss/vbias=0.900_vdd=3.630_viin_na=0.100_vr2sel=0.000V/27C` | 0.91500 | 0.95195 | 15882.457 | 15882 | 15883 | 0 |
| R2 | min top-of-range | `ff/vbias=1.100_vdd=2.970_viin_na=1000.000_vr2sel=1.000V/125C` | 0.38500 | 0.35135 | 43.448 | 43 | 43 | 0 |
| R2 | max bottom-of-range | `ss/vbias=0.900_vdd=3.630_viin_na=10.000_vr2sel=1.000V/125C` | 0.91500 | 0.95195 | 16288.062 | 16288 | 16288 | 0 |

Row 3 candidate `<= 2.2 %` requires at least 46 counts. Ideal trip {'R1': 'met', 'R2': 'met'}.
Linear estimate {'R1': 'met', 'R2': 'missed'}. Counter limit 32767. Ideal trip
{'R1': 'met', 'R2': 'met'}. Linear estimate {'R1': 'met', 'R2': 'met'}.

## Tests

| Test | Status |
|---|---|
| `test_inputs` | passed |
| `test_count_R1_100pA` | passed |
| `test_count_R1_1nA` | passed |
| `test_count_R1_10nA` | passed |
| `test_count_R2_10nA` | passed |
| `test_count_R2_100nA` | passed |
| `test_count_R2_1uA` | passed |
| `test_late_trip_saturates` | passed |

## Trip inside and after the saturation window

| Range | Trip | t_trip (ms) | Count | ovf | Count clocks | Count-derived current |
|---|---|---|---|---|---|---|
| R1 | inside | 16.38249 | 32766 | 0 | 32766 | yes |
| R1 | late | 16.38899 | 32767 | 1 | 32768 | no |
| R2 | inside | 1.63824 | 32764 | 0 | 32764 | yes |
| R2 | late | 1.63889 | 32767 | 1 | 32768 | no |

## Negative control (`control.fv_response.json`)

| Test | Status | Failure |
|---|---|---|
| `test_inputs` | passed |  |
| `test_count_R1_100pA` | failed | count 13 (ovf 0, pulses 13) for delay-control reference, model 11 assert (0, 13, 13) == (0, 11, 11) |
| `test_count_R1_1nA` | failed | count 13 (ovf 0, pulses 13) for delay-control reference, model 11 assert (0, 13, 13) == (0, 11, 11) |
| `test_count_R1_10nA` | failed | count 13 (ovf 0, pulses 13) for delay-control reference, model 11 assert (0, 13, 13) == (0, 11, 11) |
| `test_count_R2_10nA` | failed | count 12 (ovf 0, pulses 12) for delay-control reference, model 10 assert (0, 12, 12) == (0, 10, 10) |
| `test_count_R2_100nA` | failed | count 12 (ovf 0, pulses 12) for delay-control reference, model 10 assert (0, 12, 12) == (0, 10, 10) |
| `test_count_R2_1uA` | failed | count 12 (ovf 0, pulses 12) for delay-control reference, model 10 assert (0, 12, 12) == (0, 10, 10) |
| `test_late_trip_saturates` | passed |  |

## Provenance

- **Tool versions**: `klt 0.9.3.dev6665+g7ccd86879437`; `icarus` `13.0`; cocotb `2.1.0`; `random_seed = 7`
- **Base commit at run start**: `be65ba9013719da9cef5710ae814823513102556`
- **Timestamp (UTC)**: `2026-12-26T11:44:32Z`
- **Reproduce**: `python3 sim/transfer-vbias/run_mixed_check_vbias.py`

### SHA-256 (inputs)

```
f6abc547b8ec0e4b259d059ebf473a58191eb6bdca8da618b50868fb2c9d0474  sim/transfer-vbias/report.json
b203099ea72515e517cd5f3c547bdfab583bce09fc13bd521242b534fdad4357  sim/transfer-vbias/values.json
9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7  rtl/current_adc_ctrl.sv
102029e61785b2c87e82b0348bb04b00a194b4b5068ec52e7569e6c65ebe245b  sim/transfer-vbias/test_mixed_check_vbias.py
c2bdcc7ed9b4f89dbd0a01fd4aacb19c914843e7f6cc3cac07a27f4122096226  sim/transfer-vbias/run_mixed_check_vbias.py
93e9ce624aa98e60be57023f808175056df8dc45bcd20e5033f187b08488d77a  sim/mixed-check/test_mixed_check.py
f2009719f0a5d41e1e5ccb244debe7e721e89b37af4e29aa55f8786c7e049833  sim/mixed-check/run_mixed_check.py
dda26f47b6b4156169c2f9ac7ebda17722808c8e09ed593fc94a0d14f806355c  sim/nominal_values.py
2f392a52a42b889da5dacc90b795d1ed46eff97693dd9e321b6bc0c387f59096  sim/gen_bench_requests.py
03ca41e5f0e24e6dde3d94babbabe41b444c8362ef40d47a8b2d761459375bd4  sim/summarize_benches.py
cc964988206ce4575883759e74e69783dfebaea16013eedcf99b80664f01487d  sim/transfer_vbias_grid.py
58453402cb47d252b4a4814b944ce9cf9c0929e687c762e5b11ca5fc407787ef  sim/transfer_timing.py
423ae80497deab962a0df31aea32d2fb696fa605e16e2cf051975be0db2975e3  tb/test_current_adc_ctrl.py
2e1a2181c80586aef361cbee79eef597a87012a44711b4e17355e38cab956672  sim/transfer-vbias/mixed_check.fv_request.json
91993b7ece544ca345aa9ff187a37590faa1da8b9c758a567444a1766ed49196  sim/transfer-vbias/mixed_check.control.fv_request.json
```

### SHA-256 (record)

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  control/build_icarus.log
46b03d8631112966a2db7d89cb956e5055a24b721f62708109ac279a98d844a2  control/results_icarus.xml
defcaccef3a68574fd54ee9b5506417f949d5d2fa4052e85f93bbab53b1a9345  control/test_icarus.log
8d47171150fb5dd5029e53cc6d439c57459cf8138de5e1e6a605ef3be62c84f3  control.fv_response.json
698a0291c369cacc0b72b5ba6d3de450ac3486335eca04996cc531bdac383a64  control.results_icarus.xml
4a5a76759b64e19ece0f896f7ecb68ebb60a8def4811e05f329dd9825ba9b865  fv_response.json
5499b5f8dcc48c02a024123661415a655dc7575ae1b9bd52a93338c93e8a6148  results_icarus.xml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/build_icarus.log
b1b860d9a7e56e7e855b827660ef05b51c1c6119e8809b227ae6a574100441d2  run/results_icarus.xml
a5544c0d2d925cb64a0cdadbc72c2f4ac1d280bbe4646f87023fc400e3f1be99  run/test_icarus.log
b7e60ea0048cd00e5f7e37bf518890d2e7aa02f9a1e5862d984fe657d58dee38  values.json
```
