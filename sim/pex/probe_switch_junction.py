#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Why the extracted floor read higher than the schematic's before DR-0007: the three switch junctions.

The extracted netlist gives the reset, range and park switches their drawn junctions
(`AS=AD=1P`, `PS=PD=4U`); until DR-0007 `design/current_adc_macro.spice` declared `ad=as=0.75p`,
`pd=ps=3.5u`, and LVS does not compare them. This writes a copy of the bench netlist with only
those twelve tokens set to those earlier declarations, a deck and a one-unit request beside the
others, and runs the typical, 125 C, 3.3 V, clocks-stopped unit of `floor-extracted` on it, once.
The report is kept with the other local reports; the copy and the request are committed, so the
report's hashes are checkable from the tree. DR-0007 since set the schematic's declarations to the
drawn sizes, so the copy's junctions are no longer what the schematic declares; it stays as the
record of why the earlier schematic read 23 % low, and nothing here is regenerated.
Run from the repository root: python3 sim/pex/probe_switch_junction.py
"""
import json
import re
import tempfile

import gen_pex_requests as g
import run_typical_local as rtl

HERE = rtl.HERE
NAME = "switch-junction"
SOURCE = rtl.ROOT / "layout" / "pex" / "current_adc_macro.pex.sim.spice"
DRAWN = {"AS": "1P", "AD": "1P", "PS": "4U", "PD": "4U"}
DECLARED = {"AS": "0.75P", "AD": "0.75P", "PS": "3.5U", "PD": "3.5U"}
SWITCH = re.compile(r"nfet_03v3 L=2U W=1U ")


def netlist():
    """The bench netlist with the three switches' junctions set to the schematic's declared ones."""
    lines, out, changed, i = SOURCE.read_text().splitlines(), [], 0, 0
    while i < len(lines):
        card = [lines[i]]
        while i + 1 < len(lines) and lines[i + 1].startswith("+"):
            i += 1
            card.append(lines[i])
        i += 1
        if SWITCH.search(card[0]):
            text = "\n".join(card)
            for key, drawn in DRAWN.items():
                text, n = re.subn(rf"\b{key}={drawn}\b", f"{key}={DECLARED[key]}", text)
                if n != 1:
                    raise SystemExit(f"a switch card carries {key}={drawn} {n} times")
            card, changed = text.split("\n"), changed + 1
        out += card
    if changed != 3:
        raise SystemExit(f"{changed} switch cards in {SOURCE.name}, expected 3")
    head = (f"* {SOURCE.name} with the junctions of its three switches set to the schematic's declared "
            f"values; written by probe_switch_junction.py; do not edit.\n")
    return head + "\n".join(out) + "\n"


def deck():
    """`floor-extracted.spice` with its include pointed at the probe netlist."""
    text = g.swap(g.deck("floor", "floor.tol.spice", "extracted"), g.EXTRACTED, f"{NAME}.pex.sim.spice")
    head = f"* {NAME} probe: floor-extracted.spice with the macro include swapped; written by probe_switch_junction.py.\n"
    return head + text.split("\n", 1)[1]


def main():
    (HERE / f"{NAME}.pex.sim.spice").write_text(netlist())
    (HERE / f"{NAME}.spice").write_text(deck())
    req = json.loads((HERE / "floor-extracted.request.json").read_text())
    req.update(backend="local", netlist=f"{NAME}.spice")
    req.pop("batch")
    req["corners"]["units"] = [u for u in req["corners"]["units"] if g.typical_hot(u) and u["supply_v"]["vclkhi"] == 0]
    req["measurements"] = [m for m in req["measurements"] if "derive" not in m]
    if len(req["corners"]["units"]) != 1:
        raise SystemExit("expected one typical, 125 C, 3.3 V, clocks-stopped unit")
    (HERE / f"{NAME}.request.json").write_text(json.dumps(req, indent=2) + "\n")
    out = HERE / "local" / f"{NAME}.0.report.json"
    if not out.exists():
        with tempfile.TemporaryDirectory() as tmp:
            report = rtl.run(NAME, req["corners"]["units"][0], tmp)
        out.write_text(json.dumps(report, indent=1) + "\n")
    corner = json.loads(out.read_text())["corners"][0]
    print(NAME, corner["corner_id"], corner["status"], {m["name"]: m.get("value") for m in corner["measurements"]})


if __name__ == "__main__":
    main()
