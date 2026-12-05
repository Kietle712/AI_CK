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
configuration combines it with alpha-beta pruning and action ordering. All
algorithms use the same six actions and transition function. The experiment
calls each configuration at the same depth on the same seeded states, recording
nodes, leaves, cutoffs, depth, time, and a common two-action-horizon score.

The PyGame interface uses the same `GameState` and can import another group's
agent using `module:ClassName`; see the root README for the interface contract.
