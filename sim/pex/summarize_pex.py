#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reduce the #70 reports to `comparison.json`, the schematic-to-extracted value per corner.

Per request, a fleet report `reports/<request>.report.json` is read when there is one and
otherwise the local single-unit reports `local/<request>.<n>.report.json` (README.md); the
schematic side of the transfer bench is the committed `../transfer/report.json`. The floor
readings are marked with the solver band of `../summarize_benches.py` at the tolerances of the
deck each report ran. It refuses: a report whose recorded netlist hashes are not those of the
files in the tree (a fleet report also unless each worker verified the upload it ran), unless the
report names a version of a netlist that `SUPERSEDED` records, in which case `comparison.json`
says so beside the figures; a deck that is not what
`gen_pex_requests.py` writes from the committed bench decks, so the two sides of a pair share
stimulus and tolerances; and a pair run on different engines, models or PDK. The schematic as
DR-0007 corrected it (`run_schematic_dr0007.py`) is reduced the same way against the extracted
netlist, and must have run the macro in the tree.
    python3 sim/pex/summarize_pex.py            write `comparison.json` and print the tables
    python3 sim/pex/summarize_pex.py --check    exit 1 if `comparison.json` is not what this writes
"""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import probe_switch_junction  # noqa: E402
import run_schematic_dr0007  # noqa: E402
from gen_pex_requests import CHECK_TOL, EXTRACTED, FLOOR_TOL, LEVELS, deck  # noqa: E402
from nominal_values import C_R1, C_R2, FLOOR_RES_A  # noqa: E402
from summarize_benches import reading_band, resolution  # noqa: E402

GATE_A = 10e-12  # target-spec Row 6 candidate: extracted-simulation gate at 125 C, clocks and strobe running
CHECK = "floor-check-"
FLOOR_REQUESTS = ("floor-schematic", "floor-extracted", f"{CHECK}schematic", f"{CHECK}extracted")
SCHEMATIC_TRANSFER = ROOT / "sim" / "transfer" / "report.json"
MACRO = "design/current_adc_macro.spice"
CORRECTED = run_schematic_dr0007.NAME
# Versions of a netlist that committed reports ran on and the tree no longer holds. DR-0007 set the
# three switches' declared junctions in the macro to the drawn sizes (`0.75p` / `3.5u` to `1p` / `4u`).
# The schematic-side reports here and `../transfer/report.json` were run before it and are
# append-only: they are reduced as what they are, the pre-DR-0007 schematic, and `comparison.json`
# names that version beside their figures. A report on any other version of a file is refused.
SUPERSEDED = {
    MACRO: {"97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69": "pre-DR-0007"},
}


def fail(message):
    raise SystemExit(f"summarize_pex: {message}")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---- what was run -----------------------------------------------------------------------
def sources(name):
    """`("batch", [fleet report])` or `("local", the single-unit reports of request `name`)`."""
    fleet = HERE / "reports" / f"{name}.report.json"
    if fleet.is_file():
        return "batch", [fleet]
    return "local", sorted((HERE / "local").glob(f"{name}.*.report.json"),
                           key=lambda p: int(p.name.split(".")[-3]))


def verify(report, name, skip_deck=False):
    """Every repo file a report hashed is the file in the tree, or a version `SUPERSEDED` records; each fleet
    worker verified the upload it ran (it runs include-rewritten copies, so its own digests are not the
    client's). Returns {path: version} for what was read as an earlier version of its file."""
    earlier, closure = {}, report["environment"]["netlist_closure"]
    for n, entry in enumerate(closure):
        if entry.get("sha256") is None or (skip_deck and n == 0):
            continue
        path = ROOT / entry["path"]
        if not path.is_file():
            fail(f"{name}: {entry['path']} is missing")
        if sha256(path) != entry["sha256"]:
            version = SUPERSEDED.get(entry["path"], {}).get(entry["sha256"])
            if version is None:
                fail(f"{name}: {entry['path']} is not the file the report was run on")
            earlier[entry["path"]] = version
    remote = report["environment"].get("remote") or {}
    for job in remote.get("fleet", []) if isinstance(remote, dict) else []:
        if (job.get("netlist_closure_verified_by"), job.get("runner_compatibility"), job.get("state")) != ("worker", "match", "done"):
            fail(f"{name}: fleet job {job.get('job_id')} did not verify the uploaded netlists, match the client or finish")
    return earlier


def decks_are_generated():
    """Each deck here is a committed bench deck with the macro include swapped: same stimulus, same tolerances."""
    for level in LEVELS:
        for stem, source in ((f"floor-{level}", "floor.tol.spice"), (f"{CHECK}{level}", "floor.halftol.spice")):
            if (HERE / f"{stem}.spice").read_text() != deck("floor", source, level):
                fail(f"{stem}.spice is not ../floor/{source} with the macro include swapped")
    if (HERE / "transfer-extracted.spice").read_text() != deck("transfer", "transfer.spice", "extracted"):
        fail("transfer-extracted.spice is not ../transfer/transfer.spice with the macro include swapped")


def units(name):
    return json.loads((HERE / f"{name}.request.json").read_text())["corners"]["units"]


def load(name, skip_deck=False):
    """(origin, corners, environment, earlier netlists) of request `name`: its reports verified, all run in
    one environment."""
    origin, paths = sources(name)
    if not paths:
        fail(f"{name}: no report under reports/ or local/")
    corners, facts, earlier = [], None, {}
    for path in paths:
        report = json.loads(path.read_text())
        earlier.update(verify(report, f"{name}: {path.name}", skip_deck))
        if report["corner_count"] != len(report["corners"]) or not report["corners"]:
            fail(f"{name}: {path.name} holds {report['corner_count']} corners")
        for corner in report["corners"]:
            if corner["corner_id"] in {c["corner_id"] for c in corners}:
                fail(f"{name}: {corner['corner_id']} is reported twice")
        corners += report["corners"]
        env = report["environment"]
        here = (env["engine_version"], env["models_lib_sha256"], report["provenance"]["pdk"]["version"],
                report["provenance"]["klt_version"])
        if facts is not None and here != facts:
            fail(f"{name}: {path.name} ran on another engine, model library, PDK or client")
        facts = here
    return origin, corners, facts, earlier


# ---- floor --------------------------------------------------------------------------------
def floor_side(corner, tol):
    v = {m["name"]: m.get("value") for m in corner["measurements"]}
    s = corner["supply_v"]
    row = {"corner_id": corner["corner_id"], "process": corner["process"], "temperature_c": corner["temperature_c"],
           "vdd": s["vdd"], "clocks": "running" if s["vclkhi"] > 0 else "stopped", "status": corner["status"]}
    if corner["status"] != "pass" or v.get("i_in_floor") is None:
        return dict(row, i_in_A=None, reading="no result")
    reading, band = reading_band("floor", {"values": v, "supply_v": s}, tol)
    return dict(row, i_in_A=reading, solver_band_A=band, solver=resolution(reading, band),
                reading="below floor" if abs(reading) < FLOOR_RES_A else f"{reading:.4e} A")


def is_value(side):
    return side["reading"].endswith(" A")


def key(side):
    return side["process"], side["temperature_c"], side["vdd"], side["clocks"]


def compare(schematic, extracted):
    """One row per extracted corner, beside the schematic's; every extracted corner must be on the schematic side."""
    sch = {key(floor_side(c, FLOOR_TOL)): floor_side(c, FLOOR_TOL) for c in schematic}
    if len(sch) != len(schematic) or not {key(floor_side(c, FLOOR_TOL)) for c in extracted} <= set(sch):
        fail("floor: the two sides do not cover the same corners")
    rows = []
    for c in extracted:
        b = floor_side(c, FLOOR_TOL)
        a = sch[key(b)]
        row = {k: b[k] for k in ("corner_id", "process", "temperature_c", "vdd", "clocks")}
        row["schematic"], row["extracted"] = a, b
        row["extracted_over_schematic"] = b["i_in_A"] / a["i_in_A"] if is_value(a) and is_value(b) and a["i_in_A"] else None
        rows.append(row)
    return sorted(rows, key=lambda r: (r["temperature_c"], r["vdd"], r["clocks"], r["process"] != "typical", r["process"]))


def convergence(base, tight, level):
    """Each halved-tolerance unit against its FLOOR_TOL reading: converged when it moved by less than that band."""
    by_corner = {key(r[level]): r for r in base}
    out = []
    for corner in tight:
        b = floor_side(corner, CHECK_TOL)
        if key(b) not in by_corner:
            fail(f"{CHECK}{level}: {corner['corner_id']} has no reading at the floor tolerances")
        a = by_corner[key(b)][level]
        difference = None if a["i_in_A"] is None or b["i_in_A"] is None else b["i_in_A"] - a["i_in_A"]
        out.append({"level": level, "corner_id": corner["corner_id"], "i_in_A": a["i_in_A"],
                    "i_in_halved_tolerance_A": b["i_in_A"], "solver_band_A": a.get("solver_band_A"),
                    "difference_A": difference, "converged": None if difference is None else abs(difference) <= a["solver_band_A"]})
    return out


def gate(floor, request_units):
    """Row 6's extracted-simulation gate over the request's 125 C clocks-running units."""
    held = {(u["process"]["name"], u["supply_v"]["vdd"]) for u in request_units
            if u["temperature_c"] == 125 and u["supply_v"]["vclkhi"] > 0}
    if not held:
        fail("the floor request holds no 125 C clocks-running unit")
    rows = [r for r in floor if r["temperature_c"] == 125 and r["clocks"] == "running"]
    if not {(r["process"], r["vdd"]) for r in rows} <= held:
        fail("a 125 C clocks-running reading is not a unit of the floor request")
    values = [r["extracted"] for r in rows if is_value(r["extracted"])]
    below = sum(r["extracted"]["reading"] == "below floor" for r in rows)
    worst = max((abs(v["i_in_A"]) for v in values), default=None)
    if len(values) + below < len(held):
        verdict = "incomplete"
    else:
        verdict = "within limit" if worst is None or worst <= GATE_A else "exceeds limit"
    return {"limit_A": GATE_A, "request_units": len(held), "units_with_value": len(values), "units_below_floor": below,
            "units_without_result": len(held) - len(values) - below, "worst_extracted_abs_A": worst, "verdict": verdict}


def probe():
    """The switch-junction probe beside the two clocks-stopped readings of its corner (README.md, floor)."""
    name = "switch-junction"
    report = json.loads((HERE / "local" / f"{name}.0.report.json").read_text())
    verify(report, name)
    if (HERE / f"{name}.pex.sim.spice").read_text() != probe_switch_junction.netlist():
        fail(f"{name}.pex.sim.spice is not the bench netlist with the three switches' junctions set to the schematic's")
    if (HERE / f"{name}.spice").read_text() != probe_switch_junction.deck():
        fail(f"{name}.spice is not floor-extracted.spice with its include pointed at {name}.pex.sim.spice")
    corner = report["corners"][0]
    side = floor_side(corner, FLOOR_TOL)
    return {"unit": corner["corner_id"], "status": corner["status"], "i_in_A": side["i_in_A"], "reading": side["reading"]}


def kickback(floor):
    """Clocks running minus clocks stopped per corner and side, where both readings are values."""
    stopped = {(r["process"], r["temperature_c"], r["vdd"]): r for r in floor if r["clocks"] == "stopped"}
    out = []
    for r in floor:
        if r["clocks"] != "running" or (r["process"], r["temperature_c"], r["vdd"]) not in stopped:
            continue
        row = {"process": r["process"], "temperature_c": r["temperature_c"], "vdd": r["vdd"]}
        for side in ("schematic", "extracted"):
            a, b = stopped[(r["process"], r["temperature_c"], r["vdd"])][side], r[side]
            row[side + "_A"] = b["i_in_A"] - a["i_in_A"] if is_value(a) and is_value(b) else None
        out.append(row)
    return out


# ---- transfer ------------------------------------------------------------------------------
def transfer_side(corner, cap, iin):
    v = {m["name"]: m.get("value") for m in corner["measurements"]}
    ramp = v.get("ramp_v_per_s")
    return {"status": corner["status"], "ramp_v_per_s": ramp, "t_trip_sim_s": v.get("t_trip_sim"),
            "c_nom_slope_over_iin": None if ramp is None else cap * ramp / (iin * 1e-9)}


def transfer(schematic, extracted):
    sch = {c["corner_id"]: c for c in schematic}
    if not {c["corner_id"] for c in extracted} <= set(sch):
        fail("transfer: an extracted corner is not on the schematic side")
    rows = []
    for c in extracted:
        s = c["supply_v"]
        row = {"corner_id": c["corner_id"], "process": c["process"], "temperature_c": c["temperature_c"],
               "vdd": s["vdd"], "iin_nA": s["viin_na"], "range": "R2" if s["vr2sel"] else "R1"}
        for side, corner in (("schematic", sch[c["corner_id"]]), ("extracted", c)):
            row[side] = transfer_side(corner, C_R2 if s["vr2sel"] else C_R1, s["viin_na"])
        a, b = row["schematic"], row["extracted"]
        for key, name in (("ramp_v_per_s", "ramp_change_pct"), ("t_trip_sim_s", "t_trip_change_pct")):
            row[name] = None if not a[key] or not b[key] else 100 * (b[key] / a[key] - 1)
        rows.append(row)
    return sorted(rows, key=lambda r: (r["range"], r["iin_nA"], r["temperature_c"], r["vdd"], r["process"] != "typical", r["process"]))


# ---- reduce ---------------------------------------------------------------------------------
def reduce():
    decks_are_generated()
    sides, origin, facts, earlier = {}, {}, None, {}
    for name in (*FLOOR_REQUESTS, CORRECTED, "transfer-extracted"):
        origin[name], sides[name], env, sup = load(name)
        if facts is not None and env != facts:
            fail(f"{name} ran on another engine, model library, PDK or client than the rest")
        facts, earlier[name] = env, sup
    if earlier[CORRECTED] or (HERE / f"{CORRECTED}.request.json").read_text() != run_schematic_dr0007.request():
        fail(f"{CORRECTED}: not run on the netlists in the tree as run_schematic_dr0007.py requests them")
    extracted = sides["transfer-extracted"]

    schematic = json.loads(SCHEMATIC_TRANSFER.read_text())
    earlier["sim/transfer/report.json"] = verify(schematic, "sim/transfer/report.json", skip_deck=True)  # its deck predates two comment-only edits
    if (schematic["environment"]["engine_version"], schematic["environment"]["models_lib_sha256"],
            schematic["provenance"]["pdk"]["version"]) != env[:3]:
        fail("transfer: the schematic report ran on another engine, model library or PDK than the extracted one")
    as_run = {e.get("path"): e.get("sha256") for e in schematic["environment"]["netlist_closure"]}
    if as_run.get(MACRO) != sha256(ROOT / MACRO) and MACRO not in earlier["sim/transfer/report.json"]:
        fail("transfer: the schematic report was run on another macro netlist")

    floor = compare(sides["floor-schematic"], sides["floor-extracted"])
    after = compare(sides[CORRECTED], sides["floor-extracted"])
    conv = (convergence(floor, sides[f"{CHECK}schematic"], "schematic")
            + convergence(floor, sides[f"{CHECK}extracted"], "extracted"))
    return {
        "sources": {name: {"origin": o, "units": len(sides[name])} for name, o in origin.items()},
        "environment": dict(zip(("engine_version", "models_lib_sha256", "pdk_version", "klt_version"), facts)),
        "macro_sha256": sha256(ROOT / MACRO),
        "earlier_netlists": {name: sup for name, sup in earlier.items() if sup},
        "floor_tolerances": FLOOR_TOL, "floor_check_tolerances": CHECK_TOL,
        "floor_units": {"request": len(units("floor-extracted")), "compared": len(floor)},
        "row6_gate": gate(floor, units("floor-extracted")),
        "floor_convergence": conv, "floor": floor, "kickback": kickback(floor), "switch_junction_probe": probe(),
        "floor_after_dr0007": after, "kickback_after_dr0007": kickback(after),
        "transfer_units": {"request": len(units("transfer-extracted")), "compared": len(extracted)},
        "transfer": transfer(schematic["corners"], extracted),
    }


def show(out):
    env = out["environment"]
    print(f"engine ngspice {env['engine_version']}, client klt {env['klt_version']}, PDK {env['pdk_version']}")
    print("sources:", {k: f"{v['origin']} ({v['units']} units)" for k, v in out["sources"].items()})
    print("floor tolerances:", out["floor_tolerances"], "halved:", out["floor_check_tolerances"])
    print("row6 gate:", out["row6_gate"])
    for c in out["floor_convergence"]:
        print(f" halving ({c['level']}) {c['corner_id']}: {c['i_in_A']:.6e} A at the floor tolerances, "
              f"{c['i_in_halved_tolerance_A']:.6e} A halved; moved {c['difference_A']:.3e} A against a band of "
              f"{c['solver_band_A']:.3e} A; converged = {c['converged']}")
    print("floor (A): T, clocks, process, vdd | schematic | extracted | extracted/schematic | readings")
    for r in out["floor"]:
        a, b = r["schematic"], r["extracted"]
        ratio = "n/a" if r["extracted_over_schematic"] is None else format(r["extracted_over_schematic"], ".4f")
        print(f" {r['temperature_c']:>4} C {r['clocks']:>7} {r['process']:>7} {r['vdd']} V | {a['i_in_A']} | {b['i_in_A']} | {ratio} | "
              f"{a['reading']} | {b['reading']}")
    pr = out["switch_junction_probe"]
    stopped = next((r for r in out["floor"] if r["clocks"] == "stopped" and r["corner_id"] == pr["unit"]), None)
    print(f" switch-junction probe {pr['unit']}: {pr['i_in_A']} ; beside schematic {stopped['schematic']['i_in_A'] if stopped else None}"
          f" and extracted {stopped['extracted']['i_in_A'] if stopped else None}")
    print(f" macro in the tree {out['macro_sha256'][:12]}; run on an earlier version of it: {sorted(out['earlier_netlists'])}")
    print("floor after DR-0007 (A): T, clocks, process, vdd | schematic | extracted | extracted/schematic | readings")
    for r in out["floor_after_dr0007"]:
        a, b = r["schematic"], r["extracted"]
        ratio = "n/a" if r["extracted_over_schematic"] is None else format(r["extracted_over_schematic"], ".4f")
        print(f" {r['temperature_c']:>4} C {r['clocks']:>7} {r['process']:>7} {r['vdd']} V | {a['i_in_A']} | {b['i_in_A']} | {ratio} | "
              f"{a['reading']} | {b['reading']}")
    for k in out["kickback_after_dr0007"]:
        print(f" kickback after DR-0007 {k['temperature_c']:>4} C {k['process']:>7} {k['vdd']} V: schematic {k['schematic_A']} ; "
              f"extracted {k['extracted_A']}")
    print("kickback (A), clocks running minus stopped: schematic ; extracted")
    for k in out["kickback"]:
        print(f" {k['temperature_c']:>4} C {k['process']:>7} {k['vdd']} V: {k['schematic_A']} ; {k['extracted_A']}")
    print("transfer: range, iin, T, process, vdd | ramp change % | trip change % | C_nom*slope/iin schematic, extracted")
    for r in out["transfer"]:
        trip = "not reached" if r["t_trip_change_pct"] is None else format(r["t_trip_change_pct"], "+.4f") + " %"
        print(f" {r['range']} {r['iin_nA']:>8} nA {r['temperature_c']:>4} C {r['process']:>7} {r['vdd']} V | "
              f"{r['ramp_change_pct']:+.4f} % | {trip} | {r['schematic']['c_nom_slope_over_iin']:.4f}, "
              f"{r['extracted']['c_nom_slope_over_iin']:.4f}")


def main(argv):
    out = reduce()
    text = json.dumps(out, indent=1) + "\n"
    path = HERE / "comparison.json"
    if "--check" in argv:
        if not path.is_file() or path.read_text() != text:
            print("summarize_pex: FAIL: comparison.json is stale", file=sys.stderr)
            return 1
    else:
        path.write_text(text)
    show(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
