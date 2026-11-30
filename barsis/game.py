"""The game loop: two agents play one game of Barsis.

play_game() is used both for fast batches of games (experiments) and for
watching a game. Watching is done by passing an Observer, which is told about
every throw and every chosen move; without one nothing is drawn and games run
as fast as the rules engine allows.
"""

import random
from dataclasses import dataclass

from .agents import Agent
from .rules import end_states
from .state import GameState
from .throws import Throw, roll_turn

MAX_TURNS = 5000  # safety net; random games take about 100 turns


@dataclass
class GameResult:
    winner: int  # 0 = Silver, 1 = Gold
    turns: int  # turns played, both players together
    first: int  # player who started


class Observer:
    # Gets told what happens during a game. All methods do nothing by
    # default; override the ones you need (see scripts/play.py).

    def game_started(self, state: GameState, agents: tuple[Agent, Agent]) -> None:
        pass

    def threw(self, state: GameState, turn: int, throws: list[Throw]) -> None:
        pass

    def moved(self, before: GameState, tokens: tuple[int, ...], after: GameState,
              agent: Agent, asked: bool) -> None:
        # asked is False when the move was forced (only one option), so the
        # agent was not consulted and agent.explain() is not about this move.
        pass

    def game_over(self, state: GameState, result: GameResult) -> None:
        pass


def play_game(
    agents: tuple[Agent, Agent],
    rng: random.Random,
    first: int = 0,
    observer: Observer | None = None,
) -> GameResult:
    # Play one game. agents[0] is Silver, agents[1] is Gold.
    observer = observer or Observer()
    state = GameState.initial(first)
    observer.game_started(state, agents)

    turns = 0
    while not state.is_over():
        if turns >= MAX_TURNS:
            raise RuntimeError(f"game did not finish in {MAX_TURNS} turns")
        turns += 1
        throws = roll_turn(rng)
        observer.threw(state, turns, throws)

        tokens = tuple(sorted(t.token for t in throws))
        options = sorted(end_states(state, tokens), key=lambda s: s.pieces)
        agent = agents[state.to_move]
        asked = len(options) > 1
        if not asked:
            choice = options[0]  # forced move or pass: no need to ask
        else:
            choice = agent.choose(state, tokens, options, rng)
            if choice not in options:
                raise ValueError(f"agent {agent.name!r} chose an illegal position")

        observer.moved(state, tokens, choice, agent, asked)
        state = choice

    result = GameResult(state.winner(), turns, first)
    observer.game_over(state, result)
    return result
