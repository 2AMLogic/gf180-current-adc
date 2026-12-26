# Record 20261226-060716-18fa4922 (mixed check at `vbias` 0.9 V and 1.1 V)

- **Record ID**: `20261226-060716-18fa4922.mixed_check_vbias.counts`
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
| `test_count_R1_100pA` | failed | count 8766 (ovf 0, pulses 8766) for a trip 4381817329 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=0.100_vr2sel=0.000V/-40C (R1, t_trip_pred_s): expected 8763.635, model 8764 assert (0, 8766, 8766) == (0, 8764, 8764) |
| `test_count_R1_1nA` | failed | count 893 (ovf 0, pulses 893) for a trip 445274733 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=1.000_vr2sel=0.000V/-40C (R1, t_trip_sim): expected 890.549, model 891 assert (0, 893, 893) == (0, 891, 891) |
| `test_count_R1_10nA` | failed | count 92 (ovf 0, pulses 92) for a trip 44605004 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=10.000_vr2sel=0.000V/-40C (R1, t_trip_sim): expected 89.210, model 90 assert (0, 92, 92) == (0, 90, 90) |
| `test_count_R2_10nA` | failed | count 8992 (ovf 0, pulses 8992) for a trip 449542267 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=10.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 8990.845, model 8990 assert (0, 8992, 8992) == (0, 8990, 8990) |
| `test_count_R2_100nA` | failed | count 898 (ovf 0, pulses 898) for a trip 44848991 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=100.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 896.980, model 896 assert (0, 898, 898) == (0, 896, 896) |
| `test_count_R2_1uA` | failed | count 89 (ovf 0, pulses 89) for a trip 4363356 ps after the release typical/vbias=0.900_vdd=2.970_viin_na=1000.000_vr2sel=1.000V/-40C (R2, t_trip_sim): expected 87.267, model 87 assert (0, 89, 89) == (0, 87, 87) |
| `test_late_trip_saturates` | passed |  |

## Provenance

- **Tool versions**: `klt 0.9.3.dev6665+g7ccd86879437`; `icarus` `13.0`; cocotb `2.1.0`; `random_seed = 7`
- **Base commit at run start**: `18fa49224d169e81dc296f06a413db1446cd0e89`
- **Timestamp (UTC)**: `2026-12-26T06:07:16Z`
- **Reproduce**: `python3 sim/transfer-vbias/run_mixed_check_vbias.py`

### SHA-256 (inputs)

```
b203099ea72515e517cd5f3c547bdfab583bce09fc13bd521242b534fdad4357  sim/transfer-vbias/values.json
9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7  rtl/current_adc_ctrl.sv
736157ef2bdcfe91f50307f17f3bbf66043876c57138410a19d2a0652fa28daa  sim/transfer-vbias/test_mixed_check_vbias.py
320fedffc1ee7d9edc85dd750ad501dd457a180ffa278169a098ba54edc6ff2f  sim/transfer-vbias/run_mixed_check_vbias.py
51cff9fa7fe96f9d234ee9ddc09af8d03fcc14c5ba15130af04808982f362939  sim/mixed-check/test_mixed_check.py
9b50aa89056b60ead3304539da838d4db34b7f75de24cb830b1d736bf10d05f2  sim/mixed-check/run_mixed_check.py
dda26f47b6b4156169c2f9ac7ebda17722808c8e09ed593fc94a0d14f806355c  sim/nominal_values.py
423ae80497deab962a0df31aea32d2fb696fa605e16e2cf051975be0db2975e3  tb/test_current_adc_ctrl.py
2e1a2181c80586aef361cbee79eef597a87012a44711b4e17355e38cab956672  sim/transfer-vbias/mixed_check.fv_request.json
91993b7ece544ca345aa9ff187a37590faa1da8b9c758a567444a1766ed49196  sim/transfer-vbias/mixed_check.control.fv_request.json
```

### SHA-256 (record)

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  control/build_icarus.log
583cb4723f5c33bdef5e52ae9121906bf803365ce6de2a39cb4ca69713687599  control/results_icarus.xml
6066f7188823bcf54fc2fd09f4fa8e8a4edd11eb4396a77b123ce0302b194887  control/test_icarus.log
87c21fab92fa1cce787b8f382dad829f235d4e7952c8996ca0ccbfd7720547ef  control.fv_response.json
7c1bce6d63e85b0fa85c8138ec74494a2403f685151a950d73491804402ed715  control.results_icarus.xml
b1ca2efe82f64875a00b00a62a22aef67ce79b1940155e57ec76b8bd487d848a  fv_response.json
6063389693e103954544b176634890c9144a823b5dea63ce8daa9689249c868a  results_icarus.xml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  run/build_icarus.log
62257fbb30003a4e32280c74db6f45cbbe5971dd28e512220ca1272a6cd8d814  run/results_icarus.xml
e98a7f8512529c19d5b0dbf7d1b85f05a6b5de00737d201b4a14309c1f22aa3d  run/test_icarus.log
50304befaede6f91e2ee31e3f37817a971e7279452aff6d0d07e5d0167c894c7  values.json
```
