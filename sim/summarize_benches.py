#!/usr/bin/env python3
"""Reduce the committed bench reports to `values.json` (value per corner and measurement)
and print the per-bench summary tables used in the bench READMEs.
Each bench publishes its `values.json` once, after its reductions and summary have succeeded,
so a report a bench cannot reduce leaves the previous file in place.
Run from the repository root: python3 sim/summarize_benches.py"""
import json
import pathlib
import collections

from nominal_values import C_R1, C_R2, FLOOR_RES_A

HERE = pathlib.Path(__file__).resolve().parent


def load(b):
    r = json.loads((HERE / b / "report.json").read_text())
    rows = []
    for c in r["corners"]:
        m = {x["name"]: x.get("value") for x in c["measurements"]}
        rows.append({"corner_id": c["corner_id"], "process": c["process"], "temperature_c": c["temperature_c"],
                     "supply_v": c["supply_v"], "status": c["status"], "values": m})
    return rows


def publish(b, rows):
    (HERE / b / "values.json").write_text(json.dumps(rows, indent=1) + "\n")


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


def transfer(bench="transfer"):
    """`transfer` and `transfer-vbias` (the same deck at the `vbias` ends) reduce alike."""
    rows = load(bench)
    print(f"{bench}: i_eff/iin and trip time vs ideal")
    by = collections.defaultdict(list)
    for r in rows:
        s = r["supply_v"]; v = r["values"]
        c = C_R2 if s["vr2sel"] else C_R1
        ieff = c * v["ramp_v_per_s"]
        ideal_ratio = ieff / (s["viin_na"] * 1e-9)
        pred = v["t_a"] + (s["vdd"] / 2 - s["vbias"] - 0.05) / v["ramp_v_per_s"]  # 0.05: thr_a - vbias in transfer.spice
        r["values"]["t_trip_pred_s"] = pred
        by[(s["viin_na"], s["vr2sel"])].append((ideal_ratio, v.get("t_trip_sim"), r["corner_id"], pred))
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


if __name__ == "__main__":
    floor(); transfer(); transfer("transfer-vbias"); input_node(); comparator()
