"""Board geometry for Barsis.

The board is a cross made of four arms around a central "kitchen". Each arm
is 3 lanes wide and 8 cells long, so the track has 4 * 3 * 8 = 96 cells.

The geometry follows the board diagram on the Jawaker rules page
(https://blog.jawaker.com/en/barsis-rules/). That diagram is drawn as an X
but we rotate it 45 degrees counterclockwise so the arms point
north/east/south/west, which is easier to draw in code.
"""

# Cell coords
# ----------------
# A cell is identified by Cell(arm, lane, step):

# -> arm  - which arm of the cross (Arm.NORTH ...).
# -> step - distance from the kitchen: 0 touches the kitchen, 7 is the tip.
# -> lane - 0, 1 or 2, numbered from left to right as seen when standing
#   in the kitchen and looking out along the arm.

# This module only describes *where* cells are. The order in which a pawn
# walks over them (the track) is a rules decision and belongs in the engine.


from dataclasses import dataclass
from enum import Enum

ARM_LENGTH = 8
ARM_WIDTH = 3
GRID_SIZE = 2 * ARM_LENGTH + ARM_WIDTH  # 19 x 19 grid of cells
KITCHEN_FIRST = ARM_LENGTH  # first grid row/column of the kitchen
KITCHEN_LAST = ARM_LENGTH + ARM_WIDTH - 1  # last grid row/column of the kitchen

# Safe squares (marked "X"): 6th cell from the kitchen, in both outer lanes
# of every arm -> 8 safe squares, as in the diagram.
SAFE_STEP = 5


class Arm(Enum):
    # The four arms of the cross.
    NORTH = "N"
    EAST = "E"
    SOUTH = "S"
    WEST = "W"


class Zone(Enum):
    # Off-board locations for a pawn: BASE = waiting to enter, KITCHEN = finished
    # (A pawn on the board is a Cell instead of a ZOne
    BASE = "base"  # not yet entered on the board
    KITCHEN = "kitchen"  # finished


@dataclass(frozen=True)
class Cell:
    # One square of the track. See the coordinate notes at the top of this file.
    arm: Arm
    lane: int
    step: int

    def __post_init__(self) -> None:
        if not isinstance(self.arm, Arm):
            raise TypeError(f"arm must be an Arm, got {self.arm!r}")
        if not 0 <= self.lane < ARM_WIDTH:
            raise ValueError(f"lane must be in 0..{ARM_WIDTH - 1}, got {self.lane}")
        if not 0 <= self.step < ARM_LENGTH:
            raise ValueError(f"step must be in 0..{ARM_LENGTH - 1}, got {self.step}")

    def grid_pos(self) -> tuple[int, int]:
        # Return (row, col) of this cell on the 19x19 grid (row 0 = top).
        a, lane, step = self.arm, self.lane, self.step
        if a is Arm.NORTH:  # looking north, left is west
            return KITCHEN_FIRST - 1 - step, KITCHEN_FIRST + lane
        if a is Arm.EAST:  # looking east, left is north
            return KITCHEN_FIRST + lane, KITCHEN_LAST + 1 + step
        if a is Arm.SOUTH:  # looking south, left is east
            return KITCHEN_LAST + 1 + step, KITCHEN_LAST - lane
        # looking west, left is south
        return KITCHEN_LAST - lane, KITCHEN_FIRST - 1 - step

    def __str__(self) -> str:
        return f"{self.arm.value}{self.lane}.{self.step}"


Location = Cell | Zone

ALL_CELLS: tuple[Cell, ...] = tuple(
    Cell(arm, lane, step)
    for arm in Arm
    for lane in range(ARM_WIDTH)
    for step in range(ARM_LENGTH)
)

SAFE_CELLS: frozenset[Cell] = frozenset(
    Cell(arm, lane, SAFE_STEP) for arm in Arm for lane in (0, ARM_WIDTH - 1)
)

# Tip cells drawn with a diagonal "/" stroke in the diagram (north and south
# arms, lane 0). The rules page mentions a "/" entry mark; which square is the
# entry is left to the engine.
MARKED_CELLS: frozenset[Cell] = frozenset(
    {Cell(Arm.NORTH, 0, ARM_LENGTH - 1), Cell(Arm.SOUTH, 0, ARM_LENGTH - 1)}
)

_CELL_AT: dict[tuple[int, int], Cell] = {c.grid_pos(): c for c in ALL_CELLS}


def cell_at(row: int, col: int) -> Cell | None:
    # Return the track cell at a grid position, or None (kitchen / empty corner).
    return _CELL_AT.get((row, col))


def is_safe(cell: Cell) -> bool:
    # True if pawns on this cell cannot be captured.
    return cell in SAFE_CELLS
