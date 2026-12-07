"""Unit tests for the Kakuro CSP solver.

Run from the source folder:  python -m unittest task3_kakuro.test_kakuro -v
"""

from __future__ import annotations

import random
import unittest

from .generator import KakuroGenerator
from .experiment import stress_puzzles
from .kakuro import (KakuroPuzzle, KakuroSolver, count_solutions, run_support,
                     solve_with_restarts, valid_run_tuples)
from .puzzle_data import load_puzzles

# Expected answers, written row by row for the white cells only.
EXAMPLE_ANSWER = [[8, 4], [9, 3, 1, 8], [5, 1, 2, 3], [9, 7]]
COMPLEX_ANSWER = [
    [5, 9, 8], [1, 2],
    [2, 7, 1, 3, 4, 6, 5],
    [8, 6], [1, 2, 8, 9],
    [9, 8], [3, 2, 8, 9],
    [9, 8, 6, 5], [7, 5],
    [3, 4, 5, 2], [4, 2],
    [9, 3, 7, 1, 6, 8, 5],
    [7, 9], [1, 4, 3],
]


def reference_support(length: int, target: int,
                      domains: list[set[int]]) -> list[set[int]]:
    support = [set() for _ in domains]
    for values in valid_run_tuples(length, target):
        if all(value in domain for value, domain in zip(values, domains)):
            for index, value in enumerate(values):
                support[index].add(value)
    return support


class RunSupportTest(unittest.TestCase):
    def test_matches_tuple_enumeration(self) -> None:
        rng = random.Random(7)
        for _ in range(1500):
            length = rng.randint(1, 7)
            target = rng.randint(length * (length + 1) // 2, length * (19 - length) // 2)
            domains = [set(rng.sample(range(1, 10), rng.randint(1, 9)))
                       for _ in range(length)]
            self.assertEqual(run_support(length, target, domains),
                             reference_support(length, target, domains))

    def test_classic_forced_runs(self) -> None:
        full = [set(range(1, 10)) for _ in range(2)]
        self.assertEqual(run_support(2, 3, full), [{1, 2}, {1, 2}])
        self.assertEqual(run_support(2, 17, full), [{8, 9}, {8, 9}])
        self.assertEqual(run_support(2, 10, [{5}, set(range(1, 10))]), [set(), set()])


class PuzzleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.puzzles = load_puzzles()

    def _rows(self, puzzle: KakuroPuzzle, answer: dict) -> list[list[int]]:
        rows: list[list[int]] = []
        for r in range(puzzle.height):
            segment: list[int] = []
            for c in range(puzzle.width):
                if (r, c) in answer:
                    segment.append(answer[(r, c)])
                elif segment:
                    rows.append(segment)
                    segment = []
            if segment:
                rows.append(segment)
        return rows

    def test_example_board(self) -> None:
        puzzle = self.puzzles["example"]
        answer = KakuroSolver(puzzle).solve()
        self.assertTrue(puzzle.is_valid_solution(answer))
        self.assertEqual(self._rows(puzzle, answer), EXAMPLE_ANSWER)
        self.assertEqual(count_solutions(puzzle, 2), 1)

    def test_complex_board_is_unique_and_stable(self) -> None:
        puzzle = self.puzzles["complex"]
        self.assertEqual(len(puzzle.white_cells), 48)
        self.assertEqual(len(puzzle.runs), 28)
        answers = [KakuroSolver(puzzle).solve() for _ in range(3)]
        for answer in answers:
            self.assertTrue(puzzle.is_valid_solution(answer))
            self.assertEqual(answer, answers[0])
        self.assertEqual(self._rows(puzzle, answers[0]), COMPLEX_ANSWER)
        self.assertEqual(count_solutions(puzzle, 2), 1)

    def test_search_demo_backtracks_once(self) -> None:
        solver = KakuroSolver(self.puzzles["search-demo"])
        self.assertIsNotNone(solver.solve())
        kinds = [event.kind for event in solver.trace]
        self.assertEqual(kinds.count("backtrack"), solver.stats.backtracks)
        self.assertEqual(solver.stats.backtracks, 1)
        self.assertIn("contradiction", kinds)
        self.assertEqual(kinds[-1], "solved")

    def test_unsatisfiable_board_returns_none(self) -> None:
        # Both cells of the across run 3 must be {1,2}, but the down clues
        # demand 1 and 1, a contradiction found by propagation alone.
        puzzle = KakuroPuzzle.from_ascii("""
            #   D1  D1
            A3  W   W
        """, name="impossible")
        solver = KakuroSolver(puzzle)
        self.assertIsNone(solver.solve())
        self.assertFalse(solver.stats.solved)

    def test_invalid_clue_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            KakuroPuzzle.from_ascii("# D20\nA20 W")
        with self.assertRaises(ValueError):
            KakuroPuzzle.from_ascii("# D3 D3\nA3 W W\n# X W")


class ConfigurationTest(unittest.TestCase):
    CONFIGS = [
        {},
        {"value_order": "ascending"},
        {"variable_order": "static", "value_order": "ascending"},
        {"inference": "check", "variable_order": "static", "value_order": "ascending"},
    ]

    def test_every_configuration_solves_random_boards(self) -> None:
        for seed in range(6):
            puzzle = KakuroGenerator(seed).generate(5, 5)
            for options in self.CONFIGS:
                with self.subTest(seed=seed, options=options):
                    solver = KakuroSolver(puzzle, trace_limit=0, **options)
                    answer = solver.solve()
                    self.assertTrue(puzzle.is_valid_solution(answer))

    def test_node_limit_stops_search(self) -> None:
        puzzle = load_puzzles()["complex"]
        solver = KakuroSolver(puzzle, trace_limit=0, inference="check",
                              variable_order="static", value_order="ascending",
                              node_limit=50)
        self.assertIsNone(solver.solve())
        self.assertTrue(solver.limit_reached)
        self.assertLessEqual(solver.stats.nodes, 50)

    def test_bad_option_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            KakuroSolver(load_puzzles()["example"], inference="magic")


class RestartTest(unittest.TestCase):
    def test_restarts_solve_thrashing_board(self) -> None:
        # Board 23 of the stress set makes plain GAC + MRV + LCV exceed
        # 2000 nodes; restarts must solve it within the same budget.
        puzzle = stress_puzzles(24, (6, 8, 10, 12))[23]
        plain = KakuroSolver(puzzle, trace_limit=0, node_limit=2000)
        self.assertIsNone(plain.solve())
        self.assertTrue(plain.limit_reached)
        answer, stats, _ = solve_with_restarts(puzzle, node_budget=2000)
        self.assertTrue(puzzle.is_valid_solution(answer))
        self.assertLessEqual(stats.nodes, 2000)

    def test_restarts_stop_on_unsatisfiable_board(self) -> None:
        puzzle = KakuroPuzzle.from_ascii("# D1 D1\nA3 W W")
        answer, stats, attempts = solve_with_restarts(puzzle, node_budget=1000)
        self.assertIsNone(answer)
        self.assertEqual(attempts, 0)
        self.assertEqual(stats.nodes, 1)


class GeneratorTest(unittest.TestCase):
    def test_generator_is_seeded_and_solvable(self) -> None:
        first = KakuroGenerator(42).generate(8, 8)
        second = KakuroGenerator(42).generate(8, 8)
        self.assertEqual(first.tokens, second.tokens)
        self.assertTrue(first.is_valid_solution(KakuroSolver(first).solve()))
        self.assertTrue(all(2 <= len(run.cells) <= 9 for run in first.runs))


if __name__ == "__main__":
    unittest.main()
