#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The schematic netlist as DR-0007 corrected it, at the corner `probe_switch_junction.py` read.

Before DR-0007 `design/current_adc_macro.spice` declared the three switches' junctions smaller
than the layout draws, and the schematic floor read 23 % under the extracted one (README.md,
floor). DR-0007 sets the declarations to the drawn sizes. This runs `floor-schematic.spice`, the
committed bench deck whose macro include is that file and nothing else, on the typical, 125 C,
3.3 V units with the clocks stopped and running, once each, locally. The reports are kept with the
other local reports, and the request is committed, so `summarize_pex.py` holds each report to the
deck and the macro in the tree.
Run from the repository root: python3 sim/pex/run_schematic_dr0007.py
"""
import json
import tempfile

import gen_pex_requests as g
import run_typical_local as rtl

HERE = rtl.HERE
NAME = "schematic-dr0007"


def request():
    """The 90-unit `floor-schematic` request kept to its two typical, 125 C, 3.3 V units, run locally."""
    req = json.loads((HERE / "floor-schematic.request.json").read_text())
    req.update(backend="local", netlist="floor-schematic.spice")
    req.pop("batch")
    req["corners"]["units"] = [u for u in req["corners"]["units"] if g.typical_hot(u)]
    req["measurements"] = [m for m in req["measurements"] if "derive" not in m]
    if sorted(u["supply_v"]["vclkhi"] for u in req["corners"]["units"]) != [0, 3.3]:
        raise SystemExit("expected the typical, 125 C, 3.3 V units with the clocks stopped and running")
    return json.dumps(req, indent=2) + "\n"


def main():
    (HERE / f"{NAME}.request.json").write_text(request())
    units = json.loads((HERE / f"{NAME}.request.json").read_text())["corners"]["units"]
    for n, unit in enumerate(units):
        out = HERE / "local" / f"{NAME}.{n}.report.json"
        if not out.exists():
            with tempfile.TemporaryDirectory() as tmp:
                report = rtl.run(NAME, unit, tmp)
            out.write_text(json.dumps(report, indent=1) + "\n")
        corner = json.loads(out.read_text())["corners"][0]
        print(NAME, corner["corner_id"], corner["status"], {m["name"]: m.get("value") for m in corner["measurements"]})


if __name__ == "__main__":
    main()
