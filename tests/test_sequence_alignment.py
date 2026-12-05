"""Testes unitarios para Alinhamento de Sequencia de comandos caninos."""

from __future__ import annotations

import pytest

from algorithms.sequence_alignment import solve_sequence_alignment


def test_identical_sequences_have_zero_cost():
    cmds = ["sentar", "ficar", "deitar", "vir"]
    res = solve_sequence_alignment(cmds, cmds)
    assert res["total_cost"] == 0
    assert res["diagnostics"]["accuracy_pct"] == 100.0
    assert res["diagnostics"]["omitted_count"] == 0
    assert res["diagnostics"]["out_of_order_count"] == 0


def test_empty_sequences():
    res = solve_sequence_alignment([], [])
    assert res["total_cost"] == 0
    assert res["aligned"] == []

    res_omitted = solve_sequence_alignment(["sentar", "ficar"], [], gap_cost=2)
    assert res_omitted["total_cost"] == 4
    assert res_omitted["diagnostics"]["omitted_commands"] == ["sentar", "ficar"]


def test_detects_omitted_and_swapped_out_of_order():
    expected = ["sentar", "ficar", "deitar", "vir", "dar_pata", "girar", "sentar"]
    executed = ["sentar", "deitar", "vir", "girar", "dar_pata", "sentar"]
    res = solve_sequence_alignment(expected, executed, gap_cost=2, mismatch_cost=3)
    diag = res["diagnostics"]

    assert "ficar" in diag["omitted_commands"]
    assert diag["out_of_order_count"] >= 2
    assert len(diag["out_of_order_events"]) >= 1
    assert res["total_cost"] == sum(step["cost"] for step in res["aligned"])


def test_detects_displaced_out_of_order_command():
    expected = ["sentar", "ficar", "deitar", "vir"]
    executed = ["ficar", "deitar", "vir", "sentar"]
    res = solve_sequence_alignment(expected, executed, gap_cost=2, mismatch_cost=3)
    diag = res["diagnostics"]

    assert diag["out_of_order_count"] == 2
    assert any(ev["type"] == "displaced" and "sentar" in ev["commands"] for ev in diag["out_of_order_events"])
    assert res["total_cost"] == 4


def test_semantic_group_penalty_reduces_posture_mismatch_cost():
    expected = ["sentar"]
    executed = ["deitar"]
    strict_res = solve_sequence_alignment(expected, executed, gap_cost=2, mismatch_cost=3, use_semantic_groups=False)
    semantic_res = solve_sequence_alignment(expected, executed, gap_cost=2, mismatch_cost=3, use_semantic_groups=True)
    assert strict_res["total_cost"] == 3
    assert semantic_res["total_cost"] == 1.8


def test_invalid_penalties_raise_value_error():
    with pytest.raises(ValueError):
        solve_sequence_alignment(["sentar"], ["sentar"], gap_cost=-1)
    with pytest.raises(ValueError):
        solve_sequence_alignment(["sentar"], ["sentar"], mismatch_cost=-2)


def _recursive_oracle_alignment(seq_a, seq_b, gap=2.0, mismatch=3.0):
    """Oraculo recursivo puro (sem iteracao) para instancias pequenas de alinhamento."""
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def rec(i, j):
        if i == 0:
            return j * gap
        if j == 0:
            return i * gap
        sub = 0.0 if seq_a[i - 1] == seq_b[j - 1] else mismatch
        return min(rec(i - 1, j - 1) + sub, rec(i - 1, j) + gap, rec(i, j - 1) + gap)

    return rec(len(seq_a), len(seq_b))


@pytest.mark.parametrize("seed", [5, 17, 33, 64, 91])
def test_alignment_matches_independent_oracle_and_symmetry(seed):
    from scripts.generate_data import generate_command_session

    sess = generate_command_session(length=8, seed=seed)
    exp, exe = sess["expected"], sess["executed"]

    expected_cost = _recursive_oracle_alignment(exp, exe, gap=2.0, mismatch=3.0)
    res_ab = solve_sequence_alignment(exp, exe, gap_cost=2.0, mismatch_cost=3.0)
    res_ba = solve_sequence_alignment(exe, exp, gap_cost=2.0, mismatch_cost=3.0)

    assert res_ab["total_cost"] == expected_cost
    assert res_ba["total_cost"] == expected_cost
    assert sum(step["cost"] for step in res_ab["aligned"]) == expected_cost


def test_large_sequence_alignment_omits_matrix_and_preserves_invariants():
    from scripts.generate_data import generate_command_session

    sess = generate_command_session(length=45, seed=123)
    res = solve_sequence_alignment(sess["expected"], sess["executed"], gap_cost=2.0, mismatch_cost=3.0)
    assert res["matrix"] is None
    assert sum(step["cost"] for step in res["aligned"]) == res["total_cost"]
    reconstructed_exp = [s["expected"] for s in res["aligned"] if s["expected"] is not None]
    reconstructed_exe = [s["executed"] for s in res["aligned"] if s["executed"] is not None]
    assert reconstructed_exp == res["expected"]
    assert reconstructed_exe == res["executed"]
