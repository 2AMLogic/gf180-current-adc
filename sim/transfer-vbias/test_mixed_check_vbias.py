# SPDX-License-Identifier: Apache-2.0
"""Mixed check at the `vbias` ends (issue #69): `values.json` of this directory (the transfer
deck at `vbias` 0.9 V and 1.1 V) into the counter model `rtl/current_adc_ctrl.sv`.

Run through `klt functional-verification sim/transfer-vbias/mixed_check.fv_request.json`;
`python3 sim/transfer-vbias/run_mixed_check_vbias.py` writes the record. The mapping from the
deck onto the controller, the count model and the negative-control switch are those of
`sim/mixed-check/test_mixed_check.py`, imported unmodified (its tests are not collected here).

Differences from the 1.0 V mixed check:

- A unit whose trip falls after the 32,768-clock window is not a bench failure. It must saturate
  (`ovf` = 1, `count` = 32,767, no count-derived current) and is recorded as such.
- No floor has been measured at 0.9 V or 1.1 V (the floor grid is at 1.0 V only). No floor
  reading is attached to any unit, and no current is recorded for any unit: readings are counts.
- `test_late_trip_saturates` drives a trip later than the window on each range and requires
  saturation, next to a trip just inside the window that must not saturate.
"""

from __future__ import annotations

import json
from pathlib import Path

import cocotb
from cocotb.triggers import Timer

import test_mixed_check as mc
from test_current_adc_ctrl import (
    COUNT_MAX,
    R1,
    R2,
    SATURATION_CLOCKS,
    _PulseCounter,
    _clk10_bound,
    _clk_bound,
    _hold,
    _init_dut,
    _reading,
    _run_to_done,
    _start,
)

HERE = Path(__file__).resolve().parent
UNITS = json.loads((HERE / "values.json").read_text())

# (injected current nA, range) -> units: 100 pA, 1 nA, 10 nA on R1; 10 nA, 100 nA, 1 uA on R2.
POINTS = ((0.1, R1), (1, R1), (10, R1), (10, R2), (100, R2), (1000, R2))
VBIAS = (0.9, 1.1)
UNITS_PER_POINT = 90  # 5 process x 3 temperatures x 3 supplies x 2 vbias
NO_FLOOR = "no floor reading at this vbias (the floor grid is at 1.0 V only)"


def _units_at(iin_na: float, range_code: int) -> list[dict]:
    return [u for u in UNITS if u["supply_v"]["viin_na"] == iin_na and mc._range_code(u) == range_code]


def _current_from_count(range_code: int, swing_v: float, out) -> float | None:
    """The (uncalibrated) current a finished conversion stands for, `None` on overflow."""
    count = _reading(out)
    return None if count is None else mc.C_NOM_F[range_code] * swing_v / (count * mc.T_COUNT_PS[range_code] * 1e-12)


async def _raise_comp_after(dut, delay_ps: int) -> None:
    await Timer(delay_ps, "ps")
    dut.comp_out.value = 1
    dut.comp_outb.value = 0


async def _convert(dut, range_code: int, t_trip_ps: int, where: str):
    """One conversion with `comp_out` rising `t_trip_ps` after the release, whether that is inside
    the saturation window or after it. Returns the run and the (possibly still pending) trip."""
    await _start(dut, range_code)
    pulses = _PulseCounter(dut)
    pulses.start()
    trip = cocotb.start_soon(_raise_comp_after(dut, t_trip_ps))
    bound = _clk10_bound() if range_code == R1 else _clk_bound(dut)
    run = await _run_to_done(dut, pulses, bound, mc.T_CLK_PS, where)
    return run, trip


async def _checked_conversion(dut, range_code: int, t_trip_ps: int, where: str):
    model = mc._model_count(range_code, t_trip_ps)
    want = (1, COUNT_MAX, SATURATION_CLOCKS) if model > COUNT_MAX else (0, model, model)
    run, trip = await _convert(dut, range_code, t_trip_ps + mc._control_delay_ps(range_code), where)
    if not trip.done():
        trip.cancel()
    out = run.out
    assert (out.ovf, out.count, run.pulses) == want, (
        f"count {out.count} (ovf {out.ovf}, pulses {run.pulses}) for {where}, model {model}")
    return run


async def _check_point(dut, iin_na: float, range_code: int) -> None:
    await _init_dut(dut, clk_period_ps=mc.T_CLK_PS)
    # Exercise the same comparison in both runs at a known trip with room for the +2 control.
    # A grid reading may already be at the counter limit, where a delay cannot add two counts.
    reference_ps = 10 * mc.T_COUNT_PS[range_code] + mc.T_CLK_PS // 2
    await _checked_conversion(dut, range_code, reference_ps, "delay-control reference")
    for unit in _units_at(iin_na, range_code):
        t_trip_ps, source, extrapolated = mc.trip_time_ps(unit)
        where = f"{unit['corner_id']} ({mc._range_name(range_code)}, {source})"
        run = await _checked_conversion(dut, range_code, t_trip_ps, where)
        out = run.out
        expected = mc._expected_count(range_code, t_trip_ps)
        mc._log_reading(dut, {
            "kind": "transfer",
            "corner_id": unit["corner_id"],
            "range": mc._range_name(range_code),
            "iin_na": iin_na,
            "vbias_v": unit["supply_v"]["vbias"],
            "vdd_v": unit["supply_v"]["vdd"],
            "t_trip_source": source,
            "t_trip_extrapolated": extrapolated,
            "t_trip_s": t_trip_ps * 1e-12,
            "expected_count": expected,
            "count": out.count,
            "difference": out.count - expected,
            "ovf": out.ovf,
            "pulses": run.pulses,
            "floor_reading": NO_FLOOR,
            "reading": "saturated (ovf), no value" if out.ovf else "count",
        })


@cocotb.test()
async def test_inputs(dut) -> None:
    """540 units: each of the six (current, range) points at 45 corners x 2 `vbias`, every unit
    converged, with a trip time after the release."""
    assert mc.CONTROL in ("", "trip_late_by_2_counts"), f"unknown MIXED_CHECK_CONTROL {mc.CONTROL!r}"
    assert len(UNITS) == len(POINTS) * UNITS_PER_POINT, len(UNITS)
    assert len({u["corner_id"] for u in UNITS}) == len(UNITS)
    for iin_na, range_code in POINTS:
        units = _units_at(iin_na, range_code)
        for vb in VBIAS:
            assert sum(u["supply_v"]["vbias"] == vb for u in units) == UNITS_PER_POINT // 2, (iin_na, range_code, vb)
        for unit in units:
            assert unit["status"] == "pass", unit["corner_id"]
            t_trip_ps, _, _ = mc.trip_time_ps(unit)
            assert t_trip_ps > 0 and t_trip_ps % mc.T_CLK_PS != 0, f"t_trip {t_trip_ps} ps {unit['corner_id']}"


@cocotb.test()
async def test_count_R1_100pA(dut) -> None:
    await _check_point(dut, 0.1, R1)


@cocotb.test()
async def test_count_R1_1nA(dut) -> None:
    await _check_point(dut, 1, R1)


@cocotb.test()
async def test_count_R1_10nA(dut) -> None:
    await _check_point(dut, 10, R1)


@cocotb.test()
async def test_count_R2_10nA(dut) -> None:
    await _check_point(dut, 10, R2)


@cocotb.test()
async def test_count_R2_100nA(dut) -> None:
    await _check_point(dut, 100, R2)


@cocotb.test()
async def test_count_R2_1uA(dut) -> None:
    await _check_point(dut, 1000, R2)


@cocotb.test()
async def test_late_trip_saturates(dut) -> None:
    """Negative control of the saturation path. A trip just inside the window reads as a count
    with a current; a trip driven after the 32,768th count clock reads `ovf` = 1, count 32,767 and
    no count-derived current, and stays so when the late `comp_out` arrives."""
    await _init_dut(dut, clk_period_ps=mc.T_CLK_PS)
    swing_v = 3.3 / 2 - 0.9
    for range_code in (R1, R2):
        for label, counts, late in (("inside", COUNT_MAX - 2, False), ("late", SATURATION_CLOCKS + 10, True)):
            where = f"{label} trip on {mc._range_name(range_code)}"
            t_trip_ps = counts * mc.T_COUNT_PS[range_code] - 7_000
            run, trip = await _convert(dut, range_code, t_trip_ps, where)
            out = run.out
            current = _current_from_count(range_code, swing_v, out)
            if late:
                assert (out.done, out.ovf, out.count) == (1, 1, COUNT_MAX), f"{where}: {out}"
                assert run.pulses == SATURATION_CLOCKS, f"{where}: {run.pulses} count clocks"
                assert current is None and _reading(out) is None, f"{where}: a value from an overflow"
                assert not trip.done(), f"{where}: the trip was not later than the window"
                await trip
                await _hold(dut, out, 32, where)
            else:
                model = mc._model_count(range_code, t_trip_ps)
                assert (out.ovf, out.count, run.pulses) == (0, model, model), f"{where}: {out}, model {model}"
                assert current is not None, where
            mc._log_reading(dut, {
                "kind": "window",
                "label": label,
                "range": mc._range_name(range_code),
                "t_trip_s": t_trip_ps * 1e-12,
                "count": out.count,
                "ovf": out.ovf,
                "pulses": run.pulses,
                "has_count_derived_current": current is not None,
            })
