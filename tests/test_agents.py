"""Tests for the evaluation function and the agents.

Run from the repository root:

    python -m unittest discover -s tests
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.agents import HeuristicAgent, make_agent  # noqa: E402
from barsis.heuristics import HIT_PROB, WIN, evaluate, hit_risk  # noqa: E402
from barsis.path import GOLD, KITCHEN, PATHS, SILVER  # noqa: E402
from barsis.rules import end_states  # noqa: E402
from barsis.search import ExpectiminimaxAgent  # noqa: E402
from barsis.state import GameState  # noqa: E402

B = -1


def gold_index(silver_index: int) -> int:
    return PATHS[GOLD].index(PATHS[SILVER][silver_index])


def make(silver, gold, to_move=SILVER) -> GameState:
    return GameState((tuple(sorted(silver)), tuple(sorted(gold))), to_move)


class HeuristicTests(unittest.TestCase):
    def test_symmetric_and_win(self):
        s = make([B, 5, 20, 40], [B, B, 30, 60])
        self.assertAlmostEqual(evaluate(s, SILVER), -evaluate(s, GOLD))
        done = make([KITCHEN] * 4, [B, B, B, B])
        self.assertEqual(evaluate(done, SILVER), WIN)

    def test_hit_probabilities(self):
        self.assertAlmostEqual(HIT_PROB[3], 20 / 64)
        self.assertAlmostEqual(HIT_PROB[1], 12 / 64)  # Khal of a Dest or Benj

    def test_risk(self):
        g = gold_index(20)
        self.assertAlmostEqual(hit_risk(make([20], [g - 3]), SILVER, 20), 20 / 64)
        self.assertEqual(hit_risk(make([20], [g + 3]), SILVER, 20), 0.0)  # enemy ahead
        self.assertEqual(hit_risk(make([10], [gold_index(10) - 3]), SILVER, 10), 0.0)  # X
        self.assertEqual(hit_risk(make([3], [B]), SILVER, 3), 0.0)  # home lane
        # pieces in the base are not on the path: they only threaten the
        # Benj entry square, once (by entering)
        self.assertEqual(hit_risk(make([43], [B, B, B, B]), SILVER, 43), 0.0)
        benj_square = PATHS[SILVER].index(PATHS[GOLD][25])
        self.assertAlmostEqual(hit_risk(make([benj_square], [B, B, B, B]), SILVER, benj_square),
                               6 / 64)

    def test_progress_is_better(self):
        a = make([B, B, B, 30], [B, B, B, B])
        b = make([B, B, B, 20], [B, B, B, B])
        self.assertGreater(evaluate(a, SILVER), evaluate(b, SILVER))


class HeuristicAgentTests(unittest.TestCase):
    def pick(self, s, tokens):
        options = sorted(end_states(s, tokens), key=lambda x: x.pieces)
        agent = HeuristicAgent()
        return agent.choose(s, tokens, options, random.Random(0)), agent.explain()[0]

    def test_capture_first(self):
        # A 3 can capture the Gold piece at Silver 23 or advance the front piece.
        s = make([B, B, 20, 60], [B, B, B, gold_index(23)])
        choice, why = self.pick(s, (3,))
        self.assertEqual(choice.pieces[GOLD], (B, B, B, B))
        self.assertIn("capture", why)

    def test_enter_before_advance(self):
        # A Dest can enter a new piece or move the piece on 30 forward.
        s = make([B, B, B, 30], [B, B, B, B])
        choice, why = self.pick(s, (-10,))
        self.assertEqual(choice.pieces[SILVER].count(B), 2)
        self.assertIn("enter", why)

    def test_advance_the_front_piece(self):
        s = make([B, B, 20, 50], [B, B, B, B])
        choice, why = self.pick(s, (4,))
        self.assertEqual(choice.pieces[SILVER], (B, B, 20, 54))
        self.assertIn("advance", why)


class AgentTests(unittest.TestCase):
    def test_make_agent(self):
        self.assertEqual(make_agent("random").name, "random")
        self.assertEqual(make_agent("heuristic").name, "heuristic")
        with self.assertRaises(ValueError):
            make_agent("greedy")
        self.assertEqual(make_agent("expectiminimax:3").name, "expectiminimax:3")
        self.assertEqual(make_agent("expectimax").name, "expectimax:2")
        self.assertEqual(make_agent("expectiminimax:3:1").max_throws, 1)
        self.assertEqual(make_agent("expectiminimax:3:1").name, "expectiminimax:3:1")
        with self.assertRaises(ValueError):
            make_agent("heuristic:2")
        with self.assertRaises(ValueError):
            make_agent("nope")

    def test_agents_pick_a_legal_option(self):
        s = make([B, 12, 30, 45], [B, 5, 22, 50])
        tokens = (3, 4)
        options = sorted(end_states(s, tokens), key=lambda x: x.pieces)
        for spec in ("random", "heuristic", "expectiminimax", "expectimax"):
            agent = make_agent(spec)
            self.assertIn(agent.choose(s, tokens, options, random.Random(0)), options)

    def test_search_takes_a_capture(self):
        # Silver can capture a Gold piece 3 steps ahead or make a quiet move.
        g = gold_index(23)
        s = make([B, B, 20, 60], [B, B, B, g])
        tokens = (3,)
        options = sorted(end_states(s, tokens), key=lambda x: x.pieces)
        choice = ExpectiminimaxAgent(2).choose(s, tokens, options, random.Random(0))
        self.assertEqual(choice.pieces[GOLD], (B, B, B, B))

    def test_explain_reports_the_search(self):
        agent = ExpectiminimaxAgent(2)
        s = make([B, 12, 30, 45], [B, 5, 22, 50])
        options = sorted(end_states(s, (3, 4)), key=lambda x: x.pieces)
        agent.choose(s, (3, 4), options, random.Random(0))
        lines = agent.explain()
        self.assertIn("depth 2", lines[0])
        self.assertTrue(lines[2].startswith("#1 value"))


if __name__ == "__main__":
    unittest.main()
