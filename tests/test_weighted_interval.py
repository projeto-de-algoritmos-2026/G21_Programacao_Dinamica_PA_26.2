"""Testes unitarios e oraculo de forca bruta para Interval Scheduling com Peso."""

from __future__ import annotations

import itertools
import pytest

from algorithms.weighted_interval import (
    solve_weighted_interval,
    solve_weighted_interval_greedy,
    solve_weighted_interval_iterative,
    solve_weighted_interval_recursive,
)
from scripts.generate_data import generate_activities


def _brute_force_weighted_interval(activities):
    n = len(activities)
    best = 0
    for r in range(1, n + 1):
        for combo in itertools.combinations(activities, r):
            ordered = sorted(combo, key=lambda x: x["start"])
            compatible = all(ordered[i]["end"] <= ordered[i + 1]["start"] for i in range(len(ordered) - 1))
            if compatible:
                total = sum(x["weight"] for x in ordered)
                if total > best:
                    best = total
    return best


def test_empty_and_single_activity():
    empty_it = solve_weighted_interval_iterative([])
    empty_rec = solve_weighted_interval_recursive([])
    assert empty_it["optimal_weight"] == 0
    assert empty_rec["optimal_weight"] == 0
    assert empty_it["selected"] == []

    single = [{"id": "a1", "name": "Passeio", "start": 480, "end": 540, "weight": 35}]
    res_it = solve_weighted_interval_iterative(single)
    res_rec = solve_weighted_interval_recursive(single)
    assert res_it["optimal_weight"] == 35
    assert res_rec["optimal_weight"] == 35
    assert len(res_it["selected"]) == 1


def test_classic_greedy_counterexample():
    activities = [
        {"id": "1", "name": "Curto 1", "start": 540, "end": 600, "weight": 10},
        {"id": "2", "name": "Principal", "start": 570, "end": 750, "weight": 85},
        {"id": "3", "name": "Curto 2", "start": 600, "end": 660, "weight": 15},
        {"id": "4", "name": "Curto 3", "start": 660, "end": 720, "weight": 20},
        {"id": "5", "name": "Final", "start": 750, "end": 840, "weight": 45},
    ]
    res = solve_weighted_interval(activities, method="both", include_greedy=True)
    assert res["equivalent"] is True
    assert res["optimal_weight"] == 130
    assert res["greedy_baseline"]["total_weight"] == 90
    assert res["dp_gain_over_greedy"] == 40


def test_clock_string_input_and_non_overlapping_solution():
    activities = [
        {"name": "A", "start": "08:00", "end": "09:30", "weight": 25},
        {"name": "B", "start": "09:00", "end": "10:30", "weight": 60},
        {"name": "C", "start": "09:30", "end": "11:00", "weight": 20},
        {"name": "D", "start": "10:30", "end": "12:00", "weight": 30},
    ]
    res = solve_weighted_interval_iterative(activities)
    assert res["optimal_weight"] == 90
    sel = res["selected"]
    for i in range(len(sel) - 1):
        assert sel[i]["end"] <= sel[i + 1]["start"]


@pytest.mark.parametrize("seed", [1, 7, 19, 42, 99])
def test_matches_brute_force_and_iterative_equals_recursive(seed):
    activities = generate_activities(n=10, seed=seed)
    expected = _brute_force_weighted_interval(activities)
    res_it = solve_weighted_interval_iterative(activities)
    res_rec = solve_weighted_interval_recursive(activities)
    res_greedy = solve_weighted_interval_greedy(activities)

    assert res_it["optimal_weight"] == expected
    assert res_rec["optimal_weight"] == expected
    assert res_it["optimal_weight"] >= res_greedy["total_weight"]
    assert sum(x["weight"] for x in res_it["selected"]) == expected
    assert sum(x["weight"] for x in res_rec["selected"]) == expected


def test_invalid_interval_raises_value_error():
    with pytest.raises(ValueError):
        solve_weighted_interval_iterative([{"name": "Invalido", "start": 600, "end": 540, "weight": 10}])
    with pytest.raises(ValueError):
        solve_weighted_interval_iterative([{"name": "Negativo", "start": 540, "end": 600, "weight": -5}])


@pytest.mark.parametrize("seed", [101, 202, 303, 404, 505])
def test_additional_seeds_and_boundary_touching_intervals(seed):
    activities = generate_activities(n=11, seed=seed)
    expected = _brute_force_weighted_interval(activities)
    res = solve_weighted_interval(activities, method="both", include_greedy=True)
    assert res["equivalent"] is True
    assert res["optimal_weight"] == expected
    assert res["dp_gain_over_greedy"] >= 0


def test_large_instance_iterative_matches_recursive():
    activities = generate_activities(n=180, seed=777)
    res = solve_weighted_interval(activities, method="both", include_greedy=True)
    assert res["equivalent"] is True
    assert res["iterative"]["optimal_weight"] == res["recursive"]["optimal_weight"]
    assert res["recursive"]["metrics"]["cache_hits"] > 0
    # Nenhuma sobreposicao na solucao reconstruida
    sel = res["selected"]
    assert all(sel[i]["end"] <= sel[i + 1]["start"] for i in range(len(sel) - 1))
