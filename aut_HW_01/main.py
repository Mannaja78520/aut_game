"""AUT HW 01 - entry point.

Runs the whole homework in one shot:
    1. prints the active configuration
    2. prints the closed-loop numbers for K = 1..10
    3. writes every PNG graph into output/

    python main.py           # write the PNG graphs
    python main.py --show    # write the PNGs AND open them on screen
"""
import argparse

from acsystem import ClosedLoop
from config import HWConfig, describe
from plots import generate_all


def print_answers(cfg: HWConfig) -> None:
    r = cfg.room
    print()
    print("Numbers behind the answers")
    print("-" * 62)
    print(f"{'K':>4} | {'reaches %':>9} | {'time const':>11} | {'settles at':>11} | {'offset':>7}")
    print("-" * 62)
    for K in cfg.sweep.k_values:
        loop = ClosedLoop(K=K, tau_min=cfg.plant.tau_min)
        print(f"{K:>4g} | {loop.dc_gain * 100:>8.1f}% | "
              f"{loop.time_constant_min:>8.2f} min | "
              f"{loop.final_temperature_c(r.ambient_c, r.setpoint_c):>8.2f} C | "
              f"{loop.steady_state_error_c(r.ambient_c, r.setpoint_c):>5.2f} C")
    print("-" * 62)


def main(show: bool = False) -> None:
    cfg = HWConfig()
    print(describe(cfg))
    print_answers(cfg)
    print()
    print("Graphs")
    print("-" * 62)
    for path in generate_all(cfg, show=show):
        print("wrote", path)
    print("-" * 62)
    if show:
        print("Figures opened on screen. Close the windows to finish.")
    print("Done. Open the output/ folder and fig_one_pager.png to present.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the AUT HW 01 simulation.")
    parser.add_argument("--show", action="store_true",
                        help="also open every figure on screen (not only save PNGs)")
    args = parser.parse_args()
    main(show=args.show)
