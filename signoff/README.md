# signoff — T1 baseline for the current-input ADC

The first reproducible, hash-bound signoff evidence for this block: a `klt signoff` block
manifest of `kind: mixed-signal`, graded by the repository-pinned klt. It cites one T1 item 1
(Design sources) attestation per partition and, for the analog partition only, the curated-deck
DRC report as item 3 (DRC clean), with the deck coverage that report states declared on the
citation, and the analog LVS report as item 4 (LVS clean). Item 1 attests presence and freshness
of the design inputs. Analog item 3 credits one deck's clean run on one GDS, and
[the section below](#what-analog-item-3-credits) lists what that run did not look at. Analog
item 4 credits a structural comparison, with the limits under
[What analog item 4 verifies](#what-analog-item-4-verifies). The gate also checks the LVS report
against the committed GDS and SPICE reference. No tier is awarded, no spec row is graded, and
nothing under `spec/`, `layout/` or any existing check changes.

Verdict of record ([`tier-report.json`](tier-report.json), rendered from
[`block-manifest.json`](block-manifest.json)): **`tier: none`, `T1: 4/22 items met`**, 18 items
`unmet` / `no_evidence`, T2–T4 `tier_not_supported`.

## Files

| File | Role |
|---|---|
| `block-manifest.json` | `klt signoff --manifest` input: `kind: mixed-signal`, the `partition_boundary`, `require_coverage_disclosure: true`, and `evidence` for `1.analog`, `1.digital`, `3.analog` and `4.analog` only |
| `item1-analog.inventory.json` | T1 item 1 attestation inventory, analog partition |
| `item1-digital.inventory.json` | T1 item 1 attestation inventory, digital partition (sources, synthesis request, synthesis record) |
| `evidence/item1-analog.json`, `evidence/item1-digital.json` | `klt signoff --attest 1` envelopes, written by the pinned klt on a passing attestation |
| `../layout/reports/current_adc_macro.drc.json` | the `klt drc` report `3.analog` cites; written by `layout/verify_current_adc.py`, unchanged here |
| `evidence/item4-analog.lvs.json` | Analog LVS comparison against the item 1 SPICE view, cited as `4.analog` |
| `tier-report.json` | the machine-readable `klt signoff --manifest` result (`-o`, exit `3` is the below-T1 verdict of record) |
| `check_analog_freshness.py` | the analog inventory's freshness check: regenerate the macro views and byte-compare the SPICE view |
| `check_synth_record.py` | the digital inventory's freshness check: the synthesis record's input hash is the committed RTL's SHA-256 |
| `run_signoff.sh` | the reproducer and drift gate, through the pinned klt |
| `test_signoff_gate.py` | detection test: a removed source, an altered derived artifact, a coverage declaration that differs from the cited DRC report, or a changed GDS must fail the gate |

## Verdict

| T1 item | Analog partition | Digital partition | Evidence and gaps |
|---|---|---|---|
| 1 Design sources | **met** | **met** | cited: the two item-1 attestations |
| 2 Layout | unmet `no_evidence` | unmet `no_evidence` | analog: `layout/build/current_adc_macro.gds`, deterministically generated. Digital: no routed GDS is committed (`flow/build/` is scratch) |
| 3 DRC clean | **met**, inside the declared coverage | unmet `no_evidence` | analog, cited: `layout/reports/current_adc_macro.drc.json` (curated deck; coverage and limits below). Analog, uncited: the native foundry record `.foundry_drc.json`, identified separately below. Digital: none on a routed controller |
| 4 LVS clean | **met** | unmet `no_evidence` | Analog comparison and limits below. Digital has no routed-controller LVS comparison. |
| 5 Full corner verification vs a ratified spec | unmet `no_evidence` | unmet `no_evidence` | analog: the `sim/` bench records. Digital: `tb/` cocotb record; no gate-level STA (`sta` is null in `flow/reports/synth.json`) |
| 6 Statistical claims carry Monte Carlo evidence | unmet `no_evidence` | unmet `no_evidence` | none: no record runs Monte Carlo (DR-0006 §5) |
| 7 Post-layout verification | unmet `no_evidence` | unmet `no_evidence` | none: no extraction, nothing re-simulated on an extracted netlist (DR-0006 §4) |
| 8 Characterization report | unmet `no_evidence` | unmet `no_evidence` | none |
| 9 Testbenches shipped | unmet `no_evidence` | unmet `no_evidence` | `sim/` and `tb/` benches exist; no item 9 inventory or attestation |
| 10 Repo hygiene | unmet `no_evidence` | unmet `no_evidence` | none: no item 10 inventory, and the repository has no CI workflow to run one |
| 11 Power delivery (structural) | unmet `no_evidence` | unmet `no_evidence` | digital: gate 1 of `flow/README.md` (`power.pdn: true` in `flow/reports/par.json`); gates 2 and 3 not run. Analog: no `klt erc` read |
| T2, T3, T4 | unmet `tier_not_supported` | unmet `tier_not_supported` | outside what this toolkit can check |

`klt signoff` exits `3` on this report: a faithful record of a block that is not at T1.

## What item 1 attests

Each partition has its own inventory, its own envelope and its own `content_hash` pin in the
manifest, so the two are tracked separately: a change on one side leaves the other partition's
row `met` (`test_signoff_gate.py` asserts this for every mutation). Every member below is
re-hashed at grading (`input_verified: true`); a member that moved turns that partition's row
`unmet` / `stale_evidence`, and a member that vanished turns it `unmet` /
`unverifiable_provenance`.

**Analog partition** (`current_adc_macro`): 5 checks, set digest
`sha256:baae078066a77408c9e8c5bebc94c88500fe0657076297ce95c98685a7df2b33`.

| Member | Role | SHA-256 |
|---|---|---|
| `design/current_adc_macro.spice` | source | `97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69` |
| `design/vendor/comparator.spice` | source | `0df618e73b1f0736aac33c786eac58e5a7381f55b3a4e41dc4eb56d9a8ad0d8a` |
| `layout/gen_current_adc.py` | source (the generator) | `9925494eeb0b70fdc7dc7b831eae26e340e9cc562c09d316c1b4f89833058c7f` |
| `layout/build/current_adc_macro.spice` | derived | `fdc9559f45ad50e85e7e65faf22b0f951aa355a96e37a0e6df988623c22a9867` |
| `signoff/item1-analog.inventory.json` | the inventory | `a4b653a1d15e042a0f30980d775ff214acf92468efc0eeffd5c71c39d1cb7cab` |

Freshness: `check_analog_freshness.py` regenerates the macro views from the committed sources
with `layout/gen_current_adc.py` and byte-compares the SPICE view with the committed one. The
generator is deterministic, so a source edit without regeneration, or an edit to the committed
view, fails the attestation. It is declared `local_only`: it ran at mint (exit 0) and is carried,
not re-run, under `--attest --check` on a runner without `uv` and the `klayout` package, where
the gate lists it as a skipped check; every hash is still re-verified there.

**Digital partition** (`current_adc_ctrl`): 4 checks, set digest
`sha256:b40d2772fa2ede9de3dec3b180ba4350febe18fd9f70133221b771e8cff7b731`.

| Member | Role | SHA-256 |
|---|---|---|
| `rtl/current_adc_ctrl.sv` | source | `9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7` |
| `flow/request-synth.json` | source (the synthesis derivation) | `535d0b3959a344832b513153007fc5d1e6195ef92add244c74b92bf7bc57f41e` |
| `flow/reports/synth.json` | derived (the `klt synthesize` record) | `a2602a4f90bfb7f0442f3106aa48dc08cae0d25e952c47d98dfa6afcdba00296` |
| `signoff/item1-digital.inventory.json` | the inventory | `38052cf21a55de5cfd87c3c143695e6c1daa86d9e8d7d87202a42fe2bce45d2a` |

Freshness: `check_synth_record.py` requires the record to pass on the terms `klt signoff`
grades a `synthesize` citation (`status: ok`; no unexpected latch, combinational loop or
multi-driven net), its `provenance.input.content_hash` to be the SHA-256 of the one RTL file the
request names, and the request's source and output directory to agree with the record's
`netlist_path`. It runs with the standard library only.

What item 1 does **not** attest, per partition:

- **Analog.** Only the SPICE view is bound. The GDS, LEF, Liberty, Verilog and socket views the
  same generator produces are not bound here (items 2 and 11).
- **Digital.** The gate-level netlist is not committed. It is bound only through the record's
  `netlist_sha256` (`9ebf8e4ec550a8cb0701c42f2dd74a3b9b1ba2bfba40be1eacee48266aa7f92a`) and
  `netlist_path`. `klt synthesize --check` (re-synthesis) was not run: it needs the PDK and
  Yosys, and the record was produced under `klayout-tools==0.10.0` while the repository pin is
  `0.9.3.dev6665+g7ccd86879437`, across which re-synthesis is not byte-stable. Freshness is the
  record's own input hash against the committed RTL, not a re-derivation. An edit to the
  record that keeps that linkage (a changed cell count, say) is caught by the committed hash pin,
  not by the freshness check; the test records that boundary.
- **Both.** No `provenance.regeneration` claim is made (`regeneration: not claimed`), so
  `klt signoff` compares no regenerated hash of its own.

## What analog item 3 credits

`3.analog` cites [`layout/reports/current_adc_macro.drc.json`](../layout/reports/current_adc_macro.drc.json),
the `klt drc --deck gf180mcu --top current_adc_macro` report that `layout/verify_current_adc.py`
writes. The credit is this and no more: klt's curated `gf180mcu` deck evaluated 80 rules on
`layout/build/current_adc_macro.gds` and found no violation (`status: clean`,
`violation_count: 0`). It is not a statement that the macro is clean against the foundry
design-rule manual. The rest of this section is what the run did not look at.

| Bound to | Value | Re-checked by |
|---|---|---|
| the GDS | `sha256:c7b5199bd94098502a81e1a6684e611d9450be94d4396c53261d3cafd529b38a` | the manifest's `content_hash` pin against the report's own input hash; `klt signoff`'s re-hash of the stream (`input_verified: true`); `klt drc --check` |
| the deck | `gf180mcu`, `sha256:13628653b42748402964e8139c25b46ffb576da5a8b3d81ecd02d475331fc2c5` | `klt drc --check` only: the grader does not re-read the deck |

### Coverage declared on the citation

The manifest sets `require_coverage_disclosure: true`. With it, the pinned grader compares the
citation's `coverage_disclosed` declaration with the report's own `coverage` block, field by
field and as sets, and grades `unmet` / `coverage_undisclosed` when they differ in either
direction. The declaration is the three fields below, quoted from the report. The arrays in
[`block-manifest.json`](block-manifest.json) are what the grader compares; the lists here repeat
them.

**`layers_in_stream_without_rules`, 10 layers.** Layers this GDS draws that no rule in the deck
reads. The deck's rules read the other 21 of the stream's 31 layers.

| Layer | What `layout/gen_current_adc.py` draws on it | Shapes |
|---|---|---|
| `22/4` | COMP dummy fill | 600 |
| `30/4` | Poly2 dummy fill | 501 |
| `34/4` | Metal1 dummy fill | 1,353 |
| `36/4` | Metal2 dummy fill | 1,129 |
| `36/10` | Metal2 pin labels | 7 |
| `42/4` | Metal3 dummy fill | 1,620 |
| `46/4` | Metal4 dummy fill | 2,002 |
| `46/10` | Metal4 pin labels | 2 |
| `63/0` | the macro border | 1 |
| `81/4` | Metal5 dummy fill | 2,010 |

Shape counts are `klt layers layout/build/current_adc_macro.gds`. These layers hold 9,225 of the
stream's 20,653 shapes, including all 9,215 dummy-fill shapes, which the generator's density
figures count. The generator builds the fill to the foundry's `DCF.*`, `DPF.*` and `DM*` dummy
rules. This deck has no dummy-fill section in its scope and does not list those families as
unmodelled either, so the report makes no statement about the fill.

**`rules_skipped`, 47 rules.** Rules the deck carries that this run did not evaluate. The report
classes all 47 as `inapplicable`, none as a skip that could hide a finding.

- 45 as `no_applicable_geometry`, because a layer the rule reads is absent from the stream:
  `bjt.separation.comp.1`, `comp.separation.guard_ring_mk.1`, `comp.space.mv.1`,
  `comp.width.moscap.1`, `comp.width.mv.1`, `diode_mk.ongrid.1`, `dnwell.ongrid.1`,
  `drc_bjt.ongrid.1`, `dualgate.ongrid.1`, `dualgate.space.1`, `dualgate.width.1`,
  `efuse_mk.enclosing.lvs_source.1`, `efuse_mk.ongrid.1`, `efuse_mk.space.1`, `esd.area.1`,
  `esd.holes_area.1`, `esd.overlap.comp.1`, `esd.separation.nplus.1`, `esd.separation.pplus.1`,
  `esd.space.1`, `esd.width.1`, `ldmos_xtor.enclosing.mvpsd.1`, `metal1.separation.guard_ring_mk.1`,
  `metal2.separation.guard_ring_mk.1`, `metal3.separation.guard_ring_mk.1`,
  `metal4.separation.guard_ring_mk.1`, `metal5.separation.guard_ring_mk.1`, `metaltop.ongrid.1`,
  `metaltop.separation.guard_ring_mk.1`, `metaltop.space.1`, `metaltop.width.1`, `mvpsd.ongrid.1`,
  `mvsd.ongrid.1`, `mvsd.separation.dnwell.1`, `mvsd.width.1`, `nwell.separation.guard_ring_mk.1`,
  `pad.enclosing.metal5.1`, `pad.ongrid.1`, `plfuse.ongrid.1`, `plfuse.separation.comp.1`,
  `plfuse.separation.esd.1`, `plfuse.separation.nplus.1`, `plfuse.separation.resistor.1`,
  `plfuse.separation.sab.1`, `poly2.separation.guard_ring_mk.1`.
- 2 as `inapplicable_empty_checked_region`: `comp.tap_distance.nwell.mv.1` and
  `comp.tap_distance.psub.mv.1`. `Comp` is drawn, but the stream has no `Dualgate` marker, so
  the medium-voltage selection these two rules check is empty.

**`deck_scope`, 19 entries.** The design-rule-manual sections and rule families the deck's rules
claim to implement:
`10.4.2 MIM Option B`, `10.7 DRC_BJT Mark Layer`, `7.12 Contact`, `7.13 Metaln`, `7.14 Vian`,
`7.15 MetalTop`, `7.4 Nwell`, `7.5 Comp`, `7.7 Poly2`, `7.8 Nplus`, `7.9 Pplus`, `9.1 Bond Pad`,
`EF`, `ESD`, `GR`, `MDN`, `MDP`, `OFFGRID`, `SB`.
The list has no dummy-fill, density or antenna entry. A section that is listed is not thereby
fully transcribed, which is what the next field says.

### Stated by the report, outside the three graded fields

The grader compares only the three fields above. The report states two more limits, and the
grader has no field to declare them in
([klayout-tools#10182](https://github.com/2AMLogic/klayout-tools/issues/10182)), so nothing
checks the two paragraphs below against the report.

**`unmodeled_rules`, 210 rule ids.** Foundry-runset rules the deck knowingly does not transcribe.
The list belongs to the deck, not to this GDS. By family: `CO.6a` and `CO.6b`; 17 `DF.*_MV`;
6 `DV.*`; 24 `EF.*`; 8 `ESD.*`; 5 `GR.*`; 3 `LPW.*_MV`; `M1.2b` to `M5.2b`; 33 `MDN.*`; 37 `MDP.*`;
`MSLOT.1` to `MSLOT.8`; `MT.2b`, `MT.3`, `MT.4` and 9 `MT30.*`; 7 `NW.*_MV`; 19 `PAD.*`;
8 `PL.*_MV`; and the 16 `V1`–`V4` `.3c`, `.3d`, `.4b` and `.4c` ids. Some of these read layers
this macro draws: the wide-metal spacing rules `M1.2b` to `M5.2b` and the contact and via
end-of-line rules `CO.6a`, `CO.6b` and `V1`–`V4`. A count of 0 says nothing about them. Which of
the 210 this geometry would exercise is not established here.

**`approximated_rules`, both tap-distance rules that ran.** `comp.tap_distance.nwell.lv.1`
(DRM `DF.13_LV`) and `comp.tap_distance.psub.lv.1` (DRM `DF.14_LV`), each with a 20 µm limit, are
in the 80 checked rules and each carries two approximations.

- Whole-polygon selection. The report says the check "under-reports monotonically and a
  violation count of 0 does not establish the DRM DF.13/DF.14 every-point-within-distance form".
  So the 0 on these two rules is not evidence that every point of active is within 20 µm of a
  tap.
- Non-complement voltage selection. Active touching the `v5_xtor` marker without `Dualgate` is
  evaluated by neither voltage column. This stream draws neither marker (`55/0` and `112/1` are
  among the 19 deck layers absent from it), so that gap removes no active here. The first
  approximation still applies.

### Provenance limits

- `provenance.pdk` is `null`. The deck is klt's own curated transcription, shipped inside the
  pinned build; the run is not tied to a PDK install or release.
- `provenance.deck.released` is `false`, and the pinned klt is a development build
  (`is_release: false`).
- `provenance.klayout_version_mismatch` is `true`: the report was produced under KLayout 0.30.14,
  and the pinned build was tested against 0.30.13. klt warns that report content can differ
  between the two while the verdict does not.
- The gate re-hashes the stream and the deck (`klt drc --check`); it does not re-run the deck.
  See [Reproduce](#reproduce) for the re-run.
- A changed GDS does not turn `3.analog` `unmet` in the grader at this pin. The grader reports
  `input_verified: false` on the citation and keeps the row `met`
  ([klayout-tools#10181](https://github.com/2AMLogic/klayout-tools/issues/10181)). What fails is
  the gate: `klt drc --check` exits 3, and the committed tier report no longer reproduces.

### The native foundry run, identified separately

[`layout/reports/current_adc_macro.foundry_drc.json`](../layout/reports/current_adc_macro.foundry_drc.json)
records a run of the foundry's own runset on the same GDS. It is not a `klt` report, so the
pinned grader cannot grade it. It is not cited in the manifest and takes no part in the
`3.analog` grade.

| Field of the record | Value |
|---|---|
| Tool | `klayout -b -r <PDK_ROOT>/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc`, standalone KLayout 0.30.12 |
| PDK | `gf180mcuD`, ciel `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` |
| Deck | `sha256:e7c7d2597890cfcb4cf0e5312f5652051a119fb3e1cc1772a6e5c04594bc65d8` |
| GDS | `sha256:c7b5199bd94098502a81e1a6684e611d9450be94d4396c53261d3cafd529b38a`, top `current_adc_macro` |
| Arguments | `variant=gf180mcuD`, `decks=all,-cup`, `run_mode=deep`, 2 workers |
| Result | `drc_result: SUCCESS`, 0 violation items, 176 decks completed, 766 rule executions logged |

Its scope and limits, as the record and DR-0006 §5 state them:

- `decks=all,-cup` excludes the `cup` (pad and bump) deck.
- The passivation `(37, 0)` shape count is asserted by `layout/verify_current_adc.py` and is not
  recorded in the file.
- The report database is not committed and its hash is not byte-reproducible, so the record holds
  a violation count and no per-rule results. It is not cited here as covering any particular rule
  the curated deck leaves out or approximates.
- It was produced by running the verifier's foundry-deck command directly, with 2 workers, under
  the host's KLayout 0.30.12, not the 0.30.14 of the `klt` report.
- Nothing under `signoff/` reads it. Its GDS hash equals the cited report's on this record; a
  later GDS change would leave it stale without any check here failing.

## What analog item 4 verifies

The new [analog LVS report](evidence/item4-analog.lvs.json) supersedes the
[original comparison](../layout/reports/current_adc_macro.lvs.json) for signoff. The original
bound SPICE hash `994b841c…`. A comment-header edit changed that hash to `fdc9559f…`,
the derived view attested by item 1. The new run used that view and the same GDS
(`c7b5199b…`). KLayout matched 80/80 devices, 34/34 nets and 9/9 pins with zero errors.

The report's six warning-level findings qualify the match.

| Finding | Scope of the comparison |
|---|---|
| `device.geometry_not_compared` | All nine polysilicon resistors were compared on R, L and W. Area and perimeter were excluded. |
| `device.parameter_excluded` | The MIM comparison selected plate area and perimeter and excluded capacitance C. |
| `device.placeholder_value` | All 13 reference capacitors have placeholder C = 0 after subcircuit-call conversion. Pairing used topology. The extracted 770.6 fF per device was never checked against schematic capacitance. |
| `topology` | The deck declares a BJT class without a reference counterpart. The layout contained zero devices of this class. |
| `topology.flattened` | Flattening six reference circuits into one removed hierarchy boundaries before comparison. |
| `topology.top_level_pins_anchored` | All nine top-level pin names anchored the corresponding nets on both sides. |

MOS comparison covered L and W and excluded diffusion geometry (AS, AD, PS, PD).
The `subckt-call` reference includes VDD and VSS in the ordinary comparison. The
separate power-connectivity check reports `unchecked` for this reference form.
The deck is klt's `gf180mcu` (`released: false`, `pdk: null`). The report flags
KLayout 0.30.14 as differing from the build's tested 0.30.13. There is no
foundry-runset LVS comparison.

## Detection test

`python3 signoff/test_signoff_gate.py` clones the committed `HEAD` into a scratch directory,
confirms the gate passes there, then applies nine mutations, one at a time, and requires each
to be detected. Result on this record: `9/9 mutations detected`. Six are on the item 1 inputs:

| Mutation | `--attest --check` | `--manifest --check` (item 1 of that partition) | other partition | fresh `--attest 1` |
|---|---|---|---|---|
| remove `design/vendor/comparator.spice` | exit 3, `drifted`, `fresh_status: fail` | `unmet` / `unverifiable_provenance` | `met` | exit 3 |
| remove `rtl/current_adc_ctrl.sv` | exit 3, `drifted`, `fresh_status: fail` | `unmet` / `unverifiable_provenance` | `met` | exit 3 |
| alter `design/current_adc_macro.spice` | exit 3, `drifted` | `unmet` / `stale_evidence` | `met` | exit 3 (regeneration mismatch) |
| alter `rtl/current_adc_ctrl.sv` | exit 3, `drifted`, `fresh_status: fail` | `unmet` / `stale_evidence` | `met` | exit 3 (input hash mismatch) |
| prepend a comment to `layout/build/current_adc_macro.spice` | exit 3, `drifted` | `unmet` / `stale_evidence` | `met` | exit 3 (regeneration mismatch) |
| alter `flow/reports/synth.json` | exit 3, `drifted` | `unmet` / `stale_evidence` | `met` | exit 0 (hash pin is the detector) |

A content-only edit reports `fresh_status: pass` under `--attest --check` when the re-attested
checks themselves still pass; the status is still `drifted`, exit `3`, because a member's
recorded hash moved. The test also checks that no run rewrote a committed record.

Three are on the analog item 3 citation. Before applying them the test requires a fresh grade of
the clean checkout to read item 3 `met` on the analog partition and `unmet` / `no_evidence` on
the digital one.

| Mutation | `klt drc --check` | `--manifest --check` (analog item 3) | Other rows | Gate |
|---|---|---|---|---|
| drop `22/4` from `coverage_disclosed.layers_in_stream_without_rules` | not involved: report and GDS unchanged | exit 3, `drifted`, `unmet` / `coverage_undisclosed`, `missing: ["22/4"]` and nothing else | item 1 `met` on both partitions, digital item 3 `unmet` / `no_evidence` | fails at `tier-report` |
| add `not.reported.1` to `coverage_disclosed.rules_skipped` | not involved | exit 3, `drifted`, `unmet` / `coverage_undisclosed`, `extra: ["not.reported.1"]` and nothing else | the same | fails at `tier-report` |
| append one byte to `layout/build/current_adc_macro.gds` | exit 3, `drifted` on `provenance.input.content_hash` alone | exit 3, `drifted`; the row stays `met` with `input_verified: false` | not asserted | fails at `drc-report` |

The last row records a limit of the grader at this pin, not a verdict it gives: a changed GDS
moves `input_verified` and leaves `3.analog` `met`. The gate fails there because it runs
`klt drc --check` first.

On the SPICE header edit, the grader still credits `4.analog`. The ordinary gate
exits 3 at `klt lvs --check` and identifies `environment.reference_sha256` as drifted.

## Reproduce

From a clean checkout, with `uv` on `PATH` (the pinned klt is fetched into `uv`'s cache; the
first run builds it):

```bash
signoff/run_signoff.sh            # verify: re-hash the cited DRC report's GDS and deck, check LVS freshness, re-attest both inventories and re-grade the manifest (exit 0 = no drift)
python3 signoff/test_signoff_gate.py   # the detection test above
signoff/run_signoff.sh --mint     # regenerate the records after a design-input change
```

`run_signoff.sh` reads `klt_install` from `layout/toolchain.json`, puts that build on `PATH`
for its own run, and refuses to continue unless `layout/toolchain_pin.py`'s capability check
passes, `signoff` is among the build's commands, and its `git_commit` is the pinned
`klt_last_verified_commit`. Every command below is that build:

```bash
klt drc --check layout/reports/current_adc_macro.drc.json
klt lvs --check "$(jq -r '.evidence["4.analog"].file' signoff/block-manifest.json)"
klt signoff --attest 1 --inventory signoff/item1-analog.inventory.json  --check signoff/evidence/item1-analog.json
klt signoff --attest 1 --inventory signoff/item1-digital.inventory.json --check signoff/evidence/item1-digital.json
klt signoff --manifest signoff/block-manifest.json --check signoff/tier-report.json
```

`klt drc --check` re-hashes the GDS and the deck the report names and compares them with the
hashes the report recorded. It does not run the deck. The full mode does:

```bash
klt drc --check layout/reports/current_adc_macro.drc.json --rerun
```

It re-runs the deck on the GDS and compares the fresh report with the committed one field by
field. On this record it returned `status: match` with no drift: the fresh run is `clean`, 0
violations, 80 rules checked, under KLayout 0.30.14. It is not in the gate, because
`layout/toolchain.json` sets only a floor for the `klayout` package: a later run can resolve a
newer engine, and klt warns that report content can then differ with nothing in this repository
changed.

To reproduce the LVS comparison itself from the repository root, pass the layout verifier's
request to the pinned build with the recorded KLayout version and compare the resulting bytes.

```bash
set -o pipefail
klt_install=$(jq -r .klt_install layout/toolchain.json)
PYTHONPATH=layout uv run --no-project --with klayout==0.30.14 python -c '
import json
from verify_current_adc import make_lvs_request
print(json.dumps(make_lvs_request("layout/build/current_adc_macro.gds", "layout/build/current_adc_macro.spice")))
' | uvx --from "$klt_install" --with klayout==0.30.14 klt lvs - --format json \
  | cmp - signoff/evidence/item4-analog.lvs.json
```

After an LVS input changes, append a new comparison and update the manifest citation.
`--mint` runs the same `klt drc --check` first and stops if the GDS or the deck moved, and checks
the LVS citation's freshness. It then runs the two attestations with `-o`, then
`--manifest ... --repin`, then `--manifest ... -o signoff/tier-report.json`. It is the repository owner's action after a
design-input change; the commit that carries it states the old and new `content_hash` pins.
Re-minting an unchanged tree rewrites nothing. After a GDS change, `layout/verify_current_adc.py`
has to rewrite the DRC report before `--mint` will run, and the `coverage_disclosed` declaration
has to be brought back in line with the new report by hand: `--repin` moves the `content_hash`
pin and nothing else.

The records were minted by klt `0.9.3.dev6665+g7ccd86879437`
(`git_commit 7ccd868794371c038f08a74a40a7c06de809e774`, `grading_ruleset_id
sha256:ec02bb4f3140a365876cfa9fe15dd2728d2bd53b9fadaab7fc942a996b24ed3f`), grading the checklist
`docs/design-evidence-tiers.md` at `sha256:6df22f04827861ce3f33e4a8753e1bcee7c78c79fdd806e2d04802efab2f05ca`.
`--check` excludes the build block, so another install of the same commit verifies these records;
a different grading ruleset is a different yardstick, and `--require-grading-ruleset` pins it.

## Unresolved checks

Each is a gap in this baseline, named with what would close it. None is a failure of a check
that ran; no check that ran failed.

1. **Items 2, 5–11 and digital items 3 and 4 are uncited.** The analog bench records and the
   digital cocotb record exist in the tree but are not cited, because each carries a limit that
   a citation would have to disclose rather than hide: benches on the
   schematic only, at nominal devices, with ngspice's default tolerances and no Monte Carlo
   (DR-0006 §2.1, §2.3, §5). Citing them is the next item to take up, one item per change, with the
   disclosure each needs. Digital items 3 and 4 have nothing to cite: no routed controller GDS is
   committed and no routed-controller LVS comparison exists.
2. **No `klt synthesize --check` on the digital record.** The committed synthesis record is bound
   by hash and by its input hash against the RTL, not re-derived. Closing this takes a re-run
   under the pinned klt with the PDK present, and a decision on which klt build the record is
   minted under.
3. **The analog regeneration check is `local_only`.** Under `--attest --check` it is carried from
   the committed envelope on a runner without `uv` and `klayout`; run a plain `--attest 1` on a
   host that has them to re-verify it, as `--mint` does.
4. **No CI runs the gate.** The repository has no workflow; `run_signoff.sh` and the test are run
   by hand. Item 10 (repo hygiene) has no inventory until there is a CI run to attest.
5. **Item 9 pins.** No testbench inventory exists. The analog benches' `klt sim --check` verdict
   is `indeterminate` because the PDK include is resolved on the executing host (DR-0006 §5);
   an item 9 attestation would carry that.
6. **Items 6, 7 and 8 have no artifact at all** (no Monte Carlo, no extraction, no
   characterization report), and **item 11** has one of the three reads `flow/README.md` gates a
   digital power claim on.
7. **Analog item 3 is a curated-deck credit, not a foundry-runset one.** 210 rule ids are
   unmodelled, both tap-distance rules that ran are approximated, the dummy fill, pin labels and
   border sit on layers the deck has no rule for, and the report is tied to no PDK release
   ([What analog item 3 credits](#what-analog-item-3-credits)). Closing it takes a foundry-runset
   run in a form the grader can read. The native record is not a `klt` report. The pinned
   `klt signoff` documents a `klt drc --engine both` report as citable; none has been produced
   for this block.
8. **The grader does not fail `3.analog` on a changed GDS, and does not compare two of the
   report's limits.** Both are gaps in the pinned tool, reported as
   [klayout-tools#10181](https://github.com/2AMLogic/klayout-tools/issues/10181) and
   [klayout-tools#10182](https://github.com/2AMLogic/klayout-tools/issues/10182). The gate covers
   the first with `klt drc --check`. Nothing covers the second: the `unmodeled_rules` and
   `approximated_rules` paragraphs above are written from the report and not checked against it.
9. **The DRC deck is re-hashed by the gate, not re-run, and the foundry record is outside the
   gate.** `klt drc --check --rerun` reproduced the cited report once, by hand
   ([Reproduce](#reproduce)). Nothing under `signoff/` reads
   `layout/reports/current_adc_macro.foundry_drc.json`.

## Draft-spec measurements and validated claims

**Validated by this baseline:** nothing about the block's behaviour. Item 1 attests that the
design inputs of each partition are committed and consistent with their derived artifacts at
the hashes above. Analog item 3 attests that one curated deck found no violation among the 80
rules it evaluated on the committed GDS, inside the coverage listed above. Analog item 4 attests
the structural comparison within the limits listed above. All are baselines for later evidence,
not measurements.


**Draft-spec measurements, not validated claims:** every simulated figure in the tree stays as
[`DR-0006`](../spec/decision-records/DR-0006-recorded-evidence-and-status.md) records it against
[`spec/target-spec.md`](../spec/target-spec.md). Rows 1 (R1, R2), 2 (R1, R2), 8, 9, 10, 11 and
12 are RATIFIED bounds with simulation records against them and no signoff credit; Rows 1 (R3),
2 (R3), 3, 4, 4a, 4b, 5, 6, 7 and 13 are DRAFT candidates whose recorded readings (floor,
comparator offset, input-node voltage, the one calibrated operating point, the placed areas) are
bench outputs under the limits DR-0006 §5 lists, several below the solver's own tolerance band.
Nothing here moves a row's status or reads a below-floor value as a number.

**Held decisions:** the open output-port row (#15, #20) is not a pass criterion of this baseline
and nothing under `signoff/` depends on its outcome.

**Tier:** `tier: none`. A T1 claim needs all 22 items `met`; 3 are. Tier awards are separate from
this record (`product/everyblock/grants.md`, per `docs/design-evidence-tiers.md`).
