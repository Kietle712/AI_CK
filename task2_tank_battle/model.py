"""Object-oriented Tank Battle game model.

The state is deterministic. Each side performs one action per round; after the
second player's action, every bullet advances cell-by-cell up to three cells.
Walls, tanks, and bases absorb one hit and stop that bullet immediately.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum

Point = tuple[int, int]


class Player(IntEnum):
    PLAYER_1 = 0
    PLAYER_2 = 1


class Action(str, Enum):
    MOVE_UP = "MOVE_UP"
    MOVE_DOWN = "MOVE_DOWN"
    MOVE_LEFT = "MOVE_LEFT"
    MOVE_RIGHT = "MOVE_RIGHT"
    FIRE = "FIRE"
    STAY = "STAY"


DIRECTION: dict[Action, Point] = {
    Action.MOVE_UP: (0, -1),
    Action.MOVE_DOWN: (0, 1),
    Action.MOVE_LEFT: (-1, 0),
    Action.MOVE_RIGHT: (1, 0),
}
ALL_ACTIONS = tuple(Action)


@dataclass
class Tank:
    x: int
    y: int
    facing: Point
    hp: int = 6

    @property
    def position(self) -> Point:
        return self.x, self.y


@dataclass
class Base:
    x: int
    y: int
    hp: int = 9

    @property
    def position(self) -> Point:
        return self.x, self.y


@dataclass
class Bullet:
    x: int
    y: int
    dx: int
    dy: int
    owner: int

    @property
    def position(self) -> Point:
        return self.x, self.y


@dataclass
class GameState:
    width: int
    height: int
    walls: dict[Point, int]
    tanks: list[Tank]
    bases: list[Base]
    bullets: list[Bullet] = field(default_factory=list)
    to_move: int = 0
    round_number: int = 1
    winner: int | None = None  # 0/1 winner, -1 draw, None while nonterminal
    terminal: bool = False

    @classmethod
    def new_game(cls, scenario_seed: int = 0, size: int = 11) -> "GameState":
        if size < 9 or size % 2 == 0:
            raise ValueError("board size must be an odd integer of at least 9")
        middle = size // 2
        p1_base, p2_base = (1, 1), (size - 2, size - 2)
        p1_tank, p2_tank = (1, size - 2), (size - 2, 1)
        walls: dict[Point, int] = {}
        # Four central destructible walls are mirrored under a 180-degree turn.
        fixed = [(middle, middle - 1), (middle, middle + 1),
                 (middle - 1, middle), (middle + 1, middle)]
        for point in fixed:
            walls[point] = 3
        # Scenario seed selects another symmetric, reproducible obstacle pair.
        candidates = [((middle - 2, middle - 2), (middle + 2, middle + 2)),
                      ((middle - 2, middle + 2), (middle + 2, middle - 2))]
        pair = candidates[scenario_seed % len(candidates)]
        for point in pair:
            if point not in (p1_base, p2_base, p1_tank, p2_tank):
                walls[point] = 3
        return cls(
            size, size, walls,
            [Tank(*p1_tank, facing=(0, -1)), Tank(*p2_tank, facing=(0, 1))],
            [Base(*p1_base), Base(*p2_base)],
        )

    def clone(self) -> "GameState":
        return GameState(
            self.width, self.height, dict(self.walls),
            [Tank(t.x, t.y, t.facing, t.hp) for t in self.tanks],
            [Base(b.x, b.y, b.hp) for b in self.bases],
            [Bullet(b.x, b.y, b.dx, b.dy, b.owner) for b in self.bullets],
            self.to_move, self.round_number, self.winner, self.terminal,
        )

    def inside(self, point: Point) -> bool:
        x, y = point
        return 0 <= x < self.width and 0 <= y < self.height

    def is_blocked(self, point: Point, *, ignore_player: int | None = None) -> bool:
        if not self.inside(point) or point in self.walls:
            return True
        if any(base.hp > 0 and base.position == point for base in self.bases):
            return True
        return any(i != ignore_player and tank.hp > 0 and tank.position == point
                   for i, tank in enumerate(self.tanks))

    def successor(self, action: Action | str) -> "GameState":
        result = self.clone()
        result.apply_action(action)
        return result

    def apply_action(self, action: Action | str) -> None:
        if self.terminal:
            return
        action = Action(action)
        player = self.to_move
        tank = self.tanks[player]

        if action in DIRECTION:
            direction = DIRECTION[action]
            tank.facing = direction
            target = (tank.x + direction[0], tank.y + direction[1])
            if not self.is_blocked(target, ignore_player=player):
                tank.x, tank.y = target
        elif action == Action.FIRE:
            dx, dy = tank.facing
            self.bullets.append(Bullet(tank.x, tank.y, dx, dy, player))

        if player == 0:
            self.to_move = 1
        else:
            self._advance_bullets()
            self.round_number += 1
            self.to_move = 0
            self._update_terminal()

    def _advance_bullets(self) -> None:
        remaining: list[Bullet] = []
        for bullet in self.bullets:
            stopped = False
            for _ in range(3):
                next_point = (bullet.x + bullet.dx, bullet.y + bullet.dy)
                if not self.inside(next_point):
                    stopped = True
                    break
                bullet.x, bullet.y = next_point

                if next_point in self.walls:
                    self.walls[next_point] -= 1
                    if self.walls[next_point] <= 0:
                        del self.walls[next_point]
                    stopped = True
                    break

                hit_entity = False
                for owner, tank in enumerate(self.tanks):
                    if tank.hp > 0 and tank.position == next_point:
                        tank.hp -= 1
                        hit_entity = stopped = True
                        if tank.hp <= 0:
                            self.terminal = True
                            self.winner = 1 - owner
                            self.bullets = []
                            return
                        break
                if hit_entity:
                    break
                for owner, base in enumerate(self.bases):
                    if base.hp > 0 and base.position == next_point:
                        base.hp -= 1
                        hit_entity = stopped = True
                        if base.hp <= 0:
                            self.terminal = True
                            self.winner = 1 - owner
                            self.bullets = []
                            return
                        break
                if hit_entity:
                    break
            if not stopped:
                remaining.append(bullet)
        self.bullets = remaining

    def _update_terminal(self) -> None:
        eliminated = [self.tanks[i].hp <= 0 or self.bases[i].hp <= 0
                      for i in range(2)]
        if any(eliminated):
            self.terminal = True
            self.winner = -1 if all(eliminated) else (1 if eliminated[0] else 0)

    def signature(self) -> tuple[object, ...]:
        """Hashable state representation for search/transposition tables."""
        return (
            tuple((t.x, t.y, t.facing, t.hp) for t in self.tanks),
            tuple((b.x, b.y, b.hp) for b in self.bases),
            tuple(sorted((x, y, hp) for (x, y), hp in self.walls.items())),
            tuple(sorted((b.x, b.y, b.dx, b.dy, b.owner) for b in self.bullets)),
            self.to_move, self.round_number, self.winner, self.terminal,
        )


def manhattan(a: Point, b: Point) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

