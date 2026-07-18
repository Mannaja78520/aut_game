"""AUT GAME - RAT #1 "explorer" - this file is ONLY this rat's algorithm.

Edit this file freely: rat #2 lives in its own file (rat/algorithm2.py)
and is not affected by anything here. The body, memory and the shared
direction vocabulary live in rat/rat.py. Full design story and
benchmarks: rat/ALGORITHM.md. Rules and legality: ../rule.md.

THE CONTRACT - a brain is a class with one method:

    def decide(self, memory, pos, heading, smell) -> str

    memory  : RatMemory - wall facts learned by facing + visited cells
    pos     : (x, y) the rat's cell
    heading : "N" / "E" / "S" / "W" - where the rat faces
    smell   : function cell -> cheese smell in cm (straight line,
              through walls; pure geometry from the nose)
    returns : "forward" / "left" / "right" / "backward"  (or "stay")

The body executes the decision and enforces the physics: illegal strings
raise, walls can never be walked through, one cell per computation time.

Pick this rat:  python main.py --brain explorer
Run separately: python rat/algorithm1.py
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


class ExplorerBrain:
    """Rat #1: fully rule-legal greedy explorer.

    Walls become known only by facing them, the arena size is unknown
    (the rat can spawn anywhere), no plan is stored.

    THE ALGORITHM, step by step:

      0. NEW-GROUND POLICY (always on, fully legal): skip an UNKNOWN
         side that points at an already-visited cell. Trying it can
         never reveal a new cell - a wall costs a bump, an opening
         only re-enters known ground - so the rat CHOOSES not to
         look. No knowledge is claimed (the side stays UNKNOWN in
         memory), and rule R9 only limits knowing, not choosing.
         Safety net: if nothing can reveal new ground, those sides
         are then really faced.

      1. EXPLORE. List this cell's frontier directions =
             UNKNOWN  (never faced -> maybe a corridor, maybe a wall)
           + OPEN into a cell not visited yet (a known door to new ground).
         If the list is not empty: pick the direction whose next cell
         smells most of cheese - the CLOSER direction always goes first.
         Only on an exact smell tie the smaller turn wins (forward, then
         left/right, then backward); there is no fixed compass order.
         Facing it is how the rat finds out: walk through, or bump + learn.

      2. BACKTRACK. No frontier here: every direction is a known wall,
         a known door to already-visited ground, or exhausted. Do a BFS
         over REMEMBERED open passages (visited cells only) to the NEAREST
         cells that still have a frontier; among equally-near ones walk
         toward the best-smelling one. Return the first step of that
         remembered path. Recomputed every round - no stored plan.

      3. DONE. No frontier anywhere in memory: return "stay"
         (cannot happen before the cheese is found: the maze is connected).

    Termination: every round either (a) learns a new wall fact, (b) enters
    a never-visited cell, or (c) walks one step of a shortest remembered
    path toward a cell where (a)/(b) is possible. All three are finite.
    """

    name = "explorer"   # rat #1

    # how expensive a relative action feels; used ONLY to break smell ties
    TURN_COST = {"forward": 0, "left": 1, "right": 1, "backward": 2}

    def __init__(self):
        self.mode = "explore"      # "explore" / "backtrack" / "done" (for the HUD)
        self.new_ground_first = True

    # ----------------------------------------------------- option pruning
    def _options(self, memory, cell: Cell, new_ground_only: bool) -> list[str]:
        """Directions still worth trying from `cell` (see step 0)."""
        out = []
        for d in DIRS:
            n = neighbor(cell, d)
            state = memory.wall_state(cell, d)
            if state == OPEN and n not in memory.visited:
                out.append(d)
            elif state == UNKNOWN and not (new_ground_only
                                           and n in memory.visited):
                out.append(d)
        return out

    def decide(self, memory, pos: Cell, heading: str, smell) -> str:
        action = self._decide(memory, pos, heading, smell,
                              new_ground_only=self.new_ground_first)
        if action is None and self.new_ground_first:
            # safety net: nothing can reveal new ground (possible only on
            # exotic hand-made maps) -> now really look at the skipped sides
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
        near, walk toward the one that smells most of cheese. Returns the
        direction of the FIRST step of that remembered path."""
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
    # demo: rat #1 alone on an 8x8 maze
    from config import RatConfig, StageConfig
    from rat import Rat
    from stage import Stage

    stage = Stage(StageConfig(width_units=8, height_units=8, seed=42))
    rat = Rat(RatConfig(), unit_cm=stage.cfg.unit_cm, brain=ExplorerBrain())
    rat.place(stage.start)
    print("rat #1 'explorer' (E=open walked, X=bumped a wall):")
    while rat.pos != stage.finish:
        decision = rat.step(stage, stage.finish)
        mark = "X" if decision.endswith("(bump)") else "E"
        if rat.decisions <= 10:
            print(f"  round {rat.decisions:>2}: {decision:<16} [{mark}] "
                  f"mode={rat.brain.mode}")
        elif rat.decisions == 11:
            print("  ...")
    print(f"cheese found in {rat.decisions} rounds "
          f"({rat.steps} walks + {rat.bumps} bumps)")
