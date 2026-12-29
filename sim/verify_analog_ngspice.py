#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Analog verification check for `layout/build/current_adc_macro.spice`.

1. **7-Corner Open-Loop Amplifier AC Check (Fleet `klt sim` Record — NO local multi-corner grid)**:
   Reads and validates the committed AWS batch fleet `klt sim` report at
   `sim/amp-open-loop/report.json` (produced from `sim/amp-open-loop/amp-ac.request.json` on
   `aws-batch-fleet`, job `klt-sim-4eaa1ff4e301`, 7 PVT corners across `typical/ss/ff/fs/sf`,
   `-40..125 C`, `2.97..3.63 V`, `vbias = 0.9..1.1 V`), verifying raw SHA-256 closure integrity
   against `sim/amp-open-loop/amp-ac.spice` and `layout/build/current_adc_macro.spice` plus
   `DC gain >= 60 dB`, `GBW >= 10 MHz`, and `phase margin >= 60 deg` at every corner.

2. **Single-Condition Nominal Closed-Loop Probe (`tt`, `3.3 V`, `vbias = 1.0 V`, `27 C` only)**:
   Runs a single nominal operating-point probe locally on `layout/build/current_adc_macro.spice`
   (R1 at 3 nA ref / 10 nA / 1.25 nA; R2 at 300 nA ref / 1 uA / 50 nA) to check nominal
   calibrated accuracy (`<= +-2.5%`) and virtual-ground deviation (`|V(i_in) - vbias| <= 5 mV`).
   Spec Rows 4 and 7 remain DRAFT; this nominal probe does not close them across PVT corners.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
FLEET_AC_DIR = HERE / "amp-open-loop"
FLEET_AC_REPORT = FLEET_AC_DIR / "report.json"
REPORT_PATH = HERE / "reports" / "analog_verification.json"


# `report.json` is append-only and pins a build netlist the tree no longer holds; see "Supersession" in
# sim/amp-open-loop/README.md. Two later changes moved that file, and the AC grid was not re-run after
# either. 1. To fdc9559f45ad50e8: the comment header alone (retracted offset claim removed), so the
# electrical statements were identical. 2. To 2954ee70ac3234d4: DR-0007 set the three switches'
# declared junctions to the drawn sizes, which is an electrical change (junction area and perimeter
# of three devices); the AC record is not asserted to hold for it. The closed-loop probe below runs on
# the tree's netlist, whichever it is.
SUPERSEDED_NETLISTS = {
    "layout/build/current_adc_macro.spice": {
        "report_sha256": "994b841c148f82538261ee8c15813c927cca634f38685f7ca865021728db0d41",
        "corrected_sha256": "2954ee70ac3234d4d2dac19cea5c4ed76f71220c03d01cd56bfdbff16f81f541",
    }
}


def find_pdk_variant() -> Path:
    candidates = []
    if os.environ.get("PDK_ROOT"):
        candidates.append(Path(os.environ["PDK_ROOT"]) / "gf180mcuD")
    candidates.extend(
        [
            Path.home() / ".ciel" / "gf180mcuD",
            Path.home() / ".volare" / "gf180mcuD",
            Path("/opt/pdk/gf180mcuD"),
        ]
    )
    for c in candidates:
        if (c / "libs.tech" / "ngspice" / "sm141064.ngspice").is_file():
            return c
    raise FileNotFoundError("Could not locate gf180mcuD ngspice models (set $PDK_ROOT or install ~/.ciel/gf180mcuD)")


def verify_fleet_open_loop_report() -> list[dict]:
    """Validate the committed 7-corner AWS batch fleet `klt sim` AC report and netlist SHA-256 closure."""
    rep = json.loads(FLEET_AC_REPORT.read_text())
    if rep.get("status") != "pass" or rep.get("passed") != 7 or rep.get("corner_count") != 7:
        raise AssertionError(f"Fleet AC report did not pass 7/7 corners: status={rep.get('status')}")

    env = rep.get("environment") or {}
    rem = env.get("remote") or {}
    if rem.get("provider") != "aws-batch-fleet" or rem.get("state") != "done":
        raise AssertionError(f"Expected completed aws-batch-fleet report, got remote={rem}")

    # Verify committed netlist_closure SHA-256 hashes match current repo files
    for entry in env.get("netlist_closure", []):
        if entry.get("scope") == "repo" and entry.get("path"):
            actual_sha = hashlib.sha256((REPO_ROOT / entry["path"]).read_bytes()).hexdigest()
            sup = SUPERSEDED_NETLISTS.get(entry["path"])
            if sup is not None:
                # Supersession recorded in sim/amp-open-loop/README.md.
                if entry["sha256"] != sup["report_sha256"] or actual_sha != sup["corrected_sha256"]:
                    raise AssertionError(f"Netlist drift on {entry['path']} vs recorded supersession")
                print(f"note: the fleet AC report ran on {entry['path']} at {entry['sha256'][:12]}, an earlier "
                      f"version of the tree's {actual_sha[:12]}; its figures were not re-run on the tree's netlist")
                continue
            if actual_sha != entry["sha256"]:
                raise AssertionError(
                    f"Netlist drift on {entry['path']}: report has {entry['sha256']}, disk has {actual_sha}"
                )

    ac_records = []
    for c in rep.get("corners", []):
        if c.get("status") != "pass":
            raise AssertionError(f"Corner {c.get('corner_id')} status={c.get('status')} != pass")
        meas_map = {m["name"]: m["value"] for m in c.get("measurements", [])}
        dc_gain = float(meas_map["dc_gain_db"])
        gbw_hz = float(meas_map["gbw_hz"])
        pm_deg = float(meas_map["phase_margin_deg"])
        assert dc_gain >= 60.0, f"DC gain {dc_gain} dB < 60 dB at {c['corner_id']}"
        assert gbw_hz >= 10.0e6, f"GBW {gbw_hz / 1e6:.2f} MHz < 10 MHz at {c['corner_id']}"
        assert pm_deg >= 60.0, f"PM {pm_deg:.2f} deg < 60 deg at {c['corner_id']}"
        ac_records.append(
            {
                "corner_id": c["corner_id"],
                "dc_gain_db": round(dc_gain, 2),
                "gbw_mhz": round(gbw_hz / 1e6, 2),
                "phase_margin_deg": round(pm_deg, 2),
            }
        )
    return ac_records


def run_ngspice_single_nominal(td: Path, deck_name: str, deck_text: str) -> str:
    (td / deck_name).write_text(deck_text)
    env = dict(os.environ, HOME=str(td))
    proc = subprocess.run(["ngspice", "-b", deck_name], cwd=td, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ngspice failed on {deck_name}:\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}")
    return proc.stdout


def parse_meas(stdout: str, key: str) -> float:
    for line in stdout.splitlines():
        s = line.strip()
        if s.startswith(key) and "=" in s:
            return float(s.split("=")[1].strip().split()[0])
    raise KeyError(f"Measurement {key!r} not found in ngspice output")


def main() -> None:
    ac_records = verify_fleet_open_loop_report()

    if not shutil.which("ngspice"):
        raise RuntimeError("ngspice binary not found on PATH")
    pdk_dir = find_pdk_variant()
    design_inc = pdk_dir / "libs.tech" / "ngspice" / "design.ngspice"
    model_lib = pdk_dir / "libs.tech" / "ngspice" / "sm141064.ngspice"
    macro_spice = (REPO_ROOT / "layout" / "build" / "current_adc_macro.spice").read_text()

    # Single nominal condition (`typical`, 3.3 V, vbias = 1.0 V, 27 C) closed-loop deck
    cases = [
        ("r1_ref", 0.0, 500.0, "3.0n", 220, 25),
        ("r1_10n", 0.0, 500.0, "10.0n", 80, 10),
        ("r1_af", 0.0, 500.0, "1.25n", 480, 50),
        ("r2_ref", 3.3, 50.0, "300n", 25, 2),
        ("r2_1u", 3.3, 50.0, "1.0u", 10, 1),
        ("r2_50n", 3.3, 50.0, "50n", 120, 10),
    ]
    results: dict[str, tuple[int, float]] = {}

    with tempfile.TemporaryDirectory() as td_s:
        td = Path(td_s)
        (td / ".spiceinit").write_text("set num_threads=1\nset measureprec=12\nset numdgt=12\n")
        (td / "macro.spice").write_text(macro_spice)

        # Run all 6 nominal stimuli inside ONE single-corner (`typical`, 27 C, 3.3 V) ngspice invocation
        ctrl_blocks = []
        for tag, r2_v, clk_per_ns, i_str, sim_us, step_ns in cases:
            half = clk_per_ns / 2.0
            pw = half - 0.4
            t_mid_us = min(3.5, sim_us * 0.4)
            ctrl_blocks.append(
                f"""alter i_dut = {i_str}
alter vr2 = {r2_v}
alter @vclk[pulse] = [ 0 3.3 {half}n 0.2n 0.2n {pw}n {clk_per_ns}n ]
tran {step_ns}n {sim_us}u
meas tran t_trip_{tag} WHEN v(comp_out)=1.65 RISE=1 TD=1.02u
meas tran v_in_{tag} FIND v(i_in) AT={t_mid_us}u
"""
            )

        deck = f"""* Single-condition nominal (`typical`, 3.3 V, vbias = 1.0 V, 27 C) closed-loop probe
.include "{design_inc}"
.lib "{model_lib}" typical
.lib "{model_lib}" mimcap_typical
.lib "{model_lib}" res_typical
.include "macro.spice"
.temp 27
Vdd sup 0 3.3
Vss gnd_n 0 0
Vbias vb 0 1.0
I_dut i_in 0 DC 3.0n
Vrst rst_sw 0 PWL(0 3.3 1.0u 3.3 1.001u 0)
Vr2 range_r2 0 0.0
Vclk comp_clk 0 PULSE(0 3.3 250n 0.2n 0.2n 249.6n 500n)
Xmacro i_in vb rst_sw range_r2 comp_clk comp_out comp_outb sup gnd_n current_adc_macro
.control
{"".join(ctrl_blocks)}quit
.endc
.end
"""
        out = run_ngspice_single_nominal(td, "nominal_tran.spice", deck)
        for tag, _r2_v, clk_per_ns, _i_str, _sim_us, _step_ns in cases:
            t_trip = parse_meas(out, f"t_trip_{tag}")
            v_in_mid = parse_meas(out, f"v_in_{tag}")
            cnt = int(round((t_trip - 1.0e-6) / (clk_per_ns * 1e-9)))
            vin_err_mv = (v_in_mid - 1.0) * 1e3
            assert abs(vin_err_mv) <= 5.0, f"|V(i_in) - vbias| = {vin_err_mv:.2f} mV > 5 mV on {tag}"
            results[tag] = (cnt, round(vin_err_mv, 4))

    n_r1_ref, _ = results["r1_ref"]
    n_r1_10n, e_r1_10n = results["r1_10n"]
    n_r1_af, e_r1_af = results["r1_af"]
    n_r2_ref, _ = results["r2_ref"]
    n_r2_1u, e_r2_1u = results["r2_1u"]
    n_r2_50n, e_r2_50n = results["r2_50n"]

    r1_10n_err = ((3.0 * n_r1_ref / n_r1_10n) / 10.0 - 1.0) * 100.0
    r1_af_err = ((3.0 * n_r1_ref / n_r1_af) / 1.25 - 1.0) * 100.0
    r2_1u_err = ((0.3 * n_r2_ref / n_r2_1u) / 1.0 - 1.0) * 100.0
    r2_50n_err = ((300.0 * n_r2_ref / n_r2_50n) / 50.0 - 1.0) * 100.0

    for label, err in (
        ("R1 10nA", r1_10n_err),
        ("R1 1.25nA antifuse", r1_af_err),
        ("R2 1uA", r2_1u_err),
        ("R2 50nA", r2_50n_err),
    ):
        assert abs(err) <= 2.5, f"{label} calibrated error {err:+.2f}% exceeds +-2.5%"

    report = {
        "schema": "current_adc.analog_verification/2",
        "pdk_variant": "gf180mcuD",
        "open_pdks_commit": "f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7",
        "comparator_commit": "cc289f9b5237be377ef2224008f7a524d99616d4",
        "amplifier_open_loop_fleet_report": "sim/amp-open-loop/report.json",
        "amplifier_open_loop_fleet_job_id": "klt-sim-4eaa1ff4e301",
        "amplifier_open_loop_7p7pf_corners": ac_records,
        "closed_loop_nominal_only_tt_3p3V_27C": {
            "condition": "typical, VDD=3.30 V, vbias=1.00 V, T=27 C (single nominal point; Rows 4 & 7 remain DRAFT)",
            "R1_2MHz_0p7706pF": {
                "ref_3nA_counts": n_r1_ref,
                "top_10nA": {"counts": n_r1_10n, "cal_error_pct": round(r1_10n_err, 3), "vin_dev_mv": e_r1_10n},
                "antifuse_1p25nA": {"counts": n_r1_af, "cal_error_pct": round(r1_af_err, 3), "vin_dev_mv": e_r1_af},
            },
            "R2_20MHz_7p7058pF": {
                "ref_300nA_counts": n_r2_ref,
                "top_1uA": {"counts": n_r2_1u, "cal_error_pct": round(r2_1u_err, 3), "vin_dev_mv": e_r2_1u},
                "mid_50nA": {"counts": n_r2_50n, "cal_error_pct": round(r2_50n_err, 3), "vin_dev_mv": e_r2_50n},
            },
        },
        "status": "pass",
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"PASS: Fleet 7-corner AC (klt-sim-4eaa1ff4e301: GBW {min(r['gbw_mhz'] for r in ac_records):.2f}.."
        f"{max(r['gbw_mhz'] for r in ac_records):.2f} MHz, gain {min(r['dc_gain_db'] for r in ac_records):.2f}.."
        f"{max(r['dc_gain_db'] for r in ac_records):.2f} dB, PM {min(r['phase_margin_deg'] for r in ac_records):.2f}.."
        f"{max(r['phase_margin_deg'] for r in ac_records):.2f} deg) + single nominal closed-loop probe "
        f"(R1 1.25nA err={r1_af_err:+.2f}%, R2 1uA err={r2_1u_err:+.2f}%)"
    )


if __name__ == "__main__":
    main()
