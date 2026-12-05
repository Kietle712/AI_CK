"""Solve both assignment Kakuro boards and repeat the complex-case evaluation."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

try:
    from .kakuro import KakuroSolver, assignment_grid
    from .puzzle_data import load_puzzles
except ImportError:  # direct script execution from this task folder
    from kakuro import KakuroSolver, assignment_grid
    from puzzle_data import load_puzzles


def evaluate(runs: int) -> list[dict[str, object]]:
    if runs < 1:
        raise ValueError("runs must be positive")
    puzzles = load_puzzles()
    records: list[dict[str, object]] = []
    for key in ("example", "complex", "search-demo"):
        outcomes = []
        for _ in range(runs if key == "complex" else 1):
            solver = KakuroSolver(puzzles[key])
            answer = solver.solve()
            outcomes.append((solver, answer))
        solved = [answer is not None for _, answer in outcomes]
        if any(solved):
            print(f"\n{puzzles[key].name} solution:")
            print(assignment_grid(puzzles[key], next(
                answer for _, answer in outcomes if answer is not None)))
        records.append({
            "puzzle": puzzles[key].name,
            "runs": len(outcomes),
            "success_rate": f"{sum(solved) / len(solved):.3f}",
            "variables": len(puzzles[key].white_cells),
            "runs_constraints": len(puzzles[key].runs),
            "mean_nodes": round(statistics.mean(solver.stats.nodes for solver, _ in outcomes), 2),
            "mean_backtracks": round(statistics.mean(solver.stats.backtracks for solver, _ in outcomes), 2),
            "mean_propagations": round(statistics.mean(solver.stats.propagations for solver, _ in outcomes), 2),
            "mean_depth": round(statistics.mean(solver.stats.max_depth for solver, _ in outcomes), 2),
            "mean_time_seconds": round(statistics.mean(
                solver.stats.elapsed_seconds for solver, _ in outcomes), 6),
        })
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5,
                        help="repeat count for the complex 9x9 case")
    parser.add_argument("--csv", type=Path, default=Path("kakuro_results.csv"))
    args = parser.parse_args()
    records = evaluate(args.runs)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print("\nPuzzle | success | variables | runs | nodes | backtracks | "
          "reductions | depth | mean seconds")
    for row in records:
        print(f"{row['puzzle']} | {row['success_rate']} | {row['variables']} | "
              f"{row['runs_constraints']} | {row['mean_nodes']} | "
              f"{row['mean_backtracks']} | {row['mean_propagations']} | "
              f"{row['mean_depth']} | {row['mean_time_seconds']}")
    print(f"CSV written to {args.csv.resolve()}")


if __name__ == "__main__":
    main()
