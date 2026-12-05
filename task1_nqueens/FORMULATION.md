# Task 1 - Propositional Logic and Local Search

## Propositional formulation

Let `x[r,c]` be true exactly when a queen occupies row `r`, column `c`,
where `0 <= r,c < N`. There are `N * N` Boolean variables.

A valid N-Queens placement must satisfy these constraints:

1. Every row contains at least one queen.
2. No row contains more than one queen.
3. No column contains more than one queen.
4. No diagonal contains more than one queen.

For each row `r`, the at-least-one constraint is:

`(x[r,0] OR x[r,1] OR ... OR x[r,N-1])`

For any two distinct squares `(r1,c1)` and `(r2,c2)` that attack each
other, the at-most-one constraint is:

`(NOT x[r1,c1] OR NOT x[r2,c2])`

Two distinct squares attack each other when they share a row, share a
column, or satisfy `|r1-r2| = |c1-c2|` (share a diagonal). Each such
clause prevents both squares from containing queens at the same time.

The row constraints require exactly one queen per row. The column and
diagonal constraints prevent any two queens from attacking each other.
Therefore, every satisfying assignment represents a valid N-Queens board.

The implementation maps each square to a SAT variable using
`variable_id = r * N + c + 1`.

## Constraint discovery and CNF conversion

The encoder discovers conflicts by grouping squares into rows, columns,
and diagonals. A diagonal can be identified by the key `r-c` or `r+c`.

The conversion procedure is:

1. Create one Boolean variable for each board square.
2. For each row, add one at-least-one clause containing all variables in
   that row.
3. For each row, column, and diagonal, inspect every pair of distinct
   squares in that group. Add `(NOT x1 OR NOT x2)` for each pair.
4. Connect all clauses with AND. Each clause is an OR of literals, so
   the resulting formula is in Conjunctive Normal Form (CNF).

The clause count is:

`N + 2 * N * C(N,2) + 2 * sum((N-d)^2 for d=1,...,N-1)`

Here, `C(N,2)` is the number of unordered pairs among N squares. The first
term counts one at-least-one clause per row. The second term counts the
pairwise row and column constraints. The final term counts both diagonal
directions.

The function `encode_nqueens_cnf` builds these clauses. The function
`solve_with_glucose` passes them to PySAT's Glucose3 solver.

## Glucose3 experimental results

Glucose3 was run once for each board size. It reported SAT for every tested
value of N. The reported time includes Glucose3 initialization and solving;
CNF construction is not included.

| N | Result | CNF clauses | Solver time (seconds) |
|---:|:---:|---:|---:|
| 4 | SAT | 80 | 0.000230000 |
| 6 | SAT | 296 | 0.000458400 |
| 8 | SAT | 736 | 0.000897400 |
| 10 | SAT | 1,480 | 0.001726500 |
| 12 | SAT | 2,608 | 0.002206000 |

### Example Glucose3 result for N=8

The following is the output from a separate Glucose3 run.

```text
Glucose3: SAT=True, clauses=736, time=0.001139s

. . Q . . . . .
. . . . . Q . .
. . . Q . . . .
. Q . . . . . .
. . . . . . . Q
. . . . Q . . .
. . . . . . Q .
Q . . . . . . .
```

The row index for each column, using zero-based indices, is
`[7, 3, 0, 2, 5, 1, 6, 4]`.

## Min-Conflicts formulation

The local-search state stores one row value for each column. Thus, every
state has exactly N queens and column conflicts are impossible. A queen is
conflicted if another queen shares its row or diagonal.

Standard Min-Conflicts selects a random conflicted column and assigns it a
row that minimizes the number of resulting attacks. The proposed
most-conflicted heuristic selects a queen involved in the most attacks,
then uses the same minimum-conflict row rule. Ties are randomized, and
random restarts help escape plateaus.

## Min-Conflicts experimental comparison

Both Min-Conflicts variants were evaluated over 30 seeded trials for each
board size. The table reports the success rate, mean number of steps, mean
restarts, and mean running time.

| N | Algorithm | Success rate | Mean steps | Mean restarts | Mean time (seconds) |
|---:|---|---:|---:|---:|---:|
| 4 | Min-Conflicts | 1.000 | 9.87 | 0.00 | 0.000140747 |
| 4 | Most-conflicted | 1.000 | 10.03 | 0.00 | 0.000141143 |
| 6 | Min-Conflicts | 1.000 | 348.83 | 0.17 | 0.008109307 |
| 6 | Most-conflicted | 1.000 | 475.83 | 0.33 | 0.011610817 |
| 8 | Min-Conflicts | 1.000 | 103.77 | 0.03 | 0.004939867 |
| 8 | Most-conflicted | 1.000 | 194.87 | 0.13 | 0.007232793 |
| 10 | Min-Conflicts | 1.000 | 189.33 | 0.03 | 0.010273517 |
| 10 | Most-conflicted | 1.000 | 243.97 | 0.10 | 0.013301787 |
| 12 | Min-Conflicts | 1.000 | 109.23 | 0.03 | 0.010529193 |
| 12 | Most-conflicted | 1.000 | 218.33 | 0.10 | 0.016961433 |

Both methods solved all 30 trials at every tested size. The most-conflicted
heuristic did not reduce the search effort in these experiments: it used more
mean steps and more mean restarts for N=6 through N=12, and its mean running
time was also higher for those sizes. At N=4, the two methods were close, with
standard Min-Conflicts slightly lower in steps and time. Thus, the proposed
variable-selection heuristic was successful at finding solutions but did not
outperform standard Min-Conflicts on the tested sizes and metrics.

The experiment can be reproduced from the project root with:

`py -3 -m task1_nqueens.experiment --sizes 4 6 8 10 12 --trials 30 --seed 2026 --csv results/nqueens_req3.csv`
