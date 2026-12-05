"""Fair root-search comparison on shared Tank Battle scenarios."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

try:
    from .agents import (AlphaBetaAgent, HeuristicAlphaBetaAgent,
                         HeuristicMinimaxAgent, MinimaxAgent, evaluate_state)
    from .model import ALL_ACTIONS, GameState
except ImportError:  # direct script execution from this task folder
    from agents import (AlphaBetaAgent, HeuristicAlphaBetaAgent,
                        HeuristicMinimaxAgent, MinimaxAgent, evaluate_state)
    from model import ALL_ACTIONS, GameState


AGENT_TYPES = {
    "Minimax": MinimaxAgent,
    "Alpha-Beta": AlphaBetaAgent,
    "Heuristic Minimax": HeuristicMinimaxAgent,
    "Heuristic Minimax + Alpha-Beta": HeuristicAlphaBetaAgent,
}


def run_comparison(depth: int, scenarios: int) -> list[dict[str, object]]:
    if depth < 1 or scenarios < 1:
        raise ValueError("depth and scenario count must be positive")
    rows: list[dict[str, object]] = []
    for scenario in range(scenarios):
        common_state = GameState.new_game(scenario)
        for name, agent_type in AGENT_TYPES.items():
            agent = agent_type(depth=depth)
            action = agent.choose_action(common_state.clone(), player=0)
            stats = agent.last_stats
            assert stats is not None
            first_action_state = common_state.successor(action)
            # Shared two-action horizon: after the same response search for all
            # algorithms, bullets advance and all scores use the same heuristic.
            common_round_score = min(
                evaluate_state(first_action_state.successor(reply),
                               player=0, heuristic=True)
                for reply in ALL_ACTIONS
            )
            rows.append({
                "scenario": scenario, "algorithm": name, "depth_limit": depth,
                "action": action.value, "explored_nodes": stats.nodes,
                "leaf_states": stats.leaves, "alpha_beta_cutoffs": stats.cutoffs,
                "depth_reached": stats.max_depth_reached,
                "elapsed_ms": round(stats.elapsed_seconds * 1000, 4),
                "common_round_score": round(common_round_score, 3),
                "agent_search_score": round(stats.score, 3),
            })

    for name in AGENT_TYPES:
        group = [row for row in rows if row["algorithm"] == name]
        rows.append({
            "scenario": "MEAN", "algorithm": name, "depth_limit": depth,
            "action": "", "explored_nodes": round(statistics.mean(r["explored_nodes"] for r in group), 2),
            "leaf_states": round(statistics.mean(r["leaf_states"] for r in group), 2),
            "alpha_beta_cutoffs": round(statistics.mean(r["alpha_beta_cutoffs"] for r in group), 2),
            "depth_reached": round(statistics.mean(r["depth_reached"] for r in group), 2),
            "elapsed_ms": round(statistics.mean(r["elapsed_ms"] for r in group), 4),
            "common_round_score": round(statistics.mean(r["common_round_score"] for r in group), 3),
            "agent_search_score": round(statistics.mean(r["agent_search_score"] for r in group), 3),
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--scenarios", type=int, default=8)
    parser.add_argument("--csv", type=Path, default=Path("tank_search_results.csv"))
    args = parser.parse_args()
    rows = run_comparison(args.depth, args.scenarios)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("algorithm | scenario | nodes | leaves | cutoffs | depth | time ms | common round score")
    for row in rows:
        print(f"{row['algorithm']} | {row['scenario']} | {row['explored_nodes']} | "
              f"{row['leaf_states']} | {row['alpha_beta_cutoffs']} | "
              f"{row['depth_reached']} | {row['elapsed_ms']} | "
              f"{row['common_round_score']}")
    print(f"CSV written to {args.csv.resolve()}")


if __name__ == "__main__":
    main()
