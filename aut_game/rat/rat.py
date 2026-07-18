"""AUT GAME - the rat (player): memory and body.

The full algorithm explanation for external programmers is in
rat/ALGORITHM.md. Short version:

WHAT THE RAT CAN SENSE (it has NO map and NO lidar):
  * nose : cheese smell = straight-line distance in cm, through the walls
  * eye  : sees ONLY the wall segment it is FACING. To know whether a
           direction has a wall, the rat must first TURN to face it.

DECISION PER COMPUTATION TIME (returned by the brain):
  one of  "forward" / "left" / "right" / "backward"  - one cell at most.
  The body turns to that direction, looks, and:
      open ahead -> walks exactly 1 unit
      wall ahead -> BUMP: stays in place, the round is spent,
                    but the wall is now remembered forever (both sides).

THE CODE IS SPLIT IN CLEARLY SEPARATED PARTS:
  PART 1  RatMemory   - what the rat remembers            (THIS file)
  PART 2  the brains  - ONE FILE PER RAT, edit each one freely without
                        touching the other:
                          rat/algorithm1.py -> rat #1 "explorer"
                          rat/algorithm2.py -> rat #2 "cheese-locator"
  PART 3  Rat (body)  - sensors and movement              (THIS file).
                        The ONLY code that talks to the Stage, and only
                        through look() and the smell.

This file also owns the shared direction vocabulary (the language body
and brains speak) and the brain registry BRAIN_FILES below - add a
future rat by creating rat/algorithm3.py and registering it there.

Pick the rat: config.RatConfig.brain, or  python main.py --brain ...

Run separately (from the aut_game folder or from inside rat/):
    python rat/rat.py         -> small 8x8 demo, watch decisions + bumps
    python rat/algorithm1.py  -> the same maze run by rat #1 alone
    python rat/algorithm2.py  -> the same maze run by rat #2 alone
"""
import importlib
import pathlib
import sys
import time

# so this file can run separately from its own folder
_ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from config import RatConfig, StageConfig
from stage import Cell, Stage

__all__ = ["Rat", "RatMemory", "RatError", "make_brain"]


class RatError(Exception):
    pass


# ---------------------------------------------------------------------------
# Shared direction vocabulary (body and every brain speak the same words)
# ---------------------------------------------------------------------------
DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}  # y grows down
ARROW = {"N": "^", "E": ">", "S": "v", "W": "<"}
LEFT_OF = {"N": "W", "W": "S", "S": "E", "E": "N"}
RIGHT_OF = {"N": "E", "E": "S", "S": "W", "W": "N"}
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}

ACTIONS = ("forward", "left", "right", "backward")

# wall knowledge states
UNKNOWN, OPEN, WALL = "unknown", "open", "wall"


def neighbor(cell: Cell, direction: str) -> Cell:
    dx, dy = DIRS[direction]
    return (cell[0] + dx, cell[1] + dy)


def direction_of(heading: str, action: str) -> str:
    """Which absolute direction does this relative action point to?"""
    return {"forward": heading, "left": LEFT_OF[heading],
            "right": RIGHT_OF[heading], "backward": OPPOSITE[heading]}[action]


def action_for(heading: str, direction: str) -> str:
    """The relative action that would face this absolute direction."""
    if direction == heading:
        return "forward"
    if direction == OPPOSITE[heading]:
        return "backward"
    return "left" if direction == LEFT_OF[heading] else "right"


# ---------------------------------------------------------------------------
# Brain registry - one FILE per rat; add rat #3 here in the future
# ---------------------------------------------------------------------------
BRAIN_FILES = {
    "explorer": ("rat.algorithm1", "ExplorerBrain"),
    "cheese-locator": ("rat.algorithm2", "CheeseLocatorBrain"),
}


def make_brain(name: str):
    """Build a brain by name from its own algorithm file."""
    try:
        module_name, class_name = BRAIN_FILES[name]
    except KeyError:
        raise RatError(f"unknown brain {name!r} (available: "
                       f"{', '.join(BRAIN_FILES)})") from None
    return getattr(importlib.import_module(module_name), class_name)()


# ===========================================================================
# PART 1: MEMORY - what the rat remembers (nothing else exists for it)
# ===========================================================================
class RatMemory:
    """Everything the rat has learned by running.

    * walls   : {(cell, direction) -> OPEN or WALL}. Anything not stored is
                UNKNOWN - the rat has simply never faced that way from there.
                When a wall fact is learned it is stored from both sides.
    * visited : the cells the rat has stood in.
    """

    def __init__(self):
        self.walls: dict[tuple[Cell, str], str] = {}
        self.visited: set[Cell] = set()

    # ------------------------------------------------------------ learning
    def mark_visited(self, cell: Cell) -> None:
        self.visited.add(cell)

    def learn_wall(self, cell: Cell, direction: str, is_open: bool,
                   other_side: Cell | None) -> None:
        state = OPEN if is_open else WALL
        self.walls[(cell, direction)] = state
        if other_side is not None:            # the same fact seen from the far side
            self.walls[(other_side, OPPOSITE[direction])] = state

    # ------------------------------------------------------------ querying
    def wall_state(self, cell: Cell, direction: str) -> str:
        return self.walls.get((cell, direction), UNKNOWN)

    def known_open_dirs(self, cell: Cell) -> list[str]:
        return [d for d in DIRS if self.wall_state(cell, d) == OPEN]

    def frontier_dirs(self, cell: Cell) -> list[str]:
        """Directions still worth trying from this cell:
        UNKNOWN (never faced it) or OPEN into a cell not visited yet."""
        out = []
        for d in DIRS:
            state = self.wall_state(cell, d)
            if state == UNKNOWN:
                out.append(d)
            elif state == OPEN and neighbor(cell, d) not in self.visited:
                out.append(d)
        return out


# ===========================================================================
# PART 3: BODY - sensors and movement (the only part that touches the Stage)
# ===========================================================================
class Rat:
    """The physical rat: 16 x 16 cm, one eye pointing straight ahead.

    One computation time = step():
        1. sense   - stand in the cell (mark visited) + smell the cheese
        2. decide  - ask the brain (rat/algorithm1.py or rat/algorithm2.py):
                     forward / left / right / backward
        3. turn    - rotate to face that direction (the eye turns with it)
        4. look    - NOW the facing wall becomes visible -> store in memory
        5. walk 1 unit if open, or BUMP (stay, count it) if it is a wall
    """
    DIRS = DIRS      # exposed for the renderers
    ARROW = ARROW

    def __init__(self, cfg: RatConfig | None = None, unit_cm: float = 16.0,
                 brain=None):
        self.cfg = cfg or RatConfig()
        if self.cfg.width_cm > unit_cm or self.cfg.height_cm > unit_cm:
            raise RatError(
                f"rat {self.cfg.width_cm:g} x {self.cfg.height_cm:g} cm is bigger "
                f"than one {unit_cm:g} cm unit - not allowed"
            )
        self.brain = brain or make_brain(self.cfg.brain)
        self.memory = RatMemory()
        self.pos: Cell = (0, 0)
        self.heading = "E"
        self.steps = 0            # cells actually walked (1 unit each)
        self.bumps = 0            # decisions that hit a wall (no move)
        self.decisions = 0        # steps + bumps = computation times used
        self.backtracks = 0       # walked steps in backtrack mode
        self.alive = True
        self.won = False
        self.last_action = "-"
        self.scent_cm = 0.0
        self.thinking_time = 0.0
        self.trail: list[Cell] = []

    # --------------------------------------------------------------- setup
    def place(self, cell: Cell) -> None:
        """Put the rat on the start point with an empty memory."""
        self.pos = cell
        self.trail = [cell]
        self.memory = RatMemory()

    def size_text(self) -> str:
        return f"{self.cfg.width_cm:g} x {self.cfg.height_cm:g} cm"

    # ------------------------------------------------------------- sensors
    def sense(self, stage: Stage, goal: Cell) -> None:
        """Nose only: standing here + the cheese smell. No walls yet!"""
        self.memory.mark_visited(self.pos)
        self.scent_cm = stage.straight_cm(self.pos, goal)

    def look(self, stage: Stage) -> bool:
        """Eye only: is the way OPEN straight ahead? (facing direction only)"""
        ahead = neighbor(self.pos, self.heading)
        return stage.in_bounds(ahead) and stage.is_open(self.pos, ahead)

    # ------------------------------------------------------------- walking
    def step(self, stage: Stage, goal: Cell) -> str:
        """One computation time. Returns the decision that was executed."""
        for _ in range(self.cfg.units_per_tick):
            self.sense(stage, goal)

            t0 = time.perf_counter()
            smell = lambda cell: stage.straight_cm(cell, goal)  # nose geometry
            action = self.brain.decide(self.memory, self.pos, self.heading, smell)
            self.thinking_time += time.perf_counter() - t0

            if action == "stay":
                self.last_action = "stay"
                return self.last_action
            if action not in ACTIONS:
                raise RatError(f"brain returned illegal decision {action!r}")
            self.decisions += 1

            self.heading = direction_of(self.heading, action)   # 3. turn
            ahead = neighbor(self.pos, self.heading)
            is_open = self.look(stage)                          # 4. look
            self.memory.learn_wall(self.pos, self.heading, is_open,
                                   ahead if stage.in_bounds(ahead) else None)

            if is_open:                                         # 5. walk ...
                if self.brain.mode == "backtrack":
                    self.backtracks += 1
                self.pos = ahead
                self.steps += 1
                self.trail.append(ahead)
                self.last_action = action
            else:                                               # ... or bump
                self.bumps += 1
                self.last_action = f"{action} (bump)"
        return self.last_action

    def pos_cm(self, unit_cm: float) -> tuple[float, float]:
        return self.pos[0] * unit_cm, self.pos[1] * unit_cm

    @property
    def explored(self) -> int:
        return len(self.memory.visited)


if __name__ == "__main__":
    stage = Stage(StageConfig(width_units=8, height_units=8, seed=42))
    rat = Rat(RatConfig(), unit_cm=stage.cfg.unit_cm)
    rat.place(stage.start)
    rat.sense(stage, stage.finish)
    print(f"demo: 8 x 8 maze, rat {rat.size_text()} "
          f"(brain: {rat.brain.name}) starts at {stage.start}, "
          f"cheese at {stage.finish}, smell {rat.scent_cm:.1f} cm away")
    print("the rat has no lidar: it must TURN to a direction to see that wall")
    while rat.pos != stage.finish:
        before = rat.pos
        decision = rat.step(stage, stage.finish)
        if rat.decisions <= 14 or rat.pos == stage.finish:
            outcome = "stays" if before == rat.pos else f"-> {rat.pos}"
            print(f"round {rat.decisions:>3}: decision={decision:<16} "
                  f"faces {rat.heading} ({ARROW[rat.heading]}) {outcome}, "
                  f"smell {rat.scent_cm:6.1f} cm")
        elif rat.decisions == 15:
            print("... exploring ...")
    optimal = len(stage.shortest_path(stage.start, stage.finish)) - 1
    print(f"cheese found: {rat.decisions} computation times = "
          f"{rat.steps} walks + {rat.bumps} bumps "
          f"(optimal walk {optimal}), explored {rat.explored} cells, "
          f"{rat.backtracks} walk-back steps")
    print(stage.ascii_art(rat_pos=rat.pos, trail=set(rat.trail)))
