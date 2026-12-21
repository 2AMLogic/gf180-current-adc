#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detection test for the T1-baseline gate: a bound source removed, or a derived artifact altered, must turn the committed records stale.

Clones the committed HEAD of this repository into a scratch directory (the working tree is never
mutated), confirms `signoff/run_signoff.sh` passes there, then for each mutation applies it in
the clone and runs three checks through the pinned klt:

- `--attest 1 --inventory <partition> --check <envelope>`: the committed attestation must report
  drift (exit 3, a non-empty `drift[]`). Its `fresh_status` is `fail` when a re-run check fails and
  `pass` when only hashed bytes moved, since under `--check` the analog regeneration check is
  `local_only` and carried, not re-run;
- `--manifest signoff/block-manifest.json --check signoff/tier-report.json`: the committed tier
  report must report drift (exit 3), that partition's item 1 `unmet`, and the other partition's
  item 1 still `met`, which is the two partitions being tracked separately;
- `--attest 1 --inventory <partition>` with no `-o` (a fresh attestation, nothing written): its
  exit is 3 when the mutation breaks a presence or freshness check, and 0 when it only changes
  bytes the freshness check does not read -- there the committed content-hash pin is what detects
  the change, which the first two checks show.

Then, in the same clone, the analog item 3 (DRC clean) citation `3.analog`:

- at the committed HEAD a fresh grade must read item 3 `met` on the analog partition and `unmet` /
  `no_evidence` on the digital one, with a `coverage_disclosed` declaration on the citation;
- a declaration that drops one entry the cited report states (the rule-free layer `22/4`), or that
  claims one the report does not state, must grade analog item 3 `unmet` / `coverage_undisclosed`
  naming exactly that entry, leave item 1 and the digital item 3 row as they were, and fail the gate
  at the tier report;
- a changed GDS must fail the gate at `klt drc --check` on the stream hash. The manifest grader
  alone keeps the row `met` there and only turns the citation's `input_verified` false, so the test
  records that boundary rather than a verdict the grader does not give.

Exit 0 only when every case meets every expectation.
For the SPICE header edit, the ordinary gate must identify LVS reference drift
even though the manifest grader still credits analog item 4.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KLT_INSTALL = json.loads((ROOT / "layout" / "toolchain.json").read_text())["klt_install"]
KLT = ["uvx", "--from", KLT_INSTALL, "klt", "signoff", "--format", "json"]
KLT_DRC_CHECK = ["uvx", "--from", KLT_INSTALL, "klt", "drc", "--format", "json", "--check"]
MANIFEST = "signoff/block-manifest.json"
REPORT = "signoff/tier-report.json"
DRC_ENTRY = "3.analog"
GDS = "layout/build/current_adc_macro.gds"
LVS_REFERENCE = "layout/build/current_adc_macro.spice"

CASES = [
    ("remove source", "analog", "design/vendor/comparator.spice", None, 3),
    ("remove source", "digital", "rtl/current_adc_ctrl.sv", None, 3),
    ("alter source", "analog", "design/current_adc_macro.spice", "* altered by test_signoff_gate\n", 3),
    ("alter source", "digital", "rtl/current_adc_ctrl.sv", "// altered by test_signoff_gate\n", 3),
    ("alter reference header", "analog", LVS_REFERENCE, "* altered by test_signoff_gate\n", 3),
    ("alter derived", "digital", "flow/reports/synth.json", '"instance_count": 220', 0),
]

# Mutations of the `coverage_disclosed` declaration on the analog DRC citation: the coverage field,
# the entry, and whether the entry is dropped from the claim (`missing`) or added to it (`extra`).
COVERAGE_CASES = [
    ("omit a rule-free layer the report states", "layers_in_stream_without_rules", "22/4", "missing"),
    ("claim a skipped rule the report does not state", "rules_skipped", "not.reported.1", "extra"),
]


def run_json(cmd: list[str], cwd: Path) -> tuple[int, dict | None]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        payload = None
    return proc.returncode, payload


def klt(cwd: Path, *args: str) -> tuple[int, dict | None]:
    return run_json(KLT + list(args), cwd)


def item_rows(report: dict | None, item: int) -> dict[str, tuple[str, str | None]]:
    rows = {}
    for row in (report or {}).get("items", []):
        if row.get("id") == item and row.get("tier") == "T1":
            rows[row["partition"]] = (row["status"], row.get("reason"))
    return rows


def run_gate(clone: Path) -> tuple[int, dict[str, dict]]:
    """Run the gate in the clone: its exit status and the one-line JSON result of each check it reached."""
    proc = subprocess.run([str(clone / "signoff" / "run_signoff.sh")], cwd=clone, capture_output=True, text=True, check=False)
    checks = {}
    for line in proc.stdout.splitlines():
        try:
            result = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(result, dict) and "check" in result:
            checks[result["check"]] = result
    return proc.returncode, checks


def records_untouched(clone: Path, *more: str) -> bool:
    status = subprocess.run(
        ["git", "-C", str(clone), "status", "--porcelain", "--", "signoff/evidence", REPORT, *more],
        capture_output=True,
        text=True,
        check=True,
    )
    return status.stdout.strip() == ""


def apply(clone: Path, path: str, replacement: str | None) -> None:
    target = clone / path
    if replacement is None:
        target.unlink()
    elif path.endswith("synth.json"):
        target.write_text(target.read_text().replace('"instance_count": 221', replacement, 1))
    elif path == LVS_REFERENCE:
        target.write_text(replacement + target.read_text())
    else:
        target.write_text(target.read_text() + replacement)


def restore(clone: Path) -> None:
    subprocess.run(["git", "-C", str(clone), "checkout", "--quiet", "--", "."], check=True)
    subprocess.run(["git", "-C", str(clone), "clean", "-fdq"], check=True)


def report_verdict(cases: list[tuple[str, bool]]) -> bool:
    for name, passed in cases:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    ok = all(passed for _, passed in cases)
    print(f"  {'detected' if ok else 'NOT DETECTED'}")
    return ok


def item3_cases(clone: Path) -> tuple[int, int]:
    """The analog DRC citation: (mutations that met every expectation, mutations there are)."""
    total = len(COVERAGE_CASES) + 1
    manifest_path = clone / MANIFEST
    committed = manifest_path.read_text()
    entry = json.loads(committed).get("evidence", {}).get(DRC_ENTRY)
    entry = entry if isinstance(entry, dict) else {}
    _, graded = klt(clone, "--manifest", MANIFEST)
    rows = item_rows(graded, 3)
    cited = isinstance(entry.get("coverage_disclosed"), dict) and "file" in entry
    print(f"\nitem 3 at the committed HEAD: analog={rows.get('analog')} digital={rows.get('digital')} {DRC_ENTRY} cited with a declaration={cited}")
    if not cited or rows.get("analog") != ("met", None) or rows.get("digital") != ("unmet", "no_evidence"):
        print(f"  FAIL {DRC_ENTRY} must cite a DRC report with a coverage_disclosed declaration and grade met, the digital row unmet / no_evidence")
        return 0, total
    drc_report = entry["file"]
    detected = 0

    for label, field, name, how in COVERAGE_CASES:
        manifest = json.loads(committed)
        declared = manifest["evidence"][DRC_ENTRY]["coverage_disclosed"].setdefault(field, [])
        applied = (name in declared) if how == "missing" else (name not in declared)
        if how == "missing" and name in declared:
            declared.remove(name)
        elif how == "extra":
            declared.append(name)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

        report_rc, report = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
        fresh = (report or {}).get("fresh")
        row = next((r for r in (fresh or {}).get("items", []) if r.get("id") == 3 and r.get("partition") == "analog"), {})
        undisclosed = (row.get("detail") or {}).get("coverage_undisclosed")
        want = {field: {"missing": [name] if how == "missing" else [], "extra": [name] if how == "extra" else []}}
        gate_rc, gate = run_gate(clone)
        print(f"\n{label}: {DRC_ENTRY} coverage_disclosed.{field} {'without' if how == 'missing' else 'with'} {name}")
        print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item3={item_rows(fresh, 3)} item1={item_rows(fresh, 1)}")
        print(f"  coverage_undisclosed: {undisclosed}")
        print(f"  gate            : exit {gate_rc} tier-report={(gate.get('tier-report') or {}).get('status')}")
        detected += report_verdict(
            [
                ("declaration mutated", applied),
                (
                    "manifest --check",
                    report_rc == 3 and (report or {}).get("status") == "drifted" and item_rows(fresh, 3).get("analog") == ("unmet", "coverage_undisclosed"),
                ),
                ("names the entry and nothing else", undisclosed == want),
                (
                    "other rows unmoved",
                    item_rows(fresh, 3).get("digital") == ("unmet", "no_evidence") and item_rows(fresh, 1) == {"analog": ("met", None), "digital": ("met", None)},
                ),
                ("gate fails at the tier report", gate_rc != 0 and (gate.get("tier-report") or {}).get("status") == "drifted"),
                ("records untouched", records_untouched(clone, drc_report)),
            ]
        )
        restore(clone)

    with (clone / GDS).open("ab") as stream:
        stream.write(b"\0")
    drc_rc, drc = run_json(KLT_DRC_CHECK + [drc_report], clone)
    moved = [check.get("field") for check in (drc or {}).get("checks", []) if not check.get("match")]
    report_rc, report = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
    fresh = (report or {}).get("fresh")
    row = next((r for r in (fresh or {}).get("items", []) if r.get("id") == 3 and r.get("partition") == "analog"), {})
    input_verified = (row.get("citation") or {}).get("input_verified")
    gate_rc, gate = run_gate(clone)
    print(f"\nalter the stream: {GDS}")
    print(f"  drc --check     : exit {drc_rc} status={(drc or {}).get('status')} moved={moved}")
    print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item3[analog]={item_rows(fresh, 3).get('analog')} input_verified={input_verified}")
    print(f"  gate            : exit {gate_rc} drc-report={(gate.get('drc-report') or {}).get('status')}")
    detected += report_verdict(
        [
            ("drc --check", drc_rc == 3 and (drc or {}).get("status") == "drifted" and moved == ["provenance.input.content_hash"]),
            ("gate fails at the DRC report", gate_rc != 0 and (gate.get("drc-report") or {}).get("status") == "drifted"),
            # The boundary: the grader reports the changed stream and keeps the row met.
            (
                "manifest --check reports it, row stays met",
                report_rc == 3 and (report or {}).get("status") == "drifted" and item_rows(fresh, 3).get("analog") == ("met", None) and input_verified is False,
            ),
            ("records untouched", records_untouched(clone, drc_report)),
        ]
    )
    restore(clone)
    return detected, total


def main() -> int:
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    detected = 0
    with tempfile.TemporaryDirectory() as scratch:
        clone = Path(scratch) / "repo"
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", str(ROOT), str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "checkout", "--quiet", "--detach", head], check=True)

        baseline = subprocess.run(
            [str(clone / "signoff" / "run_signoff.sh")], cwd=clone, capture_output=True, text=True, check=False
        )
        print(f"clean checkout {head[:12]}: run_signoff.sh exit {baseline.returncode}")
        if baseline.returncode != 0:
            print(baseline.stdout[-2000:] + baseline.stderr[-2000:])
            return 1

        for label, partition, path, replacement, fresh_exit in CASES:
            inventory = f"signoff/item1-{partition}.inventory.json"
            envelope = f"signoff/evidence/item1-{partition}.json"
            apply(clone, path, replacement)

            attest_rc, attest = klt(clone, "--attest", "1", "--inventory", inventory, "--check", envelope)
            report_rc, report = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
            fresh_rc, fresh = klt(clone, "--attest", "1", "--inventory", inventory)

            fresh_report = report.get("fresh") if report else None
            rows = item_rows(fresh_report, 1)
            other = "digital" if partition == "analog" else "analog"
            expectations = [
                ("attest --check", attest_rc == 3 and (attest or {}).get("status") == "drifted" and len((attest or {}).get("drift") or []) > 0),
                (
                    "manifest --check",
                    report_rc == 3
                    and (report or {}).get("status") == "drifted"
                    and rows.get(partition, ("", None))[0] == "unmet"
                    and rows.get(partition, ("", None))[1] in ("stale_evidence", "unverifiable_provenance")
                    and rows.get(other) == ("met", None),
                ),
                ("fresh attest", fresh_rc == fresh_exit and (fresh or {}).get("status") == ("pass" if fresh_exit == 0 else "fail")),
            ]
            print(f"\n{label}: {path}")
            if path == LVS_REFERENCE:
                gate = subprocess.run(["signoff/run_signoff.sh"], cwd=clone, capture_output=True, text=True, check=False)
                print(gate.stdout + gate.stderr)
                reference_drift = "[DRIFTED] environment.reference_sha256" in gate.stdout
                analog_lvs = item_rows(fresh_report, 4).get("analog")
                expectations.append(("manifest still credits analog LVS", analog_lvs == ("met", None)))
                expectations.append(("gate detects LVS reference drift", gate.returncode == 3 and reference_drift))
            expectations.append(("records untouched", records_untouched(clone)))
            ok = all(passed for _, passed in expectations)
            detected += ok
            print(f"  attest --check : exit {attest_rc} status={(attest or {}).get('status')} fresh_status={(attest or {}).get('fresh_status')}")
            print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item1[analog]={rows.get('analog')} item1[digital]={rows.get('digital')}")
            print(f"  fresh attest   : exit {fresh_rc} (expected {fresh_exit}) status={(fresh or {}).get('status')}")
            for name, passed in expectations:
                print(f"  {'PASS' if passed else 'FAIL'} {name}")
            print(f"  {'detected' if ok else 'NOT DETECTED'}")
            restore(clone)

        item3_detected, item3_total = item3_cases(clone)

    total = len(CASES) + item3_total
    print(f"\n{detected + item3_detected}/{total} mutations detected")
    return 0 if detected + item3_detected == total else 1


if __name__ == "__main__":
    sys.exit(main())
