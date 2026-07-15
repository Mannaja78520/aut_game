# AUT HW 01 — Answers (explained for a non-engineer)

Closed-loop air-conditioner temperature control.
Model: **G(s) = K / (tau·s + 1)** with a thermostat feeding the measured
temperature back (unity feedback).

Test case used in every graph: hot room **32 °C**, remote set to **24 °C**,
so the AC must remove an **8 °C** gap. Room time constant tau = **5 min**.

The two knobs, in plain words:

| Symbol | Engineer word | What it really means to a customer |
|--------|---------------|------------------------------------|
| **K**  | gain          | How **powerful / aggressive** the AC is |
| **tau**| time constant | How **heavy / slow** the room is (size, walls, people) |

---

## Q1 — Change K from 1 to 10. What happens?

**Two good things happen at once: the room cools faster, and it stops closer
to the target.**

| K  | Reaches % of target | Cooling speed (time const) | Settles at | Short of 24 °C by |
|----|--------------------|----------------------------|-----------|-------------------|
| 1  | 50 %  | 2.50 min | 28.0 °C | **4.0 °C** |
| 2  | 67 %  | 1.67 min | 26.7 °C | 2.7 °C |
| 5  | 83 %  | 0.83 min | 25.3 °C | 1.3 °C |
| 10 | 91 %  | 0.45 min | 24.7 °C | **0.7 °C** |

Why (the formulas behind the table):

- Where it settles = `K / (1 + K)` of the requested change.
  K=1 → 1/2 = 50 %. K=10 → 10/11 = 91 %.
- How fast = closed-loop time constant `tau / (1 + K)`.
  Bigger K → smaller number → faster.

**Plain-words takeaway:** a weak AC (K=1) is like a lazy worker — slow, and it
gives up 4 °C short of the goal. A strong AC (K=10) is quick and finishes
almost exactly on target. Note it never lands *perfectly* on 24 °C: a simple
proportional system always stops a little short (the "offset"). Bigger K just
makes that miss smaller.

*(See `output/fig_q1_K_sweep.png` and `output/fig_q1_compare.png`.)*

---

## Q2 — Increase tau by 2× or 3×. Slower or faster?

**Slower.** Nothing about the final temperature changes — only the time to get
there gets longer, in direct proportion.

| tau        | Time to (nearly) settle | Final temperature |
|------------|-------------------------|-------------------|
| ×1 (5 min) | ~10 min  | 28.0 °C |
| ×2 (10 min)| ~20 min  | 28.0 °C |
| ×3 (15 min)| ~30 min  | 28.0 °C |

(Here K is held at 1, so all three settle at 28.0 °C — the offset is set by K,
not tau.)

**Plain-words takeaway:** tau is the "weight" of the room. A big hall with
thick walls and a crowd of people (big tau) takes much longer to chill than a
tiny bedroom (small tau) — but it will reach the *same* end temperature, just
later. **Bigger tau = slower, not colder.**

*(See `output/fig_q2_tau_sweep.png`.)*

---

## Q3 — Why is this called a "closed loop"?

Because the output is wired **back** to the input, forming a closed ring:

```
setpoint → (compare) → controller K → AC + room → temperature
              ↑                                        |
              └─────────── thermostat sensor ──────────┘   (feedback)
```

The thermostat **measures the real temperature**, subtracts it from your
setpoint to get the **error**, and the AC works on that error. Every moment it
re-measures and re-corrects. Output loops back to the input → **closed loop**.

Contrast: an **open loop** (e.g. a fan on a plain timer) never measures the
room. It just runs for X minutes and hopes. No feedback, no self-correction —
if the room is still hot, it does not care.

**One-line answer:** it is closed because the system watches its own result and
corrects itself; the loop is "closed" by the feedback wire from sensor back to
the comparison.

---

## Mechanic's sales pitch — picking K for the customer's weather

Acting as the AC installer: **K is basically how strong a unit I fit.** I read
the customer's climate, then choose K so the room actually reaches a
comfortable temperature.

| I recommend | For weather like | Room settles near | The unit |
|-------------|------------------|-------------------|----------|
| **K = 1**  | cool / mild room, shade | 28.0 °C | small split, low BTU — cheapest |
| **K = 3**  | normal Thai room | 26.0 °C | standard split unit |
| **K = 6**  | hot, afternoon sun on the wall | 25.1 °C | high-BTU / inverter |
| **K = 10** | very hot — kitchen, west-facing, crowd | 24.7 °C | heavy-duty inverter |

**Pitch to the customer:** "If your room only gets warm, a small K=1 unit keeps
you fine and saves money. But your room bakes in the afternoon sun — a weak
unit would stall around 28 °C and you'd never feel cool. I'll fit a stronger
K=6–10 inverter so it pulls you right down to ~24–25 °C, and faster too. You
pay a bit more up front, but you actually hit the temperature you set — no more
'the AC runs all day and it's still hot.'"

*Rule of thumb: hotter weather → bigger K.* Match the AC power to how hard the
climate pushes back.

---

## The accounting-graduate version (no engineering needed)

Think of cooling the room like **closing a budget gap.**

- **The gap** = 32 °C now vs 24 °C target = 8 °C to "spend down."
- **K = how aggressively you cut.** A timid plan (K=1) closes only half the gap
  and stalls. An aggressive plan (K=10) closes ~91 % of it — you land almost on
  budget, and sooner.
- **tau = how sluggish the organisation is.** A big, slow department (big tau)
  takes many more months to reach the same result. Same destination, longer to
  get there.
- **Closed loop = monthly review.** You don't set a budget in January and look
  away. You check actuals vs plan every month (the sensor), see the variance
  (the error), and adjust (the controller). That feedback loop is exactly why
  the AC is a "closed-loop" system — it keeps measuring and correcting instead
  of blindly running.
- **The leftover offset** (why even K=10 stops at 24.7, not 24.0) is like a
  small permanent variance a purely proportional plan can never fully erase —
  you can shrink it with a bigger response, but not zero it without a smarter
  rule.
