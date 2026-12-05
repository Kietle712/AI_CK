"""Interactive PyGame interface for the N-Queens solvers."""

from __future__ import annotations

import queue
import threading

try:
    from .nqueens import min_conflicts, solve_with_glucose
except ImportError:  # direct script execution from this task folder
    from nqueens import min_conflicts, solve_with_glucose


def run_ui() -> None:
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError(
            "PyGame is required for this interface; install requirements.txt."
        ) from exc

    pygame.init()
    width, height = 1140, 760
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("N-Queens - SAT and Min-Conflicts")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont("arial", 29, bold=True)
    font = pygame.font.SysFont("arial", 18)
    small_font = pygame.font.SysFont("arial", 15)

    colors = {
        "bg": (21, 27, 37), "panel": (31, 39, 52), "light": (225, 232, 239),
        "dark": (91, 112, 137), "queen": (255, 207, 88),
        "text": (240, 244, 249), "muted": (174, 187, 203),
        "button": (54, 69, 89), "selected": (53, 125, 178),
        "green": (100, 214, 157), "red": (255, 126, 119),
    }

    algorithms = (
        ("Min-Conflicts", "standard"),
        ("Most-conflicted heuristic", "heuristic"),
        ("Glucose3 SAT", "glucose"),
    )
    selected_solver = "standard"
    size = 8
    size_buffer = "8"
    rows: tuple[int, ...] | None = None
    result_lines: list[str] = []
    status = "Choose a solver, set N, then select Solve."
    status_color = colors["muted"]
    busy = False
    editing_size = False
    results: queue.Queue[dict[str, object]] = queue.Queue()

    panel = pygame.Rect(700, 88, 414, 642)
    size_box = pygame.Rect(730, 150, 92, 42)
    minus_button = pygame.Rect(832, 150, 42, 42)
    plus_button = pygame.Rect(884, 150, 42, 42)
    solve_button = pygame.Rect(730, 374, 176, 46)
    clear_button = pygame.Rect(918, 374, 164, 46)
    algorithm_buttons = {
        key: pygame.Rect(730, 222 + index * 42, 352, 34)
        for index, (_, key) in enumerate(algorithms)
    }

    def start_solve() -> None:
        nonlocal busy, rows, result_lines, status, status_color
        if busy:
            return
        busy = True
        rows = None
        result_lines = []
        status = f"Solving N={size}..."
        status_color = colors["muted"]
        chosen_size = size
        chosen_solver = selected_solver

        def worker() -> None:
            try:
                if chosen_solver == "glucose":
                    result = solve_with_glucose(chosen_size)
                    if result.satisfiable and result.board is not None:
                        lines = [f"Result: SAT, N={chosen_size}",
                                 f"CNF clauses: {result.clause_count:,}",
                                 f"Time: {result.elapsed_seconds:.6f} s"]
                        solved_board = result.board
                    else:
                        lines = [f"Result: UNSAT, N={chosen_size}",
                                 f"CNF clauses: {result.clause_count:,}",
                                 f"Time: {result.elapsed_seconds:.6f} s"]
                        solved_board = None
                else:
                    kind = "standard" if chosen_solver == "standard" else "most-conflicted"
                    result = min_conflicts(chosen_size, heuristic=kind, seed=7)
                    solved_board = result.board if result.solved else None
                    lines = [f"Result: {'SOLVED' if result.solved else 'NOT SOLVED'}",
                             f"Steps: {result.steps:,}",
                             f"Restarts: {result.restarts}",
                             f"Time: {result.elapsed_seconds:.6f} s"]
                results.put({"ok": True, "board": solved_board, "lines": lines})
            except Exception as exc:  # Display missing dependencies and invalid sizes in the UI.
                results.put({"ok": False, "error": str(exc)})

        threading.Thread(target=worker, daemon=True).start()

    def draw_text(value: str, x: int, y: int, *, color=None, use_font=None) -> None:
        rendered = (use_font or font).render(value, True, color or colors["text"])
        screen.blit(rendered, (x, y))

    def draw_button(rect, label: str, *, active: bool = False) -> None:
        pygame.draw.rect(screen, colors["selected"] if active else colors["button"],
                         rect, border_radius=7)
        label_surface = font.render(label, True, colors["text"])
        screen.blit(label_surface, label_surface.get_rect(center=rect.center))

    def draw() -> None:
        screen.fill(colors["bg"])
        draw_text("N-QUEENS", 28, 24, use_font=title_font)
        draw_text("Propositional SAT and local search", 29, 59, color=colors["muted"],
                  use_font=small_font)

        board_area = pygame.Rect(28, 103, 640, 620)
        cell = max(12, min(62, min(board_area.width, board_area.height) // size))
        board_width = cell * size
        board_x = board_area.x + (board_area.width - board_width) // 2
        board_y = board_area.y + (board_area.height - board_width) // 2
        for row in range(size):
            for col in range(size):
                rect = pygame.Rect(board_x + col * cell, board_y + row * cell,
                                   cell, cell)
                color = colors["light"] if (row + col) % 2 == 0 else colors["dark"]
                pygame.draw.rect(screen, color, rect)
                if rows is not None and rows[col] == row:
                    radius = max(6, cell // 2 - max(2, cell // 8))
                    pygame.draw.circle(screen, colors["queen"], rect.center, radius)
                    q_font = pygame.font.SysFont("arial", max(12, int(cell * 0.62)), bold=True)
                    q = q_font.render("Q", True, (49, 54, 61))
                    screen.blit(q, q.get_rect(center=rect.center))
        pygame.draw.rect(screen, colors["muted"],
                         pygame.Rect(board_x, board_y, board_width, board_width), 2)

        pygame.draw.rect(screen, colors["panel"], panel, border_radius=12)
        draw_text("Solver controls", 730, 108, use_font=title_font)
        draw_text("Board size N", 730, 128, color=colors["muted"], use_font=small_font)
        pygame.draw.rect(screen, colors["bg"], size_box, border_radius=6)
        pygame.draw.rect(screen, colors["selected"] if editing_size else colors["button"],
                         size_box, 2, border_radius=6)
        draw_text(size_buffer if editing_size else str(size), size_box.x + 13,
                  size_box.y + 9)
        draw_button(minus_button, "−")
        draw_button(plus_button, "+")
        draw_text("Select algorithm", 730, 198, color=colors["muted"], use_font=small_font)
        for label, key in algorithms:
            draw_button(algorithm_buttons[key], label, active=(selected_solver == key))

        draw_button(solve_button, "Solving..." if busy else "Solve")
        draw_button(clear_button, "Clear board")
        draw_text("Result", 730, 444, use_font=title_font)
        draw_text(status, 730, 480, color=status_color, use_font=small_font)
        for index, line in enumerate(result_lines):
            draw_text(line, 730, 513 + index * 25, color=colors["text"], use_font=small_font)

        draw_text("N=2 and N=3 have no solution.", 730, 645,
                  color=colors["muted"], use_font=small_font)
        draw_text("Press Enter to solve, Esc to close.", 730, 674,
                  color=colors["muted"], use_font=small_font)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if size_box.collidepoint(event.pos):
                    editing_size = True
                    size_buffer = ""
                else:
                    if editing_size and size_buffer:
                        size = min(32, max(1, int(size_buffer)))
                    editing_size = False
                if not busy:
                    if minus_button.collidepoint(event.pos):
                        size = max(1, size - 1)
                        size_buffer = str(size)
                        rows = None
                    elif plus_button.collidepoint(event.pos):
                        size = min(32, size + 1)
                        size_buffer = str(size)
                        rows = None
                    elif solve_button.collidepoint(event.pos):
                        start_solve()
                    elif clear_button.collidepoint(event.pos):
                        rows = None
                        result_lines = []
                        status = "Board cleared. Choose a solver, then select Solve."
                        status_color = colors["muted"]
                    else:
                        for key, rect in algorithm_buttons.items():
                            if rect.collidepoint(event.pos):
                                selected_solver = key
                                rows = None
                                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif editing_size and not busy:
                    if event.key == pygame.K_BACKSPACE:
                        size_buffer = size_buffer[:-1]
                    elif event.unicode.isdigit():
                        size_buffer = (size_buffer + event.unicode)[:2]
                    elif event.key == pygame.K_RETURN:
                        if size_buffer:
                            size = min(32, max(1, int(size_buffer)))
                            rows = None
                        editing_size = False
                elif event.key == pygame.K_RETURN:
                    start_solve()
                elif not busy and event.key in (pygame.K_PLUS, pygame.K_EQUALS,
                                                 pygame.K_KP_PLUS):
                    size = min(32, size + 1)
                    size_buffer = str(size)
                    rows = None
                elif not busy and event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    size = max(1, size - 1)
                    size_buffer = str(size)
                    rows = None

        try:
            while True:
                outcome = results.get_nowait()
                busy = False
                if outcome["ok"]:
                    rows = outcome["board"]  # type: ignore[assignment]
                    result_lines = outcome["lines"]  # type: ignore[assignment]
                    if rows is None:
                        if result_lines and "UNSAT" in str(result_lines[0]):
                            status = "No solution exists for this board size."
                        else:
                            status = "Search did not find a solution; try again."
                        status_color = colors["red"]
                    else:
                        status = "A valid placement is shown on the board."
                        status_color = colors["green"]
                else:
                    status = str(outcome["error"])
                    status_color = colors["red"]
        except queue.Empty:
            pass

        draw()
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


def main() -> None:
    run_ui()


if __name__ == "__main__":
    main()
