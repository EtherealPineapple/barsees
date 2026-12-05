"""Unit tests for the rules engine (rules.py).

Run from the repository root:

    python -m unittest discover -s tests

Positions are written as path indices: -1 = base, 83 = kitchen.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.path import BASE, GOLD, KITCHEN, PATHS, SILVER  # noqa: E402
from barsis.rules import actions, end_states  # noqa: E402
from barsis.state import GameState  # noqa: E402
from barsis.throws import BENJ, DEST  # noqa: E402

B = BASE


def gold_index(silver_index: int) -> int:
    # Gold's path index for the cell at Silver's path index.
    return PATHS[GOLD].index(PATHS[SILVER][silver_index])


def make(silver, gold, to_move=SILVER) -> GameState:
    return GameState((tuple(sorted(silver)), tuple(sorted(gold))), to_move)


def silver_results(state, tokens) -> set[tuple[int, ...]]:
    return {s.pieces[SILVER] for s in end_states(state, tokens)}


class EntryTests(unittest.TestCase):
    def test_normal_throw_with_all_in_base_passes(self):
        start = GameState.initial()
        self.assertEqual(end_states(start, (3,)), {start.next_turn()})

    def test_dest_entry_uses_the_whole_throw(self):
        # The new piece goes on the X; no Khal is left (no 11, no piece at 0).
        start = GameState.initial()
        self.assertEqual(silver_results(start, (DEST,)), {(B, B, B, 10)})

    def test_benj_entry(self):
        start = GameState.initial()
        self.assertEqual(silver_results(start, (BENJ,)), {(B, B, B, 25)})

    def test_khal_entry_needs_another_piece_on_the_board(self):
        state = make([B, B, B, 20], [B, B, B, B])
        results = silver_results(state, (DEST,))
        self.assertIn((B, B, 0, 30), results)  # Khal entry
        self.assertIn((B, B, 10, 20), results)  # Dest entry
        self.assertIn((B, B, B, 31), results)  # 10 and Khal on the same piece
        self.assertNotIn((B, B, B, 30), results)  # Khal wasted: not allowed

    def test_dest_entry_blocked_by_opponent_on_the_x(self):
        state = make([B, B, B, B], [B, B, B, gold_index(10)])
        self.assertEqual(end_states(state, (DEST,)), {state.next_turn()})

    def test_benj_entry_captures_on_the_slash(self):
        state = make([B, B, B, B], [B, B, B, gold_index(25)])
        (result,) = end_states(state, (BENJ,))
        self.assertEqual(result.pieces, ((B, B, B, 25), (B, B, B, B)))


class MoveTests(unittest.TestCase):
    def test_exact_finish(self):
        state = make([B, B, B, 80], [B, B, B, B])
        self.assertEqual(end_states(state, (4,)), {state.next_turn()})
        self.assertEqual(silver_results(state, (3,)), {(B, B, B, KITCHEN)})

    def test_capture_sends_whole_stack_home(self):
        g = gold_index(20)
        state = make([B, B, B, 17], [B, B, g, g])
        (result,) = end_states(state, (3,))
        self.assertEqual(result.pieces, ((B, B, B, 20), (B, B, B, B)))

    def test_cannot_land_on_opponent_x(self):
        state = make([B, B, B, 7], [B, B, B, gold_index(10)])
        self.assertEqual(end_states(state, (3,)), {state.next_turn()})

    def test_own_pieces_can_stack_on_an_x(self):
        state = make([B, B, 7, 10], [B, B, B, B])
        self.assertIn((B, B, 10, 10), silver_results(state, (3,)))

    def test_unusable_token_is_lost(self):
        state = make([B, B, B, 80], [B, B, B, B])
        self.assertEqual(silver_results(state, (2, 4)), {(B, B, B, 82)})

    def test_order_of_moves_matters(self):
        # 4 then 2 lands on 81 then the kitchen; using both is required.
        state = make([B, B, B, 77], [B, B, B, B])
        self.assertEqual(silver_results(state, (2, 4)), {(B, B, B, KITCHEN)})

    def test_turn_passes_to_the_other_player(self):
        state = make([B, B, B, 30], [B, B, B, B])
        for s in end_states(state, (3,)):
            self.assertEqual(s.to_move, GOLD)

    def test_actions_one_step_at_a_time(self):
        state = make([B, B, B, 20], [B, B, B, B])
        acts = actions(state, (DEST,))
        texts = [a.text for a in acts]
        self.assertEqual(len(acts), 4)  # 10, Khal, Dest entry, Khal entry
        self.assertTrue(any("new piece on W1.0" in t for t in texts))  # Khal entry
        self.assertTrue(any("new piece on W0.5" in t for t in texts))  # Dest entry
        # after using the 10, the Khal is still to spend
        ten = next(a for a in acts if a.steps == 10 and a.entry == B)
        self.assertEqual(ten.rest, (1,))
        self.assertEqual(ten.text, "Dest (10 + Khal): S2.4 -> S0.2 (10)")
        self.assertEqual(actions(GameState.initial(), (3,)), [])

    def test_winner(self):
        done = make([KITCHEN] * 4, [B, B, B, 5])
        self.assertEqual(done.winner(), SILVER)
        self.assertIsNone(GameState.initial().winner())


if __name__ == "__main__":
    unittest.main()
