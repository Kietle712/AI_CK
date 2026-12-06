"""Capture report/demo screenshots of both PyGame interfaces without a display.

Run from the repository root:  python tools/capture_screenshots.py
Images are written to ``screenshots/``. The Kakuro UI is driven only through
the same keyboard events a user would press (S = solve, Right = next step).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from task2_tank_battle.game_ui import run_game  # noqa: E402
from task3_kakuro.kakuro import KakuroSolver  # noqa: E402
from task3_kakuro.kakuro_ui import run_ui  # noqa: E402
from task3_kakuro.puzzle_data import load_puzzles  # noqa: E402

OUT = ROOT / "screenshots"


def drive_kakuro(puzzle_key: str, shots: dict[int, str]) -> None:
    """Press S once, then Right once per frame; save frames at trace indices."""
    original_flip = pygame.display.flip
    frame = {"n": 0, "index": -1}
    last = max(shots)

    def flip() -> None:
        original_flip()
        n = frame["n"]
        frame["n"] += 1
        if n == 1:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
            frame["index"] = 0
            return
        if n < 2:
            return
        if frame["index"] in shots:
            path = OUT / shots.pop(frame["index"])
            pygame.image.save(pygame.display.get_surface(), str(path))
            print("saved", path.relative_to(ROOT))
        if frame["index"] >= last or not shots:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            return
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
        frame["index"] += 1

    pygame.display.flip = flip
    try:
        run_ui(puzzle_key)
    finally:
        pygame.display.flip = original_flip


def main() -> None:
    OUT.mkdir(exist_ok=True)
    puzzles = load_puzzles()

    # Complex 9x9 board: mid-propagation and the final solved state.
    solver = KakuroSolver(puzzles["complex"])
    solver.solve()
    final = len(solver.trace) - 1
    drive_kakuro("complex", {final // 3: "kakuro_complex_propagation.png",
                             final: "kakuro_complex_solved.png"})

    # Search demo: the first guess and the first backtrack (domain restore).
    solver = KakuroSolver(puzzles["search-demo"])
    solver.solve()
    kinds = [event.kind for event in solver.trace]
    drive_kakuro("search-demo", {kinds.index("guess"): "kakuro_demo_guess.png",
                                 kinds.index("contradiction"): "kakuro_demo_contradiction.png",
                                 kinds.index("backtrack"): "kakuro_demo_backtrack.png",
                                 len(kinds) - 1: "kakuro_demo_solved.png"})

    # Tank Battle: built-in agents after a few rounds, and a finished game.
    run_game("heuristic-alpha-beta", "alpha-beta", depth=2, move_delay_ms=0,
             max_plies=14, screenshot=str(OUT / "tank_midgame.png"))
    print("saved screenshots/tank_midgame.png")
    final_state = run_game("heuristic-alpha-beta", "minimax", depth=2, move_delay_ms=0,
                           max_plies=400, exit_on_game_over=True,
                           screenshot=str(OUT / "tank_game_over.png"))
    print("saved screenshots/tank_game_over.png", "terminal:", final_state.terminal)
    # Requirement 3 evidence: an agent loaded from a separate .py file.
    plugin = ROOT / "task2_tank_battle" / "plugin_example" / "greedy_agent.py"
    run_game(f"{plugin}:GreedyAgent", "heuristic-alpha-beta", depth=2, move_delay_ms=0,
             max_plies=20, screenshot=str(OUT / "tank_plugin_match.png"))
    print("saved screenshots/tank_plugin_match.png")


if __name__ == "__main__":
    main()
