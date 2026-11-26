"""Maior Subsequencia Crescente (LIS - Programacao Dinamica Iterativa).

Encontra a maior progressao crescente de dificuldade entre exercicios de
treinamento na sequencia proposta pelo treinador.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List

from algorithms.common import ExecutionMetrics


def _normalize_exercises(exercises: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for idx, raw in enumerate(exercises):
        if isinstance(raw, (int, float)):
            diff = float(raw)
            normalized.append(
                {
                    "id": f"ex-{idx + 1}",
                    "name": f"Exercicio {idx + 1}",
                    "difficulty": int(diff) if diff.is_integer() else round(diff, 2),
                    "category": "Geral",
                    "index": idx,
                }
            )
            continue
        diff = float(raw.get("difficulty", 0))
        normalized.append(
            {
                "id": str(raw.get("id", f"ex-{idx + 1}")),
                "name": str(raw.get("name", f"Exercicio {idx + 1}")),
                "difficulty": int(diff) if diff.is_integer() else round(diff, 2),
                "category": str(raw.get("category", "Geral")),
                "index": idx,
            }
        )
    return normalized


def solve_lis_iterative(
    exercises: List[Dict[str, Any]],
    strict: bool = True,
) -> Dict[str, Any]:
    """Resolve LIS usando Programacao Dinamica Iterativa O(n^2).

    Recorrencia:
        dp[i] = 1 + max({ dp[j] | 0 <= j < i e d[j] < d[i] }, padrao 0)
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    if not exercises:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "iterative_dp",
            "strict": strict,
            "length": 0,
            "subsequence": [],
            "selected_indices": [],
            "exercises": [],
            "dp_table": [],
            "parents": [],
            "steps": [],
            "metrics": metrics.to_dict(),
        }

    items = _normalize_exercises(exercises)
    n = len(items)
    dp = [1] * n
    parent = [-1] * n
    steps: List[Dict[str, Any]] = []

    for i in range(n):
        best_prev = -1
        for j in range(i):
            metrics.comparisons += 1
            cond = (
                items[j]["difficulty"] < items[i]["difficulty"]
                if strict
                else items[j]["difficulty"] <= items[i]["difficulty"]
            )
            if cond and dp[j] + 1 > dp[i]:
                dp[i] = dp[j] + 1
                parent[i] = j
                best_prev = j
        metrics.subproblems_evaluated += 1
        steps.append(
            {
                "index": i,
                "exercise_name": items[i]["name"],
                "difficulty": items[i]["difficulty"],
                "dp_value": dp[i],
                "parent_index": best_prev,
                "parent_name": items[best_prev]["name"] if best_prev != -1 else None,
            }
        )

    best_end = max(range(n), key=lambda idx: dp[idx])
    selected_indices: List[int] = []
    cur = best_end
    while cur != -1:
        selected_indices.append(cur)
        cur = parent[cur]
    selected_indices.reverse()

    subsequence = [items[i] for i in selected_indices]
    metrics.memory_states = n
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "iterative_dp",
        "strict": strict,
        "length": len(subsequence),
        "subsequence": subsequence,
        "selected_indices": selected_indices,
        "exercises": items,
        "dp_table": dp,
        "parents": parent,
        "steps": steps,
        "difficulty_gain": (
            round(subsequence[-1]["difficulty"] - subsequence[0]["difficulty"], 2)
            if len(subsequence) >= 2
            else 0
        ),
        "metrics": metrics.to_dict(),
    }
