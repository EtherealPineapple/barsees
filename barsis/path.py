"""The path each player's pieces follow, as a list of board cells.

A piece's position is stored as a single number, its *path index*:

    BASE (-1)   not on the board yet
    0 .. 82     on the board, at cell PATHS[player][index]
    KITCHEN (83) finished

Pieces move counter-clockwise (in the N/E/S/W drawing). See RULES.md section 3
for the full table.
"""

from .board import ARM_LENGTH, SAFE_CELLS, Arm, Cell, Location, Zone

BASE = -1
KITCHEN = 83
PATH_LENGTH = 84  # indices 0..83, the kitchen included

# Where a new piece is placed for each way of entering (see RULES.md section 5).
KHAL_ENTRY = 0  # first cell of the home middle lane
DEST_ENTRY = 10  # X square on the home arm
BENJ_ENTRY = 25  # "/" square on the right arm

SILVER, GOLD = 0, 1

# Arms in the order a player visits them: home arm first, then counter-clockwise.
ARM_ORDER: tuple[tuple[Arm, ...], ...] = (
    (Arm.WEST, Arm.SOUTH, Arm.EAST, Arm.NORTH),  # Silver
    (Arm.EAST, Arm.NORTH, Arm.WEST, Arm.SOUTH),  # Gold
)
HOME_ARM = (ARM_ORDER[SILVER][0], ARM_ORDER[GOLD][0])

TIP = ARM_LENGTH - 1


def _build_path(player: int) -> tuple[Cell, ...]:
    home, *others = ARM_ORDER[player]
    out = range(ARM_LENGTH)  # steps 0..7, walking away from the kitchen
    back = range(TIP, -1, -1)  # steps 7..0, walking towards the kitchen

    cells = [Cell(home, 1, s) for s in out]  # 0-7: out along the home middle lane
    cells += [Cell(home, 0, s) for s in back]  # 8-15: in along lane 0 of the home arm
    for arm in others:  # 16-32, 33-49, 50-66: the other three arms
        cells += [Cell(arm, 2, s) for s in out]
        cells.append(Cell(arm, 1, TIP))
        cells += [Cell(arm, 0, s) for s in back]
    cells += [Cell(home, 2, s) for s in out]  # 67-74: out along lane 2 of the home arm
    cells += [Cell(home, 1, s) for s in back]  # 75-82: back down the home middle lane

    assert len(cells) == KITCHEN
    return tuple(cells)


# PATHS[player][index] is the cell at that path index (0..82).
PATHS: tuple[tuple[Cell, ...], ...] = (_build_path(SILVER), _build_path(GOLD))


def _same_cell(player: int) -> tuple[tuple[int, ...], ...]:
    opp = 1 - player
    where: dict[Cell, list[int]] = {}
    for j, cell in enumerate(PATHS[opp]):
        where.setdefault(cell, []).append(j)
    return tuple(tuple(where.get(cell, ())) for cell in PATHS[player])


# SAME_CELL[player][index]: the opponent's path indices on the same cell as
# `player`'s index (empty on private cells). Usually one index; two for the
# tip of the opponent's home middle lane, which they pass twice. Precomputed
# so captures can be checked by comparing numbers instead of cells.
SAME_CELL: tuple[tuple[tuple[int, ...], ...], ...] = (_same_cell(SILVER), _same_cell(GOLD))

# SAFE_AT[player][index]: True if that index is an X square.
SAFE_AT: tuple[tuple[bool, ...], ...] = tuple(
    tuple(cell in SAFE_CELLS for cell in path) for path in PATHS
)


def cell_of(player: int, index: int) -> Location:
    # Where a piece of this player at this path index is on the board.
    if index == BASE:
        return Zone.BASE
    if index == KITCHEN:
        return Zone.KITCHEN
    return PATHS[player][index]


def is_private(index: int) -> bool:
    # True for the home middle lane except its tip (indices 0-6 and 76-82).
    # The opponent's path never reaches these cells.
    return 0 <= index <= TIP - 1 or KITCHEN - TIP <= index <= KITCHEN - 1


def is_safe_index(player: int, index: int) -> bool:
    # True if a piece of this player at this index cannot be captured.
    if index in (BASE, KITCHEN) or is_private(index):
        return True
    return PATHS[player][index] in SAFE_CELLS
