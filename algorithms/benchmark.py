"""Modulo de benchmarks reproduziveis e comparacoes entre abordagens de PD."""

from __future__ import annotations

from typing import Any, Dict, List

from algorithms.bellman_ford import solve_bellman_ford
from algorithms.knapsack import (
    solve_knapsack_greedy,
    solve_knapsack_iterative,
    solve_knapsack_recursive,
)
from algorithms.lis import solve_lis_iterative, solve_lis_patience
from algorithms.sequence_alignment import solve_sequence_alignment
from algorithms.stamps import solve_stamps_greedy, solve_stamps_iterative
from algorithms.weighted_interval import (
    solve_weighted_interval_greedy,
    solve_weighted_interval_iterative,
    solve_weighted_interval_recursive,
)
from scripts.generate_data import (
    generate_activities,
    generate_command_session,
    generate_equipment,
    generate_exercises,
    generate_park_graph,
    generate_stamps_case,
)


def run_benchmark(algorithm: str, sizes: List[int] | None = None, seed: int = 42) -> Dict[str, Any]:
    """Executa benchmarks de escalabilidade para o algoritmo solicitado."""
    algo = algorithm.strip().lower()
    rows: List[Dict[str, Any]] = []

    if algo == "weighted_interval":
        target_sizes = sizes or [10, 25, 50, 100, 200, 400]
        for n in target_sizes:
            acts = generate_activities(n=n, seed=seed + n)
            it = solve_weighted_interval_iterative(acts)
            rec = solve_weighted_interval_recursive(acts)
            gr = solve_weighted_interval_greedy(acts)
            rows.append(
                {
                    "size": n,
                    "iterative_ms": it["metrics"]["elapsed_ms"],
                    "recursive_ms": rec["metrics"]["elapsed_ms"],
                    "greedy_ms": gr["metrics"]["elapsed_ms"],
                    "iterative_comps": it["metrics"]["comparisons"],
                    "recursive_comps": rec["metrics"]["comparisons"],
                    "cache_hits": rec["metrics"]["cache_hits"],
                    "optimal_value": it["optimal_weight"],
                    "greedy_value": gr["total_weight"],
                    "equivalent": it["optimal_weight"] == rec["optimal_weight"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Interval Scheduling com Peso (Iterativo vs Recursivo vs Guloso)",
            "unit_label": "Atividades (n)",
            "series": [
                {"key": "iterative_ms", "label": "PD Iterativa (ms)"},
                {"key": "recursive_ms", "label": "PD Recursiva Memo (ms)"},
                {"key": "greedy_ms", "label": "Guloso Baseline (ms)"},
            ],
            "rows": rows,
        }

    if algo == "lis":
        target_sizes = sizes or [20, 50, 100, 250, 500, 800]
        for n in target_sizes:
            exs = generate_exercises(n=n, seed=seed + n)
            dp_res = solve_lis_iterative(exs, strict=True)
            pat_res = solve_lis_patience(exs, strict=True)
            rows.append(
                {
                    "size": n,
                    "dp_ms": dp_res["metrics"]["elapsed_ms"],
                    "patience_ms": pat_res["metrics"]["elapsed_ms"],
                    "dp_comps": dp_res["metrics"]["comparisons"],
                    "patience_comps": pat_res["metrics"]["comparisons"],
                    "lis_length": dp_res["length"],
                    "equivalent": dp_res["length"] == pat_res["length"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Maior Subsequencia Crescente (PD O(n^2) vs Patience O(n log n))",
            "unit_label": "Exercicios (n)",
            "series": [
                {"key": "dp_ms", "label": "PD Iterativa O(n^2) (ms)"},
                {"key": "patience_ms", "label": "Iterativa O(n log n) (ms)"},
            ],
            "rows": rows,
        }

    if algo == "knapsack":
        target_sizes = sizes or [8, 14, 20, 28, 36, 45]
        for n in target_sizes:
            case = generate_equipment(n=n, seed=seed + n)
            it = solve_knapsack_iterative(case["items"], case["capacity_g"], include_table=False)
            rec = solve_knapsack_recursive(case["items"], case["capacity_g"])
            gr = solve_knapsack_greedy(case["items"], case["capacity_g"])
            rows.append(
                {
                    "size": n,
                    "capacity_g": case["capacity_g"],
                    "iterative_ms": it["metrics"]["elapsed_ms"],
                    "recursive_ms": rec["metrics"]["elapsed_ms"],
                    "greedy_ms": gr["metrics"]["elapsed_ms"],
                    "iterative_states": it["metrics"]["memory_states"],
                    "recursive_states": rec["metrics"]["memory_states"],
                    "optimal_value": it["optimal_value"],
                    "greedy_value": gr["total_value"],
                    "equivalent": it["optimal_value"] == rec["optimal_value"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Mochila 0/1 sem Quebra (Iterativa 2D vs Recursiva Memo vs Guloso)",
            "unit_label": "Itens na Bolsa (n)",
            "series": [
                {"key": "iterative_ms", "label": "PD Iterativa 2D (ms)"},
                {"key": "recursive_ms", "label": "PD Recursiva Memo (ms)"},
                {"key": "greedy_ms", "label": "Guloso Densidade (ms)"},
            ],
            "rows": rows,
        }

    if algo == "stamps":
        target_sizes = sizes or [50, 150, 300, 600, 1200, 2000]
        for target in target_sizes:
            case = generate_stamps_case(target=target, seed=seed + target)
            dp_res = solve_stamps_iterative(target, case["portions"])
            gr_res = solve_stamps_greedy(target, case["portions"])
            rows.append(
                {
                    "size": target,
                    "dp_ms": dp_res["metrics"]["elapsed_ms"],
                    "greedy_ms": gr_res["metrics"]["elapsed_ms"],
                    "dp_comps": dp_res["metrics"]["comparisons"],
                    "dp_portions": dp_res["min_portions"],
                    "greedy_portions": gr_res["num_portions"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Problema dos Selos — Porcoes (PD Iterativa vs Guloso)",
            "unit_label": "Meta em gramas (T)",
            "series": [
                {"key": "dp_ms", "label": "PD Iterativa O(T*k) (ms)"},
                {"key": "greedy_ms", "label": "Guloso Maior Porcao (ms)"},
            ],
            "rows": rows,
        }

    if algo == "sequence_alignment":
        target_sizes = sizes or [10, 25, 50, 80, 120, 160]
        for length in target_sizes:
            case = generate_command_session(length=length, seed=seed + length)
            res = solve_sequence_alignment(case["expected"], case["executed"])
            rows.append(
                {
                    "size": length,
                    "dp_ms": res["metrics"]["elapsed_ms"],
                    "comparisons": res["metrics"]["comparisons"],
                    "memory_states": res["metrics"]["memory_states"],
                    "total_cost": res["total_cost"],
                    "accuracy_pct": res["diagnostics"]["accuracy_pct"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Alinhamento de Sequencia de Comandos — PD Iterativa O(m*n)",
            "unit_label": "Comandos (m ~ n)",
            "series": [
                {"key": "dp_ms", "label": "PD Iterativa O(m*n) (ms)"},
            ],
            "rows": rows,
        }

    if algo == "bellman_ford":
        target_sizes = sizes or [8, 16, 30, 50, 80, 120]
        for v_count in target_sizes:
            graph = generate_park_graph(num_nodes=v_count, seed=seed + v_count, allow_negative=True)
            res = solve_bellman_ford(
                graph["nodes"],
                graph["edges"],
                source=graph["default_source"],
                target=graph["default_target"],
            )
            rows.append(
                {
                    "size": v_count,
                    "edges": len(graph["edges"]),
                    "dp_ms": res["metrics"]["elapsed_ms"],
                    "comparisons": res["metrics"]["comparisons"],
                    "passes": res["metrics"].get("passes_executed", 0),
                    "target_cost": res["target_cost"],
                }
            )
        return {
            "algorithm": algo,
            "title": "Bellman-Ford em Redes de Parques — PD Iterativa O(V*E)",
            "unit_label": "Pontos no Parque (V)",
            "series": [
                {"key": "dp_ms", "label": "Bellman-Ford Iterativo (ms)"},
            ],
            "rows": rows,
        }

    raise ValueError(f"Algoritmo desconhecido para benchmark: {algorithm!r}")


def run_side_by_side_comparisons(seed: int = 42) -> Dict[str, Any]:
    """Executa comparacoes diretas Iterativo vs Recursivo e PD vs Guloso com mesma seed."""
    acts = generate_activities(n=40, seed=seed)
    wi_both = {
        "iterative": solve_weighted_interval_iterative(acts),
        "recursive": solve_weighted_interval_recursive(acts),
        "greedy": solve_weighted_interval_greedy(acts),
    }

    knap_case = generate_equipment(n=22, seed=seed)
    knap_both = {
        "capacity_g": knap_case["capacity_g"],
        "iterative": solve_knapsack_iterative(knap_case["items"], knap_case["capacity_g"], include_table=False),
        "recursive": solve_knapsack_recursive(knap_case["items"], knap_case["capacity_g"]),
        "greedy": solve_knapsack_greedy(knap_case["items"], knap_case["capacity_g"]),
    }

    exs = generate_exercises(n=200, seed=seed)
    lis_both = {
        "iterative_dp": solve_lis_iterative(exs, strict=True),
        "iterative_patience": solve_lis_patience(exs, strict=True),
    }

    stamps_ce_portions = [
        {"name": "Biscoito Mini", "size": 10},
        {"name": "Tira de Frango", "size": 30},
        {"name": "Barra Dental", "size": 40},
    ]
    stamps_comp = {
        "target": 60,
        "dp": solve_stamps_iterative(60, stamps_ce_portions),
        "greedy": solve_stamps_greedy(60, stamps_ce_portions),
    }

    return {
        "seed": seed,
        "weighted_interval": {
            "n": len(acts),
            "iterative_weight": wi_both["iterative"]["optimal_weight"],
            "recursive_weight": wi_both["recursive"]["optimal_weight"],
            "greedy_weight": wi_both["greedy"]["total_weight"],
            "iterative_metrics": wi_both["iterative"]["metrics"],
            "recursive_metrics": wi_both["recursive"]["metrics"],
            "greedy_metrics": wi_both["greedy"]["metrics"],
        },
        "knapsack": {
            "n": len(knap_case["items"]),
            "capacity_g": knap_case["capacity_g"],
            "iterative_value": knap_both["iterative"]["optimal_value"],
            "recursive_value": knap_both["recursive"]["optimal_value"],
            "greedy_value": knap_both["greedy"]["total_value"],
            "iterative_metrics": knap_both["iterative"]["metrics"],
            "recursive_metrics": knap_both["recursive"]["metrics"],
            "greedy_metrics": knap_both["greedy"]["metrics"],
        },
        "lis": {
            "n": len(exs),
            "dp_length": lis_both["iterative_dp"]["length"],
            "patience_length": lis_both["iterative_patience"]["length"],
            "dp_metrics": lis_both["iterative_dp"]["metrics"],
            "patience_metrics": lis_both["iterative_patience"]["metrics"],
        },
        "stamps": {
            "target": 60,
            "dp_portions": stamps_comp["dp"]["min_portions"],
            "greedy_portions": stamps_comp["greedy"]["num_portions"],
            "dp_breakdown": stamps_comp["dp"]["breakdown"],
            "greedy_breakdown": stamps_comp["greedy"]["breakdown"],
            "dp_metrics": stamps_comp["dp"]["metrics"],
            "greedy_metrics": stamps_comp["greedy"]["metrics"],
        },
    }
