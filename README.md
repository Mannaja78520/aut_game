# 271401 — Automation Homework

Coursework for **271401**. Each piece of homework lives in its own folder and
runs on its own. Same house style throughout: every setting sits in a
`config.py` as dataclasses, and every file can be run standalone.

```
271401_pee_aut_homework/
├── aut_game/     HW — "Rat Maze": a rat with no map smells its way to the cheese
└── aut_HW_01/    HW 01 — closed-loop air-conditioner temperature control
```

## Requirements

- Python 3.10+
- `aut_game`: standard library + `tkinter` (bundled with Python) for the window
- `aut_HW_01`: `numpy`, `matplotlib` (no scipy needed)

---

## aut_game — Rat Maze

A rat wakes at the start of a 30×30 maze with **no map**. It only smells the
cheese (straight-line distance, through walls) and sees the walls of its
current cell. Every computation step it thinks and walks one unit; more than
3 minutes and it dies. It genuinely explores — runs into dead ends, turns
around, remembers.

```
cd aut_game
python main.py                    # game window with buttons
python main.py --renderer ascii   # console mode
```

Full details in [`aut_game/README.md`](aut_game/README.md).

---

## aut_HW_01 — Air-Conditioner Temperature Control (closed loop)

A Python simulation of an AC that controls room temperature with a thermostat
(a **closed loop**). Plant transfer function:

```
G(s) = K / (tau*s + 1)
```

Step-response graphs answer three questions:

1. **Change K from 1 → 10** — the room cools faster *and* stops closer to the
   setpoint (offset shrinks 4.0 °C → 0.7 °C).
2. **Increase tau 2× / 3×** — slower, not colder: same final temperature, but
   2×/3× longer to reach it.
3. **Why "closed loop"** — the thermostat measures the real temperature and
   feeds it back to keep correcting; output loops to input.

It also includes a mechanic's sales angle (pick K for the weather) and a
one-page presentation explained for a non-engineer.

```
cd aut_HW_01
python main.py            # config + answer table + all PNG graphs
python main.py --show     # same, and also opens the graphs on screen
```

Full write-up and answers in [`aut_HW_01/README.md`](aut_HW_01/README.md) and
[`aut_HW_01/ANSWERS.md`](aut_HW_01/ANSWERS.md); the slide to present is
`aut_HW_01/output/fig_one_pager.png`.

---

## aut_HW_04_detour_steering — Detour Steer

The professor's task: **make at least one algorithm that does not exist yet.**
The robot is `mor_luam`: one motor either steers the wheel (counter-clockwise only) or
drives forward, never both. The Direct baseline steers straight at the goal, so a
goal 10° to the right costs a 350° turn, and so does a small overshoot. The firmware supports both Direct and Detour.

**Detour Steer** (one algorithm): drive on, steer less, come back. The best steer
angle has a closed form, `β* = 360° − arccos(k − 1)` with `k = (d·ω/v)·|sin φ|`,
so planning is O(1). Four theorems (proved in the README, checked by brute force)
show it is optimal and safe to re-plan after every move. When the detour does not
pay, it does exactly what the firmware does now.

Nobody knows in advance whether the wheel stops a little past or a little short;
the robot only reads the real angle after it stops, and the planner never needs
the error. Compared with the current method on 5000 random goals it is never
slower on any goal, for every stop error tried, and up to 18.3 % faster when the
wheel tends to stop past its target. No prior art was found for this method
(search on 2026-10-01).

```
cd aut_HW_04_detour_steering
python detour_steer.py         # proofs checked + benchmark + PNG
python sim_detour_steer.py     # window: the two robots race to the same goals
python sim_detour_only.py      # window: Detour Steer alone, with what the planner is thinking
python detour_steer.py --comparison # current robot model: total 2 m / 7 legs
python test_current_robot.py   # CCW geometry and agreement with the web model
```

Full details in [`aut_HW_04_detour_steering/README.md`](aut_HW_04_detour_steering/README.md);
pseudo-code in `algorithm/DETOUR_STEERING/` (PDF, TeX, HTML).

The GUI uses the measured planning profile 0.03 m/s and 35 degrees/s. Both GUIs include a 2 m / 7-leg example. Its ideal predictions are Direct 137.82 s / 2.00 m and Detour 110.52 s / 2.17 m, with four detours. These are model results; the historical real three-round measurements remain unchanged. The 0.25 m/s benchmark is a separate theoretical reference.
