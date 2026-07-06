"""AUT GAME - the rat (player).

Rules implemented here:
  * the rat is not bigger than 16 x 16 cm -> it must fit inside one unit
  * the rat walks only 1 unit per computation time
  * moves are only forward / backward / left / right (no diagonal)
  * the rat does NOT know the maze. It only knows:
      - the walls of the cell it is standing in (seen while running)
      - the cheese smell: the straight-line distance in cm to the cheese,
        sensed THROUGH the walls (walls stop the rat, not the smell)
    Everything else it must learn by running: it follows the smell into
    unexplored openings, remembers where it has been, and walks back
    through its memory when it hits a dead end.
  * NO pre-computed route: every computation time it re-thinks with only
    the memory collected during the run so far.

Run separately (from the aut_game folder or from inside rat/):
    python rat/rat.py   -> small 8x8 demo, watch the rat explore
"""
import pathlib
import sys
import time
from collections import deque

# so this file can run separately from its own folder
_ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from config import RatConfig, StageConfig
from stage import Cell, Stage


class RatError(Exception):
    pass


class Rat:
    # heading vectors, y grows downward
    DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
    ARROW = {"N": "^", "E": ">", "S": "v", "W": "<"}

    def __init__(self, cfg: RatConfig | None = None, unit_cm: float = 16.0):
        self.cfg = cfg or RatConfig()
        if self.cfg.width_cm > unit_cm or self.cfg.height_cm > unit_cm:
            raise RatError(
                f"rat {self.cfg.width_cm:g} x {self.cfg.height_cm:g} cm is bigger "
                f"than one {unit_cm:g} cm unit - not allowed"
            )
        self.pos: Cell = (0, 0)
        self.heading = "E"
        self.steps = 0
        self.alive = True
        self.won = False
        self.last_action = "-"
        self.scent_cm: float = 0.0        # cheese smell: straight cm through walls
        self.thinking_time = 0.0          # pure thinking time actually used
        self.trail: list[Cell] = []
        # memory built ONLY while running:
        self.visited: set[Cell] = set()               # cells the rat stood in
        self.known_open: dict[Cell, tuple[Cell, ...]] = {}  # openings it has seen
        self.backtracks = 0               # times it had to walk back from a dead way

    # --------------------------------------------------------------- setup
    def place(self, cell: Cell) -> None:
        """Put the rat on the start point with an empty memory."""
        self.pos = cell
        self.trail = [cell]
        self.visited = set()
        self.known_open = {}

    def size_text(self) -> str:
        return f"{self.cfg.width_cm:g} x {self.cfg.height_cm:g} cm"

    # ------------------------------------------------------------- sensing
    def sense(self, stage: Stage, goal: Cell) -> None:
        """All the rat can perceive: this cell's walls + the cheese smell."""
        self.visited.add(self.pos)
        if self.pos not in self.known_open:
            self.known_open[self.pos] = tuple(stage.open_neighbors(self.pos))
        self.scent_cm = stage.straight_cm(self.pos, goal)

    # ------------------------------------------------------------ thinking
    def think(self, stage: Stage, goal: Cell) -> Cell | None:
        """Choose the next cell with ONLY run-time memory + the smell.

        Called every computation time inside the game loop. The rat never
        sees the whole maze, so it explores: newest opening that smells
        most like cheese first, walk back through memory when stuck.
        """
        t0 = time.perf_counter()
        self.sense(stage, goal)
        fresh = [n for n in self.known_open[self.pos] if n not in self.visited]
        if fresh:
            nxt = min(fresh, key=lambda c: stage.straight_cm(c, goal))
        else:
            nxt = self._backtrack_step()
            if nxt is not None:
                self.backtracks += 1
        self.thinking_time += time.perf_counter() - t0
        return nxt

    def _backtrack_step(self) -> Cell | None:
        """First step back through REMEMBERED cells toward the nearest one
        that still has an unexplored opening. Recomputed fresh every time -
        the rat keeps no plan, only its memory of visited cells."""
        prev: dict[Cell, Cell | None] = {self.pos: None}
        queue = deque([self.pos])
        target = None
        while queue:
            cur = queue.popleft()
            if cur != self.pos and any(n not in self.visited
                                       for n in self.known_open.get(cur, ())):
                target = cur
                break
            for n in self.known_open.get(cur, ()):
                if n in self.visited and n not in prev:
                    prev[n] = cur
                    queue.append(n)
        if target is None:
            return None  # nothing left to explore (cannot happen before the cheese)
        cell = target
        while prev[cell] is not self.pos and prev[cell] is not None:
            cell = prev[cell]
        return cell

    def _action_for(self, nxt: Cell) -> str:
        """Translate the next cell into forward/backward/left/right."""
        hx, hy = self.DIRS[self.heading]
        dx, dy = nxt[0] - self.pos[0], nxt[1] - self.pos[1]
        if (dx, dy) == (hx, hy):
            return "forward"
        if (dx, dy) == (-hx, -hy):
            return "backward"
        cross = hx * dy - hy * dx  # y-down coordinates: >0 means clockwise
        return "right" if cross > 0 else "left"

    # ------------------------------------------------------------- walking
    def step(self, stage: Stage, goal: Cell) -> str:
        """One computation time: think now, then walk exactly 1 unit."""
        for _ in range(self.cfg.units_per_tick):
            nxt = self.think(stage, goal)
            if nxt is None:
                return "stay"
            if not stage.is_open(self.pos, nxt):
                # memory only ever contains seen openings, but the rule stands:
                raise RatError(f"rat tried to walk through a wall {self.pos}->{nxt}")
            action = self._action_for(nxt)
            dx, dy = nxt[0] - self.pos[0], nxt[1] - self.pos[1]
            if action != "backward":  # walking backward keeps the facing
                self.heading = next(k for k, v in self.DIRS.items() if v == (dx, dy))
            self.pos = nxt
            self.steps += 1
            self.trail.append(nxt)
            self.last_action = action
        return self.last_action

    def pos_cm(self, unit_cm: float) -> tuple[float, float]:
        return self.pos[0] * unit_cm, self.pos[1] * unit_cm

    @property
    def explored(self) -> int:
        return len(self.visited)


if __name__ == "__main__":
    stage = Stage(StageConfig(width_units=8, height_units=8, seed=42))
    rat = Rat(RatConfig(), unit_cm=stage.cfg.unit_cm)
    rat.place(stage.start)
    rat.sense(stage, stage.finish)
    print(f"demo: 8 x 8 maze, rat {rat.size_text()} starts at {stage.start}, "
          f"cheese at {stage.finish}, smell {rat.scent_cm:.1f} cm away")
    tick = 0
    while rat.pos != stage.finish:
        tick += 1
        before = rat.pos
        action = rat.step(stage, stage.finish)
        if tick <= 10 or rat.pos == stage.finish:
            print(f"computation time {tick:>3}: {action:<8} {before} -> {rat.pos} "
                  f"heading {rat.heading} ({rat.ARROW[rat.heading]}), "
                  f"smell {rat.scent_cm:6.1f} cm")
        elif tick == 11:
            print("... exploring ...")
    optimal = len(stage.shortest_path(stage.start, stage.finish)) - 1
    print(f"cheese found in {rat.steps} steps (optimal route {optimal}), "
          f"explored {rat.explored} cells, walked back {rat.backtracks} times")
    print(stage.ascii_art(rat_pos=rat.pos, trail=set(rat.trail)))
