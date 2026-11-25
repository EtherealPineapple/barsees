"""Visual check of the text renderer: draws pawns in several positions.

Run from the repository root:

    python scripts/render_demo.py            # print every scenario
    python scripts/render_demo.py --pause    # press Enter between scenarios
    python scripts/render_demo.py 3          # print only scenario 3

The positions are hand-placed to exercise the renderer. They are not
necessarily reachable under the rules.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from barsis.board import ARM_LENGTH, Arm, Cell, Zone  # noqa: E402
from barsis.render import TextRenderer  # noqa: E402

SILVER, GOLD = 0, 1
TIP = ARM_LENGTH - 1


def all_in_base():
    return {(p, i): Zone.BASE for p in (SILVER, GOLD) for i in range(4)}


def scenario_start():
    pawns = all_in_base()
    msgs = [
        "New game. Silver starts.",
        "Silver throws 1 closed shell: Dest (10 + Khal). Throw again.",
    ]
    return "1. Start of game: all pawns in base", pawns, [], msgs


def scenario_orientation():
    # Silver pawns on the four arm tips, to check that arms, lanes and steps
    # land where board.py says they should. Gold pawns sit in Gold's own
    # middle lane (East arm, lane 1): each player can only use the middle lane
    # of their home arm (Silver = West, Gold = East), apart from its tip cell,
    # which is part of the shared loop.
    pawns = all_in_base()
    pawns[(SILVER, 0)] = Cell(Arm.NORTH, 0, TIP)  # "/" tip cell
    pawns[(SILVER, 1)] = Cell(Arm.EAST, 2, TIP)
    pawns[(SILVER, 2)] = Cell(Arm.SOUTH, 0, TIP)  # "/" tip cell
    pawns[(SILVER, 3)] = Cell(Arm.WEST, 1, TIP)  # tip of Silver's own middle lane
    pawns[(GOLD, 0)] = Cell(Arm.EAST, 1, 0)  # just entered with a Khal
    pawns[(GOLD, 1)] = Cell(Arm.EAST, 1, 4)  # in Gold's middle lane: safe
    pawns[(GOLD, 2)] = Cell(Arm.EAST, 1, TIP)  # tip of Gold's middle lane
    msgs = [
        "Orientation check: Silver pawns on the four arm tips (N0.7, E2.7, S0.7, W1.7).",
        "Gold pawns in Gold's home middle lane (E1): G1 just entered at E1.0, "
        "G2 at E1.4 is safe, G3 at E1.7 is on the tip and can be captured.",
    ]
    return "2. Orientation: tips and Gold's home lane", pawns, [], msgs


def scenario_midgame():
    pawns = all_in_base()
    pawns[(SILVER, 0)] = Cell(Arm.EAST, 0, 5)  # safe square
    pawns[(SILVER, 1)] = Cell(Arm.SOUTH, 2, 3)
    pawns[(SILVER, 2)] = Zone.KITCHEN
    pawns[(GOLD, 0)] = Cell(Arm.WEST, 2, 5)  # safe square
    pawns[(GOLD, 1)] = Cell(Arm.NORTH, 2, 2)
    pawns[(GOLD, 2)] = Cell(Arm.WEST, 0, 7)
    msgs = [
        "Gold throws 3 closed shells: move 3.",
        "Gold moves G2 from N2.5 to N2.2.",
        "Silver throws 2 closed shells: move 2.",
        "S1 is on a safe square [..] and cannot be captured.",
    ]
    return "3. Mid-game: safe squares, kitchen, base", pawns, [], msgs


def scenario_stacks_and_highlight():
    pawns = all_in_base()
    pawns[(SILVER, 0)] = Cell(Arm.EAST, 2, 4)
    pawns[(SILVER, 1)] = Cell(Arm.EAST, 2, 4)  # two Silver pawns share a cell
    pawns[(SILVER, 2)] = Cell(Arm.SOUTH, 2, 5)
    pawns[(GOLD, 0)] = Cell(Arm.SOUTH, 2, 5)  # Silver and Gold on a safe square
    pawns[(GOLD, 1)] = Cell(Arm.NORTH, 0, 6)
    targets = [Cell(Arm.EAST, 1, 7), Cell(Arm.NORTH, 2, 7), Cell(Arm.SOUTH, 2, 1)]
    msgs = [
        "Silver throws 4 closed shells: move 4.",
        "Legal targets are highlighted <..>.",
        "Two Silver pawns on one cell are NOT safe and can still be captured.",
    ] + [f"(filler message {i} to show that the zone scrolls)" for i in range(1, 6)]
    return "4. Stacks and highlighted targets", pawns, targets, msgs


def scenario_end():
    pawns = {(SILVER, i): Zone.KITCHEN for i in range(4)}
    pawns.update({(GOLD, 0): Zone.KITCHEN, (GOLD, 1): Cell(Arm.SOUTH, 0, 2),
                  (GOLD, 2): Cell(Arm.EAST, 2, 6), (GOLD, 3): Zone.BASE})
    msgs = [
        "S4 enters the kitchen with an exact throw.",
        "Silver has all 4 pawns in the kitchen. Silver wins!",
    ]
    return "5. End of game", pawns, [], msgs


SCENARIOS = [
    scenario_start,
    scenario_orientation,
    scenario_midgame,
    scenario_stacks_and_highlight,
    scenario_end,
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("number", nargs="?", type=int, help="run only this scenario (1-based)")
    parser.add_argument("--pause", action="store_true", help="wait for Enter between scenarios")
    args = parser.parse_args()

    chosen = SCENARIOS if args.number is None else [SCENARIOS[args.number - 1]]
    renderer = TextRenderer()
    for i, make in enumerate(chosen):
        title, pawns, highlight, msgs = make()
        renderer.clear_messages()
        for m in msgs:
            renderer.log(m)
        print(renderer.render(pawns, highlight=highlight, title=title))
        print()
        if args.pause and i < len(chosen) - 1:
            input("Press Enter for the next scenario...")


if __name__ == "__main__":
    main()
