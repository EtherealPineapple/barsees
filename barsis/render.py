"""Plain-text renderer for the Barsis board, with a message zone at the bottom.

The renderer knows nothing about the rules. It draws pawns wherever it is told
they are, so the same code can show real games, test positions and demos.

Pawns are passed as a mapping ``{(player_index, pawn_index): location}`` where
``location`` is a :class:`~barsis.board.Cell`, ``Zone.BASE`` or
``Zone.KITCHEN``. Indices are 0-based; pawns are *displayed* 1-based, so
``(0, 0)`` for the Silver player is drawn as ``S1``.

Each track cell is 4 characters wide::

     ..     empty cell              S1    one pawn (player S, pawn 1)
    [..]    safe square (X)        *a     several pawns, listed under the board
    /..     "/"-marked tip cell    <..>   highlighted cell (e.g. legal target)

Output is ASCII only, so it works in any Windows or Unix terminal.
"""

import os
import textwrap
from dataclasses import dataclass

from .board import (
    ARM_LENGTH,
    ARM_WIDTH,
    GRID_SIZE,
    KITCHEN_FIRST,
    MARKED_CELLS,
    SAFE_CELLS,
    Cell,
    Location,
    Zone,
    cell_at,
)

CELL_W = 4  # characters per cell
BOARD_W = GRID_SIZE * CELL_W  # 76 characters
SIDE_W = 2  # room for the W / E arm labels
TOTAL_W = BOARD_W + 2 * SIDE_W  # 80 characters
PAWNS_PER_PLAYER = 4

PawnKey = tuple[int, int]  # (player_index, pawn_index), both 0-based
Pawns = dict[PawnKey, Location]

_CORNERS = {"NW": (0, 0), "NE": (0, 1), "SW": (1, 0), "SE": (1, 1)}


@dataclass(frozen=True)
class PlayerStyle:
    # How one player is drawn.

    symbol: str  # one character, e.g. "S"
    name: str  # e.g. "Silver"
    base_corner: str  # "NW", "NE", "SW" or "SE": where the base is drawn

    def __post_init__(self) -> None:
        if len(self.symbol) != 1 or self.symbol == "*":
            raise ValueError(f"symbol must be one character other than '*': {self.symbol!r}")
        if self.base_corner not in _CORNERS:
            raise ValueError(f"base_corner must be one of {sorted(_CORNERS)}")


# Matches the Jawaker diagram after rotating it 45 degrees: silver pawns sit
# between the north and west arms, gold pawns between the south and east arms.
DEFAULT_PLAYERS = (
    PlayerStyle("S", "Silver", "NW"),
    PlayerStyle("G", "Gold", "SE"),
)


class TextRenderer:
    # Draws the board as text and keeps a scrolling message log.
    #
    # Typical use:
    #
    #     r = TextRenderer()
    #     r.log("Silver throws Dest (1 closed shell): 10 + Khal")
    #     print(r.render({(0, 0): Cell(Arm.NORTH, 0, 7), (1, 2): Zone.KITCHEN}))

    def __init__(
        self,
        players: tuple[PlayerStyle, ...] = DEFAULT_PLAYERS,
        message_lines: int = 6,
        show_legend: bool = True,
    ) -> None:
        if not 1 <= len(players) <= 4:
            raise ValueError("between 1 and 4 players are supported")
        corners = [p.base_corner for p in players]
        if len(set(corners)) != len(corners):
            raise ValueError("each player needs its own base corner")
        symbols = [p.symbol for p in players]
        if len(set(symbols)) != len(symbols):
            raise ValueError("player symbols must be distinct")
        if message_lines < 1:
            raise ValueError("message_lines must be at least 1")
        self.players = tuple(players)
        self.message_lines = message_lines
        self.show_legend = show_legend
        self._messages: list[str] = []

    # ------------------------------------------------------------------ messages
    def log(self, message: str) -> None:
        # Add a message to the log shown in the message zone.
        self._messages.append(str(message))

    def clear_messages(self) -> None:
        self._messages.clear()

    # ------------------------------------------------------------------ drawing
    def render(
        self,
        pawns: Pawns,
        highlight: list[Cell] | None = None,
        messages: list[str] | None = None,
        title: str | None = None,
    ) -> str:
        # Return the full screen (title, board, stack list, message zone) as a string.
        #
        # messages overrides the log for this one call; by default the most
        # recent logged messages are shown.
        self._validate(pawns)
        highlight = set(highlight or [])

        on_cell: dict[Cell, list[PawnKey]] = {}
        in_zone: dict[Zone, list[PawnKey]] = {Zone.BASE: [], Zone.KITCHEN: []}
        for key, loc in sorted(pawns.items()):
            if isinstance(loc, Cell):
                on_cell.setdefault(loc, []).append(key)
            else:
                in_zone[loc].append(key)

        canvas = [[" "] * BOARD_W for _ in range(GRID_SIZE)]
        stacks = self._draw_track(canvas, on_cell, highlight)
        self._draw_kitchen(canvas, in_zone[Zone.KITCHEN])
        self._draw_bases(canvas, in_zone[Zone.BASE])
        if self.show_legend:
            self._draw_legend(canvas)

        lines: list[str] = []
        if title:
            lines.append(title.center(TOTAL_W).rstrip())
        lines.append(self._label_line("N"))
        mid = KITCHEN_FIRST + ARM_WIDTH // 2
        for r, row in enumerate(canvas):
            left, right = ("W", "E") if r == mid else (" ", " ")
            lines.append(f"{left:<{SIDE_W}}{''.join(row)}{right:>{SIDE_W}}".rstrip())
        lines.append(self._label_line("S"))
        lines.extend(self._stack_lines(stacks))
        lines.extend(self._message_box(messages))
        return "\n".join(lines)

    def show(self, pawns: Pawns, clear: bool = False, **kwargs) -> None:
        # Print render(); with clear=True the terminal is cleared first.
        if clear:
            os.system("cls" if os.name == "nt" else "clear")
        print(self.render(pawns, **kwargs))

    # ------------------------------------------------------------------ helpers
    def _validate(self, pawns: Pawns) -> None:
        for key, loc in pawns.items():
            player, pawn = key
            if not 0 <= player < len(self.players):
                raise ValueError(f"unknown player index {player} in {key}")
            if not 0 <= pawn < PAWNS_PER_PLAYER:
                raise ValueError(f"pawn index must be 0..{PAWNS_PER_PLAYER - 1}, got {key}")
            if not isinstance(loc, (Cell, Zone)):
                raise TypeError(f"location of {key} must be a Cell or Zone, got {loc!r}")

    def _label(self, key: PawnKey) -> str:
        player, pawn = key
        return f"{self.players[player].symbol}{pawn + 1}"

    def _draw_track(self, canvas, on_cell, highlight) -> list[tuple[str, Cell, list[PawnKey]]]:
        stacks = []
        letters = iter("abcdefgh")  # 8 pawns can form at most 4 stacks
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                cell = cell_at(r, c)
                if cell is None:
                    continue
                here = on_cell.get(cell, [])
                if not here:
                    body = ".."
                elif len(here) == 1:
                    body = self._label(here[0])
                else:
                    tag = next(letters)
                    stacks.append((tag, cell, here))
                    body = f"*{tag}"
                if cell in highlight:
                    text = f"<{body}>"
                elif cell in SAFE_CELLS:
                    text = f"[{body}]"
                elif cell in MARKED_CELLS:
                    text = f"/{body} "
                else:
                    text = f" {body} "
                _put(canvas, r, c * CELL_W, text)
        return stacks

    def _draw_kitchen(self, canvas, finished: list[PawnKey]) -> None:
        width = ARM_WIDTH * CELL_W
        done = {i: [] for i in range(len(self.players))}
        for player, pawn in finished:
            done[player].append(str(pawn + 1))
        entries = [f"{p.symbol}:{''.join(done[i]) or '-'}" for i, p in enumerate(self.players)]
        # one player per row when there is room, otherwise two per row
        if len(entries) > ARM_WIDTH - 1:
            entries = [" ".join(entries[i:i + 2]) for i in range(0, len(entries), 2)]
        rows = ["KITCHEN"] + entries
        for i, text in enumerate(rows[:ARM_WIDTH]):
            _put(canvas, KITCHEN_FIRST + i, KITCHEN_FIRST * CELL_W, text.center(width))

    def _corner_origin(self, corner: str) -> tuple[int, int]:
        # Top-left (row, char column) of an 8x8-cell corner block.
        vr, hr = _CORNERS[corner]
        row = 0 if vr == 0 else KITCHEN_FIRST + ARM_WIDTH
        col = 0 if hr == 0 else (KITCHEN_FIRST + ARM_WIDTH) * CELL_W
        return row, col

    def _draw_bases(self, canvas, waiting: list[PawnKey]) -> None:
        width = ARM_LENGTH * CELL_W
        for i, player in enumerate(self.players):
            labels = [self._label(k) for k in waiting if k[0] == i]
            row, col = self._corner_origin(player.base_corner)
            text = [
                f"{player.name} ({player.symbol})",
                "base:",
                " ".join(labels) if labels else "(empty)",
            ]
            for j, t in enumerate(text):
                _put(canvas, row + 3 + j, col, t.center(width))

    def _draw_legend(self, canvas) -> None:
        used = {p.base_corner for p in self.players}
        free = [c for c in ("NE", "SW", "NW", "SE") if c not in used]
        if not free:
            return
        row, col = self._corner_origin(free[0])
        legend = [
            "Legend",
            " ..   track cell",
            "[..]  safe square (X)",
            "/..   marked tip cell",
            "<..>  highlighted",
            " S1   pawn 1 of player S",
            " *a   stack (see below)",
        ]
        for j, t in enumerate(legend):
            _put(canvas, row + j, col + 3, t)

    def _label_line(self, label: str) -> str:
        centre = SIDE_W + KITCHEN_FIRST * CELL_W + (ARM_WIDTH * CELL_W) // 2
        return " " * centre + label

    def _stack_lines(self, stacks) -> list[str]:
        if not stacks:
            return []
        parts = [
            f"*{tag} @ {cell}: " + " ".join(self._label(k) for k in keys)
            for tag, cell, keys in stacks
        ]
        return textwrap.wrap("Stacks: " + " | ".join(parts), TOTAL_W)

    def _message_box(self, messages: list[str] | None) -> list[str]:
        inner = TOTAL_W - 4
        source = self._messages if messages is None else messages
        wrapped: list[str] = []
        for msg in source:
            wrapped.extend(textwrap.wrap(msg, inner) or [""])
        shown = wrapped[-self.message_lines:]
        shown += [""] * (self.message_lines - len(shown))
        border = "+" + "-" * (TOTAL_W - 2) + "+"
        header = "+-- Messages " + "-" * (TOTAL_W - 14) + "+"
        return [header] + [f"| {m:<{inner}} |" for m in shown] + [border]


def _put(canvas: list[list[str]], row: int, col: int, text: str) -> None:
    # Write text onto the canvas, clipping at the right edge.
    line = canvas[row]
    for i, ch in enumerate(text):
        if 0 <= col + i < len(line):
            line[col + i] = ch
