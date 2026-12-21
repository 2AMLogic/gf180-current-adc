# signoff — T1 baseline for the current-input ADC

The mixed-signal manifest cites T1 item 1 (Design sources) for both partitions, and item 2
(Layout) and item 4 (LVS clean) for the analog macro. The repository-pinned klt grades the
manifest. Item 2 attests that the committed analog GDS is a readable stream whose bytes the
generator reproduced at mint. The gate also checks the LVS report against the committed GDS and
SPICE reference.

Verdict of record ([`tier-report.json`](tier-report.json), rendered from
[`block-manifest.json`](block-manifest.json)): **`tier: none`, `T1: 4/22 items met`**, 18 items
`unmet` / `no_evidence`, T2–T4 `tier_not_supported`.

## Files

| File | Role |
|---|---|
| `block-manifest.json` | Mixed-signal partition boundaries and evidence pins for `1.analog`, `1.digital`, `2.analog` and `4.analog` |
| `item1-analog.inventory.json` | T1 item 1 attestation inventory, analog partition |
| `item1-digital.inventory.json` | T1 item 1 attestation inventory, digital partition (sources, synthesis request, synthesis record) |
| `evidence/item1-analog.json`, `evidence/item1-digital.json` | `klt signoff --attest 1` envelopes, written by the pinned klt on a passing attestation |
| `evidence/item2-analog.json` | `klt signoff --attest 2` envelope for the analog GDS, written by the pinned klt on a passing attestation |
| `evidence/item4-analog.lvs.json` | Analog LVS comparison against the item 1 SPICE view |
| `tier-report.json` | the machine-readable `klt signoff --manifest` result (`-o`, exit `3` is the below-T1 verdict of record) |
| `check_analog_freshness.py` | the analog inventory's freshness check: render the SPICE view with the standard library and byte-compare it with the committed one |
| `check_synth_record.py` | the digital inventory's freshness check: the synthesis record's input hash is the committed RTL's SHA-256 |
| `run_signoff.sh` | the reproducer and drift gate, through the pinned klt; `--mint` also builds the stream in a scratch directory for item 2's regeneration hash |
| `test_signoff_gate.py` | detection test: a removed source or stream, or an altered derived artifact or stream, must fail the gate; the freshness script must pass alone and reject a stale view; a refused `--mint` must leave every file under `signoff/` unchanged |

## Verdict

| T1 item | Analog partition | Digital partition | Evidence and gaps |
|---|---|---|---|
| 1 Design sources | **met** | **met** | cited: the two item-1 attestations |
| 2 Layout | **met** | unmet `no_evidence` | analog: cited, the item-2 stream attestation. Digital: no routed GDS is committed (`flow/build/` is scratch) |
| 3 DRC clean | unmet `no_evidence` | unmet `no_evidence` | analog: `layout/reports/current_adc_macro.drc.json` and `.foundry_drc.json`. Digital: none on a routed controller |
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

**Analog partition** (`current_adc_macro`): 6 checks, set digest
`sha256:caa7f4bda6c096cc211b772485da30cf83fe32bf7affb2c3e1d7902f9add8859`.

| Member | Role | SHA-256 |
|---|---|---|
| `design/current_adc_macro.spice` | source | `97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69` |
| `design/vendor/comparator.spice` | source | `0df618e73b1f0736aac33c786eac58e5a7381f55b3a4e41dc4eb56d9a8ad0d8a` |
| `layout/gen_current_adc.py` | source (the generator) | `53ae230b2cc4c2299fde223b431a02886e27aafe98a3db2bf084d42e27bb5f96` |
| `layout/spice_export.py` | source (the SPICE renderer the generator and the freshness check share) | `8c2ca5e43dffa2110f47b45dc24e754b5f4b4380c2c61add7ff312095d2c2ac3` |
| `layout/build/current_adc_macro.spice` | derived | `fdc9559f45ad50e85e7e65faf22b0f951aa355a96e37a0e6df988623c22a9867` |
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
confirms the gate passes there, then applies eight mutations, one at a time, and requires the
gate to fail. Result on this record: `8/8 mutations detected`.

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

"Every other cited row" is the two item-1 rows, `2.analog` and `4.analog`, less the mutated one:
a mutation on one row leaves the others `met`, which is the rows being tracked separately.
`2.digital` reads `unmet` / `no_evidence` under every mutation. For every mutation
`signoff/run_signoff.sh` itself exits non-zero.

`4.analog` is among the rows that stay `met` under all eight, including the three mutations that
move an input the analog LVS report binds. The grader keeps crediting the row there; the ordinary
gate's `klt lvs --check`, which runs first, is what detects them, and the test requires its exit
and finding:

| Mutation | `4.analog` in the grader | `klt lvs --check` in the gate |
|---|---|---|
| prepend a comment to `layout/build/current_adc_macro.spice` | still `met` | exit 3, `[DRIFTED] environment.reference_sha256` |
| alter `layout/build/current_adc_macro.gds` | still `met` | exit 3, `[DRIFTED] environment.layout_sha256` |
| remove `layout/build/current_adc_macro.gds` | still `met` | exit 4, `[UNVERIFIABLE] environment.layout_sha256` |

So a moved stream withdraws layout credit (`2.analog`) through the grader and is caught for LVS
only by the gate: `4.analog` pins the same stream hash, but the grader does not withdraw an LVS
citation when that input moves.

The two attestation columns are asserted per mutation, not as alternatives: each case passes only
on the result its row names. A refusal is accepted for the removed-stream case alone, and only
with the message `stream not found: layout/build/current_adc_macro.gds`, the stream that case
removed. Control: with the two direct item-2 calls pointed at a nonexistent `wrong-input.gds`,
both stream cases are refused for the wrong reason and the test reports `0/2 mutations detected`,
exit 1.

A content-only edit reports `fresh_status: pass` under `--attest --check` when the re-attested
checks themselves still pass; the status is still `drifted`, exit `3`, because a bound file's
recorded hash moved. The appended-bytes stream edit is that case for item 2, and the digital
record edit that case for item 1: neither moves an input a re-run check reads. Both analog edits
do move one, so the re-run freshness check fails them under `--check` as well as on a fresh
attestation. A stream corrupted
past reading fails the three checks outright (a fresh `--attest 2` exits `3`, `fresh_status:
fail`, the row still `stale_evidence`); a removed stream is refused before any check runs. The
test also checks that no run rewrote a committed record.

The test also runs `signoff/run_signoff.sh --mint` with the committed GDS in place and checks
the files under `signoff/` immediately before and after each refused mint.

| Refused mint | Edit in the clone | The mint must | `signoff/` |
|---|---|---|---|
| stream not reproduced | the VSS pin label in `layout/gen_current_adc.py` moved 5 nm | exit 1 at the build comparison, naming the fresh and the committed hash | all 13 files unchanged |
| attestation fails | a comment appended to `layout/gen_current_adc.py`; `rtl/current_adc_ctrl.sv` altered | pass the build comparison, then exit 3 at the digital attestation | all 13 files unchanged |
| grading refuses the manifest | a comment appended to the generator and the manifest kind changed to `mixed_signal` | re-pin the new analog item 1 digest, then exit 1 with the grader's invalid-kind error | all 13 files unchanged, including the manifest as edited |

In each case the generator edit changes the analog item 1 digest while its SPICE view still
reproduces. The test checks that digest before minting so an early write is observable.
At `8e8532a` the first two refusals changed `signoff/evidence/item1-analog.json`. At `d9372f0`
the grading refusal changed both that envelope and its manifest pin while retaining the previous
tier report.

## Reproduce

From a clean checkout, with `uv` on `PATH` (the pinned klt is fetched into `uv`'s cache; the
first run builds it):

```bash
signoff/run_signoff.sh            # verify: check LVS freshness, re-attest both inventories, re-check the item-2 stream attestation, re-grade the manifest (exit 0 = no drift)
python3 signoff/test_signoff_gate.py   # the detection test above
signoff/run_signoff.sh --mint     # regenerate the records after a design-input change
```

`run_signoff.sh` reads `klt_install` from `layout/toolchain.json`, puts that build on `PATH`
for its own run, and refuses to continue unless `layout/toolchain_pin.py`'s capability check
passes, `signoff` is among the build's commands, and its `git_commit` is the pinned
`klt_last_verified_commit`. Every command below is that build:

```bash
klt lvs --check "$(jq -r '.evidence["4.analog"].file' signoff/block-manifest.json)"
klt signoff --attest 1 --inventory signoff/item1-analog.inventory.json  --check signoff/evidence/item1-analog.json
klt signoff --attest 1 --inventory signoff/item1-digital.inventory.json --check signoff/evidence/item1-digital.json
klt signoff --attest 2 --input layout/build/current_adc_macro.gds --check signoff/evidence/item2-analog.json
klt signoff --manifest signoff/block-manifest.json --check signoff/tier-report.json
```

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
  | cmp - signoff/evidence/item4-analog.lvs.json
```

After an LVS input changes, append a new comparison and update the manifest citation.
`--mint` checks that citation's freshness, then builds the stream afresh in a scratch directory
with `uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py --out
<scratch>` and compares its hash with the committed stream's. A mismatch exits before
attestation and prints both hashes. The two item-1 attestations and the item-2 attestation
write their envelopes to scratch. Item 2 records `--generator` and the fresh build's hash as
`--regenerated-hash`.

The mint re-pins a scratch copy of the manifest against those envelopes and renders the tier
report there. The grader reads the design inputs from the working checkout. Once it produces
a report (exit 0 or the below-T1 verdict, exit 3), the mint installs the three envelopes,
manifest and report under `signoff/`. A refusal at attestation, re-pinning or grading leaves
the pre-mint files in place, including any edits the operator made before invoking the mint.
Re-minting an unchanged checkout reproduces the committed bytes. After a design-input change,
the repository owner runs the mint and records the old and new `content_hash` pins in the commit.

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

1. **Items 3 and 5–11 are uncited, and items 2 and 4 are cited for the analog partition only.**
   The analog DRC and bench records and the digital cocotb record exist in the tree but are not
   cited, because each carries a limit that a citation would have to disclose rather than hide:
   DRC with 210 deck rules unmodelled and two tap-distance rules approximated, `pdk: null` and an
   unreleased deck; benches on the schematic only, at nominal devices, with ngspice's default
   tolerances and no Monte Carlo (DR-0006 §2.1, §2.3, §5). Citing them is the next item to take
   up, one item per change, with the disclosure each needs. The digital layout row waits on a
   committed routed GDS.
2. **No `klt synthesize --check` on the digital record.** The committed synthesis record is bound
   by hash and by its input hash against the RTL, not re-derived. Closing this takes a re-run
   under the pinned klt with the PDK present, and a decision on which klt build the record is
   minted under.
3. **No CI runs the gate.** The repository has no workflow; `run_signoff.sh` and the test are run
   by hand. Item 10 (repo hygiene) has no inventory until there is a CI run to attest.
4. **Item 9 pins.** No testbench inventory exists. The analog benches' `klt sim --check` verdict
   is `indeterminate` because the PDK include is resolved on the executing host (DR-0006 §5);
   an item 9 attestation would carry that.
5. **Items 6, 7 and 8 have no artifact at all** (no Monte Carlo, no extraction, no
   characterization report), and **item 11** has one of the three reads `flow/README.md` gates a
   digital power claim on.
6. **Item 2's regeneration is re-run at mint only.** The verify gate re-checks the claim as
   recorded and does not build the stream, and the item-2 envelope binds the GDS alone, not the
   generator or its sources. Closing that takes either a `checks` entry in an item-2 inventory
   that rebuilds and byte-compares under klt (the shape item 1's freshness check has, with the
   same `klayout`-version match it needs), or an `inputs` list binding the generator and sources
   so an edit turns the row `stale_evidence` before the next mint; the latter moves the manifest
   pin to a set digest.

## Draft-spec measurements and validated claims

**Validated by this baseline:** nothing about the block's behaviour. Item 1 attests that the
design inputs of each partition are committed and consistent with their derived artifacts at
the hashes above; item 2, that the committed analog GDS is a readable stream whose bytes the
generator reproduced at mint. Analog item 4 attests the structural comparison within the limits
listed above.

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

**Tier:** `tier: none`. A T1 claim needs all 22 items `met`; 4 are. Tier awards are separate from
this record (`product/everyblock/grants.md`, per `docs/design-evidence-tiers.md`).
