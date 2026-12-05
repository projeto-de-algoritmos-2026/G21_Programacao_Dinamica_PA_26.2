"""Alinhamento de Sequencia (Programacao Dinamica Iterativa).

Compara sequencias de comandos esperados pelo treinador e comandos executados
pelo cao (como sentar, ficar, deitar), minimizando o custo total de alinhamento.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

from algorithms.common import ExecutionMetrics

COMMAND_GROUPS: Dict[str, str] = {
    "sentar": "postura",
    "deitar": "postura",
    "ficar": "controle",
    "junto": "controle",
    "esperar": "controle",
    "vir": "chamado",
    "dar_pata": "truque",
    "girar": "truque",
    "rolar": "truque",
    "buscar": "acao",
    "pular": "acao",
    "devolver": "acao",
}


def _normalize_commands(seq: List[Any]) -> List[str]:
    result: List[str] = []
    for item in seq:
        if isinstance(item, str):
            cleaned = item.strip().lower().replace(" ", "_")
            if cleaned:
                result.append(cleaned)
        elif isinstance(item, dict) and item.get("code"):
            result.append(str(item["code"]).strip().lower())
    return result


def _substitution_cost(
    cmd_a: str,
    cmd_b: str,
    mismatch_cost: float,
    use_semantic_groups: bool,
) -> float:
    if cmd_a == cmd_b:
        return 0.0
    if use_semantic_groups:
        g_a = COMMAND_GROUPS.get(cmd_a)
        g_b = COMMAND_GROUPS.get(cmd_b)
        if g_a and g_b and g_a == g_b:
            # Comandos do mesmo grupo comportamental tem penalidade reduzida
            return round(mismatch_cost * 0.6, 2)
    return float(mismatch_cost)


def solve_sequence_alignment(
    expected: List[Any],
    executed: List[Any],
    gap_cost: float = 2.0,
    mismatch_cost: float = 3.0,
    use_semantic_groups: bool = False,
) -> Dict[str, Any]:
    """Resolve Alinhamento Global de Sequencias via PD iterativa (Needleman-Wunsch).

    Recorrencia:
        M[i][0] = i * gap_cost
        M[0][j] = j * gap_cost
        M[i][j] = min(
            M[i-1][j-1] + alpha(expected[i], executed[j]),
            M[i-1][j]   + gap_cost,
            M[i][j-1]   + gap_cost
        )
    """
    t0 = time.perf_counter()
    metrics = ExecutionMetrics()

    if gap_cost < 0 or mismatch_cost < 0:
        raise ValueError("As penalidades de gap e substituicao nao podem ser negativas.")

    seq_exp = _normalize_commands(expected)
    seq_exe = _normalize_commands(executed)
    m, n = len(seq_exp), len(seq_exe)

    dp: List[List[float]] = [[0.0] * (n + 1) for _ in range(m + 1)]
    move: List[List[str]] = [[""] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        dp[i][0] = round(i * gap_cost, 2)
        move[i][0] = "up"
    for j in range(1, n + 1):
        dp[0][j] = round(j * gap_cost, 2)
        move[0][j] = "left"

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            sub_c = _substitution_cost(seq_exp[i - 1], seq_exe[j - 1], mismatch_cost, use_semantic_groups)
            diag = round(dp[i - 1][j - 1] + sub_c, 2)
            up = round(dp[i - 1][j] + gap_cost, 2)
            left = round(dp[i][j - 1] + gap_cost, 2)
            metrics.comparisons += 2
            metrics.subproblems_evaluated += 1

            if diag <= up and diag <= left:
                dp[i][j] = diag
                move[i][j] = "diag"
            elif up <= left:
                dp[i][j] = up
                move[i][j] = "up"
            else:
                dp[i][j] = left
                move[i][j] = "left"

    # Reconstrucao (traceback)
    aligned: List[Dict[str, Any]] = []
    traceback_cells: List[Tuple[int, int]] = [(m, n)]
    i, j = m, n
    while i > 0 or j > 0:
        direction = move[i][j]
        if direction == "diag":
            exp_cmd = seq_exp[i - 1]
            exe_cmd = seq_exe[j - 1]
            step_cost = _substitution_cost(exp_cmd, exe_cmd, mismatch_cost, use_semantic_groups)
            status = "match" if exp_cmd == exe_cmd else "mismatch"
            aligned.append(
                {
                    "expected": exp_cmd,
                    "executed": exe_cmd,
                    "status": status,
                    "cost": int(step_cost) if float(step_cost).is_integer() else step_cost,
                    "cell": [i, j],
                }
            )
            i -= 1
            j -= 1
        elif direction == "up":
            aligned.append(
                {
                    "expected": seq_exp[i - 1],
                    "executed": None,
                    "status": "omitted",
                    "cost": int(gap_cost) if float(gap_cost).is_integer() else gap_cost,
                    "cell": [i, j],
                }
            )
            i -= 1
        else:
            aligned.append(
                {
                    "expected": None,
                    "executed": seq_exe[j - 1],
                    "status": "extra",
                    "cost": int(gap_cost) if float(gap_cost).is_integer() else gap_cost,
                    "cell": [i, j],
                }
            )
            j -= 1
        traceback_cells.append((i, j))

    aligned.reverse()
    traceback_cells.reverse()

    diagnostics = _analyze_alignment_diagnostics(aligned, seq_exp, seq_exe)

    total_cost = dp[m][n]
    if float(total_cost).is_integer():
        total_cost = int(total_cost)
    else:
        total_cost = round(total_cost, 2)

    metrics.memory_states = (m + 1) * (n + 1)
    metrics.elapsed_ms = (time.perf_counter() - t0) * 1000.0

    matrix_serialized = [
        [int(v) if float(v).is_integer() else round(v, 2) for v in row]
        for row in dp
    ]

    return {
        "method": "iterative",
        "expected": seq_exp,
        "executed": seq_exe,
        "gap_cost": gap_cost,
        "mismatch_cost": mismatch_cost,
        "use_semantic_groups": use_semantic_groups,
        "total_cost": total_cost,
        "aligned": aligned,
        "diagnostics": diagnostics,
        "matrix": matrix_serialized if (m <= 25 and n <= 25) else None,
        "traceback_cells": [[r, c] for r, c in traceback_cells],
        "metrics": metrics.to_dict(),
    }


def _analyze_alignment_diagnostics(
    aligned: List[Dict[str, Any]],
    seq_exp: List[str],
    seq_exe: List[str],
) -> Dict[str, Any]:
    """Identifica comandos corretos, omitidos, extras, substituidos e fora de ordem."""
    out_of_order_indices = set()
    out_of_order_events: List[Dict[str, Any]] = []

    # 1. Detecta inversoes adjacentes (ex: esperado [A, B], executado [B, A])
    for idx in range(len(aligned) - 1):
        cur = aligned[idx]
        nxt = aligned[idx + 1]
        if (
            cur["status"] == "mismatch"
            and nxt["status"] == "mismatch"
            and cur["expected"] == nxt["executed"]
            and cur["executed"] == nxt["expected"]
        ):
            cur["status"] = "out_of_order"
            nxt["status"] = "out_of_order"
            out_of_order_indices.add(idx)
            out_of_order_indices.add(idx + 1)
            out_of_order_events.append(
                {
                    "type": "swap",
                    "commands": [cur["expected"], nxt["expected"]],
                    "positions": [idx + 1, idx + 2],
                    "message": f"Comandos '{cur['expected']}' e '{nxt['expected']}' foram invertidos.",
                }
            )

    # 2. Detecta comandos deslocados (aparece como omitido em um ponto e extra em outro)
    omitted_positions: Dict[str, List[int]] = {}
    extra_positions: Dict[str, List[int]] = {}
    for idx, step in enumerate(aligned):
        if step["status"] == "omitted" and step["expected"]:
            omitted_positions.setdefault(step["expected"], []).append(idx)
        elif step["status"] == "extra" and step["executed"]:
            extra_positions.setdefault(step["executed"], []).append(idx)

    for cmd, om_idxs in omitted_positions.items():
        ex_idxs = extra_positions.get(cmd, [])
        pairs = min(len(om_idxs), len(ex_idxs))
        for k in range(pairs):
            o_i = om_idxs[k]
            e_i = ex_idxs[k]
            aligned[o_i]["status"] = "out_of_order"
            aligned[e_i]["status"] = "out_of_order"
            aligned[o_i]["note"] = f"Executado fora de ordem na etapa {e_i + 1}"
            aligned[e_i]["note"] = f"Esperado originalmente na etapa {o_i + 1}"
            out_of_order_indices.add(o_i)
            out_of_order_indices.add(e_i)
            out_of_order_events.append(
                {
                    "type": "displaced",
                    "commands": [cmd],
                    "positions": [o_i + 1, e_i + 1],
                    "message": f"Comando '{cmd}' executado fora de ordem (etapa {e_i + 1} em vez de {o_i + 1}).",
                }
            )

    # 3. Adiciona feedback legivel para cada passo da animacao
    for idx, step in enumerate(aligned):
        st = step["status"]
        if st == "match":
            step["feedback"] = f"Executou '{step['expected']}' corretamente."
        elif st == "omitted":
            step["feedback"] = f"Omitiu o comando esperado '{step['expected']}'."
        elif st == "extra":
            step["feedback"] = f"Executou comando extra nao solicitado: '{step['executed']}'."
        elif st == "out_of_order":
            step["feedback"] = step.get("note") or (
                f"Fora de ordem: esperado '{step['expected']}', executou '{step['executed']}'."
            )
        else:
            step["feedback"] = f"Substituiu '{step['expected']}' por '{step['executed']}'."

    matches = [s for s in aligned if s["status"] == "match"]
    omitted = [s["expected"] for s in aligned if s["status"] == "omitted"]
    extras = [s["executed"] for s in aligned if s["status"] == "extra"]
    mismatches = [s for s in aligned if s["status"] == "mismatch"]
    out_of_order = [s for s in aligned if s["status"] == "out_of_order"]

    denom = max(len(seq_exp), len(seq_exe), 1)
    accuracy_pct = round((len(matches) / denom) * 100.0, 1)

    return {
        "matches_count": len(matches),
        "omitted_count": len(omitted),
        "extra_count": len(extras),
        "mismatch_count": len(mismatches),
        "out_of_order_count": len(out_of_order),
        "omitted_commands": omitted,
        "extra_commands": extras,
        "out_of_order_events": out_of_order_events,
        "accuracy_pct": accuracy_pct,
    }
