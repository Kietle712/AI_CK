# Introduction to AI - Final Project Source

This folder contains the three source-code tasks in the assignment. Each task
is an object-oriented Python package and can be run independently. Use Python
3.10 or newer.

## Setup

Run from this `source` folder:

```bash
python -m pip install -r requirements.txt
```

On Windows PowerShell, use `py -3` in place of `python` if the `python`
command is not on PATH. On macOS or Linux, use `python3` if needed.

The course sheet names `REAME.md` and `requirement.txt`; matching copies are
included for that checklist as well as the conventional `README.md` and
`requirements.txt` names.

## Task 1 - N-Queens

For an N by N board, variable `x[r,c]` is true exactly when square `(r,c)` has
a queen. The CNF contains one at-least-one clause and pairwise at-most-one
clauses for each row, pairwise at-most-one clauses for every column, and
pairwise at-most-one clauses for each diagonal. Exactly one queen per row and
at most one per column entails exactly N queens. The encoded clause count is

`N + 2*N*C(N,2) + 2*sum((N-d)^2 for d=1..N-1)`.

Glucose3 solves the CNF through PySAT. The local-search version represents a
state as one row per column. Standard Min-Conflicts selects a random conflicted
queen; the proposed heuristic selects a queen involved in the most attacks,
then assigns a minimum-conflict row. Both use randomized tie-breaking and
restarts.

```bash
python -m task1_nqueens.nqueens_ui
python -m task1_nqueens.nqueens 8 --solver glucose
python -m task1_nqueens.nqueens 50 --solver heuristic --seed 7
python -m task1_nqueens.experiment --sizes 4 6 8 10 12 --trials 30 --csv results/nqueens_req3.csv
```

The PyGame interface lets you choose N and display solutions from Glucose3,
standard Min-Conflicts, or the most-conflicted variable heuristic.

The experiment reports the Glucose3 clause count/time and compares both
Min-Conflicts variants by success rate, steps, restarts, and running time.

## Task 2 - Tank Battle

`GameState` owns the board, tanks, bases, destructible walls, bullets, turn, and
terminal result. Each player has the six specified actions. After player 2's
action, each bullet advances up to three cells, checking collisions after each
cell. A tank or base reaching zero HP ends the game immediately; the other
player wins. Minimax, Alpha-Beta, Heuristic Minimax,
and Heuristic Minimax with Alpha-Beta share the same transition model. The
heuristic values HP, objective distance, facing, and bullet threats.

```bash
python -m task2_tank_battle.game_ui --p1 human --p2 heuristic-alpha-beta --depth 3
python -m task2_tank_battle.game_ui --p1 minimax --p2 heuristic-alpha-beta --depth 3
python -m task2_tank_battle.experiments --depth 3 --scenarios 8 --csv results/tank.csv
```

The first command opens the human-playable PyGame interface. The plugin example
below is only a template: replace `other_team`, `MyAgent`, and the directory with
the actual external module, class, and folder provided by that group.

Controls for a human: arrow keys move/turn, Space fires, S stays, R restarts,
and Escape exits. Search experiments call every algorithm on the same seeded
scenarios, board, and depth, and report elapsed time, explored/leaf nodes,
cutoffs, achieved depth, and a shared two-action-horizon heuristic score after
the opponent's response and bullet phase.

### Import another group's agent

Pass a Python module and class to `--p1` or `--p2`; use `--plugin-dir` for the
directory containing it:

```bash
python -m task2_tank_battle.game_ui --p1 other_team:MyAgent --p2 heuristic-alpha-beta --plugin-dir ../other_team
```

A single `.py` file can be given directly, as a relative path, an absolute
path, or a Windows path (the class name is taken after the last colon):

```bash
python -m task2_tank_battle.game_ui --p1 task2_tank_battle/plugin_example/greedy_agent.py:GreedyAgent --p2 heuristic-alpha-beta
python -m task2_tank_battle.game_ui --p1 "C:\teams\other_team\agent.py:MyAgent" --p2 minimax
```

The class may take `depth=...` or have a no-argument constructor. It must
implement `choose_action(state, player)` and return an `Action` or one of the
six action names (upper or lower case). The agent receives a copy of the state,
so it cannot change the real game. If it raises an error or returns an illegal
action, the UI plays `STAY` for that turn and shows the reason in the side
panel, so a match between two groups' agents is never stopped by one bad move.
The shared API is in `task2_tank_battle/model.py`; `plugin_example/greedy_agent.py`
is a self-contained example that imports nothing from this package.

Useful options: `--move-delay 250` (pause between agent moves, ms),
`--max-plies N`, `--exit-on-game-over` and `--screenshot out.png`.

## Task 3 - Kakuro

Each white cell is a variable with domain `{1,...,9}`. Every across/down run
requires distinct digits with the clue sum. The solver enforces generalized
arc consistency by retaining only values supported by a valid run tuple, then
uses backtracking with MRV, degree tie-breaking, and least-constraining-value
ordering. The two boards in `puzzle_data.py` are transcribed from the example
and complex test figure in the assignment.

For speed, the run propagator checks each digit combination of a clue with a
small bipartite matching instead of enumerating every ordered tuple; the
result is identical (verified by unit tests) and up to about 60 times faster
on long runs. `solve_with_restarts` adds randomized restarts with a doubling
node limit, which removes the thrashing seen on large random boards.

```bash
python -m task3_kakuro.experiment --runs 10 --csv results/kakuro.csv
python -m task3_kakuro.kakuro_ui --puzzle complex
```

The experiment solves every board 10 times, validates each answer, proves
whether the solution is unique, and then runs a stress/ablation study on 40
seeded random boards (`results/kakuro_ablation.csv`). Use `--stress 0` to skip
the ablation.

The UI shows the domains in white cells and can play the recorded guesses,
propagation reductions, contradictions, and backtracking steps. The complex
9 by 9 assignment test is selected by default; Next Puzzle also includes a
small 4 by 4 board whose trace demonstrates failed search branches and domain
restoration. Use Solve, Step, Play/Pause, Reset, or Next Puzzle.

## Tests

```bash
python -m unittest task2_tank_battle.test_plugins task3_kakuro.test_kakuro -v
```

The Tank Battle tests load agents as `module:Class`, packages, relative,
absolute and Windows-style file paths, and play short games through the real
PyGame loop with SDL's dummy video driver (no window is opened).
