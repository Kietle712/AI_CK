# Prompt - Finalize Task 3 evidence and UI polish

Audit and finish Task 3 (Kakuro CSP) against the assignment PDF. Keep the
current solver architecture unless a concrete defect is reproduced.

## Confirmed current state

- `task3_kakuro/kakuro.py` models white cells with domains 1-9, distinct-digit
  sum runs, tuple-based generalized arc consistency, MRV, degree tie-breaking,
  least-constraining values, backtracking, and solution validation.
- `task3_kakuro/experiment.py --runs 5` completed successfully. The complex
  9x9 puzzle solved in all five runs and is validated by the solver.
- `results/kakuro.csv` exists but contains older timing measurements; the fresh
  audit run is in `tmp/kakuro_audit.csv`.
- The UI rendered domains and a backtracking event for the `search-demo` puzzle.
  Its bottom status line uses `status[:48]` and visibly truncates longer text.

## Requirement 2 - Complex-case evaluation

1. Choose a canonical Kakuro result CSV. Preserve the existing CSV unless the
   selected source-of-truth plan explicitly updates it.
2. Re-run the example, complex 9x9, and search-demo cases. Confirm every
   returned assignment passes `is_valid_solution`; repeat the complex case at
   least five times and record success rate, nodes, backtracks, propagations,
   depth, and runtime.
3. Add a compact result table and a short interpretation to
   `task3_kakuro/CSP_FORMULATION.md` or the final report. Explain that the
   provided complex board currently reaches a solution through propagation
   without search, while the supplemental search-demo board exercises
   backtracking.
4. State the timing environment and align the report command with the chosen
   CSV path.

## Requirement 3 - UI visualization

1. Replace fixed 48-character status clipping with readable wrapping or a
   layout that preserves the full status text.
2. Verify the complex board displays domains and propagation reductions.
3. Verify the search-demo board displays guesses, contradictions,
   backtracking, domain restoration, and solver metrics.
4. Capture clear screenshots for the two relevant states for the project
   report/demo, and confirm Solve, Step, Play/Pause, Reset, and Next Puzzle work.

## Acceptance criteria

- The chosen results CSV, report, and reproduction command agree.
- All reported solutions are valid and the five-run complex result is recorded.
- The UI visibly demonstrates both propagation and at least one backtrack.
- Long status messages remain readable and the controls still work.
- Report exact commands, outcomes, changed files, and any remaining limits.
