"""Testes unitarios e oraculo forca bruta para Maior Subsequencia Crescente (LIS)."""

from __future__ import annotations

import itertools
import pytest

from algorithms.lis import solve_lis, solve_lis_iterative, solve_lis_patience
from scripts.generate_data import generate_exercises


def _brute_force_lis_length(values, strict=True):
    best = 0
    for r in range(1, len(values) + 1):
        for combo in itertools.combinations(values, r):
            ok = all(
                (combo[i] < combo[i + 1] if strict else combo[i] <= combo[i + 1])
                for i in range(len(combo) - 1)
            )
            if ok and r > best:
                best = r
    return best


def test_empty_and_single():
    assert solve_lis_iterative([])["length"] == 0
    assert solve_lis_patience([])["length"] == 0
    single = [{"name": "Sentar", "difficulty": 10}]
    assert solve_lis_iterative(single)["length"] == 1
    assert solve_lis_patience(single)["length"] == 1


def test_strict_vs_non_strict():
    seq = [10, 20, 20, 20, 30]
    strict_res = solve_lis(seq, strict=True, method="both")
    non_strict_res = solve_lis(seq, strict=False, method="both")
    assert strict_res["equivalent"] is True
    assert strict_res["length"] == 3
    assert non_strict_res["equivalent"] is True
    assert non_strict_res["length"] == 5


def test_strictly_decreasing():
    seq = [90, 70, 50, 30, 10]
    res = solve_lis(seq, strict=True, method="both")
    assert res["length"] == 1
    assert res["equivalent"] is True


@pytest.mark.parametrize("seed", [3, 11, 29, 42, 77])
def test_matches_brute_force_and_both_iterative_variants(seed):
    exercises = generate_exercises(n=12, seed=seed)
    diffs = [e["difficulty"] for e in exercises]
    expected = _brute_force_lis_length(diffs, strict=True)

    dp_res = solve_lis_iterative(exercises, strict=True)
    pat_res = solve_lis_patience(exercises, strict=True)

    assert dp_res["length"] == expected
    assert pat_res["length"] == expected

    # Verifica monotonicidade estrita nas subsequencias reconstruidas
    dp_vals = [e["difficulty"] for e in dp_res["subsequence"]]
    pat_vals = [e["difficulty"] for e in pat_res["subsequence"]]
    assert all(dp_vals[i] < dp_vals[i + 1] for i in range(len(dp_vals) - 1))
    assert all(pat_vals[i] < pat_vals[i + 1] for i in range(len(pat_vals) - 1))
    # Verifica indices estritamente crescentes
    assert dp_res["selected_indices"] == sorted(dp_res["selected_indices"])
    assert pat_res["selected_indices"] == sorted(pat_res["selected_indices"])


@pytest.mark.parametrize("seed", [105, 209, 313, 419, 521])
def test_non_strict_matches_brute_force(seed):
    exercises = generate_exercises(n=11, seed=seed)
    diffs = [e["difficulty"] for e in exercises]
    expected = _brute_force_lis_length(diffs, strict=False)
    res = solve_lis(exercises, strict=False, method="both")
    assert res["equivalent"] is True
    assert res["length"] == expected


def test_large_lis_variants_agree_and_patience_does_fewer_comparisons():
    exercises = generate_exercises(n=250, seed=909)
    res = solve_lis(exercises, strict=True, method="both")
    assert res["equivalent"] is True
    assert res["iterative_patience"]["metrics"]["comparisons"] < res["iterative_dp"]["metrics"]["comparisons"]
