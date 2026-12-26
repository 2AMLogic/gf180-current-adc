# DR-0007: The switches' declared junction sizes

- **Status**: proposed
- **Date**: 2026-12-25
- **Decided by**: Builder agent, issue #79
- **Related**: [DR-0002](DR-0002-range-and-floor.md) §2.1 to §2.5 (the floor these
  junctions set), [DR-0006](DR-0006-recorded-evidence-and-status.md) (what the
  committed records show), [`sim/pex/`](../../sim/pex/README.md) (the measurement
  this record rests on), [`layout/pex/`](../../layout/pex/README.md) (the check it
  adds), [`spec/target-spec.md`](../target-spec.md) Row 6.

## Context

The reset, range and park switches (`XM_rst`, `XM_range`, `XM_park`, W = 1 µm,
L = 2 µm) sit on the integrator nets, and their junction leakage is the floor at
125 °C. Two files stated their junction sizes, and they disagreed:

- `design/current_adc_macro.spice` declared `ad = as = 0.75 p` and `pd = ps = 3.5 u`.
  The figure is [DR-0002](DR-0002-range-and-floor.md) §2.3's "own share of the
  input node": 3 µm² of diffusion shared over four 1 µm devices. It was an
  assumption made before a layout existed, and the device-model record
  `sim/switch-leakage/junction/` measured it as its "set A" (0.190 pA per switch
  at 125 °C, bias 2).
- `layout/gen_current_adc.py` `draw_mos` draws every MOSFET with a 1.0 µm source
  and drain width, so the layout gives each switch 1.0 µm² of drain and of source
  diffusion with 4.0 µm of perimeter. That is what `klt extract` writes
  (`AS = AD = 1P`, `PS = PD = 4U`).

LVS compares a MOSFET's `L` and `W` and lists `AS`, `AD`, `PS`, `PD` as secondary,
so nothing failed. The effect was measured at one corner by the issue #70 record
(`sim/pex/comparison.json`, `floor` and `switch_junction_probe`, typical, 125 °C,
3.3 V, R1, clocks stopped):

| Netlist | Floor | Extracted over it |
|---|---|---|
| Schematic as declared (0.75 µm², 3.5 µm) | 0.37977 pA | 1.232 |
| Extracted netlist with only the twelve switch junction tokens set to the declared values | 0.37964 pA | 1.233 |
| Extracted netlist as drawn | 0.46799 pA | 1 |

The difference between the two sides, 88 fA, is 19 times the 4.65 fA solver band,
and resetting the twelve tokens removes it. So the junction declarations were the
whole of it, and every schematic-level floor record read low at 125 °C by an
amount known at this one corner only.

## 1. Decision

1. **The declarations change; the layout does not.** For each of the three
   switches `design/current_adc_macro.spice` declares `ad = as = 1p` and
   `pd = ps = 4u`, the junctions the layout draws, and `layout/build/
   current_adc_macro.spice` is regenerated from it.
2. **Why that side.** The layout is the artifact that is DRC-clean, LVS-matched
   and extracted, and the GDS, the DRC record, the LVS match, the extracted
   netlist and the issue #70 extracted-side reports all stand on it. The declared
   figure was never a requirement: no spec row, bound or record asks for 0.75 µm²,
   and nothing in the design needs a smaller junction. Redrawing the three
   switches would supersede every layout-side record to lower a floor that is
   already 21 times under Row 6's `≤ 10 pA` gate at the measured corner.
3. **A check holds the two together.** `layout/pex/check_pex.py` now compares the
   declared `ad`, `as`, `pd`, `ps` of each switch with the extracted `AD`, `AS`,
   `PD`, `PS` and exits 1 when they differ or either is missing;
   `layout/pex/test_check_pex.py` shows it refuses the 0.75 p / 3.5 u
   declaration, a changed extracted token and a dropped one, and CI runs it. The
   result is in `layout/pex/check.json` (`switch_junctions`).
4. **No spec row or bound changes.** Row 5 and Row 6 keep their candidates and
   stay DRAFT. What changes under them is which junctions the design has, and the
   evidence text that quoted the old ones (§3).

## 2. What was run

The schematic as corrected, on the committed bench deck `sim/pex/
floor-schematic.spice` (the macro include and nothing else changed), at the
corner the #70 record measured, locally, one unit per `klt sim`
(`sim/pex/run_schematic_dr0007.py`; reports `sim/pex/local/schematic-dr0007.
{0,1}.report.json`, reduced beside the earlier ones in `comparison.json`,
`floor_after_dr0007`):

| Typical, 125 °C, 3.3 V, R1 | Clocks stopped | Clocks running |
|---|---|---|
| Schematic before this record | 0.37977 pA | 0.37977 pA |
| Extracted netlist | 0.46799 pA | 0.46801 pA |
| **Schematic after this record** | **0.46813 pA** | **0.46813 pA** |
| Extracted over schematic, after | 0.9997 | 0.9997 |
| Difference, after | 0.14 fA | 0.12 fA |

The two readings after the change differ by 0.03 of the 4.65 fA solver band: the
schematic and the extracted netlist read the same floor at this corner, where
before they differed by 19 bands. All four readings are at least 80 times the
band and far above the 8 fA bench resolution, so each is a number.

**Not run, and so not claimed:**

- The other 88 floor units and every other corner. How the 1.23 ratio of §Context
  runs across process, supply and temperature is not known, and neither is
  whether the corrected schematic tracks the extracted netlist anywhere else.
- The tolerance-halving check on the corrected schematic. Its two readings are
  marked resolved by the band of the floor tolerances, not shown converged.
- A single-device measurement of the junctions as drawn (1.0 µm², 4.0 µm). The
  device-model record measured 0.75 µm² / 3.5 µm and 3 µm² / 7 µm, not this set.
- Every other schematic bench on the corrected netlist: transfer, comparator,
  input node, amplifier open loop (§4).

## 3. Effect on DR-0002 and on Rows 5 and 6

[DR-0002](DR-0002-range-and-floor.md) is left as written; a ratified record is not
edited after the fact. This section is the later record that says what no longer
describes the design.

| Figure | Where | What it is now |
|---|---|---|
| 0.190 pA per switch at 125 °C for 0.75 µm² and 3.5 µm ("this record's own share of the input node") | DR-0002 §2.3 | A measurement of a set the design does not have. It stands as device data for set A |
| Three NMOS off switches at 0.19 pA each; **0.39 pA** on the R1/R2 core alone (1.07 pA at the larger set) | DR-0002 §2.5, §1 item 2 | The lower bound of a range. The switches as drawn lie between the two measured sets, and no per-device figure is measured for them. At the one measured corner the whole R1 core reads 0.468 pA extracted with the drawn junctions, against 0.380 pA with set A's |
| Predicted 125 °C floor 2.5 pA to 32 pA (3.5 pA to 33 pA at the larger NMOS areas) | DR-0002 §1 item 2, §2.5 | The design's prediction lies between the two pairs. Neither is restated: the depletion-generation term that spans them is unmodelled, and it has not changed |
| `<1 fA` with areas at 27 °C | Row 5 evidence | Unchanged in substance. The two measured sets read under 3 aA at 27 °C and the drawn set lies between them; it is not measured either |

What is measured for the design as drawn is the block, at one corner: an
extracted floor of 0.468 pA at 125 °C, typical, 3.3 V, clocks stopped and
running, and the same from the corrected schematic. Row 6's gate (`≤ 10 pA`,
extracted, clocks and strobe running) is not decided here and stays
`incomplete` on the #70 record; its one extracted reading does not move.

`spec/target-spec.md` Row 6's evidence text gains a clause saying the switches as
drawn are between the two measured sets. Row 5's text is not edited.

## 4. What is regenerated and what is superseded

Regenerated, because the edited side is their input:

| Artifact | Change |
|---|---|
| `layout/build/current_adc_macro.spice` | Re-rendered by the generator; `fdc9559f…` to `2954ee70…`. The GDS and every other view are byte-identical (`c7b5199b…`) |
| `layout/pex/check.json` | Re-derived against the new reference, with `switch_junctions`. The extracted netlists are unchanged |
| `signoff/evidence/item4-analog.lvs.dr0007.json` | A new LVS comparison on the new reference: `match`, 0 errors, 80/80 devices, 34/34 nets, 9/9 pins, the same six warnings. It differs from the earlier one by `environment.reference_sha256` alone |
| `signoff/evidence/item1-analog.json`, `block-manifest.json`, `tier-report.json` | Minted. The analog item-1 set digest moves `caa7f4bd…` to `52a1f4d8…`; `4.analog` cites the new comparison. Items 2 and digital 1 re-attest byte-identical |
| `sim/pex/comparison.json` | Re-reduced. No earlier figure moves; it gains `floor_after_dr0007`, `kickback_after_dr0007`, `macro_sha256` and `earlier_netlists` |

Superseded, left in place as recorded, and run on the macro as it was
(`97a3fe38…`; the amplifier bench ran two versions earlier): `sim/floor/report.json`
and `control.report.json`; `sim/transfer/`, `sim/comparator/` and `sim/input-node/`
reports; `sim/amp-open-loop/report.json`; and in `sim/pex/` the `floor-schematic.*`
and `floor-check-schematic.*` reports and the schematic side of the transfer
comparison. `sim/reports/analog_verification.json` records no netlist hash and
rests on those benches, so it is from before this record too. None of them was
re-run. `sim/pex/summarize_pex.py` reduces the #70 reports as what they are: its
refusal
of a report that is not on the file in the tree stands, with one recorded
exception, the one earlier version of the macro (`SUPERSEDED`), and
`comparison.json` names `earlier_netlists` beside the figures. A report on any
other version of any file is refused as before. Each bench README gains a
Supersession section saying its readings are from before this record. The two SPICE hashes
[DR-0006](DR-0006-recorded-evidence-and-status.md) §8 lists are those earlier versions; its
comparison between the two files still holds (`signoff/check_analog_freshness.py`).

The `switch-junction` probe is unchanged. It is the record of why the earlier
schematic read low; its netlist no longer matches anything the schematic
declares.

## 5. Not decided here

- The comparator's 27 MOSFETs declare their junctions as expressions of `W`
  and `nf` (a 0.18 µm source and drain width) and the layout draws them at 1.0 µm;
  the macro's other 28 MOSFETs, the inverter, bias and amplifier devices, declare
  none. None of them is on the input node, and
  none of them is checked by `check_pex.py`. They are the same class of
  disagreement and need their own record, against a pinned sibling design.
- Whether the junction set as drawn should be measured on the device bench, and
  whether DR-0002's floor figures should be restated for it across the grid.

## Reviews

This record changes the evidence text of a spec row (Row 6, DRAFT) and no bound,
so it needs an EE review and a market review before it is ratified, by reviewers
who did not author it.

## Spec lines affected

- `spec/target-spec.md` Row 6: evidence text only. The candidate `≤ 50 pA` and
  the `≤ 10 pA` extracted-simulation gate are unchanged; the row stays DRAFT.
- Row 5: no text change.
