"""Seeded generator of random, guaranteed-solvable Kakuro boards.

The generator is used only for the stress/ablation experiment. It builds a
random black/white layout in which every white cell belongs to an across run
and a down run of length 2..9, fills the white cells with a random assignment
that has distinct digits in every run, and writes the resulting sums as clues.
Because the clues are computed from a real assignment, every generated board
has at least one solution. Uniqueness is NOT enforced, so the solver may
return a different (but still valid) answer than the hidden one.
"""

from __future__ import annotations

from random import Random

try:
    from .kakuro import Cell, KakuroPuzzle
except ImportError:  # direct script execution from this task folder
    from kakuro import Cell, KakuroPuzzle


class KakuroGenerator:
    def __init__(self, seed: int) -> None:
        self.seed = seed
        self.random = Random(seed)

    def _layout(self, height: int, width: int, black_ratio: float) -> set[Cell]:
        white = {(r, c) for r in range(1, height) for c in range(1, width)
                 if self.random.random() >= black_ratio}
        changed = True
        while changed:
            changed = False
            for r, c in sorted(white):
                if (r, c) not in white:
                    continue
                for dr, dc in ((0, 1), (1, 0)):
                    run = self._run_through(white, (r, c), dr, dc)
                    if len(run) < 2:
                        white.discard((r, c))
                        changed = True
                        break
                    if len(run) > 9:
                        middle = run[len(run) // 2]
                        white.discard(middle)
                        changed = True
                        break
        return white

    @staticmethod
    def _run_through(white: set[Cell], cell: Cell, dr: int, dc: int) -> list[Cell]:
        r, c = cell
        while (r - dr, c - dc) in white:
            r, c = r - dr, c - dc
        run = []
        while (r, c) in white:
            run.append((r, c))
            r, c = r + dr, c + dc
        return run

    def _fill(self, white: set[Cell]) -> dict[Cell, int] | None:
        cells = sorted(white)
        peers = {cell: set(self._run_through(white, cell, 0, 1)
                           + self._run_through(white, cell, 1, 0)) - {cell}
                 for cell in cells}
        values: dict[Cell, int] = {}
        budget = [20000]

        def assign(index: int) -> bool:
            if index == len(cells):
                return True
            budget[0] -= 1
            if budget[0] < 0:
                return False
            cell = cells[index]
            used = {values[p] for p in peers[cell] if p in values}
            digits = [d for d in range(1, 10) if d not in used]
            self.random.shuffle(digits)
            for digit in digits:
                values[cell] = digit
                if assign(index + 1):
                    return True
                del values[cell]
            return False

        return values if assign(0) else None

    def generate(self, height: int, width: int, *, black_ratio: float = 0.25,
                 min_white: int = 8, attempts: int = 200) -> KakuroPuzzle:
        if height < 3 or width < 3:
            raise ValueError("board must be at least 3 by 3")
        for _ in range(attempts):
            white = self._layout(height, width, black_ratio)
            if len(white) < min_white:
                continue
            values = self._fill(white)
            if values is None:
                continue
            return self._to_puzzle(height, width, white, values)
        raise RuntimeError("could not generate a board; relax the parameters")

    def _to_puzzle(self, height: int, width: int, white: set[Cell],
                   values: dict[Cell, int]) -> KakuroPuzzle:
        rows = []
        for r in range(height):
            tokens = []
            for c in range(width):
                if (r, c) in white:
                    tokens.append("W")
                    continue
                parts = []
                if (r, c + 1) in white:
                    run = self._run_through(white, (r, c + 1), 0, 1)
                    parts.append(f"A{sum(values[x] for x in run)}")
                if (r + 1, c) in white:
                    run = self._run_through(white, (r + 1, c), 1, 0)
                    parts.append(f"D{sum(values[x] for x in run)}")
                tokens.append("/".join(parts) if parts else "#")
            rows.append(" ".join(tokens))
        name = f"Random {height}x{width} seed {self.seed}"
        puzzle = KakuroPuzzle.from_ascii("\n".join(rows), name=name)
        if not puzzle.is_valid_solution(values):
            raise RuntimeError("generator produced inconsistent clues")
        return puzzle
