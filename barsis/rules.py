"""Legal moves for Barsis (see RULES.md sections 5-7).

Two ways to get the legal moves of a turn (tokens come from throws.py):

- end_states(state, tokens): every distinct position the player can reach by
  spending all the turn's tokens. Agents and the search pick one.
- actions(state, tokens): the single actions possible right now. Apply one
  (Action.result), then call again with Action.rest until nothing is left.
  Use this to build a turn step by step, or to explain a move.
"""

from dataclasses import dataclass

from .path import (
    BASE, BENJ_ENTRY, DEST_ENTRY, KHAL_ENTRY, KITCHEN, SAFE_AT, SAME_CELL, cell_of,
)
from .state import GameState, other
from .throws import BENJ, DEST, KHAL, token_name


def _land(state: GameState, player: int, from_index: int, target: int) -> GameState | None:
    # Move one of `player`'s pieces from `from_index` (BASE when entering) to
    # `target`, then apply captures. Returns None if the move is not allowed.
    mine = list(state.pieces[player])
    mine.remove(from_index)
    mine.append(target)
    new = state.with_pieces(player, mine)
    if target == KITCHEN:
        return new

    same = SAME_CELL[player][target]  # opponent indices on this cell
    if not same:
        return new  # a private cell: the opponent never comes here
    opp = other(player)
    theirs = state.pieces[opp]
    kept = [i for i in theirs if i not in same]
    if len(kept) == len(theirs):
        return new  # no opponent piece here
    if SAFE_AT[player][target]:
        return None  # cannot land on an X square the opponent holds
    # capture: every opponent piece on this cell goes back to base
    return new.with_pieces(opp, kept + [BASE] * (len(theirs) - len(kept)))


def step(state: GameState, player: int, from_index: int, n: int) -> GameState | None:
    # Move the piece at `from_index` forward by `n` steps, or None if illegal.
    if from_index in (BASE, KITCHEN) or from_index not in state.pieces[player]:
        return None
    target = from_index + n
    if target > KITCHEN:
        return None  # the kitchen needs an exact throw
    return _land(state, player, from_index, target)


def enter(state: GameState, player: int, target: int) -> GameState | None:
    # Bring a piece from the base to path index `target`, or None if illegal.
    if BASE not in state.pieces[player]:
        return None
    return _land(state, player, BASE, target)


def on_board(state: GameState, player: int) -> list[int]:
    # Distinct path indices of `player`'s pieces that are on the board.
    return sorted({i for i in state.pieces[player] if i not in (BASE, KITCHEN)})


def units(tokens) -> int:
    # Number of moves in these tokens: a Dest or Benj counts as 2 (the 10 or
    # 25, and the Khal), every other token as 1.
    return sum(2 if t in (DEST, BENJ) else 1 for t in tokens)


@dataclass(frozen=True)
class Action:
    # One step of a turn: spend one token, or part of a Dest/Benj.
    token: int  # the token being spent (DEST, BENJ or a number of steps)
    steps: int  # steps the moved piece goes forward (0 if no piece moves)
    from_index: int  # path index of the moved piece (BASE if no piece moves)
    entry: int  # path index where a new piece enters (BASE if none)
    player: int
    result: GameState  # position after this action (same player still to move)
    rest: tuple[int, ...]  # tokens still to spend afterwards

    @property
    def text(self) -> str:
        # Human-readable description, for messages and --explain.
        parts = []
        if self.steps:
            a = where(self.player, self.from_index)
            b = where(self.player, self.from_index + self.steps)
            parts.append(f"{a} -> {b} ({self.steps})")
        if self.entry != BASE:
            parts.append(f"new piece on {where(self.player, self.entry)}")
        name = token_name(self.token) if self.token in (DEST, BENJ) else f"{self.token} steps"
        return f"{name}: " + ", ".join(parts)


def where(player: int, index: int) -> str:
    # A path index as text: a cell name like "W1.2", or "base" / "kitchen".
    if index == BASE:
        return "base"
    if index == KITCHEN:
        return "kitchen"
    return str(cell_of(player, index))


def actions(state: GameState, tokens) -> list[Action]:
    # Every single action the player to move can take now with these tokens.
    # Empty if no token can be used.
    #
    # Building a turn greedily with actions() does not by itself enforce "use
    # as many moves as possible": an early choice can make a later token
    # unusable. end_states() does enforce it.
    player = state.to_move
    tokens = tuple(sorted(tokens))
    found: list[Action] = []

    def moves(token: int, n: int, rest: tuple[int, ...]) -> None:
        for i in on_board(state, player):
            s = step(state, player, i, n)
            if s is not None:
                found.append(Action(token, n, i, BASE, player, s, rest))

    for token in sorted(set(tokens)):
        rest = list(tokens)
        rest.remove(token)
        if token in (DEST, BENJ):
            n = abs(token)
            entry = DEST_ENTRY if token == DEST else BENJ_ENTRY
            # split the throw: use the 10/25 now and keep the Khal, or the
            # other way round
            moves(token, n, tuple(sorted(rest + [KHAL])))
            moves(token, KHAL, tuple(sorted(rest + [n])))
            # Dest/Benj entry: uses the whole throw, Khal included
            s = enter(state, player, entry)
            if s is not None:
                found.append(Action(token, 0, BASE, entry, player, s, tuple(rest)))
            # Khal entry: the 10/25 moves a piece already on the board, and
            # the Khal brings a new piece in at the home middle lane
            if BASE in state.pieces[player]:
                for i in on_board(state, player):
                    s = step(state, player, i, n)
                    s = s and enter(s, player, KHAL_ENTRY)
                    if s is not None:
                        found.append(Action(token, n, i, KHAL_ENTRY, player, s, tuple(rest)))
        else:
            moves(token, token, tuple(rest))
    return found


def end_states(state: GameState, tokens) -> set[GameState]:
    # Every distinct position reachable by spending this turn's tokens, with
    # the turn passed to the other player.
    #
    # Tokens can be spent in any order and on any piece. A token that no piece
    # can use is lost. Only the positions that use the most moves are kept,
    # which enforces "a move must be used if any piece can use it". If nothing
    # can be used, the only result is the same position (the turn passes).
    if state.is_over():
        return {state}

    # Depth-first search over (position, tokens left). The same pair is
    # reached by many different orders, so each is explored only once.
    # Moves used so far is always units(all tokens) - units(tokens left), so
    # a pair never needs exploring twice.
    #
    # Tokens are only dropped when none can be used any more. That is enough:
    # in a play that uses the most moves, nothing is usable at the end (or it
    # could have used one more).
    start = (state, tuple(sorted(tokens)))
    seen = {start}
    stack = [start]
    left_over: dict[GameState, int] = {}  # final position -> fewest moves lost
    while stack:
        s, toks = stack.pop()
        acts = actions(s, toks)
        if not acts:
            lost = units(toks)
            if left_over.get(s, lost + 1) > lost:
                left_over[s] = lost
            continue
        for a in acts:
            nxt = (a.result, a.rest)
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)

    fewest = min(left_over.values())
    return {s.next_turn() for s, lost in left_over.items() if lost == fewest}


def path_to(state: GameState, tokens, end_state: GameState) -> list[Action]:
    # The single actions that turn `state` into `end_state` (one of
    # end_states(state, tokens)). Used to show a chosen turn move by move.
    # Returns [] when the turn is a pass.
    goal = GameState(end_state.pieces, state.to_move)
    start = (state, tuple(sorted(tokens)))
    seen = {start}
    stack: list[tuple[GameState, tuple[int, ...], list[Action]]] = [(*start, [])]
    while stack:
        s, toks, done = stack.pop()
        acts = actions(s, toks)
        if not acts and s == goal:
            return done
        for a in acts:
            nxt = (a.result, a.rest)
            if nxt not in seen:
                seen.add(nxt)
                stack.append((a.result, a.rest, done + [a]))
    raise ValueError("end_state cannot be reached with these tokens")
