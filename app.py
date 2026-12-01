"""Aplicacao web Flask do PetQuest — Planejamento de Treinos & Laboratorio de PD."""

from __future__ import annotations

import os
import threading
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template, request

from algorithms.bellman_ford import solve_bellman_ford
from algorithms.knapsack import solve_knapsack
from algorithms.lis import solve_lis
from algorithms.pet_store import PetStore
from algorithms.sequence_alignment import solve_sequence_alignment
from algorithms.stamps import solve_stamps
from algorithms.weighted_interval import solve_weighted_interval
from scripts.generate_data import (
    generate_activities,
    generate_command_session,
    generate_equipment,
    generate_exercises,
    generate_park_graph,
    generate_stamps_case,
)


def create_app(data_dir: Optional[Path] = None) -> Flask:
    app = Flask(__name__)
    store = PetStore(data_dir=data_dir)
    app.config["PET_STORE"] = store
    app.config["RUN_COUNTER"] = 0

    def _increment_runs() -> int:
        app.config["RUN_COUNTER"] += 1
        return app.config["RUN_COUNTER"]

    # ---- Paginas HTML ----

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            active_page="dashboard",
            summary=store.get_dashboard_summary(),
            pets=store.list_pets(),
            runs_count=app.config["RUN_COUNTER"],
        )

    @app.route("/planner")
    def planner_page():
        return render_template(
            "planner.html",
            active_page="planner",
            pets=store.list_pets(),
            parks=store.get_parks(),
        )

    @app.route("/lab")
    def lab_page():
        return render_template(
            "lab.html",
            active_page="lab",
            pets=store.list_pets(),
        )

    @app.route("/comparison")
    def comparison_page():
        return render_template("comparison.html", active_page="comparison")

    @app.route("/benchmarks")
    def benchmarks_page():
        return render_template("benchmarks.html", active_page="benchmarks")

    @app.route("/pets")
    def pets_page():
        return render_template(
            "pets.html",
            active_page="pets",
            pets=store.list_pets(),
            parks=store.get_parks(),
        )

    @app.route("/theory")
    def theory_page():
        return render_template("theory.html", active_page="theory")

    # ---- API de Presets e Geracao de Instancias ----

    @app.route("/api/presets", methods=["GET"])
    def api_presets():
        return jsonify(
            {
                "activities": store.get_activity_presets(),
                "exercises": store.get_exercise_presets(),
                "equipment": store.get_equipment_presets(),
                "portions": store.get_portion_presets(),
                "commands": store.get_command_data(),
                "parks": store.get_parks(),
            }
        )

    @app.route("/api/generate/<algorithm>", methods=["GET"])
    def api_generate(algorithm: str):
        seed = request.args.get("seed", default=42, type=int)
        size = request.args.get("size", default=10, type=int)
        algo = algorithm.strip().lower()
        if algo == "weighted_interval":
            return jsonify({"activities": generate_activities(n=max(2, min(size, 60)), seed=seed)})
        if algo == "lis":
            return jsonify({"exercises": generate_exercises(n=max(3, min(size, 60)), seed=seed)})
        if algo == "knapsack":
            return jsonify(generate_equipment(n=max(2, min(size, 35)), seed=seed))
        if algo == "stamps":
            return jsonify(generate_stamps_case(target=max(10, min(size, 500)), seed=seed))
        if algo == "sequence_alignment":
            return jsonify(generate_command_session(length=max(3, min(size, 25)), seed=seed))
        if algo == "bellman_ford":
            force_neg = request.args.get("negative_cycle", default="false").lower() == "true"
            return jsonify(
                generate_park_graph(
                    num_nodes=max(4, min(size, 14)),
                    seed=seed,
                    allow_negative=True,
                    force_negative_cycle=force_neg,
                )
            )
        return jsonify({"error": f"Algoritmo desconhecido: {algorithm}"}), 400

    # ---- API dos 6 Algoritmos de Programacao Dinamica ----

    @app.route("/api/algorithms/weighted-interval", methods=["POST"])
    def api_weighted_interval():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        activities = payload.get("activities", [])
        method = payload.get("method", "both")
        try:
            result = solve_weighted_interval(activities, method=method, include_greedy=True)
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/algorithms/lis", methods=["POST"])
    def api_lis():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        exercises = payload.get("exercises", [])
        strict = bool(payload.get("strict", True))
        method = payload.get("method", "both")
        try:
            result = solve_lis(exercises, strict=strict, method=method)
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/algorithms/knapsack", methods=["POST"])
    def api_knapsack():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        items = payload.get("items", [])
        capacity = payload.get("capacity", 1200)
        method = payload.get("method", "both")
        try:
            result = solve_knapsack(items, capacity=int(capacity), method=method, include_greedy=True)
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/algorithms/stamps", methods=["POST"])
    def api_stamps():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        target = payload.get("target", 60)
        portions = payload.get("portions", [])
        unit = str(payload.get("unit", "g"))
        try:
            result = solve_stamps(target=int(target), portions=portions, unit=unit, include_greedy=True)
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/algorithms/sequence-alignment", methods=["POST"])
    def api_sequence_alignment():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        expected = payload.get("expected", [])
        executed = payload.get("executed", [])
        gap_cost = float(payload.get("gap_cost", 2.0))
        mismatch_cost = float(payload.get("mismatch_cost", 3.0))
        use_semantic_groups = bool(payload.get("use_semantic_groups", False))
        try:
            result = solve_sequence_alignment(
                expected=expected,
                executed=executed,
                gap_cost=gap_cost,
                mismatch_cost=mismatch_cost,
                use_semantic_groups=use_semantic_groups,
            )
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/algorithms/bellman-ford", methods=["POST"])
    def api_bellman_ford():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        nodes = payload.get("nodes", [])
        edges = payload.get("edges", [])
        source = str(payload.get("source", ""))
        target = payload.get("target")
        weight_field = str(payload.get("weight_field", "weight"))
        try:
            result = solve_bellman_ford(
                nodes=nodes,
                edges=edges,
                source=source,
                target=str(target) if target else None,
                weight_field=weight_field,
            )
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    return app


app = create_app()
