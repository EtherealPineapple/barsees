"""The game state: where every piece is and whose turn it is.

Each player's pieces are stored as a sorted tuple of 4 path indices (see
path.py). Sorting means pieces are interchangeable: two positions that differ
only in which piece is which are the same GameState. That makes duplicate
positions equal and lets GameState be used as a dictionary key (e.g. in a
transposition table).
"""

from dataclasses import dataclass

from .path import BASE, KITCHEN, cell_of
from .render import PAWNS_PER_PLAYER, Pawns

NUM_PLAYERS = 2


@dataclass(frozen=True)
class GameState:
    pieces: tuple[tuple[int, ...], ...]  # pieces[player] = sorted path indices
    to_move: int  # player whose turn it is

    @staticmethod
    def initial(first: int = 0) -> "GameState":
        base = (BASE,) * PAWNS_PER_PLAYER
        return GameState((base,) * NUM_PLAYERS, first)

    def winner(self) -> int | None:
        # The player with all pieces in the kitchen, or None if the game is on.
        for player, mine in enumerate(self.pieces):
            if all(i == KITCHEN for i in mine):
                return player
        return None

    def is_over(self) -> bool:
        return self.winner() is not None

    def with_pieces(self, player: int, indices) -> "GameState":
        # A copy where `player`'s pieces are replaced (and re-sorted).
        pieces = list(self.pieces)
        pieces[player] = tuple(sorted(indices))
        return GameState(tuple(pieces), self.to_move)

    def next_turn(self) -> "GameState":
        # A copy with the turn passed to the other player.
        return GameState(self.pieces, other(self.to_move))

    def to_pawns(self) -> Pawns:
        # Convert to the {(player, pawn): Location} dict used by TextRenderer.
        return {
            (player, k): cell_of(player, index)
            for player, mine in enumerate(self.pieces)
            for k, index in enumerate(mine)
        }


def other(player: int) -> int:
    return 1 - player
