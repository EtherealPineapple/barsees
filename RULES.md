# Barsis rules as implemented

This file is the rule set the engine follows.

## 1. Board

- The board is a cross of four arms around a centre square, the **kitchen**.
  Each arm is 3 lanes wide and 8 cells long, so 96 cells in total.
- **Safe squares (X):** 8 in total, two per arm, on the 6th cell from the
  kitchen in both outer lanes.
- **"/" squares:** one corner cell at the tip of two of the arms.

### Coordinates

The traditional cloth is drawn as an X. We rotate it 45 degrees so the arms
point North / East / South / West. A cell is written `<arm><lane>.<step>`:

- **arm:** `N`, `E`, `S` or `W`
- **step:** 0 (next to the kitchen) to 7 (the tip)
- **lane:** 0, 1 or 2, from left to right when standing in the kitchen looking
  out along the arm. Lane 1 is the **middle lane**.

In these coordinates the X squares are `N0.5 N2.5 E0.5 E2.5 S0.5 S2.5 W0.5 W2.5`
and the "/" squares are `N0.7` and `S0.7`.

## 2. Players and pieces

- Two players, **Silver** and **Gold**, with 4 pieces each. All pieces start
  off the board, in the player's **base**.
- Each player sits at a side of the X so that the near arm on their **left has
  no "/"** and the near arm on their **right has the "/"**.
  - The left arm is the player's **home arm**.

| Player | Home arm (left) | Right arm | Base corner (as drawn) |
|---|---|---|---|
| Silver | `W` | `S` ("/" at `S0.7`) | NW |
| Gold | `E` | `N` ("/" at `N0.7`) | SE |

## 3. Path

Pieces move **counter-clockwise** around the cross (as drawn in our N/E/S/W
layout). With this direction the Dest and Benj entry squares (section 5) are
exactly 10 and 25 steps from the Khal entry square, which matches the throw
values.

Each player follows a fixed path of 84 positions (index 0 to 83). `H` is the
home arm, and `A`, `B`, `C` are the next three arms counter-clockwise
(Silver: `S`, `E`, `N`; Gold: `N`, `W`, `S`).

| Index | Cells | Notes |
|---|---|---|
| 0–7 | `H1.0` → `H1.7` | out along the home middle lane; 0 is the Khal entry square |
| 8–15 | `H0.7` → `H0.0` | in along lane 0 of the home arm; 10 = `H0.5` is the Dest entry square (X) |
| 16–32 | `A2.0` → `A2.7`, `A1.7`, `A0.7` → `A0.0` | right arm; 25 = `A0.7` is the Benj entry square ("/") |
| 33–49 | same pattern on `B` | |
| 50–66 | same pattern on `C` | |
| 67–74 | `H2.0` → `H2.7` | out along lane 2 of the home arm |
| 75–82 | `H1.7` → `H1.0` | back down the home middle lane |
| 83 | kitchen | finished |

- Every piece goes round the whole loop before it can enter the kitchen.
- **Home middle lane:** a player only ever uses the middle lane of their own
  home arm. Other middle lanes are only crossed at their tip cell (step 7),
  which is part of the shared loop.
  - The same lane is used to leave (indices 0–7) and to come home
    (indices 75–82), so the same cell can hold a piece going out and a piece
    coming back.

## 4. Throws

Six cowrie shells are thrown. Each lands **open** or **closed**; the throw is
named by the number of closed shells.

| Closed shells | Name | Move | Throw again? |
|---|---|---|---|
| 0 | Shakkeh | 6 | yes |
| 1 | Dest | 10 + Khal | yes |
| 2 | Dawaq | 2 | no |
| 3 | Three | 3 | no |
| 4 | Four | 4 | no |
| 5 | Benj | 25 + Khal | yes |
| 6 | Bara | 12 | yes |

- **Khal** is an extra move of 1 that comes with Dest and Benj. It is a
  separate move from the 10 or 25, and can be given to a different piece
  (except when the throw is used to enter a piece, see section 5).

### Probabilities

Assume each shell is independently open or closed with probability 1/2. The
number of closed shells is then Binomial(6, 1/2):

P(k closed) = C(6, k) / 2^6 = C(6, k) / 64

| Closed shells | Name | Ways C(6, k) | Probability | Percent |
|---|---|---|---|---|
| 0 | Shakkeh | 1 | 1/64 | 1.5625% |
| 1 | Dest | 6 | 6/64 = 3/32 | 9.375% |
| 2 | Dawaq | 15 | 15/64 | 23.4375% |
| 3 | Three | 20 | 20/64 = 5/16 | 31.25% |
| 4 | Four | 15 | 15/64 | 23.4375% |
| 5 | Benj | 6 | 6/64 = 3/32 | 9.375% |
| 6 | Bara | 1 | 1/64 | 1.5625% |
| | **Total** | **64** | **1** | **100%** |

Useful consequences:

- **Throw again** (Shakkeh, Dest, Benj or Bara): 14/64 = 7/32 = **21.875%**.
  A normal throw (2, 3 or 4) ends the throwing: 50/64 = 78.125%.
- **Khal** (Dest or Benj): 12/64 = 3/16 = 18.75% per throw.
- **Throws per turn:** the number of throws is geometric:
  P(n throws) = (7/32)^(n-1) × (25/32). The expected number of throws per turn
  is 1 / (25/32) = 32/25 = **1.28**.
  - P(at least 2 throws) = 21.9%, P(at least 3) = 4.8%, P(at least 4) = 1.05%.
- **Expected steps per throw:** 189/32 ≈ 5.91, plus 3/16 for Khal. Per turn
  that is about **7.8 steps**. A player needs 4 × 84 = 336 steps to finish, so
  a game lasts at least about 43 turns per player, before captures and wasted
  throws.

Real cowrie shells are not fair coins, so these numbers are a modelling
assumption.

## 5. Entering a piece

There are three ways to bring a piece from the base onto the board:

| Method | Uses | New piece goes to | Path index |
|---|---|---|---|
| **Dest entry** | the whole Dest (10 + Khal) | the X square on the home arm (`H0.5`) | 10 |
| **Benj entry** | the whole Benj (25 + Khal) | the "/" square on the right arm (`A0.7`) | 25 |
| **Khal entry** | the Khal of a Dest or Benj | first cell of the home middle lane (`H1.0`) | 0 |

- **Dest and Benj entry use up the Khal.** Placing the piece on the board is
  what the Khal pays for, so after a Dest or Benj entry no Khal move is left
  from that throw.
- **Khal entry condition:** a piece may enter with Khal only if the 10 or 25 of
  the same throw is used to move a **different piece that is already on the
  board**. Otherwise, use Dest entry or Benj entry.
- A player never has to enter a piece; entering is one legal way to use a
  Dest, Benj or Khal.
- Dest entry is blocked if an opponent piece is on that X square (section 7).
- A Benj entry onto the "/" square captures any opponent pieces there.

## 6. A turn

1. Throw the shells. After Shakkeh, Dest, Benj or Bara, throw again. Stop after
   a normal throw (2, 3 or 4).
   - Throws are capped at **10 per turn**, so search stays finite. The cap is
     reached with probability about 1 in 870,000.
2. Then spend all the moves collected, one at a time, in any order, each on any
   piece.
3. A move must be used if any piece can legally use it. Moves no piece can use
   are lost.
4. If no move can be used at all, the turn passes.

## 7. Moving, safety and capturing

- **Exact finish:** a piece enters the kitchen (index 83) only with an exact
  move. A move that would go past the kitchen is not allowed.
- **Stacking:** several of a player's own pieces may share a cell. A stack is
  **not** safe and can be captured.
- **Passing over** any piece is allowed.
- **Capture:** landing exactly on a cell with opponent pieces sends **all** of
  them back to their base, unless the cell is safe.
- **Safe cells:**
  - X squares: pieces there cannot be captured, and the opponent **cannot land**
    on an X square they hold.
  - Home middle lane, steps 0–6 (indices 0–6 and 76–82): the opponent's path
    never reaches these cells, so pieces there are always safe. The tip cell
    `H1.7` is on the shared loop and is **not** safe.

## 8. Winning

The game ends as soon as one player has all 4 pieces in the kitchen. That
player wins.
