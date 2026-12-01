"""Run the experiments from the proposal and summarize them with 95% Wilson
confidence intervals.

Run from the repository root:

    python scripts/experiments.py --list                  # show the configurations
    python scripts/experiments.py                         # run all of them, 1000 games each
    python scripts/experiments.py d1_vs_random --games 200
    python scripts/experiments.py --summary               # only print/write the summary

Every configuration is a match "agent A (Silver) vs agent B (Gold)". Game g
uses seed SEED + g and starts with player (SEED + g) % 2, so the first move
alternates and any single game can be replayed and watched with

    python scripts/play.py --silver A --gold B --seed SEED+g --watch

Results are written one row per game to results/raw/<config>.csv as games
finish, so an interrupted run continues where it stopped when started again.
results/summary.csv holds one row per configuration.

Depth naming: the proposal's lookahead d counts the turns searched after the
agent's own move; the code's depth counts every turn in the tree, so
proposal d = code depth - 1 (d0 = expectiminimax:1, ..., d3 = expectiminimax:4).
The depth ablation uses chance nodes of a single throw (the seven cowrie
outcomes), written as the ":1" in "expectiminimax:2:1".
"""

import argparse
import csv
import math
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from barsis.agents import make_agent  # noqa: E402
from barsis.game import play_game  # noqa: E402

# name -> (agent A, agent B). A always plays Silver.
CONFIGS = {
    # reference: both players move at random (chance-only null model)
    "null_random_vs_random": ("random", "random"),
    # sanity check of the rule-based baseline
    "heuristic_vs_random": ("heuristic", "random"),
    # depth ablation, proposal d = 0..3
    **{f"d{d}_vs_random": (f"expectiminimax:{d + 1}:1", "random") for d in range(4)},
    **{f"d{d}_vs_heuristic": (f"expectiminimax:{d + 1}:1", "heuristic") for d in range(4)},
    # extras: opponent modelled as random, and chance nodes of up to 2 throws
    "expectimax_d1_vs_heuristic": ("expectimax:2:1", "heuristic"),
    "throws2_d1_vs_heuristic": ("expectiminimax:2:2", "heuristic"),
}

FIELDS = ["seed", "first", "a_won", "turns", "a_decisions", "a_seconds", "seconds"]
Z = 1.96  # 95% confidence


def wilson(wins: int, n: int) -> tuple[float, float]:
    # 95% Wilson score interval for a win rate of wins/n. Unlike the normal
    # approximation it stays inside [0, 1] and keeps its coverage near 0% and
    # 100%, where our matchups against the random agent are.
    if n == 0:
        return 0.0, 1.0
    p = wins / n
    centre = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return centre - half, centre + half


class Timed:
    # Wraps an agent to count its decisions and the time spent making them.
    def __init__(self, agent):
        self.agent = agent
        self.name = agent.name
        self.decisions = 0
        self.seconds = 0.0

    def choose(self, state, tokens, options, rng):
        start = time.perf_counter()
        choice = self.agent.choose(state, tokens, options, rng)
        self.seconds += time.perf_counter() - start
        self.decisions += 1
        return choice


def run_game(task: tuple[str, str, str, int]) -> tuple[str, dict]:
    # One game in a worker process. Agents are built fresh for every game, so
    # games do not depend on each other.
    config, a_spec, b_spec, seed = task
    a = Timed(make_agent(a_spec))
    start = time.perf_counter()
    result = play_game((a, make_agent(b_spec)), random.Random(seed), first=seed % 2)
    return config, {
        "seed": seed, "first": result.first, "a_won": int(result.winner == 0),
        "turns": result.turns, "a_decisions": a.decisions,
        "a_seconds": round(a.seconds, 4), "seconds": round(time.perf_counter() - start, 4),
    }


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def run(configs: list[str], games: int, seed: int, workers: int, out: Path) -> None:
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    tasks = []
    for name in configs:
        done = {int(r["seed"]) for r in read_rows(raw / f"{name}.csv")}
        a_spec, b_spec = CONFIGS[name]
        tasks += [(name, a_spec, b_spec, s) for s in range(seed, seed + games) if s not in done]
    if not tasks:
        print("nothing to run: all games already in", raw)
        return

    files, writers = {}, {}
    for name in configs:
        path = raw / f"{name}.csv"
        new = not path.exists()
        files[name] = path.open("a", newline="")
        writers[name] = csv.DictWriter(files[name], FIELDS)
        if new:
            writers[name].writeheader()

    print(f"running {len(tasks)} games on {workers} workers")
    start = time.time()
    try:
        # a fresh process per game frees the search caches (deep searches use a lot of memory)
        with Pool(workers, maxtasksperchild=1) as pool:
            for k, (name, row) in enumerate(pool.imap_unordered(run_game, tasks), 1):
                writers[name].writerow(row)
                files[name].flush()
                if k % 50 == 0 or k == len(tasks):
                    print(f"  {k}/{len(tasks)} games, {time.time() - start:.0f}s", flush=True)
    finally:
        for f in files.values():
            f.close()


def summarize(out: Path) -> None:
    lines = []
    for name, (a_spec, b_spec) in CONFIGS.items():
        rows = read_rows(out / "raw" / f"{name}.csv")
        if not rows:
            continue
        n = len(rows)
        wins = sum(int(r["a_won"]) for r in rows)
        lo, hi = wilson(wins, n)
        first = [r for r in rows if r["first"] == "0"]
        decisions = sum(int(r["a_decisions"]) for r in rows)
        lines.append({
            "config": name, "agent_a": a_spec, "agent_b": b_spec, "games": n,
            "a_wins": wins, "a_win_rate": round(wins / n, 4),
            "ci95_low": round(lo, 4), "ci95_high": round(hi, 4),
            "a_win_rate_moving_first": round(sum(int(r["a_won"]) for r in first) / len(first), 4)
            if first else "",
            "mean_turns": round(sum(int(r["turns"]) for r in rows) / n, 1),
            "a_ms_per_decision": round(1000 * sum(float(r["a_seconds"]) for r in rows)
                                       / max(decisions, 1), 2),
            "seconds_per_game": round(sum(float(r["seconds"]) for r in rows) / n, 3),
        })
    if not lines:
        print("no results yet")
        return
    with (out / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(lines[0]))
        w.writeheader()
        w.writerows(lines)

    print(f"\n{'config':<28}{'games':>6}{'A wins':>9}   {'95% CI':<15}{'ms/move':>9}{'s/game':>8}")
    for r in lines:
        ci = f"[{100 * r['ci95_low']:.1f}, {100 * r['ci95_high']:.1f}]"
        print(f"{r['config']:<28}{r['games']:>6}{100 * r['a_win_rate']:>8.1f}%   {ci:<15}"
              f"{r['a_ms_per_decision']:>9.1f}{r['seconds_per_game']:>8.2f}")
    print(f"\nwritten to {out / 'summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("configs", nargs="*", help="configurations to run (default: all)")
    parser.add_argument("--games", type=int, default=1000, help="games per configuration")
    parser.add_argument("--seed", type=int, default=0, help="seed of the first game")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                        help="parallel processes (default: CPU cores - 1)")
    parser.add_argument("--out", type=Path, default=ROOT / "results", help="output folder")
    parser.add_argument("--list", action="store_true", help="list the configurations and exit")
    parser.add_argument("--summary", action="store_true", help="only summarize existing results")
    args = parser.parse_args()

    if args.list:
        for name, (a, b) in CONFIGS.items():
            print(f"{name:<28}{a} vs {b}")
        return
    unknown = [c for c in args.configs if c not in CONFIGS]
    if unknown:
        parser.error(f"unknown configuration(s): {', '.join(unknown)} (see --list)")
    if not args.summary:
        run(args.configs or list(CONFIGS), args.games, args.seed, args.workers, args.out)
    summarize(args.out)


if __name__ == "__main__":
    main()
