# AUT GAME - integral (one single file)

`aut_game` now holds two folders:

| folder            | what it is                                                       |
|-------------------|------------------------------------------------------------------|
| `before_integral/`| the game BEFORE the integration: the multi-file version - `main.py`, `config.py`, `game.py`, `graphics.py`, `stage/`, `rat/algorithm1.py` (rat #1), `rat/algorithm2.py` (rat #2) |
| `integral/`       | the integration. **`micromouse_integral.py`** is the deliverable: one file, runs the whole program - maze, display, rat and algorithm. **`micromouse_original.py`** next to it is the handed-out file, untouched, byte-for-byte, so the two can be diffed side by side (`README.md` and `promt.md` are notes, not code) |

The prompt-log hook (`.claude/hooks/log_prompt.py`) now writes here:
`integral/promt.md` keeps the log of the integration work, and the older
log stays in `before_integral/promt.md`.

See the difference with one command:

```
git diff --no-index micromouse_original.py micromouse_integral.py
```

## WHICH ALGORITHM RUNS? - one, and only one

`integral/micromouse_integral.py` contains **one** algorithm: the **rat #2
"cheese-locator"** port (rat #2 = rat #1 "explorer" + cheese
localization + blind-spot pruning), with a chase planner added for this
simulator's sensors. There is no second brain in the file and no switch
between algorithms - the only other option in the menu is Random Walk,
which is the original baseline, not an algorithm.

Every step calls exactly this chain (`control_function`, line 511):

```
control_function(distance_to_cheese, was_collision)      line 511
  |
  |-- _update_memory(was_collision)      line 257   where am I, where are the walls
  |-- _observe(distance_to_cheese)       line 268   which cells can still be the cheese
  \-- _auto_key()                        line 460   which key to press
        |-- _chase_key()                 line 319   BFS to the cheese / to the suspects   <- 98% of moves
        \-- _explore_key()               line 413   rat #1/#2 greedy explore + backtrack  <- 2%, fallback only
```

**Names like "rat #2 without chase" or "explore blind (no cheese
localization)" in the tables below are NOT other algorithms and NOT
other maps.** They are test-only copies of this same class with one
feature switched off, used to measure what that feature is worth. They
live in the scratchpad benchmark scripts and never ship in
`micromouse_integral.py`. Every maze always has exactly one cheese - the
simulator guarantees it (`generate_valid_maze`); "without cheese
localization" means *the brain does not work out which cell the cheese
is in*, not that the cheese is missing.

Every changed line is inside `class StudentMouseAlgorithm`. The simulator
(`MazeSimulator30x30`) and the `__main__` block are byte-for-byte the
original ones.

## Play

```
cd integral
python micromouse_integral.py
```

Two questions are asked:

```
เลือกโหมดควบคุม:            1 = Manual (you press W/A/S/D)
                            2 = no human hands
เลือกสมองของหนู:            1 = Auto Algorithm "cheese-locator"  <- the port
                            2 = Random Walk (the old baseline)
```

The rat walks with **W / A / S / D only** - in every mode. The auto brain
picks a key and pushes it through the same `_map_key_to_action()` the
human keyboard uses, so no mode can move in a way a player could not.
Audited over 2100 mazes / 312 551 decisions: 0 actions that did not come
from a w/a/s/d key, 0 actions outside `UP/DOWN/LEFT/RIGHT`.

| key | action  |
|-----|---------|
| W   | UP      |
| A   | LEFT    |
| S   | DOWN    |
| D   | RIGHT   |
| q   | quit    |

## What was integrated - piece by piece

`before_integral/rat/algorithm2.py` (rat #2 "cheese-locator", which is
rat #1 "explorer" plus two powers) ported to the sensors this file
offers. The old game gave the brain a smell reading for *any* cell plus a
wall it could face; `micromouse_integral.py` gives only two numbers per step:

* `distance_to_cheese` - Manhattan distance to the cheese, in cm
* `was_collision` - did the previous step hit a wall?

| piece of the old brain | in the integrated file | note |
|------------------------|------------------------|------|
| two-sided wall memory (`RatMemory`) | `_learn_wall`, `_wall_state` | a bump replaces "turn and look" |
| dead reckoning (own coordinates) | `_update_memory`, `self.pos` | rebuilt from *which key was sent* + `was_collision`; verified against the simulator on 301 mazes, 0 mismatches |
| `_locate()` - triangulate the cheese cell | `_observe` + `_ring` + `_fold_sample` | **rewritten, not copied**: the old algebra solves a *straight-line* distance; here the reading is *Manhattan*, so the cheese lies on a diamond ring and the rings from different cells are intersected instead. Same idea, correct maths for this sensor. The cell size in cm is still derived from the data, not hard-coded |
| `smell(cell)` for any cell | `_smell` | exact once the cheese is pinned, otherwise the mean distance to the surviving suspects |
| STEP 1 EXPLORE - greedy, closest smell first | `_explore_key` | tie-break is "keep walking the same way" instead of "smallest turn": this simulator has no heading, so there is no turn to be small |
| STEP 2 BACKTRACK - BFS to the nearest frontier | `_backtrack_key` | ported as is |
| STEP 0b new-ground policy | `_options(new_ground_only=True)` | ported as is |
| blind-spot pruning (`_pocket_without_cheese`, cap 32) | `_pocket_without_cheese` | ported as is |
| safety net (retry with all pruning off) | second `_explore_key(False)` call | ported as is |
| STEP 3 `"stay"` | - | this simulator has no "stay" action; the brain must return a direction, so the last resort is a random key (never reached in 301 mazes) |
| - | `_chase_key` / `_bfs_first_step` | **new**: BFS to the nearest suspect (or to the pinned cheese) treating never-seen cells as walkable, replanned every step. Needed because the neighbour smell cannot be sensed here, and measured as the piece that wins (see below) |

## Tournament - 301 mazes, identical fields for every brain

Each variant is the shipped class with one feature switched off, so the
numbers describe the code that actually ships. Limit 1500 steps, shortest
possible route: 47.2 steps on average.

| brain | solved | mean | median | worst | bumps | vs shortest |
|-------|--------|------|--------|-------|-------|-------------|
| **shipped** (locate + pocket + chase) | **301/301** | **141.2** | 117 | 557 | 42.3 | 2.92x |
| shipped without blind-spot pruning | 301/301 | 141.2 | 117 | 557 | 42.3 | 2.92x |
| shipped without new-ground policy | 301/301 | 141.2 | 117 | 557 | 42.3 | 2.92x |
| rat #2 port without the chase planner | 301/301 | 284.9 | 201 | 1167 | 109.0 | 6.20x |
| rat #1 port "explorer" | 301/301 | 301.8 | 205 | 1321 | 121.4 | 6.59x |
| rat #1 port without the new-ground policy | 299/301 | 244.1 | 185 | 1242 | 94.7 | 5.12x |
| explore blind (no cheese localization) | 301/301 | 626.0 | 567 | 1458 | 255.6 | 13.77x |
| naive greedy hill-climb | 4/301 | - | - | - | - | - |
| ORACLE A* (cheese handed over at step 0 - illegal) | 301/301 | 137.1 | 111 | 549 | 40.3 | 2.82x |
| random walk | 4/301 | - | - | - | - | - |

Head-to-head against the shipped brain (fewer steps wins):

```
vs rat #2 without chase   250 W /  48 L /   3 D
vs rat #1 "explorer"      252 W /  46 L /   3 D
vs explore blind          296 W /   5 L /   0 D
vs naive greedy           300 W /   1 L /   0 D
vs ORACLE A*               55 W / 226 L /  20 D
vs random walk            301 W /   0 L /   0 D
```

What the numbers say:

* the port is **2.1x faster than the rat #1 "explorer" port** and 2.0x
  faster than the rat #2 port without the chase planner - so yes, it
  improved, and the improvement is the chase planner;
* it is **only 3% behind an illegal oracle** that is told where the
  cheese is before it starts - localization is therefore almost free,
  and what is left to win is wall knowledge, not cheese knowledge;
* blind-spot pruning and the new-ground policy are **structurally inert
  here** (301 draws, identical step counts): with the chase planner on,
  the explorer path runs in only 1.8% of all decisions and the backtrack
  path in 0%. They are kept as the fallback for a maze that seals the
  suspects off behind known walls;
* `rule.md` measured an A*-style planner as *inert* in the old game.
  That was a **perfect** maze, where unknown ground is mostly wall, so
  assuming it walkable misleads. This simulator rolls 38% random walls
  with loops and open rooms, where the free-space assumption is a good
  model - the same idea that was worth nothing there is worth 2x here.

### The chase planner is right HERE, and wrong in the old game

Measured, not assumed: the planner was bolted onto rat #2 inside
`before_integral`'s own engine and run on 60 perfect mazes (30x30):

| | shortest possible | rat #2 as it ships | rat #2 + chase planner |
|---|---|---|---|
| original game, perfect maze | 299.5 | **520.9** | 1051.6 (**+102%**) |
| this simulator, 38% random walls | 47.2 | 284.9 | **141.2 (-50%)** |

Head-to-head in the old game: chase loses **1 W / 59 L**. In this
simulator it wins **250 W / 48 L**.

Why the same idea flips sign: a perfect maze has exactly one route
between any two cells and no loops, so "assume the unseen is walkable"
makes the planner believe in shortcuts that almost never exist - it
walks at them, bumps, replans, and pays for it every round. This
simulator fills cells independently at 38% wall with loops and open
rooms, so ~62% of every unseen cell really is walkable and a planned
route mostly holds.

So this is not a universally better rat. It is the correct rat for
`micromouse_integral.py`; in `before_integral`'s maze, rat #2 as it ships is
still the champion and should stay that way.

Reproduce: `compare.py` / `verify.py` were run from the scratchpad; the
runner replays `MazeSimulator30x30`'s physics exactly (same distance
formula, same collision test, same 1500-step limit) without printing.

## Is this as good as it gets? - the last lever, swept

With the cheese localized, one design choice is left: how expensive a
never-seen cell is assumed to be while planning. The shipped brain calls
it free (cost 1, the free-space assumption). Higher cost = prefer proven
corridors, fewer bumps, longer routes. 151 mazes, same fields for every
setting:

| unknown-cell cost | mean steps | median | worst | bumps | vs shipped |
|-------------------|-----------|--------|-------|-------|------------|
| 0.80 (seek unknown) | 145.4 | 122 | 712 | 44.8 | 50 W / 82 L |
| **1.00 = SHIPPED** | **134.0** | 116 | 465 | 40.1 | - |
| 1.20 | 138.6 | 116 | 481 | 40.0 | 69 W / 70 L |
| 1.50 | 138.4 | 116 | 433 | 39.7 | 72 W / 68 L |
| 2.00 | 137.2 | 113 | 472 | 39.0 | 69 W / 70 L |
| 3.00 | 141.7 | 116 | 490 | 39.4 | 61 W / 82 L |
| adaptive, wall probability learned from own bumps | 134.8 | 113 | 476 | 38.4 | 67 W / 69 L |

The curve is flat and its minimum sits exactly where the brain already
is. Careful settings do buy fewer bumps (38.4 vs 40.1) but pay for each
avoided bump with a detour step, so the total never improves - the same
conclusion `rule.md` reached for weighted planners in the old game.

Two independent bounds say the brain is close to done:

* **localization**: the illegal oracle that is handed the cheese cell at
  step 0 finishes only 3% sooner, so every possible improvement to the
  triangulation is worth at most 3%;
* **planning**: the sweep above is minimized at the shipped setting.

What remains is the gap to a full-map A* (47.3 steps, 2.8x). That gap is
not an algorithm weakness - it is the price of R9: a rat with no lidar
has to spend rounds bumping to learn where the walls are. Closing it
would need either a sensor the rules do not grant, or knowledge of how
the maze is generated (38% random walls, `MAZE_SEED`), which R8 forbids.

## Rule check (`before_integral/rule.md`)

| rule | how the integrated brain keeps it |
|------|-----------------------------------|
| R2 one unit per computation time | one key per `control_function` call; the simulator moves 0 or 1 cell |
| R5 / R10 only the 4 moves | returns `UP/DOWN/LEFT/RIGHT` only, and every one of them comes out of `_map_key_to_action(w/a/s/d)` - audited, 0 exceptions |
| R6 thinks inside the run, not before | `__init__` only zeroes the memory; every BFS/decision runs inside `control_function`, recomputed from scratch each round, no stored plan |
| R7 smell in cm through walls, never walk through a wall | the reading is used as given; walls are enforced by the simulator |
| R8 the way is learned only by running | the class never touches `MazeSimulator30x30`, `self.maze`, `MAZE_SEED`, files or globals - grep it: the only inputs are the two arguments |
| R9 no lidar - a wall becomes known only by facing it | `_learn_wall` is called from exactly one place, `_update_memory`, driven by `was_collision`. Nothing else writes wall knowledge; the arena size is never assumed (the border is learned by bumping, like any wall) |
| R11 closest smell first, no fixed compass order | `_explore_key` sorts by smell first; the key order only breaks exact ties, after "keep going straight" |
| note 2 - triangulating the cheese is legal | the localization is pure thinking over readings taken while running; it creates no wall knowledge |
| note 5 - choosing not to look is legal | the new-ground policy and the blind-spot pruning only *decline* tries; the side stays UNKNOWN in memory, and the safety net faces it if nothing else is left |

The BFS bounding box in `_bfs_first_step` is a search cut-off, not a
knowledge claim: it never marks a cell as wall, and it is retried with
margins up to 48 cells - larger than the whole field - before the brain
falls back to exploring.

## Large run: 2100 mazes, every decision audited

Seeds 1-2100, the shipped brain only, 312 551 decisions:

| | |
|---|---|
| solved | **2100 / 2100** |
| maps that contained a cheese | 2100 / 2100 (the simulator always places one) |
| mean steps | 148.8 |
| median steps | 129 |
| p95 steps | 313 |
| worst run | 605 steps (limit is 1500) |
| mean bumps | 44.5 |
| shortest possible | 47.9 mean -> the brain runs 3.03x that |
| cheese cell pinned before arriving | 1974 / 2100 runs, typically by step 66 |
| runs that hit the 1500-step limit | none |

Audit counters over all 312 551 decisions - every one of them zero:

| check | count |
|-------|-------|
| action outside `UP/DOWN/LEFT/RIGHT` | 0 |
| action that did not come from a `w/a/s/d` key | 0 |
| brain position disagreeing with the simulator (dead reckoning) | 0 |
| wrong cheese cell pinned | 0 |
| maze modified by the brain (md5 before/after) | 0 |
