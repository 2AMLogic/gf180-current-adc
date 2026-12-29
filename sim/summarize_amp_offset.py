#!/usr/bin/env python3
"""Reduce the amplifier-offset Monte Carlo (issue #71) and do the Row 3, 4 and 7 arithmetic.

Reads `sim/amp-offset-mc/report.json.gz` (the grid), `control.report.json.gz` (mismatch off)
and `sim/input-node/values.json` (ramp loop error), writes `sim/amp-offset-mc/values.json`
and prints the tables of the bench README.

A report is labelled a Monte Carlo result only if `monte_carlo_problems` finds nothing:
mismatch switched on (`sw_stat_mismatch`, MOS family active), no `mc_no_spread` or
`mc_frozen_stat_param` warning, exactly the PVT points of `amp-offset.request.json`, and at
least 200 good samples and a non-zero sigma at each of them. Otherwise the script exits 1 and
writes nothing.

Run from the repository root:
    python3 sim/summarize_amp_offset.py                # the grid; writes values.json
    python3 sim/summarize_amp_offset.py --check <report.json.gz>   # label check only
"""
import collections
import gzip
import json
import math
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE / "amp-offset-mc"
MIN_SAMPLES = 200
ALLOWANCE_MV = 15.0  # DR-0003 s4 amplifier offset allowance

# Cited, not re-simulated: 2AMLogic/gf180-comparator @ cc289f9b5237be377ef2224008f7a524d99616d4,
# sim/comparator-offset-tran/records/20261010-021500046481-d84e59d.md, `vos_3sig_total_cons_mv`
# (45 PVT points, n = 200, seed 20260909), worst point ff_125c_3.63v.
COMP_3SIG_MV = 3.79518

# DR-0002 s2.6, s4, s6 and DR-0002-calc.py (design-to inputs, unchanged here).
VSW_NOM = 0.65
MIM_FF = 0.90
CLK_LOW = 0.99
VTRIP_LOW = 2.97 / 2 * 0.99
VBIAS_HI = 1.1


def load(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as f:
        return json.load(f)


def pname(p):
    return p["name"] if isinstance(p, dict) else p


def point(c):
    s = c["supply_v"]
    return (pname(c["process"]), float(s["vbias"]), float(s["vdd"]), c["temperature_c"])


def samples(report):
    """{PVT point: {sample_index: (offset mV or None, rndseed)}}"""
    out = collections.defaultdict(dict)
    for c in report["corners"]:
        v = {m["name"]: m.get("value") for m in c["measurements"]}.get("vos_mv")
        mc = c["monte_carlo"]
        out[point(c)][mc["sample_index"]] = (v if c["status"] == "pass" else None, mc["seed"])
    return out


def requested_points():
    """The PVT points the committed grid request asks for."""
    return {point(u) for u in load(BENCH / "amp-offset.request.json")["corners"]["units"]}


def monte_carlo_problems(report):
    """Reasons the report may not be called a Monte Carlo result (empty list: it may)."""
    problems = []
    mc = report["environment"].get("monte_carlo") or {}
    if not mc.get("mismatch_scale"):
        problems.append(f"mismatch is off (mismatch_scale = {mc.get('mismatch_scale')})")
    if mc.get("mismatch_param") != "sw_stat_mismatch":
        problems.append(f"mismatch switch is not sw_stat_mismatch (mismatch_param = {mc.get('mismatch_param')})")
    if not any(f.get("family") == "mosfet" and f.get("active") is True for f in mc.get("family_mismatch") or []):
        problems.append("MOS mismatch is not reported active (family_mismatch)")
    for d in report.get("diagnostics") or []:
        if d.get("code") in ("mc_no_spread", "mc_frozen_stat_param"):
            problems.append(f"klt sim warns {d['code']}")
    data, expected = samples(report), requested_points()
    # Every check below is per point, so the point set itself must be checked against the request.
    if expected - set(data):
        problems.append(f"{len(expected - set(data))} of {len(expected)} requested PVT points are missing")
    if set(data) - expected:
        problems.append(f"{len(set(data) - expected)} PVT points were not requested")
    flat, short = [], []
    for k, by in data.items():
        vals = [v for v, _ in by.values() if v is not None]
        if len(vals) < MIN_SAMPLES:
            short.append(k)
        # max == min rather than a sigma: the sigma of identical floats need not be exactly 0.
        if len(vals) < 2 or max(vals) == min(vals):
            flat.append(k)
    if flat:
        problems.append(f"sigma is zero at {len(flat)} PVT points")
    if short:
        problems.append(f"fewer than {MIN_SAMPLES} good samples at {len(short)} PVT points")
    return problems


def stats(vals):
    return {"n": len(vals), "mean_mv": statistics.fmean(vals), "sigma_mv": statistics.stdev(vals)}


def reduce(report, control):
    nominal = {}
    for k, by in samples(control).items():
        vals = {v for v, _ in by.values()}
        if len(vals) != 1 or None in vals:
            raise SystemExit(f"control: mismatch-off values are not one number at {k}")
        nominal[k] = vals.pop()
    data = samples(report)
    if set(data) != set(nominal):
        raise SystemExit("control and grid cover different PVT points")

    points = []
    for k in sorted(data):
        s = stats([v for v, _ in data[k].values() if v is not None])
        s.update(process=k[0], vbias=k[1], vdd=k[2], temperature_c=k[3],
                 three_sigma_mv=3 * s["sigma_mv"], worst_mv=abs(s["mean_mv"]) + 3 * s["sigma_mv"],
                 mismatch_off_mv=nominal[k])
        s["within_allowance"] = s["worst_mv"] <= ALLOWANCE_MV
        points.append(s)

    # Per-die change of offset between any two (supply, temperature) points at one process and
    # vbias (seed_scope "shared": sample k is the same die at every point).
    groups = collections.defaultdict(list)
    for k in data:
        groups[k[:2]].append(k)
    drift = {}
    for g, keys in sorted(groups.items()):
        span = []
        for i in data[keys[0]]:
            vals = [data[k].get(i, (None, None))[0] for k in keys]
            if None not in vals:
                span.append(max(vals) - min(vals))
        drift[f"{g[0]}/vbias={g[1]}"] = {
            "n": len(span), "mean_mv": statistics.fmean(span),
            "mean_plus_3sigma_mv": statistics.fmean(span) + 3 * statistics.stdev(span),
            "max_mv": max(span)}

    seeds = {str(i): seed for i, (_, seed) in sorted(data[sorted(data)[0]].items())}
    mc = report["environment"]["monte_carlo"]
    return {"label": "monte_carlo", "base_seed": mc["seed"], "seed_scope": mc["seed_scope"],
            "sample_seeds": seeds, "points": points, "drift": drift}


def n_top(vsw):
    """Count at the top of a range, low-K corner (DR-0002 s4)."""
    return 100 * MIM_FF * CLK_LOW * vsw / VSW_NOM


def rows(result, loop_mv):
    amp = max(p["worst_mv"] for p in result["points"])
    drift = max(d["mean_plus_3sigma_mv"] for d in result["drift"].values())
    base = VTRIP_LOW - VBIAS_HI
    r3 = {name: n_top(base - off * 1e-3) for name, off in (
        ("no_offset", 0), ("amp_only", amp), ("comp_only", COMP_3SIG_MV),
        ("both", amp + COMP_3SIG_MV), ("allowance", ALLOWANCE_MV + COMP_3SIG_MV))}
    pct = lambda mv: mv * 1e-3 / VSW_NOM * 100
    return {
        "amp_worst_mv": amp, "amp_drift_mv": drift, "comp_3sigma_mv": COMP_3SIG_MV, "loop_mv": loop_mv,
        "row3": {k: {"n_top": v, "lsb_pct": 100 / math.floor(v)} for k, v in r3.items()},
        "row4": {"static_amp_pct": pct(amp), "static_comp_pct": pct(COMP_3SIG_MV),
                 "amp_drift_pct": pct(drift), "comp_drift_allowance_pct": pct(COMP_3SIG_MV),
                 "amp_drift_allowance_pct": pct(3.0),
                 # DR-0002 s6.1 totals with its 3 mV amplifier drift term replaced by the figure here.
                 "hand_total_r1_pct": 4.73 - pct(3.0) + pct(drift),
                 "hand_total_r2_pct": 5.02 - pct(3.0) + pct(drift)},
        "row7": {"amp_mv": amp, "loop_mv": loop_mv, "sum_mv": amp + loop_mv,
                 "sum_with_allowance_mv": ALLOWANCE_MV + loop_mv},
    }


def show(result):
    print("| process | vbias V | vdd V | T C | n | mismatch off mV | mean mV | sigma mV | 3 sigma mV | abs(mean)+3 sigma mV | <= 15 mV |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in result["points"]:
        print(f"| {p['process']} | {p['vbias']} | {p['vdd']} | {p['temperature_c']} | {p['n']} | {p['mismatch_off_mv']:+.4f} "
              f"| {p['mean_mv']:+.3f} | {p['sigma_mv']:.3f} | {p['three_sigma_mv']:.3f} | {p['worst_mv']:.3f} "
              f"| {'yes' if p['within_allowance'] else 'NO, exceeded'} |")
    print("\n| process / vbias | n | mean mV | mean+3 sigma mV | max mV |\n|---|---|---|---|---|")
    for k, d in result["drift"].items():
        print(f"| {k} | {d['n']} | {d['mean_mv']:.3f} | {d['mean_plus_3sigma_mv']:.3f} | {d['max_mv']:.3f} |")
    print("\n" + json.dumps(result["rows"], indent=1))


def main(argv):
    if argv[:1] == ["--check"]:
        report, out = load(argv[1]), None
    else:
        report, out = load(BENCH / "report.json.gz"), BENCH / "values.json"
    problems = monte_carlo_problems(report)
    if problems:
        print("NOT a Monte Carlo result: " + "; ".join(problems), file=sys.stderr)
        return 1
    if out is None:
        print("Monte Carlo result")
        return 0
    result = reduce(report, load(BENCH / "control.report.json.gz"))
    loop_mv = max(abs(r["values"]["dv_in_mv"]) for r in load(HERE / "input-node" / "values.json"))
    result["rows"] = rows(result, loop_mv)
    show(result)
    out.write_text(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
