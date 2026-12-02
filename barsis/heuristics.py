"""Evaluation function: how good a position is for one player.

evaluate(state, player) = score(player) - score(opponent), where a player's
score adds up, for each of their pieces:

    progress   +1 per step travelled along the path (index + 1)
    on board   +W_ENTERED for being on the board at all (entering is hard:
               it needs a Dest or a Benj)
    kitchen    a finished piece counts as the full path plus W_KITCHEN
    safe       +W_SAFE for standing on an X square
    risk       - W_RISK * P(hit next turn) * (progress the piece would lose)

P(hit next turn) is estimated from single opponent throws: for each opponent
piece behind ours on the shared loop, at distance d, the chance that one throw
can move it exactly d steps (see HIT_PROB). A piece on the opponent's Benj
entry square ("/") is also at risk from a Benj entry.

The weights are module constants so they are easy to tune and to discuss in
the report.
"""

from .path import BASE, BENJ_ENTRY, KITCHEN, SAFE_AT, SAME_CELL
from .state import GameState, other
from .throws import BENJ, DEST, KHAL, THROWS

W_ENTERED = 5.0
W_KITCHEN = 15.0
W_SAFE = 4.0
W_RISK = 1.0
WIN = 10_000.0  # value of a won game (used by the search)


def _reach(token: int) -> set[int]:
    # Distances one throw can move a single piece.
    if token in (DEST, BENJ):
        n = abs(token)
        return {n, KHAL, n + KHAL}
    return {token}


# HIT_PROB[d]: chance that one throw can move a piece exactly d steps.
HIT_PROB: dict[int, float] = {}
for _t in THROWS:
    for _d in _reach(_t.token):
        HIT_PROB[_d] = HIT_PROB.get(_d, 0.0) + _t.prob
MAX_REACH = max(HIT_PROB)

BENJ_ENTRY_PROB = next(t.prob for t in THROWS if t.token == BENJ)


def hit_risk(state: GameState, player: int, index: int) -> float:
    # Rough chance that `player`'s piece at `index` is captured on the
    # opponent's next turn.
    if index in (BASE, KITCHEN) or SAFE_AT[player][index]:
        return 0.0
    targets = SAME_CELL[player][index]  # where this cell is on the opponent's path
    if not targets:
        return 0.0  # private cell
    theirs = state.pieces[other(player)]
    miss = 1.0
    if BENJ_ENTRY in targets and BASE in theirs:  # we sit on their Benj entry
        miss *= 1.0 - BENJ_ENTRY_PROB
    for j in theirs:
        if j in (BASE, KITCHEN):
            continue  # base pieces only threaten by entering (handled above)
        for t in targets:
            if 0 < t - j <= MAX_REACH:
                miss *= 1.0 - HIT_PROB.get(t - j, 0.0)
    return 1.0 - miss


def score(state: GameState, player: int) -> float:
    total = 0.0
    for i in state.pieces[player]:
        if i == BASE:
            continue
        if i == KITCHEN:
            total += KITCHEN + 1 + W_ENTERED + W_KITCHEN
            continue
        progress = i + 1
        total += progress + W_ENTERED
        if SAFE_AT[player][i]:
            total += W_SAFE
        total -= W_RISK * hit_risk(state, player, i) * (progress + W_ENTERED)
    return total


def evaluate(state: GameState, player: int) -> float:
    # How good `state` is for `player` (positive = better than the opponent).
    winner = state.winner()
    if winner is not None:
        return WIN if winner == player else -WIN
    return score(state, player) - score(state, other(player))
