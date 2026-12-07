"""PyGame interface for human-vs-agent or pluggable agent-vs-agent games."""

from __future__ import annotations

import argparse

try:
    from .model import Action, GameState
    from .plugins import PluginError, load_agent, normalize_action
except ImportError:  # direct script execution from this task folder
    from model import Action, GameState
    from plugins import PluginError, load_agent, normalize_action


def wrap_text(value: str, font: object, max_width: int, max_lines: int = 3) -> list[str]:
    """Split ``value`` into lines that fit ``max_width`` pixels."""
    lines: list[str] = []
    current = ""
    for word in value.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".") + "..."
    return lines


def short_label(spec: str, max_chars: int = 40) -> str:
    """Readable player label: ``folder/file.py:Class`` becomes ``file.py:Class``."""
    module, separator, name = spec.rpartition(":")
    if separator:
        module = module.replace("\\", "/").rsplit("/", 1)[-1]
        spec = f"{module}:{name}"
    return spec if len(spec) <= max_chars else spec[:max_chars - 3] + "..."


def run_game(p1_spec: str, p2_spec: str, *, depth: int = 3,
             plugin_dir: str | None = None, scenario_seed: int = 0,
             board_size: int = 11, move_delay_ms: int = 250,
             max_plies: int | None = None, screenshot: str | None = None,
             exit_on_game_over: bool = False) -> GameState:
    """Run the PyGame loop and return the final state.

    ``max_plies``, ``screenshot`` and ``exit_on_game_over`` make unattended
    runs possible (demo recording, smoke tests with a dummy video driver).
    An external agent that raises an exception or returns an illegal action
    plays ``STAY`` for that turn and the problem is shown in the side panel.
    """
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError("PyGame is required for the interface; install requirements.txt") from exc

    # Load every agent first so a bad plugin fails before a window opens.
    human = "human"
    agents = [None, None]
    specs = [p1_spec, p2_spec]
    for side, spec in enumerate(specs):
        if spec != human:
            agents[side] = load_agent(spec, depth=depth, plugin_dir=plugin_dir)

    pygame.init()
    cell = 52
    margin_x, margin_y = 28, 88
    panel_width = 310
    screen = pygame.display.set_mode((margin_x * 2 + board_size * cell + panel_width,
                                     margin_y + board_size * cell + 30))
    pygame.display.set_caption("Tank Battle - Adversarial Search")
    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont("arial", 26, bold=True)
    font = pygame.font.SysFont("arial", 18)
    small_font = pygame.font.SysFont("arial", 14)
    colors = {
        "background": (20, 25, 34), "panel": (30, 37, 49), "grid": (79, 89, 105),
        "floor": (42, 50, 62), "wall": (128, 139, 153), "p1": (69, 177, 255),
        "p2": (255, 112, 100), "base1": (26, 111, 188), "base2": (186, 53, 47),
        "bullet": (255, 221, 91), "white": (237, 241, 247), "muted": (173, 183, 199),
    }

    scenario = scenario_seed
    state = GameState.new_game(scenario, board_size)
    last_search = [None, None]
    agent_errors = [0, 0]
    message = "Player 1: arrows move | Space: fire | S: stay | R: restart"
    running = True
    plies = 0
    next_agent_time = 0

    def cell_rect(point: tuple[int, int]) -> "pygame.Rect":
        x, y = point
        return pygame.Rect(margin_x + x * cell, margin_y + y * cell, cell, cell)

    def draw_text(surface: "pygame.Surface", value: str, x: int, y: int,
                  color: tuple[int, int, int] = colors["white"],
                  use_font: "pygame.font.Font" = font) -> None:
        surface.blit(use_font.render(value, True, color), (x, y))

    def draw() -> None:
        screen.fill(colors["background"])
        draw_text(screen, "TANK BATTLE", margin_x, 25, use_font=title_font)
        draw_text(screen, f"Round {state.round_number}  |  Scenario {scenario}",
                  margin_x + 260, 33, colors["muted"])
        for y in range(state.height):
            for x in range(state.width):
                rect = cell_rect((x, y))
                pygame.draw.rect(screen, colors["floor"], rect)
                pygame.draw.rect(screen, colors["grid"], rect, 1)
        for point, hp in state.walls.items():
            rect = cell_rect(point).inflate(-7, -7)
            pygame.draw.rect(screen, colors["wall"], rect, border_radius=5)
            draw_text(screen, str(hp), rect.x + 17, rect.y + 10,
                      colors["background"], small_font)
        for index, base in enumerate(state.bases):
            rect = cell_rect(base.position).inflate(-5, -5)
            color = colors["base1"] if index == 0 else colors["base2"]
            pygame.draw.rect(screen, color, rect, border_radius=8)
            draw_text(screen, "B", rect.x + 16, rect.y + 6,
                      colors["white"], title_font)
            draw_text(screen, f"{base.hp} HP", rect.x + 3, rect.bottom - 17,
                      colors["white"], small_font)
        for index, tank in enumerate(state.tanks):
            rect = cell_rect(tank.position).inflate(-9, -9)
            color = colors["p1"] if index == 0 else colors["p2"]
            pygame.draw.rect(screen, color, rect, border_radius=9)
            center = rect.center
            tip = (center[0] + tank.facing[0] * 15, center[1] + tank.facing[1] * 15)
            pygame.draw.line(screen, colors["white"], center, tip, 4)
            draw_text(screen, str(tank.hp), rect.x + 9, rect.y + 8,
                      colors["background"], small_font)
        for bullet in state.bullets:
            pygame.draw.circle(screen, colors["bullet"], cell_rect(bullet.position).center, 7)

        panel_x = margin_x + board_size * cell + 25
        panel = pygame.Rect(panel_x, margin_y, panel_width - 20, board_size * cell)
        pygame.draw.rect(screen, colors["panel"], panel, border_radius=12)
        draw_text(screen, "PLAYERS", panel_x + 18, panel_y := margin_y + 18,
                  use_font=title_font)
        for side in range(2):
            tank = state.tanks[side]
            base = state.bases[side]
            color = colors["p1"] if side == 0 else colors["p2"]
            y = panel_y + 48 + side * 112
            label = f"Player {side + 1}: {short_label(specs[side])}"
            while font.size(label)[0] > panel.width - 30 and len(label) > 12:
                label = label[:-4] + "..."
            draw_text(screen, label, panel_x + 18, y, color)
            draw_text(screen, f"Tank {tank.hp}/6 HP", panel_x + 18, y + 27, colors["muted"])
            draw_text(screen, f"Base {base.hp}/9 HP", panel_x + 18, y + 51, colors["muted"])
            stats = last_search[side]
            nodes = getattr(stats, "nodes", None)
            reached = getattr(stats, "max_depth_reached", None)
            if nodes is not None and reached is not None:
                draw_text(screen, f"Nodes {nodes:,} | depth {reached}",
                          panel_x + 18, y + 74, colors["muted"], small_font)
            if agent_errors[side]:
                draw_text(screen, f"Agent errors: {agent_errors[side]}",
                          panel_x + 18, y + 90, colors["p2"], small_font)
        turn_y = panel_y + 285
        if state.terminal:
            result = "Draw" if state.winner == -1 else f"Player {state.winner + 1} wins"
            draw_text(screen, "GAME OVER", panel_x + 18, turn_y, colors["white"], title_font)
            draw_text(screen, result, panel_x + 18, turn_y + 38, colors["bullet"])
            draw_text(screen, "Press R to play again", panel_x + 18, turn_y + 70, colors["muted"])
        else:
            turn_color = colors["p1"] if state.to_move == 0 else colors["p2"]
            draw_text(screen, f"Player {state.to_move + 1} to move", panel_x + 18,
                      turn_y, turn_color, title_font)
            draw_text(screen, "UP/DOWN/LEFT/RIGHT: move", panel_x + 18,
                      turn_y + 46, colors["muted"], small_font)
            draw_text(screen, "SPACE: fire  |  S: stay", panel_x + 18,
                      turn_y + 70, colors["muted"], small_font)
        lines = wrap_text(message, small_font, panel.width - 36)
        for index, line in enumerate(lines):
            draw_text(screen, line, panel_x + 18,
                      panel.bottom - 18 - (len(lines) - index) * 18,
                      colors["muted"], small_font)
        pygame.display.flip()

    def restart() -> None:
        nonlocal state, scenario, message, plies
        scenario += 1
        state = GameState.new_game(scenario, board_size)
        last_search[:] = [None, None]
        agent_errors[:] = [0, 0]
        plies = 0
        message = "New game started"

    key_actions = {
        pygame.K_UP: Action.MOVE_UP, pygame.K_DOWN: Action.MOVE_DOWN,
        pygame.K_LEFT: Action.MOVE_LEFT, pygame.K_RIGHT: Action.MOVE_RIGHT,
        pygame.K_SPACE: Action.FIRE, pygame.K_s: Action.STAY,
    }
    while running:
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    restart()
                elif (not state.terminal and specs[state.to_move] == human
                      and event.key in key_actions):
                    player = state.to_move
                    action = key_actions[event.key]
                    state.apply_action(action)
                    plies += 1
                    message = f"Player {player + 1} chose {action.value}"

        if (running and not state.terminal and specs[state.to_move] != human
                and pygame.time.get_ticks() >= next_agent_time):
            player = state.to_move
            agent = agents[player]
            try:
                # The agent receives a copy, so it cannot change the real game.
                action = normalize_action(agent.choose_action(state.clone(), player))
                message = f"Player {player + 1} chose {action.value}"
            except Exception as exc:  # keep the match alive if a plugin fails
                agent_errors[player] += 1
                action = Action.STAY
                reason = str(exc) if isinstance(exc, PluginError) else type(exc).__name__
                message = f"Player {player + 1} agent error ({reason}); STAY played"
            last_search[player] = getattr(agent, "last_stats", None)
            state.apply_action(action)
            plies += 1
            next_agent_time = pygame.time.get_ticks() + move_delay_ms
        draw()
        if max_plies is not None and plies >= max_plies:
            running = False
        if exit_on_game_over and state.terminal:
            running = False
    if screenshot:
        pygame.image.save(screen, screenshot)
    pygame.quit()
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p1", default="human", help="human, built-in agent, or module:Class")
    parser.add_argument("--p2", default="heuristic-alpha-beta",
                        help="human, built-in agent, or module:Class")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--plugin-dir", help="folder containing other groups' agent modules")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--size", type=int, default=11)
    parser.add_argument("--move-delay", type=int, default=250,
                        help="milliseconds between two agent moves (visual pacing)")
    parser.add_argument("--max-plies", type=int,
                        help="close the window after this many actions")
    parser.add_argument("--exit-on-game-over", action="store_true",
                        help="close the window when the game ends")
    parser.add_argument("--screenshot", help="save the last frame to this PNG file")
    args = parser.parse_args()
    try:
        final = run_game(args.p1, args.p2, depth=args.depth, plugin_dir=args.plugin_dir,
                         scenario_seed=args.seed, board_size=args.size,
                         move_delay_ms=args.move_delay, max_plies=args.max_plies,
                         screenshot=args.screenshot,
                         exit_on_game_over=args.exit_on_game_over)
    except (PluginError, ImportError) as exc:
        parser.error(f"cannot load agent: {exc}")
    result = ("in progress" if not final.terminal else
              "draw" if final.winner == -1 else f"player {final.winner + 1} wins")
    print(f"Round {final.round_number}: {result}; "
          f"tank HP {[t.hp for t in final.tanks]}, base HP {[b.hp for b in final.bases]}")


if __name__ == "__main__":
    main()

