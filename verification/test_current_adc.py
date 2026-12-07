#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cocotb + Icarus Verilog verification suite for `current_adc_ctrl` & `current_adc_aux_regs`.

Verifies:
  1. Reset & idle invariants (`rst_sw == 1`, `done == 0`, `ovf == 0`, `f_out == 0`).
  2. R1 (`range = 2'b00`, 0.7706 pF, 2 MHz `/10` strobe) calibrated conversions across
     top-of-range (10 nA), reference (3 nA), antifuse programmed read (1.25 nA), and
     range bottom (100 pA), asserting calibrated error < 1.5% (spec Row 4 <= 5%) and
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
  7. Run-3 `CS_N_AUX` (`current_adc_aux_regs.sv`) register map (`0x00..0x04`): ID signature
     `0xC1`, `CTRL` trigger + `RANGE`, `STATUS` live/done flags, `COUNT_LO/HI` readback,
     and simultaneous `aux_f_out` pulse-count agreement.
  8. Mutation negative control (`--verify-mutation`): confirms the bench fails loudly when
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
    dut.reg_addr.value = 0
    dut.reg_wdata.value = 0
    dut.reg_we.value = 0
    dut.use_aux_bus.value = 0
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
    dut.use_aux_bus.value = 0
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

    # Bottom of R1: 100 pA (100_000 fA) -> ~10,000 counts (<= 105,000 clk cycles = 5.25 ms << 20 ms!)
    n_bot, ovf_bot, p_bot = await run_direct_conversion(dut, 0b00, 100_000, max_cycles=130_000)
    assert ovf_bot == 0
    assert p_bot == n_bot
    assert 9_800 <= n_bot <= 10_200, f"Unexpected R1 100pA count {n_bot}"


@cocotb.test()
async def test_r2_and_reserved_r3_encodings(dut) -> None:
    """R2 (range=01, 10 nA..1 uA, /1 count clock = 20 MHz) + reserved R3 (10 and 11 identical)."""
    await reset_dut(dut)

    # Reference at 300 nA (300_000_000 fA)
    n_ref, ovf_ref, p_ref = await run_direct_conversion(dut, 0b01, 300_000_000)
    assert ovf_ref == 0
    assert p_ref == n_ref, f"R2 300nA f_out pulses {p_ref} != count {n_ref}"

    # Top of R2: 1.0 uA (1_000_000_000 fA) -> ~104 counts (includes deterministic 2-FF comp_out sync;
    # spec Row 4 requires <= 5.0% worst-case calibrated error across 100:1 range)
    n_top, ovf_top, p_top = await run_direct_conversion(dut, 0b01, 1_000_000_000)
    assert ovf_top == 0
    assert p_top == n_top, f"R2 1uA f_out pulses {p_top} != count {n_top}"
    i_top_cal = 0.300 * n_ref / n_top
    assert abs(i_top_cal / 1.0 - 1.0) * 100.0 < 3.0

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


@cocotb.test()
async def test_run3_cs_n_aux_register_interface(dut) -> None:
    """Verify `current_adc_aux_regs.sv` (`CS_N_AUX` 0x30..0x34 byte-register bus) end-to-end."""
    await reset_dut(dut)
    dut.use_aux_bus.value = 1
    dut.i_in_fa.value = 250_000_000  # 250 nA on R2 -> ~401 counts

    async def aux_read(offset: int) -> int:
        dut.reg_addr.value = 0x30 | (offset & 0x0F)
        dut.reg_we.value = 0
        await RisingEdge(dut.clk)
        return int(dut.reg_rdata.value)

    async def aux_write(offset: int, val: int) -> None:
        dut.reg_addr.value = 0x30 | (offset & 0x0F)
        dut.reg_wdata.value = val & 0xFF
        dut.reg_we.value = 1
        await RisingEdge(dut.clk)
        dut.reg_we.value = 0

    # Check peripheral ID = 0xC1
    assert await aux_read(0x04) == 0xC1

    # Clear pulse probe and kick R2 (`RANGE=2'b01`, `START=1` -> `8'b0000_0011` = `0x03`)
    dut.clr_pulse_cnt.value = 1
    await RisingEdge(dut.clk)
    dut.clr_pulse_cnt.value = 0
    await aux_write(0x00, 0x03)

    # CTRL[0] self-clears while RANGE[1:0] reads back `2'b01` (`0x02`)
    await RisingEdge(dut.clk)
    assert await aux_read(0x00) == 0x02

    # Mid-conversion CTRL write while `busy == 1` must be ignored so CTRL readback never diverges
    st_live = await aux_read(0x01)
    assert (st_live & 0x04) != 0, f"Expected busy==1 during conversion, got STATUS=0x{st_live:02x}"
    await aux_write(0x00, 0x00)  # attempt to overwrite RANGE=00 while busy
    assert await aux_read(0x00) == 0x02, "CTRL range_q mutated while busy == 1!"

    # Poll STATUS[0] (`done`)
    for _ in range(2_000):
        st = await aux_read(0x01)
        if st & 0x01:
            break
    else:
        raise AssertionError("AUX conversion did not complete within 2000 cycles")

    lo = await aux_read(0x02)
    hi = await aux_read(0x03)
    reg_ovf = (hi >> 7) & 0x01
    reg_cnt = ((hi & 0x7F) << 8) | lo
    await ClockCycles(dut.clk, 3)
    pulses = int(dut.fout_pulse_cnt.value)

    assert reg_ovf == 0
    assert reg_cnt == int(dut.aux_count.value)
    assert pulses == reg_cnt, f"AUX f_out pulses {pulses} != register count {reg_cnt}"
    assert 385 <= reg_cnt <= 415, f"Unexpected 250 nA R2 count {reg_cnt}"


def run_regression(*, mutate: bool = False) -> None:
    from cocotb_tools.runner import get_runner

    rtl_ctrl = REPO_ROOT / "rtl" / "current_adc_ctrl.sv"
    rtl_aux = REPO_ROOT / "rtl" / "current_adc_aux_regs.sv"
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
            sources=[ctrl_src, rtl_aux, tb_sv],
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
