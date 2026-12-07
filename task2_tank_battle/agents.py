"""Minimax, alpha-beta, and heuristic Tank Battle agents.

External student algorithms can implement ``choose_action(state, player)`` and
return an Action (or its string value). ``SearchAgent.last_stats`` exposes
measurable search cost for the comparison experiment.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from random import Random
from time import perf_counter
from typing import Protocol

try:
    from .model import Action, ALL_ACTIONS, GameState, manhattan
except ImportError:  # direct script execution from this task folder
    from model import Action, ALL_ACTIONS, GameState, manhattan

MATE_SCORE = 1_000_000.0


class Agent(Protocol):
    def choose_action(self, state: GameState, player: int) -> Action | str: ...


@dataclass
class SearchStats:
    action: Action
    score: float
    nodes: int
    leaves: int
    cutoffs: int
    max_depth_reached: int
    elapsed_seconds: float


def facing_base_bonus(state: GameState, player: int) -> float:
    tank = state.tanks[player]
    base = state.bases[1 - player]
    dx, dy = base.x - tank.x, base.y - tank.y
    heading_x, heading_y = tank.facing
    aligned = (dy == 0 and dx * heading_x > 0) or (dx == 0 and dy * heading_y > 0)
    return 2.0 if aligned else 0.0


def evaluate_state(state: GameState, player: int, *, heuristic: bool) -> float:
    """Return a zero-sum value from ``player``'s perspective."""
    if state.terminal:
        if state.winner == -1:
            return 0.0
        return MATE_SCORE if state.winner == player else -MATE_SCORE

    opponent = 1 - player
    value = (state.tanks[player].hp - state.tanks[opponent].hp) * 8.0
    value += (state.bases[player].hp - state.bases[opponent].hp) * 15.0
    if heuristic:
        # Reward advancing toward the opponent's objective while preserving
        # distance from our own; align facing toward a target when possible.
        own_tank, enemy_tank = state.tanks[player], state.tanks[opponent]
        own_base, enemy_base = state.bases[player], state.bases[opponent]
        value += 0.8 * (manhattan(enemy_tank.position, own_base.position)
                        - manhattan(own_tank.position, enemy_base.position))
        value += facing_base_bonus(state, player) - facing_base_bonus(state, opponent)
        # A bullet closer to a live enemy is a small tactical advantage.
        for bullet in state.bullets:
            enemy = 1 - bullet.owner
            distance = manhattan(bullet.position, state.tanks[enemy].position)
            value += (1.5 if bullet.owner == player else -1.5) / (1 + distance)
    return value


class SearchAgent:
    """Configurable depth-limited minimax agent."""

    def __init__(self, depth: int = 3, *, heuristic: bool = False,
                 alpha_beta: bool = False, order_actions: bool = False) -> None:
        if depth < 1:
            raise ValueError("search depth must be at least one")
        self.depth = depth
        self.heuristic = heuristic
        self.alpha_beta = alpha_beta
        self.order_actions = order_actions
        self.last_stats: SearchStats | None = None

    def _ordered_actions(self, state: GameState, maximizing: bool) -> list[Action]:
        if not self.order_actions:
            return list(ALL_ACTIONS)
        scored = [(evaluate_state(state.successor(action), self._root,
                                  heuristic=self.heuristic), action)
                  for action in ALL_ACTIONS]
        scored.sort(key=lambda item: item[0], reverse=maximizing)
        return [action for _, action in scored]

    def choose_action(self, state: GameState, player: int) -> Action:
        if player not in (0, 1):
            raise ValueError("player must be 0 or 1")
        if state.terminal:
            self.last_stats = SearchStats(
                Action.STAY, evaluate_state(state, player, heuristic=self.heuristic),
                1, 1, 0, 0, 0.0,
            )
            return Action.STAY
        self._root = player
        nodes = 1  # Include the root in the same way as descendant states.
        leaves = cutoffs = max_reached = 0
        started = perf_counter()

        def search(current: GameState, depth: int, alpha: float, beta: float) -> float:
            nonlocal nodes, leaves, cutoffs, max_reached
            nodes += 1
            max_reached = max(max_reached, self.depth - depth)
            if depth == 0 or current.terminal:
                leaves += 1
                return evaluate_state(current, player, heuristic=self.heuristic)
            maximizing = current.to_move == player
            best = -inf if maximizing else inf
            for action in self._ordered_actions(current, maximizing):
                value = search(current.successor(action), depth - 1, alpha, beta)
                if maximizing:
                    best = max(best, value)
                else:
                    best = min(best, value)
                if self.alpha_beta:
                    if maximizing:
                        alpha = max(alpha, best)
                    else:
                        beta = min(beta, best)
                    if alpha >= beta:
                        cutoffs += 1
                        break
            return best

        maximizing = state.to_move == player
        best_action = ALL_ACTIONS[0]
        best_score = -inf if maximizing else inf
        alpha, beta = -inf, inf
        for action in self._ordered_actions(state, maximizing):
            score = search(state.successor(action), self.depth - 1, alpha, beta)
            if ((maximizing and score > best_score)
                    or (not maximizing and score < best_score)):
                best_score, best_action = score, action
            if self.alpha_beta:
                if maximizing:
                    alpha = max(alpha, best_score)
                else:
                    beta = min(beta, best_score)
        self.last_stats = SearchStats(best_action, best_score, nodes, leaves,
                                      cutoffs, max_reached,
                                      perf_counter() - started)
        return best_action


class MinimaxAgent(SearchAgent):
    def __init__(self, depth: int = 3) -> None:
        super().__init__(depth, heuristic=False, alpha_beta=False)


class AlphaBetaAgent(SearchAgent):
    def __init__(self, depth: int = 3) -> None:
        super().__init__(depth, heuristic=False, alpha_beta=True)


class HeuristicMinimaxAgent(SearchAgent):
    def __init__(self, depth: int = 3) -> None:
        super().__init__(depth, heuristic=True, alpha_beta=False)


class HeuristicAlphaBetaAgent(SearchAgent):
    def __init__(self, depth: int = 3, *, order_actions: bool = True) -> None:
        super().__init__(depth, heuristic=True, alpha_beta=True, order_actions=order_actions)


class RandomAgent:
    def __init__(self, seed: int | None = None) -> None:
        self.random = Random(seed)

    def choose_action(self, state: GameState, player: int) -> Action:
        return self.random.choice(list(ALL_ACTIONS))


BUILTIN_AGENTS: dict[str, type[SearchAgent]] = {
    "minimax": MinimaxAgent,
    "alpha-beta": AlphaBetaAgent,
    "heuristic-minimax": HeuristicMinimaxAgent,
    "heuristic-alpha-beta": HeuristicAlphaBetaAgent,
}

