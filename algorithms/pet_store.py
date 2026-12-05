"""Camada de leitura e persistencia JSON para caes e presets do PetQuest."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class PetStore:
    """Gerencia os arquivos JSON de caes, atividades, exercicios, equipamentos, porcoes, comandos e parques."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DATA_DIR

    def _read_json(self, filename: str, default: Any) -> Any:
        path = self.data_dir / filename
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_json(self, filename: str, payload: Any) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_dir / filename
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- Caes (CRUD completo) ----

    def list_pets(self) -> List[Dict[str, Any]]:
        return self._read_json("pets.json", [])

    def get_pet(self, pet_id: str) -> Optional[Dict[str, Any]]:
        for pet in self.list_pets():
            if pet.get("id") == pet_id:
                return pet
        return None

    def create_pet(self, data: Dict[str, Any]) -> Dict[str, Any]:
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValueError("O nome do cao e obrigatorio.")

        pets = self.list_pets()
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "pet"
        base_id = f"pet-{slug}"
        pet_id = base_id
        existing_ids = {p["id"] for p in pets}
        counter = 2
        while pet_id in existing_ids:
            pet_id = f"{base_id}-{counter}"
            counter += 1

        new_pet: Dict[str, Any] = {
            "id": pet_id,
            "name": name,
            "breed": str(data.get("breed", "SRD")).strip() or "SRD",
            "age_years": max(0, int(data.get("age_years", 1))),
            "weight_kg": max(1.0, float(data.get("weight_kg", 10.0))),
            "energy_level": str(data.get("energy_level", "Moderado")).strip() or "Moderado",
            "bag_capacity_g": max(100, int(data.get("bag_capacity_g", 1200))),
            "daily_treat_goal_g": max(10, int(data.get("daily_treat_goal_g", 60))),
            "avatar": str(data.get("avatar", "🐶")).strip() or "🐶",
            "favorite_park": str(data.get("favorite_park", "park-cidade")).strip() or "park-cidade",
            "progress": {
                "sessions_completed": max(0, int(data.get("sessions_completed", 0))),
                "obedience_score": max(0, min(100, int(data.get("obedience_score", 70)))),
                "streak_days": max(0, int(data.get("streak_days", 1))),
                "mastered_commands": list(data.get("mastered_commands", ["sentar"])),
            },
            "training_history": list(data.get("training_history", [])),
            "notes": str(data.get("notes", "")).strip(),
        }
        pets.append(new_pet)
        self._write_json("pets.json", pets)
        return new_pet

    def update_pet(self, pet_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        pets = self.list_pets()
        for idx, pet in enumerate(pets):
            if pet.get("id") != pet_id:
                continue
            name = str(data.get("name", pet["name"])).strip()
            if not name:
                raise ValueError("O nome do cao nao pode ficar vazio.")
            progress = dict(pet.get("progress", {}))
            if "sessions_completed" in data:
                progress["sessions_completed"] = max(0, int(data["sessions_completed"]))
            if "obedience_score" in data:
                progress["obedience_score"] = max(0, min(100, int(data["obedience_score"])))
            if "streak_days" in data:
                progress["streak_days"] = max(0, int(data["streak_days"]))
            if "mastered_commands" in data and isinstance(data["mastered_commands"], list):
                progress["mastered_commands"] = [str(c).strip() for c in data["mastered_commands"] if str(c).strip()]

            updated = {
                **pet,
                "name": name,
                "breed": str(data.get("breed", pet["breed"])).strip() or pet["breed"],
                "age_years": max(0, int(data.get("age_years", pet["age_years"]))),
                "weight_kg": max(1.0, float(data.get("weight_kg", pet["weight_kg"]))),
                "energy_level": str(data.get("energy_level", pet["energy_level"])).strip() or pet["energy_level"],
                "bag_capacity_g": max(100, int(data.get("bag_capacity_g", pet["bag_capacity_g"]))),
                "daily_treat_goal_g": max(10, int(data.get("daily_treat_goal_g", pet["daily_treat_goal_g"]))),
                "avatar": str(data.get("avatar", pet.get("avatar", "🐶"))).strip() or "🐶",
                "favorite_park": str(data.get("favorite_park", pet.get("favorite_park", "park-cidade"))).strip(),
                "progress": progress,
                "training_history": list(data["training_history"]) if "training_history" in data and isinstance(data["training_history"], list) else list(pet.get("training_history", [])),
                "notes": str(data.get("notes", pet.get("notes", ""))).strip(),
            }
            pets[idx] = updated
            self._write_json("pets.json", pets)
            return updated
        return None

    def delete_pet(self, pet_id: str) -> bool:
        pets = self.list_pets()
        filtered = [p for p in pets if p.get("id") != pet_id]
        if len(filtered) == len(pets):
            return False
        self._write_json("pets.json", filtered)
        return True

    def record_training_session(
        self,
        pet_id: str,
        accuracy_pct: float,
        alignment_cost: float = 0.0,
        omitted_count: int = 0,
        out_of_order_count: int = 0,
        session_date: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Atualiza o progresso e o historico evolutivo do cao apos concluir uma sessao."""
        pet = self.get_pet(pet_id)
        if not pet:
            return None
        prog = pet.get("progress", {})
        sessions = int(prog.get("sessions_completed", 0)) + 1
        old_score = float(prog.get("obedience_score", 75))
        clamped_acc = max(0.0, min(100.0, round(float(accuracy_pct), 1)))
        new_score = int(round((old_score * 0.7) + (clamped_acc * 0.3)))
        streak = int(prog.get("streak_days", 0)) + 1

        history = list(pet.get("training_history", []))
        history.append(
            {
                "date": session_date or date.today().isoformat(),
                "accuracy_pct": clamped_acc,
                "alignment_cost": int(alignment_cost) if float(alignment_cost).is_integer() else round(float(alignment_cost), 2),
                "omitted_count": max(0, int(omitted_count)),
                "out_of_order_count": max(0, int(out_of_order_count)),
            }
        )
        # Mantem as ultimas 20 sessoes registradas por cao
        if len(history) > 20:
            history = history[-20:]

        return self.update_pet(
            pet_id,
            {
                "sessions_completed": sessions,
                "obedience_score": new_score,
                "streak_days": streak,
                "training_history": history,
            },
        )

    # ---- Presets dos 6 algoritmos ----

    def get_activity_presets(self) -> List[Dict[str, Any]]:
        return self._read_json("activities.json", {"presets": []}).get("presets", [])

    def get_exercise_presets(self) -> List[Dict[str, Any]]:
        return self._read_json("exercises.json", {"presets": []}).get("presets", [])

    def get_equipment_presets(self) -> List[Dict[str, Any]]:
        return self._read_json("equipment.json", {"presets": []}).get("presets", [])

    def get_portion_presets(self) -> List[Dict[str, Any]]:
        return self._read_json("portions.json", {"presets": []}).get("presets", [])

    def get_command_data(self) -> Dict[str, Any]:
        return self._read_json("command_sessions.json", {"command_catalog": [], "presets": []})

    def get_parks(self) -> List[Dict[str, Any]]:
        return self._read_json("parks.json", {"parks": []}).get("parks", [])

    def get_dashboard_summary(self) -> Dict[str, Any]:
        pets = self.list_pets()
        total_sessions = sum(int(p.get("progress", {}).get("sessions_completed", 0)) for p in pets)
        avg_obedience = (
            round(sum(int(p.get("progress", {}).get("obedience_score", 0)) for p in pets) / len(pets), 1)
            if pets
            else 0.0
        )
        return {
            "total_pets": len(pets),
            "total_sessions": total_sessions,
            "avg_obedience": avg_obedience,
            "total_parks": len(self.get_parks()),
            "total_presets": (
                len(self.get_activity_presets())
                + len(self.get_exercise_presets())
                + len(self.get_equipment_presets())
                + len(self.get_portion_presets())
                + len(self.get_command_data().get("presets", []))
            ),
            "algorithms_count": 6,
            "implementations_count": 9,
        }
