"""N-Queens as propositional logic and Min-Conflicts.

Each square (row, column) has a Boolean variable. A satisfying assignment
contains exactly one queen in every row and column, with pairwise clauses
excluding shared diagonals.  The local-search representation keeps one queen
per column and searches over its row.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random
from time import perf_counter
from typing import Literal


@dataclass(frozen=True)
class CNFInstance:
    size: int
    clauses: tuple[tuple[int, ...], ...]

    @staticmethod
    def variable(row: int, column: int, size: int) -> int:
        """Return the positive SAT variable for square (row, column)."""
        if not (0 <= row < size and 0 <= column < size):
            raise IndexError("square coordinates are outside the board")
        return row * size + column + 1


@dataclass(frozen=True)
class SatResult:
    size: int
    satisfiable: bool
    board: tuple[int, ...] | None  # row index for each column
    clause_count: int
    elapsed_seconds: float


@dataclass(frozen=True)
class LocalSearchResult:
    size: int
    solved: bool
    board: tuple[int, ...] | None
    steps: int
    restarts: int
    elapsed_seconds: float


def _at_most_one_pairwise(variables: list[int]) -> list[tuple[int, int]]:
    return [(-variables[i], -variables[j])
            for i in range(len(variables))
            for j in range(i + 1, len(variables))]


def encode_nqueens_cnf(size: int) -> CNFInstance:
    """Encode N-Queens in CNF with pairwise at-most-one constraints.

    Row clauses contain one at-least-one clause plus pairwise at-most-one
    clauses. Columns and both diagonal directions use pairwise at-most-one.
    This entails exactly N queens: the N row clauses force at least N, and
    the column constraints permit at most N.
    """
    if size < 1:
        raise ValueError("board size must be positive")

    var = lambda row, col: CNFInstance.variable(row, col, size)
    clauses: list[tuple[int, ...]] = []

    # Exactly one queen in every row.
    for row in range(size):
        row_vars = [var(row, col) for col in range(size)]
        clauses.append(tuple(row_vars))
        clauses.extend(_at_most_one_pairwise(row_vars))

    # At most one queen in every column.
    for col in range(size):
        clauses.extend(_at_most_one_pairwise([var(row, col) for row in range(size)]))

    # At most one queen on each diagonal (both slopes).
    diagonals: dict[int, list[int]] = {}
    anti_diagonals: dict[int, list[int]] = {}
    for row in range(size):
        for col in range(size):
            diagonals.setdefault(row - col, []).append(var(row, col))
            anti_diagonals.setdefault(row + col, []).append(var(row, col))
    for group in (*diagonals.values(), *anti_diagonals.values()):
        clauses.extend(_at_most_one_pairwise(group))

    return CNFInstance(size, tuple(clauses))


def solve_with_glucose(size: int) -> SatResult:
    """Solve the CNF instance with PySAT's Glucose3 implementation."""
    instance = encode_nqueens_cnf(size)
    try:
        from pysat.solvers import Glucose3
    except ImportError as exc:
        raise RuntimeError(
            "PySAT is required for the Glucose3 solver. Install requirements.txt."
        ) from exc

    started = perf_counter()
    with Glucose3(bootstrap_with=[list(c) for c in instance.clauses]) as solver:
        satisfiable = solver.solve()
        model = solver.get_model() if satisfiable else None
    elapsed = perf_counter() - started

    board: tuple[int, ...] | None = None
    if model is not None:
        true_vars = {literal for literal in model if literal > 0}
        rows = []
        for col in range(size):
            selected = [row for row in range(size)
                        if CNFInstance.variable(row, col, size) in true_vars]
            if len(selected) != 1:
                raise RuntimeError("SAT model does not encode exactly one queen per column")
            rows.append(selected[0])
        board = tuple(rows)
    return SatResult(size, satisfiable, board, len(instance.clauses), elapsed)


def attacking_pair_count(rows: list[int] | tuple[int, ...]) -> int:
    """Count attacking queen pairs in a one-queen-per-column state."""
    return sum(
        rows[left] == rows[right]
        or abs(rows[left] - rows[right]) == right - left
        for left in range(len(rows))
        for right in range(left + 1, len(rows))
    )


def _column_conflicts(rows: list[int], column: int, row: int | None = None) -> int:
    candidate_row = rows[column] if row is None else row
    return sum(
        rows[other] == candidate_row
        or abs(rows[other] - candidate_row) == abs(other - column)
        for other in range(len(rows))
        if other != column
    )


def min_conflicts(
    size: int,
    *,
    heuristic: Literal["standard", "most-conflicted"] = "standard",
    max_steps: int | None = None,
    max_restarts: int = 50,
    seed: int | None = None,
) -> LocalSearchResult:
    """Solve N-Queens using Min-Conflicts with random restarts.

    ``standard`` chooses a random conflicted variable. ``most-conflicted`` is
    the proposed heuristic: choose the queen participating in the most attacks
    (randomly break ties), then assign it a minimum-conflict row (randomly
    break value ties). The restarts and randomized tie breaks avoid plateaus.
    """
    if size != 1 and size < 4:
        raise ValueError("N-Queens has no solution for N < 4 (except N=1)")
    if heuristic not in ("standard", "most-conflicted"):
        raise ValueError(f"unknown heuristic: {heuristic}")
    if max_restarts < 1:
        raise ValueError("max_restarts must be at least 1")

    rng = Random(seed)
    step_limit = max_steps if max_steps is not None else max(1000, size * 100)
    started = perf_counter()
    total_steps = 0

    for restart in range(max_restarts):
        rows = [rng.randrange(size) for _ in range(size)]
        for _ in range(step_limit + 1):
            conflicts_by_column = [_column_conflicts(rows, col) for col in range(size)]
            if not any(conflicts_by_column):
                return LocalSearchResult(size, True, tuple(rows), total_steps,
                                         restart, perf_counter() - started)

            if _ == step_limit:
                break
            if heuristic == "standard":
                conflicted = [col for col, count in enumerate(conflicts_by_column) if count]
                column = rng.choice(conflicted)
            else:
                greatest = max(conflicts_by_column)
                candidates = [col for col, count in enumerate(conflicts_by_column)
                              if count == greatest]
                column = rng.choice(candidates)

            row_scores = [_column_conflicts(rows, column, row) for row in range(size)]
            best = min(row_scores)
            best_rows = [row for row, score in enumerate(row_scores) if score == best]
            rows[column] = rng.choice(best_rows)
            total_steps += 1

    return LocalSearchResult(size, False, None, total_steps,
                             max_restarts, perf_counter() - started)


def board_as_text(rows: tuple[int, ...] | list[int]) -> str:
    """Render a solution as an ASCII chessboard."""
    n = len(rows)
    return "\n".join(" ".join("Q" if rows[col] == row else "."
                             for col in range(n)) for row in range(n))


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, nargs="?", default=8)
    parser.add_argument("--solver", choices=("glucose", "standard", "heuristic"),
                        default="glucose")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    if args.solver == "glucose":
        result = solve_with_glucose(args.n)
        print(f"Glucose3: SAT={result.satisfiable}, clauses={result.clause_count}, "
              f"time={result.elapsed_seconds:.6f}s")
    else:
        kind = "standard" if args.solver == "standard" else "most-conflicted"
        result = min_conflicts(args.n, heuristic=kind, seed=args.seed)
        print(f"Min-Conflicts ({kind}): solved={result.solved}, "
              f"steps={result.steps}, restarts={result.restarts}, "
              f"time={result.elapsed_seconds:.6f}s")
    if result.board is not None:
        print(board_as_text(result.board))


if __name__ == "__main__":
    main()
