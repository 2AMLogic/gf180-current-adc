#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The amplifier-offset summary must label only a mismatch-on, non-zero-sigma, full-size run as Monte Carlo.

The fixtures are synthesized here (no fleet report is needed); their values are arbitrary and are
not offset figures. Run from the repository root: python3 sim/test_summarize_amp_offset.py.
The working tree is not written.
"""
import copy
import gzip
import json
import pathlib
import subprocess
import sys
import tempfile

from summarize_amp_offset import MIN_SAMPLES, monte_carlo_problems, reduce

SCRIPT = pathlib.Path(__file__).resolve().parent / "summarize_amp_offset.py"
TEMPS = (27, 125)


def report(scale, samples, value):
    """A `klt sim` report with the fields the reducer reads: 2 PVT points, `value(i, temp)` in mV."""
    corners = [{"process": {"name": "typical"}, "supply_v": {"vdd": 3.3, "vbias": 0.9}, "temperature_c": t,
                "status": "pass", "monte_carlo": {"sample_index": i, "seed": 1000 + i},
                "measurements": [{"name": "vos_mv", "value": value(i, t)}]}
               for t in TEMPS for i in range(samples)]
    return {"environment": {"monte_carlo": {"seed": 1, "seed_scope": "shared", "mismatch_scale": scale}},
            "corners": corners}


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
    partial["corners"] = [c for c in partial["corners"]
                          if (c["temperature_c"], c["monte_carlo"]["sample_index"]) != (125, 3)]

    on_run, control_run, flat_run = check(grid), check(control), check(flat)
    try:
        drift_n = reduce(partial, control)["drift"]["typical/vbias=0.9"]["n"]
    except KeyError:
        drift_n = None

    cases = {
        "full run is labelled Monte Carlo": on_run.returncode == 0 and "Monte Carlo result" in on_run.stdout,
        "mismatch-off control is refused": control_run.returncode == 1 and "NOT a Monte Carlo result" in control_run.stderr,
        "control is refused for zero sigma": "sigma is zero" in control_run.stderr,
        "zero sigma alone is refused": flat_run.returncode == 1 and "sigma is zero" in flat_run.stderr,
        "switch off alone is refused": any("mismatch is off" in p for p in monte_carlo_problems(off)),
        "199 samples are refused": any("fewer than" in p for p in monte_carlo_problems(short)),
        "errored unit is not a good sample": any("fewer than" in p for p in monte_carlo_problems(errored)),
        "drift skips a sample absent at one point": drift_n == MIN_SAMPLES,
    }
    for name, ok in cases.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return 0 if all(cases.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
