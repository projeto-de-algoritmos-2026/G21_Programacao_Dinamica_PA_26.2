"""Problema dos Selos (Programacao Dinamica Iterativa).

Compoe uma quantidade exata de racao ou petiscos utilizando o menor numero
possivel de porcoes padronizadas disponiveis.
"""

from __future__ import annotations

import math
import time
from collections import Counter
from typing import Any, Dict, List, Optional

from algorithms.common import ExecutionMetrics


def _normalize_portions(portions: List[Any]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    seen_sizes = set()
    for idx, raw in enumerate(portions):
        if isinstance(raw, (int, float)):
            size = int(raw)
            name = f"Porcao {size}"
        else:
            size = int(raw.get("size", 0))
            name = str(raw.get("name", f"Porcao {size}"))
        if size <= 0:
            raise ValueError(f"Porcao '{name}' deve ter tamanho inteiro positivo.")
        if size not in seen_sizes:
            seen_sizes.add(size)
            normalized.append({"name": name, "size": size})
    normalized.sort(key=lambda p: p["size"])
    return normalized


def solve_stamps_iterative(
    target: int,
    portions: List[Any],
    unit: str = "g",
) -> Dict[str, Any]:
    """Resolve o Problema dos Selos via PD iterativa bottom-up.

    Recorrencia:
        dp[0] = 0
        dp[v] = 1 + min({ dp[v - s] | s em porcoes e s <= v })
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    tgt = int(target)
    if tgt < 0:
        raise ValueError("A quantidade alvo nao pode ser negativa.")
    norm_portions = _normalize_portions(portions)

    if tgt == 0:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "iterative",
            "target": 0,
            "unit": unit,
            "possible": True,
            "min_portions": 0,
            "combination": [],
            "breakdown": [],
            "portions": norm_portions,
            "dp_table": [0],
            "metrics": metrics.to_dict(),
        }

    if not norm_portions:
        metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "method": "iterative",
            "target": tgt,
            "unit": unit,
            "possible": False,
            "min_portions": None,
            "combination": [],
            "breakdown": [],
            "portions": [],
            "dp_table": [0] + [None] * tgt,
            "metrics": metrics.to_dict(),
        }

    inf = math.inf
    dp: List[float] = [inf] * (tgt + 1)
    choice: List[Optional[Dict[str, Any]]] = [None] * (tgt + 1)
    dp[0] = 0

    for v in range(1, tgt + 1):
        metrics.subproblems_evaluated += 1
        best_val = inf
        best_portion = None
        for p in norm_portions:
            s = p["size"]
            if s > v:
                break
            metrics.comparisons += 1
            cand = dp[v - s] + 1
            if cand < best_val:
                best_val = cand
                best_portion = p
        dp[v] = best_val
        choice[v] = best_portion

    possible = dp[tgt] != inf
    combination: List[Dict[str, Any]] = []
    if possible:
        rem = tgt
        while rem > 0 and choice[rem] is not None:
            chosen = choice[rem]
            assert chosen is not None
            combination.append(chosen)
            rem -= chosen["size"]

    counts = Counter(p["size"] for p in combination)
    name_by_size = {p["size"]: p["name"] for p in norm_portions}
    breakdown = [
        {
            "name": name_by_size[size],
            "size": size,
            "count": count,
            "subtotal": size * count,
        }
        for size, count in sorted(counts.items(), reverse=True)
    ]

    dp_table_serialized: List[Optional[int]] = [
        None if v == inf else int(v) for v in dp
    ]
    # Para metas muito grandes, inclui estados chave para visualizacao
    dp_preview: List[Dict[str, Any]] = []
    if tgt <= 120:
        step = 1
    else:
        step = max(1, tgt // 60)
    indices = list(range(0, tgt + 1, step))
    if indices[-1] != tgt:
        indices.append(tgt)
    for idx in indices:
        dp_preview.append(
            {
                "value": idx,
                "min_portions": dp_table_serialized[idx],
                "chosen_size": choice[idx]["size"] if choice[idx] else None,
            }
        )

    metrics.memory_states = tgt + 1
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "iterative",
        "target": tgt,
        "unit": unit,
        "possible": possible,
        "min_portions": int(dp[tgt]) if possible else None,
        "combination": combination,
        "breakdown": breakdown,
        "portions": norm_portions,
        "dp_table": dp_table_serialized if tgt <= 200 else dp_table_serialized[:201],
        "dp_preview": dp_preview,
        "metrics": metrics.to_dict(),
    }


def solve_stamps_greedy(
    target: int,
    portions: List[Any],
    unit: str = "g",
) -> Dict[str, Any]:
    """Estrategia gulosa (maior porcao possivel primeiro) para comparacao com a PD."""
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()
    tgt = int(target)
    norm_portions = sorted(_normalize_portions(portions), key=lambda p: p["size"], reverse=True)

    rem = tgt
    combination: List[Dict[str, Any]] = []
    for p in norm_portions:
        while rem >= p["size"]:
            metrics.comparisons += 1
            combination.append(p)
            rem -= p["size"]

    possible = rem == 0
    counts = Counter(p["size"] for p in combination)
    name_by_size = {p["size"]: p["name"] for p in norm_portions}
    breakdown = [
        {"name": name_by_size[size], "size": size, "count": count, "subtotal": size * count}
        for size, count in sorted(counts.items(), reverse=True)
    ]
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "greedy_largest_first",
        "target": tgt,
        "unit": unit,
        "possible": possible,
        "remaining": rem,
        "num_portions": len(combination) if possible else None,
        "combination": combination,
        "breakdown": breakdown,
        "metrics": metrics.to_dict(),
    }


def solve_stamps(
    target: int,
    portions: List[Any],
    unit: str = "g",
    include_greedy: bool = True,
) -> Dict[str, Any]:
    """Executa o Problema dos Selos (PD iterativa) e opcionalmente compara com o guloso."""
    result = solve_stamps_iterative(target, portions, unit=unit)
    if include_greedy:
        greedy = solve_stamps_greedy(target, portions, unit=unit)
        result["greedy_baseline"] = greedy
        if result["possible"] and greedy["possible"]:
            result["portions_saved_vs_greedy"] = greedy["num_portions"] - result["min_portions"]
        elif result["possible"] and not greedy["possible"]:
            result["portions_saved_vs_greedy"] = None
            result["greedy_failed_exact"] = True
        else:
            result["portions_saved_vs_greedy"] = 0
    return result
