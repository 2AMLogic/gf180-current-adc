#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reduce the #70 reports to `comparison.json`, the schematic-to-extracted value per corner.

Two records are reduced from one tree, each from its own sources. The grid is, per request, the
fleet reports under `reports/` when there are any and otherwise the local single-unit reports
`local/<request>.<n>.report.json`; the schematic side of the transfer bench is the committed
`../transfer/report.json`. A fleet run is added, never replaced: `reports/<request>.report.json`
is the first, `reports/<request>.<n>.report.json` each later one. The reports of a request are
read in that order and a unit's reading is the earliest there is: a later report fills in the
units the earlier ones left without a reading and repeats the rest, and a later failed or
unlaunched unit never hides an earlier reading. The typical-corner record (`typical_record`) is
the local reports of 2026-12-25, read whether or not a fleet report shadows them, so the figures
the issue first published stay beside the grid that supersedes them. The floor readings are marked
with the solver band of `../summarize_benches.py` at the tolerances of the deck each report ran.
It refuses: a report whose recorded netlist hashes are not those of the files in the tree (a fleet
report also unless each worker verified the upload it ran), unless the report names a version of
a netlist that `SUPERSEDED` records, in which case `comparison.json` says so beside the figures;
a deck that is not what `gen_pex_requests.py` writes from the committed bench decks, so the two
sides of a pair share stimulus and tolerances; and reports run on different engines, model
libraries or PDK. The client (`klt`) may differ from report to report and is named per report.
The schematic as DR-0007 corrected it (`run_schematic_dr0007.py`) is reduced the same way against
the extracted netlist, and must have run the macro in the tree.
    python3 sim/pex/summarize_pex.py            write `comparison.json` and print the tables
    python3 sim/pex/summarize_pex.py --check    exit 1 if `comparison.json` is not what this writes
"""
import collections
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
from gen_pex_requests import CHECK_TOL, DECKS, EXTRACTED, FLOOR_TOL, deck  # noqa: E402
from nominal_values import C_R1, C_R2, FLOOR_RES_A  # noqa: E402
from summarize_benches import reading_band, resolution  # noqa: E402

GATE_A = 10e-12  # target-spec Row 6 candidate: extracted-simulation gate at 125 C, clocks and strobe running
CHECK = "floor-check-"
FLOOR_REQUESTS = ("floor-schematic", "floor-extracted", f"{CHECK}schematic", f"{CHECK}extracted")
GRID = (*FLOOR_REQUESTS, "transfer-extracted")  # the requests the fleet runs
CORRECTED = run_schematic_dr0007.NAME
TYPICAL = (*GRID, CORRECTED)  # the local typical-corner record: the grid's reports and the corrected schematic
SCHEMATIC_TRANSFER = ROOT / "sim" / "transfer" / "report.json"
MACRO = "design/current_adc_macro.spice"
ENV = ("engine_version", "models_lib_sha256", "pdk_version")
# A fleet job that ran to its verdict: `done`, every unit passed; `failed`, a unit errored and is named by corner.
# Anything else (a ceiling kill is `timeout`) did not finish, and a report holding it is refused.
FINISHED = ("done", "failed")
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
def run_number(path):
    return path.name.split(".")[-3]


def sources(name, local=False):
    """`("batch", the fleet reports of request `name` in the order they are read)` or `("local", its single-unit
    reports)`; `local` reads the local reports even when fleet reports shadow them. A fleet run is added, never
    replaced: `<name>.report.json` is the first, `<name>.<n>.report.json` each later one, read by `n`."""
    reports = HERE / "reports"
    for path in reports.glob(f"{name}.*.report.json"):
        if not run_number(path).isdigit():
            fail(f"{path.name} is not a report of {name}: a later run's is {name}.<n>.report.json")
    fleet = [reports / f"{name}.report.json", *sorted(reports.glob(f"{name}.*.report.json"), key=lambda p: int(run_number(p)))]
    if not local and any(p.is_file() for p in fleet):
        return "batch", [p for p in fleet if p.is_file()]
    return "local", sorted((HERE / "local").glob(f"{name}.*.report.json"), key=lambda p: int(run_number(p)))


def jobs(report):
    """The fleet jobs a report names, each a job record or `None` for a shard never launched: a sharded run's
    list, the one job of a single-job request as its own record, none for a local run."""
    remote = report["environment"].get("remote")
    return remote.get("fleet", [remote]) if isinstance(remote, dict) else []


def verify(report, name, *, skip_deck=False):
    """Every repo file a report hashed is the file in the tree, or a version `SUPERSEDED` records; each fleet
    worker verified the upload it ran (it runs include-rewritten copies, so its own digests are not the
    client's) and matched the client, and each job ran to its verdict, the job of a single-job request as much
    as each shard of a split one. Returns {path: version} for what was read as an earlier version of its file."""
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
    for job in jobs(report):
        if job is None:
            continue  # an unlaunched shard (capacity refused past its retries): its units report `lost_shard`, and coverage names them
        if (job.get("netlist_closure_verified_by"), job.get("runner_compatibility")) != ("worker", "match"):
            fail(f"{name}: fleet job {job.get('job_id')} did not verify the uploaded netlists or match the client")
        if job.get("state") not in FINISHED:
            fail(f"{name}: fleet job {job.get('job_id')} did not finish (state {job.get('state')})")
    return earlier


def decks_are_generated():
    """Each deck here is a committed bench deck with the macro include swapped: same stimulus, same tolerances."""
    for d in DECKS:
        if (HERE / f"{d.stem}.spice").read_text() != deck(d.bench, d.source, d.level):
            fail(f"{d.stem}.spice is not ../{d.bench}/{d.source} with the macro include swapped")


def units(name):
    return json.loads((HERE / f"{name}.request.json").read_text())["corners"]["units"]


def load(name, local=False):
    """Request `name` as its reports read it: `origin`; `corners`, one per unit the reports hold, the earliest
    report's that passed and, where none did, the earliest report's; `reports`, in read order, each with its
    client and the units read from it; `repeats`, the units more than one report holds, each with its earlier
    and later corner and the one kept; `env`, the (engine, model library, PDK) every report ran in; `earlier`,
    the netlists read as an earlier version of the file in the tree. The reports are verified; the client may
    differ from report to report."""
    origin, paths = sources(name, local)
    if not paths:
        fail(f"{name}: no report under reports/ or local/")
    corners, repeats, earlier, reports, env = {}, [], {}, [], None
    for path in paths:
        report = json.loads(path.read_text())
        earlier.update(verify(report, f"{name}: {path.name}"))
        if report["corner_count"] != len(report["corners"]) or not report["corners"]:
            fail(f"{name}: {path.name} holds {report['corner_count']} corners")
        e = report["environment"]
        here = (e["engine_version"], e["models_lib_sha256"], report["provenance"]["pdk"]["version"])
        if env is not None and here != env:
            fail(f"{name}: {path.name} ran on another engine, model library or PDK than {paths[0].name}")
        env = here
        read = 0
        for corner in report["corners"]:
            cid = corner["corner_id"]
            if cid not in corners:
                corners[cid], read = corner, read + 1
                continue
            first = corners[cid]
            kept = "later" if first["status"] != "pass" and corner["status"] == "pass" else "earlier"
            repeats.append({"corner_id": cid, "kept": kept, "earlier": first, "later": corner})
            if kept == "later":  # the earlier reports left this unit without a reading: this one's is the earliest there is
                corners[cid], read = corner, read + 1
        fleet = jobs(report)  # the shard states of a sharded run, the one job's of a single-job one; a local run names none
        reports.append({"file": f"{path.parent.name}/{path.name}", "klt_version": report["provenance"]["klt_version"],
                        "units": len(report["corners"]), "read": read,
                        "jobs": dict(collections.Counter(j["state"] for j in fleet if j is not None), unlaunched=fleet.count(None)) if fleet else None})
    return {"origin": origin, "corners": list(corners.values()), "env": env, "earlier": earlier,
            "reports": reports, "repeats": repeats}


def gathered(local):
    """{name: load(name)} for every request of one record, the grid's and, for the local record, the corrected
    schematic's too; every source shares one engine, model library and PDK, the simulation environment the two
    sides of a comparison have to have run in. The client may differ, from report to report. A fleet report must
    have run the netlists in the tree: the runs from before DR-0007 are the local record."""
    loaded = {name: load(name, local) for name in (TYPICAL if local else GRID)}
    if len({v["env"] for v in loaded.values()}) != 1:
        stray = sorted(n for n, v in loaded.items() if v["env"] != next(iter(loaded.values()))["env"])
        fail(f"{'the local record' if local else 'the grid'}: {', '.join(stray)} ran on another engine, model library or PDK than the rest")
    stale = [f"{n} ({', '.join(v['earlier'])})" for n, v in loaded.items() if v["earlier"] and v["origin"] == "batch"]
    if stale:
        fail(f"the grid: {', '.join(stale)} ran on an earlier version of a netlist; the runs before DR-0007 are the local record")
    return loaded


def header(loaded, earlier=None):
    """What a record was read from, per source (its origin, its units, its reports in read order, each with its
    client, and how the repeats agreed), and which of them ran an earlier version of a netlist."""
    return {"sources": {n: {"origin": v["origin"], "units": len(v["corners"]),
                            "klt_versions": sorted({r["klt_version"] for r in v["reports"]}),
                            "reports": v["reports"], **repeat_summary(n, v["repeats"])} for n, v in loaded.items()},
            "earlier_netlists": {**{n: v["earlier"] for n, v in loaded.items() if v["earlier"]}, **(earlier or {})}}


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


def unit_key(u):
    """A floor request's unit by the corner it runs."""
    return u["process"]["name"], u["temperature_c"], u["supply_v"]["vdd"], "running" if u["supply_v"]["vclkhi"] > 0 else "stopped"


def coverage(rows, request_units):
    """Per side, the corners of a comparison that gave no reading, and the request's units that have no row at all
    (the extracted report does not hold them), each by corner."""
    have = {(r["process"], r["temperature_c"], r["vdd"], r["clocks"]) for r in rows}
    return {f"{side}_without_result": [r["corner_id"] for r in rows if r[side]["reading"] == "no result"]
            for side in ("schematic", "extracted")} | {
        "units_not_compared": [{"process": u["process"]["name"], "temperature_c": u["temperature_c"], "vdd": u["supply_v"]["vdd"],
                                "clocks": unit_key(u)[3]} for u in request_units if unit_key(u) not in have]}


def repeat_summary(name, repeats):
    """The units of request `name` that more than one of its reports hold: how many kept the earlier reading and
    how many took the later one because no earlier report had a reading, and where both passed, how far the later
    reading sits from the earlier: against the solver band for a floor request, against the earlier reading for
    the transfer's ramp and trip time. A repeat is never put in place of the reading in use."""
    out = {"repeats": len(repeats), "kept_earlier": sum(r["kept"] == "earlier" for r in repeats),
           "filled_in_by_later": sum(r["kept"] == "later" for r in repeats), "below_floor_again": 0, "across_floor": []}
    shifts = collections.defaultdict(list)  # measurement -> [(shift over its reference, corner_id, shift)]
    for r in repeats:
        a, b = r["earlier"], r["later"]
        if a["status"] != "pass" or b["status"] != "pass":
            continue
        if name == "transfer-extracted":
            va = {m["name"]: m.get("value") for m in a["measurements"]}
            vb = {m["name"]: m.get("value") for m in b["measurements"]}
            for m in ("ramp_v_per_s", "t_trip_sim"):
                if va.get(m) and vb.get(m):
                    shifts[m].append((abs(vb[m] / va[m] - 1), r["corner_id"], 100 * (vb[m] / va[m] - 1)))
        else:
            tol = CHECK_TOL if name.startswith(CHECK) else FLOOR_TOL
            x, y = floor_side(a, tol), floor_side(b, tol)
            if x["reading"] == y["reading"] == "below floor":
                out["below_floor_again"] += 1
            elif is_value(x) != is_value(y):
                out["across_floor"].append(r["corner_id"])  # a value on one run, under the 8 fA floor on the other
            elif is_value(x):
                shifts["i_in_floor"].append((abs(y["i_in_A"] - x["i_in_A"]) / x["solver_band_A"], r["corner_id"],
                                             y["i_in_A"] - x["i_in_A"]))
    reference = "solver band" if "i_in_floor" in shifts else "earlier reading, shift in %"
    for m, rows in shifts.items():
        out[m] = {"compared": len(rows), "reference": reference, "max_shift": max(rows, key=lambda t: t[0])[2],
                  "max_over_reference": max(t[0] for t in rows), "outside_reference": sorted(t[1] for t in rows if t[0] > 1)}
    return out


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
        band = a.get("solver_band_A")
        out.append({"level": level, "corner_id": corner["corner_id"], "i_in_A": a["i_in_A"],
                    "i_in_halved_tolerance_A": b["i_in_A"], "solver_band_A": band,
                    "difference_A": difference, "converged": None if difference is None else abs(difference) <= band})
    return out


def gate(floor, request_units):
    """Row 6's extracted-simulation gate over the request's 125 C clocks-running units: every unit by corner, its
    absolute extracted reading against the limit, and a verdict that stays `incomplete` while any unit has no
    reading (a failed, an absent one)."""
    held = sorted({(u["process"]["name"], u["supply_v"]["vdd"]) for u in request_units
                   if u["temperature_c"] == 125 and u["supply_v"]["vclkhi"] > 0})
    if not held:
        fail("the floor request holds no 125 C clocks-running unit")
    rows = {(r["process"], r["vdd"]): r for r in floor if r["temperature_c"] == 125 and r["clocks"] == "running"}
    if not set(rows) <= set(held):
        fail("a 125 C clocks-running reading is not a unit of the floor request")
    out = []
    for process, vdd in held:
        r, e = rows.get((process, vdd)), rows.get((process, vdd), {}).get("extracted")
        out.append({"corner_id": r["corner_id"] if r else None, "process": process, "vdd": vdd,
                    "status": e["status"] if e else "missing", "i_in_A": e["i_in_A"] if e else None,
                    "reading": e["reading"] if e else "no result", "solver": e.get("solver") if e else None})
    values = [u for u in out if is_value(u)]
    below = [u for u in out if u["reading"] == "below floor"]
    worst = max(values, key=lambda u: abs(u["i_in_A"]), default=None)
    over = [u["corner_id"] for u in values if abs(u["i_in_A"]) > GATE_A]
    verdict = ("incomplete" if len(values) + len(below) < len(held)
               else "exceeds limit" if over else "within limit")
    return {"limit_A": GATE_A, "request_units": len(held), "units_with_value": len(values),
            "units_inside_solver_band": sum(u["solver"] == "unresolved" for u in values), "units_below_floor": len(below),
            "units_without_result": len(held) - len(values) - len(below), "units_over_limit": over,
            "worst_extracted_abs_A": abs(worst["i_in_A"]) if worst else None, "worst_unit": worst["corner_id"] if worst else None,
            "verdict": verdict, "units": out}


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


# ---- transfer ------------------------------------------------------------------------------
def tkey(corner):
    """A transfer corner by its stimulus, not by the client's corner-id string."""
    s = corner["supply_v"]
    return corner["process"], corner["temperature_c"], s["vdd"], s["viin_na"], s["vr2sel"]


def transfer_side(corner, cap, iin):
    """The ramp and the trip time of one corner; a corner that did not pass gave none."""
    v = {m["name"]: m.get("value") for m in corner["measurements"]} if corner["status"] == "pass" else {}
    ramp = v.get("ramp_v_per_s")
    return {"status": corner["status"], "ramp_v_per_s": ramp, "t_trip_sim_s": v.get("t_trip_sim"),
            "c_nom_slope_over_iin": None if ramp is None else cap * ramp / (iin * 1e-9)}


def transfer(schematic, extracted):
    sch = {tkey(c): c for c in schematic}
    if not {tkey(c) for c in extracted} <= set(sch):
        fail("transfer: an extracted corner is not on the schematic side")
    rows = []
    for c in extracted:
        s = c["supply_v"]
        row = {"corner_id": c["corner_id"], "process": c["process"], "temperature_c": c["temperature_c"],
               "vdd": s["vdd"], "iin_nA": s["viin_na"], "range": "R2" if s["vr2sel"] else "R1"}
        for side, corner in (("schematic", sch[tkey(c)]), ("extracted", c)):
            row[side] = transfer_side(corner, C_R2 if s["vr2sel"] else C_R1, s["viin_na"])
        a, b = row["schematic"], row["extracted"]
        for k, name in (("ramp_v_per_s", "ramp_change_pct"), ("t_trip_sim_s", "t_trip_change_pct")):
            row[name] = None if not a[k] or not b[k] else 100 * (b[k] / a[k] - 1)
        failed = a["status"] != "pass" or b["status"] != "pass"
        row["ramp"] = "no result" if failed else "compared"
        if failed:
            row["trip"] = "no result"
        elif a["t_trip_sim_s"] is None and b["t_trip_sim_s"] is None:
            row["trip"] = "outside window"  # neither side trips in the window: the 100 pA points, slope only
        else:
            row["trip"] = "compared" if row["t_trip_change_pct"] is not None else "unavailable"  # one side trips, the other does not
        rows.append(row)
    return sorted(rows, key=lambda r: (r["range"], r["iin_nA"], r["temperature_c"], r["vdd"], r["process"] != "typical", r["process"]))


def transfer_summary(rows, request, baseline):
    """What the 225-corner comparison covers: per measurement, how many corners compared, and the corners
    where a result is missing (`outside window`: neither side trips, the 100 pA slope points)."""
    def span(name):
        v = [r[name] for r in rows if r[name] is not None]
        return {"min": min(v), "max": max(v)} if v else None
    return {"request": request, "compared": len(rows), "schematic_baseline": baseline,
            "trip": dict(collections.Counter(r["trip"] for r in rows)), "ramp": dict(collections.Counter(r["ramp"] for r in rows)),
            "trip_unavailable": [r["corner_id"] for r in rows if r["trip"] in ("unavailable", "no result")],
            "ramp_unavailable": [r["corner_id"] for r in rows if r["ramp"] != "compared"],
            "ramp_change_pct": span("ramp_change_pct"), "trip_change_pct": span("t_trip_change_pct")}


# ---- reduce ---------------------------------------------------------------------------------
def record(sides, origins, schematic, baseline):
    """The comparison blocks over one set of sources. A halving check is read only beside the floor side of its
    own origin: the local pre-DR-0007 check against the local floor, a fleet check against the fleet grid."""
    floor = compare(sides["floor-schematic"], sides["floor-extracted"])
    rows = transfer(schematic, sides["transfer-extracted"])
    halved = [level for level in ("schematic", "extracted") if origins[f"{CHECK}{level}"] == origins[f"floor-{level}"]]
    return {
        "floor_units": dict(request=len(units("floor-extracted")), compared=len(floor), **coverage(floor, units("floor-extracted"))),
        "row6_gate": gate(floor, units("floor-extracted")),
        "floor_convergence": [c for level in halved for c in convergence(floor, sides[f"{CHECK}{level}"], level)],
        "halving_checked": halved,
        "floor": floor, "kickback": kickback(floor),
        "transfer_units": transfer_summary(rows, len(units("transfer-extracted")), baseline), "transfer": rows,
    }


def reduce():
    decks_are_generated()
    grid, typical = gathered(local=False), gathered(local=True)
    env = next(iter(grid.values()))["env"]
    if next(iter(typical.values()))["env"] != env:
        fail("the local record ran on another engine, model library or PDK than the grid")
    if typical[CORRECTED]["earlier"] or (HERE / f"{CORRECTED}.request.json").read_text() != run_schematic_dr0007.request():
        fail(f"{CORRECTED}: not run on the netlists in the tree as run_schematic_dr0007.py requests them")

    schematic = json.loads(SCHEMATIC_TRANSFER.read_text())
    earlier = verify(schematic, "sim/transfer/report.json", skip_deck=True)  # its deck predates two comment-only edits
    if (schematic["environment"]["engine_version"], schematic["environment"]["models_lib_sha256"],
            schematic["provenance"]["pdk"]["version"]) != env:
        fail("transfer: the schematic report ran on another engine, model library or PDK than the extracted one")
    as_run = {e.get("path"): e.get("sha256") for e in schematic["environment"]["netlist_closure"]}
    if as_run.get(MACRO) != sha256(ROOT / MACRO) and MACRO not in earlier:
        fail("transfer: the schematic report was run on another macro netlist")
    baseline = {"report": "sim/transfer/report.json", "macro_netlist": earlier.get(MACRO, "the tree's"),
                "klt_version": schematic["provenance"]["klt_version"]}

    local = {n: v["corners"] for n, v in typical.items()}  # the typical-corner record: the local reports
    after = compare(local[CORRECTED], local["floor-extracted"])
    return {
        **header(grid, {"sim/transfer/report.json": earlier} if earlier else None),
        "environment": dict(zip(ENV, env)),
        "macro_sha256": sha256(ROOT / MACRO),
        "floor_tolerances": FLOOR_TOL, "floor_check_tolerances": CHECK_TOL,
        **record({n: v["corners"] for n, v in grid.items()}, {n: v["origin"] for n, v in grid.items()},
                 schematic["corners"], baseline),
        "typical_record": {
            **header(typical),
            **record(local, {n: v["origin"] for n, v in typical.items()}, schematic["corners"], baseline),
            "floor_after_dr0007": after, "kickback_after_dr0007": kickback(after), "switch_junction_probe": probe(),
        },
    }


def show(out):
    def floor_table(title, rows):
        print(f"{title} (A): T, clocks, process, vdd | schematic | extracted | extracted/schematic | readings")
        for r in rows:
            a, b = r["schematic"], r["extracted"]
            ratio = "n/a" if r["extracted_over_schematic"] is None else format(r["extracted_over_schematic"], ".4f")
            print(f" {r['temperature_c']:>4} C {r['clocks']:>7} {r['process']:>7} {r['vdd']} V | {a['i_in_A']} | {b['i_in_A']} | {ratio} | "
                  f"{a['reading']} | {b['reading']}")

    def gates(rec):
        g = rec["row6_gate"]
        print(f" row6 gate: {g['verdict']}; {g['units_with_value']} of {g['request_units']} units with a value "
              f"({g['units_inside_solver_band']} inside the solver band), {g['units_below_floor']} below the floor, "
              f"{g['units_without_result']} without a result; worst {g['worst_extracted_abs_A']} A at {g['worst_unit']}; "
              f"over the limit: {g['units_over_limit']}")
        for u in g["units"]:
            if not is_value(u):
                print(f"   {u['process']:>7} {u['vdd']} V: {u['status']}, {u['reading']}")
        fu = rec["floor_units"]
        print(f" floor: {fu['compared']} of {fu['request']} units compared; without a result: schematic {len(fu['schematic_without_result'])}, "
              f"extracted {len(fu['extracted_without_result'])}; not compared: {len(fu['units_not_compared'])}; halving checked on: {rec['halving_checked']}")
        for c in rec["floor_convergence"]:
            moved = "n/a" if c["difference_A"] is None else f"{c['difference_A']:.3e} A"
            band = "no band" if c["solver_band_A"] is None else f"{c['solver_band_A']:.3e} A"
            print(f" halving ({c['level']}) {c['corner_id']}: {c['i_in_A']} at the floor tolerances, "
                  f"{c['i_in_halved_tolerance_A']} halved; moved {moved} against {band}; converged = {c['converged']}")
        print("kickback (A), clocks running minus stopped: schematic ; extracted")
        for k in rec["kickback"]:
            print(f" {k['temperature_c']:>4} C {k['process']:>7} {k['vdd']} V: {k['schematic_A']} ; {k['extracted_A']}")

    def transfer_table(rec):
        t = rec["transfer_units"]
        print(f" transfer: {t['compared']} of {t['request']} corners against {t['schematic_baseline']['report']} "
              f"(macro {t['schematic_baseline']['macro_netlist']}, klt {t['schematic_baseline']['klt_version']}); trip {t['trip']}, ramp {t['ramp']}")
        print(f" ramp change %: {t['ramp_change_pct']}; trip change %: {t['trip_change_pct']}")
        print(f" trip unavailable: {t['trip_unavailable']}; ramp unavailable: {t['ramp_unavailable']}")
        print(" transfer: range, iin, T, process, vdd | ramp change % | trip change % | trip | C_nom*slope/iin schematic, extracted")

        def pct(x):
            return "n/a" if x is None else format(x, "+.4f") + " %"

        def ratio(side):
            return "n/a" if side["c_nom_slope_over_iin"] is None else format(side["c_nom_slope_over_iin"], ".4f")
        for r in rec["transfer"]:
            print(f" {r['range']} {r['iin_nA']:>8} nA {r['temperature_c']:>4} C {r['process']:>7} {r['vdd']} V | "
                  f"{pct(r['ramp_change_pct'])} | {pct(r['t_trip_change_pct'])} | {r['trip']} | {ratio(r['schematic'])}, {ratio(r['extracted'])}")

    env = out["environment"]
    print(f"engine ngspice {env['engine_version']}, PDK {env['pdk_version']}, model library {env['models_lib_sha256'][:12]}")
    print("floor tolerances:", out["floor_tolerances"], "halved:", out["floor_check_tolerances"])
    print(f" macro in the tree {out['macro_sha256'][:12]}; run on an earlier version of it: {sorted(out['earlier_netlists'])}")

    def sources(rec):
        def one(v):
            reports = ", ".join(f"{r['file']}: {r['read']} read of {r['units']}" for r in v["reports"])
            return (f"{v['origin']} ({v['units']} units; klt {', '.join(v['klt_versions'])}; {reports}; "
                    f"{v['repeats']} repeated, {v['filled_in_by_later']} filled in)")
        return {k: one(v) for k, v in rec["sources"].items()}
    print("sources:", sources(out))
    gates(out)
    floor_table("floor", out["floor"])
    transfer_table(out)

    rec = out["typical_record"]
    print("typical-corner record, the local reports:")
    print(" sources:", sources(rec))
    print(f" run on an earlier version of the macro: {sorted(rec['earlier_netlists'])}")
    gates(rec)
    floor_table("floor, pre-DR-0007 schematic", rec["floor"])
    pr = rec["switch_junction_probe"]
    stopped = next((r for r in rec["floor"] if r["clocks"] == "stopped" and r["corner_id"] == pr["unit"]), None)
    print(f" switch-junction probe {pr['unit']}: {pr['i_in_A']} ; beside schematic {stopped['schematic']['i_in_A'] if stopped else None}"
          f" and extracted {stopped['extracted']['i_in_A'] if stopped else None}")
    floor_table("floor after DR-0007", rec["floor_after_dr0007"])
    for k in rec["kickback_after_dr0007"]:
        print(f" kickback after DR-0007 {k['temperature_c']:>4} C {k['process']:>7} {k['vdd']} V: schematic {k['schematic_A']} ; "
              f"extracted {k['extracted_A']}")
    transfer_table(rec)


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
