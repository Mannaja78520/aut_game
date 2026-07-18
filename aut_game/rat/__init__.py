"""AUT GAME rat package - the player lives in its own folder.

Rat, RatMemory     = body + memory + shared vocabulary   (rat/rat.py)
ExplorerBrain      = rat #1, its own file                (rat/algorithm1.py)
CheeseLocatorBrain = rat #2, its own file, the DEFAULT   (rat/algorithm2.py)
make_brain(name)   = build a rat by name ("explorer" / "cheese-locator")

Each rat's algorithm file is independent - edit one without touching the
other. See rat/ALGORITHM.md for the full explanation.
"""
from .rat import Rat, RatError, RatMemory, make_brain
from .algorithm1 import ExplorerBrain
from .algorithm2 import CheeseLocatorBrain

__all__ = ["CheeseLocatorBrain", "ExplorerBrain", "Rat", "RatError",
           "RatMemory", "make_brain"]
