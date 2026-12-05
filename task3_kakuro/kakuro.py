"""Kakuro as a CSP with generalized constraint propagation and backtracking.

Each white square is a variable with domain {1,...,9}. Every across/down run
constrains its values to be distinct and to sum to the clue. The propagator
keeps only values that participate in at least one valid tuple for each run;
search uses MRV, degree tie-breaking, and least-constraining-value ordering.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from time import perf_counter

Cell = tuple[int, int]
DomainMap = dict[Cell, set[int]]


@dataclass(frozen=True)
class Run:
    direction: str  # "across" or "down"
    clue_cell: Cell
    target: int
    cells: tuple[Cell, ...]

    @property
    def label(self) -> str:
        r, c = self.clue_cell
        return f"{self.direction.title()} clue {self.target} at ({r + 1},{c + 1})"


@dataclass(frozen=True)
class KakuroPuzzle:
    name: str
    tokens: tuple[tuple[str, ...], ...]
    white_cells: tuple[Cell, ...]
    clues: dict[Cell, tuple[int | None, int | None]]  # across, down
    runs: tuple[Run, ...]

    @property
    def height(self) -> int:
        return len(self.tokens)

    @property
    def width(self) -> int:
        return len(self.tokens[0])

    @classmethod
    def from_ascii(cls, text: str, *, name: str = "Kakuro") -> "KakuroPuzzle":
        rows = [line.split() for line in text.strip().splitlines() if line.strip()]
        if not rows or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("Kakuro board must be a nonempty rectangle")
        white: list[Cell] = []
        clues: dict[Cell, tuple[int | None, int | None]] = {}
        for r, row in enumerate(rows):
            for c, token in enumerate(row):
                if token == "W":
                    white.append((r, c))
                    continue
                if token == "#":
                    continue
                across = down = None
                for clue in token.split("/"):
                    if len(clue) < 2 or clue[0] not in "AD" or not clue[1:].isdigit():
                        raise ValueError(f"invalid Kakuro token {token!r} at {(r, c)}")
                    value = int(clue[1:])
                    if clue[0] == "A":
                        across = value
                    else:
                        down = value
                clues[(r, c)] = (across, down)

        white_set = set(white)
        runs: list[Run] = []
        for (r, c), (across, down) in clues.items():
            if across is not None:
                cells = []
                col = c + 1
                while (r, col) in white_set:
                    cells.append((r, col))
                    col += 1
                if not cells:
                    raise ValueError(f"across clue at {(r, c)} has no answer cells")
                runs.append(Run("across", (r, c), across, tuple(cells)))
            if down is not None:
                cells = []
                row = r + 1
                while (row, c) in white_set:
                    cells.append((row, c))
                    row += 1
                if not cells:
                    raise ValueError(f"down clue at {(r, c)} has no answer cells")
                runs.append(Run("down", (r, c), down, tuple(cells)))

        puzzle = cls(name, tuple(tuple(row) for row in rows), tuple(white),
                     clues, tuple(runs))
        puzzle._validate_structure()
        return puzzle

    def _validate_structure(self) -> None:
        covered = {cell for run in self.runs for cell in run.cells}
        missing = set(self.white_cells) - covered
        if missing:
            raise ValueError(f"white cells without an across/down run: {sorted(missing)}")
        for cell in self.white_cells:
            if not any(run.direction == "across" and cell in run.cells for run in self.runs):
                raise ValueError(f"white cell {cell} is missing an across run")
            if not any(run.direction == "down" and cell in run.cells for run in self.runs):
                raise ValueError(f"white cell {cell} is missing a down run")
        for run in self.runs:
            length = len(run.cells)
            if length > 9 or not (length * (length + 1) // 2
                                  <= run.target
                                  <= length * (19 - length) // 2):
                raise ValueError(f"impossible clue {run.label} for run length {length}")

    def is_valid_solution(self, assignment: dict[Cell, int]) -> bool:
        if set(assignment) != set(self.white_cells):
            return False
        if any(value not in range(1, 10) for value in assignment.values()):
            return False
        return all(
            sum(assignment[cell] for cell in run.cells) == run.target
            and len({assignment[cell] for cell in run.cells}) == len(run.cells)
            for run in self.runs
        )


@dataclass(frozen=True)
class TraceEvent:
    kind: str
    variable: Cell | None
    value: int | None
    depth: int
    detail: str
    domains: dict[Cell, tuple[int, ...]]


@dataclass
class SolverStats:
    solved: bool = False
    nodes: int = 0
    backtracks: int = 0
    propagations: int = 0
    max_depth: int = 0
    elapsed_seconds: float = 0.0


@lru_cache(maxsize=None)
def valid_run_tuples(length: int, target: int) -> tuple[tuple[int, ...], ...]:
    """All distinct-digit ordered tuples of a run's length and sum."""
    if length < 1 or length > 9:
        return ()
    output: list[tuple[int, ...]] = []

    def generate(prefix: tuple[int, ...], remaining: tuple[int, ...], total: int) -> None:
        slots = length - len(prefix)
        if slots == 0:
            if total == 0:
                output.append(prefix)
            return
        if len(remaining) < slots:
            return
        if sum(remaining[:slots]) > total or sum(remaining[-slots:]) < total:
            return
        for index, digit in enumerate(remaining):
            after = remaining[:index] + remaining[index + 1:]
            rest = total - digit
            need = slots - 1
            if need and (len(after) < need or sum(after[:need]) > rest
                         or sum(after[-need:]) < rest):
                continue
            generate(prefix + (digit,), after, rest)

    generate((), tuple(range(1, 10)), target)
    return tuple(output)


class KakuroSolver:
    def __init__(self, puzzle: KakuroPuzzle, *, trace_limit: int = 20000) -> None:
        self.puzzle = puzzle
        self.trace_limit = trace_limit
        self.initial_domains: DomainMap = {cell: set(range(1, 10))
                                           for cell in puzzle.white_cells}
        self.trace: list[TraceEvent] = []
        self.stats = SolverStats()
        self.solution: dict[Cell, int] | None = None

    @staticmethod
    def _copy(domains: DomainMap) -> DomainMap:
        return {cell: set(values) for cell, values in domains.items()}

    def _emit(self, kind: str, domains: DomainMap, *, variable: Cell | None = None,
              value: int | None = None, depth: int = 0, detail: str = "") -> None:
        if len(self.trace) >= self.trace_limit:
            return
        snapshot = {cell: tuple(sorted(values)) for cell, values in domains.items()}
        self.trace.append(TraceEvent(kind, variable, value, depth, detail, snapshot))

    def solve(self) -> dict[Cell, int] | None:
        self.trace.clear()
        self.stats = SolverStats()
        self.solution = None
        started = perf_counter()
        self._emit("start", self.initial_domains, detail="Initial domains: 1-9")
        result = self._search(self._copy(self.initial_domains), depth=0)
        self.stats.elapsed_seconds = perf_counter() - started
        self.stats.solved = result is not None
        if result is not None:
            self.solution = {cell: next(iter(values)) for cell, values in result.items()}
            if not self.puzzle.is_valid_solution(self.solution):
                raise RuntimeError("solver produced an invalid Kakuro assignment")
            self._emit("solved", result, detail="All run constraints are satisfied")
        return self.solution

    def _propagate(self, domains: DomainMap, depth: int) -> bool:
        changed = True
        while changed:
            changed = False
            for run in self.puzzle.runs:
                candidates = valid_run_tuples(len(run.cells), run.target)
                supported = [values for values in candidates
                             if all(value in domains[cell]
                                    for cell, value in zip(run.cells, values))]
                if not supported:
                    self._emit("contradiction", domains, depth=depth,
                               detail=f"No legal tuple for {run.label}")
                    return False
                for index, cell in enumerate(run.cells):
                    support = {values[index] for values in supported}
                    reduced = domains[cell] & support
                    if reduced != domains[cell]:
                        removed = sorted(domains[cell] - reduced)
                        domains[cell] = reduced
                        self.stats.propagations += 1
                        self._emit("propagate", domains, variable=cell, depth=depth,
                                   detail=f"{run.label}; removed {removed}")
                        if not reduced:
                            return False
                        changed = True
        return True

    def _peers(self, cell: Cell) -> set[Cell]:
        return {other for run in self.puzzle.runs if cell in run.cells
                for other in run.cells if other != cell}

    def _select_variable(self, domains: DomainMap) -> Cell:
        unassigned = [cell for cell in self.puzzle.white_cells if len(domains[cell]) > 1]
        peers = {cell: self._peers(cell) for cell in unassigned}
        # MRV first; break ties by the number of still-unassigned neighbours.
        return min(unassigned, key=lambda cell: (
            len(domains[cell]),
            -sum(len(domains[other]) > 1 for other in peers[cell]),
            cell,
        ))

    def _order_values(self, cell: Cell, domains: DomainMap) -> list[int]:
        peers = self._peers(cell)
        # Least-constraining value: prefer the digit present in the fewest
        # remaining neighbour domains, with ascending order as deterministic tie-break.
        return sorted(domains[cell], key=lambda value: (
            sum(value in domains[other] for other in peers), value
        ))

    def _search(self, domains: DomainMap, depth: int) -> DomainMap | None:
        current = self._copy(domains)
        self.stats.nodes += 1
        self.stats.max_depth = max(self.stats.max_depth, depth)
        if not self._propagate(current, depth):
            self.stats.backtracks += 1
            return None
        if all(len(current[cell]) == 1 for cell in self.puzzle.white_cells):
            assignment = {cell: next(iter(current[cell])) for cell in self.puzzle.white_cells}
            return current if self.puzzle.is_valid_solution(assignment) else None

        cell = self._select_variable(current)
        for value in self._order_values(cell, current):
            child = self._copy(current)
            child[cell] = {value}
            self._emit("guess", child, variable=cell, value=value, depth=depth,
                       detail=f"Try {value} at ({cell[0] + 1},{cell[1] + 1})")
            answer = self._search(child, depth + 1)
            if answer is not None:
                return answer
            self.stats.backtracks += 1
            self._emit("backtrack", current, variable=cell, value=value, depth=depth,
                       detail=f"Restore domains after rejecting {value}")
        return None


def is_valid_solution(puzzle: KakuroPuzzle, assignment: dict[Cell, int]) -> bool:
    return puzzle.is_valid_solution(assignment)


def assignment_grid(puzzle: KakuroPuzzle, assignment: dict[Cell, int]) -> str:
    rows = []
    for r in range(puzzle.height):
        rows.append(" ".join(str(assignment[(r, c)]) if (r, c) in assignment
                              else puzzle.tokens[r][c]
                              for c in range(puzzle.width)))
    return "\n".join(rows)

