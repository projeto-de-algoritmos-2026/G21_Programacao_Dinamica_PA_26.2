/* Laboratorio Interativo de Algoritmos de Programacao Dinamica — PetQuest */

const LabState = {
  presets: null,
  lastLis: null,
  lastAlign: null,
  lastBellman: null,
  currentPark: null,
  alignTimer: null,
  alignIdx: 0,
  alignSpeedMs: 900,
  bfTimer: null,
  bfPassIdx: 0,
  knapSensChart: null,
  stampsDpChart: null,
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

  const curveHtml = res.sensitivity_curve && res.sensitivity_curve.length > 1
    ? `<div class="card">
        <h3 class="card-title" style="margin-bottom:6px;">Curva de Sensibilidade DP — Capacidade da Bolsa × Utilidade Ótima</h3>
        <p class="card-subtitle" style="margin-bottom:10px;">Extraída diretamente da linha final <code>dp[n][0..W]</code>, mostrando quanto de utilidade é ganho a cada aumento de capacidade.</p>
        <canvas id="knapSensCanvas" height="90"></canvas>
      </div>`
    : "";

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
    ${curveHtml}
    ${tableHtml}
  `;

  if (typeof Chart !== "undefined" && res.sensitivity_curve && res.sensitivity_curve.length > 1) {
    const cv = document.getElementById("knapSensCanvas");
    if (cv) {
      if (LabState.knapSensChart) LabState.knapSensChart.destroy();
      LabState.knapSensChart = new Chart(cv, {
        type: "line",
        data: {
          labels: res.sensitivity_curve.map((pt) => `${pt.capacity_g}g`),
          datasets: [
            {
              label: "Utilidade Ótima dp[n][w]",
              data: res.sensitivity_curve.map((pt) => pt.optimal_value),
              borderColor: "#0f766e",
              backgroundColor: "rgba(15, 118, 110, 0.14)",
              stepped: true,
              fill: true,
              pointRadius: 2.5,
              borderWidth: 2.2,
            },
          ],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, title: { display: true, text: "Utilidade" } } },
        },
      });
    }
  }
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
      <h3 class="card-title" style="margin-bottom:6px;">Gráfico da Recorrência dp[v] — Mínimo de Porções por Meta</h3>
      <p class="card-subtitle" style="margin-bottom:10px;">Visualiza os saltos e quedas do mínimo de porções conforme a quantidade alvo cresce.</p>
      <canvas id="stampsDpCanvas" height="85"></canvas>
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

  if (typeof Chart !== "undefined" && res.dp_preview && res.dp_preview.length > 1) {
    const cv = document.getElementById("stampsDpCanvas");
    if (cv) {
      if (LabState.stampsDpChart) LabState.stampsDpChart.destroy();
      LabState.stampsDpChart = new Chart(cv, {
        type: "bar",
        data: {
          labels: res.dp_preview.map((st) => `${st.value}${res.unit}`),
          datasets: [
            {
              label: "Mínimo de porções dp[v]",
              data: res.dp_preview.map((st) => st.min_portions),
              backgroundColor: res.dp_preview.map((st) => (st.value === res.target ? "#0f766e" : "#f59e0b")),
              borderRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, title: { display: true, text: "Porções" } } },
        },
      });
    }
  }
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
  document.getElementById("btnWiCounterexample")?.addEventListener("click", () => {
    wiSel.value = "contraexemplo-guloso";
    document.getElementById("wiMethod").value = "both";
    loadWiPreset();
    showToast("Contraexemplo clássico carregado (PD 130 pts vs Guloso 90 pts)!");
  });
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
  document.getElementById("btnKnapCounterexample")?.addEventListener("click", () => {
    knapSel.value = "contraexemplo-mochila";
    document.getElementById("knapMethod").value = "both";
    loadKnapPreset();
    showToast("Contraexemplo 0/1 carregado (PD 220 pts vs Guloso 160 pts)!");
  });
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
  document.getElementById("btnStCounterexample")?.addEventListener("click", () => {
    stSel.value = "porcoes-contraexemplo";
    loadStPreset();
    showToast("Contraexemplo dos Selos carregado (PD: 2 porções vs Guloso: 3)!");
  });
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

// ============================================================
// ABA 5: ALINHAMENTO DE SEQUENCIA + ANIMACAO DE TREINAMENTO
// ============================================================

function parseCommandList(str) {
  return str
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

async function runAlignment() {
  try {
    if (LabState.alignTimer) {
      clearInterval(LabState.alignTimer);
      LabState.alignTimer = null;
    }
    const expected = parseCommandList(document.getElementById("alExpected").value);
    const executed = parseCommandList(document.getElementById("alExecuted").value);
    const gap_cost = Number(document.getElementById("alGap").value);
    const mismatch_cost = Number(document.getElementById("alMismatch").value);
    const use_semantic_groups = document.getElementById("alSemantic").value === "true";

    const res = await apiRequest("/api/algorithms/sequence-alignment", {
      method: "POST",
      body: JSON.stringify({ expected, executed, gap_cost, mismatch_cost, use_semantic_groups }),
    });
    LabState.lastAlign = res;
    LabState.alignIdx = 0;
    renderAlignmentOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function renderAlignmentOutput(res) {
  const diag = res.diagnostics;
  const badgeLabels = {
    match: "✅ Correto",
    omitted: "⚠️ Omitido",
    out_of_order: "🔀 Fora de ordem",
    mismatch: "❌ Substituído",
    extra: "➕ Extra",
  };

  const stripHtml = (res.aligned || [])
    .map(
      (s, idx) => `<div class="align-card st-${s.status}" id="lab-al-card-${idx}">
      <div style="font-size:0.72rem; color:var(--text-muted);">Etapa ${idx + 1} · custo ${s.cost}</div>
      <div style="margin:4px 0; font-size:0.84rem;"><strong>Esp:</strong> ${escapeHtml(formatCommand(s.expected))}</div>
      <div style="margin:4px 0; font-size:0.84rem;"><strong>Exe:</strong> ${escapeHtml(formatCommand(s.executed))}</div>
      <div style="margin-top:6px; font-size:0.75rem; font-weight:700;">${badgeLabels[s.status] || s.status}</div>
    </div>`
    )
    .join("");

  const omittedHtml = diag.omitted_commands.length
    ? diag.omitted_commands.map((c) => `<span class="pill pill-red">⚠️ ${escapeHtml(formatCommand(c))}</span>`).join("")
    : '<span class="pill pill-green">Nenhum comando omitido</span>';

  const oooHtml = diag.out_of_order_events.length
    ? diag.out_of_order_events.map((ev) => `<div class="callout callout-warn">🔀 ${escapeHtml(ev.message)}</div>`).join("")
    : '<span class="pill pill-green">Nenhuma inversão de ordem detectada</span>';

  let matrixHtml = "";
  if (res.matrix) {
    const pathSet = new Set((res.traceback_cells || []).map(([r, c]) => `${r}-${c}`));
    const header =
      `<th>M[i][j]</th><th>∅</th>` +
      res.executed.map((c) => `<th>${escapeHtml(formatCommand(c))}</th>`).join("");
    const body = res.matrix
      .map((row, r) => {
        const rLabel = r === 0 ? "∅" : formatCommand(res.expected[r - 1]);
        const tds = row
          .map((val, c) => {
            const isPath = pathSet.has(`${r}-${c}`);
            return `<td id="al-cell-${r}-${c}" class="${isPath ? "dp-cell-path" : ""}">${val}</td>`;
          })
          .join("");
        return `<tr><th>${escapeHtml(rLabel)}</th>${tds}</tr>`;
      })
      .join("");
    matrixHtml = `<div class="card">
      <h3 class="card-title" style="margin-bottom:6px;">Matriz de Alinhamento M[i][j] com Traceback Ótimo</h3>
      <p class="card-subtitle" style="margin-bottom:12px;">Durante a animação, a célula ativa pisca em âmbar acompanhando a reconstrução da sequência.</p>
      <div class="table-wrap"><table class="dp-matrix"><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table></div>
    </div>`;
  }

  document.getElementById("alOutput").innerHTML = `
    <div class="grid-4">
      <div class="kpi-card">
        <span class="kpi-label">Custo Total M[m][n]</span>
        <span class="kpi-value">${res.total_cost}</span>
        <span class="kpi-note">${res.metrics.elapsed_ms} ms · ${res.metrics.memory_states} células</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Precisão do Treino</span>
        <span class="kpi-value">${diag.accuracy_pct}%</span>
        <span class="kpi-note">${diag.matches_count} acertos exatos</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Comandos Omitidos</span>
        <span class="kpi-value">${diag.omitted_count}</span>
        <span class="kpi-note">Gaps na sequência executada</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Fora de Ordem</span>
        <span class="kpi-value">${diag.out_of_order_count}</span>
        <span class="kpi-note">${diag.out_of_order_events.length} evento(s) detectado(s)</span>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Animação da Evolução do Treinamento</h3>
          <p class="card-subtitle">Acompanhe comando por comando o comportamento do cão e o diagnóstico do alinhamento.</p>
        </div>
        <div class="row-wrap">
          <select id="alSpeedSel" aria-label="Velocidade da animação" style="width:auto; padding:5px 8px; font-size:0.8rem;">
            <option value="1500">0.5× Lento</option>
            <option value="900" selected>1× Normal</option>
            <option value="450">2× Rápido</option>
          </select>
          <button id="btnAlPlay" class="btn btn-primary btn-sm" type="button">▶ Reproduzir</button>
          <button id="btnAlPause" class="btn btn-secondary btn-sm" type="button">⏸ Pausar</button>
          <button id="btnAlStep" class="btn btn-secondary btn-sm" type="button">⏭ Próximo Passo</button>
          <button id="btnAlReset" class="btn btn-secondary btn-sm" type="button">↺ Reiniciar</button>
        </div>
      </div>
      <div class="align-stage" style="margin-bottom:12px;">
        <div class="row-wrap">
          <span class="dog-avatar-stage" id="labDogStage">🐕</span>
          <div>
            <strong id="labAlTitle">Pronto para iniciar a animação</strong>
            <div class="card-subtitle" id="labAlFeedback">Clique em Reproduzir ou Próximo Passo para percorrer o alinhamento.</div>
          </div>
        </div>
        <div style="min-width:160px;">
          <div style="font-size:0.78rem; color:var(--text-muted); margin-bottom:4px;" id="labAlProgressTxt">Etapa 0 / ${res.aligned.length}</div>
          <div class="meter-track"><div class="meter-fill" id="labAlProgressBar" style="width:0%;"></div></div>
        </div>
      </div>
      <div class="align-strip">${stripHtml}</div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">⚠️ Comandos Omitidos</h3>
        <div class="row-wrap">${omittedHtml}</div>
      </div>
      <div class="card">
        <h3 class="card-title" style="margin-bottom:10px;">🔀 Comandos Executados Fora de Ordem</h3>
        <div class="stack" style="gap:8px;">${oooHtml}</div>
      </div>
    </div>

    ${matrixHtml}
  `;

  document.getElementById("alSpeedSel").addEventListener("change", (ev) => {
    LabState.alignSpeedMs = Number(ev.target.value) || 900;
    if (LabState.alignTimer) startAlignmentAnimation();
  });
  document.getElementById("btnAlPlay").addEventListener("click", startAlignmentAnimation);
  document.getElementById("btnAlPause").addEventListener("click", pauseAlignmentAnimation);
  document.getElementById("btnAlStep").addEventListener("click", stepAlignmentAnimation);
  document.getElementById("btnAlReset").addEventListener("click", resetAlignmentAnimation);
}

function highlightAlignmentStep(idx) {
  const res = LabState.lastAlign;
  if (!res || !res.aligned.length) return;
  document.querySelectorAll("#alOutput .align-card").forEach((el) => el.classList.remove("playing"));
  document.querySelectorAll("#alOutput .dp-cell-active").forEach((el) => el.classList.remove("dp-cell-active"));

  const step = res.aligned[idx];
  const card = document.getElementById(`lab-al-card-${idx}`);
  if (card) {
    card.classList.add("playing");
    card.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
  }
  if (step.cell) {
    const cellEl = document.getElementById(`al-cell-${step.cell[0]}-${step.cell[1]}`);
    if (cellEl) cellEl.classList.add("dp-cell-active");
  }
  const avatar = document.getElementById("labDogStage");
  if (avatar) {
    const moodMap = { match: "🐶✨", omitted: "🐶❓", out_of_order: "🐕🔄", mismatch: "🐕💭", extra: "🐾➕" };
    avatar.textContent = moodMap[step.status] || "🐕";
    avatar.classList.remove("bounce");
    void avatar.offsetWidth;
    avatar.classList.add("bounce");
  }
  document.getElementById("labAlTitle").textContent =
    `Etapa ${idx + 1}: Esperado "${formatCommand(step.expected)}" → Executado "${formatCommand(step.executed)}"`;
  document.getElementById("labAlFeedback").textContent = step.feedback;
  document.getElementById("labAlProgressTxt").textContent = `Etapa ${idx + 1} / ${res.aligned.length}`;
  document.getElementById("labAlProgressBar").style.width = `${Math.round(((idx + 1) / res.aligned.length) * 100)}%`;
}

function stepAlignmentAnimation() {
  const res = LabState.lastAlign;
  if (!res || !res.aligned.length) return;
  if (LabState.alignIdx >= res.aligned.length) {
    LabState.alignIdx = 0;
  }
  highlightAlignmentStep(LabState.alignIdx);
  LabState.alignIdx += 1;
}

function startAlignmentAnimation() {
  pauseAlignmentAnimation();
  const res = LabState.lastAlign;
  if (!res || !res.aligned.length) return;
  if (LabState.alignIdx >= res.aligned.length) LabState.alignIdx = 0;
  stepAlignmentAnimation();
  LabState.alignTimer = setInterval(() => {
    if (LabState.alignIdx >= res.aligned.length) {
      pauseAlignmentAnimation();
      return;
    }
    stepAlignmentAnimation();
  }, LabState.alignSpeedMs || 900);
}

function pauseAlignmentAnimation() {
  if (LabState.alignTimer) {
    clearInterval(LabState.alignTimer);
    LabState.alignTimer = null;
  }
}

function resetAlignmentAnimation() {
  pauseAlignmentAnimation();
  LabState.alignIdx = 0;
  document.querySelectorAll("#alOutput .align-card").forEach((el) => el.classList.remove("playing"));
  document.querySelectorAll("#alOutput .dp-cell-active").forEach((el) => el.classList.remove("dp-cell-active"));
  const bar = document.getElementById("labAlProgressBar");
  if (bar) bar.style.width = "0%";
  const txt = document.getElementById("labAlProgressTxt");
  if (txt && LabState.lastAlign) txt.textContent = `Etapa 0 / ${LabState.lastAlign.aligned.length}`;
}

// ============================================================
// ABA 6: BELLMAN-FORD + MAPA SVG INTERATIVO POR ITERACAO
// ============================================================

function populateParkSelectors(park) {
  LabState.currentPark = park;
  const srcSel = document.getElementById("bfSource");
  const tgtSel = document.getElementById("bfTarget");
  const opts = park.nodes.map((n) => `<option value="${n.id}">${escapeHtml(n.label)}</option>`).join("");
  srcSel.innerHTML = opts;
  tgtSel.innerHTML = opts;
  srcSel.value = park.default_source || park.nodes[0].id;
  tgtSel.value = park.default_target || park.nodes[park.nodes.length - 1].id;
}

async function runBellmanFord() {
  try {
    if (LabState.bfTimer) {
      clearInterval(LabState.bfTimer);
      LabState.bfTimer = null;
    }
    const park = LabState.currentPark;
    if (!park) return;
    const source = document.getElementById("bfSource").value;
    const target = document.getElementById("bfTarget").value;
    const weight_field = document.getElementById("bfMetric").value;

    const res = await apiRequest("/api/algorithms/bellman-ford", {
      method: "POST",
      body: JSON.stringify({
        nodes: park.nodes,
        edges: park.edges,
        source,
        target,
        weight_field,
      }),
    });
    LabState.lastBellman = res;
    LabState.bfPassIdx = res.iterations.length - 1;
    renderBellmanOutput(res);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function buildBellmanSvg(res, passIndex) {
  const iter = res.iterations[passIndex] || res.iterations[res.iterations.length - 1];
  const dists = iter ? iter.distances : res.distances;
  const relaxedSet = new Set((iter?.relaxed_edges || []).map((e) => `${e.from}->${e.to}`));
  const isFinal = passIndex === res.iterations.length - 1;
  const pathEdgeSet = isFinal ? new Set((res.path_edges || []).map((e) => `${e.from}->${e.to}`)) : new Set();
  const pathNodeSet = isFinal ? new Set(res.path_nodes || []) : new Set();

  const negEdgeSet = new Set();
  if (isFinal && res.has_negative_cycle) {
    for (let i = 0; i < res.negative_cycle.length - 1; i++) {
      negEdgeSet.add(`${res.negative_cycle[i]}->${res.negative_cycle[i + 1]}`);
    }
  }

  const nodeMap = Object.fromEntries(res.nodes.map((n) => [n.id, n]));
  let svg = `<svg class="park-svg" viewBox="0 0 800 450" role="img" aria-label="Grafo do parque Bellman-Ford">
    <defs>
      <marker id="bf-arr-def" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#94a3b8"></path>
      </marker>
      <marker id="bf-arr-opt" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"></path>
      </marker>
      <marker id="bf-arr-rel" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#d97706"></path>
      </marker>
      <marker id="bf-arr-neg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c"></path>
      </marker>
    </defs>`;

  res.edges.forEach((e) => {
    const a = nodeMap[e.from];
    const b = nodeMap[e.to];
    if (!a || !b) return;
    const key = `${e.from}->${e.to}`;
    const isNegCycle = negEdgeSet.has(key);
    const isRel = relaxedSet.has(key);
    const isOpt = pathEdgeSet.has(key);

    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const d = Math.hypot(dx, dy) || 1;
    const x1 = a.x + (dx / d) * 26;
    const y1 = a.y + (dy / d) * 26;
    const x2 = b.x - (dx / d) * 29;
    const y2 = b.y - (dy / d) * 29;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2 - 9;

    let stroke = e.weight < 0 ? "#0284c7" : "#94a3b8";
    let marker = "url(#bf-arr-def)";
    let sw = 2;
    if (isRel) {
      stroke = "#d97706";
      marker = "url(#bf-arr-rel)";
      sw = 3.8;
    }
    if (isOpt) {
      stroke = "#0f766e";
      marker = "url(#bf-arr-opt)";
      sw = 4.5;
    }
    if (isNegCycle) {
      stroke = "#b91c1c";
      marker = "url(#bf-arr-neg)";
      sw = 4.5;
    }

    const label = res.weight_field === "distance_m" ? `${e.weight}m` : (e.weight > 0 ? `+${e.weight}` : `${e.weight}`);
    svg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${sw}" marker-end="${marker}" />`;
    svg += `<rect x="${mx - 22}" y="${my - 12}" width="44" height="20" rx="6" fill="#ffffff" stroke="${stroke}" stroke-width="1.3"/>`;
    svg += `<text x="${mx}" y="${my + 2}" text-anchor="middle" font-size="11" font-weight="700" fill="${stroke}">${label}</text>`;
  });

  res.nodes.forEach((n) => {
    const val = dists[n.id];
    const inPath = pathNodeSet.has(n.id);
    const inNeg = isFinal && res.has_negative_cycle && res.negative_cycle.includes(n.id);
    const fill = inNeg
      ? "#b91c1c"
      : n.id === res.source
      ? "#0f766e"
      : n.id === res.target
      ? "#d97706"
      : inPath
      ? "#14b8a6"
      : "#ffffff";
    const textFill = fill === "#ffffff" ? "#13221f" : "#ffffff";
    svg += `<g>
      <circle cx="${n.x}" cy="${n.y}" r="25" fill="${fill}" stroke="#0f766e" stroke-width="${inPath || inNeg ? 3 : 1.7}" />
      <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" font-size="11.5" font-weight="800" fill="${textFill}">${val === null || val === undefined ? "∞" : val}</text>
      <text x="${n.x}" y="${n.y + 42}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#13221f">${escapeHtml(n.label)}</text>
    </g>`;
  });

  svg += `</svg>`;
  return svg;
}

function renderBellmanOutput(res) {
  let banner = "";
  if (res.has_negative_cycle) {
    banner = `<div class="callout callout-danger"><strong>Ciclo negativo detectado na passagem V!</strong> Ciclo encontrado: <strong>${res.negative_cycle.join(" → ")}</strong>. Não existe caminho mínimo finito passando por esse ciclo.</div>`;
  } else if (res.reachable) {
    const unit = res.weight_field === "distance_m" ? " metros" : " pts de esforço";
    banner = `<div class="callout callout-success"><strong>Percurso ótimo:</strong> ${res.path_nodes.join(" → ")} · Custo total: <strong>${res.target_cost}${unit}</strong> (distância física: ${res.total_distance_m}m).</div>`;
  } else {
    banner = `<div class="callout callout-warn">O destino selecionado não é alcançável a partir da origem.</div>`;
  }

  const headNodes = res.nodes.map((n) => `<th>${escapeHtml(n.label)}</th>`).join("");
  const iterRows = res.iterations
    .map((it) => {
      const cells = res.nodes
        .map((n) => `<td>${it.distances[n.id] === null ? "∞" : it.distances[n.id]}</td>`)
        .join("");
      return `<tr id="bf-iter-row-${it.pass}"><td><strong>Passagem ${it.pass}</strong></td><td>${it.relaxed_edges.length}</td>${cells}</tr>`;
    })
    .join("");

  const nodeLabelMap = Object.fromEntries(res.nodes.map((n) => [n.id, n.label]));
  let legsHtml = "";
  if (res.reachable && res.path_edges && res.path_edges.length) {
    let acc = 0;
    const legRows = res.path_edges
      .map((e, idx) => {
        acc = Math.round((acc + e.weight) * 100) / 100;
        const unit = res.weight_field === "distance_m" ? "m" : "";
        const wStr = res.weight_field === "distance_m" ? `${e.weight}m` : (e.weight > 0 ? `+${e.weight}` : `${e.weight}`);
        return `<tr>
          <td>#${idx + 1}</td>
          <td>${escapeHtml(nodeLabelMap[e.from] || e.from)} → <strong>${escapeHtml(nodeLabelMap[e.to] || e.to)}</strong></td>
          <td><span class="pill ${e.weight < 0 ? "pill-blue" : "pill-gray"}">${wStr}</span></td>
          <td><strong>${acc}${unit}</strong></td>
          <td>${e.distance_m}m</td>
          <td>${escapeHtml(e.note || "—")}</td>
        </tr>`;
      })
      .join("");
    legsHtml = `<div class="card">
      <h3 class="card-title" style="margin-bottom:10px;">Detalhamento Passo a Passo do Percurso Ótimo</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Trecho</th><th>Origem → Destino</th><th>Peso</th><th>Acumulado</th><th>Distância</th><th>Observação da Trilha</th></tr></thead>
          <tbody>${legRows}</tbody>
        </table>
      </div>
    </div>`;
  }

  document.getElementById("bfOutput").innerHTML = `
    ${banner}
    <div class="grid-4">
      <div class="kpi-card">
        <span class="kpi-label">Custo do Percurso</span>
        <span class="kpi-value">${res.has_negative_cycle ? "−∞" : res.reachable ? res.target_cost : "∞"}</span>
        <span class="kpi-note">${res.weight_field === "distance_m" ? "Distância em metros" : "Esforço líquido"}</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Passagens Executadas</span>
        <span class="kpi-value">${res.metrics.passes_executed} / ${res.nodes.length - 1}</span>
        <span class="kpi-note">${res.metrics.early_stopped_at ? `Parada antecipada em k=${res.metrics.early_stopped_at}` : "Todas as passagens"}</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Comparações</span>
        <span class="kpi-value">${res.metrics.comparisons}</span>
        <span class="kpi-note">${res.metrics.elapsed_ms} ms</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Ciclo Negativo</span>
        <span class="kpi-value">${res.has_negative_cycle ? "Sim ⚠️" : "Não ✅"}</span>
        <span class="kpi-note">Verificação na passagem V</span>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Mapa Interativo da Rede de Caminhos do Parque</h3>
          <p class="card-subtitle" id="bfPassStatus">Exibindo estado final (Passagem ${LabState.bfPassIdx}). Arestas azuis indicam recuperação (peso negativo); âmbar indica relaxamento na passagem.</p>
        </div>
        <div class="row-wrap">
          <button id="btnBfAnim" class="btn btn-accent btn-sm" type="button">▶ Animar Relaxamentos</button>
          <button id="btnBfPrev" class="btn btn-secondary btn-sm" type="button">◀ Passagem Anterior</button>
          <button id="btnBfNext" class="btn btn-secondary btn-sm" type="button">Próxima Passagem ▶</button>
        </div>
      </div>
      <div id="bfSvgHost" class="park-svg-box">${buildBellmanSvg(res, LabState.bfPassIdx)}</div>
    </div>

    ${legsHtml}

    <div class="card">
      <h3 class="card-title" style="margin-bottom:10px;">Evolução da Tabela de Distâncias dist[v] por Passagem</h3>
      <div class="table-wrap">
        <table class="dp-matrix">
          <thead><tr><th>Iteração</th><th>Relaxamentos</th>${headNodes}</tr></thead>
          <tbody>${iterRows}</tbody>
        </table>
      </div>
    </div>
  `;

  const refreshPass = (idx) => {
    LabState.bfPassIdx = Math.max(0, Math.min(res.iterations.length - 1, idx));
    document.getElementById("bfSvgHost").innerHTML = buildBellmanSvg(res, LabState.bfPassIdx);
    const it = res.iterations[LabState.bfPassIdx];
    const relTxt = it.relaxed_edges.length
      ? it.relaxed_edges.map((e) => `${e.from}→${e.to} (${e.new_dist})`).join(", ")
      : "nenhuma aresta relaxada";
    document.getElementById("bfPassStatus").textContent =
      `Passagem ${it.pass}/${res.iterations.length - 1}: ${relTxt}`;
    document.querySelectorAll("#bfOutput tbody tr").forEach((tr) => tr.classList.remove("dp-cell-active"));
    document.getElementById(`bf-iter-row-${it.pass}`)?.classList.add("dp-cell-active");
  };

  document.getElementById("btnBfPrev").addEventListener("click", () => refreshPass(LabState.bfPassIdx - 1));
  document.getElementById("btnBfNext").addEventListener("click", () => refreshPass(LabState.bfPassIdx + 1));
  document.getElementById("btnBfAnim").addEventListener("click", () => {
    if (LabState.bfTimer) clearInterval(LabState.bfTimer);
    let p = 0;
    refreshPass(0);
    LabState.bfTimer = setInterval(() => {
      p += 1;
      if (p >= res.iterations.length) {
        clearInterval(LabState.bfTimer);
        LabState.bfTimer = null;
        return;
      }
      refreshPass(p);
    }, 950);
  });
  refreshPass(LabState.bfPassIdx);
}

// ============================================================
// INICIALIZACAO DAS ABAS 5 E 6
// ============================================================

function initLabVisualModules(presets) {
  // Aba 5: Alinhamento
  const alSel = document.getElementById("alPreset");
  const cmdPresets = presets.commands.presets || [];
  alSel.innerHTML = cmdPresets.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadAlPreset = () => {
    const p = cmdPresets.find((x) => x.id === alSel.value) || cmdPresets[0];
    document.getElementById("alExpected").value = p.expected.join(", ");
    document.getElementById("alExecuted").value = p.executed.join(", ");
    runAlignment();
  };
  alSel.addEventListener("change", loadAlPreset);
  document.getElementById("btnRunAlign").addEventListener("click", runAlignment);
  document.getElementById("btnGenAlign").addEventListener("click", async () => {
    const seed = Math.floor(Math.random() * 900) + 10;
    const data = await apiRequest(`/api/generate/sequence_alignment?seed=${seed}&size=8`);
    document.getElementById("alExpected").value = data.expected.join(", ");
    document.getElementById("alExecuted").value = data.executed.join(", ");
    runAlignment();
    showToast(`Nova sessão gerada (seed=${seed})`);
  });

  // Chips clicaveis para montar sequencias rapidamente
  const chipBar = document.getElementById("alChipBar");
  const catalog = presets.commands.command_catalog || [];
  if (chipBar && catalog.length) {
    catalog.forEach((cmd) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cmd-chip";
      btn.textContent = `${cmd.icon || "🐾"} + ${cmd.label}`;
      btn.addEventListener("click", () => {
        const targetId = document.getElementById("alChipTarget").value;
        const input = document.getElementById(targetId);
        const existing = parseCommandList(input.value);
        existing.push(cmd.code);
        input.value = existing.join(", ");
        runAlignment();
      });
      chipBar.appendChild(btn);
    });
  }

  document.getElementById("btnAlSavePet")?.addEventListener("click", async () => {
    if (!LabState.lastAlign) return;
    const petId = document.getElementById("alPetSave").value;
    const diag = LabState.lastAlign.diagnostics;
    try {
      const resp = await apiRequest(`/api/pets/${petId}/session`, {
        method: "POST",
        body: JSON.stringify({
          accuracy_pct: diag.accuracy_pct,
          alignment_cost: LabState.lastAlign.total_cost,
          omitted_count: diag.omitted_count,
          out_of_order_count: diag.out_of_order_count,
        }),
      });
      showToast(`Histórico de ${resp.pet.name} atualizado (${resp.pet.progress.obedience_score}% de obediência)!`);
    } catch (err) {
      showToast(`Erro ao salvar sessão: ${err.message}`);
    }
  });
  loadAlPreset();

  // Aba 6: Bellman-Ford
  const parkSel = document.getElementById("bfPark");
  const parks = presets.parks || [];
  parkSel.innerHTML = parks.map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`).join("");
  const loadPark = () => {
    const park = parks.find((x) => x.id === parkSel.value) || parks[0];
    populateParkSelectors(park);
    runBellmanFord();
  };
  parkSel.addEventListener("change", loadPark);
  document.getElementById("btnRunBellman").addEventListener("click", runBellmanFord);
  document.getElementById("btnBfNegCycle")?.addEventListener("click", () => {
    parkSel.value = "park-ciclo-negativo";
    document.getElementById("bfMetric").value = "weight";
    loadPark();
    showToast("Cenário de ciclo negativo carregado!");
  });
  document.getElementById("btnGenBellman").addEventListener("click", async () => {
    const seed = document.getElementById("bfSeed").value || 42;
    const data = await apiRequest(`/api/generate/bellman_ford?seed=${seed}&size=8`);
    populateParkSelectors(data);
    runBellmanFord();
    showToast(`Rede de parque gerada com seed=${seed}`);
  });
  loadPark();
}
