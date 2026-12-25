#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reduce the #70 reports to `comparison.json`, the schematic-to-extracted value per corner.

Reads `reports/` here and the committed schematic transfer report (`../transfer/report.json`);
writes nothing outside this directory. It refuses a report whose recorded netlist hashes are
not those of the files in the tree. Run from the repository root:
python3 sim/pex/summarize_pex.py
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
from gen_pex_requests import CHECK_TOL, FLOOR_TOL  # noqa: E402
from nominal_values import C_R1, C_R2, FLOOR_RES_A  # noqa: E402

GATE_A = 10e-12   # target-spec Row 6 candidate: extracted-simulation gate at 125 C, clocks and strobe running
WINDOW_S = 100e-6  # v_b - v_a window of floor.spice


def report(path, check_hashes=True):
    r = json.loads(path.read_text())
    if check_hashes:
        for e in r["environment"]["netlist_closure"]:
            if e.get("sha256") is None:
                continue
            f = ROOT / e["path"]
            if hashlib.sha256(f.read_bytes()).hexdigest() != e["sha256"]:
                raise SystemExit(f"{path.name}: {e['path']} is not the file the report was run on")
    return r


def by_corner(r):
    return {c["corner_id"]: (c, {m["name"]: m.get("value") for m in c["measurements"]}) for c in r["corners"]}


def band_a(volts, tol):
    """The solver's convergence band on the readout node, as a current over the window."""
    return (float(tol["reltol"]) * abs(volts) + float(tol["vntol"])) * C_R1 / WINDOW_S


def reading(v, tol):
    i = v.get("i_in_floor")
    if i is None:
        return {"i_in_A": None, "reading": "no result"}
    band = band_a(v["v_b"], tol)
    if abs(i) < FLOOR_RES_A:
        text = "below floor"
    elif abs(i) < band:
        text = "unresolved"
    else:
        text = f"{i:.4e} A"
    return {"i_in_A": i, "solver_band_A": band, "reading": text}


def floor_rows(sch, ext, tol):
    sch, ext = by_corner(sch), by_corner(ext)
    if set(sch) != set(ext):
        raise SystemExit("floor: the two sides do not cover the same corners")
    rows = []
    for cid, (c, v) in ext.items():
        s = c["supply_v"]
        rows.append({"corner_id": cid, "process": c["process"], "temperature_c": c["temperature_c"],
                     "vdd": s["vdd"], "clocks": "running" if s["vclkhi"] > 0 else "stopped",
                     "schematic": {"status": sch[cid][0]["status"], **reading(sch[cid][1], tol)},
                     "extracted": {"status": c["status"], **reading(v, tol)}})
    return rows


def transfer_rows(sch, ext):
    sch, ext = by_corner(sch), by_corner(ext)
    if set(sch) != set(ext):
        raise SystemExit("transfer: the two sides do not cover the same corners")
    rows = []
    for cid, (c, v) in ext.items():
        s = c["supply_v"]
        cap = C_R2 if s["vr2sel"] else C_R1
        row = {"corner_id": cid, "process": c["process"], "temperature_c": c["temperature_c"],
               "vdd": s["vdd"], "iin_nA": s["viin_na"], "range": "R2" if s["vr2sel"] else "R1"}
        for side, vals, status in (("schematic", sch[cid][1], sch[cid][0]["status"]), ("extracted", v, c["status"])):
            ramp = vals.get("ramp_v_per_s")
            row[side] = {"status": status, "ramp_v_per_s": ramp, "t_trip_sim_s": vals.get("t_trip_sim"),
                         "c_nom_slope_over_iin": None if ramp is None else cap * ramp / (s["viin_na"] * 1e-9)}
        a, b = row["schematic"], row["extracted"]
        for key, out in (("ramp_v_per_s", "ramp_change_pct"), ("t_trip_sim_s", "t_trip_change_pct")):
            row[out] = None if a[key] is None or b[key] is None else 100 * (b[key] / a[key] - 1)
        rows.append(row)
    return rows


def convergence(level):
    """Floor readings at FLOOR_TOL against the same units at the halved CHECK_TOL."""
    base = by_corner(report(HERE / "reports" / f"floor-{level}.report.json"))
    tight = by_corner(report(HERE / "reports" / f"floor-check-{level}.report.json"))
    return [{"level": level, "corner_id": cid, "i_in_A": base[cid][1]["i_in_floor"],
             "i_in_halved_tolerance_A": v["i_in_floor"],
             "difference_A": None if v["i_in_floor"] is None else v["i_in_floor"] - base[cid][1]["i_in_floor"]}
            for cid, (_, v) in tight.items()]


def span(values, fmt="{:.4g}"):
    values = [v for v in values if v is not None]
    return f"{fmt.format(min(values))} .. {fmt.format(max(values))} (n={len(values)})" if values else "none"


def main():
    rep = HERE / "reports"
    floor = floor_rows(report(rep / "floor-schematic.report.json"), report(rep / "floor-extracted.report.json"), FLOOR_TOL)
    # the committed schematic transfer report predates two comment-only deck edits (../transfer/README.md)
    sch_t = report(ROOT / "sim" / "transfer" / "report.json", check_hashes=False)
    ext_t = report(rep / "transfer-extracted.report.json")
    for key in ("engine_version", "models_lib_sha256"):
        if sch_t["environment"][key] != ext_t["environment"][key]:
            raise SystemExit(f"transfer: {key} differs between the schematic and extracted runs")
    macro = "design/current_adc_macro.spice"
    as_run = {e.get("path"): e.get("sha256") for e in sch_t["environment"]["netlist_closure"]}
    if as_run[macro] != hashlib.sha256((ROOT / macro).read_bytes()).hexdigest():
        raise SystemExit("transfer: the schematic report was run on a different macro netlist")
    transfer = transfer_rows(sch_t, ext_t)
    conv = convergence("schematic") + convergence("extracted")
    gate = [r for r in floor if r["temperature_c"] == 125 and r["clocks"] == "running"]
    solved = [r["extracted"] for r in gate if r["extracted"]["i_in_A"] is not None]
    worst = max(abs(r["i_in_A"]) for r in solved) if solved else None
    out = {"floor_tolerances": FLOOR_TOL, "floor_check_tolerances": CHECK_TOL,
           "row6_gate": {"limit_A": GATE_A, "units": len(gate), "units_with_result": len(solved),
                         "worst_extracted_abs_A": worst,
                         "within_limit": len(solved) == len(gate) and worst <= GATE_A},
           "floor_convergence": conv, "floor": floor, "transfer": transfer}
    (HERE / "comparison.json").write_text(json.dumps(out, indent=1) + "\n")

    print("row6 gate:", out["row6_gate"])
    for c in conv:
        print("convergence:", c)
    print("floor (A): T, clocks, side: range of i_in; readings by kind")
    for T in (-40, 27, 125):
        for clk in ("stopped", "running"):
            for side in ("schematic", "extracted"):
                rr = [r[side] for r in floor if r["temperature_c"] == T and r["clocks"] == clk]
                kinds = collections.Counter(x["reading"] if x["reading"] in ("below floor", "unresolved", "no result")
                                            else "value" for x in rr)
                values = [x["i_in_A"] for x in rr if x["reading"].endswith(" A")]
                print(f" {T} {clk} {side}: {span(values)} {dict(kinds)}")
    print("transfer: range, iin, T: ramp change %, trip change %, extracted C_nom*slope/iin")
    for key in sorted({(r["iin_nA"], r["range"], r["temperature_c"]) for r in transfer}):
        rr = [r for r in transfer if (r["iin_nA"], r["range"], r["temperature_c"]) == key]
        print(f" {key}: {span([r['ramp_change_pct'] for r in rr], '{:+.4f}')}; "
              f"{span([r['t_trip_change_pct'] for r in rr], '{:+.4f}')}; "
              f"sch {span([r['schematic']['c_nom_slope_over_iin'] for r in rr], '{:.4f}')} "
              f"ext {span([r['extracted']['c_nom_slope_over_iin'] for r in rr], '{:.4f}')}")
    print("statuses:", collections.Counter(r[s]["status"] for r in floor + transfer for s in ("schematic", "extracted")))


if __name__ == "__main__":
    main()
