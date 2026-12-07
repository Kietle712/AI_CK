# Task 3 - Kakuro CSP

## Variables and constraints

Each white cell `(r,c)` is a variable `X[r,c]` with domain `{1,2,...,9}`.
Every across or down clue defines a run constraint on the contiguous white
cells it points to:

- the values sum to the clue target; and
- all values in that run are distinct.

The assignment's 5 by 5 example and complex 9 by 9 board are represented as
ASCII tokens in `puzzle_data.py`: `W` is a white cell, `#` is a blank black
cell, `A<number>` starts an across run, and `D<number>` starts a down run.
A clue cell may have both tokens, as in `A20/D12`.

## Propagation and search

For each run, a value stays in a cell's domain only if some legal completion of
the run uses it: distinct digits, correct sum, and every other cell taking a
value from its own current domain. This is generalized arc consistency (GAC)
for the combined sum + all-different constraint. Instead of enumerating every
ordered tuple (up to 9! = 362,880 for a nine-cell run), the propagator loops
over the digit *sets* that reach the sum (at most 126) and checks, with a
bipartite matching between cells and digits, whether the remaining cells can
still receive distinct digits. The result is identical to tuple filtering
(checked on 1,500 random domain sets by `test_kakuro.py`). Runs are revisited
until no domain changes (fixed point); an empty domain is a contradiction.

If propagation leaves undecided cells, backtracking search (Lecture 08) picks a
cell by minimum remaining values (MRV), breaks ties by degree (most undecided
neighbours), and tries least-constraining values (LCV) first. After each guess
GAC runs again (maintaining arc consistency). A failed branch restores the
parent's domain snapshot and counts one backtrack.

`solve_with_restarts` wraps the same search with randomized restarts: the
first attempt may use 100 nodes, every next attempt doubles the limit and uses
a different random MRV tie-break. This removes the thrashing of chronological
backtracking on large, loosely constrained boards (see the ablation below).

## Evaluation

Reproduce with `python -m task3_kakuro.experiment --runs 10`. Timing was
measured with Python 3.13 on a Linux x86-64 container; absolute times differ on
other machines, while node and backtrack counts are deterministic.

### Assignment boards (10 runs each, `results/kakuro.csv`)

| Board | Vars | Runs | Solved | Unique | Same answer | Nodes | Backtracks | Reductions | Mean time (s) | Std (s) |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|---:|
| Example 5x5 | 12 | 8 | 10/10 | yes | yes | 1 | 0 | 30 | 0.0012 | 0.0007 |
| Complex 9x9 | 48 | 28 | 10/10 | yes | yes | 1 | 0 | 164 | 0.0075 | 0.0003 |
| Backtracking demo 4x4 | 9 | 6 | 10/10 | no (>=2) | yes | 6 | 1 | 34 | 0.0031 | 0.0013 |

**Correctness.** Every returned assignment is checked against all sum and
all-different constraints (the solver raises an error otherwise). An exhaustive
search confirms that the example and the complex board each have exactly one
solution, so the solver's answer is *the* answer. **Stability.** The search is
deterministic: all 10 runs give the same answer and the same node counts; the
timing spread is below 0.001 s. **Effectiveness.** On both assignment boards
GAC alone reaches the solution at the root (1 node, 0 backtracks); the complex
board needs 164 domain reductions and about 8 ms. The 4x4 demo board is not
fully decided by GAC, so it shows guessing, a contradiction and one backtrack.

### Stress / ablation (40 seeded random boards 6x6-12x12, node limit 20,000, `results/kakuro_ablation.csv`)

| Configuration | Solved | Hit limit | Mean nodes | Median nodes | Mean time (s) | Max time (s) |
|---|---:|---:|---:|---:|---:|---:|
| GAC + MRV/Degree + LCV + restarts | 40 | 0 | 170.4 | 14.0 | 0.389 | 7.72 |
| GAC + MRV/Degree + LCV | 39 | 1 | 556.7 | 14.0 | 1.691 | 62.38 |
| GAC + MRV/Degree | 39 | 1 | 550.1 | 16.0 | 1.842 | 69.07 |
| GAC + static row order | 40 | 0 | 45.6 | 11.5 | 0.113 | 2.07 |
| Plain backtracking (no propagation) | 13 | 27 | 14,306.2 | 20,000 | 0.249 | 0.52 |

The random boards are generated from a hidden filled grid, so each has at least
one solution but usually many. Findings:

- Constraint propagation is the decisive part: without it only 13/40 boards
  are solved within 20,000 nodes, with it every configuration solves 39-40.
- MRV/degree with or without LCV fails on one 12x12 board (86 variables):
  an early wrong value is refuted only deep in the tree, so chronological
  backtracking thrashes. Randomized restarts fix this (40/40, max 7.7 s).
- On this random set the simple row-major order needs the fewest nodes. A
  likely reason is that it fills neighbouring cells together, so a mistake is
  detected close to where it was made, while MRV jumps between distant regions.
  MRV is therefore not universally better; we report this as measured.
- All configurations returned only valid answers (`invalid_answers = 0`).

## Task 3.3 — Solver trace visualization

The PyGame interface replays the solver's recorded domain snapshots. White
cells show their remaining digits. Blue marks domains changed since the
previous trace event, and the yellow border marks the variable associated with
the current step. The side panel shows the event, its reason, and its search
depth. Solve records the trace, Step and Previous navigate it, Play/Pause
controls playback, and Reset restores the initial domains.

| Evidence | Observation |
|---|---|
| [Propagation on the 5 × 5 example](../results/kakuro_propagation.png) | A run constraint removes digits from a highlighted variable's domain. |
| [Backtracking on the 4 × 4 demo](../results/kakuro_backtracking.png) | The solver rejects a guess and restores several domains. The trace contains two backtrack events. |
| [Solved 9 × 9 assignment board](../results/kakuro_complex_solved.png) | The trace reaches a valid solution for all 48 white cells and 28 runs through propagation. |

Launch the UI from the project directory with `python -m task3_kakuro.kakuro_ui
--puzzle complex`. Use **Next puzzle** to open the example or backtracking demo.
