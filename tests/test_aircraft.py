import unittest

from flightsim.aircraft import Aircraft, ControlInput


class AircraftTests(unittest.TestCase):
    def test_throttle_increases_speed(self) -> None:
        aircraft = Aircraft()
        aircraft.update(0.05, ControlInput(throttle=1.0))
        self.assertGreater(aircraft.state.speed, 0.0)

    def test_aircraft_stays_on_runway_before_takeoff(self) -> None:
        aircraft = Aircraft()
        aircraft.update(0.05, ControlInput(throttle=1.0))
        self.assertFalse(aircraft.state.airborne)
        self.assertAlmostEqual(aircraft.state.y, 2.0)

    def test_takeoff_requires_airspeed_and_pitch(self) -> None:
        aircraft = Aircraft()
        aircraft.state.speed = 43.0
        aircraft.state.pitch = 7.0
        aircraft.update(0.05, ControlInput())
        self.assertTrue(aircraft.state.airborne)

    def test_reset_restores_initial_flight_state(self) -> None:
        aircraft = Aircraft()
        aircraft.state.crashed = True
        aircraft.state.speed = 90.0
        aircraft.reset()
        self.assertFalse(aircraft.state.crashed)
        self.assertEqual(aircraft.state.speed, 0.0)
        self.assertTrue(aircraft.state.gear_down)


if __name__ == "__main__":
    unittest.main()
