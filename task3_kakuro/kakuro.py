"""Kakuro as a CSP with generalized constraint propagation and backtracking.

Each white square is a variable with domain {1,...,9}. Every across/down run
constrains its values to be distinct and to sum to the clue. The propagator
keeps only values that participate in at least one valid tuple for each run;
search uses MRV, degree tie-breaking, and least-constraining-value ordering.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from random import Random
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


@lru_cache(maxsize=None)
def run_combinations(length: int, target: int) -> tuple[frozenset[int], ...]:
    """All sets of ``length`` distinct digits 1-9 whose sum is ``target``."""
    if length < 1 or length > 9:
        return ()
    return tuple(frozenset(combo) for combo in combinations(range(1, 10), length)
                 if sum(combo) == target)


def _perfect_matching(domains: list[set[int]]) -> list[int] | None:
    """Give every position a different digit from its domain, or ``None``.

    Kuhn's augmenting-path algorithm on the bipartite graph positions-digits.
    """
    owner: dict[int, int] = {}  # digit -> position

    def augment(position: int, seen: set[int]) -> bool:
        for digit in domains[position]:
            if digit in seen:
                continue
            seen.add(digit)
            if digit not in owner or augment(owner[digit], seen):
                owner[digit] = position
                return True
        return False

    for position in range(len(domains)):
        if not augment(position, set()):
            return None
    result = [0] * len(domains)
    for digit, position in owner.items():
        result[position] = digit
    return result


def run_support(length: int, target: int,
                domains: list[set[int]]) -> list[set[int]]:
    """Values of each run cell that appear in some legal completion of the run.

    A digit ``v`` is supported at position ``i`` iff there is an ordered tuple
    of distinct digits summing to ``target`` that uses ``v`` at ``i`` and
    respects every other domain. Such a tuple is a combination of digits plus a
    perfect matching of positions to those digits, so instead of enumerating
    up to 9! ordered tuples the function checks at most 126 combinations with a
    small matching test. The result equals filtering ``valid_run_tuples``.
    """
    support: list[set[int]] = [set() for _ in domains]
    for combo in run_combinations(length, target):
        restricted = [values & combo for values in domains]
        if any(not values for values in restricted):
            continue
        if _perfect_matching(restricted) is None:
            continue
        for index, values in enumerate(restricted):
            for value in values - support[index]:
                others = [other - {value} for j, other in enumerate(restricted)
                          if j != index]
                matching = _perfect_matching(others)
                if matching is None:
                    continue
                # Every pair in this full assignment is supported as well.
                support[index].add(value)
                positions = [j for j in range(len(restricted)) if j != index]
                for position, digit in zip(positions, matching):
                    support[position].add(digit)
    return support


class KakuroSolver:
    """Backtracking search over Kakuro domains.

    The default configuration is the one used in the report: generalized arc
    consistency (GAC) after every assignment, MRV with degree tie-breaking,
    and least-constraining-value ordering. The other options exist only for
    the ablation experiment and can be switched off one at a time:

    * ``inference``: ``"gac"`` or ``"check"`` (no domain pruning, only a
      consistency check of the assigned cells of every run);
    * ``variable_order``: ``"mrv"`` (MRV + degree) or ``"static"`` (row-major);
    * ``value_order``: ``"lcv"`` or ``"ascending"``;
    * ``node_limit``: stop and report failure after this many search nodes;
    * ``tie_seed``: break MRV ties at random with this seed (used by
      ``solve_with_restarts``); ``None`` keeps the deterministic order.
    """

    INFERENCES = ("gac", "check")
    VARIABLE_ORDERS = ("mrv", "static")
    VALUE_ORDERS = ("lcv", "ascending")

    def __init__(self, puzzle: KakuroPuzzle, *, trace_limit: int = 20000,
                 inference: str = "gac", variable_order: str = "mrv",
                 value_order: str = "lcv", node_limit: int | None = None,
                 tie_seed: int | None = None) -> None:
        if inference not in self.INFERENCES:
            raise ValueError(f"inference must be one of {self.INFERENCES}")
        if variable_order not in self.VARIABLE_ORDERS:
            raise ValueError(f"variable_order must be one of {self.VARIABLE_ORDERS}")
        if value_order not in self.VALUE_ORDERS:
            raise ValueError(f"value_order must be one of {self.VALUE_ORDERS}")
        if node_limit is not None and node_limit < 1:
            raise ValueError("node_limit must be positive")
        self.puzzle = puzzle
        self.trace_limit = trace_limit
        self.inference = inference
        self.variable_order = variable_order
        self.value_order = value_order
        self.node_limit = node_limit
        self.random = Random(tie_seed) if tie_seed is not None else None
        self.initial_domains: DomainMap = {cell: set(range(1, 10))
                                           for cell in puzzle.white_cells}
        self.peers: dict[Cell, frozenset[Cell]] = {
            cell: frozenset(other for run in puzzle.runs if cell in run.cells
                            for other in run.cells if other != cell)
            for cell in puzzle.white_cells
        }
        self.trace: list[TraceEvent] = []
        self.stats = SolverStats()
        self.solution: dict[Cell, int] | None = None
        self.limit_reached = False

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
        self.limit_reached = False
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
                supports = run_support(len(run.cells), run.target,
                                       [domains[cell] for cell in run.cells])
                if any(not values for values in supports):
                    self._emit("contradiction", domains, depth=depth,
                               detail=f"No legal tuple for {run.label}")
                    return False
                for index, cell in enumerate(run.cells):
                    support = supports[index]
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

    def _check(self, domains: DomainMap, depth: int) -> bool:
        """Consistency check without pruning (baseline for the ablation).

        Only cells whose domain is a single value count as assigned. A run is
        rejected if two assigned cells repeat a digit, if the assigned sum
        already exceeds the clue, or if a fully assigned run misses the clue.
        """
        for run in self.puzzle.runs:
            assigned = [next(iter(domains[cell])) for cell in run.cells
                        if len(domains[cell]) == 1]
            total = sum(assigned)
            if (len(set(assigned)) != len(assigned) or total > run.target
                    or (len(assigned) == len(run.cells) and total != run.target)):
                self._emit("contradiction", domains, depth=depth,
                           detail=f"Assignment violates {run.label}")
                return False
        return True

    def _peers(self, cell: Cell) -> frozenset[Cell]:
        return self.peers[cell]

    def _select_variable(self, domains: DomainMap) -> Cell:
        unassigned = [cell for cell in self.puzzle.white_cells if len(domains[cell]) > 1]
        if self.variable_order == "static":
            return unassigned[0]  # white_cells is stored in row-major order
        # MRV first; break ties by the number of still-unassigned neighbours.
        def key(cell: Cell) -> tuple[int, int]:
            return (len(domains[cell]),
                    -sum(len(domains[other]) > 1 for other in self.peers[cell]))
        if self.random is None:
            return min(unassigned, key=lambda cell: (key(cell), cell))
        best = min(key(cell) for cell in unassigned)
        return self.random.choice([cell for cell in unassigned if key(cell) == best])

    def _order_values(self, cell: Cell, domains: DomainMap) -> list[int]:
        if self.value_order == "ascending":
            return sorted(domains[cell])
        peers = self.peers[cell]
        # Least-constraining value: prefer the digit present in the fewest
        # remaining neighbour domains, with ascending order as deterministic tie-break.
        return sorted(domains[cell], key=lambda value: (
            sum(value in domains[other] for other in peers), value
        ))

    def _search(self, domains: DomainMap, depth: int) -> DomainMap | None:
        if self.node_limit is not None and self.stats.nodes >= self.node_limit:
            self.limit_reached = True
            return None
        current = self._copy(domains)
        self.stats.nodes += 1
        self.stats.max_depth = max(self.stats.max_depth, depth)
        consistent = (self._propagate(current, depth) if self.inference == "gac"
                      else self._check(current, depth))
        if not consistent:
            # The rejected value is counted once, by the caller, as a backtrack.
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
            if self.limit_reached:
                return None
            self.stats.backtracks += 1
            self._emit("backtrack", current, variable=cell, value=value, depth=depth,
                       detail=f"Restore domains after rejecting {value}")
        return None


def solve_with_restarts(puzzle: KakuroPuzzle, *, node_budget: int = 50000,
                        first_limit: int = 100, seed: int = 0,
                        **options: str) -> tuple[dict[Cell, int] | None, SolverStats, int]:
    """GAC + MRV + LCV search with randomized restarts.

    Chronological backtracking can thrash: a wrong early value may only be
    refuted deep in the tree, after many unrelated choices. Each restart runs
    the normal solver with a doubled node limit and a new random MRV
    tie-break. Returns ``(answer, combined statistics, restarts used)``.
    """
    total = SolverStats()
    started = perf_counter()
    limit, attempt = first_limit, 0
    answer = None
    while total.nodes < node_budget:
        solver = KakuroSolver(puzzle, trace_limit=0, tie_seed=seed + attempt,
                              node_limit=min(limit, node_budget - total.nodes), **options)
        answer = solver.solve()
        total.nodes += solver.stats.nodes
        total.backtracks += solver.stats.backtracks
        total.propagations += solver.stats.propagations
        total.max_depth = max(total.max_depth, solver.stats.max_depth)
        if answer is not None or not solver.limit_reached:
            break  # solved, or proven unsatisfiable
        limit *= 2
        attempt += 1
    total.solved = answer is not None
    total.elapsed_seconds = perf_counter() - started
    return answer, total, attempt


def count_solutions(puzzle: KakuroPuzzle, limit: int = 2) -> int:
    """Count solutions up to ``limit`` with GAC + MRV search (no tracing).

    ``count_solutions(p) == 1`` proves that the puzzle has a unique answer.
    """
    solver = KakuroSolver(puzzle, trace_limit=0)
    found = 0

    def explore(domains: DomainMap) -> None:
        nonlocal found
        current = solver._copy(domains)
        if found >= limit or not solver._propagate(current, 0):
            return
        if all(len(values) == 1 for values in current.values()):
            assignment = {cell: next(iter(values)) for cell, values in current.items()}
            if puzzle.is_valid_solution(assignment):
                found += 1
            return
        cell = solver._select_variable(current)
        for value in sorted(current[cell]):
            child = solver._copy(current)
            child[cell] = {value}
            explore(child)
            if found >= limit:
                return

    explore(solver._copy(solver.initial_domains))
    return found


def is_valid_solution(puzzle: KakuroPuzzle, assignment: dict[Cell, int]) -> bool:
    return puzzle.is_valid_solution(assignment)


def assignment_grid(puzzle: KakuroPuzzle, assignment: dict[Cell, int]) -> str:
    rows = []
    for r in range(puzzle.height):
        rows.append(" ".join(str(assignment[(r, c)]) if (r, c) in assignment
                              else puzzle.tokens[r][c]
                              for c in range(puzzle.width)))
    return "\n".join(rows)

