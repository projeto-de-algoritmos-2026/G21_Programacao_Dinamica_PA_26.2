"""Testes unitarios e contraexemplos gulosos para o Problema dos Selos."""

from __future__ import annotations

import math
import pytest

from algorithms.stamps import solve_stamps, solve_stamps_greedy, solve_stamps_iterative


def _bfs_min_stamps(target: int, sizes):
    """Oraculo independente por busca em largura (BFS) para menor numero de porcoes."""
    if target == 0:
        return 0
    dist = [math.inf] * (target + 1)
    dist[0] = 0
    queue = [0]
    for cur in queue:
        for s in sizes:
            nxt = cur + s
            if nxt <= target and dist[nxt] == math.inf:
                dist[nxt] = dist[cur] + 1
                queue.append(nxt)
    return None if dist[target] == math.inf else int(dist[target])


def test_zero_and_empty_portions():
    res0 = solve_stamps_iterative(0, [10, 20])
    assert res0["possible"] is True
    assert res0["min_portions"] == 0

    res_empty = solve_stamps_iterative(30, [])
    assert res_empty["possible"] is False
    assert res_empty["min_portions"] is None


def test_classic_greedy_counterexample():
    portions = [
        {"name": "Mini", "size": 10},
        {"name": "Tira", "size": 30},
        {"name": "Barra", "size": 40},
    ]
    res = solve_stamps(60, portions, include_greedy=True)
    assert res["possible"] is True
    assert res["min_portions"] == 2  # 30 + 30
    assert sum(p["size"] for p in res["combination"]) == 60
    assert res["greedy_baseline"]["num_portions"] == 3  # 40 + 10 + 10
    assert res["portions_saved_vs_greedy"] == 1


def test_greedy_fails_exact_while_dp_succeeds():
    # Porcoes 6 e 9 para meta 18? (guloso 9+9 funciona).
    # Porcoes 4 e 6 para meta 12? (6+6).
    # Porcoes 6, 9, 20 para meta 18: guloso ok. Para meta 24: guloso pega 20 (sobra 4 -> falha!), PD pega 6+9+9 = 24!
    res = solve_stamps(24, [6, 9, 20], include_greedy=True)
    assert res["possible"] is True
    assert res["min_portions"] == 3
    assert sum(p["size"] for p in res["combination"]) == 24
    assert res["greedy_baseline"]["possible"] is False
    assert res.get("greedy_failed_exact") is True


def test_impossible_target():
    res = solve_stamps_iterative(35, [10, 20, 40])
    assert res["possible"] is False
    assert res["min_portions"] is None
    assert res["combination"] == []


@pytest.mark.parametrize(
    "target,sizes",
    [
        (72, [6, 18, 24, 30]),
        (95, [5, 15, 25, 35, 50]),
        (41, [3, 7, 11]),
        (13, [4, 5, 6]),
        (29, [2, 5, 8]),
    ],
)
def test_matches_independent_bfs_oracle(target, sizes):
    expected = _bfs_min_stamps(target, sizes)
    res = solve_stamps_iterative(target, sizes)
    assert res["min_portions"] == expected
    if expected is not None:
        assert res["possible"] is True
        assert len(res["combination"]) == expected
        assert sum(p["size"] for p in res["combination"]) == target


def test_invalid_inputs():
    with pytest.raises(ValueError):
        solve_stamps_iterative(-5, [10])
    with pytest.raises(ValueError):
        solve_stamps_iterative(20, [0, 10])


@pytest.mark.parametrize(
    "target,sizes",
    [
        (100, [10, 30, 40]),
        (120, [15, 45, 60]),
        (147, [7, 19, 25, 40]),
        (250, [5, 25, 35, 65]),
        (600, [10, 30, 40, 75]),
    ],
)
def test_larger_targets_match_bfs_oracle_and_dp_never_worse_than_greedy(target, sizes):
    expected = _bfs_min_stamps(target, sizes)
    res = solve_stamps(target, sizes, include_greedy=True)
    assert res["min_portions"] == expected
    assert sum(p["size"] for p in res["combination"]) == target
    if res["greedy_baseline"]["possible"]:
        assert res["min_portions"] <= res["greedy_baseline"]["num_portions"]
