"""Kakuro evaluation: correctness, stability and effectiveness of the solver.

Part 1 solves the assignment boards (example 5x5, complex 9x9) and the
supplemental backtracking demo several times, validates every answer, checks
whether the board has a unique solution, and records search statistics.

Part 2 (stress / ablation) solves seeded random boards with four solver
configurations so the effect of propagation and of the Lecture 08 heuristics
can be measured on boards that actually need search.
"""

from __future__ import annotations

import argparse
import csv
import platform
import statistics
from pathlib import Path

try:
    from .generator import KakuroGenerator
    from .kakuro import (KakuroSolver, assignment_grid, count_solutions,
                         solve_with_restarts)
    from .puzzle_data import load_puzzles
except ImportError:  # direct script execution from this task folder
    from generator import KakuroGenerator
    from kakuro import (KakuroSolver, assignment_grid, count_solutions,
                        solve_with_restarts)
    from puzzle_data import load_puzzles


RESTARTS = "GAC + MRV/Degree + LCV + restarts"
CONFIGURATIONS: dict[str, dict[str, str]] = {
    RESTARTS: {},
    "GAC + MRV/Degree + LCV": {},
    "GAC + MRV/Degree": {"value_order": "ascending"},
    "GAC + static order": {"variable_order": "static", "value_order": "ascending"},
    "Plain backtracking": {"inference": "check", "variable_order": "static",
                           "value_order": "ascending"},
}


def evaluate_boards(runs: int) -> list[dict[str, object]]:
    if runs < 1:
        raise ValueError("runs must be positive")
    puzzles = load_puzzles()
    records: list[dict[str, object]] = []
    for key in ("example", "complex", "search-demo"):
        puzzle = puzzles[key]
        solvers = []
        answers = []
        for _ in range(runs):
            solver = KakuroSolver(puzzle)
            answers.append(solver.solve())
            solvers.append(solver)
        valid = [answer is not None and puzzle.is_valid_solution(answer)
                 for answer in answers]
        distinct_answers = {tuple(sorted(answer.items())) for answer in answers
                            if answer is not None}
        solutions = count_solutions(puzzle, limit=2)
        if any(valid):
            print(f"\n{puzzle.name} solution:")
            print(assignment_grid(puzzle, next(a for a in answers if a is not None)))
        times = [solver.stats.elapsed_seconds for solver in solvers]
        records.append({
            "puzzle": puzzle.name,
            "runs": runs,
            "success_rate": f"{sum(valid) / runs:.3f}",
            "variables": len(puzzle.white_cells),
            "runs_constraints": len(puzzle.runs),
            "unique_solution": "yes" if solutions == 1 else "no (>=2)",
            "identical_answers": "yes" if len(distinct_answers) == 1 else "no",
            "mean_nodes": round(statistics.mean(s.stats.nodes for s in solvers), 2),
            "mean_backtracks": round(statistics.mean(s.stats.backtracks for s in solvers), 2),
            "mean_propagations": round(statistics.mean(s.stats.propagations for s in solvers), 2),
            "mean_depth": round(statistics.mean(s.stats.max_depth for s in solvers), 2),
            "mean_time_seconds": round(statistics.mean(times), 6),
            "std_time_seconds": round(statistics.pstdev(times), 6),
            "min_time_seconds": round(min(times), 6),
            "max_time_seconds": round(max(times), 6),
        })
    return records


def stress_puzzles(count: int, sizes: tuple[int, ...]) -> list:
    puzzles = []
    for index in range(count):
        size = sizes[index % len(sizes)]
        puzzles.append(KakuroGenerator(seed=1000 + index).generate(size, size))
    return puzzles


def evaluate_ablation(count: int, node_limit: int,
                      sizes: tuple[int, ...]) -> list[dict[str, object]]:
    if count < 1:
        raise ValueError("stress count must be positive")
    puzzles = stress_puzzles(count, sizes)
    records = []
    for name, options in CONFIGURATIONS.items():
        solved = timeouts = invalid = 0
        nodes, backtracks, times = [], [], []
        for puzzle in puzzles:
            if name == RESTARTS:
                answer, stats, _ = solve_with_restarts(puzzle, node_budget=node_limit)
                limit_hit = answer is None and stats.nodes >= node_limit
            else:
                solver = KakuroSolver(puzzle, trace_limit=0, node_limit=node_limit,
                                      **options)
                answer, stats = solver.solve(), solver.stats
                limit_hit = solver.limit_reached
            if answer is not None:
                if puzzle.is_valid_solution(answer):
                    solved += 1
                else:
                    invalid += 1
            elif limit_hit:
                timeouts += 1
            nodes.append(stats.nodes)
            backtracks.append(stats.backtracks)
            times.append(stats.elapsed_seconds)
        records.append({
            "configuration": name,
            "boards": len(puzzles),
            "sizes": " ".join(f"{s}x{s}" for s in sizes),
            "mean_variables": round(statistics.mean(len(p.white_cells) for p in puzzles), 2),
            "node_limit": node_limit,
            "solved": solved,
            "hit_node_limit": timeouts,
            "invalid_answers": invalid,
            "mean_nodes": round(statistics.mean(nodes), 2),
            "median_nodes": statistics.median(nodes),
            "mean_backtracks": round(statistics.mean(backtracks), 2),
            "mean_time_seconds": round(statistics.mean(times), 6),
            "median_time_seconds": round(statistics.median(times), 6),
            "max_time_seconds": round(max(times), 6),
        })
    return records


def write_csv(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def print_table(records: list[dict[str, object]]) -> None:
    columns = list(records[0])
    print(" | ".join(columns))
    for row in records:
        print(" | ".join(str(row[column]) for column in columns))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5,
                        help="repetitions for every assignment board")
    parser.add_argument("--csv", type=Path, default=Path("results/kakuro.csv"))
    parser.add_argument("--stress", type=int, default=40,
                        help="number of random boards for the ablation (0 = skip)")
    parser.add_argument("--sizes", type=int, nargs="+", default=[6, 8, 10, 12])
    parser.add_argument("--node-limit", type=int, default=20000)
    parser.add_argument("--ablation-csv", type=Path,
                        default=Path("results/kakuro_ablation.csv"))
    args = parser.parse_args()

    print(f"Python {platform.python_version()} on {platform.platform()}")
    records = evaluate_boards(args.runs)
    write_csv(args.csv, records)
    print("\nAssignment boards")
    print_table(records)
    print(f"CSV written to {args.csv.resolve()}")

    if args.stress > 0:
        ablation = evaluate_ablation(args.stress, args.node_limit, tuple(args.sizes))
        write_csv(args.ablation_csv, ablation)
        print("\nStress / ablation on random boards")
        print_table(ablation)
        print(f"CSV written to {args.ablation_csv.resolve()}")


if __name__ == "__main__":
    main()
