/* Laboratorio Interativo de Algoritmos de Programacao Dinamica — PetQuest */

const LabState = {
  presets: null,
  lastLis: null,
  lastAlign: null,
  lastBellman: null,
  currentPark: null,
  alignTimer: null,
  alignIdx: 0,
  bfTimer: null,
  bfPassIdx: 0,
};

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
  if (history.replaceState) {
    history.replaceState(null, "", `#${tabName}`);
  }
}

function formatMinToClock(mins) {
  const h = Math.floor(mins / 60) % 24;
  const m = mins % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

// ============================================================
// ABA 1: INTERVALOS COM PESO
// ============================================================

function activitiesToText(list) {
  return list
    .map((a) => `${a.name} | ${a.start_str || formatMinToClock(a.start)} | ${a.end_str || formatMinToClock(a.end)} | ${a.weight}`)
    .join("\n");
}

function parseActivitiesText(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      const parts = line.split("|").map((s) => s.trim());
      if (parts.length < 4) throw new Error(`Linha ${i + 1} inválida. Use: Nome | HH:MM | HH:MM | Peso`);
      return { id: `act-${i + 1}`, name: parts[0], start: parts[1], end: parts[2], weight: Number(parts[3]) };
    });
}

async function runWeightedInterval() {
  try {
    const activities = parseActivitiesText(document.getElementById("wiInput").value);
    const method = document.getElementById("wiMethod").value;
    const res = await apiRequest("/api/algorithms/weighted-interval", {
      method: "POST",
      body: JSON.stringify({ activities, method }),
    });
    renderWeightedOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function renderWeightedOutput(res) {
  const all = res.sorted_activities || [];
  const selIds = new Set((res.selected || []).map((a) => a.id));
  const minS = all.length ? Math.min(...all.map((a) => a.start)) : 480;
  const maxE = all.length ? Math.max(...all.map((a) => a.end)) : 960;
  const span = Math.max(1, maxE - minS);

  const greedy = res.greedy_baseline;
  const gainCallout =
    greedy && res.dp_gain_over_greedy > 0
      ? `<div class="callout callout-success"><strong>PD venceu o Guloso!</strong> A PD obteve <strong>${res.optimal_weight} pts</strong> contra <strong>${greedy.total_weight} pts</strong> do guloso (ganho de +${res.dp_gain_over_greedy} pts).</div>`
      : `<div class="callout">Solução ótima: <strong>${res.optimal_weight} pts</strong> (${res.selected.length} atividades selecionadas).</div>`;

  let compareRow = "";
  if (res.method === "both" && res.iterative && res.recursive) {
    compareRow = `
      <div class="grid-3">
        <div class="kpi-card">
          <span class="kpi-label">PD Iterativa (Bottom-Up)</span>
          <span class="kpi-value">${res.iterative.optimal_weight} pts</span>
          <span class="kpi-note">${res.iterative.metrics.elapsed_ms} ms · ${res.iterative.metrics.comparisons} comp.</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">PD Recursiva (Memoização)</span>
          <span class="kpi-value">${res.recursive.optimal_weight} pts</span>
          <span class="kpi-note">${res.recursive.metrics.elapsed_ms} ms · ${res.recursive.metrics.cache_hits} cache hits · prof. ${res.recursive.metrics.max_recursion_depth}</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Guloso (Menor Término)</span>
          <span class="kpi-value">${greedy ? greedy.total_weight : 0} pts</span>
          <span class="kpi-note">Equivalência It=Rec: ${res.equivalent ? "✅ Sim" : "❌ Não"}</span>
        </div>
      </div>`;
  }

  const ganttHtml = all
    .map((act, idx) => {
      const left = ((act.start - minS) / span) * 100;
      const width = Math.max(4, ((act.end - act.start) / span) * 100);
      const isSel = selIds.has(act.id);
      const pj = res.predecessors ? res.predecessors[idx + 1] : 0;
      return `<div class="gantt-row">
        <div class="gantt-label" title="${escapeHtml(act.name)}">#${idx + 1} ${escapeHtml(act.name)} <small>(p=${pj})</small></div>
        <div class="gantt-track">
          <div class="gantt-bar ${isSel ? "selected" : "rejected"}" style="left:${left}%;width:${width}%;">
            ${act.start_str}–${act.end_str}
          </div>
        </div>
        <span class="pill ${isSel ? "pill-green" : "pill-gray"}">${act.weight} pts</span>
      </div>`;
    })
    .join("");

  const stepsRows = (res.steps || [])
    .map(
      (s) => `<tr>
      <td><strong>j = ${s.j}</strong></td>
      <td>${escapeHtml(s.activity_name)}</td>
      <td>${s.weight}</td>
      <td>p(${s.j}) = ${s.p_j}</td>
      <td>${s.include_value}</td>
      <td>${s.exclude_value}</td>
      <td><strong>${s.dp_value}</strong></td>
      <td><span class="pill ${s.decision === "incluir" ? "pill-green" : "pill-gray"}">${s.decision}</span></td>
    </tr>`
    )
    .join("");

  document.getElementById("wiOutput").innerHTML = `
    ${gainCallout}
    ${compareRow}
    <div class="card">
      <h3 class="card-title" style="margin-bottom:12px;">Linha do Tempo das Atividades (Ordenadas por Término)</h3>
      <div class="gantt-list">${ganttHtml}</div>
    </div>
    <div class="card">
      <h3 class="card-title" style="margin-bottom:12px;">Tabela de Transições da PD — M[j] = max(wⱼ + M[p(j)], M[j−1])</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>j</th><th>Atividade</th><th>Peso</th><th>Predecessor</th><th>Incluir</th><th>Excluir</th><th>M[j]</th><th>Decisão</th></tr></thead>
          <tbody>${stepsRows}</tbody>
        </table>
      </div>
    </div>
  `;
}

// ============================================================
// ABA 2: LIS
// ============================================================

function exercisesToText(list) {
  return list.map((e) => `${e.name} | ${e.difficulty}`).join("\n");
}

function parseExercisesText(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      const parts = line.split("|").map((s) => s.trim());
      if (parts.length < 2) throw new Error(`Linha ${i + 1} inválida. Use: Nome | Dificuldade`);
      return { id: `ex-${i + 1}`, name: parts[0], difficulty: Number(parts[1]) };
    });
}

async function runLis() {
  try {
    const exercises = parseExercisesText(document.getElementById("lisInput").value);
    const strict = document.getElementById("lisStrict").value === "true";
    const res = await apiRequest("/api/algorithms/lis", {
      method: "POST",
      body: JSON.stringify({ exercises, strict, method: "both" }),
    });
    LabState.lastLis = res;
    renderLisOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function renderLisOutput(res) {
  const exs = res.exercises || [];
  const selSet = new Set(res.selected_indices || []);
  const maxD = Math.max(...exs.map((e) => e.difficulty), 100);

  const barsHtml = exs
    .map((e, idx) => {
      const h = Math.max(26, Math.round((e.difficulty / maxD) * 155));
      const isSel = selSet.has(idx);
      return `<div class="lis-col">
        <div class="lis-bar ${isSel ? "selected" : ""}" id="lis-bar-${idx}" style="height:${h}px;" title="${escapeHtml(e.name)} (dif: ${e.difficulty})">
          ${e.difficulty}
        </div>
        <span class="lis-name" title="${escapeHtml(e.name)}">${escapeHtml(e.name)}</span>
      </div>`;
    })
    .join("");

  const rowsHtml = (res.steps || [])
    .map((s) => {
      const inLis = selSet.has(s.index);
      return `<tr ${inLis ? 'style="background:#f0fdfa;"' : ""}>
        <td>#${s.index + 1}</td>
        <td><strong>${escapeHtml(s.exercise_name)}</strong></td>
        <td>${s.difficulty}</td>
        <td><strong>${s.dp_value}</strong></td>
        <td>${s.parent_name ? escapeHtml(s.parent_name) : "— (início)"}</td>
        <td><span class="pill ${inLis ? "pill-green" : "pill-gray"}">${inLis ? "Na LIS ótima" : "Fora"}</span></td>
      </tr>`;
    })
    .join("");

  const dpM = res.iterative_dp ? res.iterative_dp.metrics : res.metrics;
  const patM = res.iterative_patience ? res.iterative_patience.metrics : null;

  document.getElementById("lisOutput").innerHTML = `
    <div class="grid-3">
      <div class="kpi-card">
        <span class="kpi-label">Tamanho da LIS Ótima</span>
        <span class="kpi-value">${res.length} exercícios</span>
        <span class="kpi-note">Ganho de dificuldade: +${res.difficulty_gain} pts</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">PD Iterativa O(n²)</span>
        <span class="kpi-value">${dpM.elapsed_ms} ms</span>
        <span class="kpi-note">${dpM.comparisons} comparações · ${dpM.memory_states} estados</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Iterativa Busca Binária O(n log n)</span>
        <span class="kpi-value">${patM ? `${patM.elapsed_ms} ms` : "—"}</span>
        <span class="kpi-note">${patM ? `${patM.comparisons} comp. · Equivalente: ${res.equivalent ? "✅" : "❌"}` : ""}</span>
      </div>
    </div>
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Escada de Progressão de Dificuldade</h3>
          <p class="card-subtitle">Barras em verde compõem a maior subsequência crescente encontrada.</p>
        </div>
        <span class="pill pill-blue">${(res.subsequence || []).map((e) => e.difficulty).join(" → ")}</span>
      </div>
      <div class="lis-bars">${barsHtml}</div>
    </div>
    <div class="card">
      <h3 class="card-title" style="margin-bottom:12px;">Tabela DP (dp[i] e predecessor)</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Posição</th><th>Exercício</th><th>Dificuldade</th><th>dp[i]</th><th>Predecessor</th><th>Status</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    </div>
  `;
}

function animateLisProgression() {
  if (!LabState.lastLis || !LabState.lastLis.selected_indices.length) {
    showToast("Execute o LIS primeiro para animar a progressão.");
    return;
  }
  const indices = LabState.lastLis.selected_indices;
  document.querySelectorAll(".lis-bar").forEach((el) => el.classList.remove("anim-pulse"));
  indices.forEach((barIdx, step) => {
    setTimeout(() => {
      const el = document.getElementById(`lis-bar-${barIdx}`);
      if (el) {
        el.classList.add("anim-pulse");
        setTimeout(() => el.classList.remove("anim-pulse"), 650);
      }
    }, step * 350);
  });
}

// ============================================================
// ABA 3: MOCHILA 0/1
// ============================================================

function equipmentToText(list) {
  return list.map((it) => `${it.name} | ${it.weight} | ${it.value}`).join("\n");
}

function parseEquipmentText(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      const parts = line.split("|").map((s) => s.trim());
      if (parts.length < 3) throw new Error(`Linha ${i + 1} inválida. Use: Nome | Peso_g | Utilidade`);
      return { id: `eq-${i + 1}`, name: parts[0], weight: Number(parts[1]), value: Number(parts[2]) };
    });
}

async function runKnapsack() {
  try {
    const items = parseEquipmentText(document.getElementById("knapInput").value);
    const capacity = Number(document.getElementById("knapCapacity").value);
    const method = document.getElementById("knapMethod").value;
    const res = await apiRequest("/api/algorithms/knapsack", {
      method: "POST",
      body: JSON.stringify({ items, capacity, method }),
    });
    renderKnapsackOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function renderKnapsackOutput(res) {
  const greedy = res.greedy_baseline;
  const callout =
    greedy && res.dp_gain_over_greedy > 0
      ? `<div class="callout callout-success"><strong>PD 0/1 superou o Guloso!</strong> Utilidade ótima de <strong>${res.optimal_value} pts</strong> contra <strong>${greedy.total_value} pts</strong> do guloso por densidade (+${res.dp_gain_over_greedy} pts).</div>`
      : `<div class="callout">Bolsa otimizada: <strong>${res.optimal_value} pts</strong> usando <strong>${res.used_weight}g / ${res.capacity}g</strong> (${res.utilization_pct}%).</div>`;

  let kpis = "";
  if (res.method === "both" && res.iterative && res.recursive) {
    kpis = `<div class="grid-3">
      <div class="kpi-card">
        <span class="kpi-label">PD Iterativa 2D</span>
        <span class="kpi-value">${res.iterative.optimal_value} pts</span>
        <span class="kpi-note">${res.iterative.metrics.elapsed_ms} ms · ${res.iterative.metrics.memory_states} estados (passo ${res.scale_step}g)</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">PD Recursiva Memoizada</span>
        <span class="kpi-value">${res.recursive.optimal_value} pts</span>
        <span class="kpi-note">${res.recursive.metrics.elapsed_ms} ms · ${res.recursive.metrics.memory_states} estados (${res.recursive.metrics.states_saved_pct}% economizados)</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Guloso (Valor/Peso)</span>
        <span class="kpi-value">${greedy ? greedy.total_value : 0} pts</span>
        <span class="kpi-note">Equivalência It=Rec: ${res.equivalent ? "✅ Sim" : "❌ Não"}</span>
      </div>
    </div>`;
  }

  let tableHtml = "";
  if (res.dp_preview) {
    const pathCols = new Set((res.backtrack_path || []).map((b) => `${b.row}-${b.weight_g}`));
    const headCols = res.dp_preview.columns_g.map((w) => `<th>${w}g</th>`).join("");
    const bodyRows = res.dp_preview.rows
      .map((row, rIdx) => {
        const cells = row.values
          .map((val, cIdx) => {
            const wG = res.dp_preview.columns_g[cIdx];
            const isPath = pathCols.has(`${rIdx}-${wG}`);
            return `<td class="${isPath ? "dp-cell-path" : ""}">${val}</td>`;
          })
          .join("");
        return `<tr><th style="text-align:left;">${escapeHtml(row.label)}</th>${cells}</tr>`;
      })
      .join("");
    tableHtml = `<div class="card">
      <h3 class="card-title" style="margin-bottom:6px;">Matriz DP[i][w] com Caminho de Reconstrução</h3>
      <p class="card-subtitle" style="margin-bottom:12px;">Células destacadas em verde mostram os estados percorridos no backtracking (escala MDC = ${res.scale_step}g).</p>
      <div class="table-wrap"><table class="dp-matrix"><thead><tr><th>Itens \\ Capacidade</th>${headCols}</tr></thead><tbody>${bodyRows}</tbody></table></div>
    </div>`;
  }

  document.getElementById("knapOutput").innerHTML = `
    ${callout}
    ${kpis}
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Ocupação da Bolsa de Passeio</h3>
          <p class="card-subtitle">${res.used_weight}g utilizados de ${res.capacity}g disponíveis (${res.utilization_pct}%)</p>
        </div>
      </div>
      <div class="meter-track" style="margin-bottom:14px;"><div class="meter-fill" style="width:${Math.min(100, res.utilization_pct)}%;"></div></div>
      <div class="grid-2">
        <div>
          <strong style="display:block; margin-bottom:8px;">✅ Levados na Bolsa (${res.selected.length})</strong>
          <div class="row-wrap">${res.selected.map((it) => `<span class="pill pill-green">${escapeHtml(it.name)} · ${it.weight}g · +${it.value}</span>`).join("") || '<span class="card-subtitle">Nenhum item</span>'}</div>
        </div>
        <div>
          <strong style="display:block; margin-bottom:8px;">📦 Deixados de Fora (${res.rejected.length})</strong>
          <div class="row-wrap">${res.rejected.map((it) => `<span class="pill pill-gray">${escapeHtml(it.name)} · ${it.weight}g · +${it.value}</span>`).join("") || '<span class="card-subtitle">Todos couberam!</span>'}</div>
        </div>
      </div>
    </div>
    ${tableHtml}
  `;
}

// ============================================================
// ABA 4: SELOS
// ============================================================

function portionsToText(list) {
  return list.map((p) => `${p.name} | ${p.size}`).join("\n");
}

function parsePortionsText(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      const parts = line.split("|").map((s) => s.trim());
      if (parts.length < 2) throw new Error(`Linha ${i + 1} inválida. Use: Nome | Tamanho`);
      return { name: parts[0], size: Number(parts[1]) };
    });
}

async function runStamps() {
  try {
    const portions = parsePortionsText(document.getElementById("stInput").value);
    const target = Number(document.getElementById("stTarget").value);
    const unit = document.getElementById("stUnit").value;
    const res = await apiRequest("/api/algorithms/stamps", {
      method: "POST",
      body: JSON.stringify({ target, portions, unit }),
    });
    renderStampsOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function renderStampsOutput(res) {
  const gr = res.greedy_baseline;
  let banner = "";
  if (!res.possible) {
    banner = `<div class="callout callout-danger"><strong>Meta inatingível:</strong> não existe combinação exata das porções padronizadas que some ${res.target}${res.unit}.</div>`;
  } else if (res.greedy_failed_exact) {
    banner = `<div class="callout callout-success"><strong>PD encontrou solução onde o Guloso falhou!</strong> A PD atingiu exatamente ${res.target}${res.unit} com <strong>${res.min_portions} porções</strong>, enquanto o guloso travou faltando ${gr.remaining}${res.unit}.</div>`;
  } else if (res.portions_saved_vs_greedy > 0) {
    banner = `<div class="callout callout-success"><strong>Contraexemplo Guloso confirmado!</strong> A PD usou apenas <strong>${res.min_portions} porções</strong> contra <strong>${gr.num_portions} porções</strong> do guloso (economia de ${res.portions_saved_vs_greedy}).</div>`;
  } else {
    banner = `<div class="callout">Composição ótima encontrada: <strong>${res.min_portions} porção(ões)</strong> somando exatamente ${res.target}${res.unit}.</div>`;
  }

  const dpCells = (res.dp_preview || [])
    .map(
      (st) => `<tr>
      <td><strong>${st.value}${res.unit}</strong></td>
      <td>${st.min_portions === null ? "∞" : st.min_portions}</td>
      <td>${st.chosen_size ? `+${st.chosen_size}${res.unit}` : "—"}</td>
    </tr>`
    )
    .join("");

  document.getElementById("stOutput").innerHTML = `
    ${banner}
    <div class="grid-2">
      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">Solução Ótima (PD Iterativa)</h3>
        <p class="card-subtitle" style="margin-bottom:12px;">Tempo: ${res.metrics.elapsed_ms} ms · ${res.metrics.comparisons} comparações · ${res.metrics.memory_states} subproblemas</p>
        <div class="row-wrap">
          ${res.possible ? res.breakdown.map((b) => `<span class="pill pill-green">🦴 ${b.count}× ${escapeHtml(b.name)} (${b.size}${res.unit}) = ${b.subtotal}${res.unit}</span>`).join("") : '<span class="pill pill-red">Sem solução exata</span>'}
        </div>
      </div>
      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">Comparação com Guloso (Maior Porção Primeiro)</h3>
        <p class="card-subtitle" style="margin-bottom:12px;">${gr.possible ? `Usou ${gr.num_portions} porção(ões)` : `Falhou (restou ${gr.remaining}${res.unit})`}</p>
        <div class="row-wrap">
          ${gr.breakdown.map((b) => `<span class="pill pill-amber">${b.count}× ${escapeHtml(b.name)} (${b.size}${res.unit})</span>`).join("") || '<span class="pill pill-gray">Nenhuma porção</span>'}
        </div>
      </div>
    </div>
    <div class="card">
      <h3 class="card-title" style="margin-bottom:10px;">Tabela de Estados dp[v] (Menor número de porções para cada meta v)</h3>
      <div class="table-wrap" style="max-height:290px; overflow-y:auto;">
        <table>
          <thead><tr><th>Meta v</th><th>dp[v] (mín. porções)</th><th>Última porção escolhida</th></tr></thead>
          <tbody>${dpCells}</tbody>
        </table>
      </div>
    </div>
  `;
}

// ============================================================
// INICIALIZACAO PARCIAL (ABAS 1-4)
// ============================================================

async function initLabCore() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  const hash = (window.location.hash || "").replace("#", "");
  if (["weighted", "lis", "knapsack", "stamps", "alignment", "bellman"].includes(hash)) {
    switchTab(hash);
  }

  const presets = await apiRequest("/api/presets");
  LabState.presets = presets;

  // Popula Aba 1
  const wiSel = document.getElementById("wiPreset");
  wiSel.innerHTML = presets.activities.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadWiPreset = () => {
    const p = presets.activities.find((x) => x.id === wiSel.value) || presets.activities[0];
    document.getElementById("wiInput").value = activitiesToText(p.activities);
    runWeightedInterval();
  };
  wiSel.addEventListener("change", loadWiPreset);
  document.getElementById("btnRunWeighted").addEventListener("click", runWeightedInterval);
  document.getElementById("btnGenWeighted").addEventListener("click", async () => {
    const seed = document.getElementById("wiSeed").value || 42;
    const size = document.getElementById("wiSize").value || 10;
    const data = await apiRequest(`/api/generate/weighted_interval?seed=${seed}&size=${size}`);
    document.getElementById("wiInput").value = activitiesToText(data.activities);
    runWeightedInterval();
    showToast(`Atividades geradas com seed=${seed}`);
  });
  loadWiPreset();

  // Popula Aba 2
  const lisSel = document.getElementById("lisPreset");
  lisSel.innerHTML = presets.exercises.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadLisPreset = () => {
    const p = presets.exercises.find((x) => x.id === lisSel.value) || presets.exercises[0];
    document.getElementById("lisInput").value = exercisesToText(p.exercises);
    runLis();
  };
  lisSel.addEventListener("change", loadLisPreset);
  document.getElementById("btnRunLis").addEventListener("click", runLis);
  document.getElementById("btnAnimLis").addEventListener("click", animateLisProgression);
  document.getElementById("btnGenLis").addEventListener("click", async () => {
    const seed = document.getElementById("lisSeed").value || 42;
    const size = document.getElementById("lisSize").value || 12;
    const data = await apiRequest(`/api/generate/lis?seed=${seed}&size=${size}`);
    document.getElementById("lisInput").value = exercisesToText(data.exercises);
    runLis();
    showToast(`Exercícios gerados com seed=${seed}`);
  });
  loadLisPreset();

  // Popula Aba 3
  const knapSel = document.getElementById("knapPreset");
  knapSel.innerHTML = presets.equipment.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadKnapPreset = () => {
    const p = presets.equipment.find((x) => x.id === knapSel.value) || presets.equipment[0];
    document.getElementById("knapCapacity").value = p.capacity_g;
    document.getElementById("knapInput").value = equipmentToText(p.items);
    runKnapsack();
  };
  knapSel.addEventListener("change", loadKnapPreset);
  document.getElementById("btnRunKnap").addEventListener("click", runKnapsack);
  document.getElementById("btnGenKnap").addEventListener("click", async () => {
    const seed = document.getElementById("knapSeed").value || 42;
    const data = await apiRequest(`/api/generate/knapsack?seed=${seed}&size=10`);
    document.getElementById("knapCapacity").value = data.capacity_g;
    document.getElementById("knapInput").value = equipmentToText(data.items);
    runKnapsack();
    showToast(`Equipamentos gerados com seed=${seed}`);
  });
  loadKnapPreset();

  // Popula Aba 4
  const stSel = document.getElementById("stPreset");
  stSel.innerHTML = presets.portions.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadStPreset = () => {
    const p = presets.portions.find((x) => x.id === stSel.value) || presets.portions[0];
    document.getElementById("stTarget").value = p.target;
    document.getElementById("stUnit").value = p.unit || "g";
    document.getElementById("stInput").value = portionsToText(p.portions);
    runStamps();
  };
  stSel.addEventListener("change", loadStPreset);
  document.getElementById("btnRunStamps").addEventListener("click", runStamps);
  document.getElementById("btnGenStamps").addEventListener("click", async () => {
    const seed = document.getElementById("stSeed").value || 42;
    const target = document.getElementById("stTarget").value || 85;
    const data = await apiRequest(`/api/generate/stamps?seed=${seed}&size=${target}`);
    document.getElementById("stTarget").value = data.target;
    document.getElementById("stInput").value = portionsToText(data.portions);
    runStamps();
    showToast(`Porções geradas com seed=${seed}`);
  });
  loadStPreset();

  if (typeof initLabVisualModules === "function") {
    initLabVisualModules(presets);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initLabCore().catch((err) => showToast(`Falha ao carregar laboratório: ${err.message}`));
});
