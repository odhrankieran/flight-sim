"""Lightweight flight dynamics for the player aircraft."""

from dataclasses import dataclass
import math

from .terrain import is_on_runway, terrain_height


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class ControlInput:
    pitch: float = 0.0
    roll: float = 0.0
    throttle: float = 0.0


@dataclass
class FlightState:
    x: float = 0.0
    y: float = 2.0
    z: float = -900.0
    heading: float = 0.0
    pitch: float = 0.0
    bank: float = 0.0
    speed: float = 0.0
    throttle: float = 0.72
    vertical_speed: float = 0.0
    gear_down: bool = True
    airborne: bool = False
    landed: bool = False
    crashed: bool = False
    message: str = "Advance throttle to take off"


class Aircraft:
    """A simplified single-engine aircraft model using SI units."""

    def __init__(self) -> None:
        self.state = FlightState()

    def reset(self) -> None:
        self.state = FlightState()

    def update(self, dt: float, controls: ControlInput) -> None:
        if dt <= 0.0 or self.state.crashed or self.state.landed:
            return

        state = self.state
        dt = min(dt, 0.05)

        state.throttle = _clamp(state.throttle + controls.throttle * 0.45 * dt, 0.0, 1.0)
        state.pitch = _clamp(state.pitch + controls.pitch * 24.0 * dt, -25.0, 32.0)

        if controls.roll:
            state.bank = _clamp(state.bank + controls.roll * 48.0 * dt, -65.0, 65.0)
        else:
            return_rate = 13.0 * dt
            if abs(state.bank) <= return_rate:
                state.bank = 0.0
            else:
                state.bank -= math.copysign(return_rate, state.bank)

        if not state.airborne and not state.landed:
            state.heading = (state.heading + controls.roll * 20.0 * dt) % 360.0
        elif state.speed > 1.0:
            turn_rate = math.degrees(
                9.81 * math.tan(math.radians(state.bank)) / max(state.speed, 25.0)
            )
            state.heading = (state.heading + turn_rate * dt) % 360.0

        acceleration = 18.0 * state.throttle - 0.025 * state.speed - 0.001 * state.speed**2
        state.speed = _clamp(state.speed + acceleration * dt, 0.0, 145.0)

        heading = math.radians(state.heading)
        pitch = math.radians(state.pitch)
        horizontal_speed = state.speed * math.cos(pitch)
        state.x += math.sin(heading) * horizontal_speed * dt
        state.z += math.cos(heading) * horizontal_speed * dt

        if not state.airborne:
            state.y = terrain_height(state.x, state.z) + 2.0
            state.vertical_speed = 0.0
            state.message = "Rotate gently to take off" if state.speed >= 35.0 else "Advance throttle to take off"
            if is_on_runway(state.x, state.z) and state.speed >= 42.0 and state.pitch >= 6.0:
                state.airborne = True
                state.message = "Airborne — climb and stay above the terrain"
        else:
            lift = max(0.0, (state.speed / 58.0) ** 2 - 1.0) * 3.8
            state.vertical_speed = _clamp(
                state.speed * math.sin(pitch) * 0.48 + lift - 1.2,
                -24.0,
                24.0,
            )
            state.y += state.vertical_speed * dt
            ground = terrain_height(state.x, state.z)

            if state.y <= ground + 1.8:
                state.y = ground + 1.8
                state.airborne = False
                if (
                    is_on_runway(state.x, state.z)
                    and state.gear_down
                    and state.speed <= 92.0
                    and abs(state.vertical_speed) <= 5.0
                    and abs(state.bank) <= 22.0
                ):
                    state.landed = True
                    state.message = "Landing successful — press R to fly again"
                else:
                    state.crashed = True
                    state.message = "Crash — press R to restart"
