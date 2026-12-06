"""Example external agent for the Tank Battle plugin interface.

This file deliberately imports nothing from our package: it only reads the
public state attributes (``tanks``, ``bases``, ``walls``, ``width``,
``height``) and answers with an action name, the same way another group's
agent would. Load it with::

    python -m task2_tank_battle.game_ui --p1 task2_tank_battle/plugin_example/greedy_agent.py:GreedyAgent --p2 heuristic-alpha-beta

Strategy: fire when the enemy tank or base is in the facing line with no wall
in between; otherwise step toward the enemy base (or turn to face it).
"""

MOVES = {"MOVE_UP": (0, -1), "MOVE_DOWN": (0, 1),
         "MOVE_LEFT": (-1, 0), "MOVE_RIGHT": (1, 0)}


class GreedyAgent:
    def __init__(self, depth: int = 1) -> None:
        self.depth = depth  # accepted for compatibility; not used

    def _clear_shot(self, state, start, facing, targets) -> bool:
        x, y = start
        dx, dy = facing
        while True:
            x, y = x + dx, y + dy
            if not (0 <= x < state.width and 0 <= y < state.height):
                return False
            if (x, y) in targets:
                return True
            if (x, y) in state.walls:
                return False

    def choose_action(self, state, player):
        me = state.tanks[player]
        enemy = 1 - player
        targets = {state.tanks[enemy].position, state.bases[enemy].position}
        if self._clear_shot(state, me.position, me.facing, targets):
            return "FIRE"
        goal = state.bases[enemy].position
        best, best_distance = "STAY", None
        for name, (dx, dy) in MOVES.items():
            nx, ny = me.x + dx, me.y + dy
            if not (0 <= nx < state.width and 0 <= ny < state.height):
                continue
            distance = abs(goal[0] - nx) + abs(goal[1] - ny)
            if (nx, ny) in state.walls:
                distance += 2  # turning toward a wall lets us shoot it next turn
            if best_distance is None or distance < best_distance:
                best, best_distance = name, distance
        return best
