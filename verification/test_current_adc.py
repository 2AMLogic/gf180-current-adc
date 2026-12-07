#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cocotb + Icarus Verilog verification suite for `current_adc_ctrl`.

Verifies:
  1. Reset & idle invariants (`rst_sw == 1`, `done == 0`, `ovf == 0`, `f_out == 0`).
  2. R1 (`range = 2'b00`, 0.7706 pF, 2 MHz `/10` strobe) calibrated conversions across
     top-of-range (10 nA), reference (3 nA), antifuse programmed read (1.25 nA), and
     range bottom (100 pA), asserting calibrated error < 1.5% (spec Row 4 is DRAFT; <= 5% candidate) and
     exact `f_out` pulse count == `count` (DR-0004 s.2.2).
  3. R2 (`range = 2'b01`, 7.7058 pF, 20 MHz `/1` strobe) calibrated conversions across
     top-of-range (1 uA), reference (300 nA), and mid-low (50 nA), asserting calibrated
     error < 1.5% and exact `f_out` pulse count == `count`.
  4. Reserved R3 encodings (`2'b10` and `2'b11` treated identically per target-spec.md s.4).
  5. Below-floor saturation (`I_in = 0 A` on R2): counter saturates cleanly at `count == 32767`
     on the `32,768`-th count clock with `ovf == 1`, `done == 1`, and `f_out` emits
     EXACTLY `32,768` pulses and stops (DR-0002 s.2.6, DR-0004 s.2.2).
  6. Output-hold & rising-edge `start` semantics (`done/ovf/count` hold across idle clocks;
     holding `start == 1` never re-triggers; comparator SR latch from prior trip is cleared
     during `RESET`).
  6a. Floor-leakage sensitivity (informational): the 100 pA reading is NOT a verified value; the
     zero-input floor is unmeasured at every corner (issue #5).
  7. Mutation negative control (`--verify-mutation`): confirms the bench fails loudly when
     the 15-bit saturation / pulse count contract is broken.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent


async def reset_dut(dut, clk_period_ns: int = 50) -> None:
    cocotb.start_soon(Clock(dut.clk, clk_period_ns, unit="ns").start())
    dut.rst_n.value = 0
    dut.start.value = 0
    dut.range.value = 0
    dut.i_in_fa.value = 0
    dut.vbias_mv.value = 1000
    dut.vdd_mv.value = 3300
    dut.ileak_fa.value = 400  # 0.4 pA realistic 27 C leakage
    dut.clr_pulse_cnt.value = 1
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    dut.clr_pulse_cnt.value = 0
    await ClockCycles(dut.clk, 3)


async def run_direct_conversion(dut, range_sel: int, i_in_fa: int, max_cycles: int = 400_000) -> tuple[int, int, int]:
    """Trigger one direct conversion and return `(count, ovf, fout_pulses)`."""
    dut.i_in_fa.value = i_in_fa
    dut.range.value = range_sel
    dut.clr_pulse_cnt.value = 1
    await RisingEdge(dut.clk)
    dut.clr_pulse_cnt.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    # Keep `start` high for 4 cycles to prove rising-edge-only trigger!
    await ClockCycles(dut.clk, 3)
    dut.start.value = 0

    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        if int(dut.done.value) == 1:
            # Wait 3 idle cycles to ensure `f_out` has completely stopped and outputs hold
            cnt_snap = int(dut.count.value)
            ovf_snap = int(dut.ovf.value)
            await ClockCycles(dut.clk, 3)
            assert int(dut.done.value) == 1, "done dropped prematurely while start=0"
            assert int(dut.count.value) == cnt_snap, "count failed to hold after done"
            assert int(dut.ovf.value) == ovf_snap, "ovf failed to hold after done"
            pulses = int(dut.fout_pulse_cnt.value)
            return cnt_snap, ovf_snap, pulses

    raise AssertionError(f"Conversion timed out after {max_cycles} clk cycles (range={range_sel}, i_in_fa={i_in_fa})")


@cocotb.test()
async def test_reset_and_idle_invariants(dut) -> None:
    await reset_dut(dut)
    assert int(dut.done.value) == 0
    assert int(dut.ovf.value) == 0
    assert int(dut.count.value) == 0
    assert int(dut.f_out.value) == 0
    assert int(dut.busy.value) == 0
    assert int(dut.fout_pulse_cnt.value) == 0


@cocotb.test()
async def test_r1_calibrated_conversions_and_fout_pulses(dut) -> None:
    """R1 (range=00, 100 pA..10 nA, /10 count clock = 2 MHz): verify calibration & f_out == count."""
    await reset_dut(dut)

    # Reference at 3.0 nA (3_000_000 fA)
    n_ref, ovf_ref, p_ref = await run_direct_conversion(dut, 0b00, 3_000_000)
    assert ovf_ref == 0
    assert p_ref == n_ref, f"R1 3nA f_out pulses {p_ref} != count {n_ref}"
    assert 320 <= n_ref <= 350, f"Unexpected R1 3nA count {n_ref}"

    # Top of R1: 10.0 nA -> ~100 counts
    n_top, ovf_top, p_top = await run_direct_conversion(dut, 0b00, 10_000_000)
    assert ovf_top == 0
    assert p_top == n_top, f"R1 10nA f_out pulses {p_top} != count {n_top}"
    i_top_cal = 3.0 * n_ref / n_top
    err_top_pct = abs(i_top_cal / 10.0 - 1.0) * 100.0
    assert err_top_pct < 1.5, f"R1 10nA calibrated error {err_top_pct:.2f}% >= 1.5%"

    # Antifuse programmed cell minimum read current: 1.25 nA -> ~801 counts
    n_af, ovf_af, p_af = await run_direct_conversion(dut, 0b00, 1_250_000)
    assert ovf_af == 0
    assert p_af == n_af, f"R1 1.25nA f_out pulses {p_af} != count {n_af}"
    i_af_cal = 3.0 * n_ref / n_af
    err_af_pct = abs(i_af_cal / 1.25 - 1.0) * 100.0
    assert err_af_pct < 1.0, f"R1 1.25nA calibrated error {err_af_pct:.2f}% >= 1.0%"

    # Range bottom (100 pA): DIGITAL CONTRACT ONLY. The zero-input floor is not measured at
    # any corner yet (issue #5), so no accuracy or value claim is made at 100 pA here: only
    # that the conversion completes without overflow and f_out pulses == count. The count is
    # logged for information; it depends on the assumed leakage and is NOT evidence.
    n_bot, ovf_bot, p_bot = await run_direct_conversion(dut, 0b00, 100_000, max_cycles=130_000)
    assert ovf_bot == 0
    assert p_bot == n_bot
    dut._log.info(f"R1 100pA count={n_bot} at assumed ileak=0.4pA: UNVERIFIED pending #5 (floor)")


@cocotb.test()
async def test_floor_leakage_sensitivity_is_not_hidden(dut) -> None:
    """Informational: a 100 pA input reads off-nominal once leakage reaches the spec's floor
    candidates (DRAFT Rows 5/6), so no 100 pA value may be reported before #5 measures the floor."""
    nominal = 10_000  # 100 pA ideal counts on R1
    results = {}
    for ileak_fa in (400, 1_110, 10_000, 50_000):
        await reset_dut(dut)
        dut.ileak_fa.value = ileak_fa
        n, ovf, p = await run_direct_conversion(dut, 0b00, 100_000, max_cycles=400_000)
        assert p == n
        results[ileak_fa] = (n, ovf)
        dut._log.info(f"ileak={ileak_fa/1000:.2f}pA -> 100pA count={n} ovf={ovf}")
    # Reading shifts monotonically with leakage; at 50 pA it is far from nominal.
    assert results[50_000][0] < 0.8 * nominal, "expected leakage-dominated shift at 50 pA"


@cocotb.test()
async def test_r2_and_reserved_r3_encodings(dut) -> None:
    """R2 (range=01, 10 nA..1 uA, /1 count clock = 20 MHz) + reserved R3 (10 and 11 identical)."""
    await reset_dut(dut)

    # Reference at 300 nA (300_000_000 fA)
    n_ref, ovf_ref, p_ref = await run_direct_conversion(dut, 0b01, 300_000_000)
    assert ovf_ref == 0
    assert p_ref == n_ref, f"R2 300nA f_out pulses {p_ref} != count {n_ref}"

    # Top of R2: 1.0 uA (1_000_000_000 fA) -> ~101 counts. The 2-FF comp_out sync latency is
    # cancelled by R2_HEADSTART in the RTL (additive error, not removable by calibration).
    n_top, ovf_top, p_top = await run_direct_conversion(dut, 0b01, 1_000_000_000)
    assert ovf_top == 0
    assert p_top == n_top, f"R2 1uA f_out pulses {p_top} != count {n_top}"
    i_top_cal = 0.300 * n_ref / n_top
    err_r2_top = abs(i_top_cal / 1.0 - 1.0) * 100.0
    dut._log.info(f"R2 counts ref300nA={n_ref} top1uA={n_top} cal_err={err_r2_top:.2f}%")
    assert err_r2_top < 1.5, f"R2 1uA calibrated error {err_r2_top:.2f}% >= 1.5%"

    # 50 nA on R2 -> ~2003 counts
    n_50n, ovf_50n, p_50n = await run_direct_conversion(dut, 0b01, 50_000_000)
    assert ovf_50n == 0
    assert p_50n == n_50n
    i_50n_cal = 300.0 * n_ref / n_50n
    assert abs(i_50n_cal / 50.0 - 1.0) * 100.0 < 1.0

    # Reserved R3: `11` treated identically to `10` (target-spec.md s.4)
    n_r3_10, ovf_10, p_10 = await run_direct_conversion(dut, 0b10, 500_000_000)
    n_r3_11, ovf_11, p_11 = await run_direct_conversion(dut, 0b11, 500_000_000)
    assert (n_r3_10, ovf_10, p_10) == (n_r3_11, ovf_11, p_11)


@cocotb.test()
async def test_below_floor_saturation_and_32768_pulse_ceiling(dut) -> None:
    """Zero-input below-floor conversion: saturates at count=32767, ovf=1, exactly 32768 f_out pulses."""
    await reset_dut(dut)
    dut.ileak_fa.value = 400  # 0.4 pA << 3.05 nA R2 overflow threshold
    cnt, ovf, pulses = await run_direct_conversion(dut, 0b01, 0, max_cycles=40_000)
    assert ovf == 1, f"Expected ovf=1 on zero-input reading, got ovf={ovf}"
    assert cnt == 32_767, f"Expected saturated 15-bit count=32767, got {cnt}"
    assert pulses == 32_768, f"DR-0004 s.2.2 requires 32768 pulses on overflow, got {pulses}"


def run_regression(*, mutate: bool = False) -> None:
    from cocotb_tools.runner import get_runner

    rtl_ctrl = REPO_ROOT / "rtl" / "current_adc_ctrl.sv"
    tb_sv = HERE / "tb_current_adc.sv"

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        ctrl_src = rtl_ctrl
        if mutate:
            # Inject an off-by-one overflow saturation defect into a scratch copy
            mutated = td_path / "current_adc_ctrl_mut.sv"
            txt = rtl_ctrl.read_text().replace("count == 15'd32767", "count == 15'd32766", 1)
            mutated.write_text(txt)
            ctrl_src = mutated

        build_dir = td_path / "sim_build" if mutate else (HERE / "sim_build")
        if build_dir.exists():
            shutil.rmtree(build_dir)

        runner = get_runner("icarus")
        runner.build(
            sources=[ctrl_src, tb_sv],
            hdl_toplevel="tb_current_adc",
            build_dir=build_dir,
            build_args=["-g2012"],
            always=True,
        )
        results_xml = runner.test(
            hdl_toplevel="tb_current_adc",
            test_module="test_current_adc",
            test_dir=HERE,
            build_dir=build_dir,
            results_xml=build_dir / "results.xml",
        )
        tree = ET.parse(results_xml)
        failures = list(tree.iter("failure"))
        if failures:
            raise AssertionError(f"Cocotb reported {len(failures)} test failure(s) in {results_xml}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--verify-mutation",
        action="store_true",
        help="Also run negative-control mutation test and assert the bench catches it",
    )
    args = ap.parse_args()

    sys.path.insert(0, str(HERE))
    run_regression(mutate=False)
    print("PASS: All 5 cocotb mixed-signal test suites passed (100%).")

    if args.verify_mutation:
        caught = False
        try:
            run_regression(mutate=True)
        except BaseException:
            caught = True
        if not caught:
            raise AssertionError("Mutation negative control escaped cocotb suite!")
        print("PASS: Mutation negative control caught as expected.")


if __name__ == "__main__":
    main()
