"""Testes do repositorio JSON (PetStore) e do modulo de benchmarks."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from algorithms.benchmark import run_benchmark, run_side_by_side_comparisons
from algorithms.pet_store import DEFAULT_DATA_DIR, PetStore


@pytest.fixture()
def isolated_store(tmp_path: Path) -> PetStore:
    data_copy = tmp_path / "data"
    shutil.copytree(DEFAULT_DATA_DIR, data_copy)
    return PetStore(data_dir=data_copy)


def test_pet_store_crud_lifecycle(isolated_store: PetStore):
    initial = isolated_store.list_pets()
    assert len(initial) >= 5

    created = isolated_store.create_pet(
        {
            "name": "Bidu",
            "breed": "Schnauzer",
            "age_years": 2,
            "weight_kg": 11.5,
            "bag_capacity_g": 1000,
            "daily_treat_goal_g": 50,
            "energy_level": "Alto",
        }
    )
    assert created["id"] == "pet-bidu"
    assert isolated_store.get_pet("pet-bidu")["name"] == "Bidu"

    updated = isolated_store.update_pet("pet-bidu", {"name": "Bidu Jr", "bag_capacity_g": 1300})
    assert updated is not None
    assert updated["name"] == "Bidu Jr"
    assert updated["bag_capacity_g"] == 1300

    progressed = isolated_store.record_training_session("pet-bidu", accuracy_pct=95.0)
    assert progressed is not None
    assert progressed["progress"]["sessions_completed"] == 1

    assert isolated_store.delete_pet("pet-bidu") is True
    assert isolated_store.get_pet("pet-bidu") is None
    assert isolated_store.delete_pet("pet-bidu") is False


def test_pet_store_validation(isolated_store: PetStore):
    with pytest.raises(ValueError):
        isolated_store.create_pet({"name": "   "})


def test_dashboard_summary_and_presets(isolated_store: PetStore):
    summary = isolated_store.get_dashboard_summary()
    assert summary["total_pets"] >= 5
    assert summary["algorithms_count"] == 6
    assert summary["total_parks"] >= 4
    assert len(isolated_store.get_activity_presets()) >= 3
    assert len(isolated_store.get_exercise_presets()) >= 3
    assert len(isolated_store.get_equipment_presets()) >= 3
    assert len(isolated_store.get_portion_presets()) >= 3


@pytest.mark.parametrize(
    "algo,sizes",
    [
        ("weighted_interval", [10, 20]),
        ("lis", [15, 30]),
        ("knapsack", [6, 10]),
        ("stamps", [40, 80]),
        ("sequence_alignment", [8, 16]),
        ("bellman_ford", [6, 10]),
    ],
)
def test_benchmarks_for_all_algorithms(algo, sizes):
    res = run_benchmark(algo, sizes=sizes, seed=42)
    assert res["algorithm"] == algo
    assert len(res["rows"]) == len(sizes)
    for row in res["rows"]:
        if "equivalent" in row:
            assert row["equivalent"] is True


def test_side_by_side_comparisons():
    comp = run_side_by_side_comparisons(seed=42)
    assert comp["weighted_interval"]["iterative_weight"] == comp["weighted_interval"]["recursive_weight"]
    assert comp["knapsack"]["iterative_value"] == comp["knapsack"]["recursive_value"]
    assert comp["lis"]["dp_length"] == comp["lis"]["patience_length"]
    assert comp["stamps"]["dp_portions"] < comp["stamps"]["greedy_portions"]


def test_training_history_recording_and_cap(isolated_store: PetStore):
    created = isolated_store.create_pet({"name": "Kira", "breed": "Husky"})
    pet_id = created["id"]
    for i in range(24):
        updated = isolated_store.record_training_session(
            pet_id,
            accuracy_pct=70 + (i % 25),
            alignment_cost=3,
            omitted_count=1,
            out_of_order_count=0,
            session_date=f"2026-11-{(i % 20) + 1:02d}",
        )
        assert updated is not None

    final_pet = isolated_store.get_pet(pet_id)
    assert final_pet["progress"]["sessions_completed"] == 24
    # Historico limitado as 20 sessoes mais recentes
    assert len(final_pet["training_history"]) == 20
    assert final_pet["training_history"][-1]["alignment_cost"] == 3
