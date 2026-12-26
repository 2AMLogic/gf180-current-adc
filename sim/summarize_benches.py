#!/usr/bin/env python3
"""Reduce the committed bench reports to `values.json` (value per corner and measurement)
and print the per-bench summary tables used in the bench READMEs.
Each bench publishes its `values.json` once, after its reductions and summary have succeeded,
so a report a bench cannot reduce leaves the previous file in place.
A bench that also has a `tol.report.json` (the run on `<bench>.tol.spice`, which sets the solver tolerances, issue #67)
gets a `values.tol.json` beside it, each reading marked against the solver band computed from those
tolerances; `report.json` and `values.json` are reduced as before.
Run from the repository root: python3 sim/summarize_benches.py"""
import hashlib
import json
import pathlib
import collections
import re

from nominal_values import C_R1, C_R2, FLOOR_RES_A
from transfer_timing import trip_time_ps
import transfer_vbias_grid

HERE = pathlib.Path(__file__).resolve().parent


def load(b, name="report.json"):
    r = json.loads((HERE / b / name).read_text())
    if b == "transfer-vbias":
        transfer_vbias_grid.check_report(r)
    rows = []
    for c in r["corners"]:
        m = {x["name"]: x.get("value") for x in c["measurements"]}
        rows.append({"corner_id": c["corner_id"], "process": c["process"], "temperature_c": c["temperature_c"],
                     "supply_v": c["supply_v"], "status": c["status"], "values": m})
    return rows


def publish(b, rows, name="values.json"):
    (HERE / b / name).write_text(json.dumps(rows, indent=1) + "\n")


def pname(p):
    return p["name"] if isinstance(p, dict) else p


def floor():
    rows = load("floor")
    for r in rows:  # a reading under the bench resolution is "below floor", never a value
        i = r["values"]["i_in_floor"]
        r["reading"] = "below floor" if abs(i) < FLOOR_RES_A else f"{i:.3e} A"
    out = collections.defaultdict(dict)
    for r in rows:
        k = (pname(r["process"]), r["temperature_c"], r["supply_v"]["vdd"])
        out[k]["on" if r["supply_v"]["vclkhi"] > 0 else "off"] = r["values"]["i_in_floor"]
    print("floor: i_in_floor A, clocks off / on / kickback(on-off)")
    for T in (-40, 27, 125):
        sel = {k: v for k, v in out.items() if k[1] == T}
        off = [abs(v["off"]) for v in sel.values()]; on = [abs(v["on"]) for v in sel.values()]
        kb = [v["on"] - v["off"] for v in sel.values()]
        worst_on = max(sel.items(), key=lambda kv: abs(kv[1]["on"]))
        worst_off = max(sel.items(), key=lambda kv: abs(kv[1]["off"]))
        print(f" T={T}: |off| max {max(off):.3e} (min {min(off):.3e}) at {worst_off[0]}; |on| max {max(on):.3e} min {min(on):.3e} at {worst_on[0]}; "
              f"kickback {min(kb):.3e}..{max(kb):.3e}; below-floor(<{FLOOR_RES_A:.0e}) off {sum(a<FLOOR_RES_A for a in off)}/{len(off)} on {sum(a<FLOOR_RES_A for a in on)}/{len(on)}")
    publish("floor", rows)


def transfer_rows(bench):
    rows = load(bench)
    for r in rows:
        s, v = r["supply_v"], r["values"]
        # 0.05 V is thr_a - vbias in transfer.spice.
        v["t_trip_pred_s"] = v["t_a"] + (s["vdd"] / 2 - s["vbias"] - 0.05) / v["ramp_v_per_s"]
        trip_time_ps(r)
    return rows


def vbias_replay_inputs():
    """Read the published values and verify each against its passing analog report."""
    rows = transfer_rows("transfer-vbias")
    units = json.loads((HERE / "transfer-vbias" / "values.json").read_text())
    transfer_vbias_grid.check_corners(units, rows)
    by_id = {r["corner_id"]: r for r in rows}
    for unit in units:
        if unit != by_id.get(unit["corner_id"]):
            trip_time_ps(unit)  # retain the corner-specific diagnostic for a missing crossing
            raise ValueError(f"{unit['corner_id']}: values.json differs from the reduction of report.json")
    return units


def transfer(bench="transfer"):
    """`transfer` and `transfer-vbias` (the same deck at the `vbias` ends) reduce alike."""
    rows = transfer_rows(bench)
    print(f"{bench}: i_eff/iin and trip time vs ideal")
    by = collections.defaultdict(list)
    for r in rows:
        s = r["supply_v"]; v = r["values"]
        c = C_R2 if s["vr2sel"] else C_R1
        ieff = c * v["ramp_v_per_s"]
        ideal_ratio = ieff / (s["viin_na"] * 1e-9)
        by[(s["viin_na"], s["vr2sel"])].append((ideal_ratio, v.get("t_trip_sim"), r["corner_id"], v["t_trip_pred_s"]))
    for (i, r2sel), rs in sorted(by.items()):
        rr = [x[0] for x in rs]
        tt = [x[1] for x in rs if x[1] is not None]
        pp = [x[3] for x in rs]
        print(f" iin={i} nA {'R2' if r2sel else 'R1'}: C_nom*slope/iin {min(rr):.4f}..{max(rr):.4f}  (n={len(rr)}); simulated trip time {('%.3e..%.3e s (n=%d)' % (min(tt), max(tt), len(tt))) if tt else 'not reached in 1.2 ms'}")
        print(f"   predicted trip (window slope, extrapolated) {min(pp):.3e}..{max(pp):.3e} s")
    publish(bench, rows)


def input_node():
    rows = load("input-node")
    by = collections.defaultdict(list)
    for r in rows:
        s = r["supply_v"]
        by[(s["viin_na"])].append((r["values"]["dv_in_mv"], r["corner_id"]))
    print("input-node: v(i_in)-vbias (mV) at amp_out = vbias+100 mV")
    for i in sorted(by):
        d = [x[0] for x in by[i]]
        print(f" iin={i} nA: {min(d):+.3f}..{max(d):+.3f} mV (n={len(d)})")
    publish("input-node", rows)


def comparator():
    rows = load("comparator")
    print("comparator: offset (mV) and delay (ns) by supply/vinn")
    by = collections.defaultdict(list)
    for r in rows:
        s = r["supply_v"]
        by[(s["vdd"], s["vvinn"])].append((r["values"]["offset_v"], r["values"]["delay_s"], pname(r["process"]), r["temperature_c"]))
    for k in sorted(by):
        o = [x[0] * 1e3 for x in by[k]]; d = [x[1] * 1e9 for x in by[k]]
        print(f" vdd={k[0]} vinn={k[1]}: offset {min(o):+.3f}..{max(o):+.3f} mV; delay {min(d):.3f}..{max(d):.3f} ns (n={len(o)})")
    publish("comparator", rows)


# ---- tightened-tolerance runs -------------------------------------------------
TOL_NAMES = ("reltol", "vntol", "abstol")


def tolerances(b, report="tol.report.json", name=None):
    """`reltol`, `vntol` and `abstol` as recorded for a report: read from the deck `name` (default
    the tightened deck), and only if that deck is the one the report ran (`environment.netlist_sha256`)."""
    name = name or f"{b}.tol.spice"
    deck = (HERE / b / name).read_bytes()
    ran = json.loads((HERE / b / report).read_text())["environment"]["netlist_sha256"]
    if hashlib.sha256(deck).hexdigest() != ran:
        raise ValueError(f"{b}/{report}: {name} is not the deck this report ran, so its tolerances are not recorded")
    found = dict(re.findall(r"\b(reltol|vntol|abstol)=(\S+)", "\n".join(
        line for line in deck.decode().splitlines() if line.startswith(".options"))))
    if set(found) != set(TOL_NAMES):
        raise ValueError(f"{name} does not set all of {', '.join(TOL_NAMES)}")
    return {k: float(found[k]) for k in TOL_NAMES}


def voltage_band(v, tol):
    """ngspice's convergence band on a node at `v` volts."""
    return tol["reltol"] * abs(v) + tol["vntol"]


def reading_band(b, row, tol):
    """(reading, its solver band), both in the reading's own unit."""
    v, s = row["values"], row["supply_v"]
    if b == "floor":  # A: the band on the readout node over the 100 us window across C_R1, never under abstol
        band = C_R1 * voltage_band(max(abs(v["v_a"]), abs(v["v_b"])), tol) / 100e-6
        return v["i_in_floor"], max(band, tol["abstol"])
    if b == "input-node":  # mV
        return v["dv_in_mv"], voltage_band(v["v_in_at_ramp"], tol) * 1e3
    return v["offset_v"], voltage_band(s["vvinn"], tol)  # comparator, V


def resolution(reading, band):
    """A reading inside its solver band is the simulator's own difference, not a resolved value."""
    return "resolved" if abs(reading) > band else "unresolved"


def tightened(b):
    if not (HERE / b / "tol.report.json").exists():
        return
    tol = tolerances(b)
    rows = load(b, "tol.report.json")
    failed = [r["corner_id"] for r in rows if r["status"] != "pass"]
    for r in rows:
        if r["corner_id"] in failed:  # a corner that did not solve has no reading to mark
            continue
        reading, band = reading_band(b, r, tol)
        r["solver_band"] = band
        r["solver"] = resolution(reading, band)
        if b == "floor":  # the bench-resolution rule is unchanged
            r["reading"] = "below floor" if abs(reading) < FLOOR_RES_A else f"{reading:.3e} A"
    good = [r for r in rows if r["corner_id"] not in failed]
    n = collections.Counter(r["solver"] for r in good)
    print(f"{b} (tightened tolerances {', '.join(f'{k}={tol[k]:g}' for k in TOL_NAMES)}): "
          f"{n['resolved']} above the solver band, {n['unresolved']} not, {len(failed)} failed (of {len(rows)})")
    for c in failed:
        print(f"  failed: {c}")
    if b == "floor":
        for T in (-40, 27, 125):
            for on in (False, True):
                sel = [r for r in good if r["temperature_c"] == T and (r["supply_v"]["vclkhi"] > 0) == on]
                i = [r["values"]["i_in_floor"] for r in sel]
                print(f" T={T} clocks {'on' if on else 'off'}: {min(i):+.3e}..{max(i):+.3e} A; "
                      f"below floor {sum(abs(x) < FLOOR_RES_A for x in i)}/{len(i)}; above band {sum(r['solver'] == 'resolved' for r in sel)}/{len(i)}")
    elif b == "input-node":
        for cur in sorted({r["supply_v"]["viin_na"] for r in good}):
            sel = [r for r in good if r["supply_v"]["viin_na"] == cur]
            d = [r["values"]["dv_in_mv"] for r in sel]
            print(f" iin={cur} nA: {min(d):+.4f}..{max(d):+.4f} mV; above band {sum(r['solver'] == 'resolved' for r in sel)}/{len(sel)}")
    else:
        by = collections.defaultdict(list)
        for r in good:
            by[(r["supply_v"]["vdd"], r["supply_v"]["vvinn"])].append(r["values"])
        for k in sorted(by):
            o = [x["offset_v"] * 1e3 for x in by[k]]; d = [x["delay_s"] * 1e9 for x in by[k]]
            print(f" vdd={k[0]} vinn={k[1]}: offset {min(o):+.3f}..{max(o):+.3f} mV; delay {min(d):.3f}..{max(d):.3f} ns (n={len(o)})")
    halving(b, tol)
    publish(b, rows, "values.tol.json")


HALVING_MEASUREMENTS = {"floor": ["i_in_floor"], "comparator": ["offset_v", "delay_s"], "input-node": ["dv_in_mv"]}


def halving(b, tol):
    """Largest movement of each reading, on the typical control, when the tolerances are halved.
    Both control reports must have run the committed decks, and the halving deck's tolerances must
    be exactly half of `tol`."""
    if tolerances(b, "control.tol.report.json") != tol:
        raise ValueError(f"{b}: the control report did not run the grid's tolerances")
    halved = tolerances(b, "control.halftol.report.json", f"{b}.halftol.spice")
    if halved != {k: x / 2 for k, x in tol.items()}:
        raise ValueError(f"{b}.halftol.spice does not halve the tolerances of {b}.tol.spice")
    a = {r["corner_id"]: r["values"] for r in load(b, "control.tol.report.json")}
    h = {r["corner_id"]: r["values"] for r in load(b, "control.halftol.report.json")}
    if a.keys() != h.keys():
        raise ValueError(f"{b}: the control and halving reports do not hold the same corners")
    for m in HALVING_MEASUREMENTS[b]:
        diffs = [abs(a[c][m] - h[c][m]) for c in a if a[c][m] is not None and h[c][m] is not None]
        print(f" halving: {m} moves at most {max(diffs):.3e} over {len(diffs)}/{len(a)} control corners")


if __name__ == "__main__":
    floor(); transfer(); transfer("transfer-vbias"); input_node(); comparator()
    for bench in ("floor", "input-node", "comparator"):
        tightened(bench)
