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
