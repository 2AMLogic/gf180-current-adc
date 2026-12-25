#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The amplifier-offset summary must label only a mismatch-on, non-zero-sigma, full-grid run as Monte Carlo.

The fixtures are synthesized here (no fleet report is needed); their values are arbitrary and are
not offset figures. Run from the repository root: python3 sim/test_summarize_amp_offset.py.
The working tree is not written.
"""
import copy
import gzip
import json
import math
import pathlib
import subprocess
import sys
import tempfile

from summarize_amp_offset import BENCH, MIN_SAMPLES, load, monte_carlo_problems, reduce, rows

SCRIPT = pathlib.Path(__file__).resolve().parent / "summarize_amp_offset.py"
UNITS = load(BENCH / "amp-offset.request.json")["corners"]["units"]


def report(scale, samples, value):
    """A `klt sim` report with the fields the reducer reads, over the requested PVT points.

    `value(i, temp)` is in mV.
    """
    corners = [{"process": {"name": u["process"]["name"]}, "supply_v": u["supply_v"],
                "temperature_c": u["temperature_c"], "status": "pass",
                "monte_carlo": {"sample_index": i, "seed": 1000 + i},
                "measurements": [{"name": "vos_mv", "value": value(i, u["temperature_c"])}]}
               for u in UNITS for i in range(samples)]
    mc = {"seed": 1, "seed_scope": "shared", "mismatch_scale": scale, "mismatch_param": "sw_stat_mismatch",
          "family_mismatch": [{"family": "mosfet", "active": True}]}
    return {"environment": {"monte_carlo": mc}, "corners": corners}


def point_of(c):
    return (c["process"]["name"], c["temperature_c"], c["supply_v"]["vdd"], c["supply_v"]["vbias"])


def check(data):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "report.json.gz"
        with gzip.open(path, "wt") as f:
            json.dump(data, f)
        return subprocess.run([sys.executable, str(SCRIPT), "--check", str(path)],
                              capture_output=True, text=True, check=False)


def main():
    grid = report(1.0, MIN_SAMPLES, lambda i, t: 0.01 * i + (0.002 * i if t == 125 else 0))
    control = report(0.0, 5, lambda i, t: 0.5)
    flat = report(1.0, MIN_SAMPLES, lambda i, t: 0.5)  # mismatch declared on, but nothing varied
    off = copy.deepcopy(grid)  # spread present, but the switch is declared off
    off["environment"]["monte_carlo"]["mismatch_scale"] = 0.0
    short = report(1.0, MIN_SAMPLES - 1, lambda i, t: 0.01 * i)
    errored = copy.deepcopy(grid)  # a full-size run with one failed unit
    errored["corners"][0]["status"] = "error"
    partial = report(1.0, MIN_SAMPLES + 1, lambda i, t: 0.01 * i)  # one sample absent at one point
    lost = point_of(partial["corners"][0])
    partial["corners"] = [c for c in partial["corners"]
                          if (point_of(c), c["monte_carlo"]["sample_index"]) != (lost, 3)]
    empty = dict(grid, corners=[])
    one_point = dict(grid, corners=[c for c in grid["corners"] if point_of(c) == lost])
    one_lost = dict(grid, corners=[c for c in grid["corners"] if point_of(c) != lost])
    extra = copy.deepcopy(grid)
    extra["corners"] += [dict(c, temperature_c=85) for c in grid["corners"] if point_of(c) == lost]
    wrong_switch = copy.deepcopy(grid)
    wrong_switch["environment"]["monte_carlo"]["mismatch_param"] = "other_switch"
    inactive = copy.deepcopy(grid)
    inactive["environment"]["monte_carlo"]["family_mismatch"][0]["active"] = False
    warned = {code: dict(grid, diagnostics=[{"code": code}]) for code in ("mc_no_spread", "mc_frozen_stat_param")}

    on_run, control_run, flat_run = check(grid), check(control), check(flat)
    try:
        drift_n = reduce(partial, control)["drift"][f"{lost[0]}/vbias={lost[3]}"]["n"]
    except KeyError:
        drift_n = None
    result = reduce(grid, control)
    r = rows(result, 2.0)
    amp = max(p["worst_mv"] for p in result["points"])
    drift_pct = max(d["mean_plus_3sigma_mv"] for d in result["drift"].values()) / 650 * 100

    cases = {
        "full run is labelled Monte Carlo": on_run.returncode == 0 and "Monte Carlo result" in on_run.stdout,
        "mismatch-off control is refused": control_run.returncode == 1 and "NOT a Monte Carlo result" in control_run.stderr,
        "control is refused for zero sigma": "sigma is zero" in control_run.stderr,
        "zero sigma alone is refused": flat_run.returncode == 1 and "sigma is zero" in flat_run.stderr,
        "switch off alone is refused": any("mismatch is off" in p for p in monte_carlo_problems(off)),
        "199 samples are refused": any("fewer than" in p for p in monte_carlo_problems(short)),
        "errored unit is not a good sample": any("fewer than" in p for p in monte_carlo_problems(errored)),
        "drift skips a sample absent at one point": drift_n == MIN_SAMPLES,
        "a grid with no points is refused": check(empty).returncode == 1,
        "a grid with one point is refused": check(one_point).returncode == 1,
        "a grid missing one point is refused": any("are missing" in p for p in monte_carlo_problems(one_lost)),
        "an unrequested point is refused": any("not requested" in p for p in monte_carlo_problems(extra)),
        "another mismatch switch is refused": any("mismatch_param" in p for p in monte_carlo_problems(wrong_switch)),
        "inactive MOS mismatch is refused": any("MOS mismatch" in p for p in monte_carlo_problems(inactive)),
        "klt sim spread warnings are refused": all(any(code in p for p in monte_carlo_problems(d))
                                                   for code, d in warned.items()),
        "Row 4 and 7 arithmetic": (math.isclose(r["row7"]["sum_mv"], amp + 2.0)
                                   and math.isclose(r["row4"]["hand_total_r1_pct"], 4.73 - 3 / 6.5 + drift_pct)
                                   and math.isclose(r["row4"]["hand_total_r2_pct"], 5.02 - 3 / 6.5 + drift_pct)),
    }
    for name, ok in cases.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return 0 if all(cases.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
