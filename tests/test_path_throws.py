"""Unit tests for the player paths (path.py) and the throws (throws.py).

Run from the repository root:

    python -m unittest discover -s tests
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.board import MARKED_CELLS, SAFE_CELLS, Arm, Cell  # noqa: E402
from barsis.path import (  # noqa: E402
    BENJ_ENTRY, DEST_ENTRY, GOLD, KHAL_ENTRY, KITCHEN, PATHS, SILVER, is_private,
)
from barsis.throws import BENJ, DEST, THROWS, roll_turn, turn_outcomes  # noqa: E402


class PathTests(unittest.TestCase):
    def test_length_and_shared_home_lane(self):
        for path in PATHS:
            self.assertEqual(len(path), KITCHEN)
            # the home middle lane (8 cells) is walked twice: out and back
            self.assertEqual(len(set(path)), KITCHEN - 8)
            for i in range(8):
                self.assertEqual(path[i], path[KITCHEN - 1 - i])

    def test_consecutive_cells_touch(self):
        for path in PATHS:
            for a, b in zip(path, path[1:]):
                (r1, c1), (r2, c2) = a.grid_pos(), b.grid_pos()
                self.assertEqual(max(abs(r1 - r2), abs(c1 - c2)), 1, f"{a} -> {b}")

    def test_entry_squares(self):
        self.assertEqual(PATHS[SILVER][KHAL_ENTRY], Cell(Arm.WEST, 1, 0))
        self.assertEqual(PATHS[SILVER][DEST_ENTRY], Cell(Arm.WEST, 0, 5))
        self.assertEqual(PATHS[SILVER][BENJ_ENTRY], Cell(Arm.SOUTH, 0, 7))
        self.assertEqual(PATHS[GOLD][KHAL_ENTRY], Cell(Arm.EAST, 1, 0))
        self.assertEqual(PATHS[GOLD][DEST_ENTRY], Cell(Arm.EAST, 0, 5))
        self.assertEqual(PATHS[GOLD][BENJ_ENTRY], Cell(Arm.NORTH, 0, 7))
        for path in PATHS:
            self.assertIn(path[DEST_ENTRY], SAFE_CELLS)
            self.assertIn(path[BENJ_ENTRY], MARKED_CELLS)

    def test_private_cells_are_never_on_the_opponent_path(self):
        for me, opp in ((SILVER, GOLD), (GOLD, SILVER)):
            private = {PATHS[me][i] for i in range(KITCHEN) if is_private(i)}
            self.assertEqual(len(private), 7)
            self.assertFalse(private & set(PATHS[opp]))

    def test_both_players_share_the_same_loop(self):
        loops = [{c for i, c in enumerate(p) if not is_private(i)} for p in PATHS]
        self.assertEqual(loops[0], loops[1])
        self.assertEqual(len(loops[0]), 4 * 17)


class ThrowTests(unittest.TestCase):
    def test_probabilities(self):
        self.assertAlmostEqual(sum(t.prob for t in THROWS), 1.0)
        self.assertEqual(THROWS[3].prob, 20 / 64)
        self.assertEqual(THROWS[1].token, DEST)
        self.assertEqual(THROWS[5].token, BENJ)
        again = sum(t.prob for t in THROWS if t.again)
        self.assertEqual(again, 14 / 64)

    def test_turn_outcomes_sum_to_one(self):
        for depth in range(1, 6):
            self.assertAlmostEqual(sum(turn_outcomes(depth).values()), 1.0)
        self.assertEqual(len(turn_outcomes(1)), 7)

    def test_roll_turn_stops_after_a_normal_throw(self):
        rng = random.Random(0)
        for _ in range(2000):
            throws = roll_turn(rng)
            self.assertTrue(1 <= len(throws) <= 10)
            self.assertTrue(all(t.again for t in throws[:-1]))
        self.assertEqual(len(roll_turn(rng, cap=1)), 1)


if __name__ == "__main__":
    unittest.main()
