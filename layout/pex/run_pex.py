#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract `current_adc_macro` with parasitics, through the klt pinned in `layout/toolchain.json`.

Two passes: the first names the integrator nets (they are anonymous in the layout) by matching
the extracted netlist to the schematic; the second repeats the extraction with those nets as
`--critical-net`, so their same-layer (lateral) coupling is computed too. Writes the raw
netlist, the klt report, the renamed bench view and `check.json` into `layout/pex/`.
Run from the repository root: python3 layout/pex/run_pex.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import check_pex as cp

KLAYOUT_PIN = "0.30.13"  # the engine version the pinned klt was tested with
OPTIONS = [
    "--deck", "gf180mcu", "--top", cp.TOP, "--parasitics", "--pdk", "gf180mcuD",
    "--deck-option", "metal_top=11K", "--deck-option", "poly_res=1k",
    "--substrate-tie-ohms", "0", "--pins", ",".join(cp.PINS),
]


def extract(netlist: str, extra: list[str]) -> str:
    pin = json.loads((cp.REPO_ROOT / "layout" / "toolchain.json").read_text())["klt_install"]
    cmd = ["uvx", "--with", f"klayout=={KLAYOUT_PIN}", "--from", pin, "klt", "extract",
           str(cp.GDS.relative_to(cp.REPO_ROOT)), *OPTIONS, *extra, "-o", netlist, "--format", "json"]
    proc = subprocess.run(cmd, cwd=cp.REPO_ROOT, capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(f"klt extract exited {proc.returncode}:\n{proc.stdout[-2000:]}{proc.stderr[-2000:]}")
    return proc.stdout


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        first = Path(tmp) / "first.spice"
        extract(str(first), [])
        _, mapping = cp.compare(cp.REFERENCE.read_text(), first.read_text())
    raw_name = {v: k for k, v in mapping.items()}
    critical = [a for net in cp.INTEGRATOR_NETS for a in ("--critical-net", raw_name[net])]
    report = extract(str(cp.RAW.relative_to(cp.REPO_ROOT)), critical)
    home = str(Path.home())
    cp.REPORT.write_text(report.replace(str(cp.REPO_ROOT) + "/", "").replace(home, "~"))
    return cp.main(["--write"])


if __name__ == "__main__":
    sys.exit(main())
