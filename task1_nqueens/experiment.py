"""Run the N-Queens clause-count, Glucose3, and Min-Conflicts experiments."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

try:
    from .nqueens import encode_nqueens_cnf, min_conflicts, solve_with_glucose
except ImportError:  # direct script execution from this task folder
    from nqueens import encode_nqueens_cnf, min_conflicts, solve_with_glucose


def run_experiments(sizes: list[int], trials: int, seed: int) -> list[dict[str, object]]:
    if any(size < 4 for size in sizes):
        raise ValueError("all experiment sizes must satisfy N >= 4")
    records: list[dict[str, object]] = []
    for size in sizes:
        sat = solve_with_glucose(size)
        records.append({
            "N": size, "algorithm": "Glucose3", "trials": 1,
            "success_rate": int(sat.satisfiable), "clauses": sat.clause_count,
            "mean_steps": "", "mean_restarts": "",
            "mean_time_seconds": f"{sat.elapsed_seconds:.9f}",
        })
        expected_clauses = len(encode_nqueens_cnf(size).clauses)
        if expected_clauses != sat.clause_count:
            raise RuntimeError("inconsistent CNF clause count")

        for label, heuristic in (("Min-Conflicts", "standard"),
                                  ("Min-Conflicts (most-conflicted)", "most-conflicted")):
            outcomes = [min_conflicts(size, heuristic=heuristic,
                                      seed=seed + size * 1009 + trial)
                        for trial in range(trials)]
            successes = [item for item in outcomes if item.solved]
            records.append({
                "N": size, "algorithm": label, "trials": trials,
                "success_rate": f"{len(successes) / trials:.3f}",
                "clauses": "",
                "mean_steps": round(statistics.mean(x.steps for x in outcomes), 2),
                "mean_restarts": round(statistics.mean(x.restarts for x in outcomes), 2),
                "mean_time_seconds": f"{statistics.mean(x.elapsed_seconds for x in outcomes):.9f}",
            })
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int,
                        default=[4, 8, 12, 16, 20, 24, 32])
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--csv", type=Path, default=Path("nqueens_results.csv"))
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")

    records = run_experiments(args.sizes, args.trials, args.seed)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print("N, algorithm, success rate, clauses, mean steps, mean restarts, mean time (s)")
    for row in records:
        print(", ".join(str(row[key]) for key in (
            "N", "algorithm", "success_rate", "clauses", "mean_steps",
            "mean_restarts", "mean_time_seconds")))
    print(f"CSV written to {args.csv.resolve()}")


if __name__ == "__main__":
    main()
