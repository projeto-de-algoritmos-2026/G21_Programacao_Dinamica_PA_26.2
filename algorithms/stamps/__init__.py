"""Modulo do Problema dos Selos (PD Iterativa para porcoes padronizadas)."""

from .solver import solve_stamps, solve_stamps_greedy, solve_stamps_iterative

__all__ = ["solve_stamps", "solve_stamps_greedy", "solve_stamps_iterative"]
