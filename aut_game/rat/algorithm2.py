"""AUT GAME - RAT #2 "cheese-locator" - this file is ONLY this rat's algorithm.

THE BASE RAT (default): measured on 120 mazes it beat rat #1 in 106,
drew 14 and lost 0, about 10% fewer rounds - because its extra power
only ever skips provably useless work.

This file is fully self-contained: edit it freely, rat #1 lives in its
own file (rat/algorithm1.py) and is not affected by anything here. The
body, memory and the shared direction vocabulary live in rat/rat.py.
Full design story and benchmarks: rat/ALGORITHM.md. Rules: ../rule.md.

THE CONTRACT - a brain is a class with one method:

    def decide(self, memory, pos, heading, smell) -> str
    returns "forward" / "left" / "right" / "backward"  (or "stay")

WHAT MAKES RAT #2 SPECIAL (all rule-legal, rule.md notes 2 + 5):

  1. It works out WHERE the cheese is. The smell is an exact straight-
     line distance and the rat knows its own coordinates, so a few
     probes pin the cheese cell down by triangulation - pure thinking
     over data gathered while running. Even the unit length falls out
     of the algebra: no outside constants are assumed.

  2. It skips blind spots that cannot be the cheese. The example that
     inspired it: the rat visited a whole 5x5 block except its center
     (12,12); the smell says the cheese is ~180 cm away while (12,12)
     would be ~45 cm -> (12,12) is NOT the cheese, and since every
     neighbor is already visited it can lead nowhere new. Skipped
     entirely: no turn, no bump, no visit. Generalized by a small
     flood-fill (walls ignored - they only make the region smaller, so
     the check is always safe). The cheese cell itself can never be
     pruned and the safety-net pass disables all pruning, so the
     cheese is always reachable.

Otherwise it explores exactly like a legal rat must: greedy by smell,
walls known only by facing (two-sided memory), new-ground policy,
nearest-frontier backtracking, no stored plan, arena size unknown.

Pick this rat:  python main.py            (it is the default)
Run separately: python rat/algorithm2.py
"""
import pathlib
import sys

# so this file can run separately from its own folder
_ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from collections import deque

from rat.rat import (DIRS, OPEN, UNKNOWN, Cell, RatError, action_for,
                     neighbor)


class CheeseLocatorBrain:
    """Rat #2: the explorer plus cheese localization + blind-spot pruning.

    THE ALGORITHM, step by step:

      0a. LOCATE (once, on the first round): triangulate the cheese cell
          from four smell probes - see _locate().

      0b. PRUNING: the new-ground policy (skip UNKNOWN sides toward
          visited cells - a choice, not a knowledge claim), PLUS the
          blind-spot rule: skip a side opening into a small never-visited
          pocket that is sealed by visited cells and does not contain
          the cheese cell - see _pocket_without_cheese().
          Safety net: when nothing is left, all pruning is disabled.

      1. EXPLORE: among the remaining frontier directions of this cell,
         take the one whose next cell smells most of cheese; exact ties
         go to the smaller turn (forward < left/right < backward).

      2. BACKTRACK: BFS over remembered open passages to the NEAREST
         cells that still have a frontier; among equally-near ones walk
         toward the best-smelling one. First step only, recomputed every
         round - no stored plan.

      3. DONE: nothing left anywhere -> "stay" (cannot happen before the
         cheese is found).
    """

    name = "cheese-locator"   # rat #2

    # how expensive a relative action feels; used ONLY to break smell ties
    TURN_COST = {"forward": 0, "left": 1, "right": 1, "backward": 2}
    POCKET_CAP = 32           # bigger pockets are left to normal exploring

    def __init__(self):
        self.mode = "explore"      # "explore" / "backtrack" / "done" (for the HUD)
        self.new_ground_first = True
        self.cheese: Cell | None = None

    # ------------------------------------------------------- localization
    @staticmethod
    def _locate(smell) -> Cell:
        """Exact cheese cell from four smell probes (pure geometry).

        d(P)^2 = u^2 * ((cx-Px)^2 + (cy-Py)^2). Probing (0,0), (1,0),
        (2,0), (0,1) eliminates u as well - no assumed constants at all."""
        d00, d10, d20, d01 = (smell((0, 0)), smell((1, 0)),
                              smell((2, 0)), smell((0, 1)))
        u2 = (d00 * d00 - 2 * d10 * d10 + d20 * d20) / 2.0
        cx = (d00 * d00 - d10 * d10) / (2.0 * u2) + 0.5
        cy = (d00 * d00 - d01 * d01) / (2.0 * u2) + 0.5
        return (round(cx), round(cy))

    # ----------------------------------------------------- option pruning
    def _pocket_without_cheese(self, memory, n: Cell) -> bool:
        """True when `n` opens only into a small never-visited pocket that
        is sealed by visited cells and does not contain the cheese."""
        if self.cheese is None or n in memory.visited:
            return False
        seen = {n}
        queue = [n]
        while queue:
            cur = queue.pop()
            if cur == self.cheese:
                return False         # the pocket could hold the cheese
            for d in DIRS:
                nxt = neighbor(cur, d)
                if nxt not in memory.visited and nxt not in seen:
                    if len(seen) >= self.POCKET_CAP:
                        return False  # open/large region - don't judge it
                    seen.add(nxt)
                    queue.append(nxt)
        return True                  # enclosed and provably cheese-free

    def _options(self, memory, cell: Cell, new_ground_only: bool) -> list[str]:
        """Directions still worth trying from `cell` (steps 0a/0b)."""
        out = []
        for d in DIRS:
            n = neighbor(cell, d)
            state = memory.wall_state(cell, d)
            if state == OPEN and n not in memory.visited:
                pass                              # a known door to new ground
            elif state == UNKNOWN and not (new_ground_only
                                           and n in memory.visited):
                pass                              # never faced - worth a look
            else:
                continue
            if new_ground_only and self._pocket_without_cheese(memory, n):
                continue                          # blind spot, not the cheese
            out.append(d)
        return out

    # ------------------------------------------------------------ deciding
    def decide(self, memory, pos: Cell, heading: str, smell) -> str:
        if self.cheese is None:
            self.cheese = self._locate(smell)     # step 0a, once
        action = self._decide(memory, pos, heading, smell,
                              new_ground_only=self.new_ground_first)
        if action is None and self.new_ground_first:
            # safety net: retry with every pruning rule switched off
            action = self._decide(memory, pos, heading, smell,
                                  new_ground_only=False)
        if action is None:
            # -- step 3: DONE -----------------------------------------------
            self.mode = "done"
            return "stay"
        return action

    def _decide(self, memory, pos: Cell, heading: str,
                smell, new_ground_only: bool) -> str | None:
        # -- step 1: EXPLORE ------------------------------------------------
        frontier = self._options(memory, pos, new_ground_only)
        if frontier:
            self.mode = "explore"
            best = min(frontier, key=lambda d: (
                smell(neighbor(pos, d)),
                self.TURN_COST[action_for(heading, d)]))
            return action_for(heading, best)
        # -- step 2: BACKTRACK ---------------------------------------------
        back = self._first_step_back(memory, pos, smell, new_ground_only)
        if back is not None:
            self.mode = "backtrack"
            return action_for(heading, back)
        return None

    def _first_step_back(self, memory, pos: Cell,
                         smell, new_ground_only: bool) -> str | None:
        """BFS through remembered open passages between visited cells to the
        NEAREST cells that still have a frontier; when several are equally
        near, walk toward the one that smells most of cheese."""
        prev: dict[Cell, Cell | None] = {pos: None}
        depth = {pos: 0}
        queue = deque([pos])
        candidates: list[Cell] = []
        found_depth: int | None = None
        while queue:
            cur = queue.popleft()
            if found_depth is not None and depth[cur] > found_depth:
                break                          # deeper than the first hits
            if cur != pos and self._options(memory, cur, new_ground_only):
                candidates.append(cur)
                found_depth = depth[cur]
                continue
            for d in memory.known_open_dirs(cur):
                nxt = neighbor(cur, d)
                if nxt in memory.visited and nxt not in prev:
                    prev[nxt] = cur
                    depth[nxt] = depth[cur] + 1
                    queue.append(nxt)
        if not candidates:
            return None
        target = min(candidates, key=smell)    # nearest first, then best smell
        cell = target                          # walk the chain back to pos
        while prev[cell] is not pos:
            cell = prev[cell]
        for d in DIRS:                         # cell is adjacent to pos
            if neighbor(pos, d) == cell:
                return d
        raise RatError("backtrack produced a non-adjacent step")  # impossible


if __name__ == "__main__":
    # demo: rat #2 alone on an 8x8 maze
    from config import RatConfig, StageConfig
    from rat import Rat
    from stage import Stage

    stage = Stage(StageConfig(width_units=8, height_units=8, seed=42))
    rat = Rat(RatConfig(), unit_cm=stage.cfg.unit_cm, brain=CheeseLocatorBrain())
    rat.place(stage.start)
    print("rat #2 'cheese-locator' (E=open walked, X=bumped a wall):")
    while rat.pos != stage.finish:
        decision = rat.step(stage, stage.finish)
        mark = "X" if decision.endswith("(bump)") else "E"
        if rat.decisions <= 10:
            print(f"  round {rat.decisions:>2}: {decision:<16} [{mark}] "
                  f"mode={rat.brain.mode}")
        elif rat.decisions == 11:
            print("  ...")
    print(f"cheese pinned at {rat.brain.cheese}; found in {rat.decisions} "
          f"rounds ({rat.steps} walks + {rat.bumps} bumps)")
