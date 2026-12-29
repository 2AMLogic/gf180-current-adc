# Integrating amplifier open-loop AC across 7 PVT corners: fleet run record

Open-loop AC gain (`dc_gain_db >= 60 dB`), unity-gain bandwidth (`gbw_hz >= 10 MHz`),
and phase margin (`phase_margin_deg >= 60°`) of `current_adc_amp` + `current_adc_bias`
loaded by the 10-unit `7.7 pF` Option-B MIM integration bank and `comparator_dut`
(from `../../layout/build/current_adc_macro.spice`), run as a single `klt sim`
batch request on the AWS batch fleet across 7 MOS/resistor/MIM PVT corners
(`typical`, `ss`, `ff`, `fs`, `sf`; `-40 .. 125 °C`; `VDD = 2.97 .. 3.63 V`;
`vbias = 0.9 .. 1.1 V`). Recorded results here are append-only.

| Field | Value |
|---|---|
| Netlist | `amp-ac.spice` (includes `$PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice` and `../../layout/build/current_adc_macro.spice`; AC analysis, no `.control`) |
| Request | `amp-ac.request.json` |
| PDK | `gf180mcuD`, `open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (report `environment.remote.worker_environment.pdk`) |
| Engine | `ngspice` 47, `batch` backend (`aws-batch-fleet`), job `klt-sim-4eaa1ff4e301`, `7` of `7` units pass |
| Client | `klayout-tools==0.10.0` via `uvx --from "klayout-tools==0.10.*" klt sim ... --backend batch --wait-for-capacity 600 --portable-paths` (`runner_klt_version = 0.10.0`, `runner_compatibility = match`) |
| Date | 2026-12-07 |
| Output | `report.json` (`dc_gain_db = 92.06 .. 97.00 dB`, `gbw_hz = 11.34 .. 33.93 MHz`, `phase_margin_deg = 70.71 .. 81.06°`) |

## SHA-256

```
ca36cf936becfe8b86fd23104b35e2992af6c01af8fd069232a5aff04e708ea1  amp-ac.spice
04f0c62ef237309232b7349a853b2a28e63bb563209b7b447c6a11f26126c119  amp-ac.request.json
66666a9838af0e685dc5f0222487dd4a3b6d4fd5ea095d6cd48ce7bf7bb3a3e2  report.json
```

## Supersession (netlist comment header)

`report.json` is append-only and its `environment.netlist_closure` pins the build netlist
`layout/build/current_adc_macro.spice` at `994b841c148f82538261ee8c15813c927cca634f38685f7ca865021728db0d41`.
That file's comment header asserted a `systematic offset < 5 uV` figure that no testbench measured
(input offset across corners is not computed, per `DR-0003` §4). The header was corrected and the views
regenerated; the committed netlist is now
`fdc9559f45ad50e85e7e65faf22b0f951aa355a96e37a0e6df988623c22a9867`.

The delta is the comment header alone: the non-comment SPICE statements are identical to the pinned
netlist (checked by comparing comment-stripped statements of `594bd0c:layout/build/current_adc_macro.spice`
and the regenerated file), so the recorded AC results stand for the corrected netlist. The AC grid was not
re-run. `sim/verify_analog_ngspice.py` (`SUPERSEDED_NETLISTS`) accepts exactly this one recorded
pre/post pair for that path; `layout/verify_current_adc.py` again requires byte-identity with the generator.

The committed LVS record `layout/reports/current_adc_macro.lvs.json` likewise records the pre-correction
reference netlist (`994b841c…`) and is left as-is (append-only); the electrical statements it matched are
unchanged.

## Supersession (switch junction declarations, DR-0007)

The build netlist moved a second time: [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the three switches' declared `ad`, `as`, `pd`
and `ps` to the drawn sizes, and the committed view is now
`2954ee70ac3234d4d2dac19cea5c4ed76f71220c03d01cd56bfdbff16f81f541`. Unlike the comment-header
change above, this one is electrical: the junction area and perimeter of three devices that are
off while the amplifier runs. The AC grid was not re-run, and the record here is not asserted to
hold for the corrected netlist. `sim/verify_analog_ngspice.py` (`SUPERSEDED_NETLISTS`) accepts
the recorded pair and says so when it does.
