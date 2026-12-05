"""Tests for the game loop (game.py) and path_to (rules.py).

Run from the repository root:

    python -m unittest discover -s tests
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.agents import RandomAgent  # noqa: E402
from barsis.game import Observer, play_game  # noqa: E402
from barsis.rules import end_states, path_to  # noqa: E402
from barsis.state import GameState  # noqa: E402
from barsis.throws import DEST, KHAL  # noqa: E402

B = -1


class PathToTests(unittest.TestCase):
    def test_every_end_state_has_a_path(self):
        state = GameState(((B, B, 5, 20), (B, B, 30, 40)), 0)
        tokens = (DEST, 3, 6)
        for end in end_states(state, tokens):
            steps = path_to(state, tokens, end)
            self.assertTrue(steps)
            self.assertEqual(steps[-1].result.pieces, end.pieces)

    def test_pass_has_no_steps(self):
        start = GameState.initial()
        self.assertEqual(path_to(start, (3,), start.next_turn()), [])

    def test_split_dest_is_two_steps(self):
        state = GameState(((B, B, B, 20), (B, B, B, B)), 0)
        end = GameState(((B, B, B, 31), (B, B, B, B)), 1)
        steps = path_to(state, (DEST,), end)
        self.assertEqual(len(steps), 2)
        self.assertEqual(sorted(a.steps for a in steps), [KHAL, 10])


class GameTests(unittest.TestCase):
    def test_random_games_finish_and_are_reproducible(self):
        agents = (RandomAgent(), RandomAgent())
        a = [play_game(agents, random.Random(7), first=g % 2) for g in range(5)]
        b = [play_game(agents, random.Random(7), first=g % 2) for g in range(5)]
        self.assertEqual(a, b)
        for r in a:
            self.assertIn(r.winner, (0, 1))

    def test_observer_sees_every_turn(self):
        class Count(Observer):
            throws = moves = 0

            def threw(self, state, turn, throws):
                self.throws += 1

            def moved(self, before, tokens, after, agent, asked):
                self.moves += 1

        c = Count()
        r = play_game((RandomAgent(), RandomAgent()), random.Random(3), observer=c)
        self.assertEqual(c.throws, r.turns)
        self.assertEqual(c.moves, r.turns)


if __name__ == "__main__":
    unittest.main()
