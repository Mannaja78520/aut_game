"""AUT HW 01 - configuration.

Closed-loop temperature control of an air conditioner.

The whole homework is driven from this one file, exactly like the aut_game
project: every number lives here as a dataclass so the model can be
re-configured (different room, different AC power, different weather) without
touching the simulation code.

Model
-----
Plant (the room + AC seen from the outside):

        G(s) = K / (tau*s + 1)

    K   = how strong the AC pushes the temperature (gain)
    tau = how slow the room reacts (thermal sluggishness, "time constant")

With a thermostat measuring the real temperature and feeding it back
(unity feedback), the closed loop becomes another first-order system:

        T_cl(s) = G / (1 + G) = K / (tau*s + 1 + K)

    steady-state fraction reached = K / (1 + K)
    closed-loop time constant     = tau / (1 + K)

Run separately:  python config.py   -> prints the active configuration
"""
from dataclasses import dataclass, field


@dataclass
class PlantConfig:
    """The room + air conditioner (the thing we control)."""
    K: float = 1.0            # gain: how strongly the AC acts (1 = weak ... 10 = strong)
    tau_min: float = 5.0      # time constant in MINUTES: how slow the room reacts


@dataclass
class RoomConfig:
    """The temperatures the customer actually feels (degrees Celsius)."""
    ambient_c: float = 32.0   # temperature before the AC is switched on (hot day)
    setpoint_c: float = 24.0  # temperature the customer asks for on the remote


@dataclass
class SweepConfig:
    """The experiments the homework asks for."""
    # Question 1: change the AC power K from 1 to 10
    k_values: tuple[float, ...] = (1.0, 2.0, 5.0, 10.0)
    k_compare: tuple[float, float] = (1.0, 10.0)   # the head-to-head 1 vs 10
    # Question 2: make the room 2x and 3x more sluggish
    tau_multipliers: tuple[float, ...] = (1.0, 2.0, 3.0)


@dataclass
class SimConfig:
    """Simulation window."""
    duration_min: float = 30.0    # how many minutes to simulate
    samples: int = 600            # points on the time axis (smooth curves)


@dataclass
class HWConfig:
    plant: PlantConfig = field(default_factory=PlantConfig)
    room: RoomConfig = field(default_factory=RoomConfig)
    sweep: SweepConfig = field(default_factory=SweepConfig)
    sim: SimConfig = field(default_factory=SimConfig)
    output_dir: str = "output"    # where the PNG graphs are written


def describe(cfg: HWConfig) -> str:
    p, r, s, sim = cfg.plant, cfg.room, cfg.sweep, cfg.sim
    gap = r.ambient_c - r.setpoint_c
    lines = [
        "AUT HW 01 - configuration",
        "-------------------------",
        "Plant : G(s) = K / (tau*s + 1)",
        f"        K   = {p.K:g}   (AC strength)",
        f"        tau = {p.tau_min:g} min   (room sluggishness)",
        f"Room  : ambient = {r.ambient_c:g} C, setpoint = {r.setpoint_c:g} C",
        f"        the AC must remove a {gap:g} C gap",
        f"Sweep : K values      = {', '.join(f'{k:g}' for k in s.k_values)}",
        f"        K compare     = {s.k_compare[0]:g} vs {s.k_compare[1]:g}",
        f"        tau multiples = {', '.join(f'{m:g}x' for m in s.tau_multipliers)}",
        f"Sim   : {sim.duration_min:g} min, {sim.samples} samples",
        f"Output: PNG graphs -> {cfg.output_dir}/",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(describe(HWConfig()))
