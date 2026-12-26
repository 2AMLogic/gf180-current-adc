# Record 20261226-055050-0fe31071 (mixed check at `vbias` 0.9 V and 1.1 V)

- **Record ID**: `20261226-055050-0fe31071.mixed_check_vbias.counts`
- **Verdict**: bench **PASS** (`8/8` tests, 540 units, 0 saturated). Spec figures: see the binding cases.
- **Negative control**: `trip_late_by_2_counts` fails `6/8` tests, each count test by exactly +2 counts.
- **Calibration**: **uncalibrated**. Readings are counts; no current and no floor is recorded at these `vbias`.

## Binding cases (expected count `t_trip / T_count` / controller count)

The deck trips at an ideal `vdd / 2`. The last column applies the spec's own worst-case terms to the swing
(`DR-0002-calc.py`: a +/-1 % trip-divider ratio and 15 mV amplifier + 3.8 mV comparator offset; Row 3's
low-`K` signs at the top of a range, Row 10's high-`K` signs at the bottom), which the deck does not simulate.

| Range | Case | Input | vbias | Corner | t_trip (us) | At 20 MHz | Clock | With Row 9 tolerance | Swing and count with the row's terms |
|---|---|---|---|---|---|---|---|---|---|
| R1 | min top-of-range | 10 nA | 1.1 V | `ff/vbias=1.100_vdd=2.970_viin_na=10.000_vr2sel=0.000V/125C` | 26.2633 | 52.53 / 53 | x0.99 | 52.00 / 53 | 0.35135 V (x0.9126) / 47 |
| R1 | max bottom-of-range | 0.1 nA | 0.9 V | `ss/vbias=0.900_vdd=3.630_viin_na=0.100_vr2sel=0.000V/27C` | 7557.4151 | 15114.83 / 15116 | x1.01 | 15265.98 / 15267 | 0.95195 V (x1.0404) / 15883 |
| R2 | min top-of-range | 1000 nA | 1.1 V | `ff/vbias=1.100_vdd=2.970_viin_na=1000.000_vr2sel=1.000V/125C` | 2.4045 | 48.09 / 48 | x0.99 | 47.61 / 47 | 0.35135 V (x0.9126) / 43 |
| R2 | max bottom-of-range | 10 nA | 0.9 V | `ss/vbias=0.900_vdd=3.630_viin_na=10.000_vr2sel=1.000V/125C` | 775.0416 | 15500.83 / 15500 | x1.01 | 15655.84 / 15655 | 0.95195 V (x1.0404) / 16288 |

Row 3 candidate `<= 2.2 %` needs a count of at least 46: {'R1': 'met', 'R2': 'met'} at the simulated
counts; {'R1': 'met', 'R2': 'missed'} with Row 3's worst-case terms. Counter limit 32767:
{'R1': 'met', 'R2': 'met'} at the simulated counts; {'R1': 'met', 'R2': 'met'} with Row 10's.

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
| `test_count_R1_100pA` | failed | count 8766 (ovf 0, pulses 8766) for a trip 4381817329 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=0.100_vr2sel=0.000V/-40C (R1, t_trip_pred_s): expected 8763.635, model 8764 |
| `test_count_R1_1nA` | failed | count 893 (ovf 0, pulses 893) for a trip 445274733 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=1.000_vr2sel=0.000V/-40C (R1, t_trip_sim): expected 890.549, model 891 |
| `test_count_R1_10nA` | failed | count 92 (ovf 0, pulses 92) for a trip 44605004 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=10.000_vr2sel=0.000V/-40C (R1, t_trip_sim): expected 89.210, model 90 |
| `test_count_R2_10nA` | failed | count 8992 (ovf 0, pulses 8992) for a trip 449542267 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=10.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 8990.845, model 8990 |
| `test_count_R2_100nA` | failed | count 898 (ovf 0, pulses 898) for a trip 44848991 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=100.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 896.980, model 896 |
| `test_count_R2_1uA` | failed | count 89 (ovf 0, pulses 89) for a trip 4363356 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=1000.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 87.267, model 87 |
| `test_late_trip_saturates` | passed |  |

## Provenance

- **Tool versions**: `klt 0.10.13.dev46+gddcbf117d7a3`; `icarus` `13.0`; cocotb `2.0.1`; `random_seed = 7`
- **Base commit at run start**: `0fe310711951a740975b05f0e06d13d95b1849e5`
- **Timestamp (UTC)**: `2026-12-26T05:50:50Z`
- **Reproduce**: `python3 sim/transfer-vbias/run_mixed_check_vbias.py`

### SHA-256 (inputs)

```
b203099ea72515e517cd5f3c547bdfab583bce09fc13bd521242b534fdad4357  sim/transfer-vbias/values.json
9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7  rtl/current_adc_ctrl.sv
736157ef2bdcfe91f50307f17f3bbf66043876c57138410a19d2a0652fa28daa  sim/transfer-vbias/test_mixed_check_vbias.py
680bc3501415062eaff9890c25859eeb443b29780bb9b477160a5ce8f74567d9  sim/transfer-vbias/run_mixed_check_vbias.py
51cff9fa7fe96f9d234ee9ddc09af8d03fcc14c5ba15130af04808982f362939  sim/mixed-check/test_mixed_check.py
325544160d83c41914fa16a6cac7b67136eec364001be3a52d2bfd1566a30e0f  sim/mixed-check/run_mixed_check.py
dda26f47b6b4156169c2f9ac7ebda17722808c8e09ed593fc94a0d14f806355c  sim/nominal_values.py
423ae80497deab962a0df31aea32d2fb696fa605e16e2cf051975be0db2975e3  tb/test_current_adc_ctrl.py
2e1a2181c80586aef361cbee79eef597a87012a44711b4e17355e38cab956672  sim/transfer-vbias/mixed_check.fv_request.json
91993b7ece544ca345aa9ff187a37590faa1da8b9c758a567444a1766ed49196  sim/transfer-vbias/mixed_check.control.fv_request.json
```

### SHA-256 (record)

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  control/build_icarus.log
9b51af59841f4b0b6a5809c278c4df6ff42e60f7ab028c444eac9199d57fc260  control/results_icarus.xml
e5aa5cc02912ff751bec6536eadc4047e01dca657a2ab33ba98aa3ca9933deb8  control/test_icarus.log
5b3f556b0a89669a9aaee58708def75f1f5e63438c29d9b6287455af9cfb7ef8  control.fv_response.json
e187baebbb1ea22959b8b8ee5457d044826bdf59387960d14a0c800b2527410d  control.results_icarus.xml
83f2a70f9a962e0fd759008752b3c0d03f9b2d2c8129f2946e2f9922115f2f16  fv_response.json
7b75a80abe0da4abeee17cd8ef2e33ed8a792d14183f093a637208340656513e  results_icarus.xml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/build_icarus.log
be4ab4a1927231370cbc892cd4ba911ae80ee3b7502af3a7441e6cadeb032fb7  run/results_icarus.xml
461aa602b115fdda452b27cb78888a7c4178c6eb1a0148ad4e1ccfde0cb978c9  run/test_icarus.log
964ba6f9734d0d1f30c22f2b93db83ee3d0049c08578f6087ba8b28ea0193176  values.json
```
