# Task 2 - Tank Battle as a Zero-Sum Game

## Game components

- **State:** board dimensions; wall hit points; each player's tank position,
  facing, and HP; each base's position and HP; bullets and their directions;
  player to move; round number; terminal flag and winner.
- **Players:** `P1 = 0` and `P2 = 1`, alternating one action at a time.
- **Actions:** `MOVE_UP`, `MOVE_DOWN`, `MOVE_LEFT`, `MOVE_RIGHT`, `FIRE`,
  `STAY`. A move advances one cell if the destination is free and updates
  facing. A shot uses the current facing.
- **Transition:** movement and firing are applied on each turn. After P2 acts,
  each bullet advances up to three cells. Collision is checked after every
  cell; the first wall, tank, or base hit loses one HP and stops that bullet.
  Walls have 3 HP, tanks 6 HP, bases 9 HP; each hit deals 1 damage.
- **Terminal state:** a tank or base reaches zero HP. The game ends immediately
  when that entity is destroyed, and the opposing player wins.
- **Utility:** zero-sum: `U_1(s) = -U_0(s)`. Terminal win/loss/draw values are
  `+1,000,000`, `-1,000,000`, and `0`. At depth cutoffs, the material evaluator
  weights tank HP by 8 and base HP by 15. The heuristic evaluator also scores
  objective distance, facing alignment, and bullets near enemy tanks.

## Search algorithms

`SearchAgent` uses depth-limited minimax. `MinimaxAgent` evaluates cutoffs with
the material evaluator; `AlphaBetaAgent` adds alpha-beta bounds without changing
the evaluation. `HeuristicMinimaxAgent` uses the richer evaluator; the final
configuration combines it with alpha-beta pruning. During interactive play it
also orders actions by estimated value. All algorithms use the same six actions
and transition function.

The PyGame interface uses the same `GameState` and can import another group's
agent using `module:ClassName`; see the root README for the interface contract.

## Task 2.2 — Search comparison

The benchmark evaluates player 1's next action in eight shared positions on
11 × 11 boards. The positions cover two initial layouts, two openings with
bullets in flight, and four tactical positions involving facing tanks, low HP,
or destructible cover. All four configurations use the same action order and
three-ply depth limit. A ply is one player's action. Each configuration runs
five times per position on Windows 11 with Python 3.14.0 and an AMD Ryzen 5
7640HS. Time is the mean of the eight per-position medians. Node counts include
the root and terminal states.

| Configuration | Mean nodes | Mean cutoffs | Depth reached | Time (ms) | Mean two-action score |
|---|---:|---:|---:|---:|---:|
| Minimax | 253.75 | 0 | 3 | 0.7166 | -4.510 |
| Alpha-Beta | 59.00 | 10.00 | 3 | 0.1721 | -4.510 |
| Heuristic Minimax | 253.75 | 0 | 3 | 0.9143 | -2.116 |
| Heuristic Minimax + Alpha-Beta | 109.00 | 17.75 | 3 | 0.4098 | -2.116 |

Alpha-Beta reduced the average explored states by 76.7% with material
evaluation and by 57.0% with the richer heuristic. In each pair, it preserved
the root score and selected action in all eight positions. The shared
two-action score evaluates the chosen action after the opponent's worst reply
and the resulting bullet phase with the same heuristic for all agents. It
measures short-horizon position quality. Match win rate would require complete
games against controlled opponents.

Run from the project directory to reproduce [the CSV](../results/tank.csv).

```bash
python -m task2_tank_battle.experiments --depth 3 --scenarios 8 --repeats 5 --csv results/tank.csv
```
