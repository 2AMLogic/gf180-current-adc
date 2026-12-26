#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the `vbias`-ends mixed check (issue #69) through `klt functional-verification` and write an
append-only record under `sim/transfer-vbias/reports/<rid>/`, laid out as `sim/mixed-check/`'s
(`fv_response.json`, `results_icarus.xml`, `run/`, the control's three, `values.json`,
`record.md`). `values.json` of the record holds the per-unit counts and the binding cases: per
range the lowest top-of-range count at 1.1 V and the highest bottom-of-range count at 0.9 V, each
with Row 9's clock tolerance, and a separate linear estimate across all corners with the spec's terms on the swing,
since the deck trips at an ideal `vdd / 2` (Row 3's at the top of a range, Row 10's at the bottom).

Nothing is written as a record unless the run passed, every unit has exactly one reading, no
reading carries a floor or a current, both late trips saturated without a current, and the
control run failed each count test at its reference conversion by exactly the 2 counts it adds. A unit that saturates or
misses a spec figure is recorded, not refused.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "mixed-check"))
sys.path.insert(0, str(REPO_ROOT / "tb"))
from run_mixed_check import _fail, _readings, _sha256  # noqa: E402
from summarize_benches import vbias_replay_inputs  # noqa: E402
from run_functional import _git, _keep_artifacts, _resolve_fv_cmd, _sanitize_host_paths, _verify_record  # noqa: E402

REQUEST = HERE / "mixed_check.fv_request.json"
CONTROL_REQUEST = HERE / "mixed_check.control.fv_request.json"
REPORTS = HERE / "reports"
INPUTS = [
    HERE / "report.json",
    HERE / "values.json",
    REPO_ROOT / "rtl" / "current_adc_ctrl.sv",
    HERE / "test_mixed_check_vbias.py",
    HERE / "run_mixed_check_vbias.py",
    HERE.parent / "mixed-check" / "test_mixed_check.py",
    HERE.parent / "mixed-check" / "run_mixed_check.py",
    HERE.parent / "nominal_values.py",
    HERE.parent / "gen_bench_requests.py",
    HERE.parent / "summarize_benches.py",
    HERE.parent / "solver_options.py",
    HERE.parent / "transfer_vbias_grid.py",
    HERE.parent / "transfer_timing.py",
    REPO_ROOT / "tb" / "test_current_adc_ctrl.py",
    REQUEST,
    CONTROL_REQUEST,
]

BOTTOM = {"R1": 0.1, "R2": 10}
TOP = {"R1": 10, "R2": 1000}
COUNT_MAX = 32_767
SATURATION_CLOCKS = 32_768
CLOCK_TOL = 0.01  # spec Row 9: 20 MHz +/- 1 %
ROW3_MAX_LSB = 0.022  # spec Row 3 candidate (DRAFT)
ROW3_MIN_COUNT = math.ceil(1 / ROW3_MAX_LSB)  # 46
# Row 3's worst-case terms, as spec/decision-records/DR-0002-calc.py applies them to the swing and
# this deck does not simulate: a trip-divider ratio error and the amplifier and comparator offsets.
TRIP_DIV_TOL = 0.01
V_OS_SUM_V = 15e-3 + 3.8e-3
T_CLK_S = 50e-9
CLK_PER_COUNT = {"R1": 10, "R2": 1}
COUNT_TESTS = {f"test_count_{r}_{t}" for r, t in
               (("R1", "100pA"), ("R1", "1nA"), ("R1", "10nA"), ("R2", "10nA"), ("R2", "100nA"), ("R2", "1uA"))}
OTHER_TESTS = {"test_inputs", "test_late_trip_saturates"}


def model_count(rng: str, t_trip_s: float, clock_scale: float = 1.0) -> int:
    """Unclipped count from the controller timing model at `clock_scale` times 20 MHz."""
    tau = t_trip_s * clock_scale / T_CLK_S
    if rng == "R1":
        return math.ceil((math.ceil(tau) + 2) / 10)
    return max(1, math.ceil(tau) - 1)


def linear_swing_estimate(r: dict, scale: float, sign: int) -> dict:
    """Estimate a shifted crossing assuming the whole release-to-trip time scales with swing."""
    vref = r["vdd_v"] / 2
    swing = vref - r["vbias_v"]
    shifted_swing = swing + sign * (vref * TRIP_DIV_TOL + V_OS_SUM_V)
    estimated_time = r["t_trip_s"] * (shifted_swing / swing)
    expected = estimated_time * scale / (CLK_PER_COUNT[r["range"]] * T_CLK_S)
    modeled = model_count(r["range"], estimated_time, scale)
    return {
        "corner_id": r["corner_id"], "vdd_v": r["vdd_v"], "t_trip_source": r["t_trip_source"],
        "t_trip_s": r["t_trip_s"], "swing_ideal_v": swing, "swing_with_row_terms_v": shifted_swing,
        "estimated_trip_s": estimated_time, "expected_count_at_clock": expected,
        "floored_expected_count_at_clock": math.floor(expected),
        "controller_count_at_clock": min(modeled, COUNT_MAX), "saturates_at_clock": modeled > COUNT_MAX,
    }


def binding_cases(readings: list[dict]) -> list[dict]:
    """Select independent extrema for the ideal trip and the supply-dependent swing estimate."""
    cases = []
    for rng in ("R1", "R2"):
        for which, iin, vbias, pick, sign in (
            ("min top-of-range", TOP[rng], 1.1, min, -1),
            ("max bottom-of-range", BOTTOM[rng], 0.9, max, 1),
        ):
            scale = 1 + sign * CLOCK_TOL
            eligible = [r for r in readings if r["range"] == rng and r["iin_na"] == iin and r["vbias_v"] == vbias]
            r = pick(eligible, key=lambda r: r["t_trip_s"])
            estimate = pick((linear_swing_estimate(r, scale, sign) for r in eligible),
                            key=lambda e: e["expected_count_at_clock"])
            expected = r["t_trip_s"] / (CLK_PER_COUNT[rng] * T_CLK_S)
            count_tol = model_count(rng, r["t_trip_s"], scale)
            cases.append({
                "range": rng, "case": which, "iin_na": iin, "vbias_v": vbias,
                "vdd_v": r["vdd_v"], "corner_id": r["corner_id"], "t_trip_source": r["t_trip_source"],
                "t_trip_s": r["t_trip_s"], "expected_count": expected, "count": r["count"], "ovf": r["ovf"],
                "clock_scale": scale, "expected_count_at_clock": expected * scale,
                "count_at_clock": min(count_tol, COUNT_MAX), "saturates_at_clock": count_tol > COUNT_MAX,
                "linear_swing_estimate": estimate,
            })
    return cases


def check(readings: list[dict], control: dict, base: dict, units: list[dict]) -> None:
    names = {t["name"] for t in base.get("tests", [])}
    if base.get("status") != "pass" or names != COUNT_TESTS | OTHER_TESTS:
        _fail(f"the run: status {base.get('status')}, failed {base.get('failed_count')}, tests {sorted(names)}")
    tests = control.get("tests", [])
    failed = {t["name"] for t in tests if t["status"] == "failed"}
    passed = {t["name"] for t in tests if t["status"] == "passed"}
    if control.get("status") != "fail" or failed != COUNT_TESTS or passed != OTHER_TESTS:
        _fail(f"the negative control did not fail as it must: failed {sorted(failed)}, passed {sorted(passed)}")
    for t in tests:
        if t["name"] in COUNT_TESTS:
            message = t.get("error_message") or ""
            m = re.fullmatch(r"count (\d+) \(ovf 0, pulses (\d+)\) for delay-control reference, model (\d+)",
                             message.partition("\n")[0])
            if not m or int(m[1]) != int(m[2]) or int(m[1]) != int(m[3]) + 2:
                _fail(f"the negative control failed {t['name']} for another reason: {message}")
    transfer = [r for r in readings if r["kind"] == "transfer"]
    if sorted(r["corner_id"] for r in transfer) != sorted(u["corner_id"] for u in units):
        _fail(f"{len(transfer)} readings for {len(units)} units")
    supplies = {u["corner_id"]: u["supply_v"] for u in units}
    for r in transfer:
        s = supplies[r["corner_id"]]
        if (r["range"], r["iin_na"], r["vbias_v"], r["vdd_v"]) != (
                "R2" if s["vr2sel"] else "R1", s["viin_na"], s["vbias"], s["vdd"]):
            _fail(f"{r['corner_id']}: RTL reading differs from the analog operating point")
        if not r["floor_reading"].startswith("no floor reading") or any(k.startswith(("floor_a", "i_from")) for k in r):
            _fail(f"{r['corner_id']}: a floor value or a current was recorded")
        if r["pulses"] != (SATURATION_CLOCKS if r["ovf"] else r["count"]):
            _fail(f"{r['corner_id']}: {r['pulses']} count clocks for count {r['count']}")
    window = {(r["range"], r["label"]): r for r in readings if r["kind"] == "window"}
    if set(window) != {(r, lab) for r in ("R1", "R2") for lab in ("inside", "late")}:
        _fail(f"window cases {sorted(window)}")
    for (rng, label), r in window.items():
        late = label == "late"
        if (r["ovf"], r["has_count_derived_current"]) != (int(late), not late) or (late and r["count"] != COUNT_MAX):
            _fail(f"{label} trip on {rng}: {r}")


def _run_fv(fv_cmd: list[str], request: Path, outdir: Path) -> dict:
    env = {k: v for k, v in dict(os.environ).items() if k != "PYTHONPATH"}
    proc = subprocess.run(
        [*fv_cmd, "functional-verification", str(request), "-o", str(outdir), "--format", "json"],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, check=False,
    )
    if not proc.stdout.strip():
        sys.exit(f"klt functional-verification failed (exit {proc.returncode}):\n{proc.stderr}")
    return json.loads(proc.stdout)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reports-dir", type=Path, default=REPORTS, help="append-only evidence root")
    ap.add_argument("--supersedes", help="earlier record ID superseded by this run")
    ap.add_argument("--because", help="reason the earlier record is superseded")
    args = ap.parse_args()
    if bool(args.supersedes) != bool(args.because):
        ap.error("--supersedes and --because go together")
    hashes = {p.relative_to(REPO_ROOT).as_posix(): _sha256(p) for p in INPUTS}
    try:
        units = vbias_replay_inputs()
    except (KeyError, ValueError) as exc:
        _fail(str(exc))
    fv_cmd = _resolve_fv_cmd()
    when = dt.datetime.now(dt.timezone.utc)
    base_commit = _git("rev-parse", "HEAD")
    rid = f"{when.strftime('%Y%m%d-%H%M%S')}-{base_commit[:8]}"
    out = args.reports_dir.resolve() / rid
    out.mkdir(parents=True)  # raises if it exists: evidence is append-only

    reports = {}
    for name, request, run_name, xml_name in (
        ("fv_response.json", REQUEST, "run", "results_icarus.xml"),
        ("control.fv_response.json", CONTROL_REQUEST, "control", "control.results_icarus.xml"),
    ):
        report = reports[run_name] = _run_fv(fv_cmd, request, out / run_name)
        (out / name).write_text(_sanitize_host_paths(json.dumps(report, indent=2)) + "\n")
        if run_name == "run":
            readings = _readings(report, out / run_name)
            klt_version = report["provenance"]["klt_version"]
        if not _keep_artifacts(out / run_name, report):
            _fail(f"{name} names no artifact under {run_name}/")
        (out / xml_name).write_text(_sanitize_host_paths((out / run_name / f"results_{report['engine']}.xml").read_text()))
        _verify_record(out, name)

    base, control = reports["run"], reports["control"]
    check(readings, control, base, units)
    if {p.relative_to(REPO_ROOT).as_posix(): _sha256(p) for p in INPUTS} != hashes:
        _fail("an input changed while the run was in flight")

    cases = binding_cases([r for r in readings if r["kind"] == "transfer"])
    top = [c for c in cases if c["case"].startswith("min")]
    bottom = [c for c in cases if c["case"].startswith("max")]
    saturated = sum(r["kind"] == "transfer" and r["ovf"] for r in readings)
    verdicts = {
        "row3_min_count_required": ROW3_MIN_COUNT,
        "row3": {c["range"]: "met" if math.floor(c["expected_count_at_clock"]) >= ROW3_MIN_COUNT else "missed" for c in top},
        "row3_linear_estimate": {
            c["range"]: "met" if c["linear_swing_estimate"]["floored_expected_count_at_clock"] >= ROW3_MIN_COUNT else "missed"
            for c in top
        },
        "counter_limit": {c["range"]: "missed" if c["saturates_at_clock"] else "met" for c in bottom},
        "counter_limit_linear_estimate": {
            c["range"]: "missed" if c["linear_swing_estimate"]["saturates_at_clock"] else "met" for c in bottom
        },
        "saturated_units": saturated,
    }
    (out / "values.json").write_text(json.dumps({
        "schema": "gf180-current-adc/mixed_check_vbias.values/2", "record": rid, "calibration": "uncalibrated",
        "inputs": hashes, "binding_cases": cases, "verdicts": verdicts, "readings": readings,
    }, indent=1) + "\n")

    case_rows = "\n".join(
        f"| {c['range']} | {c['case']} | {c['iin_na']} nA | {c['vbias_v']} V | `{c['corner_id']}` | {c['t_trip_s'] * 1e6:.4f} | "
        f"{c['expected_count']:.3f} / {c['count']} | x{c['clock_scale']} | {c['expected_count_at_clock']:.5f} / {c['count_at_clock']} |"
        for c in cases
    )
    estimate_rows = []
    for c in cases:
        e = c["linear_swing_estimate"]
        estimate_rows.append(
            f"| {c['range']} | {c['case']} | `{e['corner_id']}` | {e['swing_ideal_v']:.5f} | "
            f"{e['swing_with_row_terms_v']:.5f} | {e['expected_count_at_clock']:.3f} | "
            f"{e['floored_expected_count_at_clock']} | {e['controller_count_at_clock']} | {int(e['saturates_at_clock'])} |"
        )
    test_rows = "\n".join(f"| `{t['name']}` | {t['status']} |" for t in base["tests"])
    control_rows = "\n".join(
        f"| `{t['name']}` | {t['status']} | {(t.get('error_message') or '').replace(chr(10), ' ')} |" for t in control["tests"]
    )
    window_rows = "\n".join(
        f"| {r['range']} | {r['label']} | {r['t_trip_s'] * 1e3:.5f} | {r['count']} | {r['ovf']} | {r['pulses']} | "
        f"{'yes' if r['has_count_derived_current'] else 'no'} |" for r in readings if r["kind"] == "window"
    )
    env = base.get("environment") or {}
    artifacts = "\n".join(f"{_sha256(p)}  {p.relative_to(out).as_posix()}" for p in sorted(out.rglob("*")) if p.is_file())
    inputs = "\n".join(f"{d}  {n}" for n, d in hashes.items())
    supersedes = f"Supersedes `{args.supersedes}`. {args.because}\n\n" if args.supersedes else ""
    (out / "record.md").write_text(f"""# Record {rid} (mixed check at `vbias` 0.9 V and 1.1 V)

- **Record ID**: `{rid}.mixed_check_vbias.counts`
- **Verdict**: bench **PASS** (`{base.get('passed_count')}/{base.get('test_count')}` tests, {len(units)} units, {saturated} saturated). Spec figures: see the binding cases.
- **Negative control**: `trip_late_by_2_counts` fails `{control.get('failed_count')}/{control.get('test_count')}` tests, each count test by +2 counts on its reference conversion.
- **Calibration**: **uncalibrated**. Readings are counts; no current and no floor is recorded at these `vbias`.

{supersedes}## Binding cases (expected count `t_trip / T_count` / controller count)

The fleet macro trips at the nominal divider. The RTL count is measured at 20 MHz. The last column
uses the controller timing model at the clock limit. Row 3 uses the floor of the continuous count.
A floor close to an integer can change with the transient timestep.

| Range | Case | Input | vbias | Corner | t_trip (us) | At 20 MHz | Clock | At clock limit |
|---|---|---|---|---|---|---|---|---|
{case_rows}

### Linear estimates with the row terms

At each eligible corner, scale the release-to-trip time by the ratio of shifted to ideal swing.
The shift combines the 1 % divider term and 15 mV + 3.8 mV offsets from DR-0002. Select the
extreme after scaling. Startup voltage and curvature can change the count at a shifted threshold.
The projected integer margins below have that limitation.

| Range | Case | Corner of estimate | Ideal swing (V) | Shifted swing (V) | Continuous count at clock limit | Floor (Row 3) | Controller count (Row 10) | ovf |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(estimate_rows)}

Row 3 candidate `<= 2.2 %` requires at least {ROW3_MIN_COUNT} counts. Ideal trip {verdicts['row3']}.
Linear estimate {verdicts['row3_linear_estimate']}. Counter limit {COUNT_MAX}. Ideal trip
{verdicts['counter_limit']}. Linear estimate {verdicts['counter_limit_linear_estimate']}.

## Tests

| Test | Status |
|---|---|
{test_rows}

## Trip inside and after the saturation window

| Range | Trip | t_trip (ms) | Count | ovf | Count clocks | Count-derived current |
|---|---|---|---|---|---|---|
{window_rows}

## Negative control (`control.fv_response.json`)

| Test | Status | Failure |
|---|---|---|
{control_rows}

## Provenance

- **Tool versions**: `klt {klt_version}`; `{env.get('engine')}` `{env.get('engine_version')}`; cocotb `{env.get('cocotb_version')}`; `random_seed = {env.get('random_seed')}`
- **Base commit at run start**: `{base_commit}`
- **Timestamp (UTC)**: `{when.strftime('%Y-%m-%dT%H:%M:%SZ')}`
- **Reproduce**: `python3 sim/transfer-vbias/run_mixed_check_vbias.py`

### SHA-256 (inputs)

```
{inputs}
```

### SHA-256 (record)

```
{artifacts}
```
""")
    print(f"PASS -> {out}\n{case_rows}\n{json.dumps(verdicts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
