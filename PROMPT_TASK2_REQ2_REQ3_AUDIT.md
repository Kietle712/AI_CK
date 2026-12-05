# Prompt - Complete Task 2 requirements 2 and 3

Use the assignment PDF and existing project files to finish the remaining
Task 2 evidence and integration issues. Preserve the working game/search
behavior unless a reproducible defect requires a minimal fix.

## Confirmed current state

- `task2_tank_battle/experiments.py` compares Minimax, Alpha-Beta, Heuristic
  Minimax, and Heuristic Minimax + Alpha-Beta on shared seeded scenarios and
  the same depth. It records elapsed time, nodes, leaves, cutoffs, depth, and
  scores.
- A depth-3, eight-scenario run completed successfully and produced
  `tmp/tank_full_audit.csv`; the repository currently has no `results/tank.csv`.
- `module:Class` with `--plugin-dir` loaded a dummy agent and entered the
  PyGame loop successfully.
- A `.py` plugin specified by an absolute Windows path fails. Reproduction:
  `C:\path\demo_agent.py:DemoAgent` is split at the drive colon and causes
  `ModuleNotFoundError: No module named 'C'` in `plugins.py`.

## Requirement 2 - Experiment completion

1. Run the existing comparison at depth 3 across the intended eight seeded
   scenarios and save an official result file under `results/`.
2. Verify the CSV contains results for all four algorithms on the same scenario
   IDs and depth, plus the mean rows.
3. Add a compact result table and an evidence-based interpretation to the
   Tank Battle formulation/final report. Cover time, explored nodes, depth, and
   cutoffs. State the machine/runtime used for timing.
4. Keep the scratch audit CSV separate from the chosen official result file;
   do not silently combine measurements from different runs.

## Requirement 3 - UI and external agent integration

1. Fix plugin spec parsing so `module:Class`, relative `.py` paths, and absolute
   Windows `.py` paths are distinguished without splitting a drive letter.
2. Test the documented `module:Class` plus `--plugin-dir` flow and the absolute
   file-path flow with a temporary agent implementing `choose_action(state,
   player)` and returning a legal action.
3. Run a short built-in-versus-plugin game through the UI or a headless UI
   smoke check. Confirm the same `GameState` transition model is used.
4. If an actual class from another group is available, test it as well; do not
   claim that integration has been verified with a real external agent when
   only a dummy agent was used.

## Acceptance criteria

- A persistent, reproducible experiment CSV exists and matches the report.
- The report explains what the four configurations show without unsupported
  performance claims.
- Both module-based and supported file-based plugin imports pass on Windows.
- The UI can start a game with the external agent and process its legal action.
- Report changed files, commands, exit codes, test outcomes, and remaining
  limitations. Do not claim Tasks 2.2 or 2.3 complete if any acceptance item
  remains unchecked.
