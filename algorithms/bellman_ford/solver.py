"""Algoritmo de Bellman-Ford (Programacao Dinamica Iterativa).

Encontra percursos de menor esforco ou menor distancia em uma rede direcionada
de caminhos de parque, suportando arestas com pesos negativos (trechos de
recuperacao/hidratacao).
"""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional

from algorithms.common import ExecutionMetrics


def _normalize_graph(
    nodes: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
    weight_field: str = "weight",
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    norm_nodes: List[Dict[str, Any]] = []
    node_ids = set()
    for raw in nodes:
        if isinstance(raw, str):
            nid = raw
            norm_nodes.append({"id": nid, "label": nid, "kind": "passeio", "x": 100, "y": 100})
        else:
            nid = str(raw["id"])
            norm_nodes.append(
                {
                    "id": nid,
                    "label": str(raw.get("label", nid)),
                    "kind": str(raw.get("kind", "passeio")),
                    "x": raw.get("x", 100),
                    "y": raw.get("y", 100),
                }
            )
        node_ids.add(nid)

    norm_edges: List[Dict[str, Any]] = []
    for raw in edges:
        u = str(raw["from"])
        v = str(raw["to"])
        w = float(raw.get(weight_field, raw.get("weight", 0)))
        if u not in node_ids:
            node_ids.add(u)
            norm_nodes.append({"id": u, "label": u, "kind": "passeio", "x": 100, "y": 100})
        if v not in node_ids:
            node_ids.add(v)
            norm_nodes.append({"id": v, "label": v, "kind": "passeio", "x": 100, "y": 100})
        norm_edges.append(
            {
                "from": u,
                "to": v,
                "weight": int(w) if w.is_integer() else round(w, 2),
                "distance_m": int(raw.get("distance_m", 0)),
                "note": str(raw.get("note", "")),
            }
        )
    return norm_nodes, norm_edges


def _serialize_distances(dist: Dict[str, float]) -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {}
    for k, v in dist.items():
        if math.isinf(v):
            out[k] = None
        elif float(v).is_integer():
            out[k] = int(v)
        else:
            out[k] = round(v, 2)
    return out


def solve_bellman_ford(
    nodes: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
    source: str,
    target: Optional[str] = None,
    weight_field: str = "weight",
) -> Dict[str, Any]:
    """Executa Bellman-Ford iterativo registrando o historico de relaxamentos.

    Recorrencia de PD (k arestas no maximo):
        dist_k[v] = min(dist_{k-1}[v], min_{(u,v) in E} (dist_{k-1}[u] + w(u, v)))
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    norm_nodes, norm_edges = _normalize_graph(nodes, edges, weight_field=weight_field)
    node_ids = [n["id"] for n in norm_nodes]
    if not node_ids:
        raise ValueError("O grafo do parque nao pode ser vazio.")
    if source not in node_ids:
        raise ValueError(f"Vertice de origem '{source}' nao encontrado no parque.")
    if target is not None and target not in node_ids:
        raise ValueError(f"Vertice de destino '{target}' nao encontrado no parque.")

    dist: Dict[str, float] = {nid: math.inf for nid in node_ids}
    pred: Dict[str, Optional[str]] = {nid: None for nid in node_ids}
    pred_edge: Dict[str, Optional[Dict[str, Any]]] = {nid: None for nid in node_ids}
    dist[source] = 0.0

    num_v = len(node_ids)
    iterations: List[Dict[str, Any]] = [
        {
            "pass": 0,
            "relaxed_edges": [],
            "distances": _serialize_distances(dist),
        }
    ]
    early_stopped_at: Optional[int] = None

    for k in range(1, num_v):
        relaxed_this_pass: List[Dict[str, Any]] = []
        for edge in norm_edges:
            u = edge["from"]
            v = edge["to"]
            w = edge["weight"]
            metrics.subproblems_evaluated += 1
            if not math.isinf(dist[u]):
                metrics.comparisons += 1
                cand = dist[u] + w
                if cand < dist[v]:
                    old_val = None if math.isinf(dist[v]) else (
                        int(dist[v]) if float(dist[v]).is_integer() else round(dist[v], 2)
                    )
                    dist[v] = cand
                    pred[v] = u
                    pred_edge[v] = edge
                    relaxed_this_pass.append(
                        {
                            "from": u,
                            "to": v,
                            "weight": w,
                            "old_dist": old_val,
                            "new_dist": int(cand) if float(cand).is_integer() else round(cand, 2),
                        }
                    )
        iterations.append(
            {
                "pass": k,
                "relaxed_edges": relaxed_this_pass,
                "distances": _serialize_distances(dist),
            }
        )
        if not relaxed_this_pass:
            early_stopped_at = k
            break

    # Passagem V: deteccao e extracao de ciclo negativo alcancavel a partir de source
    has_negative_cycle = False
    negative_cycle: List[str] = []
    if early_stopped_at is None:
        cycle_trigger: Optional[str] = None
        for edge in norm_edges:
            u = edge["from"]
            v = edge["to"]
            w = edge["weight"]
            if not math.isinf(dist[u]):
                metrics.comparisons += 1
                if dist[u] + w < dist[v]:
                    has_negative_cycle = True
                    pred[v] = u
                    cycle_trigger = v
                    break

        if has_negative_cycle and cycle_trigger is not None:
            # Retrocede V passos para garantir entrada no ciclo negativo
            node_in_cycle: Optional[str] = cycle_trigger
            for _ in range(num_v):
                if node_in_cycle is not None and pred[node_in_cycle] is not None:
                    node_in_cycle = pred[node_in_cycle]
            if node_in_cycle is not None:
                cycle_path: List[str] = [node_in_cycle]
                cur_c = pred[node_in_cycle]
                while cur_c is not None and cur_c != node_in_cycle and len(cycle_path) <= num_v + 1:
                    cycle_path.append(cur_c)
                    cur_c = pred[cur_c]
                cycle_path.append(node_in_cycle)
                cycle_path.reverse()
                negative_cycle = cycle_path

    # Reconstrucao do caminho otimo ate o destino (apenas se nao houver ciclo negativo)
    path_nodes: List[str] = []
    path_edges: List[Dict[str, Any]] = []
    reachable = False
    target_cost: Optional[float] = None
    total_distance_m = 0

    if not has_negative_cycle and target is not None and not math.isinf(dist[target]):
        reachable = True
        target_cost = int(dist[target]) if float(dist[target]).is_integer() else round(dist[target], 2)
        cur: Optional[str] = target
        guard = 0
        while cur is not None and guard <= num_v:
            path_nodes.append(cur)
            if pred_edge[cur] is not None:
                path_edges.append(pred_edge[cur])  # type: ignore[arg-type]
            cur = pred[cur]
            guard += 1
        path_nodes.reverse()
        path_edges.reverse()
        total_distance_m = sum(int(e.get("distance_m", 0)) for e in path_edges)

    metrics.memory_states = num_v * 2
    metrics.extra["passes_executed"] = len(iterations) - 1
    metrics.extra["early_stopped_at"] = early_stopped_at
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "method": "iterative",
        "source": source,
        "target": target,
        "weight_field": weight_field,
        "has_negative_cycle": has_negative_cycle,
        "negative_cycle": negative_cycle,
        "reachable": reachable,
        "target_cost": target_cost,
        "total_distance_m": total_distance_m,
        "path_nodes": path_nodes,
        "path_edges": path_edges,
        "distances": _serialize_distances(dist),
        "predecessors": pred,
        "iterations": iterations,
        "nodes": norm_nodes,
        "edges": norm_edges,
        "metrics": metrics.to_dict(),
    }
