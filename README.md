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
