# Record 20261226-110517-3840956f (mixed check at `vbias` 0.9 V and 1.1 V)

- **Record ID**: `20261226-110517-3840956f.mixed_check_vbias.counts`
- **Verdict**: bench **PASS** (`8/8` tests, 540 units, 0 saturated). Spec figures: see the binding cases.
- **Negative control**: `trip_late_by_2_counts` fails `6/8` tests, each count test by +2 counts on its reference conversion.
- **Calibration**: **uncalibrated**. Readings are counts; no current and no floor is recorded at these `vbias`.

Supersedes `20261226-060716-18fa4922.mixed_check_vbias.counts`. This replay validates missing crossings, checks the delay against a reference with headroom, and selects independent corners for the linear swing estimates.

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
- **Base commit at run start**: `3840956f662d92b1d9017e896f69018e149d66da`
- **Timestamp (UTC)**: `2026-12-26T11:05:17Z`
- **Reproduce**: `python3 sim/transfer-vbias/run_mixed_check_vbias.py`

### SHA-256 (inputs)

```
b203099ea72515e517cd5f3c547bdfab583bce09fc13bd521242b534fdad4357  sim/transfer-vbias/values.json
9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7  rtl/current_adc_ctrl.sv
03ffa5c1b03e4169ce411702472b2d868d6e7fb40ffb8ddf4ede5d6df900a52d  sim/transfer-vbias/test_mixed_check_vbias.py
49855685c36ade3d7f49934b9cf1785c3a4bd966fc3b80faa28b4c315ec8f6e9  sim/transfer-vbias/run_mixed_check_vbias.py
93e9ce624aa98e60be57023f808175056df8dc45bcd20e5033f187b08488d77a  sim/mixed-check/test_mixed_check.py
f2009719f0a5d41e1e5ccb244debe7e721e89b37af4e29aa55f8786c7e049833  sim/mixed-check/run_mixed_check.py
dda26f47b6b4156169c2f9ac7ebda17722808c8e09ed593fc94a0d14f806355c  sim/nominal_values.py
58453402cb47d252b4a4814b944ce9cf9c0929e687c762e5b11ca5fc407787ef  sim/transfer_timing.py
423ae80497deab962a0df31aea32d2fb696fa605e16e2cf051975be0db2975e3  tb/test_current_adc_ctrl.py
2e1a2181c80586aef361cbee79eef597a87012a44711b4e17355e38cab956672  sim/transfer-vbias/mixed_check.fv_request.json
91993b7ece544ca345aa9ff187a37590faa1da8b9c758a567444a1766ed49196  sim/transfer-vbias/mixed_check.control.fv_request.json
```

### SHA-256 (record)

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  control/build_icarus.log
8d23274142a282a25c2f1a61829e3e88f21219241e616a20c8f406826a50b052  control/results_icarus.xml
c1ca3da7489285ff1f650e7261ea9ced9f1dd54247660db0a6084a3017e42178  control/test_icarus.log
f79a536c53e92ae8e0fd2031caf9c46d99fac2dc522ee0879428d863c434445e  control.fv_response.json
fc9d54dc93d1cf7fbc667690c2a882a6791f5793c0df13fa02fbe7ed42db9990  control.results_icarus.xml
cd989c2b3b6830189e243dbd9fb09b608e8a6d5d959cc8030fd16cf0f5904cc1  fv_response.json
856b5ad4ec08638c20b22a9d6197501fddf9d7f88f86e12e5ad1a94583b90f20  results_icarus.xml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/build_icarus.log
2e27f515ccb30333a2ec442f166d25fb27e600df95a844e315c0419be875cba3  run/results_icarus.xml
ffb54da9d62e8814b784cf209a27f6020c6e11da84464ed2811ee1f4e018c6a8  run/test_icarus.log
1cee11109f8144c20ee3fa89439ba6a4b0a1b9918eed6fdb9757f4f999643e6d  values.json
```
