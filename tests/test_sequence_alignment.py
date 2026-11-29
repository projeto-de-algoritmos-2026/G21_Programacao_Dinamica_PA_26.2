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
