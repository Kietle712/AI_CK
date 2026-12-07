"""PyGame visualization for Kakuro domains, propagation, and backtracking."""

from __future__ import annotations

import argparse

try:
    from .kakuro import KakuroSolver
    from .puzzle_data import load_puzzles
except ImportError:  # direct script execution from this task folder
    from kakuro import KakuroSolver
    from puzzle_data import load_puzzles


def run_ui(initial_puzzle: str = "complex") -> None:
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError("PyGame is required for the interface; install requirements.txt") from exc

    puzzles = load_puzzles()
    if initial_puzzle not in puzzles:
        raise ValueError(f"unknown puzzle {initial_puzzle!r}")
    puzzle_key = initial_puzzle
    puzzle = puzzles[puzzle_key]
    solver = KakuroSolver(puzzle)
    view_domains = {cell: tuple(range(1, 10)) for cell in puzzle.white_cells}
    trace_index = -1
    current_event = None
    playing = False
    last_step_ms = 0
    status = "Select Solve to run CSP propagation and backtracking."

    pygame.init()
    cell_size = 64
    margin_x, top = 26, 100
    panel_width = 370
    max_width = max(item.width for item in puzzles.values())
    max_height = max(item.height for item in puzzles.values())
    screen = pygame.display.set_mode((margin_x * 2 + max_width * cell_size + panel_width,
                                     top + max_height * cell_size + 35))
    pygame.display.set_caption("Kakuro CSP - Constraint Propagation + Backtracking")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont("arial", 25, bold=True)
    font = pygame.font.SysFont("arial", 17)
    small_font = pygame.font.SysFont("arial", 12)
    number_font = pygame.font.SysFont("arial", 26, bold=True)
    colors = {
        "bg": (22, 27, 36), "panel": (32, 39, 51), "white": (241, 244, 248),
        "ink": (28, 33, 42), "line": (93, 104, 120), "clue": (196, 204, 214),
        "accent": (94, 188, 255), "green": (91, 205, 145), "red": (255, 112, 112),
        "muted": (171, 183, 198), "button": (58, 72, 92), "highlight": (255, 210, 86),
    }
    button_rects: dict[str, "pygame.Rect"] = {}

    def cell_rect(r: int, c: int) -> "pygame.Rect":
        return pygame.Rect(margin_x + c * cell_size, top + r * cell_size,
                           cell_size, cell_size)

    def draw_text(text: str, x: int, y: int, *, color=colors["white"],
                  use_font=font) -> None:
        screen.blit(use_font.render(text, True, color), (x, y))

    def draw_wrapped(text: str, x: int, y: int, width: int) -> None:
        line = ""
        for word in text.split():
            candidate = f"{line} {word}" if line else word
            if line and small_font.size(candidate)[0] > width:
                draw_text(line, x, y, color=colors["muted"], use_font=small_font)
                y += small_font.get_linesize() + 3
                line = word
            else:
                line = candidate
        if line:
            draw_text(line, x, y, color=colors["muted"], use_font=small_font)

    def button(name: str, label: str, rect: "pygame.Rect") -> None:
        button_rects[name] = rect
        pygame.draw.rect(screen, colors["button"], rect, border_radius=7)
        screen.blit(font.render(label, True, colors["white"]),
                    (rect.x + 8, rect.y + 7))

    def reset_board() -> None:
        nonlocal solver, view_domains, trace_index, current_event, playing, status
        solver = KakuroSolver(puzzle)
        view_domains = {cell: tuple(range(1, 10)) for cell in puzzle.white_cells}
        trace_index, current_event, playing = -1, None, False
        status = "Domains reset to {1,...,9}."

    def solve_board() -> None:
        nonlocal solver, view_domains, trace_index, current_event, playing, status
        solver = KakuroSolver(puzzle)
        assignment = solver.solve()
        trace_index = 0 if solver.trace else -1
        current_event = solver.trace[0] if solver.trace else None
        if current_event is not None:
            view_domains = dict(current_event.domains)
        playing = False
        status = ("Solution found. Step through the recorded CSP trace."
                  if assignment is not None else "No solution found; inspect the trace.")

    def step(offset: int) -> None:
        nonlocal trace_index, current_event, view_domains, playing
        target = trace_index + offset
        if 0 <= target < len(solver.trace):
            trace_index = target
            current_event = solver.trace[trace_index]
            view_domains = dict(current_event.domains)
        if target >= len(solver.trace) - 1:
            playing = False

    def toggle_play() -> None:
        nonlocal playing, trace_index
        if not solver.trace:
            solve_board()
        elif trace_index == len(solver.trace) - 1:
            trace_index = -1
            step(1)
        playing = trace_index < len(solver.trace) - 1 and not playing

    def switch_puzzle() -> None:
        nonlocal puzzle_key, puzzle, status
        order = ("complex", "example", "search-demo")
        puzzle_key = order[(order.index(puzzle_key) + 1) % len(order)]
        puzzle = puzzles[puzzle_key]
        reset_board()
        status = f"Loaded {puzzle.name}. Press Solve to run it."

    def draw() -> None:
        screen.fill(colors["bg"])
        draw_text("KAKURO CSP", margin_x, 24, use_font=title_font)
        draw_text(puzzle.name, margin_x + 250, 31, color=colors["muted"])

        selected = current_event.variable if current_event is not None else None
        previous_domains = solver.trace[trace_index - 1].domains if trace_index > 0 else view_domains
        for r, row in enumerate(puzzle.tokens):
            for c, token in enumerate(row):
                rect = cell_rect(r, c)
                if token == "W":
                    cell = (r, c)
                    domain = view_domains[cell]
                    changed = domain != previous_domains[cell]
                    fill = (255, 216, 216) if not domain else (196, 230, 253) if changed else colors["white"]
                    pygame.draw.rect(screen, fill, rect)
                    pygame.draw.rect(screen, colors["line"], rect, 1)
                    if len(domain) == 1:
                        number = number_font.render(str(domain[0]), True, colors["ink"])
                        screen.blit(number, number.get_rect(center=rect.center))
                    elif not domain:
                        draw_text("Empty", rect.x + 11, rect.centery - 8, color=colors["ink"])
                    else:
                        for digit in domain:
                            digit_row, digit_col = divmod(digit - 1, 3)
                            draw_text(str(digit), rect.x + 10 + digit_col * 18,
                                      rect.y + 5 + digit_row * 18,
                                      color=(53, 103, 143), use_font=small_font)
                    if cell == selected:
                        pygame.draw.rect(screen, colors["highlight"], rect, 4)
                else:
                    pygame.draw.rect(screen, colors["clue"], rect)
                    pygame.draw.line(screen, colors["line"], rect.topleft,
                                     rect.bottomright, 2)
                    across, down = puzzle.clues.get((r, c), (None, None))
                    if across is not None:
                        draw_text(str(across), rect.right - 27, rect.y + 5,
                                  color=colors["ink"], use_font=small_font)
                    if down is not None:
                        draw_text(str(down), rect.x + 4, rect.bottom - 19,
                                  color=colors["ink"], use_font=small_font)
                    pygame.draw.rect(screen, colors["line"], rect, 1)

        panel_x = margin_x + max_width * cell_size + 20
        panel = pygame.Rect(panel_x, top, panel_width - 25, max_height * cell_size)
        pygame.draw.rect(screen, colors["panel"], panel, border_radius=12)
        btn_y = top + 16
        button("solve", "Solve", pygame.Rect(panel_x + 16, btn_y, 82, 34))
        button("step", "Step", pygame.Rect(panel_x + 107, btn_y, 75, 34))
        button("play", "Pause" if playing else "Play",
               pygame.Rect(panel_x + 191, btn_y, 76, 34))
        button("reset", "Reset", pygame.Rect(panel_x + 276, btn_y, 66, 34))
        button("switch", "Next puzzle", pygame.Rect(panel_x + 16, btn_y + 45, 140, 34))
        button("previous", "Previous", pygame.Rect(panel_x + 165, btn_y + 45, 100, 34))
        draw_text("Constraint model", panel_x + 16, btn_y + 97,
                  color=colors["accent"], use_font=title_font)
        draw_text(f"Variables: {len(puzzle.white_cells)} white cells", panel_x + 16, btn_y + 135)
        draw_text(f"Domains: 1..9 ({len(puzzle.runs)} runs)", panel_x + 16, btn_y + 160)
        draw_text("Each run: all-different + sum", panel_x + 16, btn_y + 185,
                  color=colors["muted"], use_font=small_font)
        draw_text("Search: MRV, degree, LCV", panel_x + 16, btn_y + 207,
                  color=colors["muted"], use_font=small_font)

        draw_text("Solver metrics", panel_x + 16, btn_y + 245,
                  color=colors["accent"], use_font=title_font)
        draw_text(f"Nodes: {solver.stats.nodes}", panel_x + 16, btn_y + 283)
        draw_text(f"Backtracks: {solver.stats.backtracks}", panel_x + 16, btn_y + 307)
        draw_text(f"Domain reductions: {solver.stats.propagations}", panel_x + 16,
                  btn_y + 331)
        draw_text(f"Max depth: {solver.stats.max_depth}", panel_x + 16, btn_y + 355)
        draw_text(f"Time: {solver.stats.elapsed_seconds:.4f} s", panel_x + 16,
                  btn_y + 379)

        trace_y = btn_y + 410
        depth = current_event.depth if current_event is not None else 0
        draw_text(f"Trace: {trace_index + 1 if trace_index >= 0 else 0}/"
                  f"{len(solver.trace)}  |  Search depth: {depth}", panel_x + 16, trace_y,
                  color=colors["highlight"])
        if current_event is not None:
            draw_text(current_event.kind.upper(), panel_x + 16, trace_y + 28,
                      color=colors["green"] if current_event.kind in ("propagate", "solved")
                      else colors["red"] if current_event.kind == "contradiction"
                      else colors["highlight"])
            draw_wrapped(current_event.detail, panel_x + 16, trace_y + 53, panel.width - 32)
        draw_wrapped(status, panel_x + 16, panel.bottom - 40, panel.width - 32)
        draw_text("Blue: changed domain   |   Yellow border: current variable", margin_x,
                  top + max_height * cell_size + 8, color=colors["muted"], use_font=small_font)
        pygame.display.flip()

    running = True
    while running:
        elapsed = clock.tick(60)
        last_step_ms += elapsed
        if playing and last_step_ms >= 180:
            step(1)
            last_step_ms = 0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for name, rect in button_rects.items():
                    if not rect.collidepoint(event.pos):
                        continue
                    if name == "solve":
                        solve_board()
                    elif name == "step":
                        playing = False
                        step(1)
                    elif name == "previous":
                        playing = False
                        step(-1)
                    elif name == "play":
                        toggle_play()
                    elif name == "reset":
                        reset_board()
                    elif name == "switch":
                        switch_puzzle()
                    break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    playing = False
                    step(1 if event.key == pygame.K_RIGHT else -1)
                elif event.key == pygame.K_SPACE:
                    toggle_play()
                elif event.key == pygame.K_s:
                    solve_board()
        draw()
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzle", choices=("example", "complex", "search-demo"),
                        default="complex")
    args = parser.parse_args()
    run_ui(args.puzzle)


if __name__ == "__main__":
    main()

