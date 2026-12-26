# SPDX-License-Identifier: Apache-2.0
"""Validate the analog evidence used to grade the two transfer bias endpoints."""

import json
import math
from collections import Counter, defaultdict

from gen_bench_requests import transfer_vbias

SPREAD = "ramp_v_per_s_process_spread"


def coordinates(unit):
    process = unit["process"]
    name = process["name"] if isinstance(process, dict) else process
    group = {"temperature_c": unit["temperature_c"]}
    group.update({f"supply_v.{key}": value for key, value in unit["supply_v"].items()})
    return name, tuple(sorted(group.items()))


def check_coverage(label, expected, actual):
    """Compare multisets so a duplicate cannot stand in for a missing operating point."""
    missing = expected - actual
    extra = actual - expected
    if missing or extra:
        raise ValueError(f"{label} coverage: {sum(missing.values())} missing (first: {next(iter(missing), None)}), "
                         f"{sum(extra.values())} unexpected or duplicate (first: {next(iter(extra), None)})")


def check_corners(corners, requested):
    check_coverage("transfer-vbias corner", Counter(map(coordinates, requested)), Counter(map(coordinates, corners)))
    for corner_id, n in Counter(c["corner_id"] for c in corners).items():
        if n != 1:
            raise ValueError(f"transfer-vbias duplicate corner_id: {corner_id}")


def check_report(report):
    if report["status"] not in ("pass", "pass_partial"):
        raise ValueError(f"transfer-vbias report status {report['status']}")
    request = transfer_vbias()
    corners = report["corners"]
    check_corners(corners, request["corners"]["units"])
    if (report["corner_count"], report["passed"], report["failed"], report["errored"], report["inconclusive"]) != (
            len(corners), len(corners), 0, 0, 0):
        raise ValueError("transfer-vbias report does not account for every requested corner as passed")

    # pass_partial is expected where a 100 pA trip lies beyond the transient.
    # The reducer checks that prediction with trip_time_ps. All other readings must pass.
    measurements = [m["name"] for m in request["measurements"] if "derive" not in m]
    slopes = defaultdict(dict)
    absent_trips = set()
    for index, corner in enumerate(corners):
        if corner["status"] != "pass":
            raise ValueError(f"{corner['corner_id']}: corner status {corner['status']}")
        by_name = {m["name"]: m for m in corner["measurements"]}
        for name in measurements:
            m = by_name[name]
            if name == "t_trip_sim" and m["status"] == "absent" and m["value"] is None:
                observation = json.dumps([index, corner["corner_id"], name], separators=(",", ":"))
                absent_trips.add(f"measurement:{observation}/observation")
                continue
            if m["status"] != "pass" or m["value"] is None or not math.isfinite(m["value"]):
                raise ValueError(f"{corner['corner_id']}: {name} has status {m['status']} and value {m['value']}")
        process, group = coordinates(corner)
        slopes[group][process] = by_name["ramp_v_per_s"]["value"]

    coverage = report["coverage"]
    if not coverage["known"] or coverage["unknown"] or coverage["unrecognized_limit_keys"]:
        raise ValueError("transfer-vbias report has unknown measurement or limit coverage")
    for skip in coverage["skipped"]:
        if skip["reason"] != "unavailable_measurement" or skip["id"] not in absent_trips:
            raise ValueError(f"transfer-vbias unexpected skipped check: {skip}")

    rule = next(m for m in request["measurements"] if m["name"] == SPREAD)
    check_spread(rule, report["measurements"], slopes)


def check_spread(rule, measurements, slopes):
    """Require the declared measurement, its per-group verdicts and the spread in the raw slopes."""
    results = [m for m in measurements if m["name"] == SPREAD]
    if len(results) != 1:
        raise ValueError(f"transfer-vbias requires one {SPREAD} result, found {len(results)}")
    result = results[0]
    if result["status"] != "pass":
        raise ValueError(f"{SPREAD} status {result['status']}")
    derive = result["derive"]
    if result["limits"] != rule["limits"] or any(derive.get(k) != v for k, v in rule["derive"].items()):
        raise ValueError(f"{SPREAD} definition or limits differ from the grid request")
    groups = derive["groups"]
    check_coverage(SPREAD, Counter(slopes.keys()), Counter(tuple(sorted(g["group"].items())) for g in groups))
    minimum = rule["limits"]["min"]
    reference = rule["derive"]["reference"]["process"]
    for g in groups:
        if g["status"] != "pass" or g["value"] is None or not math.isfinite(g["value"]) or g["value"] < minimum:
            raise ValueError(f"{SPREAD} {g['group_id']}: status {g['status']}, value {g['value']}, minimum {minimum}")
        values = slopes[tuple(sorted(g["group"].items()))]
        span = max(values.values()) - min(values.values())
        if values[reference] == 0 or span / abs(values[reference]) < minimum:
            raise ValueError(f"{SPREAD} {g['group_id']}: corner slopes do not meet the required spread {minimum}")
