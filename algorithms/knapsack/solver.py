"""Mochila 0/1 sem Quebra (Programacao Dinamica).

Seleciona brinquedos e equipamentos inteiros (sem fracionamento) para a bolsa
de passeio respeitando a capacidade maxima em gramas e maximizando a utilidade.
"""

from __future__ import annotations

import math
import sys
import time
from functools import reduce
from typing import Any, Dict, List, Tuple

from algorithms.common import ExecutionMetrics


def _normalize_items(items: List[Dict[str, Any]], capacity: int) -> Tuple[List[Dict[str, Any]], int]:
    cap = int(capacity)
    if cap < 0:
        raise ValueError("A capacidade da bolsa nao pode ser negativa.")

    normalized: List[Dict[str, Any]] = []
    for idx, raw in enumerate(items):
        weight = int(raw.get("weight", 0))
        value = float(raw.get("value", 0))
        if weight <= 0:
            raise ValueError(f"Item '{raw.get('name', idx)}' deve ter peso positivo.")
        if value < 0:
            raise ValueError(f"Item '{raw.get('name', idx)}' nao pode ter valor negativo.")
        normalized.append(
            {
                "id": str(raw.get("id", f"eq-{idx + 1}")),
                "name": str(raw.get("name", f"Item {idx + 1}")),
                "weight": weight,
                "value": int(value) if value.is_integer() else round(value, 2),
                "category": str(raw.get("category", "Equipamento")),
                "ratio": round(value / weight, 4),
            }
        )
    return normalized, cap


def _compute_scale_step(items: List[Dict[str, Any]], capacity: int) -> int:
    """Calcula o MDC entre capacidade e pesos para reduzir estados mantendo exatidao matematica."""
    if not items or capacity == 0:
        return 1
    values = [capacity] + [item["weight"] for item in items]
    return max(1, reduce(math.gcd, values))


def solve_knapsack_iterative(
    items: List[Dict[str, Any]],
    capacity: int,
    include_table: bool = True,
) -> Dict[str, Any]:
    """Resolve Mochila 0/1 via PD iterativa bottom-up 2D com reconstrucao exata.

    Recorrencia:
        dp[i][w] = dp[i-1][w],                                  se peso[i] > w
        dp[i][w] = max(dp[i-1][w], valor[i] + dp[i-1][w-peso]), se peso[i] <= w
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()
    norm_items, cap = _normalize_items(items, capacity)
    n = len(norm_items)

    if n == 0 or cap == 0:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "iterative",
            "capacity": cap,
            "optimal_value": 0,
            "used_weight": 0,
            "utilization_pct": 0.0,
            "selected": [],
            "rejected": norm_items,
            "scale_step": 1,
            "dp_preview": None,
            "sensitivity_curve": [{"capacity_g": 0, "optimal_value": 0}],
            "backtrack_path": [],
            "metrics": metrics.to_dict(),
        }

    step = _compute_scale_step(norm_items, cap)
    scaled_cap = cap // step
    scaled_weights = [it["weight"] // step for it in norm_items]

    dp = [[0.0] * (scaled_cap + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w_i = scaled_weights[i - 1]
        v_i = norm_items[i - 1]["value"]
        prev_row = dp[i - 1]
        cur_row = dp[i]
        for w in range(scaled_cap + 1):
            metrics.subproblems_evaluated += 1
            if w_i <= w:
                metrics.comparisons += 1
                include_val = v_i + prev_row[w - w_i]
                exclude_val = prev_row[w]
                cur_row[w] = include_val if include_val > exclude_val else exclude_val
            else:
                cur_row[w] = prev_row[w]

    # Backtracking para reconstruir os itens escolhidos
    selected_indices: List[int] = []
    backtrack_path: List[Dict[str, Any]] = []
    w = scaled_cap
    for i in range(n, 0, -1):
        w_i = scaled_weights[i - 1]
        took = w >= w_i and dp[i][w] != dp[i - 1][w]
        backtrack_path.append(
            {
                "row": i,
                "col": w,
                "weight_g": w * step,
                "item_name": norm_items[i - 1]["name"],
                "taken": took,
                "value": int(dp[i][w]) if float(dp[i][w]).is_integer() else round(dp[i][w], 2),
            }
        )
        if took:
            selected_indices.append(i - 1)
            w -= w_i
    selected_indices.reverse()
    backtrack_path.reverse()
    selected_set = set(selected_indices)

    selected = [norm_items[i] for i in selected_indices]
    rejected = [norm_items[i] for i in range(n) if i not in selected_set]
    used_weight = sum(it["weight"] for it in selected)
    optimal_value = dp[n][scaled_cap]
    if float(optimal_value).is_integer():
        optimal_value = int(optimal_value)
    else:
        optimal_value = round(optimal_value, 2)

    dp_preview = None
    if include_table:
        max_cols = 25
        if scaled_cap + 1 <= max_cols:
            col_indices = list(range(scaled_cap + 1))
        else:
            stride = max(1, scaled_cap // (max_cols - 1))
            col_indices = list(range(0, scaled_cap, stride))
            if col_indices[-1] != scaled_cap:
                col_indices.append(scaled_cap)
        dp_preview = {
            "columns_g": [c * step for c in col_indices],
            "col_indices": col_indices,
            "rows": [
                {
                    "label": "0 itens" if i == 0 else f"{i}. {norm_items[i - 1]['name']}",
                    "values": [
                        int(dp[i][c]) if float(dp[i][c]).is_integer() else round(dp[i][c], 2)
                        for c in col_indices
                    ],
                }
                for i in range(n + 1)
            ],
        }

    # Curva de sensibilidade extraida diretamente da linha final dp[n][0..W]
    curve_max_pts = 40
    if scaled_cap + 1 <= curve_max_pts:
        curve_cols = list(range(scaled_cap + 1))
    else:
        c_stride = max(1, scaled_cap // (curve_max_pts - 1))
        curve_cols = list(range(0, scaled_cap, c_stride))
        if curve_cols[-1] != scaled_cap:
            curve_cols.append(scaled_cap)
    sensitivity_curve = [
        {
            "capacity_g": c * step,
            "optimal_value": int(dp[n][c]) if float(dp[n][c]).is_integer() else round(dp[n][c], 2),
        }
        for c in curve_cols
    ]

    metrics.memory_states = (n + 1) * (scaled_cap + 1)
    metrics.extra["scale_step_g"] = step
    metrics.extra["table_dimensions"] = f"{n + 1}x{scaled_cap + 1}"
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "iterative",
        "capacity": cap,
        "optimal_value": optimal_value,
        "used_weight": used_weight,
        "utilization_pct": round((used_weight / cap) * 100.0, 1) if cap > 0 else 0.0,
        "selected": selected,
        "rejected": rejected,
        "scale_step": step,
        "dp_preview": dp_preview,
        "sensitivity_curve": sensitivity_curve,
        "backtrack_path": backtrack_path,
        "metrics": metrics.to_dict(),
    }


def solve_knapsack_recursive(
    items: List[Dict[str, Any]],
    capacity: int,
) -> Dict[str, Any]:
    """Resolve Mochila 0/1 via PD recursiva (top-down com memoizacao)."""
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()
    norm_items, cap = _normalize_items(items, capacity)
    n = len(norm_items)

    if n == 0 or cap == 0:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "recursive",
            "capacity": cap,
            "optimal_value": 0,
            "used_weight": 0,
            "utilization_pct": 0.0,
            "selected": [],
            "rejected": norm_items,
            "scale_step": 1,
            "metrics": metrics.to_dict(),
        }

    step = _compute_scale_step(norm_items, cap)
    scaled_cap = cap // step
    scaled_weights = [it["weight"] // step for it in norm_items]

    required_limit = n + 250
    if sys.getrecursionlimit() < required_limit:
        sys.setrecursionlimit(required_limit)

    memo: Dict[Tuple[int, int], float] = {}
    decision_map: Dict[Tuple[int, int], bool] = {}

    def solve(i: int, rem: int, depth: int) -> float:
        if depth > metrics.max_recursion_depth:
            metrics.max_recursion_depth = depth
        if i == 0 or rem == 0:
            return 0.0
        key = (i, rem)
        if key in memo:
            metrics.cache_hits += 1
            return memo[key]

        metrics.subproblems_evaluated += 1
        w_i = scaled_weights[i - 1]
        v_i = norm_items[i - 1]["value"]

        exclude_val = solve(i - 1, rem, depth + 1)
        if w_i <= rem:
            include_val = v_i + solve(i - 1, rem - w_i, depth + 1)
            metrics.comparisons += 1
            if include_val > exclude_val:
                memo[key] = include_val
                decision_map[key] = True
                return include_val

        memo[key] = exclude_val
        decision_map[key] = False
        return exclude_val

    optimal_value = solve(n, scaled_cap, 1)

    selected_indices: List[int] = []
    rem = scaled_cap
    for i in range(n, 0, -1):
        if decision_map.get((i, rem), False):
            selected_indices.append(i - 1)
            rem -= scaled_weights[i - 1]
    selected_indices.reverse()
    selected_set = set(selected_indices)

    selected = [norm_items[i] for i in selected_indices]
    rejected = [norm_items[i] for i in range(n) if i not in selected_set]
    used_weight = sum(it["weight"] for it in selected)
    if float(optimal_value).is_integer():
        optimal_value = int(optimal_value)
    else:
        optimal_value = round(optimal_value, 2)

    total_possible = (n + 1) * (scaled_cap + 1)
    metrics.memory_states = len(memo)
    metrics.extra["scale_step_g"] = step
    metrics.extra["states_saved_pct"] = round(
        (1.0 - (len(memo) / max(1, total_possible))) * 100.0, 1
    )
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "recursive",
        "capacity": cap,
        "optimal_value": optimal_value,
        "used_weight": used_weight,
        "utilization_pct": round((used_weight / cap) * 100.0, 1) if cap > 0 else 0.0,
        "selected": selected,
        "rejected": rejected,
        "scale_step": step,
        "metrics": metrics.to_dict(),
    }


def solve_knapsack_greedy(items: List[Dict[str, Any]], capacity: int) -> Dict[str, Any]:
    """Heuristica gulosa por razao valor/peso (sem fracionamento) para demonstrar subotimalidade."""
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()
    norm_items, cap = _normalize_items(items, capacity)
    ordered = sorted(norm_items, key=lambda it: (-it["ratio"], -it["value"], it["weight"]))

    selected: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    used = 0
    total_val = 0.0
    for item in ordered:
        metrics.comparisons += 1
        if used + item["weight"] <= cap:
            selected.append(item)
            used += item["weight"]
            total_val += item["value"]
        else:
            rejected.append(item)

    if float(total_val).is_integer():
        total_val = int(total_val)
    else:
        total_val = round(total_val, 2)
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "greedy_ratio",
        "capacity": cap,
        "total_value": total_val,
        "used_weight": used,
        "utilization_pct": round((used / cap) * 100.0, 1) if cap > 0 else 0.0,
        "selected": selected,
        "rejected": rejected,
        "metrics": metrics.to_dict(),
    }


def solve_knapsack(
    items: List[Dict[str, Any]],
    capacity: int,
    method: str = "iterative",
    include_greedy: bool = True,
    include_table: bool = True,
) -> Dict[str, Any]:
    """Despacha para iterativo, recursivo ou ambos."""
    if method == "recursive":
        result = solve_knapsack_recursive(items, capacity)
    elif method == "both":
        it = solve_knapsack_iterative(items, capacity, include_table=include_table)
        rec = solve_knapsack_recursive(items, capacity)
        result = {
            **it,
            "method": "both",
            "iterative": it,
            "recursive": rec,
            "equivalent": it["optimal_value"] == rec["optimal_value"],
        }
    else:
        result = solve_knapsack_iterative(items, capacity, include_table=include_table)

    if include_greedy:
        greedy = solve_knapsack_greedy(items, capacity)
        result["greedy_baseline"] = greedy
        result["dp_gain_over_greedy"] = round(result["optimal_value"] - greedy["total_value"], 2)
    return result
