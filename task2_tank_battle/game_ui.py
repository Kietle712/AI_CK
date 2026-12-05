"""PyGame interface for human-vs-agent or pluggable agent-vs-agent games."""

from __future__ import annotations

import argparse

try:
    from .model import Action, GameState
    from .plugins import load_agent
except ImportError:  # direct script execution from this task folder
    from model import Action, GameState
    from plugins import load_agent


def run_game(p1_spec: str, p2_spec: str, *, depth: int = 3,
             plugin_dir: str | None = None, scenario_seed: int = 0,
             board_size: int = 11) -> None:
    try:
        import pygame
    except ImportError as exc:
        raise RuntimeError("PyGame is required for the interface; install requirements.txt") from exc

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
    human = "human"
    agents = [None, None]
    specs = [p1_spec, p2_spec]
    for side, spec in enumerate(specs):
        if spec != human:
            agents[side] = load_agent(spec, depth=depth, plugin_dir=plugin_dir)

    scenario = scenario_seed
    state = GameState.new_game(scenario, board_size)
    last_search = [None, None]
    message = "Player 1: arrows move | Space: fire | S: stay | R: restart"
    running = True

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
            draw_text(screen, f"Player {side + 1}: {specs[side]}", panel_x + 18, y, color)
            draw_text(screen, f"Tank {tank.hp}/6 HP", panel_x + 18, y + 27, colors["muted"])
            draw_text(screen, f"Base {base.hp}/9 HP", panel_x + 18, y + 51, colors["muted"])
            stats = last_search[side]
            if stats is not None:
                draw_text(screen, f"Nodes {stats.nodes:,} | depth {stats.max_depth_reached}",
                          panel_x + 18, y + 74, colors["muted"], small_font)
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
        draw_text(screen, message[:38], panel_x + 18, panel.bottom - 42,
                  colors["muted"], small_font)
        pygame.display.flip()

    def restart() -> None:
        nonlocal state, scenario, message
        scenario += 1
        state = GameState.new_game(scenario, board_size)
        last_search[:] = [None, None]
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
                    action = key_actions[event.key]
                    state.apply_action(action)
                    message = f"Player {1 - state.to_move} chose {action.value}"

        if not state.terminal and specs[state.to_move] != human:
            player = state.to_move
            agent = agents[player]
            action = Action(agent.choose_action(state.clone(), player))
            last_search[player] = getattr(agent, "last_stats", None)
            state.apply_action(action)
            message = f"Player {player + 1} chose {action.value}"
        draw()
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p1", default="human", help="human, built-in agent, or module:Class")
    parser.add_argument("--p2", default="heuristic-alpha-beta",
                        help="human, built-in agent, or module:Class")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--plugin-dir", help="folder containing other groups' agent modules")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--size", type=int, default=11)
    args = parser.parse_args()
    run_game(args.p1, args.p2, depth=args.depth, plugin_dir=args.plugin_dir,
             scenario_seed=args.seed, board_size=args.size)


if __name__ == "__main__":
    main()

