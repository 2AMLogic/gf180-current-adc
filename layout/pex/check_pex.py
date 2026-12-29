#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the committed extracted netlist against the LVS reference, and render its bench view.

Standard library only. The extracted netlist (`klt extract --parasitics`) is compared with
`layout/build/current_adc_macro.spice`, the netlist `klt lvs` matches the layout to:

  * the same nine ports, in the same order;
  * the same device count, with each parasitic series resistor (`R_*`) shorted and each
    parasitic capacitor dropped;
  * the same connectivity, device model and drawn size (W/L, resistor width/length, MIM
    c_width/c_length) -- a graph match anchored at the ports, verified device by device;
  * every MIM capacitor's drawn size equal to the schematic's, with the value it implies;
  * the reset, range and park switches' declared `ad`, `as`, `pd` and `ps` equal to the
    extracted `AD`, `AS`, `PD` and `PS`. LVS compares no MOSFET's diffusion, and the junction
    term is the 125 C floor, so a schematic that declares other sizes than the layout draws
    simulates another floor than the one that will be built (DR-0007).

The match also yields the schematic name of every anonymous extracted net, so the benches can
measure `v(xadc.amp_out)` on the extracted netlist. `current_adc_macro.pex.sim.spice` is the
raw netlist with only those names substituted.

    python3 layout/pex/check_pex.py            verify the committed files (exit 1 on any finding)
    python3 layout/pex/check_pex.py --write    re-render the sim view and `check.json`
"""

from __future__ import annotations

import collections
import hashlib
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent

TOP = "current_adc_macro"
GDS = REPO_ROOT / "layout" / "build" / f"{TOP}.gds"
REFERENCE = REPO_ROOT / "layout" / "build" / f"{TOP}.spice"
RAW = HERE / f"{TOP}.pex.spice"
SIM = HERE / f"{TOP}.pex.sim.spice"
REPORT = HERE / f"{TOP}.pex.report.json"
CHECK = HERE / "check.json"

PINS = "i_in vbias rst_sw range_r2 comp_clk comp_out comp_outb VDD VSS".split()
INTEGRATOR_NETS = ("i_in", "amp_out", "c2_node")
MIM = "cap_mim_2f0_m4m5_noshield"
# The switches on the integrator nets. Their declared junction sizes must be the drawn ones, which
# LVS does not compare: the junction term is the floor at 125 C (DR-0007). Other MOSFETs are not
# checked here; `layout/pex/README.md` says what their declarations are.
SWITCHES = ("XM_rst", "XM_range", "XM_park")
# A MOSFET's junction parameters: the schematic's lower-case `ad` and the extractor's `AD` are
# the same parameter to this check, which lower-cases every parameter name.
JUNCTION = ("ad", "as", "pd", "ps")
SCALE = {"t": 12, "g": 9, "k": 3, "m": -3, "u": -6, "n": -9, "p": -12, "f": -15}
# Primitive model -> terminal roles (equal roles are interchangeable), the drawn size it must match,
# and its junction parameters (MOSFETs only).
PRIMITIVES = {
    "nfet_03v3": (("sd", "g", "sd", "b"), ("w", "l"), ("ad", "as", "pd", "ps")),
    "pfet_03v3": (("sd", "g", "sd", "b"), ("w", "l"), ("ad", "as", "pd", "ps")),
    "ppolyf_u_1k": (("end", "end", "sub"), ("r_width", "r_length"), ()),
    MIM: (("plate", "plate"), ("c_width", "c_length"), ()),
}
# typical-corner area and sidewall terms of the PDK's cap_mim_2f0_m4m5_noshield (sm141064_mim.spice)
MIM_F_PER_M2 = 1.99e-3
MIM_F_PER_M = 2.383e-10


class CheckError(Exception):
    pass


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def logical_lines(text: str) -> list[str]:
    out: list[str] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("*"):
            continue
        if line.startswith("+"):
            out[-1] += " " + line[1:].strip()
        else:
            out.append(line.strip())
    return out


def micron(value: str) -> float:
    m = re.fullmatch(r"([0-9.]+)[uU]", value)
    if not m:
        raise CheckError(f"device size {value!r} is not given in microns")
    return float(m.group(1))


def scaled(value: str) -> Fraction:
    """A SPICE number with its scale suffix (`1p`, `0.75P`, `4U`, `3.5u`), exactly; letters after
    the suffix are ignored, as ngspice ignores them."""
    m = re.fullmatch(r"([0-9.]+)([A-Za-z]*)", value)
    if not m:
        raise CheckError(f"{value!r} is not a number with a scale suffix")
    letters = m.group(2).lower()
    if not letters:
        return Fraction(m.group(1))
    power = 6 if letters.startswith("meg") else SCALE.get(letters[0])
    if power is None:
        raise CheckError(f"{value!r} has no known scale suffix")
    return Fraction(m.group(1)) * Fraction(10) ** power


def split_card(line: str) -> tuple[str, list[str], str, dict[str, str]]:
    """`X<name> nodes... model key=value...` -> (name, nodes, model, params)."""
    line = re.sub(r"\w+='[^']*'", "", line)  # quoted area/perimeter expressions
    tokens = line.split()
    params = {t.split("=", 1)[0].lower(): t.split("=", 1)[1] for t in tokens[1:] if "=" in t}
    plain = [t for t in tokens[1:] if "=" not in t]
    return tokens[0], plain[:-1], plain[-1], params


def parse_subckts(text: str) -> dict[str, tuple[list[str], list[str]]]:
    subckts: dict[str, tuple[list[str], list[str]]] = {}
    current = None
    for line in logical_lines(text):
        low = line.lower()
        if low.startswith(".subckt"):
            tokens = line.split()
            current = tokens[1]
            subckts[current] = (tokens[2:], [])
        elif low.startswith(".ends"):
            current = None
        elif current:
            subckts[current][1].append(line)
    return subckts


def device(name: str, nodes: list[str], model: str, params: dict[str, str]) -> dict:
    if model not in PRIMITIVES:
        raise CheckError(f"{name}: unexpected device model {model}")
    roles, size_keys, junction_keys = PRIMITIVES[model]
    if len(nodes) != len(roles):
        raise CheckError(f"{name}: {model} has {len(nodes)} terminals, expected {len(roles)}")
    for key in ("m", "nf"):
        if float(params.get(key, 1)) != 1:
            raise CheckError(f"{name}: {key}={params[key]} is not supported by this check")
    size = tuple(micron(params[k]) for k in size_keys)
    return {"name": name, "model": model, "size": size, "terms": list(zip(roles, nodes)),
            "junction": {k: params.get(k) for k in junction_keys}}


def flatten(subckts, name: str, prefix: str, ports: dict[str, str]) -> list[dict]:
    devices = []
    for line in subckts[name][1]:
        inst, nodes, model, params = split_card(line)
        if not inst.upper().startswith("X"):
            raise CheckError(f"unexpected card in {name}: {line}")
        nodes = [ports.get(n, prefix + n) for n in nodes]
        if model in subckts:
            child_ports = dict(zip(subckts[model][0], nodes))
            devices += flatten(subckts, model, f"{prefix}{inst.lower()}_", child_ports)
        else:
            devices.append(device(prefix + inst, nodes, model, params))
    return devices


def reference_devices(text: str) -> tuple[list[str], list[dict]]:
    subckts = parse_subckts(text)
    ports = subckts[TOP][0]
    return ports, flatten(subckts, TOP, "", {p: p for p in ports})


def extracted_devices(text: str) -> tuple[list[str], list[dict], dict[str, str]]:
    """Ports, devices with parasitic R shorted, and each raw node's net (its star hub)."""
    subckts = parse_subckts(text)
    if TOP not in subckts:
        raise CheckError(f"no .SUBCKT {TOP}")
    ports, cards = subckts[TOP]
    parent: dict[str, str] = {}

    def find(n: str) -> str:
        while parent.setdefault(n, n) != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    xcards = []
    for line in cards:
        kind = line[0].upper()
        if kind == "X":
            xcards.append(line)
        elif kind == "R":
            name, a, b = line.split()[:3]
            if name == "Rvsubs_dctie":
                continue
            if not re.fullmatch(r"R\w+_t\d+", name) or a != f"{b}__t{name.rsplit('_t', 1)[1]}":
                raise CheckError(f"resistor {name} is not a parasitic star leg: {line}")
            parent[find(a)] = find(b)
        elif kind != "C":
            raise CheckError(f"unexpected card: {line}")
    nodes_of = {}
    devices = []
    for line in xcards:
        inst, nodes, model, params = split_card(line)
        for n in nodes:
            nodes_of[n] = find(n)
        devices.append(device(inst, [find(n) for n in nodes], model, params))
    return ports, devices, nodes_of


def colours(graphs: list[list[dict]], ports: list[str]) -> list[dict[str, int]]:
    """Joint Weisfeiler-Leman refinement of the net/device graphs; returns net colour per graph."""
    table: dict = {}

    def code(key) -> int:
        return table.setdefault(key, len(table))

    nets = [
        {n: code(("pin", n) if n in ports else ("net",)) for d in g for _, n in d["terms"]} for g in graphs
    ]
    classes = 0
    while True:
        new = []
        for g, colour in zip(graphs, nets):
            incident: dict[str, list] = collections.defaultdict(list)
            for d in g:
                dev = (d["model"], d["size"], tuple(sorted((r, colour[n]) for r, n in d["terms"])))
                for role, n in d["terms"]:
                    incident[n].append((role, code(dev)))
            new.append({n: code((colour[n], tuple(sorted(incident[n])))) for n in colour})
        nets = new
        count = len({c for g in nets for c in g.values()})
        if count == classes:
            return nets
        classes = count


def signature(d: dict, rename: dict[str, str]) -> tuple:
    return (d["model"], d["size"], tuple(sorted((r, rename[n]) for r, n in d["terms"])))


def match(ref: list[dict], ext: list[dict], ports: list[str]) -> dict[str, str]:
    """Extracted net -> reference net. Raises unless the two device graphs are identical."""
    ref_col, ext_col = colours([ref, ext], ports)
    if sorted(ref_col.values()) != sorted(ext_col.values()):
        raise CheckError("connectivity, model or drawn size differs from the reference netlist")
    if len(set(ref_col.values())) != len(ref_col):
        raise CheckError("reference nets are not all distinguishable; the net mapping is ambiguous")
    by_colour = {c: n for n, c in ref_col.items()}
    mapping = {n: by_colour[c] for n, c in ext_col.items()}
    identity = {n: n for n in ref_col}
    want = collections.Counter(signature(d, identity) for d in ref)
    got = collections.Counter(signature(d, mapping) for d in ext)
    if want != got:
        raise CheckError("device-by-device comparison differs from the reference netlist")
    return mapping


def mim_farads(width_um: float, length_um: float) -> float:
    w, l = width_um * 1e-6, length_um * 1e-6
    return MIM_F_PER_M2 * w * l + MIM_F_PER_M * 2 * (w + l)


def switch_junctions(ref: list[dict], ext: list[dict], rename: dict[str, str]) -> list[dict]:
    """The switches' declared junction sizes against the extracted ones, switch by switch.

    LVS compares no MOSFET's diffusion, so this is what holds the schematic's `ad`, `as`, `pd`
    and `ps` (`AD`, `AS`, `PD`, `PS` as the extractor writes them) to what the layout draws. A
    switch is found in the extracted netlist by its signature, which must be its alone in the
    reference. Both netlists write a MOSFET `d g s b`, so `ad` and `pd` belong to the first
    source/drain terminal and `as` and `ps` to the second. Returns one row per switch: the
    extracted device and the sizes in um^2 and um.
    """
    identity = {n: n for d in ref for _, n in d["terms"]}
    by_signature: dict[tuple, list[dict]] = collections.defaultdict(list)
    for d in ext:
        by_signature[signature(d, rename)].append(d)
    rows = []
    for name in SWITCHES:
        named = [d for d in ref if d["name"] == name]
        if len(named) != 1:
            raise CheckError(f"{len(named)} reference devices are named {name}, expected 1")
        switch = named[0]
        sig = signature(switch, identity)
        if sum(signature(d, identity) == sig for d in ref) != 1:
            raise CheckError(f"{name} is not told apart from every other reference device")
        found = by_signature[sig]
        if len(found) != 1:
            raise CheckError(f"{name}: {len(found)} extracted devices match it, expected 1")
        drawn = found[0]
        row: dict = {"reference": name, "extracted": drawn["name"]}
        for key in JUNCTION:
            want, got = switch["junction"][key], drawn["junction"][key]
            if want is None or got is None:
                side = "reference" if want is None else "extracted"
                raise CheckError(f"{name}: the {side} netlist does not state {key} (declared {want!r}, extracted {got!r})")
            if scaled(want) != scaled(got):
                raise CheckError(f"{name}: declared {key}={want} differs from the extracted {key.upper()}={got}")
            unit = 1e12 if key in ("ad", "as") else 1e6
            row.setdefault("ad_as_um2" if unit == 1e12 else "pd_ps_um", []).append(float(scaled(want) * unit))
        rows.append(row)
    return rows


def mim_table(devices: list[dict], rename: dict[str, str]) -> list[dict]:
    rows = []
    for d in devices:
        if d["model"] == MIM:
            w, l = d["size"]
            rows.append({"plates": sorted(rename[n] for _, n in d["terms"]), "c_width_um": w,
                         "c_length_um": l, "derived_typical_pF": round(mim_farads(w, l) * 1e12, 4)})
    return sorted(rows, key=lambda r: (r["plates"], r["c_width_um"], r["c_length_um"]))


def compare(reference_text: str, extracted_text: str) -> tuple[dict, dict[str, str]]:
    """The structural check. Returns (findings record, raw net name -> reference net name)."""
    ref_ports, ref = reference_devices(reference_text)
    ext_ports, ext, _ = extracted_devices(extracted_text)
    if ref_ports != PINS:
        raise CheckError(f"reference ports {ref_ports} are not the expected {PINS}")
    if ext_ports != PINS:
        raise CheckError(f"extracted ports {ext_ports} are not the expected {PINS}")
    if len(ref) != len(ext):
        raise CheckError(f"device count: reference {len(ref)}, extracted {len(ext)}")
    missing = [p for p in PINS if not any(n == p for d in ext for _, n in d["terms"])]
    if missing:
        raise CheckError(f"ports with no device terminal in the extracted netlist: {missing}")
    mapping = match(ref, ext, PINS)
    identity = {n: n for d in ref for _, n in d["terms"]}
    ref_mim = mim_table(ref, identity)
    ext_mim = mim_table(ext, mapping)
    if ref_mim != ext_mim:
        raise CheckError("MIM capacitor sizes or plates differ from the schematic")
    record = {
        "device_count": {"reference": len(ref), "extracted": len(ext)},
        "device_models": dict(sorted(collections.Counter(d["model"] for d in ext).items())),
        "pins": ext_ports,
        "mim_capacitors": ext_mim,
        "switch_junctions": switch_junctions(ref, ext, mapping),
    }
    return record, mapping


def render_sim(raw: str, mapping: dict[str, str]) -> str:
    """The raw netlist with each anonymous `\\$N` net renamed to its schematic name."""
    numbers = {k[2:]: v for k, v in mapping.items() if k.startswith("\\$")}

    def sub(m: re.Match) -> str:
        if m.group(1) not in numbers:
            raise CheckError(f"no schematic name for extracted net ${m.group(1)}")
        return numbers[m.group(1)]

    header = f"* {RAW.name} with anonymous nets renamed by layout/pex/check_pex.py; do not edit.\n"
    body = [l if l.startswith("*") else re.sub(r"\\\$(\d+)", sub, l) for l in raw.splitlines()]
    return header + "\n".join(body) + "\n"


def capacitance_totals(report: dict, mapping: dict[str, str]) -> dict:
    out = {}
    for net in report["parasitics"]["nets"]:
        name = mapping.get(net["net"], net["net"])
        if name in INTEGRATOR_NETS:
            coupled = {mapping.get(c["net"], c["net"]): c["capacitance_ff"] for c in net["coupled"]}
            out[name] = {
                "to_substrate_fF": round(net["capacitance_ff"], 3),
                "coupled_fF": round(sum(coupled.values()), 3),
                "total_fF": round(net["capacitance_ff"] + sum(coupled.values()), 3),
                "series_resistance_ohm": round(net["resistance_ohm"], 1),
                "coupled_over_1fF": {k: round(v, 3) for k, v in sorted(coupled.items()) if v >= 1},
                "coupled_to_integrator_fF": {k: round(v, 3) for k, v in sorted(coupled.items())
                                             if k in INTEGRATOR_NETS},
            }
    if set(out) != set(INTEGRATOR_NETS):
        raise CheckError(f"report has no parasitics for {set(INTEGRATOR_NETS) - set(out)}")
    return out


def build() -> tuple[str, dict]:
    """(sim netlist text, check record) from the committed stream, reference, netlist and report."""
    report = json.loads(REPORT.read_text())
    raw = RAW.read_bytes()
    if report["provenance"]["input"]["content_hash"] != sha256(GDS.read_bytes()):
        raise CheckError("the extraction report does not describe the committed GDS")
    if "sha256:" + report["netlist_sha256"] != sha256(raw):
        raise CheckError("the extraction report does not describe the committed netlist")
    record, mapping = compare(REFERENCE.read_text(), raw.decode())
    record = {
        "stream_sha256": sha256(GDS.read_bytes()),
        "reference_sha256": sha256(REFERENCE.read_bytes()),
        "extracted_sha256": sha256(raw),
        "klt_git_commit": report["provenance"]["klt_git_commit"],
        "klayout_version": report["provenance"]["klayout_version"],
        **record,
        "integrator_parasitics": capacitance_totals(report, mapping),
        "total_parasitic_capacitance_fF": round(report["parasitics"]["total_capacitance_ff"], 3),
        "net_names": dict(sorted((k, v) for k, v in mapping.items() if k != v)),
    }
    return render_sim(raw.decode(), mapping), record


def main(argv: list[str]) -> int:
    try:
        sim, record = build()
    except CheckError as exc:
        print(f"check_pex: FAIL: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(record, indent=1) + "\n"
    if "--write" in argv:
        SIM.write_text(sim)
        CHECK.write_text(text)
    else:
        for path, want in ((SIM, sim), (CHECK, text)):
            if not path.is_file() or path.read_text() != want:
                print(f"check_pex: FAIL: {path.name} is stale", file=sys.stderr)
                return 1
    print(f"check_pex: pass: {record['device_count']['extracted']} devices, {len(record['pins'])} ports, "
          f"{len(record['mim_capacitors'])} MIM capacitors match the schematic; "
          f"{len(record['switch_junctions'])} switches declare the junctions the layout draws")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
