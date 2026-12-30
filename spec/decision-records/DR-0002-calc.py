#!/usr/bin/env python3
"""Reproduces and verifies every numeric derivation in spec/target-spec.md and
spec/decision-records/DR-0001..DR-0004 from the stated PDK, sibling, and
design-to inputs.

Run:
    python3 spec/decision-records/DR-0002-calc.py

Primary external inputs (all cited in DR-0001, DR-0002, and DR-0003):
- gf180mcuD (open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7):
    * cap_mim_2f0ff: c_cox = 1.99e-3 F/m^2, mimcap_ff = 0.90, mimcap_ss = 1.10
      (libs.tech/ngspice/sm141064_mim.ngspice).
    * Switch/junction leakage and subthreshold swing (84.3 and 111.2 mV/dec for
      nfet_03v3, 91.3 mV/dec for nfet_06v0): transcribed from committed outputs
      under sim/switch-leakage/{typical,ffss,junction}/ (see
      DR-0002-switch-leakage.spice).
- Sibling pins:
    * gf180-comparator @ cc289f9b5237be377ef2224008f7a524d99616d4 (at fixed
      dut_vcm = 1.65 V): whole-comparator offset 2.994..3.795 mV (3sigma,
      rounded to 3.8 mV), target 15 mV (3sigma); input-referred noise
      128.8 uV rms; decision time 3.190 ns at 0.1 mV overdrive; kickback
      8.49..14.58 mV post-layout into 1 kOhm (~10 mV); placed area 0.0206 mm^2.
    * gf180-sar-adc @ c7f03db721c45cc8a6f89f9cd6e0922dd361be89: back-extracted
      effective-area pair Pelgrom coefficient A_Vt = 7.208 mV*um (nfet_03v3).
"""

from __future__ import annotations

import math


def _assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(
            f"{label}: got {actual:.6g}, expected {expected:.6g} (tol {tol:.6g})"
        )


def main() -> None:
    # -----------------------------------------------------------------------
    # 1. Supply, bias, ramp swing, clock, and counter (Rows 7, 8, 9, 10, 11)
    # -----------------------------------------------------------------------
    vdd_nom = 3.3
    vdd_tol = 0.10
    vdd_min = vdd_nom * (1.0 - vdd_tol)  # 2.97 V
    vdd_max = vdd_nom * (1.0 + vdd_tol)  # 3.63 V

    vbias_nom = 1.0
    vbias_min = 0.9
    vbias_max = 1.1

    vtrip_nom = vdd_nom / 2.0  # 1.65 V (fixed dut_vcm of gf180-comparator@cc289f9)
    vtrip_min = vdd_min / 2.0  # 1.485 V
    vtrip_max = vdd_max / 2.0  # 1.815 V
    vtrip_span_from_1v65 = vtrip_max - vtrip_nom  # 0.165 V

    vsw_nom = vtrip_nom - vbias_nom  # 0.65 V
    vsw_vbias_min = vtrip_nom - vbias_max  # 0.55 V at 3.3 V, vbias = 1.1 V
    vsw_vbias_max = vtrip_nom - vbias_min  # 0.75 V at 3.3 V, vbias = 0.9 V

    f_clk_nom = 20.0e6
    clk_tol = 0.01
    f_clk_min = f_clk_nom * (1.0 - clk_tol)  # 19.8 MHz
    f_clk_max = f_clk_nom * (1.0 + clk_tol)  # 20.2 MHz

    counter_bits = 15
    count_sat = (1 << counter_bits) - 1  # 32,767
    ovf_clocks = 1 << counter_bits  # 32,768th count clock asserts ovf
    t_conv_max_s = 20.0e-3  # Row 8: <= 20 ms

    _assert_close(vdd_min, 2.97, 1e-9, "Row 11 vdd_min")
    _assert_close(vdd_max, 3.63, 1e-9, "Row 11 vdd_max")
    _assert_close(vtrip_min, 1.485, 1e-9, "DR-0003 s3 vtrip_min")
    _assert_close(vtrip_max, 1.815, 1e-9, "DR-0003 s3 vtrip_max")
    _assert_close(vtrip_span_from_1v65, 0.165, 1e-9, "DR-0003 s3 165 mV span")
    _assert_close(vsw_nom, 0.65, 1e-9, "DR-0001 s3 nominal swing")
    _assert_close(vsw_vbias_min, 0.55, 1e-9, "DR-0001 s3 swing at vbias=1.1 V")
    _assert_close(vsw_vbias_max, 0.75, 1e-9, "DR-0001 s3 swing at vbias=0.9 V")
    _assert_close(f_clk_min, 19.8e6, 1.0, "Row 9 f_clk_min")
    _assert_close(f_clk_max, 20.2e6, 1.0, "Row 9 f_clk_max")
    assert count_sat == 32_767
    assert ovf_clocks == 32_768

    print("=== 1. Supply, Swing, Clock, Counter (Rows 8, 9, 10, 11) ===")
    print(f"VDD = {vdd_nom:.2f} V [{vdd_min:.2f} V, {vdd_max:.2f} V]")
    print(
        f"V_trip = VDD/2 = {vtrip_nom:.3f} V [{vtrip_min:.3f} V, {vtrip_max:.3f} V] "
        f"(+/-{vtrip_span_from_1v65 * 1e3:.0f} mV from 1.65 V)"
    )
    print(
        f"V_sw (3.3 V) = {vsw_nom:.2f} V nominal "
        f"[{vsw_vbias_min:.2f} V .. {vsw_vbias_max:.2f} V over vbias 0.9..1.1 V]"
    )
    print(f"Clock = {f_clk_nom / 1e6:.1f} MHz [{f_clk_min / 1e6:.1f}, {f_clk_max / 1e6:.1f}] MHz")
    print(f"Counter = {counter_bits}-bit unsigned (saturates at {count_sat} on clock {ovf_clocks})")

    # -----------------------------------------------------------------------
    # 2. Range capacitors, MIM density, and R3 Pelgrom sizing (Rows 1, 2, 13)
    # -----------------------------------------------------------------------
    c_cox = 1.99e-3  # F/m^2 = 1.99 fF/um^2 (cap_mim_2f0ff, sm141064_mim.ngspice)
    mim_ff = 0.90
    mim_ss = 1.10

    n_top_nom = 100
    n_bot_nom = 10_000
    assert n_bot_nom // n_top_nom == 100  # Exact 100:1 count ratio per range (Row 2)

    # DR-0002 s3 undivided capacitor table at f_clk = 20 MHz, N_top = 100, V_sw = 0.65 V
    q_10na = 10.0e-9 * n_top_nom / f_clk_nom  # 50 fC
    q_1ua = 1.0e-6 * n_top_nom / f_clk_nom  # 5 pC
    q_100ua = 100.0e-6 * n_top_nom / f_clk_nom  # 500 pC

    c_undiv_10na = q_10na / vsw_nom  # 76.923 fF -> 77 fF
    c_undiv_1ua = q_1ua / vsw_nom  # 7.6923 pF -> 7.7 pF
    c_undiv_100ua = q_100ua / vsw_nom  # 769.23 pF -> 770 pF

    area_10na_um2 = c_undiv_10na / c_cox * 1e12  # 38.65 um^2 (~39 um^2)
    area_1ua_um2 = c_undiv_1ua / c_cox * 1e12  # 3,865 um^2 (~3,900 um^2 at 2 fF/um^2)
    area_100ua_mm2_2ff = (770.0e-12 / 2.0e-3) * 1e6  # 0.385 mm^2 at 2 fF/um^2
    area_100ua_mm2_exact = (c_undiv_100ua / c_cox) * 1e6  # 0.3865 mm^2 at 1.99e-3 F/m^2

    _assert_close(q_10na, 50.0e-15, 1e-18, "DR-0002 s3 Q_top(10 nA)")
    _assert_close(q_1ua, 5.0e-12, 1e-15, "DR-0002 s3 Q_top(1 uA)")
    _assert_close(q_100ua, 500.0e-12, 1e-15, "DR-0002 s3 Q_top(100 uA)")
    _assert_close(c_undiv_10na * 1e15, 76.923, 0.01, "DR-0002 s3 C(10 nA)")
    _assert_close(c_undiv_1ua * 1e12, 7.6923, 0.001, "DR-0002 s3 C(1 uA)")
    _assert_close(c_undiv_100ua * 1e12, 769.23, 0.05, "DR-0002 s3 C(100 uA)")
    _assert_close(area_10na_um2, 38.65, 0.1, "DR-0002 s3 area(10 nA)")
    _assert_close(area_1ua_um2, 3865.5, 1.0, "DR-0002 s3 area(1 uA)")
    _assert_close(area_100ua_mm2_2ff, 0.385, 1e-6, "DR-0002 s3 undivided 100 uA area")
    _assert_close(area_100ua_mm2_exact, 0.3865, 1e-3, "DR-0002 s3 exact c_cox 100 uA area")

    # DR-0002 s4 chosen direct-integrator setting: R1 = 0.77 pF @ 2 MHz, R2 = 7.7 pF @ 20 MHz
    c_r1 = 0.77e-12
    c_r2 = 7.7e-12
    c_total_r1_r2 = c_r1 + c_r2  # 8.47 pF (~8.5 pF)
    area_r1_r2_mm2 = (c_total_r1_r2 / c_cox) * 1e6  # 0.004256 mm^2 -> 0.0043 mm^2
    _assert_close(area_r1_r2_mm2, 0.004256, 5e-5, "DR-0003 s6 R1+R2 capacitor area")

    # DR-0002 s3 Pelgrom mismatch check for DRAFT R3 100:1 current divider
    a_vt_mv_um = 7.208  # back-extracted pair Pelgrom coeff (gf180-sar-adc@c7f03db)
    ss_27c_mv_dec = 84.3  # committed nfet_03v3 subthreshold swing at 27 C
    n_ut_27c = (ss_27c_mv_dec * 1e-3) / math.log(10.0)  # 36.61 mV

    sigma_400_mv = a_vt_mv_um / math.sqrt(400.0)  # 0.3604 mV
    err_si_400 = 2.0 * (sigma_400_mv * 1e-3) / 0.30  # 0.24 % (1sigma at Vov = 0.3 V)
    err_wi_400 = math.exp((sigma_400_mv * 1e-3) / n_ut_27c) - 1.0  # 0.99 % (1sigma)
    change_3s_400 = 3.0 * abs(err_wi_400 - err_si_400)  # 2.25 % (~2.2 %)

    sigma_4000_mv = a_vt_mv_um / math.sqrt(4000.0)  # 0.1140 mV
    err_si_4000 = 2.0 * (sigma_4000_mv * 1e-3) / 0.30  # 0.076 %
    err_wi_4000 = math.exp((sigma_4000_mv * 1e-3) / n_ut_27c) - 1.0  # 0.312 %
    change_3s_4000 = 3.0 * abs(err_wi_4000 - err_si_4000)  # 0.71 % (~0.7 %)

    # 100:1 unequal pair: holding 1x device at 4,000 um^2 -> 100x device = 400,000 um^2 = 0.4 mm^2;
    # holding 100x device at 4,000 um^2 -> 1x device = 40 um^2 -> sigma ~ 0.81 mV (0.80 mV at 7.15 card)
    area_r3_100x_mm2 = (100.0 * 4000.0) * 1e-6  # 0.400 mm^2 (8x Row 13's 0.05 mm^2)
    sigma_unequal_small_mv = (a_vt_mv_um / math.sqrt(2.0)) * math.sqrt(
        1.0 / 4000.0 + 1.0 / 40.0
    )

    _assert_close(sigma_400_mv, 0.3604, 1e-3, "DR-0002 s3 sigma(400 um^2)")
    _assert_close(err_si_400 * 100.0, 0.24, 0.01, "DR-0002 s3 SI mismatch 400 um^2")
    _assert_close(err_wi_400 * 100.0, 0.99, 0.02, "DR-0002 s3 WI mismatch 400 um^2")
    _assert_close(change_3s_400 * 100.0, 2.25, 0.06, "DR-0002 s3 3sigma change 400 um^2")
    _assert_close(change_3s_4000 * 100.0, 0.71, 0.03, "DR-0002 s3 3sigma change 4000 um^2")
    _assert_close(area_r3_100x_mm2, 0.40, 1e-9, "DR-0002 s3 100:1 divider effective area")
    _assert_close(sigma_unequal_small_mv, 0.81, 0.02, "DR-0002 s3 4000/40 um^2 pair sigma")

    print()
    print("=== 2. Capacitors and R3 Divider Mismatch (Rows 1, 2, 13; DR-0002 s3, s4) ===")
    print(
        f"R1 = {c_r1 * 1e12:.2f} pF @ 2 MHz (100 pA..10 nA), "
        f"R2 = {c_r2 * 1e12:.1f} pF @ 20 MHz (10 nA..1 uA), "
        f"cap area = {area_r1_r2_mm2:.4f} mm^2"
    )
    print(
        f"Undivided 100 uA cap = {c_undiv_100ua * 1e12:.1f} pF "
        f"({area_100ua_mm2_2ff:.3f} mm^2 at 2 fF/um^2, {area_100ua_mm2_exact:.4f} mm^2 at c_cox); "
        f"100:1 Pelgrom pair = {area_r3_100x_mm2:.2f} mm^2"
    )

    # -----------------------------------------------------------------------
    # 3. Timing, conversion time, and counter headroom (Rows 8, 9, 10; DR-0002 s4)
    # -----------------------------------------------------------------------
    r1_divider = 10
    f_r1_nom = f_clk_nom / r1_divider  # 2.0 MHz
    f_r1_min = f_clk_min / r1_divider  # 1.98 MHz
    f_r2_nom = f_clk_nom  # 20.0 MHz
    f_r2_min = f_clk_min  # 19.8 MHz

    t_r1_top_nom = n_top_nom / f_r1_nom  # 50 us
    t_r1_bot_nom = n_bot_nom / f_r1_nom  # 5 ms
    t_r2_top_nom = n_top_nom / f_r2_nom  # 5 us
    t_r2_bot_nom = n_bot_nom / f_r2_nom  # 0.5 ms

    t_r1_ovf_nom = ovf_clocks / f_r1_nom  # 16.384 ms
    t_r1_ovf_slow = ovf_clocks / f_r1_min  # 16.5495 ms -> 16.55 ms
    t_r2_ovf_nom = ovf_clocks / f_r2_nom  # 1.6384 ms
    t_r2_ovf_slow = ovf_clocks / f_r2_min  # 1.65495 ms -> 1.65 ms
    # Worst-case Row 8 interval, from the accepted start to done on R1.
    reset_cycles = 16  # current_adc_ctrl.sv default RESET_CYCLES
    r1_count_cycles = ovf_clocks * r1_divider
    r1_total_cycles = reset_cycles + r1_count_cycles
    t_r1_start_done_slow = r1_total_cycles / f_clk_min
    row8_margin = t_conv_max_s / t_r1_start_done_slow
    t_24bit_ovf_s = (1 << 24) / f_clk_nom  # 0.83886 s -> 0.84 s (41.9x Row 8)

    _assert_close(t_r1_top_nom * 1e6, 50.0, 1e-6, "DR-0002 s4 R1 top time")
    _assert_close(t_r1_bot_nom * 1e3, 5.0, 1e-6, "DR-0002 s4 R1 bottom time")
    _assert_close(t_r2_top_nom * 1e6, 5.0, 1e-6, "DR-0002 s4 R2 top time")
    _assert_close(t_r2_bot_nom * 1e3, 0.5, 1e-6, "DR-0002 s4 R2 bottom time")
    _assert_close(t_r1_ovf_nom * 1e3, 16.384, 1e-6, "Row 8 R1 nominal overflow time")
    _assert_close(t_r1_ovf_slow * 1e3, 16.5495, 1e-3, "Row 8 R1 19.8 MHz overflow time")
    _assert_close(t_r2_ovf_nom * 1e3, 1.6384, 1e-6, "Row 8 R2 nominal overflow time")
    _assert_close(t_r2_ovf_slow * 1e3, 1.65495, 1e-3, "Row 8 R2 19.8 MHz overflow time")
    _assert_close(row8_margin, 1.21, 0.005, "Row 8 1.21x margin at 19.8 MHz")
    _assert_close(r1_count_cycles / t_conv_max_s, 16.384e6, 1.0, "R1 clock for 20 ms counting")
    _assert_close(r1_total_cycles / t_conv_max_s, 16.3848e6, 1.0, "R1 clock for 20 ms start to done")
    _assert_close(t_24bit_ovf_s, 0.83886, 1e-4, "Row 10 draft 24-bit overflow time")
    assert t_r1_start_done_slow <= t_conv_max_s
    # DR-0004 s2.2 f_out: the pin carries the count clock, 32,768 pulses on overflow
    _assert_close(f_r1_nom, 2.0e6, 1.0, "DR-0004 s2.2 R1 pin rate (Row 9 / 10)")
    _assert_close(f_r1_nom * (1.0 - clk_tol), 1.98e6, 1.0, "DR-0004 s2.2 R1 pin rate, -1 %")
    _assert_close(f_r1_nom * (1.0 + clk_tol), 2.02e6, 1.0, "DR-0004 s2.2 R1 pin rate, +1 %")
    _assert_close(f_r2_nom, 20.0e6, 1.0, "DR-0004 s2.2 R2 pin rate (Row 9)")
    assert ovf_clocks > count_sat  # 32,768 pulses do not fit count[14:0]
    assert ovf_clocks.bit_length() == counter_bits + 1  # a reader needs 16 bits

    # Corner K_actual / K_nom factors (DR-0002 s2.6, s4, s6.3)
    trip_div_tol = 0.01  # DR-0003 s4: +/-1 % trip-voltage divider ratio requirement
    v_os_amp = 15.0e-3  # DR-0003 s4: 15 mV amplifier input offset allowance
    v_os_comp_3s = 3.8e-3  # DR-0003 s3: 3.795 mV (3sigma) whole-comparator offset @ 1.65 V
    v_os_comp_target = 15.0e-3  # gf180-comparator target spec (3sigma)
    v_os_sum_3s = v_os_amp + v_os_comp_3s  # 18.8 mV
    v_os_sum_target = v_os_amp + v_os_comp_target  # 30.0 mV

    # Low-K swings (vdd = 2.97 V, -1 % trip divider, offsets reducing swing)
    vtrip_low = vtrip_min * (1.0 - trip_div_tol)  # 1.47015 V
    vsw_low_1v0 = vtrip_low - vbias_nom - v_os_sum_3s  # 0.45135 V
    vsw_low_1v1 = vtrip_low - vbias_max - v_os_sum_3s  # 0.35135 V
    vsw_low_1v1_15mv = vtrip_low - vbias_max - v_os_sum_target  # 0.34015 V

    # High-K swings (vdd = 3.63 V, +1 % trip divider, offsets increasing swing)
    vtrip_high = vtrip_max * (1.0 + trip_div_tol)  # 1.83315 V
    vsw_high_1v0 = vtrip_high - vbias_nom + v_os_sum_3s  # 0.85195 V
    vsw_high_0v9 = vtrip_high - vbias_min + v_os_sum_3s  # 0.95195 V
    vsw_high_0v9_15mv = vtrip_high - vbias_min + v_os_sum_target  # 0.96315 V

    # Fixed 3.3 V swings (Row 4b nominal-supply column)
    vsw_3v3_low = vtrip_nom * (1.0 - trip_div_tol) - vbias_nom - v_os_sum_3s  # 0.6147 V
    vsw_3v3_high = vtrip_nom * (1.0 + trip_div_tol) - vbias_nom + v_os_sum_3s  # 0.6853 V

    k_ratio_low_1v0 = mim_ff * (vsw_low_1v0 / vsw_nom)  # 0.624946
    k_ratio_low_1v1 = mim_ff * (vsw_low_1v1 / vsw_nom)  # 0.486485
    k_ratio_low_1v1_15mv = mim_ff * (vsw_low_1v1_15mv / vsw_nom)  # 0.470977
    k_ratio_high_1v0 = mim_ss * (vsw_high_1v0 / vsw_nom)  # 1.441762
    k_ratio_high_0v9 = mim_ss * (vsw_high_0v9 / vsw_nom)  # 1.610992
    k_ratio_high_0v9_15mv = mim_ss * (vsw_high_0v9_15mv / vsw_nom)  # 1.629946
    k_ratio_3v3_high = mim_ss * (vsw_3v3_high / vsw_nom)  # 1.159738

    _assert_close(vsw_low_1v0, 0.45135, 1e-5, "DR-0002 s6.3 low-K swing @ 1.0 V")
    _assert_close(vsw_low_1v1, 0.35135, 1e-5, "DR-0002 s6.1 low-K swing @ 1.1 V")
    _assert_close(vsw_high_1v0, 0.85195, 1e-5, "DR-0002 s6.3 high-K swing @ 1.0 V")
    _assert_close(vsw_3v3_low, 0.6147, 1e-5, "DR-0002 s6.3 3.3 V low swing")
    _assert_close(vsw_3v3_high, 0.6853, 1e-5, "DR-0002 s6.3 3.3 V high swing")
    _assert_close(k_ratio_low_1v0, 0.6249, 1e-4, "DR-0002 s2.6 K_low/K_nom @ 1.0 V")
    _assert_close(k_ratio_low_1v1, 0.4865, 1e-4, "DR-0002 s2.6 K_low/K_nom @ 1.1 V")
    _assert_close(k_ratio_high_1v0, 1.442, 5e-4, "DR-0002 s2.6 K_high/K_nom @ 1.0 V")
    _assert_close(k_ratio_high_0v9, 1.611, 5e-4, "DR-0002 s2.6 K_high/K_nom @ 0.9 V")

    # High-K maximum in-range counts at 100 pA bottom (Row 10; DR-0002 s4)
    n_bot_high_1v0_20m = n_bot_nom * round(k_ratio_high_1v0, 3)  # 14,420 (14,418 exact)
    n_bot_high_0v9_20m = n_bot_nom * k_ratio_high_0v9  # 16,109.9 -> 16,110
    n_bot_high_0v9_20m2 = n_bot_high_0v9_20m * (1.0 + clk_tol)  # 16,271.0
    n_bot_high_0v9_20m2_15mv = (
        n_bot_nom * k_ratio_high_0v9_15mv * (1.0 + clk_tol)
    )  # 16,462..16,481 (with 0.77 pF)
    n_bot_high_0v9_20m2_15mv_0p77 = (
        (f_r1_nom * (1.0 + clk_tol)) * (c_r1 * mim_ss) * vsw_high_0v9_15mv / 100.0e-12
    )  # 16,479
    headroom_row10 = count_sat / n_bot_high_0v9_20m2  # 2.0138x -> 2.01x

    _assert_close(n_bot_high_1v0_20m, 14_420.0, 1.0, "Row 10 high-K count @ 1.0 V, 20 MHz")
    _assert_close(n_bot_high_0v9_20m, 16_110.0, 1.0, "Row 10 high-K count @ 0.9 V, 20 MHz")
    _assert_close(n_bot_high_0v9_20m2, 16_271.0, 1.0, "Row 10 high-K count @ 0.9 V, 20.2 MHz")
    _assert_close(headroom_row10, 2.014, 0.01, "Row 10 2.01x counter headroom")
    assert n_bot_high_0v9_20m2_15mv < count_sat / 1.98
    assert n_bot_high_0v9_20m2_15mv_0p77 < count_sat / 1.98

    print()
    print("=== 3. Timing and Counter Headroom (Rows 8, 9, 10; DR-0002 s4) ===")
    print(
        f"R1 in-range counting time = {t_r1_top_nom * 1e6:.0f} us .. {t_r1_bot_nom * 1e3:.1f} ms; "
        f"overflow = {t_r1_ovf_nom * 1e3:.2f} ms (20 MHz), "
        f"{t_r1_ovf_slow * 1e3:.2f} ms (19.8 MHz). "
        f"At 19.8 MHz start to done = {t_r1_start_done_slow * 1e3:.4f} ms "
        f"({row8_margin:.2f}x inside 20 ms)"
    )
    print(
        f"R2 in-range counting time = {t_r2_top_nom * 1e6:.0f} us .. {t_r2_bot_nom * 1e3:.1f} ms; "
        f"overflow = {t_r2_ovf_nom * 1e3:.2f} ms (20 MHz), "
        f"{t_r2_ovf_slow * 1e3:.2f} ms (19.8 MHz)"
    )
    print(
        f"Max in-range count @ 100 pA = {n_bot_high_0v9_20m2:.0f} at 20.2 MHz "
        f"({headroom_row10:.2f}x inside {count_sat}; "
        f"{n_bot_high_0v9_20m2_15mv_0p77:.0f} at 0.77 pF + 15 mV comp offset)"
    )

    # -----------------------------------------------------------------------
    # 4. Overflow current thresholds K_r / 2^15 (Rows 5, 6, 10; DR-0002 s2.6)
    # -----------------------------------------------------------------------
    k1_nom = 10.0e-9 * n_top_nom  # 1.000e-6 A (0.77 pF gives 1.001e-6 A, +0.1 %)
    ovf_r1_nom_pa = (k1_nom / ovf_clocks) * 1e12  # 30.52 pA
    ovf_r2_nom_na = ovf_r1_nom_pa * 100.0 / 1e3  # 3.052 nA
    ovf_r3_nom_na = ovf_r2_nom_na * 100.0  # 305.2 nA
    ovf_r1_low_1v0_pa = ovf_r1_nom_pa * k_ratio_low_1v0  # 19.07 pA -> 19.1 pA
    ovf_r1_low_1v1_pa = ovf_r1_nom_pa * k_ratio_low_1v1  # 14.85 pA -> 14.8 pA
    ovf_r1_mimss_pa = ovf_r1_nom_pa * mim_ss  # 33.57 pA -> 33.6 pA
    ovf_r1_3v3_high_pa = ovf_r1_nom_pa * k_ratio_3v3_high  # 35.39 pA -> 35 pA
    ovf_r1_high_1v0_pa = ovf_r1_nom_pa * k_ratio_high_1v0  # 44.00 pA
    ovf_r1_high_0v9_pa = ovf_r1_nom_pa * k_ratio_high_0v9  # 49.16 pA -> 49 pA

    _assert_close(ovf_r1_nom_pa, 30.52, 0.05, "DR-0002 s2.6 R1 nominal overflow level")
    _assert_close(ovf_r2_nom_na, 3.052, 0.005, "DR-0002 s2.6 R2 nominal overflow level")
    _assert_close(ovf_r3_nom_na, 305.2, 0.5, "DR-0002 s2.6 R3 nominal overflow level")
    _assert_close(ovf_r1_low_1v0_pa, 19.07, 0.05, "DR-0002 s2.6 R1 low-K overflow @ 1.0 V")
    _assert_close(ovf_r1_low_1v1_pa, 14.85, 0.05, "DR-0002 s2.6 R1 low-K overflow @ 1.1 V")
    _assert_close(ovf_r1_mimss_pa, 33.57, 0.05, "DR-0002 s2.6 R1 mimcap_ss overflow")
    _assert_close(ovf_r1_3v3_high_pa, 35.39, 0.5, "DR-0002 s2.6 R1 3.3 V high-K overflow")
    _assert_close(ovf_r1_high_1v0_pa, 44.00, 0.1, "DR-0002 s2.6 R1 high-K overflow @ 1.0 V")
    _assert_close(ovf_r1_high_0v9_pa, 49.16, 0.2, "DR-0002 s2.6 R1 high-K overflow @ 0.9 V")
    assert ovf_r1_low_1v1_pa > 10.0  # 1.48x > Row 5's 10 pA 27 C floor candidate

    print()
    print("=== 4. Overflow Current Levels K_r / 2^15 (DR-0002 s2.6) ===")
    print(
        f"R1 overflow: {ovf_r1_nom_pa:.1f} pA nominal; "
        f"low-K {ovf_r1_low_1v0_pa:.1f} pA (1.0 V) / {ovf_r1_low_1v1_pa:.1f} pA (1.1 V); "
        f"high-K {ovf_r1_mimss_pa:.1f} pA (mim_ss) .. "
        f"{ovf_r1_high_1v0_pa:.1f} pA (1.0 V) / {ovf_r1_high_0v9_pa:.1f} pA (0.9 V)"
    )

    # -----------------------------------------------------------------------
    # 5. Low-K quantization and C-upsizing coupling (DRAFT Row 3; DR-0002 s4)
    # -----------------------------------------------------------------------
    n_top_low_1v0_19m8 = n_top_nom * k_ratio_low_1v0 * (1.0 - clk_tol)  # 61.87 -> floor 61
    n_top_low_1v1_19m8 = n_top_nom * k_ratio_low_1v1 * (1.0 - clk_tol)  # 48.16 -> floor 48
    n_top_low_1v1_19m8_15mv = (
        n_top_nom * k_ratio_low_1v1_15mv * (1.0 - clk_tol)
    )  # 46.63 -> floor 46

    q_low_1v0_pct = 100.0 / math.floor(n_top_low_1v0_19m8)  # 1/61 = 1.639 % -> 1.64 %
    q_low_1v1_pct = 100.0 / math.floor(n_top_low_1v1_19m8)  # 1/48 = 2.083 % -> 2.08 %
    q_low_1v1_15mv_pct = 100.0 / math.floor(n_top_low_1v1_19m8_15mv)  # 1/46 = 2.174 % -> 2.17 %

    # Comparator offset that pushes floor(N_top) below 46 (breaking <= 2.2 %, since 1/45 = 2.222 %):
    # N_top < 46 requires V_sw < (46 / (100 * 0.90 * 0.99)) * 0.65 = 0.33558 V -> comp_os > 19.57 mV
    # (or > 23 mV at nominal 20 MHz where N_top < 46 requires V_sw < 0.33222 V -> comp_os > 22.93 mV).
    vsw_for_46_at_19m8 = (46.0 / (n_top_nom * mim_ff * (1.0 - clk_tol))) * vsw_nom
    vsw_for_46_at_20m = (46.0 / (n_top_nom * mim_ff)) * vsw_nom
    margin_swing_19m8_mv = (vsw_low_1v1 - vsw_for_46_at_19m8) * 1e3  # 15.77 mV above 3.8 mV -> 19.6 mV
    comp_os_break_20m_mv = (vtrip_low - vbias_max - v_os_amp - vsw_for_46_at_20m) * 1e3  # 22.9 mV

    # Coupling check: upsizing C by 1 / k_ratio_low_1v1 (2.0556x) to keep 100 counts at vbias=1.1 V low-K
    c_upsize_factor = 1.0 / k_ratio_low_1v1  # 2.0556x -> 2.06x
    n_bot_if_upsized = n_bot_nom * (k_ratio_high_0v9 / k_ratio_low_1v1)  # 33,115 > 32,767

    _assert_close(n_top_low_1v0_19m8, 61.87, 0.05, "Row 3 N_top low-K @ 1.0 V, 19.8 MHz")
    _assert_close(n_top_low_1v1_19m8, 48.16, 0.05, "Row 3 N_top low-K @ 1.1 V, 19.8 MHz")
    _assert_close(n_top_low_1v1_19m8_15mv, 46.63, 0.05, "Row 3 N_top low-K @ 15 mV comp")
    _assert_close(q_low_1v0_pct, 1.639, 0.01, "Row 3 quantization @ 1.0 V")
    _assert_close(q_low_1v1_pct, 2.083, 0.01, "Row 3 quantization @ 1.1 V")
    _assert_close(q_low_1v1_15mv_pct, 2.174, 0.01, "Row 3 quantization @ 1.1 V, 15 mV comp")
    _assert_close(comp_os_break_20m_mv, 22.93, 0.2, "Row 3 ~23 mV comp offset sensitivity")
    _assert_close(c_upsize_factor, 2.056, 0.01, "Row 3 2.06x C upsize factor")
    _assert_close(n_bot_if_upsized, 33_115.0, 1.0, "Row 3 upsized N_bot = 33,115 > 32,767")
    assert q_low_1v1_15mv_pct <= 2.2
    assert n_bot_if_upsized > count_sat
    assert margin_swing_19m8_mv > 0.0

    print()
    print("=== 5. Quantization and Coupling (DRAFT Row 3; DR-0002 s4) ===")
    print(
        f"Low-K @ 19.8 MHz: N_top = {n_top_low_1v0_19m8:.1f} ({q_low_1v0_pct:.2f} %) @ 1.0 V, "
        f"{n_top_low_1v1_19m8:.1f} ({q_low_1v1_pct:.2f} %) @ 1.1 V, "
        f"{n_top_low_1v1_19m8_15mv:.1f} ({q_low_1v1_15mv_pct:.2f} %) @ 15 mV comp offset"
    )
    print(
        f"Upsizing C by {c_upsize_factor:.2f}x gives N_bot = {n_bot_if_upsized:.0f} > {count_sat} "
        "(overflows ratified Row 10)"
    )

    # -----------------------------------------------------------------------
    # 6. Floor, kickback, and input-node voltage (DRAFT Rows 5, 6, 7; DR-0002 s2, s5)
    # -----------------------------------------------------------------------
    # 27 C floor sub-budget (DR-0002 s2.4)
    leak_27c_switches_pa = 0.040  # 4 x 10 fA zero-area upper bound (<1 fA with junction areas)
    leak_27c_cap_pa = 0.005  # 5 fA MIM r_leak
    junc_27c_1us_pa = 0.0006
    junc_27c_10ns_pa = 0.06
    leak_27c_model_1us_pa = round(
        leak_27c_switches_pa + leak_27c_cap_pa + junc_27c_1us_pa, 2
    )  # 0.0456 pA -> 0.05 pA
    amp_ib_allow_pa = 1.0  # DR-0003 s4: <= 1 pA at 27 C and 125 C
    tot_27c_1us_pa = leak_27c_model_1us_pa + amp_ib_allow_pa  # 1.05 pA
    tot_27c_10ns_pa = leak_27c_model_1us_pa + amp_ib_allow_pa + junc_27c_10ns_pa  # 1.11 pA

    # Kickback unit conversion (DR-0002 s2.4.1)
    q_max_residual_r1_ac = (10.0e-12 / f_r1_nom) * 1e18  # 5.0 aC/decision
    q_comp_unatten_fc = (10.0e-3 * c_r1) * 1e15  # 7.7 fC (~8 fC/decision)
    i_comp_unatten_r1_na = (10.0e-3 * c_r1 * f_r1_nom) * 1e9  # 15.4 nA (~16 nA)
    atten_needed_pct = (5.0e-18 / 7.7e-15) * 100.0  # 0.065 % (< 0.07 %)

    # 125 C floor sub-budget (DR-0002 s2.5)
    leak_125c_nmos_small_pa = 3.0 * 0.190  # 0.57 pA
    leak_125c_nmos_large_pa = 3.0 * 0.531  # 1.593 pA
    leak_125c_pmos_r3_pa = 0.62
    leak_125c_cap_pa = 0.005
    model_125c_small_pa = leak_125c_nmos_small_pa + leak_125c_pmos_r3_pa + leak_125c_cap_pa  # 1.195 pA
    model_125c_large_pa = leak_125c_nmos_large_pa + leak_125c_pmos_r3_pa + leak_125c_cap_pa  # 2.218 pA
    junc_125c_1us_pa = 0.3
    junc_125c_10ns_pa = 30.0
    pred_125c_min_pa = round(model_125c_small_pa, 1) + junc_125c_1us_pa + amp_ib_allow_pa  # 2.5 pA
    pred_125c_max_pa = round(model_125c_small_pa, 1) + junc_125c_10ns_pa + amp_ib_allow_pa  # 32.2 pA

    _assert_close(tot_27c_1us_pa, 1.05, 0.01, "DR-0002 s2.4 27 C leakage + amp (1 us)")
    _assert_close(tot_27c_10ns_pa, 1.11, 0.01, "DR-0002 s2.4 27 C leakage + amp (10 ns)")
    _assert_close(q_max_residual_r1_ac, 5.0, 1e-6, "DR-0002 s2.4.1 5 aC/decision bound")
    _assert_close(q_comp_unatten_fc, 7.7, 0.1, "DR-0002 s2.4.1 ~8 fC unattenuated kickback")
    _assert_close(i_comp_unatten_r1_na, 15.4, 0.2, "DR-0002 s2.4.1 ~16 nA unattenuated kickback")
    assert atten_needed_pct < 0.07
    _assert_close(model_125c_small_pa, 1.20, 0.02, "DR-0002 s2.5 125 C model diffusion (small)")
    _assert_close(model_125c_large_pa, 2.22, 0.03, "DR-0002 s2.5 125 C model diffusion (large)")
    _assert_close(pred_125c_min_pa, 2.5, 0.05, "DR-0002 s2.5 125 C predicted floor min")
    _assert_close(pred_125c_max_pa, 32.2, 0.3, "DR-0002 s2.5 125 C predicted floor max")

    # Input-node steady-state error (DRAFT Row 7; DR-0001 s2, DR-0002 s5)
    gbw_hz = 10.0e6  # DR-0003 s4: >= 10 MHz
    a0_linear = 1000.0  # DR-0003 s4: >= 60 dB
    dc_loop_err_mv = (vsw_nom / a0_linear) * 1e3  # 0.65 mV
    slew_r1_v_us = (10.0e-9 / c_r1) / 1e6  # 0.01299 V/us (13 mV/us)
    slew_r2_v_us = (1.0e-6 / c_r2) / 1e6  # 0.1299 V/us (0.13 V/us)
    vel_err_r1_mv = ((10.0e-9 / c_r1) / (2.0 * math.pi * gbw_hz)) * 1e3  # 0.207 mV
    vel_err_r2_mv = ((1.0e-6 / c_r2) / (2.0 * math.pi * gbw_hz)) * 1e3  # 2.067 mV
    loop_sum_r1_mv = vel_err_r1_mv + dc_loop_err_mv  # 0.857 mV (~0.9 mV)
    loop_sum_r2_mv = vel_err_r2_mv + dc_loop_err_mv  # 2.717 mV (~2.7 mV)
    row7_steady_r2_mv = round(loop_sum_r2_mv, 1) + v_os_amp * 1e3  # 17.7 mV

    _assert_close(slew_r1_v_us * 1e3, 12.99, 0.05, "DR-0002 s5 R1 ramp rate")
    _assert_close(slew_r2_v_us, 0.1299, 0.001, "DR-0002 s5 R2 ramp rate")
    _assert_close(vel_err_r1_mv, 0.207, 0.005, "DR-0002 s5 R1 velocity error")
    _assert_close(vel_err_r2_mv, 2.067, 0.005, "DR-0002 s5 R2 velocity error")
    _assert_close(dc_loop_err_mv, 0.65, 1e-6, "DR-0002 s5 DC loop error")
    _assert_close(row7_steady_r2_mv, 17.7, 0.05, "Row 7 steady-state R2 total (17.7 mV)")

    print()
    print("=== 6. Floor Sub-Budgets and Input-Node Voltage (DRAFT Rows 5, 6, 7) ===")
    print(
        f"27 C leakage+amp = {tot_27c_1us_pa:.2f}..{tot_27c_10ns_pa:.2f} pA; "
        f"125 C predicted = {pred_125c_min_pa:.1f}..{pred_125c_max_pa:.1f} pA (kickback uncomputed)"
    )
    print(
        f"Steady-state virtual-ground error: R1 = {loop_sum_r1_mv:.2f} mV, "
        f"R2 = {loop_sum_r2_mv:.2f} mV (+ 15 mV amp offset = {row7_steady_r2_mv:.1f} mV)"
    )

    # -----------------------------------------------------------------------
    # 7. Accuracy after and before calibration (DRAFT Rows 4, 4a, 4b; DR-0002 s6)
    # -----------------------------------------------------------------------
    err_floor_pct = 1.0  # I_u, I_ref >= 100x floor
    err_quant_nom_pct = 1.0 + 0.5  # 1 LSB @ 100 counts + 1 LSB @ 200 counts
    err_drift_sup_pct = (0.001 * vtrip_nom / vsw_nom) * 100.0  # 0.254 % (0.1 % supply drift)
    err_drift_comp_pct = (v_os_comp_3s / vsw_nom) * 100.0  # 0.585 %
    err_drift_amp_pct = (3.0e-3 / vsw_nom) * 100.0  # 0.462 %
    err_drift_tot_pct = err_drift_sup_pct + err_drift_comp_pct + err_drift_amp_pct  # 1.300 %
    err_reset_inj_pct = 0.5
    err_vel_r1_pct = (vel_err_r1_mv * 1e-3 / vsw_nom) * 100.0  # 0.032 % -> 0.03 %
    err_vel_r2_pct = (vel_err_r2_mv * 1e-3 / vsw_nom) * 100.0  # 0.318 % -> 0.32 %
    err_div_r3_pct = 0.7

    noise_amp_rms_pct = (200.0e-6 * 3.0 / vsw_nom) * 100.0  # 0.092 % -> 0.09 %
    noise_comp_rms_pct = 0.02  # 2 counts / 10,000
    err_noise_quad_pct = 3.0 * math.sqrt(2.0) * math.sqrt(0.09**2 + noise_comp_rms_pct**2)  # 0.391 %
    err_noise_lin_pct = 3.0 * math.sqrt(2.0) * (0.09 + noise_comp_rms_pct)  # 0.467 %

    # Table totals in DR-0002 s6.1 (summing the rounded column entries: 1.0 + 1.5 + 1.3 + 0.5 + vel + 0.4)
    tot_cal_r1_pct = (
        err_floor_pct + err_quant_nom_pct + 1.3 + err_reset_inj_pct + 0.03 + 0.4
    )  # 4.73 % -> 4.7 %
    tot_cal_r2_pct = (
        err_floor_pct + err_quant_nom_pct + 1.3 + err_reset_inj_pct + 0.32 + 0.4
    )  # 5.02 % -> 5.0 %
    tot_cal_r2_lin_pct = (
        err_floor_pct + err_quant_nom_pct + 1.3 + err_reset_inj_pct + 0.32 + 0.47
    )  # 5.09 % -> 5.1 %
    tot_cal_r3_pct = tot_cal_r2_pct + err_div_r3_pct  # 5.72 % -> 5.7 %

    # Low-K calibrated totals (DR-0002 s6.1 note)
    div_r3_tol = 0.03
    k_low_r3_1v0 = k_ratio_low_1v0 * (1.0 - div_r3_tol)  # 0.6062
    k_low_r3_1v1 = k_ratio_low_1v1 * (1.0 - div_r3_tol)  # 0.4719
    q_cal_r12_1v0 = 1.5 / k_ratio_low_1v0  # 2.40 %
    q_cal_r3_1v0 = 1.5 / k_low_r3_1v0  # 2.47 %
    q_cal_r12_1v1 = 1.5 / k_ratio_low_1v1  # 3.08 %
    q_cal_r3_1v1 = 1.5 / k_low_r3_1v1  # 3.18 %

    _assert_close(noise_amp_rms_pct, 0.092, 0.005, "DR-0003 s4 0.09 % amp noise")
    _assert_close(err_drift_tot_pct, 1.30, 0.01, "DR-0002 s6.1 1.3 % drift sum")
    _assert_close(err_vel_r1_pct, 0.032, 0.005, "DR-0002 s6.1 R1 0.03 % velocity error")
    _assert_close(err_vel_r2_pct, 0.318, 0.005, "DR-0002 s6.1 R2 0.32 % velocity error")
    _assert_close(err_noise_quad_pct, 0.391, 0.01, "DR-0002 s6.1 0.4 % quadrature noise")
    _assert_close(err_noise_lin_pct, 0.467, 0.01, "DR-0002 s6.1 0.47 % linear noise")
    _assert_close(tot_cal_r1_pct, 4.73, 0.05, "DR-0002 s6.1 R1 calibrated hand total")
    _assert_close(tot_cal_r2_pct, 5.02, 0.05, "DR-0002 s6.1 R2 calibrated hand total")
    _assert_close(tot_cal_r2_lin_pct, 5.09, 0.05, "DR-0002 s6.1 R2 linear-noise total")
    _assert_close(tot_cal_r3_pct, 5.72, 0.05, "DR-0002 s6.1 R3 calibrated hand total")
    _assert_close(q_cal_r12_1v0, 2.40, 0.05, "DR-0002 s6.1 low-K quantization R1/R2 @ 1.0 V")
    _assert_close(q_cal_r3_1v0, 2.47, 0.05, "DR-0002 s6.1 low-K quantization R3 @ 1.0 V")
    _assert_close(q_cal_r12_1v1, 3.08, 0.05, "DR-0002 s6.1 low-K quantization R1/R2 @ 1.1 V")
    _assert_close(q_cal_r3_1v1, 3.18, 0.05, "DR-0002 s6.1 low-K quantization R3 @ 1.1 V")

    # Before calibration (DRAFT Row 4b; DR-0002 s6.3): exact K_nom / K_actual - 1
    q_low_fac = 0.99
    q_high_fac = 1.01
    uncal_full_high_r12 = 1.0 / (mim_ff * (vsw_low_1v0 / vsw_nom) * q_low_fac) - 1.0  # +61.63 %
    uncal_full_high_r3 = (
        1.0 / (mim_ff * (vsw_low_1v0 / vsw_nom) * q_low_fac * (1.0 - div_r3_tol)) - 1.0
    )  # +66.63 %
    uncal_full_low_r12 = 1.0 / (mim_ss * (vsw_high_1v0 / vsw_nom) * q_high_fac) - 1.0  # -31.33 %
    uncal_full_low_r3 = (
        1.0 / (mim_ss * (vsw_high_1v0 / vsw_nom) * q_high_fac * (1.0 + div_r3_tol)) - 1.0
    )  # -33.33 %

    uncal_3v3_high_r12 = 1.0 / (mim_ff * (vsw_3v3_low / vsw_nom) * q_low_fac) - 1.0  # +18.68 %
    uncal_3v3_high_r3 = (
        1.0 / (mim_ff * (vsw_3v3_low / vsw_nom) * q_low_fac * (1.0 - div_r3_tol)) - 1.0
    )  # +22.35 %
    uncal_3v3_low_r12 = 1.0 / (mim_ss * (vsw_3v3_high / vsw_nom) * q_high_fac) - 1.0  # -14.63 %
    uncal_3v3_low_r3 = (
        1.0 / (mim_ss * (vsw_3v3_high / vsw_nom) * q_high_fac * (1.0 + div_r3_tol)) - 1.0
    )  # -17.11 %

    vbias_1v1_shift_pct = (vsw_nom / vsw_vbias_min - 1.0) * 100.0  # +18.18 % -> +18.2 %
    zero_offset_2v97_pct = (1.0 / (mim_ff * ((vtrip_min - vbias_nom) / vsw_nom)) - 1.0) * 100.0  # +48.9 %

    _assert_close(uncal_full_high_r12 * 100.0, 61.63, 0.05, "Row 4b full supply high R1/R2")
    _assert_close(uncal_full_high_r3 * 100.0, 66.63, 0.05, "Row 4b full supply high R3")
    _assert_close(uncal_full_low_r12 * 100.0, -31.33, 0.05, "Row 4b full supply low R1/R2")
    _assert_close(uncal_full_low_r3 * 100.0, -33.33, 0.05, "Row 4b full supply low R3")
    _assert_close(uncal_3v3_high_r12 * 100.0, 18.68, 0.05, "Row 4b 3.3 V high R1/R2")
    _assert_close(uncal_3v3_high_r3 * 100.0, 22.35, 0.05, "Row 4b 3.3 V high R3")
    _assert_close(uncal_3v3_low_r12 * 100.0, -14.63, 0.05, "Row 4b 3.3 V low R1/R2")
    _assert_close(uncal_3v3_low_r3 * 100.0, -17.11, 0.05, "Row 4b 3.3 V low R3")
    _assert_close(vbias_1v1_shift_pct, 18.18, 0.05, "Row 4b vbias=1.1 V +18.2 % reading shift")
    _assert_close(zero_offset_2v97_pct, 48.91, 0.05, "DR-0002 s6.3 +48.9 % zero-offset check")

    print()
    print("=== 7. Error Budgets After and Before Calibration (DRAFT Rows 4, 4a, 4b) ===")
    print(
        f"After calibration (nominal K_r): R1 = {tot_cal_r1_pct:.1f} %, "
        f"R2 = {tot_cal_r2_pct:.1f} % ({tot_cal_r2_lin_pct:.1f} % linear noise), "
        f"R3 = {tot_cal_r3_pct:.1f} %"
    )
    print(
        f"Before calibration (R1/R2): {uncal_full_high_r12 * 100:+.1f} % / "
        f"{uncal_full_low_r12 * 100:+.1f} % over supply; "
        f"{uncal_3v3_high_r12 * 100:+.1f} % / {uncal_3v3_low_r12 * 100:+.1f} % at 3.3 V"
    )
    print(
        f"Before calibration (DRAFT R3): {uncal_full_high_r3 * 100:+.1f} % / "
        f"{uncal_full_low_r3 * 100:+.1f} % over supply; "
        f"{uncal_3v3_high_r3 * 100:+.1f} % / {uncal_3v3_low_r3 * 100:+.1f} % at 3.3 V"
    )

    # -----------------------------------------------------------------------
    # 8. Area budget sums (DRAFT Row 13; DR-0003 s6)
    # -----------------------------------------------------------------------
    area_comp = 0.0206
    area_caps = 0.0043
    area_amp_allow = 0.0077
    area_dig_allow = 0.0090
    area_r1_r2_core = area_comp + area_caps + area_amp_allow + area_dig_allow  # 0.0416 mm^2
    area_uncomp = area_amp_allow + area_dig_allow  # 0.0167 mm^2 (40.1 % of R1/R2 core)
    area_r3_placeholder = 0.0083
    area_3range_total = area_r1_r2_core + area_r3_placeholder  # 0.0499 mm^2

    _assert_close(area_r1_r2_core, 0.0416, 1e-6, "DR-0003 s6 R1/R2 core area")
    _assert_close(area_uncomp, 0.0167, 1e-6, "DR-0003 s6 uncomputed allowance sum")
    _assert_close(area_uncomp / area_r1_r2_core * 100.0, 40.14, 0.2, "DR-0003 s6 40 % uncomputed share")
    _assert_close(area_3range_total, 0.0499, 1e-6, "DR-0003 s6 3-range placeholder total")

    print()
    print("=== 8. Area Budget (DRAFT Row 13; DR-0003 s6) ===")
    print(
        f"R1/R2 core = {area_r1_r2_core:.4f} mm^2 "
        f"({area_uncomp:.4f} mm^2 = {area_uncomp / area_r1_r2_core * 100:.0f} % uncomputed); "
        f"3-range placeholder = {area_3range_total:.4f} mm^2"
    )

    # DR-0004 s3: consumer examples from the pinned records in the coverage table.
    r1_bottom_a = k1_nom / n_bot_nom
    r1_top_a = k1_nom / n_top_nom
    r2_top_a = q_1ua * f_clk_nom / n_top_nom
    antifuse_cold_min_a = 1.2477e-9
    antifuse_typ_27c_a = 4.0601e-7  # 1.0 V
    antifuse_ff_27c_a = 1.2896e-6  # 1.0 V
    assert r1_bottom_a <= antifuse_cold_min_a <= r1_top_a
    assert r1_top_a < antifuse_typ_27c_a <= r2_top_a
    assert antifuse_ff_27c_a > r2_top_a
    antifuse_solver_floor_a = 32 * 1e-12  # 31 off cells and one selected cell
    _assert_close(antifuse_cold_min_a / antifuse_solver_floor_a, 39.0, 0.1,
                  "DR-0004 s3 antifuse model-to-resolution ratio")

    # Extracted rung paths at typical, 27 C, VDD 3.30 V (DR-0004 s3).
    force_voltage_v = 1.0
    for total_ohm, expected_ua, tolerance_ua in (
        (5_363, 186.5, 0.05),
        (11_503, 86.9, 0.05),
        (103_287, 9.68, 0.005),
    ):
        force_current_a = force_voltage_v / total_ohm
        _assert_close(force_current_a * 1e6, expected_ua, tolerance_ua,
                      f"DR-0004 s3 antifuse rung with total resistance {total_ohm} ohm")
        assert force_current_a > r2_top_a

    cryo_effective_pa = 42.28  # hypothetical effective current equal to the switch loading
    assert 10e-15 < r1_bottom_a  # 10 fA reference increment is outside the R1 range
    assert ovf_r1_nom_pa < cryo_effective_pa < ovf_r1_high_0v9_pa
    cryo_high_k_count = ovf_clocks * ovf_r1_high_0v9_pa / cryo_effective_pa
    assert cryo_high_k_count > ovf_clocks
    _assert_close(cryo_high_k_count, 38_000, 200, "DR-0004 s3 cryo-char high-K count")

    cbcm_dut_a = 1.2e-6
    cbcm_ref_a = 1.1e-6
    _assert_close(cbcm_dut_a - cbcm_ref_a, 100e-9, 1e-15, "DR-0004 s3 CBCM difference")
    assert r1_top_a < cbcm_dut_a - cbcm_ref_a < r2_top_a < cbcm_ref_a < cbcm_dut_a

    print()
    print("All spec and DR-0001..DR-0004 numeric assertions passed.")


if __name__ == "__main__":
    main()
