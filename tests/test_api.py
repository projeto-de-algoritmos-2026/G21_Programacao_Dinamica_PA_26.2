"""Testes de integracao das rotas HTML e endpoints REST da aplicacao Flask."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from algorithms.pet_store import DEFAULT_DATA_DIR
from app import create_app


@pytest.fixture()
def client(tmp_path: Path):
    data_copy = tmp_path / "data"
    shutil.copytree(DEFAULT_DATA_DIR, data_copy)
    flask_app = create_app(data_dir=data_copy)
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


@pytest.mark.parametrize(
    "route",
    ["/", "/planner", "/lab", "/comparison", "/benchmarks", "/pets", "/theory"],
)
def test_all_html_pages_render_ok(client, route):
    resp = client.get(route)
    assert resp.status_code == 200
    assert b"PetQuest" in resp.data


def test_health_and_presets(client):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.get_json()["status"] == "ok"

    presets = client.get("/api/presets").get_json()
    assert len(presets["activities"]) >= 3
    assert len(presets["exercises"]) >= 3
    assert len(presets["equipment"]) >= 3
    assert len(presets["portions"]) >= 3
    assert len(presets["parks"]) >= 4


def test_generators_for_all_algorithms(client):
    for algo in ["weighted_interval", "lis", "knapsack", "stamps", "sequence_alignment", "bellman_ford"]:
        resp = client.get(f"/api/generate/{algo}?seed=42&size=8")
        assert resp.status_code == 200
    bad = client.get("/api/generate/inexistente")
    assert bad.status_code == 400


def test_all_six_algorithm_endpoints(client):
    # 1. Intervalos com Peso
    r1 = client.post(
        "/api/algorithms/weighted-interval",
        json={
            "method": "both",
            "activities": [
                {"name": "A", "start": "08:00", "end": "09:00", "weight": 15},
                {"name": "B", "start": "08:30", "end": "10:00", "weight": 50},
                {"name": "C", "start": "09:00", "end": "10:00", "weight": 20},
            ],
        },
    )
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["optimal_weight"] == 50
    assert d1["equivalent"] is True

    # 2. LIS
    r2 = client.post(
        "/api/algorithms/lis",
        json={
            "method": "both",
            "strict": True,
            "exercises": [
                {"name": "Sentar", "difficulty": 10},
                {"name": "Deitar", "difficulty": 25},
                {"name": "Pata", "difficulty": 18},
                {"name": "Slalom", "difficulty": 40},
            ],
        },
    )
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["length"] == 3
    assert d2["equivalent"] is True

    # 3. Mochila 0/1
    r3 = client.post(
        "/api/algorithms/knapsack",
        json={
            "method": "both",
            "capacity": 500,
            "items": [
                {"name": "Apito", "weight": 100, "value": 60},
                {"name": "Cones", "weight": 200, "value": 100},
                {"name": "Colete", "weight": 300, "value": 120},
            ],
        },
    )
    assert r3.status_code == 200
    d3 = r3.get_json()
    assert d3["optimal_value"] == 220
    assert d3["equivalent"] is True

    # 4. Selos
    r4 = client.post(
        "/api/algorithms/stamps",
        json={
            "target": 60,
            "unit": "g",
            "portions": [
                {"name": "P10", "size": 10},
                {"name": "P30", "size": 30},
                {"name": "P40", "size": 40},
            ],
        },
    )
    assert r4.status_code == 200
    d4 = r4.get_json()
    assert d4["min_portions"] == 2
    assert d4["portions_saved_vs_greedy"] == 1

    # 5. Alinhamento
    r5 = client.post(
        "/api/algorithms/sequence-alignment",
        json={
            "expected": ["sentar", "ficar", "deitar", "dar_pata", "girar"],
            "executed": ["sentar", "deitar", "girar", "dar_pata"],
            "gap_cost": 2,
            "mismatch_cost": 3,
        },
    )
    assert r5.status_code == 200
    d5 = r5.get_json()
    assert "ficar" in d5["diagnostics"]["omitted_commands"]
    assert d5["diagnostics"]["out_of_order_count"] >= 2

    # 6. Bellman-Ford
    r6 = client.post(
        "/api/algorithms/bellman-ford",
        json={
            "nodes": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
            "edges": [
                {"from": "a", "to": "b", "weight": 5},
                {"from": "b", "to": "c", "weight": -2},
                {"from": "a", "to": "c", "weight": 6},
            ],
            "source": "a",
            "target": "c",
        },
    )
    assert r6.status_code == 200
    d6 = r6.get_json()
    assert d6["reachable"] is True
    assert d6["target_cost"] == 3
    assert d6["path_nodes"] == ["a", "b", "c"]


def test_pets_crud_api_and_planner_and_compare_and_benchmark(client):
    # Criar cao
    created = client.post(
        "/api/pets",
        json={"name": "Pipoca", "breed": "Poodle", "bag_capacity_g": 950, "daily_treat_goal_g": 60},
    )
    assert created.status_code == 201
    pet_id = created.get_json()["pet"]["id"]

    # Atualizar cao
    updated = client.put(f"/api/pets/{pet_id}", json={"bag_capacity_g": 1100})
    assert updated.status_code == 200
    assert updated.get_json()["pet"]["bag_capacity_g"] == 1100

    # Planejador integrado
    plan = client.post("/api/planner/run", json={"pet_id": pet_id})
    assert plan.status_code == 200
    plan_data = plan.get_json()
    assert plan_data["pet"]["id"] == pet_id
    assert plan_data["schedule"]["optimal_weight"] > 0
    assert plan_data["progression"]["length"] >= 1
    assert plan_data["bag"]["optimal_value"] > 0

    # Registrar sessao
    sess = client.post(f"/api/pets/{pet_id}/session", json={"accuracy_pct": 90})
    assert sess.status_code == 200
    assert sess.get_json()["pet"]["progress"]["sessions_completed"] == 1

    # Comparacao e Benchmark
    cmp_resp = client.get("/api/compare?seed=42")
    assert cmp_resp.status_code == 200
    bench_resp = client.post("/api/benchmark", json={"algorithm": "lis", "sizes": [10, 20], "seed": 42})
    assert bench_resp.status_code == 200
    assert len(bench_resp.get_json()["rows"]) == 2

    # Excluir cao
    deleted = client.delete(f"/api/pets/{pet_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/pets/{pet_id}").status_code == 404
