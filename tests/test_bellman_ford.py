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
