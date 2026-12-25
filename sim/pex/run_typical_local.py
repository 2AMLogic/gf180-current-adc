#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The typical corner of issue #70 as single local `klt sim` units, one at a time.

This is the issue's "start with one typical corner" step. It is not the PVT grid: the grids are
the `*.request.json` files here, for the batch fleet (README.md). Floor: typical, 125 C, 3.3 V,
clocks stopped and running, schematic and extracted, at the tolerances of `../floor/floor.tol.spice`
and at the halved ones. Transfer: typical, 27 C, 3.3 V, the five bench currents, on the extracted
netlist (the schematic side is the committed `../transfer/report.json`). Each unit's report is
written to `local/<request>.<n>.report.json`; a unit that already has one is not run again.
Run from the repository root: python3 sim/pex/run_typical_local.py
"""
import json
import pathlib
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
UNIT = HERE / "_unit.request.json"


def typical(t):
    return lambda u: (u["process"]["name"] == "typical" and u["temperature_c"] == t
                      and u["supply_v"]["vdd"] == 3.3)


def run(name, unit, tmp):
    """One unit of the committed request `name`, locally; returns its report."""
    req = json.loads((HERE / f"{name}.request.json").read_text())
    req.pop("batch", None)
    req["backend"] = "local"
    req["corners"]["units"] = [unit]
    req["measurements"] = [m for m in req["measurements"] if "derive" not in m]
    UNIT.write_text(json.dumps(req))
    try:
        proc = subprocess.run(["klt", "sim", str(UNIT.relative_to(ROOT)), "--backend", "local",
                               "--format", "json", "-o", tmp], cwd=ROOT, capture_output=True, text=True,
                              timeout=req["options"]["timeout_s"] + 120)
    finally:
        UNIT.unlink()
    report = json.loads(proc.stdout)
    corners = report["corners"]
    if proc.returncode not in (0, 3) or len(corners) != 1:
        raise SystemExit(f"{name}: klt sim exited {proc.returncode}: {proc.stderr[-500:]}")
    ran = corners[0]
    if (ran["process"], ran["temperature_c"], ran["supply_v"]) != (unit["process"]["name"], unit["temperature_c"], unit["supply_v"]):
        raise SystemExit(f"{name}: the report is for {ran['corner_id']}, not the requested unit")
    return report


def main():
    names = [f"floor{c}-{level}" for c in ("", "-check") for level in ("schematic", "extracted")]
    out = HERE / "local"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name in names + ["transfer-extracted"]:
            req = json.loads((HERE / f"{name}.request.json").read_text())
            units = [u for u in req["corners"]["units"] if typical(27 if name.startswith("transfer") else 125)(u)]
            for n, unit in enumerate(units):
                path = out / f"{name}.{n}.report.json"
                if path.exists():
                    continue
                report = run(name, unit, tmp)
                path.write_text(json.dumps(report, indent=1) + "\n")
                c = report["corners"][0]
                print(name, c["corner_id"], c["status"], f"{c['runtime_s']:.1f} s",
                      {m["name"]: m.get("value") for m in c["measurements"]}, flush=True)


if __name__ == "__main__":
    main()
