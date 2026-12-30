# SPDX-License-Identifier: Apache-2.0
"""Cocotb digital functional verification suite for `rtl/current_adc_ctrl.sv` (issue #6).

Run through `klt functional-verification tb/current_adc_ctrl.fv_request.json` (and with
`--mutations tb/current_adc_ctrl.mutation_proposals.json` via `python3 tb/run_functional.py`).

Scoped strictly to the ratified digital specification rows (`spec/target-spec.md` Rows 8-10, s.4,
DR-0002 s.4) plus proposed digital ports (`DR-0004` `f_out`, `DR-0005` `rst_n`/`busy`):
  - `test_start_and_done_hold`         : rising-edge start, `done == 0` while busy, `count`/`ovf` hold until next start.
  - `test_width_exact_counts`          : 15-bit unsigned `count == N` & `ovf == 0` for `N in {1, 100, 10000, 16271, 32767}`
                                         on R2 (`clk`), and for `N in {1, 32767}` on R1 (`clk / 10`).
  - `test_overflow_and_row8_ceiling`   : `ovf` & `done` rise on 32,768th count clock (R2 @ clk, R1 @ clk/10);
                                          R1 overflow at `19.8 MHz` (`T_clk = 50,506 ps`) completes in `<= 20 ms` (Row 8).
  - `test_sampled_overflow_boundary`   : comparator transitions around 32,768 count periods from integrator release.
  - `test_restart_during_conversion`   : mid-conversion `start` rising edge abandons active run with no stale `count`/`ovf`.
  - `test_range_select`                : `range` sampled at `start` rising edge only; `00` = clk/10, `01` = clk, `11` == `10`.

Every `start` edge is checked on the edge itself and on every `clk` of the RESET phase it begins,
so a restart that keeps any part of the previous result fails before a new trip can mask it. Every
wait is bounded, so a mutant that wedges the FSM fails its test instead of hanging.
"""

from __future__ import annotations

from collections import namedtuple

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, RisingEdge, SimTimeoutError, Timer, with_timeout
from cocotb.utils import get_sim_time

COUNT_WIDTH = 15
COUNT_MAX = (1 << COUNT_WIDTH) - 1      # 32,767: last in-width count, reported with `ovf` low
SATURATION_CLOCKS = COUNT_MAX + 1       # the 32,768th count clock raises `ovf` and `done`
R1_DIV = 10                             # R1 counts at `clk / 10` (Row 9)
ROW8_MAX_MS = 20.0                      # Row 8: start to done `<= 20 ms`, in range or overflow
NOMINAL_PERIOD_PS = 50_000              # 20.0 MHz
SLOW_PERIOD_PS = 50_506                 # 19.7996 MHz: integer-ps period just below Row 9's 19.8 MHz floor (conservative)

R1, R2, R3, R3_ALT = 0b00, 0b01, 0b10, 0b11
WIDTH_COUNTS = (1, 100, 10_000, 16_271, 32_767)

Out = namedtuple("Out", "done ovf count busy rst_sw range_r2 f_out")
Run = namedtuple("Run", "out pulses edges_ps t_done_ps")


def _read(dut) -> Out:
    """The DUT's outputs as sampled in the ReadOnly phase after a `clk` rising edge."""
    return Out(
        int(dut.done.value), int(dut.ovf.value), int(dut.count.value), int(dut.busy.value),
        int(dut.rst_sw.value), int(dut.range_r2.value), int(dut.f_out.value),
    )


async def _sample(dut) -> Out:
    """Wait for the next `clk` rising edge and return the outputs right after it."""
    await RisingEdge(dut.clk)
    await ReadOnly()
    return _read(dut)


def _reading(out: Out) -> int | None:
    """How a finished conversion is read: `None` (below floor, no value) when `ovf` is high, else the count.
    On overflow `count` is the saturation sentinel 32,767 and is not a current."""
    return None if out.ovf else out.count


def _expect_fresh(out: Out, where: str) -> None:
    """No stale result: `done`, `ovf` and `count` all read 0."""
    assert out.done == 0, f"stale done=1 {where}"
    assert out.ovf == 0, f"stale ovf=1 {where}"
    assert out.count == 0, f"stale count={out.count} {where}"


def _expect_range(out: Out, range_code: int, where: str) -> None:
    want = 0 if range_code == R1 else 1
    assert out.range_r2 == want, f"range_r2={out.range_r2} for range={range_code:#b} {where}"


def _periods_ps(edges_ps: list[int]) -> set[int]:
    return {b - a for a, b in zip(edges_ps, edges_ps[1:])}


class _PulseCounter:
    """Counts `f_out` rising edges while `active` and stamps each one (ps)."""

    def __init__(self, dut) -> None:
        self._dut = dut
        self.active = False
        self.edges_ps: list[int] = []

    def start(self) -> None:
        self.active = True
        cocotb.start_soon(self._run())

    async def _run(self) -> None:
        while self.active:
            await RisingEdge(self._dut.f_out)
            if self.active:
                self.edges_ps.append(get_sim_time("ps"))

    async def stop(self) -> None:
        """Let a count clock in progress finish, then stop counting."""
        await FallingEdge(self._dut.clk)
        self.active = False


async def _init_dut(dut, clk_period_ps: int = NOMINAL_PERIOD_PS) -> None:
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


async def _edge(dut, range_code: int, *, hold: bool = False) -> tuple[Out, int]:
    """Drive one `start` rising edge (inputs change mid-cycle, on the falling edge).
    Returns the outputs sampled on that edge and the edge's sim time (ps)."""
    await FallingEdge(dut.clk)
    dut.comp_out.value = 0
    dut.comp_outb.value = 1
    dut.range.value = range_code
    dut.start.value = 1
    out = await _sample(dut)
    t_edge_ps = get_sim_time("ps")
    await FallingEdge(dut.clk)
    if not hold:
        dut.start.value = 0
    return out, t_edge_ps


async def _watch_reset(dut, range_code: int) -> None:
    """Check the fresh-run contract on every `clk` of the RESET phase a `start` edge began:
    previous result cleared, `busy` high, `rst_sw` closed, no count clock, `range` latched.
    Returns on the `clk` that releases `rst_sw` (first INTEGRATE cycle)."""
    reset_cycles = int(dut.RESET_CYCLES.value)
    for cyc in range(1, reset_cycles + 1):
        out = await _sample(dut)
        where = f"during RESET clk {cyc} of {reset_cycles}"
        _expect_fresh(out, where)
        _expect_range(out, range_code, where)
        assert out.busy == 1, f"busy low {where}"
        assert out.f_out == 0, f"count clock emitted {where}"
        assert out.rst_sw == (0 if cyc == reset_cycles else 1), f"rst_sw={out.rst_sw} {where}"


async def _start(dut, range_code: int, *, hold: bool = False, silent_at_edge: bool = False) -> int:
    """Drive one `start` rising edge, check the edge and the whole RESET phase it begins.
    Returns the edge's sim time (ps). `hold` keeps `start` high afterwards (a level never re-triggers).
    `silent_at_edge` also demands `f_out` low on the edge itself (an abandoned R1 count clock stops at once)."""
    out, t_edge_ps = await _edge(dut, range_code, hold=hold)
    _expect_fresh(out, "on the start edge")
    _expect_range(out, range_code, "on the start edge")
    assert out.busy == 1, "busy stayed low on the start edge"
    assert out.rst_sw == 1, "rst_sw not closed on the start edge"
    if silent_at_edge:
        assert out.f_out == 0, "count clock of the abandoned run still high on the start edge"
    await _watch_reset(dut, range_code)
    return t_edge_ps


async def _trip_at(dut, half_cycles: int, period_ps: int) -> None:
    """Raise `comp_out` mid-cycle, `half_cycles` half clk periods from now (odd: between two edges)."""
    await Timer(half_cycles * period_ps // 2, "ps")
    dut.comp_out.value = 1
    dut.comp_outb.value = 0


async def _run_to_done(dut, pulses: _PulseCounter, max_cycles: int, period_ps: int, where: str) -> Run:
    """Wait for `done` to rise, no later than `max_cycles` clk from now, then stop the counter."""
    try:
        await with_timeout(RisingEdge(dut.done), max_cycles * period_ps, "ps")
    except SimTimeoutError:
        raise AssertionError(f"done did not rise within {max_cycles} clk ({where})") from None
    await ReadOnly()
    return await _finish(dut, pulses)


async def _finish(dut, pulses: _PulseCounter) -> Run:
    """Snapshot the result on the `clk` that raised `done`, then let the last count clock end."""
    t_done_ps = get_sim_time("ps")
    out = _read(dut)
    await pulses.stop()
    return Run(out, len(pulses.edges_ps), list(pulses.edges_ps), t_done_ps)


async def _hold(dut, result: Out, cycles: int, where: str) -> None:
    """With no `start` edge, `done` stays high and `count`/`ovf` keep the values read on the `clk`
    that raised `done` (`result`) for `cycles` clk."""
    for _ in range(cycles):
        out = await _sample(dut)
        assert out.done == 1, f"done dropped {where}"
        assert out.busy == 0, f"busy rose without a start edge {where}"
        assert out.f_out == 0, f"count clock emitted after done {where}"
        assert (out.count, out.ovf) == (result.count, result.ovf), (
            f"count/ovf did not hold {where}: read ({out.count}, {out.ovf}) after ({result.count}, {result.ovf})")


async def _trip_after_n_clk(dut, n: int, period_ps: int) -> Run:
    """Trip the comparator so the decision lands on the `n`-th count clock of a run counting at `clk`.
    Call once `_start` returned (`rst_sw` low). The trip is driven mid-cycle after the `n`-th count
    clock's rising edge; `R2_HEADSTART` cancels the comparator edge plus 2-FF synchronizer latency."""
    pulses = _PulseCounter(dut)
    pulses.start()
    await _trip_at(dut, 2 * n + 1, period_ps)
    return await _run_to_done(dut, pulses, n + 8, period_ps, f"trip on count clock {n} (clk)")


async def _trip_after_n_clk10(dut, n: int, period_ps: int) -> Run:
    """Same for a run counting at `clk / 10`: the trip is driven mid-cycle after `(n - 1)` count
    clocks completed (after the `(n - 1)`-th decision), so the next end-of-period decision is the `n`-th."""
    pulses = _PulseCounter(dut)
    pulses.start()
    await _trip_at(dut, 2 * R1_DIV * (n - 1) + 1, period_ps)
    return await _run_to_done(dut, pulses, 2 * R1_DIV + 8, period_ps, f"trip on count clock {n} (clk/10)")


async def _run_to_overflow(dut, max_cycles: int, period_ps: int, where: str) -> Run:
    """No trip at all: run until `done`, bounded by `max_cycles`."""
    pulses = _PulseCounter(dut)
    pulses.start()
    return await _run_to_done(dut, pulses, max_cycles, period_ps, where)


async def _start_then_trip(dut, n: int, range_code: int, period_ps: int) -> Run:
    """`_start` followed by a trip on the `n`-th count clock of a run at `clk`."""
    await _start(dut, range_code)
    return await _trip_after_n_clk(dut, n, period_ps)


def _clk_bound(dut, extra: int = 8) -> int:
    """Clk cycles a run counting at `clk` may take: head start + synchronizer + 32,768 count clocks."""
    return int(dut.R2_HEADSTART.value) + 3 + SATURATION_CLOCKS + extra


def _clk10_bound(extra: int = 8) -> int:
    """Clk cycles a run counting at `clk / 10` may take: 32,768 count clocks + divider phase."""
    return R1_DIV * (SATURATION_CLOCKS + 2) + extra


def _measure(dut, what: str, elapsed_ms: float) -> None:
    dut._log.info(f"MEASURE: {what}: start-to-done {elapsed_ms:.4f} ms (Row 8 bound {ROW8_MAX_MS:.1f} ms)")


async def _await_fout_rises(dut, count: int, max_cycles: int) -> None:
    """Wait for `count` further `f_out` rising edges, polling each `clk`, within `max_cycles`."""
    prev = int(dut.f_out.value)
    for _ in range(max_cycles):
        out = await _sample(dut)
        if out.f_out == 1 and prev == 0:
            count -= 1
            if count == 0:
                return
        prev = out.f_out
    raise AssertionError(f"f_out did not show {count} more rising edges within {max_cycles} clk")


@cocotb.test()
async def test_start_and_done_hold(dut) -> None:
    """A `start` rising edge begins a conversion (`busy` high, `done` low, previous result cleared);
    `done` rises with the trip and `count`/`ovf` then hold until the next `start` edge."""
    period_ps = NOMINAL_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)
    assert len(dut.count) == COUNT_WIDTH, f"Expected a {COUNT_WIDTH}-bit count port, got {len(dut.count)}"
    idle = await _sample(dut)
    assert (idle.done, idle.ovf, idle.count, idle.busy, idle.f_out) == (0, 0, 0, 0, 0)
    assert idle.rst_sw == 1

    # `start` held high across the whole conversion: a level never re-triggers
    n = 30
    await _start(dut, R2, hold=True)
    run = await _trip_after_n_clk(dut, n, period_ps)
    assert (run.out.count, run.out.ovf, run.out.busy) == (n, 0, 0), f"expected count={n} with done, got {run.out}"
    assert run.pulses == n

    # `start` is STILL high: no re-trigger, and the result holds
    await _hold(dut, run.out, 32, "with start held high")
    await FallingEdge(dut.clk)
    dut.start.value = 0
    await _hold(dut, run.out, 32, "idle")

    # The next `start` edge clears the held result on the edge itself (checked by `_start`)
    run = await _start_then_trip(dut, 7, R2, period_ps)
    assert (run.out.count, run.out.ovf, run.pulses) == (7, 0, 7)


@cocotb.test()
async def test_width_exact_counts(dut) -> None:
    """A trip after exactly N count clocks reports `count == N` (15-bit, unsigned) with `ovf == 0`:
    N in {1, 100, 10000, 16271, 32767} on R2 (`clk`), and N in {1, 32767} on R1 (`clk / 10`).
    N = 32,767 is the last count clock before saturation: it reads 32,767 with `ovf` low, so a
    user reads a count there and reads nothing (below floor) on the overflow of the same value."""
    period_ps = NOMINAL_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)
    assert len(dut.count) == COUNT_WIDTH
    for n_expected in WIDTH_COUNTS:
        run = await _start_then_trip(dut, n_expected, R2, period_ps)
        assert (run.out.count, run.out.ovf) == (n_expected, 0), f"R2: expected count={n_expected}, ovf=0, got {run.out}"
        assert run.pulses == n_expected, f"R2: expected {n_expected} count clocks, got {run.pulses}"
        assert _reading(run.out) == n_expected
        await _hold(dut, run.out, 4, f"after R2 trip at {n_expected}")
    for n_expected in (1, COUNT_MAX):
        await _start(dut, R1)
        run = await _trip_after_n_clk10(dut, n_expected, period_ps)
        assert (run.out.count, run.out.ovf) == (n_expected, 0), f"R1: expected count={n_expected}, ovf=0, got {run.out}"
        assert run.pulses == n_expected, f"R1: expected {n_expected} count clocks, got {run.pulses}"
        assert _reading(run.out) == n_expected
        await _hold(dut, run.out, 4, f"after R1 trip at {n_expected}")


@cocotb.test()
async def test_overflow_and_row8_ceiling(dut) -> None:
    """With no trip, `ovf` and `done` rise on the 32,768th count clock (R2 at `clk`, R1 at `clk / 10`)
    and `count` saturates at 32,767, a flag and not a current. At Row 9's slowest clock the R1
    overflow completes start-to-done in `<= 20 ms` (Row 8). Run at `T_clk = 50,506 ps` (19.7996 MHz),
    just slower than the `19.8 MHz` floor, so the reading is conservative."""
    period_ps = SLOW_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)

    # 1. R2 overflow (`clk`): `done` rises on the rising edge of the 32,768th count clock itself
    t_start_ps = await _start(dut, R2)
    run = await _run_to_overflow(dut, _clk_bound(dut), period_ps, "R2 overflow")
    assert (run.out.done, run.out.ovf, run.out.count, run.out.busy) == (1, 1, COUNT_MAX, 0), f"R2 overflow gave {run.out}"
    assert run.out.f_out == 1, "done did not rise on the 32,768th count clock"
    assert run.pulses == SATURATION_CLOCKS, f"R2 overflow emitted {run.pulses} count clocks, expected {SATURATION_CLOCKS}"
    assert _reading(run.out) is None, "an overflow reading must not be a value"
    r2_ms = (run.t_done_ps - t_start_ps) * 1.0e-9
    _measure(dut, "R2 overflow at 19.8 MHz", r2_ms)
    assert r2_ms <= ROW8_MAX_MS, f"Row 8: R2 overflow took {r2_ms:.4f} ms (> {ROW8_MAX_MS:.1f} ms)"
    await _hold(dut, run.out, 32, "after R2 overflow")

    # 2. R1 overflow (`clk / 10`), the worst case: the wait itself is bounded by the Row 8 budget
    t_start_ps = await _start(dut, R1)
    budget = int(ROW8_MAX_MS * 1.0e-3 / (period_ps * 1.0e-12)) - int(dut.RESET_CYCLES.value)
    run = await _run_to_overflow(dut, budget, period_ps, "R1 overflow within the Row 8 budget")
    assert (run.out.done, run.out.ovf, run.out.count, run.out.busy) == (1, 1, COUNT_MAX, 0), f"R1 overflow gave {run.out}"
    assert run.pulses == SATURATION_CLOCKS, f"R1 overflow emitted {run.pulses} count clocks, expected {SATURATION_CLOCKS}"
    assert _reading(run.out) is None, "an overflow reading must not be a value"
    # `done` rose at the end of the 32,768th count clock: that clock began half a period earlier
    assert run.t_done_ps - run.edges_ps[-1] == (R1_DIV // 2) * period_ps, "done did not rise on the 32,768th count clock"
    assert _periods_ps(run.edges_ps) == {R1_DIV * period_ps}, "R1 count clocks are not 10 clk apart"
    r1_ms = (run.t_done_ps - t_start_ps) * 1.0e-9
    _measure(dut, "R1 overflow at 19.8 MHz (Row 8 worst case)", r1_ms)
    assert r1_ms * 1.0e-3 >= SATURATION_CLOCKS * R1_DIV * period_ps * 1.0e-12, "R1 overflow finished before 32,768 count clocks"
    assert r1_ms <= ROW8_MAX_MS, f"Row 8: R1 overflow at 19.8 MHz took {r1_ms:.4f} ms (> {ROW8_MAX_MS:.1f} ms)"
    await _hold(dut, run.out, 32, "after R1 overflow")


@cocotb.test()
async def test_sampled_overflow_boundary(dut) -> None:
    """Drive the comparator output around the overflow boundary, timed from integrator release.

    The two-stage synchronizer delays a trip by two `clk` periods. On R2 the three-`clk` head
    start puts the +1 ns trip on the 32,768th decision; on R1 the trip two periods plus 1 ns
    ahead of the boundary does. Saturation wins in both."""
    period_ps = NOMINAL_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)
    for range_code, divider, offset_ps, expected_ovf in (
        (R2, 1, -1_000, 0),
        (R2, 1, +1_000, 1),
        (R1, R1_DIV, -1_000, 1),
        (R1, R1_DIV, -2 * period_ps - 1_000, 1),
    ):
        await _start(dut, range_code)  # returns on integrator release
        pulses = _PulseCounter(dut)
        pulses.start()
        await Timer(SATURATION_CLOCKS * divider * period_ps + offset_ps, "ps")
        dut.comp_out.value = 1
        dut.comp_outb.value = 0
        case = f"range={range_code}, trip offset={offset_ps} ps"
        run = await _run_to_done(dut, pulses, 8, period_ps, case)
        assert (run.pulses, run.out.count, run.out.ovf) == (
            COUNT_MAX + expected_ovf, COUNT_MAX, expected_ovf), case
        if range_code == R2:
            assert run.edges_ps[-1] == run.t_done_ps, case
            assert run.out.f_out == 1, case
            await ReadOnly()  # _finish waited for the following falling edge of clk
            assert int(dut.f_out.value) == 0, case


@cocotb.test()
async def test_restart_during_conversion(dut) -> None:
    """A `start` edge while a conversion is running abandons it: `done`, `ovf` and `count` are
    cleared on the edge, the RESET phase starts over, the running count clock stops, and the new
    conversion counts only its own count clocks. Driven from a held saturated result, from INTEGRATE
    on both ranges (switching range and staying on it), and from the RESET phase."""
    period_ps = NOMINAL_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)

    # 1. A saturated result (`ovf = 1`, `count = 32,767`) is held, then a new `start` edge:
    #    `_start` checks the cleared outputs on the edge and on every RESET clk after it
    await _start(dut, R2)
    run = await _run_to_overflow(dut, _clk_bound(dut), period_ps, "saturating R2 run")
    assert (run.out.ovf, run.out.count) == (1, COUNT_MAX)
    await _hold(dut, run.out, 16, "saturated result")
    run = await _start_then_trip(dut, 5, R2, period_ps)
    assert (run.out.count, run.out.ovf, run.pulses) == (5, 0, 5), f"restart from a saturated result gave {run.out}"

    # 2. Restart from R1 INTEGRATE, 37 count clocks in, on the high phase of a count clock, onto R1 again:
    #    the abandoned count (36) is dropped on the edge and the running count clock stops on the edge
    await _start(dut, R1)
    whole_interval = _PulseCounter(dut)
    whole_interval.start()
    done_only = cocotb.start_soon(_run_to_done(dut, whole_interval, _clk10_bound(), period_ps, "done-only gate"))
    await _await_fout_rises(dut, 37, _clk10_bound())
    assert (int(dut.done.value), int(dut.ovf.value), int(dut.count.value)) == (0, 0, 36)
    await _start(dut, R1, silent_at_edge=True)
    run = await _trip_after_n_clk10(dut, 300, period_ps)
    done_interval = await done_only
    # The first rising edge of done ends both intervals. The counter that saw
    # only done includes the 37 abandoned edges as well as the replacement.
    assert done_interval.t_done_ps == run.t_done_ps
    assert done_interval.pulses == 337
    assert (run.out.count, run.out.ovf, run.pulses) == (300, 0, 300), f"restart from R1 INTEGRATE gave {run.out}"

    # 3. Restart from R2 INTEGRATE, ~200 count clocks in, onto R1
    await _start(dut, R2)
    await ClockCycles(dut.clk, 200)
    assert int(dut.count.value) > 0 and int(dut.done.value) == 0
    await _start(dut, R1)
    run = await _trip_after_n_clk10(dut, 3, period_ps)
    assert (run.out.count, run.out.ovf, run.pulses) == (3, 0, 3), f"restart from R2 INTEGRATE gave {run.out}"

    # 4. Restart from R2 INTEGRATE onto R2 again: the running count clock stops on the edge and
    #    nothing of the abandoned run (count, pulses) carries into the new one
    await _start(dut, R2)
    await ClockCycles(dut.clk, 50)
    run = await _start_then_trip(dut, 12, R2, period_ps)
    assert (run.out.count, run.out.ovf, run.pulses) == (12, 0, 12), f"restart from R2 onto R2 gave {run.out}"

    # 5. Restart from the RESET phase: the discharge starts over for a full RESET and `range` re-samples
    await _edge(dut, R1)
    await ClockCycles(dut.clk, 3)
    run = await _start_then_trip(dut, 9, R3_ALT, period_ps)
    assert (run.out.count, run.out.ovf, run.pulses) == (9, 0, 9), f"restart from RESET gave {run.out}"


@cocotb.test()
async def test_range_select(dut) -> None:
    """`range` is sampled on the `start` edge only: changing it mid-conversion changes nothing.
    `00` counts at `clk / 10` and `01` at `clk`; `11` behaves as `10` (same count, same count clock)."""
    period_ps = NOMINAL_PERIOD_PS
    await _init_dut(dut, clk_period_ps=period_ps)
    n = 25

    # 1. R1 (`00`), then `range` flipped to `01` mid-conversion: still `clk / 10`
    await _start(dut, R1)
    await FallingEdge(dut.clk)
    dut.range.value = R2
    run = await _trip_after_n_clk10(dut, n, period_ps)
    assert (run.out.count, run.out.ovf, run.out.range_r2) == (n, 0, 0), f"R1 run with range flipped mid-conversion gave {run.out}"
    assert run.pulses == n
    assert _periods_ps(run.edges_ps) == {R1_DIV * period_ps}, "R1 count clocks are not 10 clk apart"

    # 2. R2 (`01`), then `range` flipped to `00` mid-conversion: still `clk`
    await _start(dut, R2)
    await FallingEdge(dut.clk)
    dut.range.value = R1
    run = await _trip_after_n_clk(dut, n, period_ps)
    assert (run.out.count, run.out.ovf, run.out.range_r2) == (n, 0, 1), f"R2 run with range flipped mid-conversion gave {run.out}"
    assert run.pulses == n
    assert _periods_ps(run.edges_ps) == {period_ps}, "R2 count clocks are not 1 clk apart"

    # 3. Reserved R3: `11` behaves identically to `10`, and both count at `clk` like R2
    done_after_ps = {}
    for code in (R3, R3_ALT):
        t_start_ps = await _start(dut, code)
        run = await _trip_after_n_clk(dut, 64, period_ps)
        assert (run.out.count, run.out.ovf, run.out.range_r2) == (64, 0, 1), f"range {code:#b} gave {run.out}"
        assert run.pulses == 64
        assert _periods_ps(run.edges_ps) == {period_ps}, f"range {code:#b} does not count at clk"
        done_after_ps[code] = run.t_done_ps - t_start_ps
    assert done_after_ps[R3] == done_after_ps[R3_ALT], (
        f"11 and 10 disagree: done after {done_after_ps[R3]} ps vs {done_after_ps[R3_ALT]} ps")
