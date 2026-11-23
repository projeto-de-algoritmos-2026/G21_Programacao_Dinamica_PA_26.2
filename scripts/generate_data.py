"""Gerador deterministico de instancias de treinamento e passeio para o PetQuest."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List

ACTIVITY_NAMES = [
    "Caminhada Matinal",
    "Treino de Obediencia",
    "Circuito de Agilidade",
    "Sessao de Faro",
    "Socializacao Guiada",
    "Treino de Clicker",
    "Controle de Impulso",
    "Busca com Obstaculos",
    "Pausa de Hidratacao",
    "Enriquecimento Cognitivo",
    "Revisao de Chamado",
    "Alongamento e Calma",
]

ACTIVITY_CATEGORIES = ["Passeio", "Obediencia", "Agilidade", "Cognitivo", "Socializacao", "Cuidado"]

EXERCISE_BASE = [
    "Sentar",
    "Foco Visual",
    "Dar a Pata",
    "Deitar",
    "Ficar 30s",
    "Andar Junto",
    "Tunel",
    "Slalom",
    "Rampa",
    "Salto Controlado",
    "Faro em Caixa",
    "Chamado a Distancia",
    "Permanencia com Distracao",
    "Circuito Livre",
]

EQUIPMENT_BASE = [
    ("Garrafa de Agua", "Hidratacao"),
    ("Clicker", "Treino"),
    ("Pote de Petiscos", "Nutricao"),
    ("Bola Resistente", "Brinquedo"),
    ("Guia Longa", "Seguranca"),
    ("Saquinhos Higienicos", "Higiene"),
    ("Mordedor de Corda", "Brinquedo"),
    ("Frisbee Flexivel", "Brinquedo"),
    ("Toalha Compacta", "Cuidado"),
    ("Kit Primeiros Socorros", "Seguranca"),
    ("Apito Treino", "Treino"),
    ("Tapete Portatil", "Conforto"),
    ("Botinhas Protetoras", "Protecao"),
    ("Lanterna Coleira", "Seguranca"),
]

COMMANDS = ["sentar", "ficar", "deitar", "vir", "dar_pata", "girar", "junto", "buscar", "pular", "rolar"]


def generate_activities(n: int = 12, seed: int = 42) -> List[Dict[str, Any]]:
    """Gera n atividades de treinamento com horarios e prioridades."""
    rng = random.Random(seed)
    activities: List[Dict[str, Any]] = []
    for i in range(n):
        start = rng.randrange(420, 960, 15)  # 07:00 ate 16:00
        duration = rng.choice([30, 45, 60, 75, 90, 120])
        end = start + duration
        weight = rng.randint(10, 65)
        name = f"{ACTIVITY_NAMES[i % len(ACTIVITY_NAMES)]} #{i + 1}"
        activities.append(
            {
                "id": f"gen-act-{i + 1}",
                "name": name,
                "start": start,
                "end": end,
                "weight": weight,
                "category": rng.choice(ACTIVITY_CATEGORIES),
            }
        )
    return activities


def generate_exercises(n: int = 14, seed: int = 42) -> List[Dict[str, Any]]:
    """Gera uma sequencia de n exercicios com dificuldades variadas."""
    rng = random.Random(seed)
    exercises: List[Dict[str, Any]] = []
    for i in range(n):
        base = EXERCISE_BASE[i % len(EXERCISE_BASE)]
        trend = int((i / max(1, n - 1)) * 45)
        difficulty = max(5, min(100, trend + rng.randint(5, 55)))
        exercises.append(
            {
                "id": f"gen-ex-{i + 1}",
                "name": f"{base} {i + 1}",
                "difficulty": difficulty,
                "category": rng.choice(["Base", "Foco", "Controle", "Agilidade", "Avancado"]),
            }
        )
    return exercises


def generate_equipment(n: int = 12, seed: int = 42) -> Dict[str, Any]:
    """Gera itens para a bolsa de passeio e capacidade proporcional."""
    rng = random.Random(seed)
    items: List[Dict[str, Any]] = []
    total_weight = 0
    for i in range(n):
        base_name, category = EQUIPMENT_BASE[i % len(EQUIPMENT_BASE)]
        weight = rng.randrange(50, 450, 10)
        value = rng.randint(15, 75)
        total_weight += weight
        items.append(
            {
                "id": f"gen-eq-{i + 1}",
                "name": f"{base_name} {i + 1}" if i >= len(EQUIPMENT_BASE) else base_name,
                "weight": weight,
                "value": value,
                "category": category,
            }
        )
    capacity = max(200, int((total_weight * 0.45) // 10 * 10))
    return {"capacity_g": capacity, "items": items}


def generate_stamps_case(target: int = 84, seed: int = 42) -> Dict[str, Any]:
    """Gera um conjunto de porcoes padronizadas e uma meta de peso."""
    rng = random.Random(seed)
    sizes = sorted(set([5, 10] + [rng.randrange(15, 55, 5) for _ in range(4)]))
    portions = [{"name": f"Porcao {s}g", "size": s} for s in sizes]
    return {"target": target, "unit": "g", "portions": portions}


def generate_command_session(length: int = 10, seed: int = 42) -> Dict[str, Any]:
    """Gera sequencias esperada e executada com omissoes, trocas e substituicoes."""
    rng = random.Random(seed)
    expected = [rng.choice(COMMANDS) for _ in range(length)]
    executed: List[str] = []
    i = 0
    while i < len(expected):
        roll = rng.random()
        if roll < 0.14:
            # Omissao
            i += 1
            continue
        if roll < 0.26 and i + 1 < len(expected) and expected[i] != expected[i + 1]:
            # Execucao fora de ordem (transposicao)
            executed.append(expected[i + 1])
            executed.append(expected[i])
            i += 2
            continue
        if roll < 0.36:
            # Substituicao
            alternatives = [c for c in COMMANDS if c != expected[i]]
            executed.append(rng.choice(alternatives))
            i += 1
            continue
        executed.append(expected[i])
        if roll > 0.90:
            # Comando extra espontaneo
            executed.append(rng.choice(COMMANDS))
        i += 1
    if not executed:
        executed = [expected[0]]
    return {"expected": expected, "executed": executed}


def generate_park_graph(
    num_nodes: int = 8,
    seed: int = 42,
    allow_negative: bool = True,
    force_negative_cycle: bool = False,
) -> Dict[str, Any]:
    """Gera uma rede direcionada de caminhos de parque em camadas (sem ciclos negativos por padrao)."""
    rng = random.Random(seed)
    num_nodes = max(4, num_nodes)
    nodes: List[Dict[str, Any]] = []
    labels = [
        "Portao",
        "Gramado",
        "Bebedouro",
        "Agilidade",
        "Bosque",
        "Lago",
        "Ponte",
        "Mirante",
        "Clareira",
        "Trilha Sul",
        "Deck",
        "Quiosque",
    ]
    for i in range(num_nodes):
        if i == 0:
            x, y, kind = 85, 230, "entrada"
        elif i == num_nodes - 1:
            x, y, kind = 715, 230, "destino"
        else:
            col = (i - 1) // 2
            cols = max(1, math.ceil((num_nodes - 2) / 2))
            x = int(190 + (col / max(1, cols - 1)) * 410) if cols > 1 else 400
            y = 115 + ((i - 1) % 2) * 230 + rng.randint(-20, 20)
            kind = rng.choice(["passeio", "treino", "recuperacao", "agilidade"])
        nodes.append(
            {
                "id": f"n{i}",
                "label": f"{labels[i % len(labels)]} {i + 1}" if i >= len(labels) else labels[i],
                "kind": kind,
                "x": x,
                "y": y,
            }
        )

    edges: List[Dict[str, Any]] = []
    seen = set()
    # Garante conectividade direta para frente (DAG -> sem ciclo negativo)
    for i in range(num_nodes - 1):
        targets = [i + 1]
        if i + 2 < num_nodes:
            targets.append(i + 2)
        if i + 3 < num_nodes and rng.random() < 0.55:
            targets.append(i + 3)
        for t in targets:
            if (i, t) in seen:
                continue
            seen.add((i, t))
            if allow_negative and i > 0 and t < num_nodes - 1 and rng.random() < 0.25:
                weight = rng.randint(-3, -1)
                note = "Trecho sombreado com hidratacao (recuperacao)"
            else:
                weight = rng.randint(2, 9)
                note = "Trilha de parque"
            edges.append(
                {
                    "from": f"n{i}",
                    "to": f"n{t}",
                    "weight": weight,
                    "distance_m": rng.randrange(120, 380, 10),
                    "note": note,
                }
            )

    if force_negative_cycle and num_nodes >= 4:
        edges.append(
            {
                "from": "n2",
                "to": "n1",
                "weight": -12,
                "distance_m": 150,
                "note": "Atalho inconsistente (cria ciclo negativo)",
            }
        )

    return {
        "id": f"park-gen-{seed}",
        "name": f"Parque Gerado ({num_nodes} pontos, seed={seed})",
        "description": "Rede de trilhas gerada de forma deterministica para experimentos.",
        "default_source": "n0",
        "default_target": f"n{num_nodes - 1}",
        "nodes": nodes,
        "edges": edges,
    }


def export_benchmark_fixtures(output_dir: Path | None = None) -> Path:
    """Exporta um pacote de cenarios reproduziveis em data/benchmark_presets.json."""
    target_dir = output_dir or (Path(__file__).resolve().parent.parent / "data")
    target_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "seed": 42,
        "activities_25": generate_activities(25, seed=42),
        "exercises_30": generate_exercises(30, seed=42),
        "equipment_20": generate_equipment(20, seed=42),
        "stamps_120": generate_stamps_case(120, seed=42),
        "commands_20": generate_command_session(20, seed=42),
        "park_12": generate_park_graph(12, seed=42, allow_negative=True),
    }
    out_file = target_dir / "benchmark_presets.json"
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_file


if __name__ == "__main__":
    path = export_benchmark_fixtures()
    print(f"Fixtures de benchmark geradas em: {path}")
