#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write the schematic-to-extracted decks and `klt sim` requests (issue #70).

Stimulus, corners and measurements are read from the committed schematic benches, never
restated: each deck is `sim/<bench>/<bench>.spice` with the macro include swapped (extracted
side) and each request is `sim/<bench>/<bench>.request.json` pointed at it. The floor bench
also sets solver tolerances, on the schematic and the extracted side alike; the transfer bench
keeps the simulator defaults its committed schematic report ran with.
Run from the repository root: python3 sim/pex/gen_pex_requests.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SIM = HERE.parent
SCHEMATIC = "../../design/current_adc_macro.spice"
EXTRACTED = "../../layout/pex/current_adc_macro.pex.sim.spice"
GMIN = ".options gmin=1e-18"
FLOOR_TOL = {"reltol": "1e-6", "vntol": "1e-7", "abstol": "1e-15"}
CHECK_TOL = {"reltol": "5e-7", "vntol": "5e-8", "abstol": "5e-16"}  # halved: convergence check
LEVELS = {"schematic": SCHEMATIC, "extracted": EXTRACTED}


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"expected exactly one {old!r} in the schematic deck")
    return text.replace(old, new)


def deck(bench, level, tol=None):
    text = swap((SIM / bench / f"{bench}.spice").read_text(), SCHEMATIC, LEVELS[level])
    if tol:
        text = swap(text, GMIN, GMIN + "".join(f" {k}={v}" for k, v in tol.items()))
    note = f"* {level} side of the #70 comparison; written by gen_pex_requests.py from ../{bench}/{bench}.spice.\n"
    return note + text


def request(bench, netlist, keep=None):
    r = json.loads((SIM / bench / f"{bench}.request.json").read_text())
    r["netlist"] = netlist
    r["options"]["timeout_s"] = 300 if bench == "floor" else 120
    r["batch"] = {"max_units_per_job": 10 if bench == "floor" else 25, "max_concurrent_jobs": 3}
    if keep:
        r["corners"]["units"] = [u for u in r["corners"]["units"] if keep(u)]
        r["measurements"] = [m for m in r["measurements"] if "derive" not in m]
    return r


def write(name, deck_text, req):
    (HERE / f"{name}.spice").write_text(deck_text)
    req["netlist"] = f"{name}.spice"
    (HERE / f"{name}.request.json").write_text(json.dumps(req, indent=2) + "\n")


def typical_hot(u):
    return u["process"]["name"] == "typical" and u["temperature_c"] == 125 and u["supply_v"]["vdd"] == 3.3


for level in LEVELS:
    write(f"floor-{level}", deck("floor", level, FLOOR_TOL), request("floor", ""))
    write(f"floor-check-{level}", deck("floor", level, CHECK_TOL), request("floor", "", typical_hot))
write("transfer-extracted", deck("transfer", "extracted"), request("transfer", ""))
