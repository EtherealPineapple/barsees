"""Expectiminimax search over whole turns.

The tree alternates two kinds of nodes, one pair per turn:

    CHANCE  the player to move throws: one branch per outcome of
            turn_outcomes(max_throws), weighted by its probability
    CHOICE  the player picks one of end_states(state, tokens):
              our turn            -> MAX
              opponent's turn     -> MIN       (opponent="min": expectiminimax)
                                  -> AVERAGE   (opponent="chance": expectimax,
                                                i.e. the opponent is modelled
                                                as a random player)

`depth` counts turns, including the one being decided:

    depth 1   pick the option with the best evaluation (no lookahead)
    depth 2   our move, then every opponent throw and reply
    depth 3   ... then every throw and reply of ours again

Leaves are scored with heuristics.evaluate(). A transposition table caches
values by (position, depth left), and end_states() results are cached by
(position, tokens), because many move orders lead to the same positions.
"""

import time

from .agents import Agent
from .heuristics import evaluate
from .rules import end_states, path_to
from .throws import turn_outcomes

CACHE_LIMIT = 20_000  # end_states results kept before the cache is cleared (memory)
TABLE_LIMIT = 1_000_000  # positions stored per decision; deeper searches stop adding (memory)


class ExpectiminimaxAgent(Agent):
    def __init__(self, depth: int = 2, opponent: str = "min", max_throws: int = 2):
        if depth < 1:
            raise ValueError("depth must be at least 1")
        if opponent not in ("min", "chance"):
            raise ValueError("opponent must be 'min' or 'chance'")
        self.depth = depth
        self.opponent = opponent
        self.max_throws = max_throws
        self.outcomes = list(turn_outcomes(max_throws).items())
        self._options: dict = {}
        self._last: list[str] = []

    @property
    def name(self) -> str:
        kind = "expectiminimax" if self.opponent == "min" else "expectimax"
        throws = f":{self.max_throws}" if self.max_throws != 2 else ""
        return f"{kind}:{self.depth}{throws}"

    # ------------------------------------------------------------ decision
    def choose(self, state, tokens, options, rng):
        start = time.perf_counter()
        self.me = state.to_move
        self.table: dict = {}
        self.chance_nodes = self.choice_nodes = self.evals = self.hits = 0
        if len(self._options) > CACHE_LIMIT:
            self._options.clear()

        scored = [(self._value(o, self.depth - 1), o) for o in options]
        # highest value first; ties keep the (sorted) option order
        ranked = sorted(scored, key=lambda vo: -vo[0])
        best_value, best = ranked[0]

        elapsed = time.perf_counter() - start
        self._last = [
            f"depth {self.depth}, opponent as {self.opponent.upper()}, "
            f"up to {self.max_throws} throws per chance node",
            f"{len(options)} options, {self.chance_nodes} chance nodes, "
            f"{self.choice_nodes} choice nodes, {self.evals} evaluations, "
            f"{self.hits} cache hits, {elapsed:.2f}s",
        ]
        for rank, (value, option) in enumerate(ranked[:3], 1):
            moves = "; ".join(a.text for a in path_to(state, tokens, option)) or "pass"
            self._last.append(f"#{rank} value {value:+.1f}: {moves}")
        return best

    def explain(self) -> list[str]:
        return self._last

    # ------------------------------------------------------------ search
    def _value(self, state, depth: int) -> float:
        # Value for self.me of `state`, where state.to_move is about to throw
        # and `depth` turns are still searched.
        if depth == 0 or state.is_over():
            self.evals += 1
            return evaluate(state, self.me)
        key = (state, depth)
        if key in self.table:
            self.hits += 1
            return self.table[key]

        self.chance_nodes += 1
        total = 0.0
        for tokens, prob in self.outcomes:
            self.choice_nodes += 1
            values = [self._value(o, depth - 1) for o in self._end_states(state, tokens)]
            if state.to_move == self.me:
                v = max(values)
            elif self.opponent == "min":
                v = min(values)
            else:
                v = sum(values) / len(values)
            total += prob * v

        if len(self.table) < TABLE_LIMIT:
            self.table[key] = total
        return total

    def _end_states(self, state, tokens) -> set:
        key = (state, tokens)
        found = self._options.get(key)
        if found is None:
            found = end_states(state, tokens)
            self._options[key] = found
        return found


class ExpectimaxAgent(ExpectiminimaxAgent):
    # Same search, but the opponent is modelled as a random player (chance
    # node) instead of an adversary (MIN node).
    def __init__(self, depth: int = 2, max_throws: int = 2):
        super().__init__(depth=depth, opponent="chance", max_throws=max_throws)
