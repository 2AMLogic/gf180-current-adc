#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the mixed check (issue #7) through `klt functional-verification` and write an append-only
record under `sim/mixed-check/reports/<rid>/`:

  - `fv_response.json`              : the run's report (host paths redacted)
  - `results_icarus.xml`            : cocotb's `results.xml` the verdict is derived from (host paths redacted)
  - `run/`                          : the artifacts the report names, byte-exact as `klt` wrote them
  - `control.fv_response.json`, `control.results_icarus.xml`, `control/`
                                    : the negative control (`MIXED_CHECK_CONTROL=trip_late_by_2_counts`), which must fail
  - `values.json`                   : one reading per unit, reduced from the run's `READING:` log lines
  - `record.md`                     : per-test results, the count against the expected count per injected
                                      current, the below-floor readings, tool versions and hashes

`values.json` is also written to `sim/mixed-check/values.json`, the bench's reading.

Nothing is written unless the run passed every test; each of the 225 transfer units and each
below-floor input has exactly one reading; every value reading carries a count-derived current
and is labelled uncalibrated while no below-floor reading carries one; the observed
`count - expected` stays inside the offset the bench states (R1: `0.2 <= d < 1.3`, R2:
`-1 < d <= 0`); and the control run failed each per-current test by exactly the 2 counts it
adds. klt resolution, path redaction, artifact keeping and record verification are imported
from `tb/run_functional.py`.
"""

from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(REPO_ROOT / "tb"))
from nominal_values import C_R1, C_R2  # noqa: E402
from run_functional import (  # noqa: E402
    _git,
    _keep_artifacts,
    _resolve_fv_cmd,
    _sanitize_host_paths,
    _verify_record,
)

REQUEST = HERE / "mixed_check.fv_request.json"
CONTROL_REQUEST = HERE / "mixed_check.control.fv_request.json"
REPORTS = HERE / "reports"
VALUES = HERE / "values.json"
BENCH = HERE / "test_mixed_check.py"
INPUTS = {
    "sim/transfer/values.json": HERE.parent / "transfer" / "values.json",
    "sim/floor/values.json": HERE.parent / "floor" / "values.json",
    "rtl/current_adc_ctrl.sv": REPO_ROOT / "rtl" / "current_adc_ctrl.sv",
    "sim/mixed-check/test_mixed_check.py": BENCH,
    "sim/nominal_values.py": HERE.parent / "nominal_values.py",
    "tb/test_current_adc_ctrl.py": REPO_ROOT / "tb" / "test_current_adc_ctrl.py",
    "sim/mixed-check/mixed_check.fv_request.json": REQUEST,
    "sim/mixed-check/mixed_check.control.fv_request.json": CONTROL_REQUEST,
}

CURRENTS_NA = (0.1, 1, 10, 100, 1000)
UNITS_PER_CURRENT = 45
BELOW_FLOOR_CASES = 4
COUNT_MAX = 32_767
SATURATION_CLOCKS = 32_768
CONTROL_LATE_COUNTS = 2
OFFSET_BOUND = {"R1": (0.2, 1.3), "R2": (-1.0, 0.0)}
VALUE_READING = "value (uncalibrated)"
BELOW_FLOOR = "below floor"
CURRENT_TAGS = {0.1: "100pA", 1: "1nA", 10: "10nA", 100: "100nA", 1000: "1uA"}
PER_CURRENT_TESTS = {f"test_count_from_trip_time_{tag}" for tag in CURRENT_TAGS.values()}
OTHER_TESTS = {"test_inputs", "test_below_floor_inputs"}


def _fail(message: str) -> None:
    sys.exit(f"FAIL: {message} -- not writing a record")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_fv(fv_cmd: list[str], request: Path, outdir: Path) -> dict:
    env = {k: v for k, v in dict(os.environ).items() if k != "PYTHONPATH"}
    proc = subprocess.run(
        [*fv_cmd, "functional-verification", str(request), "-o", str(outdir), "--format", "json"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if not proc.stdout.strip():
        sys.exit(f"klt functional-verification failed (exit {proc.returncode}):\n{proc.stderr}")
    return json.loads(proc.stdout)


def _readings(report: dict, run_dir: Path) -> list[dict]:
    """The bench's `READING:` lines from the run's cocotb test log, in order."""
    log = run_dir / f"test_{report['engine']}.log"
    found = []
    for line in log.read_text(errors="replace").splitlines():
        m = re.search(r"READING: (\{.*\})\s*$", line)
        if m:
            found.append(json.loads(m.group(1)))
    return found


def _check_run(report: dict, what: str) -> None:
    names = {t["name"] for t in report.get("tests", [])}
    if report.get("status") != "pass" or names != PER_CURRENT_TESTS | OTHER_TESTS:
        _fail(
            f"{what}: status {report.get('status')}, passed {report.get('passed_count')}, "
            f"failed {report.get('failed_count')}, skipped {report.get('skipped_count')}, tests {sorted(names)}"
        )


def _check_control(report: dict) -> None:
    tests = report.get("tests", [])
    failed = {t["name"] for t in tests if t["status"] == "failed"}
    passed = {t["name"] for t in tests if t["status"] == "passed"}
    if report.get("status") != "fail" or failed != PER_CURRENT_TESTS or passed != OTHER_TESTS:
        _fail(
            f"the negative control did not fail as it must: status {report.get('status')}, "
            f"failed {sorted(failed)}, passed {sorted(passed)}"
        )
    for t in tests:
        if t["name"] in PER_CURRENT_TESTS:
            message = t.get("error_message") or ""
            m = re.search(r"^count (\d+) .* model (\d+)$", message.partition("\n")[0])
            if not m or int(m.group(1)) - int(m.group(2)) != CONTROL_LATE_COUNTS:
                _fail(f"the negative control failed {t['name']} for another reason: {message}")


def _check_readings(readings: list[dict], transfer_units: list[dict]) -> None:
    transfer = [r for r in readings if r.get("kind") == "transfer"]
    below = [r for r in readings if r.get("kind") == "below_floor"]
    expected_ids = {u["corner_id"] for u in transfer_units}
    ids = [r["corner_id"] for r in transfer]
    if len(transfer) != len(expected_ids) or set(ids) != expected_ids or len(below) != BELOW_FLOOR_CASES:
        _fail(
            f"{len(transfer)} transfer readings over {len(set(ids))} of {len(expected_ids)} corners, "
            f"and {len(below)} below-floor readings of {BELOW_FLOOR_CASES}"
        )
    per_current = Counter(round(r["i_in_a"] * 1e9, 6) for r in transfer)
    if dict(per_current) != {i: UNITS_PER_CURRENT for i in CURRENTS_NA}:
        _fail(f"transfer readings per injected current are {dict(per_current)}, not {UNITS_PER_CURRENT} x {CURRENTS_NA}")
    for r in transfer:
        where = f"{r['corner_id']} ({r['range']})"
        if (r["ovf"], r["reading"], r["i_from_count_a"] is None) != (0, VALUE_READING, False):
            _fail(f"{where}: ovf={r['ovf']}, reading {r['reading']!r}, current {r['i_from_count_a']}")
        if r["pulses"] != r["count"]:
            _fail(f"{where}: {r['pulses']} count clocks for count {r['count']}")
        if abs(r["difference"] - (r["count"] - r["expected_count"])) > 1e-9:
            _fail(f"{where}: difference {r['difference']} is not count - expected")
        lo, hi = OFFSET_BOUND[r["range"]]
        if not lo <= r["difference"] < hi:
            _fail(f"{where}: count - expected {r['difference']:.3f} leaves the stated offset [{lo}, {hi})")
        if r["t_trip_extrapolated"] != (round(r["i_in_a"] * 1e9, 6) == 0.1):
            _fail(f"{where}: extrapolated={r['t_trip_extrapolated']} from {r['t_trip_source']}")
    for r in below:
        if (r["reading"], r["ovf"], r["i_from_count_a"], r["count"], r["pulses"]) != (BELOW_FLOOR, 1, None, COUNT_MAX, SATURATION_CLOCKS):
            _fail(f"below-floor {r['label']} ({r['range']}): {r}")


def _span(values: list[float], fmt: str = "{:.3f}") -> str:
    return f"{fmt.format(min(values))} .. {fmt.format(max(values))}"


def _current_rows(readings: list[dict]) -> tuple[str, str]:
    """The per-current table rows and the per-unit rows of the record."""
    by: dict[float, list[dict]] = {}
    for r in readings:
        if r["kind"] == "transfer":
            by.setdefault(round(r["i_in_a"] * 1e9, 6), []).append(r)
    rows, unit_rows = [], []
    for iin_na in CURRENTS_NA:
        rs = by[iin_na]
        label = {0.1: "100 pA", 1: "1 nA", 10: "10 nA", 100: "100 nA", 1000: "1 uA"}[iin_na]
        source = "extrapolated (`t_trip_pred_s`)" if iin_na == 0.1 else "simulated (`t_trip_sim`)"
        rows.append(
            f"| {label} | {rs[0]['range']} | {source} | {len(rs)} | "
            f"{_span([r['expected_count'] for r in rs], '{:.1f}')} | "
            f"{min(r['count'] for r in rs)} .. {max(r['count'] for r in rs)} | "
            f"{_span([r['difference'] for r in rs], '{:+.3f}')} | "
            f"{_span([r['i_from_count_over_iin'] for r in rs])} |"
        )
        unit_rows += [
            f"| `{r['corner_id']}` | {r['range']} | {r['t_trip_s'] * 1e6:.4f} | {r['expected_count']:.3f} | "
            f"{r['count']} | {r['difference']:+.3f} | {r['i_from_count_a'] * 1e9:.4f} | {r['i_from_count_over_iin']:.4f} | "
            f"{r['floor_reading']} |"
            for r in rs
        ]
    return "\n".join(rows), "\n".join(unit_rows)


def _below_rows(readings: list[dict]) -> str:
    rows = []
    for r in readings:
        if r["kind"] != "below_floor":
            continue
        trip = "none (no trip)" if r["t_trip_s"] is None else f"{r['t_trip_s']:.3f}"
        rows.append(
            f"| {r['label']} | {r['range']} | {r['i_in_a']:.4e} | {trip} | "
            f"{r['saturation_window_s'] * 1e3:.3f} | {r['count']} | {r['ovf']} | {r['pulses']} | {r['reading']} |"
        )
    return "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reports-dir", type=Path, default=REPORTS, help="append-only evidence root")
    ap.add_argument("--supersedes", help="earlier record id this run supersedes (needs --because)")
    ap.add_argument("--because", help="why the earlier record is superseded (needs --supersedes)")
    args = ap.parse_args()
    if bool(args.supersedes) != bool(args.because):
        ap.error("--supersedes and --because go together")
    transfer_units = json.loads(INPUTS["sim/transfer/values.json"].read_text())

    fv_cmd = _resolve_fv_cmd()
    ver_proc = subprocess.run([*fv_cmd, "--version"], capture_output=True, text=True, check=True)
    klt_ver = ver_proc.stdout.strip()

    when = dt.datetime.now(dt.timezone.utc)
    short_sha = _git("rev-parse", "--short=8", "HEAD")
    rid = f"{when.strftime('%Y%m%d-%H%M%S')}-{short_sha}"
    out = args.reports_dir.resolve() / rid
    if out.exists():
        sys.exit(f"{out} already exists -- refusing to overwrite append-only evidence")
    out.mkdir(parents=True)

    input_hashes = {name: _sha256(path) for name, path in INPUTS.items()}

    base = _run_fv(fv_cmd, REQUEST, out / "run")
    (out / "fv_response.json").write_text(_sanitize_host_paths(json.dumps(base, indent=2)) + "\n")
    control = _run_fv(fv_cmd, CONTROL_REQUEST, out / "control")
    (out / "control.fv_response.json").write_text(_sanitize_host_paths(json.dumps(control, indent=2)) + "\n")
    readings = _readings(base, out / "run")

    for name, report, run_name in (("fv_response.json", base, "run"), ("control.fv_response.json", control, "control")):
        kept = _keep_artifacts(out / run_name, report)
        xml = out / run_name / f"results_{report['engine']}.xml"
        (out / ("results_icarus.xml" if run_name == "run" else "control.results_icarus.xml")).write_text(
            _sanitize_host_paths(xml.read_text())
        )
        _verify_record(out, name)
        if not kept:
            _fail(f"{name} names no artifact under {run_name}/")

    _check_run(base, "the run")
    _check_control(control)
    _check_readings(readings, transfer_units)
    if {name: _sha256(path) for name, path in INPUTS.items()} != input_hashes:
        _fail("an input changed while the run was in flight")

    values = {
        "schema": "gf180-current-adc/mixed_check.values/1",
        "record": rid,
        "calibration": "uncalibrated",
        "inputs": {name: {"path": name, "sha256": digest} for name, digest in input_hashes.items()},
        "t_release_s": 2.0e-6,
        "t_count_s": {"R1": 5.0e-7, "R2": 5.0e-8},
        "c_nominal_f": {"R1": C_R1, "R2": C_R2},
        "expected_count": "t_trip / T_count, t_trip measured from the rst_sw release",
        "offset_counts": {
            "tau": "t_trip / T_clk",
            "R1": "ceil((ceil(tau) + 2) / 10)",
            "R2": "max(1, ceil(tau) - 1)",
            "difference_bound": {k: list(v) for k, v in OFFSET_BOUND.items()},
        },
        "readings": readings,
    }
    values_text = json.dumps(values, indent=1) + "\n"
    (out / "values.json").write_text(values_text)
    shutil.copyfile(out / "values.json", VALUES)

    current_rows, unit_rows = _current_rows(readings)
    test_rows = "\n".join(
        f"| `{t['name']}` | {t['status']} | {t.get('sim_time_ns', 0.0):.1f} | {t.get('real_time_s', 0.0):.1f} |"
        for t in base.get("tests", [])
    )
    control_rows = "\n".join(
        f"| `{t['name']}` | {t['status']} | {(t.get('error_message') or '').replace(chr(10), ' ')} |"
        for t in control.get("tests", [])
    )
    supersedes = f"## Supersedes\n\n`{args.supersedes}` -- {args.because}\n" if args.supersedes else ""
    env = base.get("environment") or {}
    head_sha = _git("rev-parse", "HEAD")
    stamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
    rel = out.resolve().relative_to(REPO_ROOT) if out.resolve().is_relative_to(REPO_ROOT) else out
    artifacts = {p.relative_to(out).as_posix(): _sha256(p) for p in sorted(out.rglob("*")) if p.is_file()}
    artifact_block = "\n".join(f"{digest}  {name}" for name, digest in artifacts.items())
    input_block = "\n".join(f"{digest}  {name}" for name, digest in input_hashes.items())
    n_value = sum(r["reading"] == VALUE_READING for r in readings)

    (out / "record.md").write_text(
        f"""# Record {rid} (mixed check: trip time into counter model)

- **Record ID**: `{rid}.mixed_check.trip_time_into_count`
- **Verdict**: **PASS** — `{base.get('passed_count')}/{base.get('test_count')}` cocotb tests passed; {len(readings)} readings recorded ({n_value} values, {len(readings) - n_value} below floor).
- **Negative control**: `MIXED_CHECK_CONTROL=trip_late_by_2_counts` feeds every trip {CONTROL_LATE_COUNTS} count clocks late; each per-current test must fail, and does (`{control.get('failed_count')}/{control.get('test_count')}` failed, each by exactly +{CONTROL_LATE_COUNTS} counts).
- **Calibration**: **uncalibrated**. No external reference current is involved; no figure here is an accuracy claim.

{supersedes}## Per-Test Results (`results_icarus.xml`)

| Test | Status | Sim time (ns) | Wall time (s) |
|---|---|---|---|
{test_rows}

## Count against the expected count, per injected current

Expected count is `t_trip / T_count` with `t_trip` measured from the `rst_sw` release (`t_trip_sim - 2.0 us`). `i_from_count / i_in` converts the count with the nominal capacitance and the corner's own trip swing; it is uncalibrated and carries the capacitor and amplifier corner spread.

| Input | Range | Trip time | Corners | Expected count | Count | Count - expected | i_from_count / i_in |
|---|---|---|---|---|---|---|---|
{current_rows}

## Below floor

| Input | Range | i_in (A) | Trip (s) | Window (ms) | Count | ovf | Pulses | Reading |
|---|---|---|---|---|---|---|---|---|
{_below_rows(readings)}

## Per-unit readings (`values.json`)

| Corner | Range | t_trip (us) | Expected count | Count | Difference | i_from_count (nA) | i_from_count / i_in | Floor at the corner |
|---|---|---|---|---|---|---|---|---|
{unit_rows}

## Negative control (`control.fv_response.json`)

| Test | Status | Failure |
|---|---|---|
{control_rows}

## Artifacts (`run/`, `control/`)

Every artifact the two reports name is kept byte-exact as `klt` wrote it, so each recorded `sha256` verifies against the file it names. The top-level `results_icarus.xml` and `control.results_icarus.xml` are the host-path-redacted reading copies.

- **Tool versions**: `{klt_ver}`; `{env.get('engine')}` `{env.get('engine_version')}`; cocotb `{env.get('cocotb_version')}`; `random_seed = {env.get('random_seed')}`
- **Base commit at run start**: `{head_sha}`
- **Timestamp (UTC)**: `{stamp}`
- **Reproduce**: `python3 sim/mixed-check/run_mixed_check.py`

### SHA-256 (inputs)

```
{input_block}
```

### SHA-256 (record)

```
{artifact_block}
```
"""
    )
    print(f"PASS: {base.get('passed_count')}/{base.get('test_count')} tests, {len(readings)} readings, control failed as required -> {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
