# signoff — T1 baseline for the current-input ADC

The repository-pinned klt grades the mixed-signal manifest. Item 1 attests design sources for
both partitions. The analog macro also has a readable GDS reproduced at mint (item 2), a clean
run of the curated DRC deck within its declared coverage (item 3), and a structural LVS match
(item 4). The gate checks the stream and deck used for DRC and the inputs to the LVS comparison.
Both partitions also carry a repository-hygiene attestation (item 10).

Verdict of record ([`tier-report.json`](tier-report.json), rendered from
[`block-manifest.json`](block-manifest.json)): **`tier: none`, `T1: 7/22 items met`**, 15 items
`unmet` / `no_evidence`, T2–T4 `tier_not_supported`.

## Files

| File | Role |
|---|---|
| `block-manifest.json` | Mixed-signal partition boundaries, `require_coverage_disclosure: true`, and evidence pins for `1.analog`, `1.digital`, `2.analog`, `3.analog`, `4.analog`, `10.analog` and `10.digital` |
| `item1-analog.inventory.json` | T1 item 1 attestation inventory, analog partition |
| `item1-digital.inventory.json` | T1 item 1 attestation inventory, digital partition (sources, synthesis request, synthesis record) |
| `evidence/item1-analog.json`, `evidence/item1-digital.json` | `klt signoff --attest 1` envelopes, written by the pinned klt on a passing attestation |
| `item10-analog.inventory.json`, `item10-digital.inventory.json` | T1 item 10 (repo hygiene) attestation inventories |
| `evidence/item10-analog.json`, `evidence/item10-digital.json` | `klt signoff --attest 10` envelopes; re-attesting them is the repository owner's action |
| `check_readme.py` | item 10's check that the root README still links the spec table, the reproduction guide and the license |
| `check_ci_run.py` | item 10's check that the cited CI run on `main` succeeded; `local_only` |
| `evidence/item2-analog.json` | `klt signoff --attest 2` envelope for the analog GDS, written by the pinned klt on a passing attestation |
| `../layout/reports/current_adc_macro.drc.json` | the `klt drc` report `3.analog` cites; written by `layout/verify_current_adc.py`, unchanged here |
| `evidence/item4-analog.lvs.dr0007.json` | Analog LVS comparison against the item 1 SPICE view, cited by the manifest; it supersedes `evidence/item4-analog.lvs.json`, kept as recorded (DR-0007) |
| `tier-report.json` | the machine-readable `klt signoff --manifest` result (`-o`, exit `3` is the below-T1 verdict of record) |
| `check_analog_freshness.py` | the analog inventory's freshness check: render the SPICE view with the standard library and byte-compare it with the committed one |
| `check_synth_record.py` | the digital inventory's freshness check: the synthesis record's input hash is the committed RTL's SHA-256 |
| `run_signoff.sh` | the reproducer and drift gate, through the pinned klt; `--mint` also builds the stream in a scratch directory for item 2's regeneration hash |
| `test_signoff_gate.py` | Checks for drift in sources, derived artifacts, DRC inputs and coverage declarations. Checks that the standalone freshness script rejects a stale view, that a refused mint preserves the signoff files, and that a staged edit is installed by the mint. |
| `../.github/workflows/ci.yml` | the CI workflow: runs the gate, the detection test, the bench reducer's test and both cocotb requests on every pull request and push to `main` |
| `../ci/run_fv_request.sh` | runs one `klt functional-verification` request through the pinned klt, writes no record, and requires the status named: `pass`, or `fail` for the mixed check's control |

## Verdict

| T1 item | Analog partition | Digital partition | Evidence and gaps |
|---|---|---|---|
| 1 Design sources | **met** | **met** | cited: the two item-1 attestations |
| 2 Layout | **met** | unmet `no_evidence` | analog: cited, the item-2 stream attestation. Digital: no routed GDS is committed (`flow/build/` is scratch) |
| 3 DRC clean | **met**, inside the declared coverage | unmet `no_evidence` | analog, cited: `layout/reports/current_adc_macro.drc.json` (curated deck; coverage and limits below). Analog, uncited: the native foundry record `.foundry_drc.json`, identified separately below. Digital: none on a routed controller |
| 4 LVS clean | **met** | unmet `no_evidence` | Analog comparison and limits below. Digital has no routed-controller LVS comparison. |
| 5 Full corner verification vs a ratified spec | unmet `no_evidence` | unmet `no_evidence` | analog: the `sim/` bench records. Digital: `tb/` cocotb record; no gate-level STA (`sta` is null in `flow/reports/synth.json`) |
| 6 Statistical claims carry Monte Carlo evidence | unmet `no_evidence` | unmet `no_evidence` | none: no record runs Monte Carlo (DR-0006 §5) |
| 7 Post-layout verification | unmet `no_evidence` | unmet `no_evidence` | uncited: the analog [extracted simulation comparison](../sim/pex/README.md) covers one typical corner per bench |
| 8 Characterization report | unmet `no_evidence` | unmet `no_evidence` | none |
| 9 Testbenches shipped | unmet `no_evidence` | unmet `no_evidence` | `sim/` and `tb/` benches exist; no item 9 inventory or attestation |
| 10 Repo hygiene | **met** | **met** | cited: the two item-10 attestations ([What item 10 attests](#what-item-10-attests)) |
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

**Analog partition** (`current_adc_macro`): 6 checks, set digest
`sha256:52a1f4d8af2d20b1870330f1a3ec0d552d1c250427cccec236706ff7d5f105ab`. The
digest and two member hashes moved at the DR-0007 mint: the source and the view
changed together, and the other three members did not
([DR-0007](../spec/decision-records/DR-0007-switch-junction-declarations.md)).

| Member | Role | SHA-256 |
|---|---|---|
| `design/current_adc_macro.spice` | source | `95f1685362cf3683d542fbc0208c4871ac1b0c1a79b62d8cf6614f55fc5ea8ab` |
| `design/vendor/comparator.spice` | source | `0df618e73b1f0736aac33c786eac58e5a7381f55b3a4e41dc4eb56d9a8ad0d8a` |
| `layout/gen_current_adc.py` | source (the generator) | `53ae230b2cc4c2299fde223b431a02886e27aafe98a3db2bf084d42e27bb5f96` |
| `layout/spice_export.py` | source (the SPICE renderer the generator and the freshness check share) | `8c2ca5e43dffa2110f47b45dc24e754b5f4b4380c2c61add7ff312095d2c2ac3` |
| `layout/build/current_adc_macro.spice` | derived | `2954ee70ac3234d4d2dac19cea5c4ed76f71220c03d01cd56bfdbff16f81f541` |
| `signoff/item1-analog.inventory.json` | the inventory | `b5394f45fb29642f76e7f76d551a6b6dcb9e376025ac32f0cc87a0fb9532d974` |

Freshness: `check_analog_freshness.py` renders the SPICE view from the committed sources with
`layout/spice_export.py`, the one renderer `layout/gen_current_adc.py` also calls to write that
view among the macro's, and byte-compares its output with the committed view. The renderer is
deterministic, so a source edit without regeneration, or an edit to the committed view, fails the
attestation. The renderer imports only the standard library, so the check runs under
`--attest --check` on any host with `python3`, as `python3 -I signoff/check_analog_freshness.py`:
nothing in it is carried from the mint, and no check is skipped. It used to build the whole
macro into a scratch directory to read one file back, which needed `uv` and the `klayout` package
and made the check `local_only`.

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

- **Analog.** Only the SPICE view is bound here. The GDS is bound by the item-2 attestation
  below; the LEF, Liberty, Verilog and socket views the same generator produces are not bound
  anywhere (item 11). Of the vendored comparator, freshness covers what the view inlines, its
  three `.subckt` bodies: an edit elsewhere in that file, to its header comments, renders the
  same view and is caught by the source hash pin, not by the freshness check.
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

## What item 2 attests

**Analog partition** (`current_adc_macro`), one bound artifact: `layout/build/current_adc_macro.gds`,
SHA-256 `c7b5199bd94098502a81e1a6684e611d9450be94d4396c53261d3cafd529b38a`, the value
`layout/build/manifest.json` records as `gds_sha256`. The manifest pins that same hash on
`2.analog`. The envelope was minted by `klt signoff --attest 2 --input
layout/build/current_adc_macro.gds --generator "uv run --no-project --with klayout==0.30.14
python -I layout/gen_current_adc.py" --regenerated-hash sha256:c7b5199b…`, with no inventory: a
stream attestation needs none, so `inventory_schema_version` is `null` and the envelope carries
no `description`.

`klt signoff --attest 2` ran three checks on the committed stream (3/3 passed): `stream_readable`
(the stream loads under KLayout 0.30.14), `top_cell_non_empty` (one top cell,
`current_adc_macro`, with a non-empty bounding box) and `dbu_on_grid` (`dbu = 0.001`). It bound
the stream's raw-byte hash and recorded a regeneration claim: the generator, and the hash a fresh
run of it produced. The grader renders `2.analog` `met` with `input_verified: true` and echoes
`regeneration: {generator, regenerated_hash, executed_by_klt: false}`.

The regenerated hash is derived, not typed in. `run_signoff.sh --mint` runs the generator with
`--out <scratch>`, hashes the GDS it writes, and passes that hash as `--regenerated-hash`. At this
mint the fresh build was byte-identical to the committed stream. The generator is echoed, never
run by klt; the claim rests on the mint having run it, which the mint output records.

What the ordinary verify run rechecks, and what it does not:

| Question | Verify (`run_signoff.sh`) | How |
|---|---|---|
| Does the stream still load, with a non-empty top cell and an on-grid dbu? | re-run | `--attest 2 --check` re-attests the three checks |
| Does the committed envelope still reproduce? | re-run | `--attest 2 --check`: `status: match`, empty `drift[]` |
| Do the stream's bytes still hash to the pinned `content_hash`? | re-run | `--manifest --check` re-hashes the bound artifact |
| Does the recorded `regenerated_hash` equal that hash? | re-run | the grader compares the two; a difference is `stale_artifact` |
| Does the generator still produce those bytes? | **not re-run** | the regeneration claim is re-checked *as recorded*: the flag-less `--check` reads it back out of the envelope, so it never contributes drift on its own. The generator last ran at `--mint` |

So an edit to the generator or to its sources that leaves the committed GDS untouched keeps
`2.analog` `met` until the next `--mint`, when the fresh build is compared and a difference stops
the mint. Item 1 catches the source edit on its own row, not item 2; the detection test's item-1
cases show `2.analog` staying `met` under them. The verify run prints the recorded hash beside
that statement.

The digital partition has no item-2 attestation: no routed GDS is committed (`flow/build/` is
scratch), so `2.digital` stays `unmet` / `no_evidence`. Item 2 says nothing about whether the
layout is DRC-clean, LVS-matched or extracted (items 3, 4 and 7).

## What item 10 attests

The checklist asks for "a README stating what the block is, its spec table, and how to reproduce
every result; a license; CI that at minimum keeps the harness and evidence formats valid". Each
partition has its own inventory and envelope, and its manifest entry pins the inventory's hash.

| Listed file | Partition | Bound how |
|---|---|---|
| `README.md` | both | presence only: its status section changes as the design advances. `check_readme.py` requires visible Markdown links to the spec table, the guide and the license |
| [`REPRODUCE.md`](../REPRODUCE.md) | both | content: how to reproduce each recorded result, and which need the PDK or the batch fleet |
| `LICENSE` | both | content |
| `spec/target-spec.md` | both | presence only: it changes through the ratification process, which has its own reviews |
| `.github/workflows/ci.yml` | both | canonical YAML parse: a changed step, trigger or permission is drift, a comment is not |
| `ci/run_fv_request.sh` | digital | content: the script CI's cocotb job calls |
| `signoff/check_ci_run.py`, `signoff/check_readme.py` | both | content: the two checks |

Each envelope records two checks. `ci-run-on-main` requires run
[`51896261790`](https://github.com/2AMLogic/gf180-current-adc/actions/runs/51896261790) to be a
successful `push` run of `ci.yml` on `main` at `25b90c38e3b5b5e179e4e483ea8d7d3a56ca7dd0`. The signoff gate,
unit tests and cocotb benches all passed on the workflow and runner versions listed in the
inventories. The check reads the GitHub API and is marked `local_only`. It ran at the
attestation. The gate carries the committed outcome and prints `skipped: 1`.
`readme-links` runs at every gate with the Markdown parser pinned in
`check_readme.py`. The parser is fetched on first use.

What it does **not** attest:

- Whether the reproduction instructions work. The envelope binds the guide's
  bytes, and the README itself is bound by presence.
- That CI passes on the current tree. The cited run is one commit; later runs are visible on the
  pull request and on `main`, and nothing here reads them.
- That CI covers the whole block. CI runs no analog simulation, synthesis, place-and-route or
  mutation pass.

**Re-attesting is the repository owner's action** (pinned klt `docs/cli/signoff.md`, "Item 10").
A plain `run_signoff.sh --mint` checks both committed item-10 envelopes before
regenerating records and refuses if either check fails. The owner's
`run_signoff.sh --mint --hygiene` re-attests them with the live CI-run check.
The pull request that does it names the hygiene files, and the owner approves
and merges it.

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

A third comparison, [`item4-analog.lvs.dr0007.json`](evidence/item4-analog.lvs.dr0007.json),
now cited by the manifest, supersedes that one for signoff. It bound `fdc9559f…`;
[DR-0007](../spec/decision-records/DR-0007-switch-junction-declarations.md) then set the
three switches' declared junction sizes in the source to the drawn ones, and the
regenerated view is `2954ee70…`. The new run used that view and the same GDS, and
matched 80/80 devices, 34/34 nets and 9/9 pins with zero errors and the same six
warnings. The two reports differ in `environment.reference_sha256` alone, as LVS
compares no MOSFET's diffusion geometry: that is why `layout/pex/check_pex.py` holds
the switches' declared junctions to the extracted ones.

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
confirms the gate passes there, then applies thirteen mutations one at a time. Ten exercise
item 1, item 2 or item 10 attestations, two edit the DRC coverage declaration, and one changes the deck
hash recorded in the DRC report.

The clean gate run must show the analog item-1 check running rather than carried: the gate
prints `skipped: 0` for `item1-analog`, where a `local_only` check is listed as skipped. The test
then runs the freshness script in the clone exactly as the inventory names it, `python3 -I
signoff/check_analog_freshness.py`, with neither klt, `uv` nor the `klayout` package: exit 0 on
the committed tree, and exit 1, naming the view, after an edit to
`design/current_adc_macro.spice`, to a `.subckt` body of `design/vendor/comparator.spice`, or to
the committed view. Result on this record: `4/4 freshness script expectations met`.

| Mutation | `--attest --check` | `--manifest --check` (the mutated row) | every other cited row | fresh `--attest` |
|---|---|---|---|---|
| remove `design/vendor/comparator.spice` | exit 3, `drifted`, `fresh_status: fail` | `1.analog` `unmet` / `unverifiable_provenance` | `met` | exit 3 |
| remove `rtl/current_adc_ctrl.sv` | exit 3, `drifted`, `fresh_status: fail` | `1.digital` `unmet` / `unverifiable_provenance` | `met` | exit 3 |
| alter `design/current_adc_macro.spice` | exit 3, `drifted`, `fresh_status: fail` | `1.analog` `unmet` / `stale_evidence` | `met` | exit 3 (regeneration mismatch) |
| alter `rtl/current_adc_ctrl.sv` | exit 3, `drifted`, `fresh_status: fail` | `1.digital` `unmet` / `stale_evidence` | `met` | exit 3 (input hash mismatch) |
| prepend a comment to `layout/build/current_adc_macro.spice` | exit 3, `drifted`, `fresh_status: fail` | `1.analog` `unmet` / `stale_evidence` | `met` | exit 3 (regeneration mismatch) |
| alter `flow/reports/synth.json` | exit 3, `drifted` | `1.digital` `unmet` / `stale_evidence` | `met` | exit 0 (hash pin is the detector) |
| alter `layout/build/current_adc_macro.gds` (append bytes) | exit 3, `drifted` | `2.analog` `unmet` / `stale_evidence` | `met` | exit 0 (the stream still loads; the hash pin is the detector) |
| remove `layout/build/current_adc_macro.gds` | exit 1, refused: `stream not found` | `2.analog` `unmet` / `unverifiable_provenance` | `met` | exit 1, refused: `stream not found` |
| append a newline to `signoff/item10-analog.inventory.json` | exit 3, `drifted` | `10.analog` `unmet` / `stale_evidence` | `met` | not run |
| append a newline to `signoff/item10-digital.inventory.json` | exit 3, `drifted` | `10.digital` `unmet` / `stale_evidence` | `met` | not run |

Each inventory mutation affects just its own row. These tests use the committed
item-10 envelopes and run offline once the tool cache is populated.
`2.digital` reads `unmet` / `no_evidence` under every mutation. For every mutation
`signoff/run_signoff.sh` itself exits non-zero.

`4.analog` is among the rows that stay `met` under all ten, including the three mutations that
move an input the analog LVS report binds. The grader keeps crediting the row there; the ordinary
gate runs `klt lvs --check` for each one, and the test checks its exit status and finding.

| Mutation | `4.analog` in the grader | `klt lvs --check` in the gate |
|---|---|---|
| prepend a comment to `layout/build/current_adc_macro.spice` | still `met` | exit 3, `[DRIFTED] environment.reference_sha256` |
| alter `layout/build/current_adc_macro.gds` | still `met` | exit 3, `[DRIFTED] environment.layout_sha256` |
| remove `layout/build/current_adc_macro.gds` | still `met` | exit 4, `[UNVERIFIABLE] environment.layout_sha256` |

So a moved stream withdraws layout credit (`2.analog`) through the grader and is caught for LVS
only by the gate: `4.analog` pins the same stream hash, but the grader does not withdraw an LVS
citation when that input moves.

The test asserts the result in each applicable attestation column. A refusal is
accepted for the removed-stream case alone, and only
with the message `stream not found: layout/build/current_adc_macro.gds`, the stream that case
removed. Control: with the two direct item-2 calls pointed at a nonexistent `wrong-input.gds`,
both stream cases are refused for the wrong reason and the two checks fail.

A content-only edit reports `fresh_status: pass` under `--attest --check` when the re-attested
checks themselves still pass; the status is still `drifted`, exit `3`, because a bound file's
recorded hash moved. The appended-bytes stream edit is that case for item 2, and the digital
record edit that case for item 1: neither moves an input a re-run check reads. Both analog edits
do move one, so the re-run freshness check fails them under `--check` as well as on a fresh
attestation. A stream corrupted
past reading fails the three checks outright (a fresh `--attest 2` exits `3`, `fresh_status:
fail`, the row still `stale_evidence`); a removed stream is refused before any check runs. The
test also checks that no run rewrote a committed record.

The test also checks the DRC diagnostics for both GDS mutations in the table above.
`klt drc --check` exits 3 and names `provenance.input.content_hash` as the only drifted field.
The gate prints that finding alongside the LVS diagnostic. When a byte is appended, the manifest
grader still credits `3.analog` and sets `input_verified: false`.

Verify and both mint modes require each item 10 manifest row to cite its own
envelope, `signoff/evidence/item10-analog.json` or `signoff/evidence/item10-digital.json`.
The gate rejects a mismatched citation before running klt. An unsupported argument
such as `--mint --hygiene --dry-run` exits with usage status 2 before tool setup.

The pins identify the inventories, and the grader also checks the hashes of
content-bound files in each envelope. A changed guide makes both rows stale.
A changed cocotb runner makes the digital row stale. The gate's
`--attest 10 --check` also reruns the presence and README-link checks. The
hygiene cases exercise these gate results.

| Edit | Gate |
|---|---|
| alter `REPRODUCE.md` or `LICENSE` | fails at `item10-analog` |
| change the value of a step's command in `.github/workflows/ci.yml` | both item-10 checks fail |
| alter `ci/run_fv_request.sh` | fails at `item10-digital` |
| drop the fixture README's guide link, hide it in a comment or inline code, or leave it without a label | both item-10 checks fail |
| give the fixture README a visible `./REPRODUCE.md` link | passes |
| edit a count in either item-10 envelope | fails at that partition's item-10 check |
| add a second visible guide link and status text to the repository README | passes |
| quote a CI step's command or add a comment to `.github/workflows/ci.yml` | passes |

On a clean checkout, the test requires all seven cited rows to grade `met`, with a coverage
declaration on `3.analog` and `3.digital` graded `unmet` / `no_evidence`. The three
DRC-specific mutations exercise those checks independently of the stream attestation.

| Mutation | Expected result |
|---|---|
| Drop `22/4` from `coverage_disclosed.layers_in_stream_without_rules` | Analog DRC grades `unmet` / `coverage_undisclosed`, with only `22/4` missing. Verify fails at the tier report. |
| Add `not.reported.1` to `coverage_disclosed.rules_skipped` | Analog DRC grades `unmet` / `coverage_undisclosed`, with only `not.reported.1` extra. Verify fails at the tier report. |
| Change the recorded DRC deck hash | Verify and mint both report drift on `provenance.deck.content_hash` and preserve the signoff files. The LVS inputs still match. |

Both declaration edits leave the other cited rows `met` and digital DRC `unmet` / `no_evidence`.

The test also runs `signoff/run_signoff.sh --mint` with the committed GDS in place and checks
the files under `signoff/` immediately before and after each refused mint.

| Refused mint | Edit in the clone | The mint must | `signoff/` |
|---|---|---|---|
| carried item 10 evidence drifts | a comment appended to the generator, plus an edit to `REPRODUCE.md` or `ci/run_fv_request.sh` | exit 1 before the build comparison, reporting drift for both partitions or just digital, respectively | every file unchanged |
| stream not reproduced | the VSS pin label in `layout/gen_current_adc.py` moved 5 nm | exit 1 at the build comparison, naming the fresh and the committed hash | all 20 files unchanged |
| attestation fails | a comment appended to `layout/gen_current_adc.py`; `rtl/current_adc_ctrl.sv` altered | pass the build comparison, then exit 3 at the digital attestation | all 20 files unchanged |
| re-pin skips an entry | a comment appended to `layout/gen_current_adc.py`, which is then removed from the git index (`git rm --cached`) | pass the build comparison and the attestations, then exit 1 at the re-pin, naming `1.analog` and `input_not_verified`, without the `records regenerated` line | all 20 files unchanged |
| re-pin result unreadable | a comment appended to the generator; a stand-in `uvx` answers the re-pin with prose, invalid array types, or invalid counts and exits 0 | pass the build comparison, then exit 1 at the re-pin, naming the unreadable result and omitting the `records regenerated` line | all 20 files unchanged |
| grading refuses the manifest | a comment appended to the generator and the manifest kind changed to `mixed_signal` | re-pin the new analog item 1 digest, then exit 1 with the grader's invalid-kind error | all 20 files unchanged, including the manifest as edited |

The generator edit in each case changes the analog item 1 digest while its SPICE view still
reproduces. The tests with the unmodified tool check that digest before minting so an early
write is observable. At `8e8532a` the first two refusals changed `signoff/evidence/item1-analog.json`.
At `d9372f0` the grading refusal changed both that envelope and its manifest pin while
retaining the previous tier report. At `43d4639` the skipped re-pin was not a refusal: the mint
exited 0, installed that envelope and a tier report with `1.analog` `unmet` /
`stale_evidence`, and left the manifest on the old pin.

`klt signoff --repin` exits 0 when it skips a pin it cannot re-verify. An input set member the
git index does not track, such as a new file not yet `git add`ed, is reported in the result's
`skipped[]` with `input_not_verified` and the pin is left stale; the grader would then render
that row `unmet` / `stale_evidence` where the committed record had it `met`. An edited member
the index still tracks is re-pinned, as the grading case shows. The mint reads the re-pin
result before the grader runs: a skipped entry, or a result that cannot be read or parsed,
refuses the mint the way a refused attestation does, and no record is written. Staging such a
member before the mint is the operator's part.

The same generator comment staged with `git add` is the mint that must install. The test runs
it too: the re-pin names the old and the new analog item 1 digest, the mint exits 0, the
manifest pins the new digest, and the manifest, the analog envelope and the tier report are the
only files replaced, with every cited row still `met`.

## Reproduce

From a clean checkout, with `uv` on `PATH` (the pinned klt is fetched into `uv`'s cache; the
first run builds it):

```bash
signoff/run_signoff.sh            # verify DRC and LVS inputs, the five attestations and the tier report
python3 signoff/test_signoff_gate.py   # the detection test above
signoff/run_signoff.sh --mint     # regenerate the records after a design-input change
signoff/run_signoff.sh --mint --hygiene   # owner: also re-attest item 10 (needs network)
```

How to reproduce the block's other recorded results is in [`REPRODUCE.md`](../REPRODUCE.md).

`run_signoff.sh` reads `klt_install` from `layout/toolchain.json`, puts that build on `PATH`
for its own run, and refuses to continue unless `layout/toolchain_pin.py`'s capability check
passes, `signoff` is among the build's commands, and its `git_commit` is the pinned
`klt_last_verified_commit`. Every command below is that build:

```bash
klt drc --check layout/reports/current_adc_macro.drc.json
klt lvs --check "$(jq -r '.evidence["4.analog"].file' signoff/block-manifest.json)"
klt signoff --attest 1 --inventory signoff/item1-analog.inventory.json  --check signoff/evidence/item1-analog.json
klt signoff --attest 1 --inventory signoff/item1-digital.inventory.json --check signoff/evidence/item1-digital.json
klt signoff --attest 2 --input layout/build/current_adc_macro.gds --check signoff/evidence/item2-analog.json
klt signoff --attest 10 --inventory signoff/item10-analog.inventory.json  --check signoff/evidence/item10-analog.json
klt signoff --attest 10 --inventory signoff/item10-digital.inventory.json --check signoff/evidence/item10-digital.json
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

The item-2 `--check` carries no `--generator` / `--regenerated-hash` / `--hash-kind`: flag-less,
it re-checks the committed claim as recorded, so the verify run keeps no second copy of the hash
in sync with the envelope. Passing the flags instead would cross-check them against the committed
claim and report a difference as drift.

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
  | cmp - signoff/evidence/item4-analog.lvs.dr0007.json
```

After an LVS input changes, append a new comparison and update the manifest citation.
After a GDS or DRC deck change, refresh the DRC report and align its coverage declaration with
the new result. `--repin` updates the hash only. Both verify and mint run both report checks
before proceeding. If LVS fails, the gate returns its status. Otherwise a DRC failure stops the
gate before attestation or regeneration.

With both checks passing, `--mint` builds the stream afresh in a scratch directory
with `uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py --out
<scratch>` and compares its hash with the committed stream's. A mismatch exits before
attestation and prints both hashes. The two item-1 attestations and the item-2 attestation
write their envelopes to scratch. Item 2 records `--generator` and the fresh build's hash as
`--regenerated-hash`. The owner's `--hygiene` option also mints both item-10 envelopes
in scratch. Without that option, the mint checks both existing item-10 envelopes
before building the stream and reuses them only if both checks pass.

The mint re-pins a scratch copy of the manifest against those envelopes and renders the tier
report there. The mint requires JSON arrays for `changed` and `skipped` and integer counts
that match their lengths. A skipped entry or an unreadable or malformed result stops the mint
with exit 1 before the grader runs. The grader reads the design inputs from the working
checkout. Once it produces a report (exit 0 or the below-T1 verdict, exit 3), the mint installs
the minted envelopes, manifest and report under `signoff/`. A refusal at attestation, re-pinning
or grading leaves the pre-mint files in place, including any edits the operator made before
invoking the mint. Re-minting an unchanged checkout reproduces the committed bytes. After a
design-input change, the repository owner stages any input set member the git index does not
yet track (`git add`), runs the mint and records the old and new `content_hash` pins in the
commit.

`--repin` updates an existing pin and never adds one: a new evidence entry is added to the
manifest by hand with the `content_hash` the attestation's `manifest_entry` reports.

The records were minted by klt `0.9.3.dev6665+g7ccd86879437`
(`git_commit 7ccd868794371c038f08a74a40a7c06de809e774`, `grading_ruleset_id
sha256:ec02bb4f3140a365876cfa9fe15dd2728d2bd53b9fadaab7fc942a996b24ed3f`), grading the checklist
`docs/design-evidence-tiers.md` at `sha256:6df22f04827861ce3f33e4a8753e1bcee7c78c79fdd806e2d04802efab2f05ca`.
`--check` excludes the build block, so another install of the same commit verifies these records;
a different grading ruleset is a different yardstick, and `--require-grading-ruleset` pins it.

## Unresolved checks

Each is a gap in this baseline, named with what would close it. None is a failure of a check
that ran; no check that ran failed.

1. **Items 5–9 and 11, and digital items 2–4, are uncited.** The analog benches and digital cocotb
   record exist. Any citation needs to disclose the scope of the evidence, including schematic
   simulation at nominal devices with ngspice's default tolerances and no Monte Carlo
   (DR-0006 §2.1, §2.3, §5). The digital partition has no committed routed GDS or controller
   DRC or LVS record.
2. **No `klt synthesize --check` on the digital record.** The committed synthesis record is bound
   by hash and by its input hash against the RTL, not re-derived. Closing this takes a re-run
   under the pinned klt with the PDK present, and a decision on which klt build the record is
   minted under.
3. **Item 10's CI-run evidence is one run, carried by the gate.** `ci-run-on-main` is
   `local_only` and cites the run at `25b90c3`; the gate neither re-reads it nor reads later
   runs ([What item 10 attests](#what-item-10-attests)).
   [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs `run_signoff.sh`, this
   detection test, the simulation and extraction unit tests, the functional
   verification provenance test and both cocotb requests
   (`tb/current_adc_ctrl.fv_request.json` and `sim/mixed-check/mixed_check.fv_request.json`,
   through `ci/run_fv_request.sh`) on every pull request and push to `main`, each klt call
   at the `layout/toolchain.json` commit. The mixed check's control request runs there too
   and must fail, which is how the job shows that a failing cocotb test fails it. Not run in
   CI: the mutation pass behind `tb/reports/*/mutation_response.json` (`klt
   functional-verification --mutations`), which the record runner performs by hand, and the
   analog `klt sim` benches, which need the PDK and the batch fleet.
4. **Item 9 pins.** No testbench inventory exists. The analog benches' `klt sim --check` verdict
   is `indeterminate` because the PDK include is resolved on the executing host (DR-0006 §5);
   an item 9 attestation would carry that.
5. **Items 6 and 8 have no completed Monte Carlo or characterization record.** For
   **item 7**, [the extracted simulation comparison](../sim/pex/README.md) covers
   one typical corner per bench. **Item 11** has one of the three reads
   `flow/README.md` gates a digital power claim on.
6. **Item 2's regeneration is re-run at mint only.** The verify gate re-checks the claim as
   recorded and does not build the stream, and the item-2 envelope binds the GDS alone, not the
   generator or its sources. Closing that takes either a `checks` entry in an item-2 inventory
   that rebuilds and byte-compares under klt (the shape item 1's freshness check has, with the
   same `klayout`-version match it needs), or an `inputs` list binding the generator and sources
   so an edit turns the row `stale_evidence` before the next mint; the latter moves the manifest
   pin to a set digest.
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
the hashes above. Item 2 attests that the generator reproduced the readable analog GDS at mint.
Item 3 records zero violations among the 80 rules the curated DRC deck evaluated on that GDS.
Item 4 records the structural LVS comparison within the limits listed above.
Item 10 attests repository hygiene: the listed files and the two checks above.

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

**Tier:** `tier: none`. A T1 claim needs all 22 items to be `met`. Seven qualify. Tier awards are separate from
this record (`product/everyblock/grants.md`, per `docs/design-evidence-tiers.md`).
