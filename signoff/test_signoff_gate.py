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
KLT = ["uvx", "--from", json.loads((ROOT / "layout" / "toolchain.json").read_text())["klt_install"], "klt", "signoff", "--format", "json"]
MANIFEST = "signoff/block-manifest.json"
REPORT = "signoff/tier-report.json"
LVS_REFERENCE = "layout/build/current_adc_macro.spice"

CASES = [
    ("remove source", "analog", "design/vendor/comparator.spice", None, 3),
    ("remove source", "digital", "rtl/current_adc_ctrl.sv", None, 3),
    ("alter source", "analog", "design/current_adc_macro.spice", "* altered by test_signoff_gate\n", 3),
    ("alter source", "digital", "rtl/current_adc_ctrl.sv", "// altered by test_signoff_gate\n", 3),
    ("alter reference header", "analog", LVS_REFERENCE, "* altered by test_signoff_gate\n", 3),
    ("alter derived", "digital", "flow/reports/synth.json", '"instance_count": 220', 0),
]


def klt(cwd: Path, *args: str) -> tuple[int, dict | None]:
    proc = subprocess.run(KLT + list(args), cwd=cwd, capture_output=True, text=True, check=False)
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        payload = None
    return proc.returncode, payload


def item_rows(report: dict | None, item: int) -> dict[str, tuple[str, str | None]]:
    rows = {}
    for row in (report or {}).get("items", []):
        if row.get("id") == item and row.get("tier") == "T1":
            rows[row["partition"]] = (row["status"], row.get("reason"))
    return rows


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
            untouched = subprocess.run(
                ["git", "-C", str(clone), "status", "--porcelain", "--", "signoff/evidence", REPORT],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            expectations.append(("records untouched", untouched == ""))
            ok = all(passed for _, passed in expectations)
            detected += ok
            print(f"  attest --check : exit {attest_rc} status={(attest or {}).get('status')} fresh_status={(attest or {}).get('fresh_status')}")
            print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item1[analog]={rows.get('analog')} item1[digital]={rows.get('digital')}")
            print(f"  fresh attest   : exit {fresh_rc} (expected {fresh_exit}) status={(fresh or {}).get('status')}")
            for name, passed in expectations:
                print(f"  {'PASS' if passed else 'FAIL'} {name}")
            print(f"  {'detected' if ok else 'NOT DETECTED'}")
            restore(clone)

    print(f"\n{detected}/{len(CASES)} mutations detected")
    return 0 if detected == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
