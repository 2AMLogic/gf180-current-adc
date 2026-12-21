#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detection test for the T1-baseline gate: a bound source removed, or a derived artifact or the bound layout stream altered, must turn the committed records stale.

Clones the committed HEAD of this repository into a scratch directory (the working tree is never
mutated), confirms `signoff/run_signoff.sh` passes there, then for each mutation applies it in
the clone and runs four checks through the pinned klt:

- `--attest <item> ... --check <envelope>`: the committed attestation must report drift (exit 3,
  a non-empty `drift[]`). Its `fresh_status` is `fail` when a re-run check fails and `pass` when
  only hashed bytes moved, since under `--check` the analog regeneration check is `local_only`
  and carried, not re-run. A removed item-2 stream is refused before any check runs: exit 1, no
  result, `stream not found` on stderr;
- `--manifest signoff/block-manifest.json --check signoff/tier-report.json`: the committed tier
  report must report drift (exit 3), the mutated row `unmet` (`stale_evidence` or
  `unverifiable_provenance`), every other cited row still `met`, and the uncited digital layout
  row still `unmet` / `no_evidence`, which is the rows being tracked separately;
- `--attest <item> ...` with no `-o` (a fresh attestation, nothing written): its exit is 3 when
  the mutation breaks a presence or freshness check, 1 when the stream it attests is gone, and 0
  when it only changes bytes the checks do not read -- there the committed content-hash pin is
  what detects the change, which the first two checks show;
- `signoff/run_signoff.sh`: the gate itself must exit non-zero.

Exit 0 only when every case meets every expectation.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
KLT = ["uvx", "--from", json.loads((ROOT / "layout" / "toolchain.json").read_text())["klt_install"], "klt", "signoff", "--format", "json"]
MANIFEST = "signoff/block-manifest.json"
REPORT = "signoff/tier-report.json"
STREAM = "layout/build/current_adc_macro.gds"
CITED = {(1, "analog"), (1, "digital"), (2, "analog")}
MISSING = "stream not found"


class Case(NamedTuple):
    label: str
    item: int
    partition: str
    path: str
    replacement: str | bytes | None
    check_exit: int
    fresh_exit: int


CASES = [
    Case("remove source", 1, "analog", "design/vendor/comparator.spice", None, 3, 3),
    Case("remove source", 1, "digital", "rtl/current_adc_ctrl.sv", None, 3, 3),
    Case("alter source", 1, "analog", "design/current_adc_macro.spice", "* altered by test_signoff_gate\n", 3, 3),
    Case("alter source", 1, "digital", "rtl/current_adc_ctrl.sv", "// altered by test_signoff_gate\n", 3, 3),
    Case("alter derived", 1, "analog", "layout/build/current_adc_macro.spice", "* altered by test_signoff_gate\n", 3, 3),
    Case("alter derived", 1, "digital", "flow/reports/synth.json", '"instance_count": 220', 3, 0),
    Case("alter stream", 2, "analog", STREAM, b"\n* altered by test_signoff_gate\n", 3, 0),
    Case("remove stream", 2, "analog", STREAM, None, 1, 1),
]


def klt(cwd: Path, *args: str) -> tuple[int, dict | None, str]:
    proc = subprocess.run(KLT + list(args), cwd=cwd, capture_output=True, text=True, check=False)
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        payload = None
    return proc.returncode, payload, proc.stderr


def status_of(payload: dict | None, stderr: str = "") -> str:
    status = (payload or {}).get("status")
    if status:
        return status
    try:
        return "refused: " + json.loads(stderr)["error"]["message"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return "refused"


def attest_args(item: int, partition: str) -> list[str]:
    if item == 2:
        return ["--attest", "2", "--input", STREAM]
    return ["--attest", "1", "--inventory", f"signoff/item1-{partition}.inventory.json"]


def t1_rows(report: dict | None) -> dict[tuple[int, str], tuple[str, str | None]]:
    rows = {}
    for row in (report or {}).get("items", []):
        if row.get("tier") == "T1":
            rows[(row["id"], row["partition"])] = (row["status"], row.get("reason"))
    return rows


def drifted(rc: int, payload: dict | None) -> bool:
    return rc == 3 and (payload or {}).get("status") == "drifted" and len((payload or {}).get("drift") or []) > 0


def refused(rc: int, payload: dict | None, stderr: str) -> bool:
    return rc == 1 and payload is None and MISSING in stderr


def attested(rc: int, payload: dict | None, expected: int) -> bool:
    return rc == expected and (payload or {}).get("status") == ("pass" if expected == 0 else "fail")


def apply(clone: Path, path: str, replacement: str | bytes | None) -> None:
    target = clone / path
    if replacement is None:
        target.unlink()
    elif path.endswith("synth.json"):
        target.write_text(target.read_text().replace('"instance_count": 221', replacement, 1))
    elif isinstance(replacement, bytes):
        target.write_bytes(target.read_bytes() + replacement)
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
        gate = str(clone / "signoff" / "run_signoff.sh")

        baseline = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False)
        print(f"clean checkout {head[:12]}: run_signoff.sh exit {baseline.returncode}")
        if baseline.returncode != 0:
            print(baseline.stdout[-2000:] + baseline.stderr[-2000:])
            return 1

        for case in CASES:
            key = (case.item, case.partition)
            envelope = f"signoff/evidence/item{case.item}-{case.partition}.json"
            args = attest_args(case.item, case.partition)
            apply(clone, case.path, case.replacement)

            attest_rc, attest, attest_err = klt(clone, *args, "--check", envelope)
            report_rc, report, _ = klt(clone, "--manifest", MANIFEST, "--check", REPORT)
            fresh_rc, fresh, fresh_err = klt(clone, *args)
            gate_rc = subprocess.run([gate], cwd=clone, capture_output=True, text=True, check=False).returncode
            untouched = subprocess.run(
                ["git", "-C", str(clone), "status", "--porcelain", "--", "signoff/evidence", REPORT],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()

            rows = t1_rows(report.get("fresh") if report else None)
            others = CITED - {key}
            expectations = [
                ("attest --check", drifted(attest_rc, attest) or refused(attest_rc, attest, attest_err)),
                (
                    "manifest --check",
                    report_rc == 3
                    and (report or {}).get("status") == "drifted"
                    and rows.get(key, ("", None))[0] == "unmet"
                    and rows.get(key, ("", None))[1] in ("stale_evidence", "unverifiable_provenance")
                    and all(rows.get(other) == ("met", None) for other in others)
                    and rows.get((2, "digital")) == ("unmet", "no_evidence"),
                ),
                ("fresh attest", attested(fresh_rc, fresh, case.fresh_exit) or refused(fresh_rc, fresh, fresh_err)),
                ("gate fails", gate_rc != 0),
                ("records untouched", untouched == ""),
            ]
            ok = all(passed for _, passed in expectations)
            detected += ok
            print(f"\n{case.label}: {case.path}")
            print(f"  attest --check : exit {attest_rc} status={status_of(attest, attest_err)} fresh_status={(attest or {}).get('fresh_status')}")
            print(f"  manifest --check: exit {report_rc} status={(report or {}).get('status')} item1[analog]={rows.get((1, 'analog'))} item1[digital]={rows.get((1, 'digital'))} item2[analog]={rows.get((2, 'analog'))} item2[digital]={rows.get((2, 'digital'))}")
            print(f"  fresh attest   : exit {fresh_rc} (expected {case.fresh_exit}) status={status_of(fresh, fresh_err)}")
            print(f"  gate           : exit {gate_rc}")
            for name, passed in expectations:
                print(f"  {'PASS' if passed else 'FAIL'} {name}")
            print(f"  {'detected' if ok else 'NOT DETECTED'}")
            restore(clone)

    print(f"\n{detected}/{len(CASES)} mutations detected")
    return 0 if detected == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
