# layout/pex: parasitic extraction of `current_adc_macro` (issue #70)

`../build/current_adc_macro.gds` with parasitics, extracted through the klt pinned in
`../toolchain.json` and checked against the netlist the layout is LVS-matched to. It is the
netlist the benches in [`../../sim/pex/`](../../sim/pex/README.md) compare with the schematic.
The LVS match is on topology, device count and W/L, not on MIM capacitance
(`../README.md`); the check here adds that, and it yields the schematic name of every net
the layout leaves anonymous, which is what lets a bench measure `v(xadc.amp_out)` on the
extracted netlist.

Recorded results are append-only.

| Field | Value |
|---|---|
| Stream | `../build/current_adc_macro.gds`, `sha256:c7b5199bd94098502a81e1a6684e611d9450be94d4396c53261d3cafd529b38a` (`check.json` `stream_sha256`; the same stream `../reports/` cites for DRC and LVS) |
| Reference | `../build/current_adc_macro.spice`, `sha256:fdc9559f45ad50e85e7e65faf22b0f951aa355a96e37a0e6df988623c22a9867` |
| Tool | `klt extract` at klt `7ccd868794371c038f08a74a40a7c06de809e774` (`klt_install`, `klt 0.9.3.dev6665`), on KLayout 0.30.13, the engine klt's own lock names, so the report's `klayout_version_mismatch` is false |
| PDK, deck | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`; deck `gf180mcu`, `metal_top=11K`, `poly_res=1k`, MIM `cap_mim_2f0_m4m5_noshield`, parasitic corner `nominal` (the deck's default) |
| Options | `--parasitics --pdk gf180mcuD --deck-option metal_top=11K --deck-option poly_res=1k --substrate-tie-ohms 0 --pins i_in,vbias,rst_sw,range_r2,comp_clk,comp_out,comp_outb,VDD,VSS --critical-net i_in --critical-net amp_out --critical-net c2_node` (`run_pex.py`) |
| Output | `current_adc_macro.pex.spice` (`sha256:3953f5db8d650b250ac8470d39101ec044fcd8552c5badfb98b4649de531eaa3`), `current_adc_macro.pex.report.json`, `current_adc_macro.pex.sim.spice`, `check.json` |
| Date | 2026-12-25 |

`--deck-option` values are the ones `../verify_current_adc.py` verifies the layout with. The
integrator nets carry no label in the layout, so `run_pex.py` extracts twice: the first pass
is matched to the schematic, which names them, and the second repeats the extraction with
`amp_out`, `c2_node` and `i_in` as `--critical-net`, so their same-layer (lateral) coupling is
computed too. Both passes are the same pinned klt.

## What the check confirms

`check_pex.py` compares the raw extracted netlist with the reference and exits 1 on any
finding. `python3 layout/pex/check_pex.py` re-derives `check.json` and
`current_adc_macro.pex.sim.spice` from the committed stream, report, reference and netlist,
and fails if either committed file is not that; it also fails if the report does not describe
the committed GDS and netlist.

- **Device count.** 80 in both: 27 `nfet_03v3`, 31 `pfet_03v3`, 9 `ppolyf_u_1k`, 13
  `cap_mim_2f0_m4m5_noshield`.
- **Pins.** The same nine ports in the same order: `i_in vbias rst_sw range_r2 comp_clk
  comp_out comp_outb VDD VSS`, and each has a device terminal on it.
- **Connectivity, model and drawn size.** With every parasitic series resistor shorted and
  every parasitic capacitor dropped, the two device graphs are identical: a joint refinement
  of the two net graphs anchored at the ports, then a device-by-device comparison of model,
  W/L, resistor width and length, and MIM `c_width`/`c_length`. A device whose gate moved to
  another net, or a changed size, fails it.
- **MIM capacitance.** Each of the 13 MIM units is 19.44 × 19.44 µm on the same two nets as
  in the schematic. With `--pdk` the extracted cards bind the PDK subcircuit and carry the
  geometry, not a farad value, so `check.json` states the value the geometry implies at the
  typical corner, at zero volts and 25 °C: 0.7706 pF per unit (the model's `1.99e-3 F/m²`
  area and `2.383e-10 F/m` perimeter terms in the PDK's `sm141064_mim.spice`), which is the
  `C_R1 = 0.7702 pF` of `../sim/nominal_values.py` to
  0.05 %. The `mimcap_ss` and `mimcap_ff` sections apply to the extracted units as they do to
  the schematic's.
- **The switches' junctions.** For `XM_rst`, `XM_range` and `XM_park` the declared `ad`, `as`,
  `pd` and `ps` equal the extracted `AD`, `AS`, `PD` and `PS`: 1.0 µm² and 4.0 µm each way
  (`check.json` `switch_junctions`). LVS compares no MOSFET's diffusion, so this is the only
  check on it; the test shows it refuses the 0.75 p / 3.5 u declaration.

`test_check_pex.py` is the negative control, and CI runs it: the committed netlist passes;
removing **any one** of the 80 device cards, or **any one** of the nine pins, fails with the
device-count or the ports finding; so does a MIM unit shortened to 19 µm, and a single gate
wire moved from `i_in` to `vbias`.

## Node names

The layout names 25 nets `$N`. The match gives each its schematic name; the integrator's are
`$27` → `amp_out` and `$33` → `c2_node` (`check.json` `net_names` has all 25).
`current_adc_macro.pex.sim.spice` is the raw netlist with only those names substituted, and
`check_pex.py` fails if the committed file is not that substitution. Each net is a star: its
device terminals sit on `<net>__t<n>` nodes behind a resistor to the hub `<net>`, and the
parasitic capacitors hang on the hub nodes. A bench that reads `v(xadc.amp_out)` therefore
reads the hub; `amp_out`'s lumped series resistance is 380 Ω, which drops 0.4 nV at 1 pA.

## Extracted capacitance (`check.json` `integrator_parasitics`)

| Net | To substrate | Coupled to other nets | Total | Series resistance | Coupled to the other integrator nets |
|---|---|---|---|---|---|
| `i_in` | 38.1 fF | 15.6 fF | 53.7 fF | 224 Ω | `amp_out` 0.16 fF, `c2_node` 0.02 fF |
| `amp_out` | 172.3 fF | 35.7 fF | 208.0 fF | 380 Ω | `c2_node` 11.7 fF, `i_in` 0.16 fF |
| `c2_node` | 62.3 fF | 15.6 fF | 77.8 fF | 63 Ω | `amp_out` 11.7 fF, `i_in` 0.02 fF |

Over the whole macro: 34 net capacitors and 174 coupling capacitors, 1.505 pF to substrate
and 60.2 fF coupled; 285 resistors, 4.61 kΩ in total. The integration capacitance is the MIM
units between `amp_out` and `i_in` (R1) or `c2_node` (R2); the extraction adds 0.16 fF between
`amp_out` and `i_in` and none between `amp_out` and `c2_node` beyond the units, against 0.77 pF
and 7.7 pF. Capacitance from `i_in` or `c2_node` to substrate is not part of it: the amplifier
holds that node still, so it carries no current.

## Limits of this extraction

These bound every number in `../../sim/pex/`.

- **Coupling.** Vertical overlap between nets on adjacent layers is computed for every net
  pair. Lateral (same-layer) coupling is computed only for a pair with `i_in`, `amp_out` or
  `c2_node` on one side; for every other pair it is absent, and it is added on top of each
  net's substrate term rather than taken from it (klt's stated simplification). Fringe
  shielding between neighbours is not modelled.
- **Substrate.** One global net `vsubs`, tied to ground with 1 mΩ (`--substrate-tie-ohms 0`).
  Every "to substrate" capacitance is to ground. klt's default would leave it floating
  (1e12 Ω), which would leave those capacitances without effect in transient analysis. There
  is no substrate resistance network, so no substrate noise coupling.
- **Resistance.** One lumped series resistance per net, split as a star across that net's
  terminals; not a distributed RC ladder (`--distributed-rc` not used).
- **Ignored layers.** klt warns that 8 layers with 9216 shapes are outside the deck's
  connectivity graph. They are the macro's own dummy fill, `comp_dummy` 22/4, `poly2_dummy`
  30/4 and `Metal1_dummy` to `Metal5_dummy` 34/4 to 81/4 (9215 shapes), and its border 63/0
  (1 shape), all written by `../gen_current_adc.py` and carrying no connection. Extraction
  therefore loses no wire and no device terminal. What it does not carry is those tiles' own
  capacitance to the nets around them.
- **Devices.** Each of the 58 MOSFETs carries its drawn `AS`, `AD`, `PS` and `PD`. The
  schematic states them for the comparator's 15 devices and the three switches
  (`ad=as=0.75p`, `pd=ps=3.5u`) and gives none for the bias generator's and amplifier's 28;
  the extracted switches are 1 pF and 4 µm. LVS does not compare these.
- **Quasi-static.** One frequency-independent R and C per net; no inductance (`l_count` 0).
- **Netlist binding.** `check.json` ties the netlist to the stream hash, the klt commit and the
  engine version. A change to the layout, the PDK or the pin supersedes this record; it does
  not edit it.

## Reproduce

From the repository root, with `uv` on `PATH` and nothing else installed:

```bash
python3 layout/pex/run_pex.py       # extract through the pinned klt, check, rewrite the four outputs
python3 layout/pex/check_pex.py     # verify the committed files; exit 1 if stale
python3 layout/pex/test_check_pex.py
```

`run_pex.py` installs nothing: it runs `uvx --with klayout==0.30.13 --from <klt_install>`,
which resolves the pinned commit into a throwaway environment.

## Switch junctions (DR-0007)

The reference netlist moved after this extraction: [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md)
set the three switches' declared `ad`, `as`, `pd`, `ps` in `design/current_adc_macro.spice` from
`0.75p` / `3.5u` to the drawn `1p` / `4u`. The hash in the table above (`fdc9559f…`) is the
reference the extraction was matched to; the tree holds `2954ee70ac3234d4d2dac19cea5c4ed76f71220c03d01cd56bfdbff16f81f541`.
The stream, the raw netlist, the report and `current_adc_macro.pex.sim.spice` are unchanged.
`check.json` is re-derived against the new reference and differs in its `reference_sha256` and
the `switch_junctions` table alone. Before the change the check above did not exist and the
schematic declared less junction than the layout drew, which lowered every schematic-level floor
at 125 °C; the measurement is in [`sim/pex/README.md`](../../sim/pex/README.md).

What the other 55 MOSFETs declare is not checked. The comparator's 27, not the 15 the
Devices bullet above counts (its NMOS alone), declare expressions of `W` and `nf` with a 0.18 µm
source and drain width, which is not the 1.0 µm the layout draws; the macro's other 28, the
inverter, bias generator and amplifier devices, declare nothing, so the PDK wrapper gives them
zero-area junctions in schematic simulation. Neither is on a path this record measures, and neither is
settled by DR-0007.

