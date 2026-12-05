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

For each run, the propagator enumerates ordered distinct digit tuples whose
sum equals the clue. A value remains in a cell's domain only if at least one
tuple supports that value and every other tuple position is compatible with
the current domains. It revisits runs to a fixed point; this is generalized arc
consistency for the combined sum and all-different run constraint.

If propagation does not solve the board, backtracking selects an unassigned
cell by minimum remaining values (MRV), breaks ties by highest degree, and
tries least-constraining values first. A failed branch restores the parent's
domain snapshot and records a backtrack event. The assignment's complex board
is solved and validated by `experiment.py`; a supplemental 4 by 4 search-demo
board makes failed branches visible in the UI even though strong propagation
solves the provided boards without guesses.
