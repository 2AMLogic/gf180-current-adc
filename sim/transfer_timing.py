# SPDX-License-Identifier: Apache-2.0
"""Map the transfer deck's absolute crossing time to a controller trip after reset release."""

import math

RESET_RELEASE_S = 2e-6  # Vrstu knee and measurement TD in transfer.spice
TRANSIENT_STOP_S = 1.2e-3  # TSTOP in both transfer requests


def trip_time_ps(unit: dict) -> tuple[int, str, bool]:
    """Return the release-relative time, source field and extrapolation flag."""
    values = unit["values"]
    crossing = values["t_trip_sim"]
    if crossing is not None:
        if not RESET_RELEASE_S < crossing <= TRANSIENT_STOP_S:
            raise ValueError(f"{unit['corner_id']}: t_trip_sim {crossing} s outside the measurement window")
        return round((crossing - RESET_RELEASE_S) * 1e12), "t_trip_sim", False

    predicted = values["t_trip_pred_s"]
    supply = unit["supply_v"]
    if not (supply["viin_na"] == 0.1 and supply["vr2sel"] == 0
            and math.isfinite(predicted) and predicted > TRANSIENT_STOP_S):
        raise ValueError(f"{unit['corner_id']}: missing t_trip_sim (absolute prediction {predicted} s). "
                         "Only 100 pA on R1 beyond the 1.2 ms transient can be extrapolated")
    return round((predicted - RESET_RELEASE_S) * 1e12), "t_trip_pred_s", True
