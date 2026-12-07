#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Headless ngspice PVT & closed-loop conversion verifier for `design/current_adc_macro.spice`.

Verifies against installed GF180MCU-D models (`~/.ciel/gf180mcuD` or `$PDK_ROOT`):
  1. Integrating amplifier open-loop DC offset (`<= 15 mV`), DC gain (`>= 60 dB`),
     gain-bandwidth (`>= 10 MHz` loaded by `7.7 pF + comparator_dut`), and phase margin (`>= 60 deg`)
     across 7 extreme MOS/Res/MIM PVT corners (`-40..125 C`, `2.97..3.63 V`, `vbias = 0.9..1.1 V`).
  2. Closed-loop transient conversions of the full `current_adc_macro` (including Bias-2 switches,
     matched Option-B MIM integration bank, VDD/2 trip divider, and pinned `comparator_dut`):
       - R1 (`range_r2 = 0`, 2 MHz strobe): 3 nA ref, 10 nA top, 1.25 nA antifuse read current.
       - R2 (`range_r2 = 1`, 20 MHz strobe): 300 nA ref, 1 uA top, 50 nA mid-range.
     Asserts calibrated accuracy within `+-2.5%` (spec Row 4 candidate `+-5%`) and virtual-ground
     deviation `|V(i_in) - vbias| <= 5 mV` (spec Row 7 candidate `+-50 mV`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
REPORT_PATH = HERE / "reports" / "analog_verification.json"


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


def run_ngspice(td: Path, deck_name: str, deck_text: str) -> str:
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
    if not shutil.which("ngspice"):
        raise RuntimeError("ngspice binary not found on PATH")
    pdk_dir = find_pdk_variant()
    design_inc = pdk_dir / "libs.tech" / "ngspice" / "design.ngspice"
    model_lib = pdk_dir / "libs.tech" / "ngspice" / "sm141064.ngspice"
    macro_spice = (REPO_ROOT / "layout" / "build" / "current_adc_macro.spice").read_text()

    corners = [
        ("typical", "res_typical", "mimcap_typical", 27, 3.30, 1.0),
        ("ss", "res_ss", "mimcap_ss", 125, 2.97, 1.1),
        ("ss", "res_ss", "mimcap_ss", -40, 2.97, 0.9),
        ("ff", "res_ff", "mimcap_ff", 125, 3.63, 0.9),
        ("ff", "res_ff", "mimcap_ff", -40, 3.63, 1.1),
        ("fs", "res_typical", "mimcap_typical", 125, 2.97, 1.1),
        ("sf", "res_typical", "mimcap_typical", -40, 2.97, 0.9),
    ]

    ac_records = []
    with tempfile.TemporaryDirectory() as td_s:
        td = Path(td_s)
        (td / ".spiceinit").write_text("set num_threads=1\nset measureprec=12\nset numdgt=12\n")
        (td / "macro.spice").write_text(macro_spice)

        for mos_c, res_c, mim_c, temp_c, vdd, vbias in corners:
            deck = f"""* Open-loop AC + DC check ({mos_c}, {temp_c}C, VDD={vdd}, vbias={vbias})
.include "{design_inc}"
.lib "{model_lib}" {mos_c}
.lib "{model_lib}" {mim_c}
.lib "{model_lib}" {res_c}
.include "macro.spice"
.temp {temp_c}
Vdd sup 0 {vdd}
Vss gnd_n 0 0
Vcm vbias 0 {vbias}
Xbias p_bias comp_ibias sup gnd_n current_adc_bias
Xamp vbias fb_in p_bias amp_out sup gnd_n current_adc_amp
R_fb amp_out fb_in 100G
Vin_ac fb_in_ac 0 DC 0 AC -1
C_ac fb_in_ac fb_in 1
Xcl0 amp_out gnd_n cap_mim_2f0_m4m5_noshield c_length=19.44u c_width=19.44u m=10
Vtrip vtrip 0 {vdd / 2.0}
Vclk cclk 0 0
Xcomp amp_out vtrip cclk comp_ibias dout doutb sup gnd_n comparator_dut
.control
op
let vos_mv = (v(amp_out) - v(vbias))*1e3
print vos_mv
ac dec 40 1 1e9
let gain_db = vdb(amp_out)
let phase_deg = cphase(amp_out)*180/pi + 180
meas ac dc_gain_db FIND gain_db AT=1
meas ac gbw_hz WHEN gain_db=0
meas ac pm_deg FIND phase_deg WHEN gain_db=0
quit
.endc
.end
"""
            out = run_ngspice(td, "ac.spice", deck)
            vos_mv = parse_meas(out, "vos_mv")
            dc_gain = parse_meas(out, "dc_gain_db")
            gbw_hz = parse_meas(out, "gbw_hz")
            pm_deg = parse_meas(out, "pm_deg")

            assert abs(vos_mv) <= 15.0, f"Offset {vos_mv} mV > 15 mV at {mos_c}"
            assert dc_gain >= 60.0, f"DC gain {dc_gain} dB < 60 dB at {mos_c}"
            assert gbw_hz >= 10.0e6, f"GBW {gbw_hz / 1e6:.2f} MHz < 10 MHz at {mos_c}"
            assert pm_deg >= 60.0, f"PM {pm_deg:.1f} deg < 60 deg at {mos_c}"

            ac_records.append(
                {
                    "corner": f"{mos_c}_{temp_c}C_{vdd:.2f}V_vb{vbias:.1f}V",
                    "vos_mv": round(vos_mv, 6),
                    "dc_gain_db": round(dc_gain, 2),
                    "gbw_mhz": round(gbw_hz / 1e6, 2),
                    "phase_margin_deg": round(pm_deg, 2),
                }
            )

        def sim_closed_loop(r2_v: float, clk_per_ns: float, i_str: str, sim_us: int, step_ns: int) -> tuple[int, float]:
            half = clk_per_ns / 2.0
            pw = half - 0.4
            t_mid_us = min(3.5, sim_us * 0.4)
            d = f"""* Closed-loop conversion
.include "{design_inc}"
.lib "{model_lib}" typical
.lib "{model_lib}" mimcap_typical
.lib "{model_lib}" res_typical
.include "macro.spice"
Vdd sup 0 3.3
Vss gnd_n 0 0
Vbias vb 0 1.0
I_dut i_in 0 DC {i_str}
Vrst rst_sw 0 PWL(0 3.3 1.0u 3.3 1.001u 0)
Vr2 range_r2 0 {r2_v}
Vclk comp_clk 0 PULSE(0 3.3 {half}n 0.2n 0.2n {pw}n {clk_per_ns}n)
Xmacro i_in vb rst_sw range_r2 comp_clk comp_out comp_outb sup gnd_n current_adc_macro
.control
tran {step_ns}n {sim_us}u
meas tran t_trip WHEN v(comp_out)=1.65 RISE=1 TD=1.02u
meas tran v_in_mid FIND v(i_in) AT={t_mid_us}u
quit
.endc
.end
"""
            out = run_ngspice(td, "tran.spice", d)
            t_trip = parse_meas(out, "t_trip")
            v_in_mid = parse_meas(out, "v_in_mid")
            cnt = int(round((t_trip - 1.0e-6) / (clk_per_ns * 1e-9)))
            vin_err_mv = (v_in_mid - 1.0) * 1e3
            assert abs(vin_err_mv) <= 5.0, f"|V(i_in) - vbias| = {vin_err_mv:.2f} mV > 5 mV"
            return cnt, round(vin_err_mv, 4)

        n_r1_ref, e_r1_ref = sim_closed_loop(0.0, 500.0, "3.0n", 220, 25)
        n_r1_10n, e_r1_10n = sim_closed_loop(0.0, 500.0, "10.0n", 80, 10)
        n_r1_af, e_r1_af = sim_closed_loop(0.0, 500.0, "1.25n", 480, 50)

        n_r2_ref, e_r2_ref = sim_closed_loop(3.3, 50.0, "300n", 25, 2)
        n_r2_1u, e_r2_1u = sim_closed_loop(3.3, 50.0, "1.0u", 10, 1)
        n_r2_50n, e_r2_50n = sim_closed_loop(3.3, 50.0, "50n", 120, 10)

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
        "schema": "current_adc.analog_verification/1",
        "pdk_variant": "gf180mcuD",
        "open_pdks_commit": "f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7",
        "comparator_commit": "cc289f9b5237be377ef2224008f7a524d99616d4",
        "amplifier_open_loop_7p7pf_corners": ac_records,
        "closed_loop_calibrated_conversions": {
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
        f"PASS: Analog ngspice verification (7 PVT corners: GBW {min(r['gbw_mhz'] for r in ac_records):.2f}.."
        f"{max(r['gbw_mhz'] for r in ac_records):.2f} MHz, gain >= {min(r['dc_gain_db'] for r in ac_records):.1f} dB; "
        f"R1 1.25nA err={r1_af_err:+.2f}%, R2 1uA err={r2_1u_err:+.2f}%)"
    )


if __name__ == "__main__":
    main()
