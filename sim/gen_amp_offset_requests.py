#!/usr/bin/env python3
"""Write the amplifier-offset Monte Carlo `klt sim` requests (issue #71).

`amp-offset.request.json` is the grid: the input-node bench's corner set (3 process x 5
temperature/supply points x `vbias` 0.9/1.1 V), 210 mismatch samples per point.
`amp-offset.control.request.json` is the negative control: the same points with the
mismatch scale at 0 and 5 samples each. `amp-offset.probe*.request.json` are the activation
probe: 2 points, 5 samples, mismatch scale 1 and 0, run before the grid to show that the
spread is non-zero with the switch on and zero with it off. Run from the repository root:
    python3 sim/gen_amp_offset_requests.py
"""
import json
import pathlib

from gen_bench_requests import MODELS, OPTS, sections

BENCH = pathlib.Path(__file__).resolve().parent / "amp-offset-mc"
SAMPLES = 210  # 200 good samples are required per point; the rest are spares for lost units
CONTROL_SAMPLES = 5  # mismatch off: every sample is the same number
SEED = 20261225
PROCESSES = ["typical", "ss", "ff"]
POINTS = [(2.97, -40), (2.97, 125), (3.3, 27), (3.63, -40), (3.63, 125)]  # (vdd, temperature C)
VBIAS = [0.9, 1.1]


PROBE_SAMPLES = 5


def request(scale, samples, processes=PROCESSES, points=POINTS, vbiases=VBIAS):
    units = [{"process": sections(p), "temperature_c": t, "supply_v": {"vdd": v, "vbias": vb}}
             for p in processes for v, t in points for vb in vbiases]
    return {
        "backend": "batch", "netlist": "amp-offset.spice", "models": MODELS,
        "corners": {"units": units}, "analysis": {"kind": "op", "args": ""},
        # seed_scope "shared": sample k is the same die at every PVT point, so offset drift
        # between operating points can be taken per die.
        "monte_carlo": {"n": samples, "seed": SEED, "vary": "mismatch", "seed_scope": "shared",
                        "mismatch_scale": scale},
        "measurements": [{"name": "vos_mv", "expr": "(v(fb)-v(vbias))*1e3", "unit": "mV"}],
        "options": OPTS,
    }


if __name__ == "__main__":
    for name, scale, n in (("amp-offset.request.json", 1, SAMPLES),
                           ("amp-offset.control.request.json", 0, CONTROL_SAMPLES)):
        (BENCH / name).write_text(json.dumps(request(scale, n), indent=2) + "\n")
    for name, scale in (("amp-offset.probe.request.json", 1), ("amp-offset.probe-control.request.json", 0)):
        probe = request(scale, PROBE_SAMPLES, ["typical"], [(3.3, 27)], VBIAS)
        (BENCH / name).write_text(json.dumps(probe, indent=2) + "\n")
