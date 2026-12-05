# barsees

An AI agent for **Barsis**, the Syrian two-player variant of Pachisi
(COMP 3106 project). Rules follow the Jawaker rules page:
<https://blog.jawaker.com/en/barsis-rules/>, with the changes and throw
probabilities listed in [RULES.md](RULES.md).


## Board model

The board is a cross of four arms around the kitchen. Each arm is 3 lanes wide
and 8 cells long (96 track cells). The Jawaker diagram is drawn as an X; the
renderer rotates it 45 degrees so the arms point N / E / S / W.

A cell is `Cell(arm, lane, step)`. `step` 0 touches the kitchen and 7 is the
tip. `lane` 0..2 runs left to right as seen from the kitchen looking out.
The 8 safe squares (X) are at step 5 in lanes 0 and 2 of every arm. The two
"/"-marked tip cells are `N0.7` and `S0.7`.

## Running

```bash
python scripts/play.py --games 500                  # fast games, random vs random
python scripts/play.py --watch                      # watch one game move by move
python scripts/play.py --watch --step --seed 42     # press Enter per move; replayable
python scripts/play.py --silver random --gold random --watch --explain --delay 0.3
python scripts/play.py --silver expectiminimax:2 --gold heuristic --games 50
python scripts/experiments.py --list    # experiment configurations
python scripts/experiments.py           # run them all (1000 games each, parallel, resumable)
python scripts/experiments.py --summary # win rates with 95% Wilson CIs -> results/summary.csv
python scripts/render_demo.py           # all scenarios
python scripts/render_demo.py 4         # one scenario
python scripts/render_demo.py --pause   # press Enter between scenarios
python -m unittest discover -s tests    # tests
```

Requires Python 3.10+ and no third-party packages.

## Command-line options

Every script also accepts `-h` / `--help`.

### `scripts/play.py`: play or watch games

| Option | Default | Meaning |
|---|---|---|
| `--silver AGENT` | `random` | agent playing Silver (see *Agents* below) |
| `--gold AGENT` | `random` | agent playing Gold |
| `--games N` | 1 with `--watch`, else 100 | number of games |
| `--first {silver,gold,alternate}` | `alternate` | who starts; `alternate` means game *g* is started by player (seed+*g*) mod 2 |
| `--seed S` | random | seed of the first game; game *g* uses seed S+*g*, so `--seed S --games 1` replays the game that had seed S (seeds match `experiments.py`) |
| `--watch` | off | draw the board after every move |
| `--delay SECONDS` | 0.8 | pause between moves with `--watch` |
| `--step` | off | with `--watch`, wait for Enter after every move |
| `--explain` | off | with `--watch`, print each agent's reasoning (heuristic rule used, or the search's top options and values) |

### Agents

Agents are given as `name[:depth[:throws]]`:

| Agent | Meaning |
|---|---|
| `random` | picks uniformly among the legal end-of-turn positions |
| `heuristic` | priority rules: capture, then enter a piece, then advance the front piece; random tie-break |
| `expectiminimax[:depth[:throws]]` | search with the opponent as MIN |
| `expectimax[:depth[:throws]]` | same search with the opponent modelled as random (average) |

- `depth` is the number of turns searched, including the agent's own (default 2). The report's lookahead is *d* = depth - 1, so `expectiminimax:1` is *d* = 0, no lookahead.
- `throws` is the most throws per chance node (default 2). `1` gives the seven single-throw outcomes used in the depth experiments.
- Examples: `expectiminimax:3:1`, `expectimax:2`.

### `scripts/experiments.py`: run the experiments

| Option | Default | Meaning |
|---|---|---|
| `configs ...` | all | configuration names to run (see `--list`) |
| `--games N` | 1000 | games per configuration |
| `--seed S` | 0 | seed of the first game; game *g* uses seed S+*g* and is started by player (S+*g*) mod 2 |
| `--workers N` | CPU cores - 1 | parallel processes |
| `--out DIR` | `results` | output folder (per-game rows in `DIR/raw/`, summary in `DIR/summary.csv`) |
| `--list` | | list the configurations and exit |
| `--summary` | | only summarize the existing results |

Games are saved as they finish, and games already in `results/raw/` are skipped, so an interrupted run resumes when started again.

### `scripts/render_demo.py`: renderer check

| Option | Meaning |
|---|---|
| `number` | run only this scenario (1-based; default: all) |
| `--pause` | wait for Enter between scenarios |
