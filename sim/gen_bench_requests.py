#!/usr/bin/env python3
"""Write the issue #5 bench `klt sim` requests (floor, transfer, input-node, comparator).

Each bench gets `<bench>.request.json` (the PVT grid) and `<bench>.control.request.json`
(the negative control: same measurements, every corner on the typical model sections,
so the cross-process spread check must fail). `transfer-vbias` is the transfer grid at the
`vbias` ends (issue #69), in its own directory. Run from the repository root:
    python3 sim/gen_bench_requests.py
"""
import json
import pathlib

from nominal_values import C_R1

HERE = pathlib.Path(__file__).resolve().parent
MODELS = {"pdk": "gf180mcuD", "lib": "libs.tech/ngspice/sm141064.ngspice"}
OPTS = {"ngspice_init": ["set num_threads=1", "set measureprec=12", "set numdgt=12"]}
TEMPS = [-40, 27, 125]
VDDS = [2.97, 3.3, 3.63]


def sections(p, typical=False):
    if typical or p == "typical":
        return {"name": p, "sections": ["typical", "res_typical", "mimcap_typical"]}
    if p in ("ss", "ff"):
        return {"name": p, "sections": [p, f"res_{p}", f"mimcap_{p}"]}
    return {"name": p, "sections": [p, "res_typical", "mimcap_typical"]}


def units(procs, temps, rails, typical=False):
    out = []
    for p in procs:
        for t in temps:
            for r in rails:
                out.append({"process": sections(p, typical), "temperature_c": t, "supply_v": dict(r)})
    return out


def spread(src, unit, group_by, ref="typical", rel=True):
    d = {"from": src, "axis": "process", "reduce": "range_rel" if rel else "range", "group_by": group_by}
    if rel:
        d["reference"] = {"process": ref}
    lim = 1e-3 if rel else 1e-6
    return {"name": f"{src}_process_spread", "derive": d, "unit": "ratio" if rel else unit,
            "limits": {"min": lim}, "spec_row": "process-axis control"}


def req(netlist, us, analysis, meas):
    return {"backend": "batch", "netlist": netlist, "models": MODELS,
            "corners": {"units": us}, "analysis": analysis, "measurements": meas, "options": OPTS}


def write(bench, name, r):
    (HERE / bench / name).write_text(json.dumps(r, indent=2) + "\n")


# ---- floor ---------------------------------------------------------------
def floor(typical=False):
    procs = ["typical", "ff"] if typical else ["typical", "ss", "ff", "fs", "sf"]
    vdds = [3.3] if typical else VDDS
    temps = [27] if typical else TEMPS
    rails = [{"vdd": v, "vclkhi": c * v, "vbias": 1.0} for v in vdds for c in (0, 1)]
    meas = [
        {"name": "v_a", "spice": ".meas tran v_a FIND v(xadc.amp_out) AT=12u", "unit": "V"},
        {"name": "v_b", "spice": ".meas tran v_b FIND v(xadc.amp_out) AT=112u", "unit": "V"},
        {"name": "i_in_floor", "spice": f".meas tran i_in_floor PARAM='{C_R1}*(v_b-v_a)/100u'", "unit": "A"},
        spread("i_in_floor", "A", ["temperature_c", "supply_v.vdd", "supply_v.vclkhi"]),
    ]
    return req("floor.spice", units(procs, temps, rails, typical), {"kind": "tran", "args": "5n 112u"}, meas)


# ---- transfer / input node ----------------------------------------------
CURRENTS = [(0.1, 0), (1, 0), (10, 0), (100, 1), (1000, 1)]  # (nA, r2sel)


def ramp_meas(extra):
    m = [
        {"name": "t_a", "spice": ".meas tran t_a WHEN v(xadc.amp_out)=v(thr_a) RISE=1 TD=2.0u", "unit": "s"},
        {"name": "t_b", "spice": ".meas tran t_b WHEN v(xadc.amp_out)=v(thr_b) RISE=1 TD=2.0u", "unit": "s"},
    ]
    return m + extra


def transfer(typical=False):
    procs = ["typical", "ff"] if typical else ["typical", "ss", "ff", "fs", "sf"]
    vdds = [3.3] if typical else VDDS
    temps = [27] if typical else TEMPS
    cur = [(100, 1)] if typical else CURRENTS
    rails = [{"vdd": v, "vbias": 1.0, "viin_na": i, "vr2sel": r} for v in vdds for i, r in cur]
    meas = ramp_meas([
        {"name": "t_trip_sim", "spice": ".meas tran t_trip_sim WHEN v(xadc.amp_out)=v(xadc.v_trip) RISE=1 TD=2.0u",
         "unit": "s", "optional": True},
        # 0.07 is thr_b - thr_a (0.12 - 0.05 V) in transfer.spice; move it with the deck's Bthra/Bthrb.
        {"name": "ramp_v_per_s", "spice": ".meas tran ramp_v_per_s PARAM='0.07/(t_b-t_a)'", "unit": "V/s"},
        spread("ramp_v_per_s", "V/s", ["temperature_c", "supply_v.vdd", "supply_v.viin_na", "supply_v.vr2sel", "supply_v.vbias"]),
    ])
    return req("transfer.spice", units(procs, temps, rails, typical), {"kind": "tran", "args": "10n 1.2m 0 100n"}, meas)


def input_node(typical=False):
    procs = ["typical", "ff"] if typical else ["typical", "ss", "ff"]
    pts = [(3.3, 27)] if typical else [(2.97, -40), (2.97, 125), (3.3, 27), (3.63, -40), (3.63, 125)]
    cur = [(100, 1)] if typical else CURRENTS
    us = []
    for p in procs:
        for v, t in pts:
            for vb in ([1.0] if typical else [0.9, 1.1]):
                for i, r in cur:
                    us.append({"process": sections(p, typical), "temperature_c": t,
                               "supply_v": {"vdd": v, "vbias": vb, "viin_na": i, "vr2sel": r}})
    meas = [
        {"name": "t_a", "spice": ".meas tran t_a WHEN v(xadc.amp_out)=v(thr_m) RISE=1 TD=2.1u", "unit": "s"},
        {"name": "v_in_at_ramp", "spice": ".meas tran v_in_at_ramp FIND v(i_in) WHEN v(xadc.amp_out)=v(thr_m) RISE=1 TD=2.1u", "unit": "V"},
        {"name": "v_bias_ref", "spice": ".meas tran v_bias_ref FIND v(vbias) AT=1u", "unit": "V"},
        {"name": "dv_in_mv", "spice": ".meas tran dv_in_mv PARAM='(v_in_at_ramp-v_bias_ref)*1e3'", "unit": "mV"},
        spread("v_in_at_ramp", "V", ["temperature_c", "supply_v.vdd", "supply_v.viin_na", "supply_v.vr2sel", "supply_v.vbias"], rel=False),
    ]
    return req("input-node.spice", us, {"kind": "tran", "args": "10n 1.2m 0 100n"}, meas)


# ---- transfer at the vbias ends (issue #69) -----------------------------
# The transfer grid again at vbias 0.9 V and 1.1 V, plus 10 nA on R2 (the bottom of R2),
# on the committed transfer deck. Written to sim/transfer-vbias/; sim/transfer/ is not touched.
VBIAS_ENDS = [0.9, 1.1]
CURRENTS_VBIAS = sorted(CURRENTS + [(10, 1)])


def transfer_vbias(typical=False):
    r = transfer(typical)
    r["netlist"] = "../transfer/transfer.spice"
    procs = ["typical", "ff"] if typical else ["typical", "ss", "ff", "fs", "sf"]
    vdds = [3.3] if typical else VDDS
    temps = [27] if typical else TEMPS
    cur = [(100, 1)] if typical else CURRENTS_VBIAS
    rails = [{"vdd": v, "vbias": vb, "viin_na": i, "vr2sel": rs} for v in vdds for vb in VBIAS_ENDS for i, rs in cur]
    r["corners"] = {"units": units(procs, temps, rails, typical)}
    return r


# ---- comparator ----------------------------------------------------------
def comparator(typical=False):
    procs = ["typical", "ff"] if typical else ["typical", "ss", "ff", "fs", "sf"]
    temps = [27] if typical else TEMPS
    rails = []
    for v in ([3.3] if typical else VDDS):
        for vinn in sorted({v / 2, 1.65}):
            rails.append({"vdd": round(v, 3), "vvinn": round(vinn, 4)})
    meas = [
        {"name": "t_tg", "spice": ".meas tran t_tg WHEN v(dout)=v(half) RISE=1 TD=0.3u", "unit": "s"},
        {"name": "t_edge", "spice": ".meas tran t_edge PARAM='10n+100n*floor((t_tg-10n)/100n)'", "unit": "s"},
        {"name": "offset_v", "spice": ".meas tran offset_v PARAM='-0.01+400*(t_edge-0.2u)'", "unit": "V"},
        {"name": "t_clk", "spice": ".meas tran t_clk WHEN v(clk)=v(half) RISE=1 TD=54u", "unit": "s"},
        {"name": "t_do", "spice": ".meas tran t_do WHEN v(dout)=v(half) RISE=1 TD=54u", "unit": "s"},
        {"name": "delay_s", "spice": ".meas tran delay_s PARAM='t_do-t_clk'", "unit": "s"},
        spread("delay_s", "s", ["temperature_c", "supply_v.vdd", "supply_v.vvinn"]),
    ]
    return req("comparator.spice", units(procs, temps, rails, typical), {"kind": "tran", "args": "1n 55u"}, meas)


for bench, fn in (("floor", floor), ("transfer", transfer), ("input-node", input_node), ("comparator", comparator)):
    write(bench, f"{bench}.request.json", fn(False))
    write(bench, f"{bench}.control.request.json", fn(True))
write("transfer-vbias", "transfer-vbias.request.json", transfer_vbias(False))
write("transfer-vbias", "transfer-vbias.control.request.json", transfer_vbias(True))
