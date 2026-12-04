/* Gerenciamento CRUD de Caes e Progresso — PetQuest */

let petsCache = [];

async function loadPets() {
  try {
    const data = await apiRequest("/api/pets");
    petsCache = data.pets || [];
    document.getElementById("petCount").textContent = String(petsCache.length);
    renderPetsGrid();
  } catch (err) {
    showToast(`Erro ao carregar cães: ${err.message}`);
  }
}

function renderPetsGrid() {
  const grid = document.getElementById("petsGrid");
  if (!petsCache.length) {
    grid.innerHTML = `<p class="card-subtitle">Nenhum cão cadastrado ainda.</p>`;
    return;
  }
  grid.innerHTML = petsCache
    .map((pet) => {
      const prog = pet.progress || { sessions_completed: 0, obedience_score: 70, streak_days: 0, mastered_commands: [] };
      const cmds = (prog.mastered_commands || []).map((c) => `<span class="pill pill-gray">${escapeHtml(formatCommand(c))}</span>`).join("");
      return `<div class="pet-card">
        <div class="row-wrap" style="justify-content:space-between;">
          <div class="row-wrap">
            <span style="font-size:1.8rem;">${escapeHtml(pet.avatar || "🐶")}</span>
            <div>
              <strong>${escapeHtml(pet.name)}</strong>
              <div class="card-subtitle">${escapeHtml(pet.breed)} · ${pet.age_years}a · ${pet.weight_kg}kg</div>
            </div>
          </div>
          <span class="pill pill-green">${prog.obedience_score}%</span>
        </div>
        <div class="meter-track"><div class="meter-fill" style="width:${prog.obedience_score}%;"></div></div>
        <div style="font-size:0.82rem; color:var(--text-muted);">
          Bolsa: <strong>${pet.bag_capacity_g}g</strong> · Petiscos: <strong>${pet.daily_treat_goal_g}g</strong> · Sessões: <strong>${prog.sessions_completed}</strong> (${prog.streak_days}d)
        </div>
        ${pet.notes ? `<div style="font-size:0.82rem;">${escapeHtml(pet.notes)}</div>` : ""}
        <div class="row-wrap">${cmds}</div>
        <div class="row-wrap" style="margin-top:auto; padding-top:6px;">
          <button class="btn btn-secondary btn-sm" type="button" onclick="editPet('${pet.id}')">✏️ Editar</button>
          <button class="btn btn-primary btn-sm" type="button" onclick="quickSession('${pet.id}')">➕ Sessão</button>
          <button class="btn btn-danger btn-sm" type="button" onclick="removePet('${pet.id}', '${escapeHtml(pet.name)}')">🗑️ Excluir</button>
        </div>
      </div>`;
    })
    .join("");
}

function resetForm() {
  document.getElementById("petForm").reset();
  document.getElementById("petId").value = "";
  document.getElementById("petFormTitle").textContent = "Cadastrar Novo Cão";
  document.getElementById("btnSavePet").textContent = "💾 Salvar Cão";
  document.getElementById("btnResetPetForm").style.display = "none";
}

window.editPet = function (petId) {
  const pet = petsCache.find((p) => p.id === petId);
  if (!pet) return;
  document.getElementById("petId").value = pet.id;
  document.getElementById("petName").value = pet.name;
  document.getElementById("petBreed").value = pet.breed;
  document.getElementById("petAge").value = pet.age_years;
  document.getElementById("petWeight").value = pet.weight_kg;
  document.getElementById("petEnergy").value = pet.energy_level;
  document.getElementById("petBag").value = pet.bag_capacity_g;
  document.getElementById("petTreat").value = pet.daily_treat_goal_g;
  document.getElementById("petPark").value = pet.favorite_park || "park-cidade";
  document.getElementById("petAvatar").value = pet.avatar || "🐶";
  document.getElementById("petNotes").value = pet.notes || "";
  document.getElementById("petFormTitle").textContent = `Editando: ${pet.name}`;
  document.getElementById("btnSavePet").textContent = "💾 Atualizar Cão";
  document.getElementById("btnResetPetForm").style.display = "inline-flex";
  window.scrollTo({ top: 0, behavior: "smooth" });
};

window.quickSession = async function (petId) {
  try {
    const res = await apiRequest(`/api/pets/${petId}/session`, {
      method: "POST",
      body: JSON.stringify({ accuracy_pct: 92 }),
    });
    showToast(`Sessão registrada para ${res.pet.name}!`);
    loadPets();
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
};

window.removePet = async function (petId, name) {
  if (!confirm(`Deseja realmente excluir ${name}?`)) return;
  try {
    await apiRequest(`/api/pets/${petId}`, { method: "DELETE" });
    showToast(`${name} removido.`);
    if (document.getElementById("petId").value === petId) resetForm();
    loadPets();
  } catch (err) {
    showToast(`Erro ao excluir: ${err.message}`);
  }
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btnResetPetForm").addEventListener("click", resetForm);
  document.getElementById("petForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("petId").value;
    const payload = {
      name: document.getElementById("petName").value.trim(),
      breed: document.getElementById("petBreed").value.trim() || "SRD",
      age_years: Number(document.getElementById("petAge").value),
      weight_kg: Number(document.getElementById("petWeight").value),
      energy_level: document.getElementById("petEnergy").value,
      bag_capacity_g: Number(document.getElementById("petBag").value),
      daily_treat_goal_g: Number(document.getElementById("petTreat").value),
      favorite_park: document.getElementById("petPark").value,
      avatar: document.getElementById("petAvatar").value,
      notes: document.getElementById("petNotes").value.trim(),
    };
    try {
      if (id) {
        await apiRequest(`/api/pets/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        showToast("Cadastro atualizado!");
      } else {
        await apiRequest("/api/pets", { method: "POST", body: JSON.stringify(payload) });
        showToast("Novo cão cadastrado!");
      }
      resetForm();
      loadPets();
    } catch (err) {
      showToast(`Erro: ${err.message}`);
    }
  });
  loadPets();
});
