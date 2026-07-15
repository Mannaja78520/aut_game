"""AUT HW 01 - the closed-loop air-conditioner model.

Everything here is plain first-order control theory, written out by hand so
there is no need for scipy/control. The exact analytic step response of a
first-order closed loop is used, so the curves are perfectly smooth.

Open loop (the room + AC):      G(s)    = K / (tau*s + 1)
Unity feedback (thermostat):    T_cl(s) = G / (1 + G) = K / (tau*s + 1 + K)

A step response of that closed loop is:

        y(t) = dc_gain * (1 - exp(-t / tc))

    dc_gain = K / (1 + K)          # fraction of the target actually reached
    tc      = tau / (1 + K)        # closed-loop time constant (how fast)

We then translate the abstract y(t) into a real temperature the customer
feels:  temperature(t) = ambient + y(t) * (setpoint - ambient).

Run separately:  python acsystem.py   -> prints a short numeric demo
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class ClosedLoop:
    """First-order closed loop built from a plant K / (tau*s + 1)."""
    K: float
    tau_min: float

    @property
    def dc_gain(self) -> float:
        """Fraction of the requested change the loop actually reaches (0..1)."""
        return self.K / (1.0 + self.K)

    @property
    def time_constant_min(self) -> float:
        """Closed-loop time constant in minutes (smaller = faster)."""
        return self.tau_min / (1.0 + self.K)

    @property
    def settling_time_min(self) -> float:
        """~98% settled = 4 time constants (a common engineering rule)."""
        return 4.0 * self.time_constant_min

    def step_fraction(self, t: np.ndarray) -> np.ndarray:
        """Unitless closed-loop step response y(t), starting at 0."""
        tc = self.time_constant_min
        return self.dc_gain * (1.0 - np.exp(-t / tc))

    def temperature(self, t: np.ndarray, ambient_c: float, setpoint_c: float) -> np.ndarray:
        """The real room temperature curve the customer would read on a thermometer."""
        change = self.step_fraction(t) * (setpoint_c - ambient_c)
        return ambient_c + change

    def final_temperature_c(self, ambient_c: float, setpoint_c: float) -> float:
        """The temperature the room settles at (may not equal the setpoint!)."""
        return ambient_c + self.dc_gain * (setpoint_c - ambient_c)

    def steady_state_error_c(self, ambient_c: float, setpoint_c: float) -> float:
        """How many degrees short of the setpoint the room stops (offset)."""
        return abs(setpoint_c - self.final_temperature_c(ambient_c, setpoint_c))


def time_axis(duration_min: float, samples: int) -> np.ndarray:
    """Even time grid in minutes."""
    return np.linspace(0.0, duration_min, samples)


if __name__ == "__main__":
    # Quick head-to-head demo: weak AC (K=1) vs strong AC (K=10), room 32 -> 24 C.
    ambient, setpoint, tau = 32.0, 24.0, 5.0
    print("Closed-loop AC demo   (room goes from 32 C toward a 24 C setpoint)")
    print("-" * 62)
    print(f"{'K':>4} | {'reaches %':>9} | {'time const':>11} | {'settles at':>11} | {'offset':>7}")
    print("-" * 62)
    for K in (1.0, 2.0, 5.0, 10.0):
        loop = ClosedLoop(K=K, tau_min=tau)
        print(f"{K:>4g} | {loop.dc_gain * 100:>8.1f}% | "
              f"{loop.time_constant_min:>8.2f} min | "
              f"{loop.final_temperature_c(ambient, setpoint):>8.2f} C | "
              f"{loop.steady_state_error_c(ambient, setpoint):>5.2f} C")
    print("-" * 62)
    print("Higher K  -> reaches closer to 24 C (smaller offset) AND settles faster.")
