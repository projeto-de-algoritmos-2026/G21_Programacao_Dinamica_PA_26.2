"""Testes unitarios e oraculo forca bruta para Mochila 0/1 sem quebra."""

from __future__ import annotations

import itertools
import pytest

from algorithms.knapsack import (
    solve_knapsack,
    solve_knapsack_greedy,
    solve_knapsack_iterative,
    solve_knapsack_recursive,
)
from scripts.generate_data import generate_equipment


def _brute_force_knapsack(items, capacity):
    best = 0
    for r in range(1, len(items) + 1):
        for combo in itertools.combinations(items, r):
            w = sum(x["weight"] for x in combo)
            if w <= capacity:
                v = sum(x["value"] for x in combo)
                if v > best:
                    best = v
    return best


def test_empty_and_zero_capacity():
    items = [{"name": "Bola", "weight": 100, "value": 30}]
    assert solve_knapsack_iterative([], 500)["optimal_value"] == 0
    assert solve_knapsack_recursive([], 500)["optimal_value"] == 0
    assert solve_knapsack_iterative(items, 0)["optimal_value"] == 0
    assert solve_knapsack_recursive(items, 0)["optimal_value"] == 0


def test_greedy_counterexample_on_01_knapsack():
    items = [
        {"name": "Apito", "weight": 100, "value": 60},
        {"name": "Cones", "weight": 200, "value": 100},
        {"name": "Colete", "weight": 300, "value": 120},
        {"name": "Recheavel", "weight": 250, "value": 110},
    ]
    # Capacidade 500:
    # Guloso por densidade (0.6, 0.5, 0.44, 0.4): pega Apito(100,60) + Cones(200,100) = 300g, val 160 (sobra 200g, nenhum outro cabe)
    # PD 0/1: Cones(200,100) + Colete(300,120) = 500g, val 220 (ou Apito+Cones? Nao: 220 > 160!)
    res = solve_knapsack(items, capacity=500, method="both", include_greedy=True)
    assert res["equivalent"] is True
    assert res["optimal_value"] == 220
    assert res["greedy_baseline"]["total_value"] == 160
    assert res["dp_gain_over_greedy"] == 60


@pytest.mark.parametrize("seed", [2, 13, 27, 42, 88])
def test_matches_brute_force_and_iterative_equals_recursive(seed):
    case = generate_equipment(n=10, seed=seed)
    items = case["items"]
    cap = case["capacity_g"]
    expected = _brute_force_knapsack(items, cap)

    it = solve_knapsack_iterative(items, cap)
    rec = solve_knapsack_recursive(items, cap)
    greedy = solve_knapsack_greedy(items, cap)

    assert it["optimal_value"] == expected
    assert rec["optimal_value"] == expected
    assert it["used_weight"] <= cap
    assert rec["used_weight"] <= cap
    assert sum(x["value"] for x in it["selected"]) == expected
    assert sum(x["value"] for x in rec["selected"]) == expected
    assert it["optimal_value"] >= greedy["total_value"]


def test_invalid_inputs():
    with pytest.raises(ValueError):
        solve_knapsack_iterative([{"name": "X", "weight": 0, "value": 10}], 100)
    with pytest.raises(ValueError):
        solve_knapsack_iterative([{"name": "X", "weight": 10, "value": -5}], 100)
    with pytest.raises(ValueError):
        solve_knapsack_iterative([{"name": "X", "weight": 10, "value": 5}], -10)


@pytest.mark.parametrize("seed", [101, 205, 309, 415, 525])
def test_additional_knapsack_seeds_and_sensitivity_curve_monotonicity(seed):
    case = generate_equipment(n=11, seed=seed)
    items = case["items"]
    cap = case["capacity_g"]
    expected = _brute_force_knapsack(items, cap)

    res = solve_knapsack(items, cap, method="both", include_greedy=True)
    assert res["equivalent"] is True
    assert res["optimal_value"] == expected

    curve = res["sensitivity_curve"]
    assert len(curve) >= 2
    assert curve[0]["capacity_g"] == 0
    assert curve[-1]["capacity_g"] == cap
    assert curve[-1]["optimal_value"] == expected
    # Curva de sensibilidade deve ser monotonicamente nao decrescente
    for i in range(len(curve) - 1):
        assert curve[i]["optimal_value"] <= curve[i + 1]["optimal_value"]


def test_large_knapsack_recursive_saves_states():
    case = generate_equipment(n=35, seed=808)
    res = solve_knapsack(case["items"], case["capacity_g"], method="both", include_table=False)
    assert res["equivalent"] is True
    assert res["recursive"]["metrics"]["memory_states"] <= res["iterative"]["metrics"]["memory_states"]
