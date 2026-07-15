# AUT HW 01 — Closed-Loop Air-Conditioner Temperature Control

A Python simulation of an air conditioner that controls room temperature with
a thermostat (a **closed loop**). The plant (room + AC) is a first-order
transfer function:

```
G(s) = K / (tau*s + 1)
```

With the thermostat feeding the measured temperature back, the closed loop is

```
T_cl(s) = G / (1 + G) = K / (tau*s + 1 + K)
```

and its step response is drawn as **room temperature vs time** graphs.

Same project setting as `aut_game`: every number lives in `config.py` as
dataclasses, and each file also runs on its own.

## Run

```
python main.py            # everything: config + numbers + all PNG graphs
python main.py --show     # same, and also pops the graphs up on screen
```

or one piece at a time:

| command                  | what it shows |
|--------------------------|---------------|
| `python config.py`       | the active configuration (K, tau, room, sweeps) |
| `python acsystem.py`     | a numeric demo: weak (K=1) vs strong (K=10) AC |
| `python plots.py`        | writes every PNG into `output/` |
| `python plots.py --show` | writes the PNGs **and** opens each figure on screen |
| `python main.py`         | config + answer table + all graphs |

`--show` opens the figures in windows (matplotlib GUI). PNGs are always
written to `output/` either way; close the windows to end the program.

## What it answers

1. **Change K from 1 → 10:** the room cools **faster** *and* stops **closer**
   to the setpoint (offset shrinks 4.0 °C → 0.7 °C).
2. **Increase tau 2× / 3×:** the room is **slower** to cool, same final
   temperature. Bigger tau = slower, not colder.
3. **Why "closed loop":** the thermostat measures the real temperature and
   feeds it back to correct itself — output loops to input.

Full write-up (with the mechanic's sales pitch and an accounting-graduate
explanation) is in **`ANSWERS.md`**.

## Output (written to `output/`)

| file                    | shows |
|-------------------------|-------|
| `fig_workflow.png`      | the closed-loop block diagram (the "workflow") |
| `fig_q1_K_sweep.png`    | step response for K = 1, 2, 5, 10 |
| `fig_q1_compare.png`    | K = 1 vs K = 10 head-to-head |
| `fig_q2_tau_sweep.png`  | room made 2× / 3× more sluggish |
| `fig_one_pager.png`       | **the technical A4 page** (workflow + Q1/Q2 graphs) |
| `fig_one_pager.pdf/.svg`  | same page for Canva (PDF free plan, SVG = Canva Pro) |
| `fig_one_pager_sales.png` | **the sales A4 page** — for a buyer / accountant, not an engineer |
| `fig_one_pager_sales.pdf/.svg` | same sales page for Canva |

Two one-page layouts, same numbers:

- **`fig_one_pager.png`** — the *engineering* view: the feedback block diagram,
  the Q1 (K sweep) and Q2 (tau sweep) step-response graphs, plus the answers.
- **`fig_one_pager_sales.png`** — the *money* view for a non-engineer: "your room
  is 32 °C, you want 24 °C, that's an 8 °C gap", a bar chart of how much of that
  goal each unit reaches, an options table (best-for / reaches / time / cost),
  and a plain-money takeaway. No transfer function, no curves.

### Editing a one-page in Canva

Both pages are also written as **PDF** and **SVG** with the text kept as real
text (not outlined), so they stay editable:

1. Canva → **Create a design** → **Upload** → pick the `.pdf` you want
   (`fig_one_pager.pdf` or `fig_one_pager_sales.pdf`).
2. Canva imports it as an editable page — click any text to change it, move the
   boxes, recolour, etc.

(SVG import needs Canva Pro; the PDF route works on the free plan. On the
technical page the two Q1/Q2 charts import as images, not editable text.)

## Folder structure

```
aut_HW_01/
|- config.py     every setting (Plant K/tau, Room temps, Sweeps, Sim) as dataclasses
|- acsystem.py   the closed-loop first-order model + exact step response math
|- plots.py      builds every graph, the block diagram, and the 1-page A4
|- main.py       entry point -> prints numbers + writes all PNGs
|- ANSWERS.md    the 3 questions answered, mechanic pitch, non-engineer version
|- README.md     this file
\- output/       generated PNG graphs
```

## Reconfigure

All knobs are in `config.py`. Example — simulate a bigger, hotter room with a
stronger AC:

```python
from config import HWConfig
from plots import generate_all

cfg = HWConfig()
cfg.plant.K = 8            # stronger unit
cfg.plant.tau_min = 12     # heavier / slower room
cfg.room.ambient_c = 38    # very hot day
generate_all(cfg)          # re-draw every graph
```

## Requirements

Python 3.10+, `numpy`, `matplotlib`. No scipy needed — the first-order step
response is written out analytically in `acsystem.py`.
