"""Testes unitarios para Bellman-Ford iterativo em redes de caminhos de parques."""

from __future__ import annotations

import pytest

from algorithms.bellman_ford import solve_bellman_ford
from algorithms.pet_store import PetStore


def test_park_cidade_with_negative_recovery_edges():
    parks = PetStore().get_parks()
    cidade = next(p for p in parks if p["id"] == "park-cidade")
    res = solve_bellman_ford(
        cidade["nodes"],
        cidade["edges"],
        source=cidade["default_source"],
        target=cidade["default_target"],
    )
    assert res["has_negative_cycle"] is False
    assert res["reachable"] is True
    # Caminho otimo: entrada -> bebedouro (4) -> bosque (-2) -> lago (2) -> ponte (-1) -> mirante (2) = 5
    # ou entrada -> bebedouro (4) -> bosque (-2) -> ponte (3) -> mirante (2) = 7
    assert res["target_cost"] == 5
    assert res["path_nodes"] == ["entrada", "bebedouro", "bosque", "lago", "ponte", "mirante"]


def test_negative_cycle_detection_and_extraction():
    parks = PetStore().get_parks()
    neg = next(p for p in parks if p["id"] == "park-ciclo-negativo")
    res = solve_bellman_ford(
        neg["nodes"],
        neg["edges"],
        source=neg["default_source"],
        target=neg["default_target"],
    )
    assert res["has_negative_cycle"] is True
    assert res["reachable"] is False
    cycle = res["negative_cycle"]
    assert len(cycle) >= 4
    assert cycle[0] == cycle[-1]
    assert set(cycle) == {"ponto_a", "ponto_b", "ponto_c"}


def test_unreachable_target():
    nodes = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    edges = [{"from": "a", "to": "b", "weight": 3}]
    res = solve_bellman_ford(nodes, edges, source="a", target="c")
    assert res["has_negative_cycle"] is False
    assert res["reachable"] is False
    assert res["target_cost"] is None
    assert res["distances"]["b"] == 3
    assert res["distances"]["c"] is None


def test_distance_mode_uses_distance_m_field():
    parks = PetStore().get_parks()
    olhos = next(p for p in parks if p["id"] == "park-olhos")
    res = solve_bellman_ford(
        olhos["nodes"],
        olhos["edges"],
        source="inicio",
        target="cachorrodromo",
        weight_field="distance_m",
    )
    assert res["has_negative_cycle"] is False
    assert res["reachable"] is True
    assert res["target_cost"] == res["total_distance_m"]
    assert res["target_cost"] == 1000


def test_invalid_graph_raises_value_error():
    with pytest.raises(ValueError):
        solve_bellman_ford([], [], source="a")
    with pytest.raises(ValueError):
        solve_bellman_ford([{"id": "a"}], [], source="z")
    with pytest.raises(ValueError):
        solve_bellman_ford([{"id": "a"}], [], source="a", target="z")


def _floyd_warshall_oracle(nodes, edges, source):
    """Oraculo independente por Floyd-Warshall para validar distancias de Bellman-Ford."""
    import math

    ids = [n["id"] for n in nodes]
    dist = {u: {v: (0.0 if u == v else math.inf) for v in ids} for u in ids}
    for e in edges:
        u, v, w = e["from"], e["to"], float(e["weight"])
        if w < dist[u][v]:
            dist[u][v] = w
    for k in ids:
        for i in ids:
            if math.isinf(dist[i][k]):
                continue
            for j in ids:
                if math.isinf(dist[k][j]):
                    continue
                cand = dist[i][k] + dist[k][j]
                if cand < dist[i][j]:
                    dist[i][j] = cand
    return {v: (None if math.isinf(dist[source][v]) else int(dist[source][v])) for v in ids}


@pytest.mark.parametrize("seed", [10, 21, 35, 42, 66, 88])
def test_matches_floyd_warshall_oracle_with_negative_weights(seed):
    from scripts.generate_data import generate_park_graph

    graph = generate_park_graph(num_nodes=9, seed=seed, allow_negative=True, force_negative_cycle=False)
    expected_dists = _floyd_warshall_oracle(graph["nodes"], graph["edges"], graph["default_source"])
    res = solve_bellman_ford(
        graph["nodes"],
        graph["edges"],
        source=graph["default_source"],
        target=graph["default_target"],
    )
    assert res["has_negative_cycle"] is False
    assert res["distances"] == expected_dists
    if res["reachable"]:
        assert sum(e["weight"] for e in res["path_edges"]) == res["target_cost"]


def test_negative_self_loop_and_generated_negative_cycle():
    from scripts.generate_data import generate_park_graph

    # Laco negativo de comprimento 1 alcancavel
    nodes = [{"id": "s"}, {"id": "a"}, {"id": "t"}]
    edges = [
        {"from": "s", "to": "a", "weight": 2},
        {"from": "a", "to": "a", "weight": -3},
        {"from": "a", "to": "t", "weight": 1},
    ]
    res_loop = solve_bellman_ford(nodes, edges, source="s", target="t")
    assert res_loop["has_negative_cycle"] is True
    assert "a" in res_loop["negative_cycle"]

    # Grafo gerado com ciclo negativo forcado
    neg_graph = generate_park_graph(num_nodes=7, seed=42, allow_negative=True, force_negative_cycle=True)
    res_neg = solve_bellman_ford(
        neg_graph["nodes"],
        neg_graph["edges"],
        source=neg_graph["default_source"],
        target=neg_graph["default_target"],
    )
    assert res_neg["has_negative_cycle"] is True
    assert len(res_neg["negative_cycle"]) >= 3
