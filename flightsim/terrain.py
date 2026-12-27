"""Deterministic terrain and runway geometry."""

import math

from .config import RUNWAY_END_Z, RUNWAY_HALF_WIDTH, RUNWAY_START_Z


def is_on_runway(x: float, z: float) -> bool:
    return (
        abs(x) <= RUNWAY_HALF_WIDTH
        and RUNWAY_START_Z <= z <= RUNWAY_END_Z
    )


def terrain_height(x: float, z: float) -> float:
    """Return ground elevation in meters, with a level runway and rolling hills."""
    hills = (
        26.0 * math.sin(x * 0.0017) * math.cos(z * 0.0011)
        + 14.0 * math.sin((x + z) * 0.0031)
        + 8.0 * math.cos((x - z) * 0.0043)
    )
    hills = max(0.0, hills + 8.0)

    if is_on_runway(x, z):
        return 0.0

    # Blend the runway edges into the surrounding terrain rather than making a cliff.
    distance_x = max(abs(x) - RUNWAY_HALF_WIDTH, 0.0)
    distance_z = max(RUNWAY_START_Z - z, z - RUNWAY_END_Z, 0.0)
    fade = min(1.0, max(distance_x, distance_z) / 280.0)
    return hills * fade
