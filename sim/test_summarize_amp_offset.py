#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The amplifier-offset summary must label only a mismatch-on, non-zero-sigma, full-size run as Monte Carlo.

Run from the repository root: python3 sim/test_summarize_amp_offset.py. The working tree is not written.
"""
import copy
import gzip
import json
import pathlib
import subprocess
import sys
import tempfile

from summarize_amp_offset import BENCH, load, monte_carlo_problems

SCRIPT = pathlib.Path(__file__).resolve().parent / "summarize_amp_offset.py"


def check(path):
    return subprocess.run([sys.executable, str(SCRIPT), "--check", str(path)], capture_output=True, text=True, check=False)


def main():
    grid = load(BENCH / "report.json.gz")

    flat = copy.deepcopy(grid)  # mismatch declared on, but nothing varied
    for c in flat["corners"]:
        c["measurements"][0]["value"] = 0.5
    off = copy.deepcopy(grid)  # spread present, but the switch is declared off
    off["environment"]["monte_carlo"]["mismatch_scale"] = 0.0
    short = copy.deepcopy(grid)
    short["corners"] = [c for c in short["corners"] if c["monte_carlo"]["sample_index"] < 199]

    control = check(BENCH / "control.report.json.gz")
    with tempfile.TemporaryDirectory() as tmp:
        junk = pathlib.Path(tmp) / "flat.json.gz"
        with gzip.open(junk, "wt") as f:
            json.dump(flat, f)
        flat_run = check(junk)

    cases = {
        "grid is labelled Monte Carlo": monte_carlo_problems(grid) == [],
        "mismatch-off control is refused": control.returncode == 1 and "NOT a Monte Carlo result" in control.stderr,
        "control is refused for zero sigma": "sigma is zero" in control.stderr,
        "zero sigma alone is refused": flat_run.returncode == 1 and "sigma is zero" in flat_run.stderr,
        "switch off alone is refused": any("mismatch is off" in p for p in monte_carlo_problems(off)),
        "199 samples are refused": any("fewer than" in p for p in monte_carlo_problems(short)),
    }
    for name, ok in cases.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return 0 if all(cases.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
