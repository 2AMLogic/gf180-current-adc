# SPDX-License-Identifier: Apache-2.0
"""Cocotb digital functional verification suite for `rtl/current_adc_ctrl.sv` (issue #6).

Run through `klt functional-verification tb/current_adc_ctrl.fv_request.json` (and with
`--mutations tb/current_adc_ctrl.mutation_proposals.json` via `python3 tb/run_functional.py`).

Scoped strictly to the ratified digital specification rows (`spec/target-spec.md` Rows 8-10, s.4,
DR-0002 s.4) plus proposed digital ports (`DR-0004` `f_out`, `DR-0005` `rst_n`/`busy`):
  - `test_start_and_done_hold`         : rising-edge start, `done == 0` while busy, `count`/`ovf` hold until next start.
  - `test_width_exact_counts`          : 15-bit unsigned `count == N` & `ovf == 0` for `N in {1, 100, 10000, 16271, 32767}`.
  - `test_overflow_and_row8_ceiling`   : `ovf` & `done` rise on 32,768th count clock (R2 @ clk, R1 @ clk/10);
                                         R1 overflow at `19.8 MHz` (`T_clk = 50.505 ns`) completes in `<= 20 ms` (Row 8).
  - `test_restart_during_conversion`   : mid-conversion `start` rising edge abandons active run with no stale `count`/`ovf`.
  - `test_range_select`                : `range` sampled at `start` rising edge only; `00` = clk/10, `01` = clk, `11` == `10`.
"""

from __future__ import annotations

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge
from cocotb.utils import get_sim_time


async def _init_dut(dut, clk_period_ps: int = 50_000) -> None:
    """Start `clk` (default 50,000 ps = 20.0 MHz) and apply active-low `rst_n`."""
    cocotb.start_soon(Clock(dut.clk, clk_period_ps, unit="ps").start())
    dut.rst_n.value = 0
    dut.start.value = 0
    dut.range.value = 0
    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    await ClockCycles(dut.clk, 4)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)


async def _wait_done_bounded(dut, max_cycles: int) -> None:
    """Wait up to `max_cycles` clock cycles for `done == 1` (never hang on a stuck-low `done` mutant)."""
    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if int(dut.done.value) == 1:
            return
    raise AssertionError(f"done did not rise within {max_cycles} clk cycles")


async def _count_fout_pulses(dut, state_box: dict) -> None:
    while state_box["active"]:
        await RisingEdge(dut.f_out)
        if state_box["active"]:
            state_box["pulses"] += 1


async def _run_r2_trip_at_n(dut, n_target: int, range_code: int = 0b01) -> tuple[int, int, int]:
    """Trigger an R2 (or reserved R3) conversion and trip `comp_out` after `n_target` count clocks."""
    box = {"active": True, "pulses": 0}
    cocotb.start_soon(_count_fout_pulses(dut, box))

    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    dut.range.value = range_code
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0

    # Wait until ST_RESET releases `rst_sw` (`1 -> 0`)
    while True:
        await ReadOnly()
        if int(dut.rst_sw.value) == 0:
            break
        await RisingEdge(dut.clk)

    # Advance `n_target` clk edges after `rst_sw` fell, then assert comparator trip
    await ClockCycles(dut.clk, n_target)
    dut.comp_out.value = 1
    dut.comp_outb.value = 0

    for _ in range(16):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if int(dut.done.value) == 1:
            cnt = int(dut.count.value)
            ovf = int(dut.ovf.value)
            break
    else:
        raise AssertionError(f"done did not rise after trip at N={n_target}")

    # Let final half-cycle `f_out` pulse fall cleanly and hold 2 idle clocks
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)
    box["active"] = False
    return cnt, ovf, box["pulses"]


@cocotb.test()
async def test_start_and_done_hold(dut) -> None:
    """Rising-edge `start` begins conversion; `done` stays 0 while converting; `count`/`ovf` hold until next `start`."""
    await _init_dut(dut)
    assert len(dut.count) == 15, f"Expected 15-bit count port, got {len(dut.count)}"
    assert int(dut.done.value) == 0
    assert int(dut.ovf.value) == 0
    assert int(dut.busy.value) == 0
    assert int(dut.rst_sw.value) == 1

    dut.range.value = 0b01
    dut.start.value = 1
    await RisingEdge(dut.clk)
    # Keep `start` high across the whole conversion to prove level-high `start` never re-triggers
    for cyc in range(40):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if cyc < 25:
            assert int(dut.done.value) == 0, f"done rose prematurely at cycle {cyc}"
            assert int(dut.busy.value) == 1, f"busy dropped prematurely at cycle {cyc}"
        if cyc == 25:
            pass
        if cyc == 24:
            # Cannot write in ReadOnly; schedule write after next FallingEdge
            pass
        if cyc == 24:
            break

    await FallingEdge(dut.clk)
    dut.comp_out.value = 1
    dut.comp_outb.value = 0

    for _ in range(10):
        await RisingEdge(dut.clk)
        await ReadOnly()
        if int(dut.done.value) == 1:
            snap_cnt = int(dut.count.value)
            snap_ovf = int(dut.ovf.value)
            break
    else:
        raise AssertionError("Conversion failed to assert done")

    # `start` is STILL `1`! Verify no re-trigger occurs and `done/count/ovf` hold for 20 idle clocks
    for _ in range(20):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert int(dut.done.value) == 1
        assert int(dut.busy.value) == 0
        assert int(dut.count.value) == snap_cnt
        assert int(dut.ovf.value) == snap_ovf

    await FallingEdge(dut.clk)
    dut.start.value = 0
    await ClockCycles(dut.clk, 5)
    assert int(dut.done.value) == 1
    assert int(dut.count.value) == snap_cnt
    assert int(dut.ovf.value) == snap_ovf


@cocotb.test()
async def test_width_exact_counts(dut) -> None:
    """Trip after exactly N count clocks reports `count == N` with `ovf == 0` for N in {1, 100, 10000, 16271, 32767}."""
    await _init_dut(dut)
    for n_expected in (1, 100, 10_000, 16_271, 32_767):
        cnt, ovf, pulses = await _run_r2_trip_at_n(dut, n_expected, range_code=0b01)
        assert ovf == 0, f"Expected ovf=0 for in-width trip N={n_expected}, got ovf={ovf}"
        assert cnt == n_expected, f"Expected count={n_expected}, got count={cnt}"
        assert pulses == n_expected, f"Expected f_out pulses={n_expected}, got {pulses}"


@cocotb.test()
async def test_overflow_and_row8_ceiling(dut) -> None:
    """With no trip, `ovf` and `done` rise on the 32,768th count clock on R2 (clk) and R1 (clk/10);
    worst-case R1 overflow at 19.8 MHz (`T_clk = 50,505 ps`) completes in `<= 20.0 ms` (Row 8)."""
    # Run at slow corner 19.7996 MHz (`50,506 ps` even period <= Row 9 `19.8 MHz` `-1%` clock bound)
    await _init_dut(dut, clk_period_ps=50_506)

    # 1. R2 overflow (`clk / 1`): 32,768th count clock -> ovf=1, done=1, count=32767, pulses=32768
    box_r2 = {"active": True, "pulses": 0}
    cocotb.start_soon(_count_fout_pulses(dut, box_r2))
    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    dut.range.value = 0b01
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0

    await _wait_done_bounded(dut, max_cycles=36_000)
    assert int(dut.ovf.value) == 1, "R2 overflow failed to assert ovf=1"
    assert int(dut.count.value) == 32_767, f"R2 overflow saturated count={int(dut.count.value)} != 32767"
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)
    box_r2["active"] = False
    assert box_r2["pulses"] == 32_768, f"R2 overflow emitted {box_r2['pulses']} pulses != 32768"

    # 2. R1 overflow (`clk / 10`) at 19.8 MHz: 32,768th count clock + Row 8 `<= 20 ms` duration check
    box_r1 = {"active": True, "pulses": 0}
    cocotb.start_soon(_count_fout_pulses(dut, box_r1))
    dut.range.value = 0b00
    dut.start.value = 1
    await RisingEdge(dut.clk)
    t_start_ps = get_sim_time("ps")
    dut.start.value = 0

    await _wait_done_bounded(dut, max_cycles=340_000)
    t_done_ps = get_sim_time("ps")
    assert int(dut.ovf.value) == 1, "R1 overflow failed to assert ovf=1"
    assert int(dut.count.value) == 32_767, f"R1 overflow saturated count={int(dut.count.value)} != 32767"
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)
    box_r1["active"] = False
    assert box_r1["pulses"] == 32_768, f"R1 overflow emitted {box_r1['pulses']} pulses != 32768"

    elapsed_ms = (t_done_ps - t_start_ps) * 1.0e-9
    assert 16.0 <= elapsed_ms <= 20.0, f"Row 8 R1 overflow @ 19.8 MHz took {elapsed_ms:.4f} ms (must be <= 20.0 ms)"


@cocotb.test()
async def test_restart_during_conversion(dut) -> None:
    """A new `start` rising edge mid-conversion abandons the active run and leaves no stale `count` or `ovf`."""
    await _init_dut(dut)

    # First produce a completed `ovf = 1, count = 32767` state so registers start saturated
    dut.range.value = 0b01
    dut.comp_out.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0
    await _wait_done_bounded(dut, max_cycles=36_000)
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)
    assert int(dut.ovf.value) == 1 and int(dut.count.value) == 32_767

    # Start a slow R1 conversion, run 250 clk cycles into ST_INTEGRATE, then issue a mid-conversion `start`
    # rising edge switching to R2 and tripping at N = 37
    dut.range.value = 0b00
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0
    await ClockCycles(dut.clk, 250)
    assert int(dut.busy.value) == 1 and int(dut.done.value) == 0

    # Mid-conversion restart onto R2 (`01`) with trip at N = 37
    cnt, ovf, pulses = await _run_r2_trip_at_n(dut, 37, range_code=0b01)
    assert ovf == 0, "Stale ovf survived mid-conversion restart"
    assert cnt == 37, f"Expected fresh restarted count=37, got {cnt}"
    assert pulses == 37, f"Expected 37 pulses after mid-conversion restart, got {pulses}"


@cocotb.test()
async def test_range_select(dut) -> None:
    """`range` sampled only at `start` rising edge; `00` counts at clk/10, `01` at clk, and `11` behaves as `10`."""
    await _init_dut(dut)

    # 1. Start on R1 (`00`), mutate `range` to `01` mid-conversion, and trip on the 5th R1 `comp_clk` strobe
    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    dut.range.value = 0b00
    dut.start.value = 1
    await RisingEdge(dut.clk)
    t0_ns = get_sim_time("ns")
    dut.start.value = 0

    # Mutate `range` mid-reset and mid-integrate — must have zero effect!
    await ClockCycles(dut.clk, 4)
    dut.range.value = 0b01

    while True:
        await ReadOnly()
        if int(dut.rst_sw.value) == 0:
            assert int(dut.range_r2.value) == 0, "range_r2 mutated after start edge!"
            break
        await RisingEdge(dut.clk)

    for _ in range(5):
        await RisingEdge(dut.comp_clk)
    dut.comp_out.value = 1
    dut.comp_outb.value = 0

    await _wait_done_bounded(dut, max_cycles=200)
    t1_ns = get_sim_time("ns")
    assert int(dut.count.value) == 5, f"Expected R1 count=5, got {int(dut.count.value)}"
    assert int(dut.ovf.value) == 0
    # 16 reset clks + 5 * 10 integrate clks = 66 clks * 50 ns = 3,300 ns (proving /10 divider, not /1!)
    assert 3_200 <= (t1_ns - t0_ns) <= 3_400, f"R1 /10 conversion duration {t1_ns - t0_ns} ns outside /10 window"
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)

    # 2.Start on R2 (`01`), mutate `range` to `00` mid-conversion, trip at N = 25
    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    dut.range.value = 0b01
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0
    await ClockCycles(dut.clk, 3)
    dut.range.value = 0b00  # must be ignored

    while True:
        await ReadOnly()
        if int(dut.rst_sw.value) == 0:
            assert int(dut.range_r2.value) == 1, "range_r2 mutated from 1 to 0 mid-conversion!"
            break
        await RisingEdge(dut.clk)

    await ClockCycles(dut.clk, 25)
    dut.comp_out.value = 1
    dut.comp_outb.value = 0
    await _wait_done_bounded(dut, max_cycles=200)
    assert int(dut.count.value) == 25
    await FallingEdge(dut.clk)
    await ClockCycles(dut.clk, 2)

    # 3. Reserved R3: `11` behaves identically to `10` (no timing claim beyond identical digital behaviour)
    c10, o10, p10 = await _run_r2_trip_at_n(dut, 64, range_code=0b10)
    c11, o11, p11 = await _run_r2_trip_at_n(dut, 64, range_code=0b11)
    assert (c10, o10, p10) == (64, 0, 64)
    assert (c11, o11, p11) == (c10, o10, p10)
