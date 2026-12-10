# SPDX-License-Identifier: Apache-2.0
"""Mixed check: the transfer bench's simulated trip time into the counter model (issue #7).

Run through `klt functional-verification sim/mixed-check/mixed_check.fv_request.json`;
`python3 sim/mixed-check/run_mixed_check.py` writes the record. Every routine that drives
`rtl/current_adc_ctrl.sv` is imported from the digital bench `tb/test_current_adc_ctrl.py`,
which is not modified.

Inputs, read from the sibling benches' `values.json`:

- `sim/transfer/values.json`: 225 units. `supply_v.viin_na` is the injected current (0.1, 1, 10,
  100, 1000 nA; 45 corners each), `values.t_trip_sim` the time `amp_out` crosses `v_trip`, and
  `supply_v.vr2sel` the range (0 = R1, 1 = R2). At 100 pA the run ends before the trip and
  `t_trip_sim` is null; `values.t_trip_pred_s` is used there and that reading is labelled
  extrapolated.
- `sim/floor/values.json`: 90 units with the floor bench's `reading`. Its resolution is 8 fA: a
  reading under it is "below floor", never a value.

Mapping from the transfer deck onto the controller: the deck holds `rst_sw` closed for 2 us
(`Vrstu` PWL 2u -> 2.01u) and its `.meas` times are absolute, so
`t_trip = t_trip_sim - 2.0 us`. The controller's `rst_sw` release is the clk that ends its
RESET phase, where `_start` returns; `comp_out` is raised `t_trip` after that clk (the deck has
no strobe, so the crossing time is all it gives) and `count` is read when `done` rises.
`T_count` is 500 ns on R1 and 50 ns on R2 at the nominal 20 MHz `clk`; the expected count is
`t_trip / T_count`.

The offset the run observes (`_model_count`) is derived from the RTL and checked at every unit:
a `comp_out` rising `tau` clk after the release is sampled at clk `ceil(tau)` and reaches the FSM
two clk later. R1 decides at the end of each 10-clk period, so
`count = ceil((ceil(tau) + 2) / 10)` and reads 0.2 to 1.3 counts above `t_trip / T_count`; R2
decides on every clk and `R2_HEADSTART = 3` releases the integrator 3 clk before the first count
clock, so `count = max(1, ceil(tau) - 1)` and reads 0 to 1 counts below it. `count - expected`
is recorded per unit, never assumed to be zero.

Readings reach the record as one `READING: {...}` log line per unit, which the runner parses.
Every value reading carries the count-derived current with the nominal capacitance (`C_R1` of
`sim/nominal_values.py`, 0.7702 pF; x10 on R2) and the corner's own trip swing
`vdd / 2 - vbias`. It is **uncalibrated** (no external reference current is involved) and is not
an accuracy figure. A below-floor reading carries no current at all.

Below floor: every injected transfer current is above the 8 fA floor, so the rule is exercised
by inputs the floor bench puts under its resolution, which cannot trip before the counter
saturates: zero input on both ranges, half the resolution, and the largest measured floor
reading. Their trip would come long after the 16.384 ms (R1) saturation window, so no trip is
driven and the run goes to `done` on overflow.

Negative control: with `MIXED_CHECK_CONTROL=trip_late_by_2_counts` (the control request) every
trip is fed 2 count clocks late while the model is unchanged, so each per-current test must fail.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import cocotb
from cocotb.triggers import Timer

from test_current_adc_ctrl import (
    COUNT_MAX,
    NOMINAL_PERIOD_PS,
    R1,
    R1_DIV,
    R2,
    SATURATION_CLOCKS,
    _PulseCounter,
    _clk10_bound,
    _clk_bound,
    _init_dut,
    _reading,
    _run_to_done,
    _run_to_overflow,
    _start,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from nominal_values import C_R1, C_R2  # noqa: E402

TRANSFER = json.loads((HERE.parent / "transfer" / "values.json").read_text())
FLOOR = json.loads((HERE.parent / "floor" / "values.json").read_text())

T_CLK_PS = NOMINAL_PERIOD_PS
T_COUNT_PS = {R1: R1_DIV * T_CLK_PS, R2: T_CLK_PS}
T_RELEASE_S = 2.0e-6
C_NOM_F = {R1: C_R1, R2: C_R2}
NOMINAL_SWING_V = 3.3 / 2 - 1.0
FLOOR_RES_A = 8e-15
CURRENTS_NA = (0.1, 1, 10, 100, 1000)
CONTROL = os.environ.get("MIXED_CHECK_CONTROL", "")
CONTROL_DELAY_COUNTS = 2
VALUE_READING = "value (uncalibrated)"
BELOW_FLOOR = "below floor"


def _range_code(unit: dict) -> int:
    return R2 if unit["supply_v"]["vr2sel"] else R1


def _range_name(range_code: int) -> str:
    return "R2" if range_code else "R1"


def _units_at(iin_na: float) -> list[dict]:
    return [u for u in TRANSFER if u["supply_v"]["viin_na"] == iin_na]


def _t_trip(unit: dict) -> tuple[int, str, bool]:
    """`t_trip` in whole ps from the `rst_sw` release, the transfer field it came from, and
    whether that field is the extrapolated prediction."""
    sim = unit["values"]["t_trip_sim"]
    if sim is not None:
        return round((sim - T_RELEASE_S) * 1e12), "t_trip_sim", False
    return round((unit["values"]["t_trip_pred_s"] - T_RELEASE_S) * 1e12), "t_trip_pred_s", True


def _expected_count(range_code: int, t_trip_ps: int) -> float:
    return t_trip_ps / T_COUNT_PS[range_code]


def _model_count(range_code: int, t_trip_ps: int) -> int:
    """The count the controller reports for `comp_out` rising `t_trip_ps` after the release."""
    tau = t_trip_ps / T_CLK_PS
    if range_code == R1:
        return math.ceil((math.ceil(tau) + 2) / R1_DIV)
    return max(1, math.ceil(tau) - 1)


def _control_delay_ps(range_code: int) -> int:
    if CONTROL == "trip_late_by_2_counts":
        return CONTROL_DELAY_COUNTS * T_COUNT_PS[range_code]
    return 0


def _bound_clk(dut, range_code: int, expected: float) -> int:
    """Clk cycles `_run_to_done` may wait, from the trip on, for a trip at `expected` counts."""
    if range_code == R1:
        return R1_DIV * (math.ceil(expected) + 2) + 8
    return math.ceil(expected) + int(dut.R2_HEADSTART.value) + 3 + 8


def _worst_floor() -> tuple[float, str]:
    """The largest measured floor reading (A) and the corner it was read at."""
    return max((abs(u["values"]["i_in_floor"]), u["corner_id"]) for u in FLOOR if u["reading"] != BELOW_FLOOR)


def _floor_at(unit: dict) -> dict:
    """The floor bench's clocks-running unit of a transfer unit's corner."""
    s = unit["supply_v"]
    match = [
        f for f in FLOOR
        if f["process"] == unit["process"] and f["temperature_c"] == unit["temperature_c"]
        and f["supply_v"]["vdd"] == s["vdd"] and f["supply_v"]["vclkhi"] > 0
    ]
    assert len(match) == 1, f"{len(match)} clocks-running floor units for {unit['corner_id']}"
    return match[0]


def _log_reading(dut, record: dict) -> None:
    dut._log.info("READING: " + json.dumps(record, sort_keys=True))


async def _convert_at_trip(dut, unit: dict, range_code: int) -> tuple:
    """One conversion whose `comp_out` rises at the unit's trip time after the release."""
    t_trip_ps, source, extrapolated = _t_trip(unit)
    await _start(dut, range_code)
    pulses = _PulseCounter(dut)
    pulses.start()
    await Timer(t_trip_ps + _control_delay_ps(range_code), "ps")
    dut.comp_out.value = 1
    dut.comp_outb.value = 0
    expected = _expected_count(range_code, t_trip_ps)
    run = await _run_to_done(dut, pulses, _bound_clk(dut, range_code, expected), T_CLK_PS, unit["corner_id"])
    return run, t_trip_ps, source, extrapolated, expected


async def _check_current(dut, iin_na: float) -> None:
    """Feed every corner of one injected current through the controller and record the reading."""
    await _init_dut(dut, clk_period_ps=T_CLK_PS)
    for unit in _units_at(iin_na):
        range_code = _range_code(unit)
        run, t_trip_ps, source, extrapolated, expected = await _convert_at_trip(dut, unit, range_code)
        out = run.out
        where = f"{unit['corner_id']} ({_range_name(range_code)}, {source})"
        model = _model_count(range_code, t_trip_ps)
        assert out.ovf == 0, f"ovf raised at {iin_na} nA {where}"
        assert (out.count, run.pulses) == (model, model), (
            f"count {out.count} (pulses {run.pulses}) for a trip {t_trip_ps} ps after the release {where}: "
            f"expected {expected:.3f}, model {model}")
        assert _reading(out) == out.count, where
        i_in_a = iin_na * 1e-9
        swing_v = unit["supply_v"]["vdd"] / 2 - unit["supply_v"]["vbias"]
        i_from_count_a = C_NOM_F[range_code] * swing_v / (out.count * T_COUNT_PS[range_code] * 1e-12)
        floor = _floor_at(unit)
        _log_reading(dut, {
            "kind": "transfer",
            "corner_id": unit["corner_id"],
            "range": _range_name(range_code),
            "i_in_a": i_in_a,
            "t_trip_source": source,
            "t_trip_extrapolated": extrapolated,
            "t_trip_s": t_trip_ps * 1e-12,
            "expected_count": expected,
            "count": out.count,
            "difference": out.count - expected,
            "ovf": out.ovf,
            "pulses": run.pulses,
            "i_from_count_a": i_from_count_a,
            "i_from_count_over_iin": i_from_count_a / i_in_a,
            "floor_a": floor["values"]["i_in_floor"],
            "floor_reading": floor["reading"],
            "reading": VALUE_READING,
        })


@cocotb.test()
async def test_inputs(dut) -> None:
    """The inputs are what the record claims: 5 currents x 45 corners with the simulated trip
    time absent only at 100 pA, each on the range the transfer README names and in range for the
    counter; 90 floor units whose `reading` follows the 8 fA resolution, all under the injected
    currents."""
    assert CONTROL in ("", "trip_late_by_2_counts"), f"unknown MIXED_CHECK_CONTROL {CONTROL!r}"
    assert sorted(u["supply_v"]["viin_na"] for u in TRANSFER) == sorted(i for i in CURRENTS_NA for _ in range(45))
    for iin_na in CURRENTS_NA:
        for unit in _units_at(iin_na):
            assert unit["status"] == "pass", unit["corner_id"]
            assert (unit["values"]["t_trip_sim"] is None) == (iin_na == 0.1), unit["corner_id"]
            range_code = _range_code(unit)
            assert range_code == (R1 if iin_na <= 10 else R2), unit["corner_id"]
            t_trip_ps, _, _ = _t_trip(unit)
            assert t_trip_ps > 0 and t_trip_ps % T_CLK_PS != 0, f"t_trip {t_trip_ps} ps {unit['corner_id']}"
            expected = _expected_count(range_code, t_trip_ps)
            assert 0 < expected <= COUNT_MAX, f"expected count {expected} {unit['corner_id']}"
            assert _model_count(range_code, t_trip_ps) <= COUNT_MAX, unit["corner_id"]
    assert len(FLOOR) == 90
    for unit in FLOOR:
        i = unit["values"]["i_in_floor"]
        assert unit["reading"] == (BELOW_FLOOR if abs(i) < FLOOR_RES_A else f"{i:.3e} A"), unit["corner_id"]
    worst_a, _ = _worst_floor()
    assert min(CURRENTS_NA) * 1e-9 > 100 * worst_a, "an injected current is within 100x the floor"


@cocotb.test()
async def test_count_from_trip_time_100pA(dut) -> None:
    """100 pA on R1: the trip time is the transfer bench's extrapolated one."""
    await _check_current(dut, 0.1)


@cocotb.test()
async def test_count_from_trip_time_1nA(dut) -> None:
    """1 nA on R1: the trip time is simulated."""
    await _check_current(dut, 1)


@cocotb.test()
async def test_count_from_trip_time_10nA(dut) -> None:
    """10 nA on R1: the trip time is simulated."""
    await _check_current(dut, 10)


@cocotb.test()
async def test_count_from_trip_time_100nA(dut) -> None:
    """100 nA on R2: the trip time is simulated."""
    await _check_current(dut, 100)


@cocotb.test()
async def test_count_from_trip_time_1uA(dut) -> None:
    """1 uA on R2: the trip time is simulated."""
    await _check_current(dut, 1000)


@cocotb.test()
async def test_below_floor_inputs(dut) -> None:
    """Zero input on both ranges, half the floor bench's resolution and the largest measured
    floor reading on R1 all saturate with `ovf` and read "below floor"; no current is derived
    from the saturated count."""
    await _init_dut(dut, clk_period_ps=T_CLK_PS)
    worst_a, worst_id = _worst_floor()
    cases = [
        ("zero input", R1, 0.0),
        ("half the floor bench resolution", R1, FLOOR_RES_A / 2),
        (f"the largest measured floor reading, {worst_id}", R1, worst_a),
        ("zero input", R2, 0.0),
    ]
    for label, range_code, i_in_a in cases:
        window_s = SATURATION_CLOCKS * T_COUNT_PS[range_code] * 1e-12
        t_trip_s = None if i_in_a == 0 else C_NOM_F[range_code] * NOMINAL_SWING_V / i_in_a
        assert t_trip_s is None or t_trip_s > window_s, f"{label}: trips at {t_trip_s} s, inside {window_s} s"
        await _start(dut, range_code)
        bound = _clk10_bound() if range_code == R1 else _clk_bound(dut)
        run = await _run_to_overflow(dut, bound, T_CLK_PS, label)
        out = run.out
        assert (out.done, out.ovf, out.count, out.busy) == (1, 1, COUNT_MAX, 0), f"{label}: {out}"
        assert run.pulses == SATURATION_CLOCKS, f"{label}: {run.pulses} count clocks"
        assert _reading(out) is None, f"{label}: an overflow reading must not be a value"
        _log_reading(dut, {
            "kind": "below_floor",
            "label": label,
            "range": _range_name(range_code),
            "i_in_a": i_in_a,
            "t_trip_s": t_trip_s,
            "saturation_window_s": window_s,
            "count": out.count,
            "ovf": out.ovf,
            "pulses": run.pulses,
            "i_from_count_a": None,
            "reading": BELOW_FLOOR,
        })
