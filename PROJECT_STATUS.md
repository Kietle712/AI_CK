# Full Project Audit Checklist

**Audit date:** 2026-12-05  
**Scope:** Every requirement under Tasks 1, 2, and 3 in the course PDF.  
**Meaning of percentages:** Estimated readiness against the checked requirements,
not a prediction or guarantee of the instructor's grade.

**Member 3 update — 2026-12-07.** The Tank Battle comparison now has a
[persistent CSV](results/tank.csv) and a [report table](task2_tank_battle/FORMULATION.md#task-22--search-comparison).
The Kakuro trace UI wraps status messages, highlights domain updates, and
ships with [three verification figures](task3_kakuro/CSP_FORMULATION.md#task-33--solver-trace-visualization).
The dated audit below records the project state before these updates.

## Completion estimate

| Task / requirement | Estimate | Status |
|---|---:|---|
| Task 1, requirement 1 | 100% | CNF implementation and formulation checked |
| Task 1, requirement 2 | 100% | All explicit rubric items are implemented and evidenced |
| Task 1, requirement 3 | 100% | Both local-search methods and seeded comparison checked |
| **Task 1 overall** | **100%** | All three explicit rubric requirements are covered |
| Task 2, requirement 1 | 100% | Formulation and game-state behavior checked |
| Task 2, requirement 2 | 85% | Experiment implementation passes; official result artifact/report is missing |
| Task 2, requirement 3 | 90% | Documented plugin flow works; one Windows file-path case fails |
| **Task 2 overall** | **91%** | Weighted estimate using PDF point values 1.0, 1.5, and 0.5 |
| Task 3, requirement 1 | 100% | CSP model and search techniques checked |
| Task 3, requirement 2 | 90% | Complex case solves repeatedly; report evidence is incomplete/stale |
| Task 3, requirement 3 | 95% | UI renders domains and backtracking; one status line is truncated |
| **Task 3 overall** | **95%** | Minor report/UI polish remains |
| **Tasks 1-3 combined** | **95%** | Readiness estimate only; not a score prediction |

## Task 1 - Local Search and Propositional Logic

### Requirement 1 - Propositional formulation and CNF

- [x] One Boolean variable per square with a unique SAT variable mapping.
- [x] At-least-one queen clause per row.
- [x] Pairwise at-most-one clauses for rows, columns, and both diagonal slopes.
- [x] Explain attacking-pair discovery and conversion to binary CNF clauses.
- [x] Clause-count formula matches generated CNF for `N=4..12`.

### Requirement 2 - Glucose3 and increasing N

- [x] PySAT Glucose3 returns SAT models and a board.
- [x] Increasing sizes `N=4,6,8,10,12` meet `N >= 4`.
- [x] Clause counts, solver times, and SAT outcomes are recorded.
- [x] N=8 solver output was checked as a valid placement.
- [x] The current result table matches `results/nqueens_req3.csv`.

**Non-scoring reproducibility polish (resolved):** `README.md` and
  `REAME.md` now use the same `results/nqueens_req3.csv` output path as the
  Task 1 report and include interpreter notes for Windows PowerShell, macOS,
  and Linux. Their SHA256 hashes match. The user's Windows run used Python
  3.12.5. These documentation details are not separate rubric items.

### Requirement 3 - Min-Conflicts and variable heuristic

- [x] Standard Min-Conflicts and the most-conflicted-variable heuristic are
  implemented.
- [x] Both variants were compared over 30 seeded trials for each reported N.
- [x] Success rate, steps, restarts, and runtime are recorded.
- [x] Both variants solved every recorded trial.
- [x] The report accurately says the proposed heuristic did not outperform the
  standard method on the tested sizes and metrics.

## Task 2 - Adversarial Search

### Requirement 1 - Zero-sum formulation and search

- [x] State, players, actions, transition, terminal conditions, and utility are
  defined.
- [x] Minimax, Alpha-Beta, and heuristic variants use the shared transition
  model.
- [x] Targeted checks passed for turns, movement, bullet range/collisions, HP,
  winner, and zero-sum utility.
- [x] Four agents completed a depth-2, two-scenario smoke run.

### Requirement 2 - Four-algorithm experiment

- [x] The experiment compares Minimax, Alpha-Beta, Heuristic Minimax, and
  Heuristic Minimax + Alpha-Beta on the same seeded scenarios and depth.
- [x] A full depth-3, eight-scenario run completed in the audit.
- [x] Output includes time, explored nodes, leaves, cutoffs, depth, and scores.
- [ ] `results/tank.csv` is absent; the completed audit run is only in
  `tmp/tank_full_audit.csv`.
- [ ] Add a persistent result table and short interpretation to the report.

### Requirement 3 - PyGame and external agents

- [x] The PyGame interface supports human play and built-in agent matchups.
- [x] The documented `module:Class` plus `--plugin-dir` flow loaded a dummy
  external agent and entered the game loop.
- [ ] A `.py` plugin specified by an absolute Windows path fails because
  `plugins.py` splits the spec at the drive-letter colon (`C:`). The error was
  `ModuleNotFoundError: No module named 'C'`.
- [ ] Test the import flow with an actual external group agent when available.

## Task 3 - Kakuro CSP

### Requirement 1 - CSP formulation and algorithms

- [x] Variables, domains, across/down sum constraints, and all-different
  constraints are identified.
- [x] Tuple-based generalized arc consistency, MRV, degree tie-breaking, and
  least-constraining-value search are described and implemented.
- [x] The example and complex boards match the assignment diagrams on visual
  inspection.

### Requirement 2 - Correctness, stability, and effectiveness

- [x] The solver validates its completed assignment against every run.
- [x] The complex 9x9 puzzle solved in 5/5 runs with 48 variables and 28 runs.
- [x] The search-demo puzzle exercises branching and backtracking (6 nodes,
  2 backtracks in the stored run).
- [ ] `results/kakuro.csv` has older timing results; the fresh audit results
  were written to `tmp/kakuro_audit.csv`.
- [ ] Add a result table and interpret the complex-case stability/effectiveness
  in the final report or CSP formulation.

### Requirement 3 - UI visualization

- [x] The UI displays domains in white cells and recorded propagation/search
  trace events.
- [x] A dummy-display UI run rendered the search-demo backtracking event; the
  screenshot is `tmp/kakuro_ui_backtrack.png`.
- [ ] The bottom status text is sliced to 48 characters and visibly truncates
  longer messages; wrap it or provide a readable full message for polish.

## Verification evidence

- Task 1: CNF counts and Glucose3 solutions passed for every `N=4..12`; 90
  seeded Min-Conflicts checks produced valid boards; the 30-trial experiment
  for `N=4,6,8,10,12` completed successfully.
- Task 2 requirement 2: `--depth 3 --scenarios 8` completed with 8 shared
  scenarios and mean rows for all four configurations. Alpha-Beta reduced
  mean explored nodes from 258 to 58 in this run.
- Task 2 requirement 3: documented module/plugin-dir import and PyGame loop
  passed with a dummy agent; absolute Windows `.py` path mode failed as noted.
- Task 3: `--runs 5` completed with 1.000 success rate for the example,
  complex, and search-demo boards; complex solution validation is enforced by
  the solver. The backtracking UI frame was visually inspected.
- These are focused audits and smoke/behavior checks, not exhaustive tests of
  every UI interaction, game state, or external teammate implementation.

## Prompts for incomplete tasks

- [PROMPT_TASK2_REQ2_REQ3_AUDIT.md](PROMPT_TASK2_REQ2_REQ3_AUDIT.md) - persist
  Task 2 experiment evidence and fix/test plugin path handling.
- [PROMPT_TASK3_FINALIZE.md](PROMPT_TASK3_FINALIZE.md) - publish current Kakuro
  evaluation evidence and fix the truncated UI status line.

## Files updated during this audit

- `task1_nqueens/FORMULATION.md` - latest N-Queens tables and comparison.
- `PROJECT_STATUS.md` - full Task 1-3 checklist and findings.
- Task-specific prompt files listed above - handoff instructions for remaining
  work.
