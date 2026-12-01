"""Agents that play Barsis.

Every agent answers one question: given the position and this turn's throws,
which of the legal end positions does it pick?

    class MyAgent(Agent):
        name = "mine"

        def choose(self, state, tokens, options, rng):
            return max(options, key=my_heuristic)

The searching agents (expectiminimax, expectimax) live in search.py.
To make an agent available in scripts/play.py, add it to _agents() at the
bottom of this file.
"""

import random

from .path import BASE, KITCHEN
from .state import GameState, other


class Agent:
    name = "base"

    def choose(
        self,
        state: GameState,
        tokens: tuple[int, ...],
        options: list[GameState],
        rng: random.Random,
    ) -> GameState:
        # Pick one position from `options`.
        #
        # state    position before the move (state.to_move is this agent)
        # tokens   this turn's throws, as tokens (see throws.py)
        # options  end_states(state, tokens) as a sorted list, never empty;
        #          each option already has the turn passed to the opponent
        # rng      random generator to use, so games can be replayed by seed
        raise NotImplementedError

    def explain(self) -> list[str]:
        # Lines describing the last decision, shown with --explain
        # (e.g. chosen value, nodes searched, search time). Optional.
        return []


class RandomAgent(Agent):
    # Picks any legal end position, uniformly at random. Baseline.
    name = "random"

    def choose(self, state, tokens, options, rng):
        return rng.choice(options)


class HeuristicAgent(Agent):
    # Fixed priority rules, with no search and no evaluation function. The
    # "competent rule-follower" baseline. Among all legal end positions of
    # the turn, prefer in this order:
    #
    #   1. capture:  the one that sends the most opponent pieces home
    #   2. enter:    then the one that brings the most new pieces onto the board
    #   3. advance:  then the one that moves the most-advanced piece furthest
    #                (pieces compared from the front piece backwards)
    #
    # Each rule only breaks ties left by the rules above it. Options that are
    # still equal after all three are chosen between at random.
    name = "heuristic"

    def __init__(self):
        self._last: list[str] = []

    def choose(self, state, tokens, options, rng):
        me = state.to_move
        opp = other(me)

        def captures(option):
            before = sum(i not in (BASE, KITCHEN) for i in state.pieces[opp])
            after = sum(i not in (BASE, KITCHEN) for i in option.pieces[opp])
            return before - after

        def entered(option):
            return state.pieces[me].count(BASE) - option.pieces[me].count(BASE)

        def advance(option):
            # Front piece first, so a bigger tuple means the leaders went
            # further. Equal leaders fall through to the next piece.
            return tuple(sorted(option.pieces[me], reverse=True))

        def key(option):
            return (captures(option), entered(option), advance(option))

        best_key = max(key(o) for o in options)
        best = [o for o in options if key(o) == best_key]
        choice = rng.choice(best)

        caught, came_in, _ = best_key
        if caught:
            rule = f"capture ({caught} piece{'s' if caught > 1 else ''})"
        elif came_in:
            rule = f"enter ({came_in} new piece{'s' if came_in > 1 else ''})"
        else:
            rule = "advance the most-advanced piece"
        self._last = [f"rule: {rule}; {len(best)} of {len(options)} options tied"]
        return choice

    def explain(self) -> list[str]:
        return self._last


def _agents() -> dict:
    # Imported here because search.py itself imports Agent from this file.
    from .search import ExpectimaxAgent, ExpectiminimaxAgent

    return {
        "random": RandomAgent,
        "heuristic": HeuristicAgent,
        "expectiminimax": ExpectiminimaxAgent,
        "expectimax": ExpectimaxAgent,
    }


AGENT_HELP = ("random | heuristic | expectiminimax[:depth[:throws]] | "
              "expectimax[:depth[:throws]] (depth = turns searched, default 2; "
              "throws = most throws per chance node, default 2)")


def make_agent(spec: str) -> Agent:
    # Build an agent from a name like "random", "heuristic",
    # "expectiminimax:3" or "expectiminimax:3:1" (depth 3, 1 throw per
    # chance node).
    name, _, arg = spec.partition(":")
    agents = _agents()
    if name not in agents:
        raise ValueError(f"unknown agent {name!r}; choose from: {AGENT_HELP}")
    try:
        args = [int(a) for a in arg.split(":")] if arg else []
        return agents[name](**dict(zip(("depth", "max_throws"), args)))
    except (TypeError, ValueError):
        raise ValueError(f"bad agent {spec!r}; choose from: {AGENT_HELP}") from None
