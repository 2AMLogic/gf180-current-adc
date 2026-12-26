#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write the schematic-to-extracted decks and `klt sim` requests (issue #70).

Stimulus, corners and measurements are read from the committed benches, never restated. Each
deck here is a committed deck with the macro include swapped (extracted side) and a header line;
each request is that deck's committed request pointed at the new deck:

    floor-schematic, floor-extracted     sim/floor/floor.tol.spice, the 90 units of floor.tol.request.json
    floor-check-schematic, floor-check-extracted   sim/floor/floor.halftol.spice, the typical 125 C 3.3 V units
    transfer-extracted                   sim/transfer/transfer.spice and transfer.request.json

The floor benches are the ones issue #67 tightened: the tolerances live in the deck, the same on
both sides. `transfer` keeps the simulator defaults its committed schematic report ran with.
Run from the repository root: python3 sim/pex/gen_pex_requests.py
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SIM = HERE.parent
sys.path.insert(0, str(SIM))
from solver_options import ASSIGNMENT, ORDERED_LINE  # noqa: E402

SCHEMATIC = "../../design/current_adc_macro.spice"
EXTRACTED = "../../layout/pex/current_adc_macro.pex.sim.spice"
LEVELS = {"schematic": SCHEMATIC, "extracted": EXTRACTED}


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"expected exactly one {old!r} in the committed deck")
    return text.replace(old, new)


def deck(bench, source, level="schematic"):
    text = swap((SIM / bench / source).read_text(), SCHEMATIC, LEVELS[level])
    note = (f"* {level} side of the #70 comparison; written by gen_pex_requests.py from "
            f"../{bench}/{source}, the macro include swapped and nothing else.\n")
    return note + text


def request(bench, source, keep=None):
    r = json.loads((SIM / bench / source).read_text())
    if keep:
        r["corners"]["units"] = [u for u in r["corners"]["units"] if keep(u)]
        if not r["corners"]["units"]:
            raise SystemExit(f"{bench}/{source}: no unit kept")
        r["measurements"] = [m for m in r["measurements"] if "derive" not in m]
    # 300 s per corner (10 units per job: 10 x 300 + 120 s, inside the fleet's 3600 s job ceiling);
    # transfer keeps the 120 s default its committed run had.
    r["options"]["timeout_s"] = 300 if bench == "floor" else 120
    r["batch"] = {"max_units_per_job": 10 if bench == "floor" else 25, "max_concurrent_jobs": 3}
    return r


def write(name, deck_text, req):
    (HERE / f"{name}.spice").write_text(deck_text)
    req["netlist"] = f"{name}.spice"
    (HERE / f"{name}.request.json").write_text(json.dumps(req, indent=2) + "\n")


def typical_hot(u):
    return u["process"]["name"] == "typical" and u["temperature_c"] == 125 and u["supply_v"]["vdd"] == 3.3


def tolerances(text):
    """`reltol`, `vntol`, `abstol` of a deck's one tolerance line, as floats."""
    lines = ORDERED_LINE.findall(text)
    if len(lines) != 1:
        raise SystemExit(f"expected one tolerance line, found {len(lines)}")
    return {k: float(v) for k, v in ASSIGNMENT.findall(lines[0])}


FLOOR_TOL = tolerances((SIM / "floor" / "floor.tol.spice").read_text())
CHECK_TOL = tolerances((SIM / "floor" / "floor.halftol.spice").read_text())

if __name__ == "__main__":
    for level in LEVELS:
        write(f"floor-{level}", deck("floor", "floor.tol.spice", level), request("floor", "floor.tol.request.json"))
        write(f"floor-check-{level}", deck("floor", "floor.halftol.spice", level),
              request("floor", "floor.tol.request.json", typical_hot))
    write("transfer-extracted", deck("transfer", "transfer.spice", "extracted"), request("transfer", "transfer.request.json"))
