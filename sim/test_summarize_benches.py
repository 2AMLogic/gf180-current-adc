#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detection test for the bench reducer's publication step: a report a bench cannot reduce must fail the run and leave every `values.json` as it was.

Copies the reducer, its nominal constants and the five benches' `report.json` from the working tree into a scratch
directory (the working tree is never written; the reducer reads everything relative to its own file), runs the documented
CLI there and confirms it produces the five `values.json` byte for byte as committed, each with its summary table on
stdout. Then, one at a time, the committed `values.json` files are put in place, one required measurement is removed
from the first corner of a scratch report and the CLI is rerun:

- `floor`, `i_in_floor`, and `transfer` and `transfer-vbias`, `ramp_v_per_s`: the run fails in the bench's reductions, before the field it
  derives (`reading`, `t_trip_pred_s`) exists for any row. The run must exit non-zero naming the measurement, and the
  bench's `values.json` must keep its bytes, every derived field included.
- `input-node`, `dv_in_mv`, and `comparator`, `offset_v`: no derived field; the run fails in the summary the bench
  calculates from the rows it has loaded. The run must exit non-zero naming the measurement, and the bench's
  `values.json` must keep its bytes.

The other four `values.json` must keep their bytes in every case. A run that exits 0 fails, and so does one that exits
non-zero after moving a `values.json`: that is a bench publishing its rows before its reductions and summary have
succeeded, the clobber this test exists to detect.

The transfer-vbias controls also exercise grid-level failures where every corner passed.
A failed or missing spread, unexplained partial coverage, copied process measurements, and
substituted or duplicated operating points must leave the published transfer values intact.

Then the tightened-tolerance reduction (issue #67). Its runs are not recorded yet (`PENDING`), so for a pending bench the
three reports are stand-ins built in scratch from its committed reports, stamped with the hash of the deck each would run.
They exercise the code and are not evidence. A recorded bench uses its committed reports, and the CLI must reproduce its
committed `values.tol.json` byte for byte. A bench in `PENDING` that has any of these files, or one outside it that lacks
one, fails. As the negative control for the solver-band marking, a reading put under its band must come out
`unresolved` (and one put over it `resolved`).

Exit 0 only when the clean runs reproduce the committed files and every case meets its expectations.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ("summarize_benches.py", "nominal_values.py", "transfer_timing.py", "transfer_vbias_grid.py",
           "gen_bench_requests.py")
BENCHES = ("floor", "transfer", "transfer-vbias", "input-node", "comparator")


class Mutation(NamedTuple):
    bench: str
    measurement: str
    derived: str = ""

    def count(self, field: str, data: bytes | None) -> int:
        """Rows of a `values.json` that carry `field`, at the top level or among the measurement values."""
        try:
            rows = json.loads(data or b"")
        except json.JSONDecodeError:
            return 0
        return sum(field in row or field in row.get("values", {}) for row in rows)


MUTATIONS = (
    Mutation("floor", "i_in_floor", "reading"),
    Mutation("transfer", "ramp_v_per_s", "t_trip_pred_s"),
    Mutation("transfer-vbias", "ramp_v_per_s", "t_trip_pred_s"),
    Mutation("input-node", "dv_in_mv"),
    Mutation("comparator", "offset_v"),
)


def stage(scratch: Path, values: bool) -> None:
    (scratch / "sim").mkdir(exist_ok=True)
    for name in SCRIPTS:
        shutil.copyfile(ROOT / "sim" / name, scratch / "sim" / name)
    for bench in BENCHES:
        (scratch / "sim" / bench).mkdir(exist_ok=True)
        names = ("report.json", "values.json") if values else ("report.json",)
        for name in names:
            shutil.copyfile(ROOT / "sim" / bench / name, scratch / "sim" / bench / name)


def reduce_benches(scratch: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "sim/summarize_benches.py"], cwd=scratch, capture_output=True, text=True, check=False)


def output(scratch: Path, bench: str) -> bytes | None:
    path = scratch / "sim" / bench / "values.json"
    return path.read_bytes() if path.exists() else None


def remove_measurement(scratch: Path, bench: str, measurement: str) -> bool:
    path = scratch / "sim" / bench / "report.json"
    report = json.loads(path.read_text())
    first = report["corners"][0]["measurements"]
    if sum(m["name"] == measurement for m in first) != 1:
        return False
    report["corners"][0]["measurements"] = [m for m in first if m["name"] != measurement]
    path.write_text(json.dumps(report))
    return True


def invalid_vbias_reports():
    bench = ROOT / "sim" / "transfer-vbias"
    yield "process control as grid", json.loads((bench / "control.report.json").read_text()), ("report status fail",)

    report = json.loads((bench / "report.json").read_text())
    spread = next(m for m in report["measurements"] if m["name"] == "ramp_v_per_s_process_spread")
    groups = spread["derive"]["groups"]
    spread["status"] = "fail"
    yield "540 passing corners, failed spread", report, (spread["name"], "fail")
    spread["status"] = "pass"
    groups[0]["status"] = "fail"
    yield "failed spread group", report, (spread["name"], groups[0]["group_id"], "fail")
    groups[0]["status"] = "pass"
    group = groups.pop()
    yield "missing spread group", report, (spread["name"], "missing")
    groups.append(group)
    report["measurements"].remove(spread)
    yield "missing spread result", report, (spread["name"],)
    report["measurements"].append(spread)
    skipped = report["coverage"]["skipped"]
    skipped.append({"id": groups[0]["group_id"], "reason": "unavailable_measurement"})
    yield "unexplained partial coverage", report, ("unexpected skipped check", groups[0]["group_id"])
    skipped.pop()

    # Replace one ff leg by a different process at the same operating point. Counts per
    # (current, range, bias) and the number of distinct IDs still match the committed grid.
    corner = next(c for c in report["corners"] if c["process"] == "ff")
    corner["process"] = "tt"
    corner["corner_id"] = corner["corner_id"].replace("ff/", "tt/")
    yield "substituted process", report, ("coverage", "missing", "ff", "unexpected", "tt")
    corner["process"] = "typical"
    yield "duplicated coordinates with distinct IDs", report, ("coverage", "missing", "ff", "duplicate", "typical")

    # Full-sized process control: keep the requested process labels but repeat the typical
    # measurements in every process leg. Even a stale passing spread summary must be refused.
    report = json.loads((bench / "report.json").read_text())

    def point(c):
        return c["temperature_c"], tuple(sorted(c["supply_v"].items()))

    typical = {point(c): c["measurements"] for c in report["corners"] if c["process"] == "typical"}
    for c in report["corners"]:
        c["measurements"] = typical[point(c)]
    yield "540 units on typical", report, (spread["name"], "corner slopes")


def check_vbias_rejections(scratch: Path, committed: bytes) -> bool:
    ok = True
    for label, report, expected in invalid_vbias_reports():
        (scratch / "sim/transfer-vbias/report.json").write_text(json.dumps(report))
        run = reduce_benches(scratch)
        print(f"\ntransfer-vbias: {label}")
        passed = verdict([("rejected with the cause", run.returncode != 0 and all(s in run.stderr for s in expected)),
                          ("values.json preserved", output(scratch, "transfer-vbias") == committed)])
        if not passed:
            print(f"  exit {run.returncode}: {run.stderr[-1000:]}")
        ok &= passed
    return ok


TOL_BENCHES = ("floor", "input-node", "comparator")
# benches whose tightened-tolerance runs are not recorded yet; remove a bench in the commit that adds its reports
PENDING = ("floor", "input-node", "comparator")
TOL_FILES = ("tol.report.json", "control.tol.report.json", "control.halftol.report.json")
# bench, measurement, a value under its solver band, a value over it
BAND_CASES = (
    ("floor", "i_in_floor", 1e-18, 1e-12),
    ("input-node", "dv_in_mv", 1e-7, 1.0),
    ("comparator", "offset_v", 1e-9, 1e-3),
)


def stage_tol(scratch: Path) -> None:
    for bench in TOL_BENCHES:
        source, target = ROOT / "sim" / bench, scratch / "sim" / bench
        decks = (f"{bench}.tol.spice", f"{bench}.halftol.spice")
        for name in decks:
            shutil.copyfile(source / name, target / name)
        if bench not in PENDING:
            for name in TOL_FILES:
                shutil.copyfile(source / name, target / name)
            continue
        for name, recorded, deck in zip(TOL_FILES, ("report.json", "control.report.json", "control.report.json"),
                                        (decks[0], decks[0], decks[1])):
            report = json.loads((source / recorded).read_text())
            report["environment"]["netlist_sha256"] = hashlib.sha256((source / deck).read_bytes()).hexdigest()
            (target / name).write_text(json.dumps(report))


def check_tightened(scratch: Path) -> bool:
    stage(scratch, values=False)
    stage_tol(scratch)
    run = reduce_benches(scratch)
    print(f"\ntightened-tolerance run: exit {run.returncode}")
    expectations = [("exit 0", run.returncode == 0)]
    for bench in TOL_BENCHES:
        present = [(ROOT / "sim" / bench / name).exists() for name in (*TOL_FILES, "values.tol.json")]
        if bench in PENDING:
            expectations.append((f"{bench} is pending: none of its recorded files exist", not any(present)))
            continue
        made = scratch / "sim" / bench / "values.tol.json"
        expectations.append((f"{bench} values.tol.json produced byte for byte",
                             all(present) and made.exists()
                             and made.read_bytes() == (ROOT / "sim" / bench / "values.tol.json").read_bytes()))
    ok = verdict(expectations)
    if not ok:
        print(run.stderr[-2000:])
        return False
    for bench, measurement, under, over in BAND_CASES:
        for value, expected in ((under, "unresolved"), (over, "resolved")):
            stage_tol(scratch)
            path = scratch / "sim" / bench / "tol.report.json"
            report = json.loads(path.read_text())
            next(m for m in report["corners"][0]["measurements"] if m["name"] == measurement)["value"] = value
            path.write_text(json.dumps(report))
            run = reduce_benches(scratch)
            row = json.loads((scratch / "sim" / bench / "values.tol.json").read_text())[0]
            print(f"\n{bench}: {measurement} = {value:g} against a band of {row.get('solver_band', float('nan')):.3g}")
            ok &= verdict([("exit 0", run.returncode == 0), (f"marked {expected}", row.get("solver") == expected)])
    for bench in TOL_BENCHES:  # a halving deck that is not the one its report ran is refused
        stage_tol(scratch)
        deck = scratch / "sim" / bench / f"{bench}.halftol.spice"
        deck.write_text(deck.read_text() + "* edited after the run\n")
        run = reduce_benches(scratch)
        print(f"\n{bench}: halving deck edited after its run")
        ok &= verdict([("run fails on the stale halving deck",
                        run.returncode != 0 and f"{bench}.halftol.spice is not the deck" in run.stderr)])
    return ok


def verdict(expectations: list[tuple[str, bool]]) -> bool:
    for name, passed in expectations:
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    return all(passed for _, passed in expectations)


def main() -> int:
    committed = {bench: (ROOT / "sim" / bench / "values.json").read_bytes() for bench in BENCHES}
    with tempfile.TemporaryDirectory() as name:
        scratch = Path(name)
        stage(scratch, values=False)
        clean = reduce_benches(scratch)
        print(f"clean run, no values.json staged: exit {clean.returncode}")
        reproduced = verdict(
            [("exit 0", clean.returncode == 0)]
            + [(f"{bench} values.json produced byte for byte", output(scratch, bench) == committed[bench]) for bench in BENCHES]
            + [(f"{bench} summary printed", f"\n{bench}: " in "\n" + clean.stdout) for bench in BENCHES]
        )
        if not reproduced:
            print(clean.stdout[-2000:] + clean.stderr[-2000:])
            return 1

        contained = 0
        for case in MUTATIONS:
            stage(scratch, values=True)
            if not remove_measurement(scratch, case.bench, case.measurement):
                print(f"\nFAIL {case.bench} report: its first corner does not carry {case.measurement} exactly once")
                return 1
            run = reduce_benches(scratch)
            after = {bench: output(scratch, bench) for bench in BENCHES}
            others = [bench for bench in BENCHES if bench != case.bench]
            reason = run.stderr.strip().splitlines()[-1] if run.stderr.strip() else "no stderr"
            field = case.derived or case.measurement
            print(f"\n{case.bench}: {case.measurement} removed from the first corner")
            print(f"  exit {run.returncode}: {reason}")
            print(f"  rows carrying {field}: {case.count(field, committed[case.bench])} committed, {case.count(field, after[case.bench])} after")
            contained += verdict(
                [
                    (f"run fails on the missing {case.measurement}", f"KeyError: '{case.measurement}'" in run.stderr),
                    (f"{case.bench} values.json preserved", after[case.bench] == committed[case.bench]),
                    ("every other values.json preserved", all(after[bench] == committed[bench] for bench in others)),
                ]
            )

        grid_checked = check_vbias_rejections(scratch, committed["transfer-vbias"])
        banded = check_tightened(scratch)

    print(f"\n{contained}/{len(MUTATIONS)} missing-measurement checks passed; "
          f"transfer-vbias grid checks {'passed' if grid_checked else 'FAILED'}; "
          f"solver-band checks {'passed' if banded else 'FAILED'}")
    return 0 if contained == len(MUTATIONS) and grid_checked and banded else 1


if __name__ == "__main__":
    sys.exit(main())
