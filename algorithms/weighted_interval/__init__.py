"""Modulo de Interval Scheduling com Peso (Iterativo e Recursivo)."""

from .solver import (
    solve_weighted_interval,
    solve_weighted_interval_greedy,
    solve_weighted_interval_iterative,
    solve_weighted_interval_recursive,
)

__all__ = [
    "solve_weighted_interval",
    "solve_weighted_interval_greedy",
    "solve_weighted_interval_iterative",
    "solve_weighted_interval_recursive",
]
