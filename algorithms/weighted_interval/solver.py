"""Interval Scheduling com Peso (Programacao Dinamica).

Seleciona um subconjunto compativel (sem sobreposicao de horario) de atividades
de treinamento canino maximizando a soma das prioridades (pesos).
"""

from __future__ import annotations

import sys
import time
from bisect import bisect_right
from typing import Any, Dict, List, Optional, Tuple

from algorithms.common import ExecutionMetrics, format_minutes_to_clock, parse_clock_to_minutes


def _normalize_activities(activities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Valida e normaliza horarios e pesos, ordenando pelo horario de termino."""
    normalized: List[Dict[str, Any]] = []
    for idx, raw in enumerate(activities):
        start = parse_clock_to_minutes(raw.get("start", 0))
        end = parse_clock_to_minutes(raw.get("end", 0))
        weight = float(raw.get("weight", 0))
        if end <= start:
            raise ValueError(f"Atividade '{raw.get('name', idx)}' possui termino <= inicio.")
        if weight < 0:
            raise ValueError(f"Atividade '{raw.get('name', idx)}' possui peso negativo.")
        normalized.append(
            {
                "id": str(raw.get("id", f"act-{idx + 1}")),
                "name": str(raw.get("name", f"Atividade {idx + 1}")),
                "start": start,
                "end": end,
                "start_str": format_minutes_to_clock(start),
                "end_str": format_minutes_to_clock(end),
                "weight": int(weight) if weight.is_integer() else round(weight, 2),
                "category": str(raw.get("category", "Treino")),
            }
        )
    normalized.sort(key=lambda item: (item["end"], item["start"], -item["weight"]))
    return normalized


def _compute_predecessors(sorted_items: List[Dict[str, Any]]) -> Tuple[List[int], int]:
    """Calcula p[j] (1-indexado): maior indice i < j compativel com j via busca binaria."""
    ends = [item["end"] for item in sorted_items]
    n = len(sorted_items)
    p = [0] * (n + 1)
    comparisons = 0
    for j in range(1, n + 1):
        start_j = sorted_items[j - 1]["start"]
        # bisect_right retorna o numero de atividades com end <= start_j
        idx = bisect_right(ends, start_j, 0, j - 1)
        p[j] = idx
        comparisons += max(1, (j - 1).bit_length())
    return p, comparisons


def solve_weighted_interval_iterative(activities: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Resolve Interval Scheduling com Peso usando PD iterativa (bottom-up).

    Recorrencia:
        M[0] = 0
        M[j] = max(w_j + M[p(j)], M[j - 1])
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    if not activities:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "iterative",
            "optimal_weight": 0,
            "selected": [],
            "rejected": [],
            "sorted_activities": [],
            "predecessors": [0],
            "dp_table": [0],
            "steps": [],
            "metrics": metrics.to_dict(),
        }

    items = _normalize_activities(activities)
    n = len(items)
    p, bin_comps = _compute_predecessors(items)
    metrics.comparisons += bin_comps

    dp = [0.0] * (n + 1)
    choose = [False] * (n + 1)
    steps: List[Dict[str, Any]] = []

    for j in range(1, n + 1):
        act = items[j - 1]
        include_val = act["weight"] + dp[p[j]]
        exclude_val = dp[j - 1]
        metrics.comparisons += 1
        metrics.subproblems_evaluated += 1

        if include_val > exclude_val:
            dp[j] = include_val
            choose[j] = True
            decision = "incluir"
        else:
            dp[j] = exclude_val
            choose[j] = False
            decision = "excluir"

        steps.append(
            {
                "j": j,
                "activity_id": act["id"],
                "activity_name": act["name"],
                "weight": act["weight"],
                "p_j": p[j],
                "include_value": int(include_val) if float(include_val).is_integer() else round(include_val, 2),
                "exclude_value": int(exclude_val) if float(exclude_val).is_integer() else round(exclude_val, 2),
                "dp_value": int(dp[j]) if float(dp[j]).is_integer() else round(dp[j], 2),
                "decision": decision,
            }
        )

    # Reconstrucao da solucao otima
    selected_indices: List[int] = []
    j = n
    while j > 0:
        if choose[j]:
            selected_indices.append(j - 1)
            j = p[j]
        else:
            j -= 1
    selected_indices.reverse()
    selected_set = set(selected_indices)

    selected = [items[i] for i in selected_indices]
    rejected = [items[i] for i in range(n) if i not in selected_set]

    optimal_weight = dp[n]
    if float(optimal_weight).is_integer():
        optimal_weight = int(optimal_weight)
    else:
        optimal_weight = round(optimal_weight, 2)

    metrics.memory_states = n + 1
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "iterative",
        "optimal_weight": optimal_weight,
        "selected": selected,
        "rejected": rejected,
        "sorted_activities": items,
        "predecessors": p,
        "dp_table": [int(v) if float(v).is_integer() else round(v, 2) for v in dp],
        "steps": steps,
        "metrics": metrics.to_dict(),
    }


def solve_weighted_interval_recursive(activities: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Resolve Interval Scheduling com Peso usando PD recursiva (top-down com memoizacao)."""
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    if not activities:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "recursive",
            "optimal_weight": 0,
            "selected": [],
            "rejected": [],
            "sorted_activities": [],
            "predecessors": [0],
            "dp_table": [0],
            "steps": [],
            "metrics": metrics.to_dict(),
        }

    items = _normalize_activities(activities)
    n = len(items)
    p, bin_comps = _compute_predecessors(items)
    metrics.comparisons += bin_comps

    required_limit = n + 200
    if sys.getrecursionlimit() < required_limit:
        sys.setrecursionlimit(required_limit)

    memo: Dict[int, float] = {0: 0.0}
    choose: Dict[int, bool] = {}
    steps: List[Dict[str, Any]] = []

    def compute_opt(j: int, depth: int) -> float:
        if depth > metrics.max_recursion_depth:
            metrics.max_recursion_depth = depth
        if j in memo:
            if j > 0:
                metrics.cache_hits += 1
            return memo[j]

        act = items[j - 1]
        include_val = act["weight"] + compute_opt(p[j], depth + 1)
        exclude_val = compute_opt(j - 1, depth + 1)
        metrics.comparisons += 1
        metrics.subproblems_evaluated += 1

        if include_val > exclude_val:
            memo[j] = include_val
            choose[j] = True
            decision = "incluir"
        else:
            memo[j] = exclude_val
            choose[j] = False
            decision = "excluir"

        steps.append(
            {
                "j": j,
                "activity_id": act["id"],
                "activity_name": act["name"],
                "weight": act["weight"],
                "p_j": p[j],
                "include_value": int(include_val) if float(include_val).is_integer() else round(include_val, 2),
                "exclude_value": int(exclude_val) if float(exclude_val).is_integer() else round(exclude_val, 2),
                "dp_value": int(memo[j]) if float(memo[j]).is_integer() else round(memo[j], 2),
                "decision": decision,
                "depth": depth,
            }
        )
        return memo[j]

    optimal_weight = compute_opt(n, 1)

    selected_indices: List[int] = []
    j = n
    while j > 0:
        if choose.get(j, False):
            selected_indices.append(j - 1)
            j = p[j]
        else:
            j -= 1
    selected_indices.reverse()
    selected_set = set(selected_indices)

    selected = [items[i] for i in selected_indices]
    rejected = [items[i] for i in range(n) if i not in selected_set]

    dp_table: List[Optional[float]] = []
    for k in range(n + 1):
        val = memo.get(k)
        if val is None:
            dp_table.append(None)
        elif float(val).is_integer():
            dp_table.append(int(val))
        else:
            dp_table.append(round(val, 2))

    if float(optimal_weight).is_integer():
        optimal_weight = int(optimal_weight)
    else:
        optimal_weight = round(optimal_weight, 2)

    metrics.memory_states = len(memo)
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "recursive",
        "optimal_weight": optimal_weight,
        "selected": selected,
        "rejected": rejected,
        "sorted_activities": items,
        "predecessors": p,
        "dp_table": dp_table,
        "steps": steps,
        "metrics": metrics.to_dict(),
    }


def solve_weighted_interval_greedy(activities: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Baseline guloso (menor horario de termino) para contraste didatico com a PD."""
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()
    if not activities:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "greedy_earliest_finish",
            "total_weight": 0,
            "selected": [],
            "rejected": [],
            "metrics": metrics.to_dict(),
        }

    items = _normalize_activities(activities)
    selected: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    last_end = -1
    total_weight = 0.0

    for item in items:
        metrics.comparisons += 1
        if item["start"] >= last_end:
            selected.append(item)
            last_end = item["end"]
            total_weight += item["weight"]
        else:
            rejected.append(item)

    if float(total_weight).is_integer():
        total_weight = int(total_weight)
    else:
        total_weight = round(total_weight, 2)

    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "greedy_earliest_finish",
        "total_weight": total_weight,
        "selected": selected,
        "rejected": rejected,
        "metrics": metrics.to_dict(),
    }


def solve_weighted_interval(
    activities: List[Dict[str, Any]],
    method: str = "iterative",
    include_greedy: bool = True,
) -> Dict[str, Any]:
    """Despacha para iterativo, recursivo ou ambos."""
    if method == "recursive":
        result = solve_weighted_interval_recursive(activities)
    elif method == "both":
        it = solve_weighted_interval_iterative(activities)
        rec = solve_weighted_interval_recursive(activities)
        result = {
            **it,
            "method": "both",
            "iterative": it,
            "recursive": rec,
            "equivalent": it["optimal_weight"] == rec["optimal_weight"],
        }
    else:
        result = solve_weighted_interval_iterative(activities)

    if include_greedy:
        greedy = solve_weighted_interval_greedy(activities)
        result["greedy_baseline"] = greedy
        result["dp_gain_over_greedy"] = round(result["optimal_weight"] - greedy["total_weight"], 2)
    return result
