"""Aplicacao web Flask do PetQuest — Planejamento de Treinos & Laboratorio de PD."""

from __future__ import annotations

import argparse
import atexit
import os
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template, request

from algorithms.bellman_ford import solve_bellman_ford
from algorithms.benchmark import run_benchmark, run_side_by_side_comparisons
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
            activity_presets=store.get_activity_presets(),
            exercise_presets=store.get_exercise_presets(),
            equipment_presets=store.get_equipment_presets(),
            portion_presets=store.get_portion_presets(),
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

    @app.route("/api/health", methods=["GET"])
    def api_health():
        return jsonify(
            {
                "status": "ok",
                "app": "PetQuest",
                "pid": os.getpid(),
                "runs_count": app.config["RUN_COUNTER"],
            }
        )

    @app.route("/api/shutdown", methods=["POST"])
    def api_shutdown():
        """Encerra o servidor local de forma limpa a partir do navegador ou dos scripts stop."""
        if app.config.get("TESTING"):
            return jsonify({"status": "shutting_down", "testing": True})

        def _terminate() -> None:
            _cleanup_pid_file()
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)

        timer = threading.Timer(0.25, _terminate)
        timer.daemon = True
        timer.start()
        return jsonify({"status": "shutting_down", "message": "Servidor PetQuest encerrado com sucesso."})

    # ---- API CRUD de Caes ----

    @app.route("/api/pets", methods=["GET"])
    def api_list_pets():
        return jsonify({"pets": store.list_pets(), "summary": store.get_dashboard_summary()})

    @app.route("/api/pets", methods=["POST"])
    def api_create_pet():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        try:
            created = store.create_pet(payload)
            return jsonify({"pet": created}), 201
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/pets/<pet_id>", methods=["GET"])
    def api_get_pet(pet_id: str):
        pet = store.get_pet(pet_id)
        if not pet:
            return jsonify({"error": "Cao nao encontrado."}), 404
        return jsonify({"pet": pet})

    @app.route("/api/pets/<pet_id>", methods=["PUT"])
    def api_update_pet(pet_id: str):
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        try:
            updated = store.update_pet(pet_id, payload)
            if not updated:
                return jsonify({"error": "Cao nao encontrado."}), 404
            return jsonify({"pet": updated})
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.route("/api/pets/<pet_id>", methods=["DELETE"])
    def api_delete_pet(pet_id: str):
        deleted = store.delete_pet(pet_id)
        if not deleted:
            return jsonify({"error": "Cao nao encontrado."}), 404
        return jsonify({"deleted": True, "id": pet_id})

    @app.route("/api/pets/<pet_id>/session", methods=["POST"])
    def api_record_pet_session(pet_id: str):
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        try:
            accuracy = float(payload.get("accuracy_pct", 85.0))
            alignment_cost = float(payload.get("alignment_cost", 0.0))
            omitted_count = int(payload.get("omitted_count", 0))
            out_of_order_count = int(payload.get("out_of_order_count", 0))
        except (ValueError, TypeError) as exc:
            return jsonify({"error": f"Dados de sessao invalidos: {exc}"}), 400
        updated = store.record_training_session(
            pet_id,
            accuracy_pct=accuracy,
            alignment_cost=alignment_cost,
            omitted_count=omitted_count,
            out_of_order_count=out_of_order_count,
        )
        if not updated:
            return jsonify({"error": "Cao nao encontrado."}), 404
        return jsonify({"pet": updated})

    # ---- Planejador Diario Integrado (combina os 6 algoritmos de PD) ----

    @app.route("/api/planner/run", methods=["POST"])
    def api_planner_run():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        pet_id = payload.get("pet_id")
        pets = store.list_pets()
        pet = store.get_pet(pet_id) if pet_id else (pets[0] if pets else None)
        if not pet:
            return jsonify({"error": "Nenhum cao cadastrado para planejar."}), 404

        activity_presets = store.get_activity_presets()
        exercise_presets = store.get_exercise_presets()
        equipment_presets = store.get_equipment_presets()
        portion_presets = store.get_portion_presets()
        command_data = store.get_command_data()
        parks = store.get_parks()

        act_preset_id = payload.get("activity_preset_id") or activity_presets[0]["id"]
        ex_preset_id = payload.get("exercise_preset_id") or exercise_presets[0]["id"]
        eq_preset_id = payload.get("equipment_preset_id") or equipment_presets[0]["id"]
        portion_preset_id = payload.get("portion_preset_id") or portion_presets[0]["id"]
        park_id = payload.get("park_id") or pet.get("favorite_park") or parks[0]["id"]

        act_preset = next((p for p in activity_presets if p["id"] == act_preset_id), activity_presets[0])
        ex_preset = next((p for p in exercise_presets if p["id"] == ex_preset_id), exercise_presets[0])
        eq_preset = next((p for p in equipment_presets if p["id"] == eq_preset_id), equipment_presets[0])
        por_preset = next((p for p in portion_presets if p["id"] == portion_preset_id), portion_presets[0])
        park = next((p for p in parks if p["id"] == park_id), parks[0])

        cmd_presets = command_data.get("presets", [])
        cmd_preset = next((c for c in cmd_presets if c.get("pet_id") == pet["id"]), cmd_presets[0])

        bag_capacity = int(payload.get("bag_capacity_g") or pet.get("bag_capacity_g", 1200))
        treat_goal = int(payload.get("treat_goal_g") or pet.get("daily_treat_goal_g", 60))
        weight_field = str(payload.get("park_metric", "weight"))

        schedule_res = solve_weighted_interval(act_preset["activities"], method="both", include_greedy=True)
        lis_res = solve_lis(ex_preset["exercises"], strict=True, method="both")
        knapsack_res = solve_knapsack(
            eq_preset["items"],
            capacity=bag_capacity,
            method="both",
            include_greedy=True,
            include_table=False,
        )
        stamps_res = solve_stamps(
            target=treat_goal,
            portions=por_preset["portions"],
            unit=por_preset.get("unit", "g"),
            include_greedy=True,
        )
        alignment_res = solve_sequence_alignment(
            expected=cmd_preset["expected"],
            executed=cmd_preset["executed"],
            gap_cost=2.0,
            mismatch_cost=3.0,
            use_semantic_groups=True,
        )
        route_res = solve_bellman_ford(
            nodes=park["nodes"],
            edges=park["edges"],
            source=park["default_source"],
            target=park["default_target"],
            weight_field=weight_field,
        )

        runs = _increment_runs()
        return jsonify(
            {
                "pet": pet,
                "park": park,
                "schedule": schedule_res,
                "progression": lis_res,
                "bag": knapsack_res,
                "treats": stamps_res,
                "commands": alignment_res,
                "route": route_res,
                "runs_count": runs,
            }
        )

    # ---- Comparacoes e Benchmarks ----

    @app.route("/api/compare", methods=["GET"])
    def api_compare():
        seed = request.args.get("seed", default=42, type=int)
        result = run_side_by_side_comparisons(seed=seed)
        result["runs_count"] = _increment_runs()
        return jsonify(result)

    @app.route("/api/benchmark", methods=["POST"])
    def api_benchmark():
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        algorithm = str(payload.get("algorithm", "weighted_interval"))
        seed = int(payload.get("seed", 42))
        sizes = payload.get("sizes")
        try:
            result = run_benchmark(algorithm=algorithm, sizes=sizes, seed=seed)
            result["runs_count"] = _increment_runs()
            return jsonify(result)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400

    return app


app = create_app()

PID_FILE = Path(__file__).resolve().parent / ".petquest.pid"


def _write_pid_file() -> None:
    try:
        PID_FILE.write_text(str(os.getpid()), encoding="ascii")
    except OSError:
        pass


def _cleanup_pid_file() -> None:
    try:
        if PID_FILE.exists():
            saved = PID_FILE.read_text(encoding="ascii").strip()
            if saved == str(os.getpid()):
                PID_FILE.unlink(missing_ok=True)
    except OSError:
        pass


def _open_browser_later(url: str) -> None:
    def _runner() -> None:
        webbrowser.open(url)

    timer = threading.Timer(1.0, _runner)
    timer.daemon = True
    timer.start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor web do PetQuest")
    parser.add_argument("--host", default=os.environ.get("PETQUEST_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PETQUEST_PORT", "5000")))
    parser.add_argument(
        "--open",
        action="store_true",
        default=True,
        help="Abre o navegador automaticamente ao iniciar o servidor (padrao)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        default=os.environ.get("PETQUEST_NO_BROWSER", "0") == "1",
        help="Inicia o servidor sem abrir o navegador automaticamente",
    )
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    _write_pid_file()
    atexit.register(_cleanup_pid_file)

    if args.open and not args.no_browser:
        _open_browser_later(url)

    print(f"PetQuest em execucao em {url} (PID {os.getpid()})")
    print("Para encerrar: clique em 'Encerrar Servidor' na interface, pressione Ctrl+C ou execute .\\stop.ps1")
    try:
        app.run(host=args.host, port=args.port, debug=False)
    finally:
        _cleanup_pid_file()
