"""Cowrie-shell throws, their moves and their probabilities.

A throw is described by how many of the 6 shells land closed (0..6). Each
shell is assumed to be open or closed with probability 1/2, so the number of
closed shells is Binomial(6, 1/2). See RULES.md section 4.

The rules engine works with *tokens*, one per throw:

    2, 3, 4, 6, 12   a plain move of that many steps
    DEST (-10)       10 steps + Khal
    BENJ (-25)       25 steps + Khal
    KHAL (1)         the 1-step Khal, once a Dest or Benj has been split

Negative tokens are the throws that come with a Khal; abs(token) gives
their number of steps.
"""

import random
from dataclasses import dataclass
from math import comb

SHELLS = 6
TURN_CAP = 10  # most throws allowed in one turn

DEST = -10
BENJ = -25
KHAL = 1


@dataclass(frozen=True)
class Throw:
    closed: int  # number of closed shells
    name: str
    token: int  # what the rules engine receives (see the module comment)
    again: bool  # True if the player throws again
    prob: float  # chance of this throw


def _throw(closed: int, name: str, token: int, again: bool) -> Throw:
    return Throw(closed, name, token, again, comb(SHELLS, closed) / 2**SHELLS)


# THROWS[closed] describes the throw with that many closed shells.
THROWS: tuple[Throw, ...] = (
    _throw(0, "Shakkeh", 6, True),
    _throw(1, "Dest", DEST, True),
    _throw(2, "Dawaq", 2, False),
    _throw(3, "Three", 3, False),
    _throw(4, "Four", 4, False),
    _throw(5, "Benj", BENJ, True),
    _throw(6, "Bara", 12, True),
)


def token_name(token: int) -> str:
    if token == DEST:
        return "Dest (10 + Khal)"
    if token == BENJ:
        return "Benj (25 + Khal)"
    if token == KHAL:
        return "Khal (1)"
    return str(token)


def roll_turn(rng: random.Random, cap: int = TURN_CAP) -> list[Throw]:
    # The throws of one real turn: keep throwing until a normal throw (2, 3 or 4)
    # or until `cap` throws have been made.
    weights = [t.prob for t in THROWS]
    throws: list[Throw] = []
    while len(throws) < cap:
        t = rng.choices(THROWS, weights=weights)[0]
        throws.append(t)
        if not t.again:
            break
    return throws


def turn_outcomes(max_throws: int = 3) -> dict[tuple[int, ...], float]:
    # The chance node of a turn, for search.
    #
    # Returns {sorted tuple of tokens: probability}. The order of throws does
    # not matter (the moves can be spent in any order), so sequences with the
    # same tokens are merged. The search only looks at up to `max_throws`
    # throws: a special throw at the last level simply ends the sequence, so
    # the probabilities still add up to 1.
    outcomes: dict[tuple[int, ...], float] = {}

    def expand(tokens: tuple[int, ...], p: float) -> None:
        for t in THROWS:
            new = tokens + (t.token,)
            q = p * t.prob
            if t.again and len(new) < max_throws:
                expand(new, q)
            else:
                key = tuple(sorted(new))
                outcomes[key] = outcomes.get(key, 0.0) + q

    expand((), 1.0)
    return outcomes
