#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detection test for the T1-baseline gate: a bound source removed, or a derived artifact or the bound layout stream altered, must turn the committed records stale.

Clones the committed HEAD of this repository into a scratch directory (the working tree is never
mutated), confirms `signoff/run_signoff.sh` passes there, then for each mutation applies it in
the clone and runs four checks through the pinned klt:

- `--attest <item> ... --check <envelope>`: the committed attestation must report drift (exit 3,
  a non-empty `drift[]`). Its `fresh_status` is `fail` when a re-run check fails and `pass` when
  only hashed bytes moved; both item-1 freshness checks re-run under `--check`, so `pass` is
  left to an edit that moves no input a check reads. A removed item-2 stream is refused before
  any check runs: exit 1, no result, `stream not found: <the removed stream>` on stderr;
- `--manifest signoff/block-manifest.json --check signoff/tier-report.json`: the committed tier
  report must report drift (exit 3), the mutated row `unmet` (`stale_evidence` or
  `unverifiable_provenance`), every other cited row still `met`, and the uncited digital layout
  row still `unmet` / `no_evidence`, which is the rows being tracked separately;
- `--attest <item> ...` with no `-o` (a fresh attestation, nothing written): its exit is 3 when
  the mutation breaks a presence or freshness check, 1 when the stream it attests is gone, and 0
  when it only changes bytes the checks do not read -- there the committed content-hash pin is
  what detects the change, which the first two checks show;
- `signoff/run_signoff.sh`: the gate itself must exit non-zero. The analog LVS report (item 4)
  binds the stream and the item-1 SPICE view. For the three mutations that move one of them (the
  SPICE header edit and both stream cases), the ordinary gate must identify the LVS drift at
  `klt lvs --check`, by exit and finding, even though the manifest grader still credits analog
  item 4.

The two item-10 (repo hygiene) inventory mutations exercise the check, grader and gate against
the committed envelopes. A second set edits the inventoried files or envelopes. The gate must
detect drift and enforce the README links. It lists the `local_only` CI-run check as skipped.
With the tools cached, these cases run offline. Fresh item-10 attestations run the live CI check
and are reserved for the owner mint.

Each case names its expected `check_exit` and, where it runs a fresh attestation, `fresh_exit`.
A refusal counts for the case that removed the
stream, and only when it names that stream. A case whose call is refused for any other reason
(a wrong `--input`, say) fails.

The clean gate run must show the analog item-1 freshness check running rather than carried: its
`skipped` count is 0, where a `local_only` check is reported as skipped. The freshness script is
then run in the clone exactly as the inventory names it, `python3 -I
signoff/check_analog_freshness.py`, which needs neither klt, `uv` nor the `klayout` package:
exit 0 on the committed tree, and exit 1, naming the view, after an edit to either design source
or to the committed view.

For each stream mutation the gate must also report DRC input-hash drift. The two coverage
mutations must identify the exact missing or extra declaration on analog item 3. A changed
DRC deck hash alone must refuse both verify and mint, even with matching LVS inputs.

The following mints must be refused when run as `signoff/run_signoff.sh --mint` in the clone:

- the generator gains a comment and a bound hygiene file is edited. Either partition's drift
  must stop a plain mint before it builds the stream or writes any records;
- the generator is edited so that it no longer reproduces the committed stream, which is left in
  place: the mint must exit 1 at the build comparison, naming both hashes;
- the generator gains a comment (its hash moves, what it builds does not) and the RTL is altered
  so that the digital freshness check fails: the mint must pass the build comparison and exit 3
  at the attestations.
- the generator gains the same comment and is then removed from the git index. `klt signoff
  --repin` cannot verify an input set the index does not track: it skips item 1's analog pin and
  exits 0. The mint must pass the build comparison and the attestations, then exit 1 naming the
  entry and `input_not_verified`, without printing the `records regenerated` line;
- the generator gains the same comment and the manifest kind is misspelled. All three attestations
  must pass and item 1 must be re-pinned before grading rejects that kind.

All cases keep item 1's analog attestation passing under a moved set digest (checked before the
mint runs), so a mint that wrote that envelope ahead of the refusal would leave it disagreeing
with the manifest's pin. Every file under `signoff/` must keep its original bytes, with none
added or removed.

The same comment staged with `git add` is a mint that must be installed: the re-pin moves item
1's analog pin, the mint exits 0, and the manifest, the analog envelope and the tier report are
replaced under `signoff/` with every cited row still `met`.

Last, with the generator comment in place, a stand-in `uvx` answers the re-pin call with
prose or malformed JSON and a 0 exit. The mint must pass the build comparison, then exit 1
naming the unreadable result, omit the `records regenerated` line, and preserve every file
under `signoff/`.

Exit 0 only when every case meets every expectation.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
KLT_INSTALL = json.loads((ROOT / "layout" / "toolchain.json").read_text())["klt_install"]
KLT = ["uvx", "--from", KLT_INSTALL, "klt", "signoff", "--format", "json"]
KLT_DRC_CHECK = ["uvx", "--from", KLT_INSTALL, "klt", "drc", "--format", "json", "--check"]
MANIFEST = "signoff/block-manifest.json"
REPORT = "signoff/tier-report.json"
DRC_ENTRY = "3.analog"
STREAM = "layout/build/current_adc_macro.gds"
LVS_REFERENCE = "layout/build/current_adc_macro.spice"
CITED = {(1, "analog"), (1, "digital"), (2, "analog"), (3, "analog"), (4, "analog"), (10, "analog"), (10, "digital")}
MISSING = "stream not found"
GENERATOR = "layout/gen_current_adc.py"
VSS_LABEL = 'p.label("VSS", 4_200, 98_000, L_M4_LBL)'
FRESHNESS = "signoff/check_analog_freshness.py"
FRESHNESS_ARGV = ["python3", "-I", FRESHNESS]
MACRO_SOURCE = "design/current_adc_macro.spice"
COMPARATOR_SOURCE = "design/vendor/comparator.spice"
COMPARATOR_SUBCKT = ".subckt comparator_dut_analog vinp vinn ibias aop aon vdd vss"
# (path, the text to replace or None to append, the new text). The comparator edit lands inside
# a subcircuit, the part of that file the SPICE view inlines.
FRESHNESS_EDITS = [
    (MACRO_SOURCE, None, "* altered by test_signoff_gate\n"),
    (COMPARATOR_SOURCE, COMPARATOR_SUBCKT, COMPARATOR_SUBCKT + "\n* altered by test_signoff_gate"),
    (LVS_REFERENCE, None, "* altered by test_signoff_gate\n"),
]
NOT_REPRODUCED = re.compile(r"a fresh build \((sha256:[0-9a-f]{64})\) does not reproduce the committed stream \((sha256:[0-9a-f]{64})\)")
REPRODUCED = "a fresh build reproduces the committed stream"
RECORDS_REGENERATED = "signoff: records regenerated"
SKIPPED_ENTRY = "skipped item 1.analog (signoff/evidence/item1-analog.json): input_not_verified"
UNREADABLE_RESULT = "not a repin report"
UNREADABLE_REPIN = "re-pin: its result could not be read as a repin report"
ANALOG_ENVELOPE = "signoff/evidence/item1-analog.json"
GENERATOR_COMMENT = (GENERATOR, None, "# altered by test_signoff_gate\n")
README = "README.md"
GUIDE_LINK = "[Reproduction guide](REPRODUCE.md)"
README_FIXTURE = "# Current-input ADC\n\n[Spec table](spec/target-spec.md) and [license](LICENSE).\n\n"
CI_WORKFLOW = ".github/workflows/ci.yml"
ITEM10_CHECKS = ("item10-analog", "item10-digital")


class Case(NamedTuple):
    label: str
    item: int
    partition: str
    path: str
    replacement: str | bytes | None
    check_exit: int
    fresh_exit: int | None
    lvs_check: tuple[int, str] | None = None  # where the mutation moves an LVS input: the gate's exit and its `klt lvs --check` finding


class MintCase(NamedTuple):
    label: str
    edits: tuple[tuple[str, str | None, str], ...]  # (path, the text to replace or None to append, the new text)
    mint_exit: int
    stops_at: str  # "hygiene", "build", "attest", "repin", or "grade"
    untracked: tuple[str, ...] = ()  # paths removed from the git index once the edits are in place
    hygiene_drift: tuple[str, ...] = ()


MINT_CASES = [
    MintCase(
        "shared item 10 evidence has drifted",
        (GENERATOR_COMMENT, ("REPRODUCE.md", None, "altered by test_signoff_gate\n")),
        1,
        "hygiene",
        hygiene_drift=("item10-analog", "item10-digital"),
    ),
    MintCase(
        "digital item 10 evidence has drifted",
        (GENERATOR_COMMENT, ("ci/run_fv_request.sh", None, "# altered by test_signoff_gate\n")),
        1,
        "hygiene",
        hygiene_drift=("item10-digital",),
    ),
    # Moves the VSS pin label 5 nm: the stream the generator builds changes, the SPICE view item 1 checks does not.
    MintCase("stream not reproduced", ((GENERATOR, VSS_LABEL, VSS_LABEL.replace("4_200", "4_205")),), 1, "build"),
    # The comment moves the generator's hash and nothing it builds; the RTL edit fails the digital freshness check.
    MintCase(
        "attestation fails",
        (GENERATOR_COMMENT, ("rtl/current_adc_ctrl.sv", None, "// altered by test_signoff_gate\n")),
        3,
        "attest",
    ),
    MintCase(
        "re-pin skips an entry",
        (GENERATOR_COMMENT,),
        1,
        "repin",
        untracked=(GENERATOR,),
    ),
    MintCase(
        "grading refuses the manifest",
        (
            GENERATOR_COMMENT,
            (MANIFEST, '"kind": "mixed-signal"', '"kind": "mixed_signal"'),
        ),
        1,
        "grade",
    ),
]

CASES = [
    Case("remove source", 1, "analog", "design/vendor/comparator.spice", None, 3, 3),
    Case("remove source", 1, "digital", "rtl/current_adc_ctrl.sv", None, 3, 3),
    Case("alter source", 1, "analog", "design/current_adc_macro.spice", "* altered by test_signoff_gate\n", 3, 3),
    Case("alter source", 1, "digital", "rtl/current_adc_ctrl.sv", "// altered by test_signoff_gate\n", 3, 3),
    Case("alter reference header", 1, "analog", LVS_REFERENCE, "* altered by test_signoff_gate\n", 3, 3, (3, "[DRIFTED] environment.reference_sha256")),
    Case("alter derived", 1, "digital", "flow/reports/synth.json", '"instance_count": 220', 3, 0),
    Case("alter stream", 2, "analog", STREAM, b"\0", 3, 0, (3, "[DRIFTED] environment.layout_sha256")),
    Case("remove stream", 2, "analog", STREAM, None, 1, 1, (4, "[UNVERIFIABLE] environment.layout_sha256")),
    Case("alter inventory", 10, "analog", "signoff/item10-analog.inventory.json", "\n", 3, None),
    Case("alter inventory", 10, "digital", "signoff/item10-digital.inventory.json", "\n", 3, None),
]

# Edits to what the item-10 envelopes bind, and edits they must tolerate.
# (label, path, the text to replace or None to append, the new text, checks that must drift)
HYGIENE_CASES = [
    ("alter the reproduction guide", "REPRODUCE.md", None, "altered by test_signoff_gate\n", ITEM10_CHECKS),
    ("alter the license", "LICENSE", None, "altered by test_signoff_gate\n", ITEM10_CHECKS),
    ("alter the cocotb runner", "ci/run_fv_request.sh", None, "# altered by test_signoff_gate\n", ("item10-digital",)),
    ("alter the analog item-10 envelope", "signoff/evidence/item10-analog.json", '"passed_count": 9', '"passed_count": 8', ("item10-analog",)),
    ("alter the digital item-10 envelope", "signoff/evidence/item10-digital.json", '"passed_count": 10', '"passed_count": 9', ("item10-digital",)),
    ("comment on the CI workflow", CI_WORKFLOW, None, "# altered by test_signoff_gate\n", ()),
]

# Each case replaces the README with a fixture whose guide link is under test.
README_LINK_CASES = [
    ("drop the README link to the guide", "", ITEM10_CHECKS),
    ("hide the README link in a comment", f"<!-- {GUIDE_LINK} -->", ITEM10_CHECKS),
    ("show the README link as inline code", f"`{GUIDE_LINK}`", ITEM10_CHECKS),
    ("leave the README link without a label", "[](REPRODUCE.md)", ITEM10_CHECKS),
    ("use a dot-relative README link", "[Reproduction guide](./REPRODUCE.md)", ()),
]

# Use a YAML 1.2 round trip so quoting and block style cannot change which run value we edit.
# Only this mutation needs the YAML parser. The detection suite still runs with python3.
WORKFLOW_EDIT = """\
import sys
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

path = Path(sys.argv[1])
yaml = YAML()
yaml.preserve_quotes = True
workflow = yaml.load(path)
step = next(step for job in workflow["jobs"].values() for step in job.get("steps", []) if "run" in step)
step["run"] = DoubleQuotedScalarString(step["run"] + sys.argv[2])
yaml.dump(workflow, path)
"""


# Mutations of the `coverage_disclosed` declaration on the analog DRC citation: the coverage field,
# the entry, and whether the entry is dropped from the claim (`missing`) or added to it (`extra`).
COVERAGE_CASES = [
    ("omit a rule-free layer the report states", "layers_in_stream_without_rules", "22/4", "missing"),
    ("claim a skipped rule the report does not state", "rules_skipped", "not.reported.1", "extra"),
]


def run_json(cmd: list[str], cwd: Path) -> tuple[int, dict | None, str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        payload = None
    return proc.returncode, payload, proc.stderr


def klt(cwd: Path, *args: str) -> tuple[int, dict | None, str]:
    return run_json(KLT + list(args), cwd)


def error_message(stderr: str) -> str | None:
    try:
        return json.loads(stderr)["error"]["message"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None


def status_of(payload: dict | None, stderr: str = "") -> str:
    status = (payload or {}).get("status")
    if status:
        return status
    message = error_message(stderr)
    return "refused" if message is None else "refused: " + message


def attest_args(item: int, partition: str) -> list[str]:
    if item == 2:
        return ["--attest", "2", "--input", STREAM]
    return ["--attest", str(item), "--inventory", f"signoff/item{item}-{partition}.inventory.json"]


def t1_rows(report: dict | None) -> dict[tuple[int, str], tuple[str, str | None]]:
    rows = {}
    for row in (report or {}).get("items", []):
        if row.get("tier") == "T1":
            rows[(row["id"], row["partition"])] = (row["status"], row.get("reason"))
    return rows


def drifted(rc: int, payload: dict | None) -> bool:
    return rc == 3 and (payload or {}).get("status") == "drifted" and len((payload or {}).get("drift") or []) > 0


def refused(rc: int, payload: dict | None, stderr: str, path: str) -> bool:
    return rc == 1 and payload is None and error_message(stderr) == f"{MISSING}: {path}"


def attested(rc: int, payload: dict | None, expected: int) -> bool:
    return rc == expected and (payload or {}).get("status") == ("pass" if expected == 0 else "fail")


def check_as_expected(case: Case, rc: int, payload: dict | None, stderr: str) -> bool:
    if case.check_exit == 1:
        return refused(rc, payload, stderr, case.path)
    return case.check_exit == 3 and drifted(rc, payload)


def apply(clone: Path, path: str, replacement: str | bytes | None) -> None:
    target = clone / path
    if replacement is None:
        target.unlink()
    elif path.endswith("synth.json"):
        target.write_text(target.read_text().replace('"instance_count": 221', replacement, 1))
    elif isinstance(replacement, bytes):
        target.write_bytes(target.read_bytes() + replacement)
    elif path == LVS_REFERENCE:
        target.write_text(replacement + target.read_text())
    else:
        target.write_text(target.read_text() + replacement)


def restore(clone: Path) -> None:
    """Restore the index, then the working tree: a case that untracked a file leaves it for `git clean` to delete until the index names it again."""
    subprocess.run(["git", "-C", str(clone), "reset", "--quiet", "HEAD"], check=True)
    subprocess.run(["git", "-C", str(clone), "checkout", "--quiet", "--", "."], check=True)
    subprocess.run(["git", "-C", str(clone), "clean", "-fdq"], check=True)


def sha256_of(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def signoff_bytes(clone: Path) -> dict[str, str]:
    return {str(path.relative_to(clone)): sha256_of(path) for path in sorted((clone / "signoff").rglob("*")) if path.is_file()}


def edit(clone: Path, path: str, anchor: str | None, text: str) -> bool:
    target = clone / path
    body = target.read_text()
    if anchor is None:
        target.write_text(body + text)
        return True
    if body.count(anchor) != 1:
        return False
    target.write_text(body.replace(anchor, text))
    return True


def freshness_script(clone: Path) -> int:
    print(f"\nfreshness script, run in the clone as {' '.join(FRESHNESS_ARGV)}:")
    control = subprocess.run(FRESHNESS_ARGV, cwd=clone, capture_output=True, text=True, check=False)
    met = [("the committed tree passes", control.returncode == 0)]
    print(f"  committed tree: exit {control.returncode} {control.stderr.strip()}")
    for path, anchor, text in FRESHNESS_EDITS:
        applied = edit(clone, path, anchor, text)
        run = subprocess.run(FRESHNESS_ARGV, cwd=clone, capture_output=True, text=True, check=False)
        restore(clone)
        met.append((f"{path} edited is rejected", applied and run.returncode == 1 and LVS_REFERENCE in run.stderr))
        print(f"  {path} edited: edit {'applied' if applied else 'NOT applied: anchor is not unique'}, exit {run.returncode} {run.stderr.strip()}")
    for name, passed in met:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    return sum(passed for _, passed in met)


def mint_refused(clone: Path, gate: str, case: MintCase) -> bool:
    print(f"\nrefused mint, {case.label}: {', '.join(path for path, _, _ in case.edits)} edited, {STREAM} left as committed")
    pinned = json.loads((clone / MANIFEST).read_text())["evidence"]["1.analog"]["content_hash"]
    committed = sha256_of(clone / STREAM)
    if not all(edit(clone, *change) for change in case.edits):
        print("  FAIL an edit's anchor does not occur exactly once in its file")
        restore(clone)
        return False
    for path in case.untracked:
        subprocess.run(["git", "-C", str(clone), "rm", "--cached", "--quiet", "--", path], check=True)

    before = signoff_bytes(clone)
    item1_rc, item1, item1_err = klt(clone, *attest_args(1, "analog"))
    item1_hash = ((item1 or {}).get("manifest_entry") or {}).get("content_hash")
    mint = subprocess.run([gate, "--mint"], cwd=clone, capture_output=True, text=True, check=False)
    after = signoff_bytes(clone)

    named = NOT_REPRODUCED.search(mint.stderr)
    if case.stops_at == "hygiene":
        checks = gate_checks(mint.stdout)
        stopped = (
            "committed repo hygiene evidence no longer verifies" in mint.stderr
            and REPRODUCED not in mint.stdout
            and RECORDS_REGENERATED not in mint.stdout
            and all(
                checks.get(check, {}).get("status") == ("drifted" if check in case.hygiene_drift else "match")
                for check in ("item10-analog", "item10-digital")
            )
        )
    elif case.stops_at == "build":
        stopped = named is not None and named.group(2) == committed and named.group(1) != committed and REPRODUCED not in mint.stdout
    else:
        stopped = named is None and f"{REPRODUCED} ({committed})" in mint.stdout
        if case.stops_at == "repin":
            stopped = stopped and SKIPPED_ENTRY in mint.stderr and RECORDS_REGENERATED not in mint.stdout + mint.stderr
        if case.stops_at == "grade":
            stopped = (
                stopped
                and f"{pinned} -> {item1_hash}" in mint.stdout
                and "block manifest 'kind'" in mint.stderr
                and "(got 'mixed_signal')" in mint.stderr
            )
    changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
    expectations = [
        ("item 1 would re-mint under a moved digest", attested(item1_rc, item1, 0) and item1_hash not in (None, pinned)),
        (f"mint refused at the {case.stops_at} step", mint.returncode == case.mint_exit and stopped),
        ("every signoff file keeps its bytes", len(before) > 0 and not changed),
    ]
    print(f"  fresh item 1   : exit {item1_rc} status={status_of(item1, item1_err)} content_hash={item1_hash} (manifest pins {pinned})")
    print(f"  mint           : exit {mint.returncode} (expected {case.mint_exit}) {named.group(0) if named else 'build comparison ' + ('passed' if REPRODUCED in mint.stdout else 'not reached')}")
    if case.stops_at == "repin":
        print(f"  re-pin         : {SKIPPED_ENTRY if SKIPPED_ENTRY in mint.stderr else 'no skipped entry named'}")
    print(f"  signoff/       : {len(before)} files before, {len(after)} after, changed: {', '.join(changed) or 'none'}")
    for name, passed in expectations:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    restore(clone)
    return all(passed for _, passed in expectations)


def mint_installs(clone: Path, gate: str) -> bool:
    """The refused cases' generator edit, staged: the re-pin moves a pin and nothing else stops the mint."""
    print(f"\nstaged mint, the re-pin moves a pin: {GENERATOR} edited and staged with git add")
    pinned = json.loads((clone / MANIFEST).read_text())["evidence"]["1.analog"]["content_hash"]
    edit(clone, GENERATOR, None, "# altered by test_signoff_gate\n")
    subprocess.run(["git", "-C", str(clone), "add", "--", GENERATOR], check=True)

    before = signoff_bytes(clone)
    item1_rc, item1, item1_err = klt(clone, *attest_args(1, "analog"))
    item1_hash = ((item1 or {}).get("manifest_entry") or {}).get("content_hash")
    mint = subprocess.run([gate, "--mint"], cwd=clone, capture_output=True, text=True, check=False)
    after = signoff_bytes(clone)

    installed = json.loads((clone / REPORT).read_text())
    met = {key for key, (status, _) in t1_rows(installed).items() if status == "met"}
    repinned = json.loads((clone / MANIFEST).read_text())["evidence"]["1.analog"]["content_hash"]
    changed = sorted(path for path in before.keys() & after.keys() if before[path] != after[path])
    expectations = [
        ("item 1 would re-mint under a moved digest", attested(item1_rc, item1, 0) and item1_hash not in (None, pinned)),
        ("mint exits 0 and regenerates the records", mint.returncode == 0 and RECORDS_REGENERATED in mint.stdout),
        ("re-pin names the old and the new pin", f"{pinned} -> {item1_hash}" in mint.stdout),
        ("manifest pins the new digest", repinned == item1_hash),
        ("every cited row met in the installed report", met == CITED and installed.get("t1_met_count") == len(CITED)),
        ("the manifest, the analog envelope and the report alone are replaced", before.keys() == after.keys() and changed == sorted([MANIFEST, ANALOG_ENVELOPE, REPORT])),
    ]
    print(f"  fresh item 1   : exit {item1_rc} status={status_of(item1, item1_err)} content_hash={item1_hash} (manifest pinned {pinned})")
    print(f"  mint           : exit {mint.returncode} (expected 0)")
    print(f"  installed      : 1.analog pin={repinned}, met rows={sorted(met)}")
    print(f"  signoff/       : {len(before)} files before, {len(after)} after, changed: {', '.join(changed) or 'none'}")
    for name, passed in expectations:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    restore(clone)
    return all(passed for _, passed in expectations)


def check_unreadable_repins(clone: Path, gate: str, scratch: Path) -> bool:
    """Replace only the re-pin call's output and require the mint to refuse each result."""
    stand_in = scratch / "stand-in"
    stand_in.mkdir(exist_ok=True)
    response_path = stand_in / "response"
    uvx = stand_in / "uvx"
    uvx.write_text(
        f"""#!/bin/sh
case " $* " in
  *" --repin "*) exec cat "$REPIN_TEST_REPORT" ;;
esac
exec "{shutil.which("uvx")}" "$@"
"""
    )
    uvx.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{stand_in}{os.pathsep}{os.environ['PATH']}",
        "REPIN_TEST_REPORT": str(response_path),
    }
    report = {"manifest": MANIFEST, "changed": [], "changed_count": 0, "skipped": [], "skipped_count": 0}
    malformed_fields = {
        "changed is an object": {"changed": {}},
        "changed is a string": {"changed": ""},
        "skipped is an object": {"skipped": {}},
        "skipped is a string": {"skipped": ""},
        "changed count disagrees": {"changed_count": 1},
        "skipped count disagrees": {"skipped_count": 1},
        "changed count is a float": {"changed_count": 0.0},
        "skipped count is a boolean": {"skipped_count": False},
    }
    responses = {"prose": UNREADABLE_RESULT}
    responses.update({label: json.dumps(report | fields) for label, fields in malformed_fields.items()})

    results = []
    reproduced = f"{REPRODUCED} ({sha256_of(clone / STREAM)})"
    for label, response in responses.items():
        response_path.write_text(response + "\n")
        edit(clone, GENERATOR, None, "# altered by test_signoff_gate\n")
        before = signoff_bytes(clone)
        mint = subprocess.run([gate, "--mint"], cwd=clone, capture_output=True, text=True, check=False, env=env)
        after = signoff_bytes(clone)
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        print(f"\nrefused mint, unreadable re-pin result ({label}): exit {mint.returncode} (expected 1)")
        print(f"  signoff/       : {len(before)} files before, {len(after)} after, changed: {', '.join(changed) or 'none'}")
        results.append(report_verdict([
            ("mint refuses the unreadable re-pin report", mint.returncode == 1 and UNREADABLE_REPIN in mint.stderr),
            ("no records regenerated line", RECORDS_REGENERATED not in mint.stdout + mint.stderr),
            ("the build comparison passed first", reproduced in mint.stdout),
            ("every signoff file keeps its bytes", len(before) > 0 and not changed),
        ]))
        restore(clone)
    return all(results)


def gate_checks(stdout: str) -> dict[str, dict]:
    """Index the gate's JSON check summaries among its human-readable output."""
    checks = {}
    for line in stdout.splitlines():
        try:
            result = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(result, dict) and "check" in result:
            checks[result["check"]] = result
    return checks


def records_untouched(clone: Path, *more: str) -> bool:
    status = subprocess.run(
        ["git", "-C", str(clone), "status", "--porcelain", "--", "signoff/evidence", REPORT, *more],
        capture_output=True,
        text=True,
        check=True,
    )
    return status.stdout.strip() == ""


def report_verdict(cases: list[tuple[str, bool]]) -> bool:
    for name, passed in cases:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    ok = all(passed for _, passed in cases)
    print(f"  {'detected' if ok else 'NOT DETECTED'}")
    return ok


def check_coverage(clone: Path, gate: str, drc_report: str) -> int:
    detected = 0
    manifest_path = clone / MANIFEST
    committed = manifest_path.read_text()
    for label, field, name, how in COVERAGE_CASES:
        manifest = json.loads(committed)
        declared = manifest["evidence"][DRC_ENTRY]["coverage_disclosed"][field]
        if how == "missing":
            declared.remove(name)
        else:
            declared.append(name)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

        rc, report, _ = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
        fresh = (report or {}).get("fresh") or {}
        rows = t1_rows(fresh)
        analog = (3, "analog")
        row = next((r for r in fresh.get("items", []) if (r["id"], r["partition"]) == analog), {})
        undisclosed = row.get("detail", {}).get("coverage_undisclosed")
        want = {field: {"missing": [name] if how == "missing" else [], "extra": [name] if how == "extra" else []}}
        verify = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False)
        tier_check = gate_checks(verify.stdout).get("tier-report", {})
        print(f"\n{label}: {DRC_ENTRY} coverage_undisclosed={undisclosed}")
        detected += report_verdict([
            ("manifest detects coverage drift", drifted(rc, report) and rows.get(analog) == ("unmet", "coverage_undisclosed")),
            ("names the entry and nothing else", undisclosed == want),
            ("other cited rows still met", all(rows.get(key) == ("met", None) for key in CITED - {analog})),
            ("digital DRC still uncited", rows.get((3, "digital")) == ("unmet", "no_evidence")),
            ("gate fails at the tier report", verify.returncode != 0 and tier_check.get("status") == "drifted"),
            ("records untouched", records_untouched(clone, drc_report)),
        ])
        restore(clone)
    return detected


def hygiene_result(clone: Path, gate: str, label: str, drifts: tuple[str, ...], applied: bool = True) -> bool:
    run = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False)
    checks = gate_checks(run.stdout)
    print(f"\n{label}: gate exit {run.returncode}")
    expectations = [
        ("edit applied", applied),
        ("gate fails" if drifts else "gate passes", (run.returncode != 0) == bool(drifts)),
    ]
    for check in ITEM10_CHECKS:
        expected = "drifted" if check in drifts else "match"
        expectations.append((f"{check} {expected}", checks.get(check, {}).get("status") == expected))
    return report_verdict(expectations)


def check_hygiene(clone: Path, gate: str) -> tuple[int, int]:
    results = []
    for label, path, anchor, text, drifts in HYGIENE_CASES:
        results.append(hygiene_result(clone, gate, label, drifts, edit(clone, path, anchor, text)))
        restore(clone)

    readme = clone / README
    for label, link, drifts in README_LINK_CASES:
        readme.write_text(f"{README_FIXTURE}{link}\n", encoding="utf-8")
        results.append(hygiene_result(clone, gate, label, drifts))

    restore(clone)
    # Exercise the real README with a second visible link and updated status copy.
    original = readme.read_text(encoding="utf-8")
    readme.write_text(f"{GUIDE_LINK}\n\n{original}\n\nDesign status updated.\n", encoding="utf-8")
    results.append(hygiene_result(clone, gate, "add a guide link and status text to the repository README", ()))
    restore(clone)

    workflow_edit = [
        "uv", "run", "--no-project", "--with", "ruamel.yaml==0.18.16",
        "python3", "-c", WORKFLOW_EDIT, CI_WORKFLOW,
    ]
    workflow = clone / CI_WORKFLOW
    subprocess.run([*workflow_edit, ""], cwd=clone, check=True)
    results.append(hygiene_result(clone, gate, "quote a CI step's command", ()))
    quoted = workflow.read_bytes()
    subprocess.run([*workflow_edit, "\nexit 99"], cwd=clone, check=True)
    results.append(hygiene_result(clone, gate, "change the quoted CI step's command", ITEM10_CHECKS, workflow.read_bytes() != quoted))
    restore(clone)
    return sum(results), len(results)


def check_hygiene_citations(clone: Path, gate: str) -> bool:
    manifest_path = clone / MANIFEST
    original = manifest_path.read_text()
    results = []
    for partition, other in (("analog", "digital"), ("digital", "analog")):
        manifest = json.loads(original)
        evidence = manifest["evidence"]
        row = f"10.{partition}"
        expected = evidence[row]["file"]
        evidence[row]["file"] = evidence[f"10.{other}"]["file"]
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        before = signoff_bytes(clone)
        for args in (["verify"], ["--mint"], ["--mint", "--hygiene"]):
            run = subprocess.run([gate, *args], cwd=clone, capture_output=True, text=True)
            results.append((
                f"{' '.join(args)} rejects the wrong {row} citation and preserves signoff/",
                run.returncode == 1 and f"{row} must cite {expected}" in run.stderr and signoff_bytes(clone) == before,
            ))
        restore(clone)
    return report_verdict(results)


def check_gate_usage(clone: Path, gate: str) -> bool:
    # Only the shell is available. Invalid arguments must fail before tool setup.
    bash = shutil.which("bash")
    env = {**os.environ, "PATH": ""}
    before = signoff_bytes(clone)
    results = []
    for args in (["--mint", "--hygiene", "--dry-run"], ["verify", "--hygiene"], ["--mint", ""], [""]):
        run = subprocess.run([bash, gate, *args], cwd=clone, env=env, capture_output=True, text=True)
        results.append((
            f"{args!r} is rejected with usage before any records are written",
            run.returncode == 2 and run.stderr.startswith("usage:") and signoff_bytes(clone) == before,
        ))
    return report_verdict(results)


def check_deck_drift(clone: Path, gate: str, drc_report: str) -> bool:
    path = clone / drc_report
    report = json.loads(path.read_text())
    report["provenance"]["deck"]["content_hash"] = "sha256:" + "0" * 64
    path.write_text(json.dumps(report) + "\n")
    before = signoff_bytes(clone)
    expectations = []
    for mode in ("verify", "--mint"):
        proc = subprocess.run([gate, mode], cwd=clone, capture_output=True, text=True, check=False)
        drc = gate_checks(proc.stdout).get("drc-report", {})
        expectations.append((
            f"{mode} refuses DRC deck drift",
            proc.returncode != 0 and drc.get("status") == "drifted" and drc.get("moved") == ["provenance.deck.content_hash"],
        ))
        expectations.append((f"{mode} preserves the signoff files", signoff_bytes(clone) == before))
    restore(clone)
    print("\nalter the deck hash in the cited DRC report")
    return report_verdict(expectations)


def main() -> int:
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    detected = 0
    with tempfile.TemporaryDirectory() as scratch:
        clone = Path(scratch) / "repo"
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(ROOT), str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "checkout", "--quiet", "--detach", head], check=True)
        gate = str(clone / "signoff" / "run_signoff.sh")

        baseline = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False)
        analog = gate_checks(baseline.stdout).get("item1-analog", {})
        freshness_runs = analog.get("skipped") == 0
        hygiene_skips = [gate_checks(baseline.stdout).get(f"item10-{p}", {}).get("skipped") for p in ("analog", "digital")]
        print(f"clean checkout {head[:12]}: run_signoff.sh exit {baseline.returncode}, item1-analog skipped={analog.get('skipped')}")
        if baseline.returncode != 0:
            print(baseline.stdout[-2000:] + baseline.stderr[-2000:])
            return 1

        if hygiene_skips != [1, 1]:
            print(f"  FAIL expected the CI-run check alone to be listed as skipped per item-10 check, got {hygiene_skips}")
            return 1
        freshness_met = freshness_script(clone)
        entry = json.loads((clone / MANIFEST).read_text())["evidence"][DRC_ENTRY]
        _, graded, _ = klt(clone, "--manifest", MANIFEST)
        rows = t1_rows(graded)
        met = {key for key, (status, _) in rows.items() if status == "met"}
        print(f"baseline met rows: {sorted(met)}, digital DRC: {rows.get((3, 'digital'))}")
        if not (
            met == CITED and (graded or {}).get("t1_met_count") == len(CITED)
            and rows.get((3, "digital")) == ("unmet", "no_evidence")
            and isinstance(entry.get("coverage_disclosed"), dict)
        ):
            print("  FAIL expected seven cited rows with analog DRC coverage disclosed and digital DRC uncited")
            return 1
        drc_report = entry["file"]

        for case in CASES:
            key = (case.item, case.partition)
            envelope = f"signoff/evidence/item{case.item}-{case.partition}.json"
            args = attest_args(case.item, case.partition)
            apply(clone, case.path, case.replacement)

            attest_rc, attest, attest_err = klt(clone, *args, "--check", envelope)
            report_rc, report, _ = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
            gate_run = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False)
            gate_rc = gate_run.returncode
            fresh_report = (report or {}).get("fresh") or {}
            rows = t1_rows(fresh_report)
            others = CITED - {key}
            expectations = [
                ("attest --check", check_as_expected(case, attest_rc, attest, attest_err)),
                (
                    "manifest --check",
                    report_rc == 3
                    and (report or {}).get("status") == "drifted"
                    and rows.get(key, ("", None))[0] == "unmet"
                    and rows.get(key, ("", None))[1] in ("stale_evidence", "unverifiable_provenance")
                    and all(rows.get(other) == ("met", None) for other in others)
                    and rows.get((2, "digital")) == ("unmet", "no_evidence"),
                ),
                ("gate fails", gate_rc != 0),
                ("records untouched", records_untouched(clone, drc_report)),
            ]
            print(f"\n{case.label}: {case.path}")
            if case.fresh_exit is not None:
                fresh_rc, fresh, fresh_err = klt(clone, *args)
                fresh_ok = (
                    refused(fresh_rc, fresh, fresh_err, case.path)
                    if case.fresh_exit == 1
                    else attested(fresh_rc, fresh, case.fresh_exit)
                )
                expectations.append(("fresh attest", fresh_ok))
                print(f"  fresh attest   : exit {fresh_rc} (expected {case.fresh_exit}) status={status_of(fresh, fresh_err)}")
            if case.lvs_check is not None:
                lvs_exit, finding = case.lvs_check
                print(gate_run.stdout + gate_run.stderr)
                expectations.append(("manifest still credits analog LVS", rows.get((4, "analog")) == ("met", None)))
                expectations.append((f"gate detects LVS drift: exit {lvs_exit}, {finding}", gate_rc == lvs_exit and finding in gate_run.stdout))
            if case.path == STREAM:
                drc_rc, drc, _ = run_json(KLT_DRC_CHECK + [drc_report], clone)
                moved = [c["field"] for c in (drc or {}).get("checks", []) if not c["match"]]
                drc_check = gate_checks(gate_run.stdout).get("drc-report", {})
                expected = ["provenance.input.content_hash"]
                expectations.extend([
                    ("drc --check reports stream drift", drc_rc == 3 and (drc or {}).get("status") == "drifted" and moved == expected),
                    ("gate reports DRC stream drift", drc_check.get("status") == "drifted" and drc_check.get("moved") == expected),
                ])
                if case.replacement is not None:
                    row = next(r for r in fresh_report["items"] if r["id"] == 3 and r["partition"] == "analog")
                    expectations.append(("grader flags the changed DRC input", row["citation"].get("input_verified") is False))
            ok = all(passed for _, passed in expectations)
            detected += ok
            print(f"  attest --check : exit {attest_rc} (expected {case.check_exit}) status={status_of(attest, attest_err)} fresh_status={(attest or {}).get('fresh_status')}")
            print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item1[analog]={rows.get((1, 'analog'))} item1[digital]={rows.get((1, 'digital'))} item2[analog]={rows.get((2, 'analog'))} item2[digital]={rows.get((2, 'digital'))} item4[analog]={rows.get((4, 'analog'))}")
            print(f"  gate           : exit {gate_rc}")
            for name, passed in expectations:
                print(f"  {'PASS' if passed else 'FAIL'} {name}")
            print(f"  {'detected' if ok else 'NOT DETECTED'}")
            restore(clone)

        detected += check_coverage(clone, gate, drc_report)
        detected += check_deck_drift(clone, gate, drc_report)
        hygiene, hygiene_total = check_hygiene(clone, gate)
        citations_ok = check_hygiene_citations(clone, gate)
        usage_ok = check_gate_usage(clone, gate)
        contained = sum(mint_refused(clone, gate, case) for case in MINT_CASES)
        installed = mint_installs(clone, gate)
        unreadable = check_unreadable_repins(clone, gate, Path(scratch))

    total = len(CASES) + len(COVERAGE_CASES) + 1
    print(f"\n{detected}/{total} mutations detected")
    print(f"{hygiene}/{hygiene_total} item-10 expectations met")
    print(f"{contained}/{len(MINT_CASES)} refused mints left signoff/ unchanged")
    print(f"analog item 1 freshness check runs under the ordinary gate: {'PASS' if freshness_runs else 'FAIL'} (skipped={analog.get('skipped')})")
    print(f"{freshness_met}/{1 + len(FRESHNESS_EDITS)} freshness script expectations met")
    print(f"staged mint installed the records: {'yes' if installed else 'NO'}")
    print(f"unreadable re-pin results refused the mint: {'yes' if unreadable else 'NO'}")
    return (
        0
        if detected == total
        and hygiene == hygiene_total
        and citations_ok
        and usage_ok
        and contained == len(MINT_CASES)
        and freshness_runs
        and freshness_met == 1 + len(FRESHNESS_EDITS)
        and installed
        and unreadable
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
