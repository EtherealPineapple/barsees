"""Play Barsis games between two agents, either fast or watched move by move.

Run from the repository root:

    python scripts/play.py                                   # 100 fast games, random vs random
    python scripts/play.py --silver random --gold random --games 1000
    python scripts/play.py --watch                           # watch one game
    python scripts/play.py --watch --delay 0.3               # faster
    python scripts/play.py --watch --step                    # press Enter for every move
    python scripts/play.py --watch --explain --seed 42       # replay the game with seed 42

    python scripts/play.py --silver expectiminimax:2 --gold heuristic --games 50

Agents are built by make_agent() in barsis/agents.py.
"""

import argparse
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.agents import AGENT_HELP, make_agent  # noqa: E402
from barsis.game import Observer, play_game  # noqa: E402
from barsis.path import BASE, KITCHEN, cell_of  # noqa: E402
from barsis.render import DEFAULT_PLAYERS, TextRenderer  # noqa: E402
from barsis.rules import path_to  # noqa: E402
from barsis.state import other  # noqa: E402
from barsis.throws import TURN_CAP, token_name  # noqa: E402

NAMES = [p.name for p in DEFAULT_PLAYERS]


class Watcher(Observer):
    # Draws the board after every throw and every single move, then waits.
    #
    # The game state stores pieces without identities (sorted indices), so the
    # watcher keeps its own {(player, pawn): path index} map. That way pawn S2
    # stays S2 for the whole game and you can follow it.

    def __init__(self, delay: float, step: bool, explain: bool):
        self.delay = delay
        self.step = step
        self.explain = explain
        self.renderer = TextRenderer(message_lines=8)
        self.ids: dict[tuple[int, int], int] = {}
        self.title = ""

    # ------------------------------------------------------------ helpers
    def pause(self) -> None:
        if self.step:
            if input("Enter = next, q = quit: ").strip().lower() == "q":
                raise SystemExit(0)
        else:
            time.sleep(self.delay)

    def draw(self, highlight=None) -> None:
        pawns = {key: cell_of(key[0], index) for key, index in self.ids.items()}
        self.renderer.show(pawns, clear=True, highlight=highlight, title=self.title)

    def pawn_at(self, player: int, index: int) -> tuple[int, int]:
        # Some pawn of `player` at this path index (any one, if stacked).
        return next(k for k, i in sorted(self.ids.items()) if k[0] == player and i == index)

    def label(self, key: tuple[int, int]) -> str:
        return f"{DEFAULT_PLAYERS[key[0]].symbol}{key[1] + 1}"

    # ------------------------------------------------------------ observer
    def game_started(self, state, agents):
        self.agents = agents
        self.ids = {(p, k): BASE for p in range(2) for k in range(4)}
        self.title = f"{NAMES[0]} ({agents[0].name}) vs {NAMES[1]} ({agents[1].name})"
        self.renderer.clear_messages()
        self.renderer.log(f"New game. {NAMES[state.to_move]} starts.")
        self.draw()
        self.pause()

    def threw(self, state, turn, throws):
        player = state.to_move
        self.title = (f"Turn {turn}: {NAMES[player]} ({self.agents[player].name}) to move"
                      f"   [{NAMES[0]} {self.agents[0].name} vs {NAMES[1]} {self.agents[1].name}]")
        shown = ", ".join(f"{t.name} ({t.closed} closed)" for t in throws)
        self.renderer.log(f"{NAMES[player]} throws: {shown}")
        if len(throws) == TURN_CAP and throws[-1].again:
            self.renderer.log(f"  ({TURN_CAP}-throw cap reached)")
        moves = ", ".join(token_name(t.token) for t in throws)
        self.renderer.log(f"  Moves to spend: {moves}")
        self.draw()
        self.pause()

    def moved(self, before, tokens, after, agent, asked):
        player = before.to_move
        opp = other(player)
        if self.explain and asked:
            for line in agent.explain():
                self.renderer.log(f"  [{agent.name}] {line}")

        steps = path_to(before, tokens, after)
        if not steps:
            self.renderer.log(f"{NAMES[player]} cannot move. Turn passes.")
            self.draw()
            self.pause()
            return

        current = before
        for a in steps:
            highlight = []
            moved = []
            if a.steps:
                key = self.pawn_at(player, a.from_index)
                self.ids[key] = a.from_index + a.steps
                moved.append(key)
            if a.entry != BASE:
                key = self.pawn_at(player, BASE)
                self.ids[key] = a.entry
                moved.append(key)
            for key in moved:
                if self.ids[key] != KITCHEN:
                    highlight.append(cell_of(player, self.ids[key]))

            # captured opponent pawns: indices that disappeared from their side
            gone = Counter(current.pieces[opp]) - Counter(a.result.pieces[opp])
            captured = []
            for index, count in gone.items():
                for _ in range(count):
                    key = self.pawn_at(opp, index)
                    self.ids[key] = BASE
                    captured.append(self.label(key))

            text = f"{NAMES[player]} {' '.join(self.label(k) for k in moved)}: {a.text}"
            if any(self.ids[k] == KITCHEN for k in moved):
                text += ". Reaches the kitchen!"
            if captured:
                text += f". Captures {' '.join(captured)}!"
            self.renderer.log(text)
            self.draw(highlight)
            self.pause()
            current = a.result

    def game_over(self, state, result):
        self.renderer.log(f"{NAMES[result.winner]} ({self.agents[result.winner].name}) wins "
                          f"after {result.turns} turns!")
        self.draw()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--silver", default="random", help=f"agent for Silver: {AGENT_HELP}")
    parser.add_argument("--gold", default="random", help=f"agent for Gold: {AGENT_HELP}")
    parser.add_argument("--games", type=int, help="number of games (default 1 with --watch, else 100)")
    parser.add_argument("--first", choices=["silver", "gold", "alternate"], default="alternate",
                        help="who starts each game (default: alternate)")
    parser.add_argument("--seed", type=int,
                        help="seed of the first game; game g uses seed+g, so --seed S --games 1 "
                             "replays exactly the game that had seed S (also in experiments.py)")
    parser.add_argument("--watch", action="store_true", help="draw the board after every move")
    parser.add_argument("--delay", type=float, default=0.8, help="seconds between moves with --watch")
    parser.add_argument("--step", action="store_true", help="with --watch, wait for Enter after every move")
    parser.add_argument("--explain", action="store_true", help="with --watch, show what agents report")
    args = parser.parse_args()

    games = args.games or (1 if args.watch else 100)
    seed = args.seed if args.seed is not None else random.randrange(10**6)
    try:
        agents = (make_agent(args.silver), make_agent(args.gold))
    except ValueError as e:
        parser.error(str(e))
    observer = Watcher(args.delay, args.step, args.explain) if args.watch else None

    wins = [0, 0]
    turns = 0
    start = time.time()
    for g in range(games):
        # every game has its own seed, so any single game can be replayed
        game_seed = seed + g
        first = {"silver": 0, "gold": 1}.get(args.first, game_seed % 2)
        result = play_game(agents, random.Random(game_seed), first=first, observer=observer)
        wins[result.winner] += 1
        turns += result.turns
        if args.watch and g < games - 1:
            input("Game over. Press Enter for the next game...")

    elapsed = time.time() - start
    print()
    print(f"seeds {seed}..{seed + games - 1}: {games} game(s) in {elapsed:.1f}s, {turns / games:.1f} turns per game")
    for p in (0, 1):
        print(f"  {NAMES[p]:<6} ({agents[p].name}): {wins[p]} wins ({100 * wins[p] / games:.1f}%)")


if __name__ == "__main__":
    main()
