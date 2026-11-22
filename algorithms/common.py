"""Utilitarios comuns de medicao, validacao e formatacao para os algoritmos de PD."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Tuple


@dataclass
class ExecutionMetrics:
    """Metricas coletadas durante a execucao de um algoritmo."""

    elapsed_ms: float = 0.0
    comparisons: int = 0
    subproblems_evaluated: int = 0
    cache_hits: int = 0
    max_recursion_depth: int = 0
    memory_states: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "elapsed_ms": round(self.elapsed_ms, 4),
            "comparisons": self.comparisons,
            "subproblems_evaluated": self.subproblems_evaluated,
            "cache_hits": self.cache_hits,
            "max_recursion_depth": self.max_recursion_depth,
            "memory_states": self.memory_states,
        }
        if self.extra:
            data.update(self.extra)
        return data


def measure_execution(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Tuple[Any, float]:
    """Executa uma funcao e retorna (resultado, tempo_em_ms)."""
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return result, elapsed_ms


def format_minutes_to_clock(minutes: int) -> str:
    """Converte minutos desde 00:00 para formato HH:MM."""
    hours = (minutes // 60) % 24
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def parse_clock_to_minutes(value: Any) -> int:
    """Aceita inteiro (minutos) ou string 'HH:MM' e retorna minutos inteiros."""
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if ":" in text:
            parts = text.split(":", 1)
            return int(parts[0]) * 60 + int(parts[1])
        return int(float(text))
    raise ValueError(f"Horario invalido: {value!r}")
