"""Unit tests for board geometry and the text renderer.

Run from the repository root with either:

    python -m unittest discover -s tests
    python -m pytest
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.board import (  # noqa: E402
    ALL_CELLS, GRID_SIZE, KITCHEN_FIRST, KITCHEN_LAST, MARKED_CELLS, SAFE_CELLS,
    Arm, Cell, Zone, cell_at,
)
from barsis.render import CELL_W, SIDE_W, TOTAL_W, TextRenderer  # noqa: E402


def board_rows(screen: str) -> list[str]:
    """The 19 grid rows of a rendered screen (no title), padded to full width."""
    lines = screen.splitlines()
    return [line.ljust(TOTAL_W) for line in lines[1:1 + GRID_SIZE]]


def text_at(screen: str, cell: Cell) -> str:
    r, c = cell.grid_pos()
    start = SIDE_W + c * CELL_W
    return board_rows(screen)[r][start:start + CELL_W]


class BoardGeometryTest(unittest.TestCase):
    def test_track_has_96_distinct_cells_outside_kitchen(self):
        positions = {c.grid_pos() for c in ALL_CELLS}
        self.assertEqual(len(ALL_CELLS), 96)
        self.assertEqual(len(positions), 96)
        for r, c in positions:
            self.assertTrue(0 <= r < GRID_SIZE and 0 <= c < GRID_SIZE)
            in_kitchen = KITCHEN_FIRST <= r <= KITCHEN_LAST and KITCHEN_FIRST <= c <= KITCHEN_LAST
            self.assertFalse(in_kitchen)

    def test_cell_at_round_trips(self):
        for cell in ALL_CELLS:
            self.assertEqual(cell_at(*cell.grid_pos()), cell)
        self.assertIsNone(cell_at(0, 0))  # corner
        self.assertIsNone(cell_at(9, 9))  # kitchen

    def test_step_zero_touches_kitchen(self):
        for arm in Arm:
            r, c = Cell(arm, 1, 0).grid_pos()
            neighbours = {(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)}
            self.assertTrue(any(cell_at(*n) is None and 8 <= n[0] <= 10 and 8 <= n[1] <= 10
                                for n in neighbours), arm)

    def test_eight_safe_squares_two_per_arm(self):
        self.assertEqual(len(SAFE_CELLS), 8)
        for arm in Arm:
            self.assertEqual(sum(c.arm is arm for c in SAFE_CELLS), 2)

    def test_invalid_cells_rejected(self):
        with self.assertRaises(ValueError):
            Cell(Arm.NORTH, 3, 0)
        with self.assertRaises(ValueError):
            Cell(Arm.NORTH, 0, 8)
        with self.assertRaises(TypeError):
            Cell("N", 0, 0)


class RendererTest(unittest.TestCase):
    def setUp(self):
        self.r = TextRenderer(message_lines=4)
        self.base = {(p, i): Zone.BASE for p in (0, 1) for i in range(4)}

    def test_every_line_fits_in_80_columns(self):
        screen = self.r.render(self.base, messages=["x" * 300], title="Title")
        for line in screen.splitlines():
            self.assertLessEqual(len(line), TOTAL_W)

    def test_pawn_drawn_on_its_cell(self):
        pawns = dict(self.base)
        pawns[(0, 0)] = Cell(Arm.EAST, 1, 3)
        pawns[(1, 3)] = Cell(Arm.WEST, 2, 6)
        screen = self.r.render(pawns)
        self.assertEqual(text_at(screen, Cell(Arm.EAST, 1, 3)), " S1 ")
        self.assertEqual(text_at(screen, Cell(Arm.WEST, 2, 6)), " G4 ")
        self.assertEqual(text_at(screen, Cell(Arm.EAST, 1, 2)), " .. ")

    def test_cell_decorations(self):
        safe = next(iter(SAFE_CELLS))
        marked = next(iter(MARKED_CELLS))
        target = Cell(Arm.SOUTH, 1, 4)
        pawns = dict(self.base)
        pawns[(0, 1)] = safe
        screen = self.r.render(pawns, highlight=[target])
        self.assertEqual(text_at(screen, safe), "[S2]")
        self.assertEqual(text_at(screen, marked), "/.. ")
        self.assertEqual(text_at(screen, target), "<..>")

    def test_stack_listed_under_board(self):
        cell = Cell(Arm.NORTH, 1, 4)
        pawns = dict(self.base)
        pawns[(0, 0)] = cell
        pawns[(1, 2)] = cell
        screen = self.r.render(pawns)
        self.assertEqual(text_at(screen, cell), " *a ")
        self.assertIn("*a @ N1.4: S1 G3", screen)

    def test_base_and_kitchen_contents(self):
        pawns = dict(self.base)
        pawns[(0, 2)] = Zone.KITCHEN
        pawns[(0, 0)] = Cell(Arm.EAST, 0, 0)
        screen = self.r.render(pawns)
        self.assertIn("S2 S4", screen)  # still in base
        self.assertIn("S:3", screen)  # in kitchen
        self.assertIn("G:-", screen)
        self.assertIn("G1 G2 G3 G4", screen)

    def test_message_zone_shows_latest_lines(self):
        for i in range(10):
            self.r.log(f"message {i}")
        screen = self.r.render(self.base)
        lines = screen.splitlines()
        self.assertTrue(lines[-6].startswith("+-- Messages"))
        self.assertIn("message 9", lines[-2])
        self.assertIn("message 6", lines[-5])
        self.assertNotIn("message 5", screen)

    def test_message_zone_has_fixed_height(self):
        empty = self.r.render(self.base).splitlines()
        self.r.log("hello")
        one = self.r.render(self.base).splitlines()
        self.assertEqual(len(empty), len(one))

    def test_bad_input_rejected(self):
        with self.assertRaises(ValueError):
            self.r.render({(2, 0): Zone.BASE})
        with self.assertRaises(ValueError):
            self.r.render({(0, 4): Zone.BASE})
        with self.assertRaises(TypeError):
            self.r.render({(0, 0): (1, 2)})


if __name__ == "__main__":
    unittest.main()
