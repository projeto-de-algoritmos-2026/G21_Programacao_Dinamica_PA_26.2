/* Planejador Diario Integrado PetQuest */

let currentPlan = null;
let plannerAnimTimer = null;

function renderMiniParkSvg(routeData) {
  const nodes = routeData.nodes || [];
  const edges = routeData.edges || [];
  const nodeMap = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const pathEdgeSet = new Set((routeData.path_edges || []).map((e) => `${e.from}->${e.to}`));
  const pathNodeSet = new Set(routeData.path_nodes || []);
  const negCycle = routeData.negative_cycle || [];
  const negEdgeSet = new Set();
  for (let i = 0; i < negCycle.length - 1; i++) {
    negEdgeSet.add(`${negCycle[i]}->${negCycle[i + 1]}`);
  }

  let svg = `<svg class="park-svg" viewBox="0 0 800 450" role="img" aria-label="Mapa da rota no parque">
    <defs>
      <marker id="pl-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#94a3b8"></path>
      </marker>
      <marker id="pl-arrow-opt" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"></path>
      </marker>
      <marker id="pl-arrow-neg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c"></path>
      </marker>
    </defs>`;

  edges.forEach((e) => {
    const a = nodeMap[e.from];
    const b = nodeMap[e.to];
    if (!a || !b) return;
    const key = `${e.from}->${e.to}`;
    const isOpt = pathEdgeSet.has(key);
    const isNegCycle = negEdgeSet.has(key);
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dist = Math.hypot(dx, dy) || 1;
    const x1 = a.x + (dx / dist) * 26;
    const y1 = a.y + (dy / dist) * 26;
    const x2 = b.x - (dx / dist) * 28;
    const y2 = b.y - (dy / dist) * 28;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2 - 8;
    const stroke = isNegCycle ? "#b91c1c" : isOpt ? "#0f766e" : e.weight < 0 ? "#0284c7" : "#94a3b8";
    const width = isOpt || isNegCycle ? 4.2 : 2;
    const marker = isNegCycle ? "url(#pl-arrow-neg)" : isOpt ? "url(#pl-arrow-opt)" : "url(#pl-arrow)";
    const wLabel = routeData.weight_field === "distance_m" ? `${e.weight}m` : (e.weight > 0 ? `+${e.weight}` : `${e.weight}`);
    svg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}" marker-end="${marker}" />`;
    svg += `<rect x="${mx - 20}" y="${my - 12}" width="40" height="19" rx="6" fill="#ffffff" stroke="${stroke}" stroke-width="1.2"/>`;
    svg += `<text x="${mx}" y="${my + 1}" text-anchor="middle" font-size="11" font-weight="700" fill="${stroke}">${wLabel}</text>`;
  });

  nodes.forEach((n) => {
    const inPath = pathNodeSet.has(n.id);
    const fill = n.id === routeData.source ? "#0f766e" : n.id === routeData.target ? "#d97706" : inPath ? "#14b8a6" : "#ffffff";
    const textCol = fill === "#ffffff" ? "#13221f" : "#ffffff";
    const distVal = routeData.distances ? routeData.distances[n.id] : null;
    svg += `<g>
      <circle cx="${n.x}" cy="${n.y}" r="24" fill="${fill}" stroke="#0f766e" stroke-width="${inPath ? 3 : 1.6}" />
      <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" font-size="11" font-weight="800" fill="${textCol}">${distVal === null || distVal === undefined ? "∞" : distVal}</text>
      <text x="${n.x}" y="${n.y + 40}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#13221f">${escapeHtml(n.label)}</text>
    </g>`;
  });
  svg += `</svg>`;
  return svg;
}

function renderPlan(plan) {
  currentPlan = plan;
  document.getElementById("plannerResults").style.display = "flex";
  const expBtn = document.getElementById("btnExportPlan");
  if (expBtn) expBtn.disabled = false;
  document.getElementById("plannerDogAvatar").textContent = plan.pet.avatar || "🐕";

  // KPIs
  const routeLabel = plan.route.has_negative_cycle
    ? "Ciclo Negativo!"
    : plan.route.reachable
    ? `${plan.route.target_cost}${plan.route.weight_field === "distance_m" ? "m" : " esforço"}`
    : "Inalcançável";

  document.getElementById("plannerKpis").innerHTML = `
    <div class="kpi-card">
      <span class="kpi-label">Prioridade da Agenda</span>
      <span class="kpi-value">${plan.schedule.optimal_weight} pts</span>
      <span class="kpi-note">${plan.schedule.selected.length} atividades · +${plan.schedule.dp_gain_over_greedy} vs guloso</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Progressão LIS</span>
      <span class="kpi-value">${plan.progression.length} níveis</span>
      <span class="kpi-note">Ganho de +${plan.progression.difficulty_gain} em dificuldade</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Utilidade da Bolsa</span>
      <span class="kpi-value">${plan.bag.optimal_value} pts</span>
      <span class="kpi-note">${plan.bag.used_weight}g / ${plan.bag.capacity}g (${plan.bag.utilization_pct}%)</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Rota no Parque</span>
      <span class="kpi-value">${routeLabel}</span>
      <span class="kpi-note">${plan.treats.possible ? `${plan.treats.min_portions} porções exatas` : "Meta de porções impossível"}</span>
    </div>
  `;

  // 1. Agenda Gantt
  const allActs = plan.schedule.sorted_activities || [];
  const selIds = new Set((plan.schedule.selected || []).map((a) => a.id));
  const minS = Math.min(...allActs.map((a) => a.start), 480);
  const maxE = Math.max(...allActs.map((a) => a.end), 960);
  const span = Math.max(1, maxE - minS);
  document.getElementById("plannerScheduleMeta").textContent =
    `${plan.schedule.selected.length} selecionadas de ${allActs.length} · Iterativo: ${plan.schedule.iterative.metrics.elapsed_ms} ms | Recursivo: ${plan.schedule.recursive.metrics.elapsed_ms} ms`;

  document.getElementById("plannerScheduleList").innerHTML = allActs
    .map((act) => {
      const left = ((act.start - minS) / span) * 100;
      const width = Math.max(5, ((act.end - act.start) / span) * 100);
      const isSel = selIds.has(act.id);
      return `<div class="gantt-row">
        <div class="gantt-label" title="${escapeHtml(act.name)}">${isSel ? "✅ " : ""}${escapeHtml(act.name)}</div>
        <div class="gantt-track">
          <div class="gantt-bar ${isSel ? "selected" : "rejected"}" style="left:${left}%;width:${width}%;">
            ${act.start_str}-${act.end_str}
          </div>
        </div>
        <span class="pill ${isSel ? "pill-green" : "pill-gray"}">${act.weight} pts</span>
      </div>`;
    })
    .join("");

  // 2. LIS Bars
  const selLis = new Set(plan.progression.selected_indices || []);
  const exs = plan.progression.exercises || [];
  const maxD = Math.max(...exs.map((e) => e.difficulty), 100);
  document.getElementById("plannerLisMeta").textContent =
    `Maior sequência crescente: ${plan.progression.length} de ${exs.length} exercícios`;
  document.getElementById("plannerLisBars").innerHTML = exs
    .map((ex, i) => {
      const h = Math.max(24, Math.round((ex.difficulty / maxD) * 145));
      const isSel = selLis.has(i);
      return `<div class="lis-col">
        <div class="lis-bar ${isSel ? "selected" : ""}" style="height:${h}px;" title="${escapeHtml(ex.name)} (${ex.difficulty})">
          ${ex.difficulty}
        </div>
        <span class="lis-name" title="${escapeHtml(ex.name)}">${escapeHtml(ex.name)}</span>
      </div>`;
    })
    .join("");

  // 3. Mochila
  document.getElementById("plannerBagMeta").textContent =
    `${plan.bag.selected.length} itens escolhidos · ${plan.bag.used_weight}g de ${plan.bag.capacity}g (+${plan.bag.dp_gain_over_greedy} pts vs guloso)`;
  document.getElementById("plannerBagMeter").style.width = `${Math.min(100, plan.bag.utilization_pct)}%`;
  document.getElementById("plannerBagItems").innerHTML = (plan.bag.selected || [])
    .map((it) => `<span class="pill pill-green">🎒 ${escapeHtml(it.name)} (${it.weight}g · +${it.value})</span>`)
    .join("") +
    (plan.bag.rejected || [])
      .map((it) => `<span class="pill pill-gray" style="opacity:0.7;">${escapeHtml(it.name)} (${it.weight}g)</span>`)
      .join("");

  // 4. Selos
  const tr = plan.treats;
  document.getElementById("plannerStampsMeta").textContent = tr.possible
    ? `Meta ${tr.target}${tr.unit} atingida com ${tr.min_portions} porção(ões) padronizada(s)`
    : `Meta ${tr.target}${tr.unit} não pode ser composta exatamente com as porções atuais`;
  if (tr.possible) {
    const greedyNote =
      tr.portions_saved_vs_greedy > 0
        ? `<div class="callout callout-success">A PD economizou <strong>${tr.portions_saved_vs_greedy} porção(ões)</strong> em relação à estratégia gulosa (${tr.greedy_baseline.num_portions} porções).</div>`
        : `<div class="callout">Solução ótima confirmada pela recorrência iterativa dos Selos.</div>`;
    document.getElementById("plannerStampsBody").innerHTML =
      `<div class="row-wrap">${tr.breakdown
        .map((b) => `<span class="pill pill-amber">🦴 ${b.count}× ${escapeHtml(b.name)} (${b.size}${tr.unit}) = ${b.subtotal}${tr.unit}</span>`)
        .join("")}</div>` + greedyNote;
  } else {
    document.getElementById("plannerStampsBody").innerHTML =
      `<div class="callout callout-warn">Não existe combinação exata para ${tr.target}${tr.unit}. Ajuste a meta para um múltiplo compatível.</div>`;
  }

  // 5. Alinhamento
  const diag = plan.commands.diagnostics;
  document.getElementById("plannerAlignMeta").textContent =
    `Custo: ${plan.commands.total_cost} · Omitidos: ${diag.omitted_count} · Fora de ordem: ${diag.out_of_order_count}`;
  document.getElementById("plannerAccuracyBadge").textContent = `Precisão: ${diag.accuracy_pct}%`;
  document.getElementById("plannerAlignStrip").innerHTML = (plan.commands.aligned || [])
    .map((step, idx) => {
      const badgeMap = {
        match: "✅ Correto",
        omitted: "⚠️ Omitido",
        out_of_order: "🔀 Fora de ordem",
        mismatch: "❌ Trocado",
        extra: "➕ Extra",
      };
      return `<div class="align-card st-${step.status}" id="pl-step-${idx}">
        <div style="font-size:0.72rem; color:var(--text-muted);">#${idx + 1}</div>
        <div style="font-size:0.8rem;"><strong>Esp:</strong> ${escapeHtml(formatCommand(step.expected))}</div>
        <div style="font-size:0.8rem;"><strong>Exe:</strong> ${escapeHtml(formatCommand(step.executed))}</div>
        <div style="margin-top:6px; font-size:0.74rem; font-weight:700;">${badgeMap[step.status] || step.status}</div>
      </div>`;
    })
    .join("");

  // 6. Bellman-Ford SVG
  const rt = plan.route;
  if (rt.has_negative_cycle) {
    document.getElementById("plannerRouteMeta").textContent = `Ciclo negativo detectado: ${rt.negative_cycle.join(" → ")}`;
  } else if (rt.reachable) {
    document.getElementById("plannerRouteMeta").textContent =
      `Caminho: ${rt.path_nodes.join(" → ")} (${rt.total_distance_m}m · ${rt.metrics.passes_executed} passagem(ns))`;
  } else {
    document.getElementById("plannerRouteMeta").textContent = "Destino inalcançável a partir da entrada.";
  }
  document.getElementById("plannerRouteSvg").innerHTML = renderMiniParkSvg(rt);
}

function playPlannerAnimation() {
  if (!currentPlan || !currentPlan.commands.aligned.length) return;
  if (plannerAnimTimer) clearInterval(plannerAnimTimer);
  const steps = currentPlan.commands.aligned;
  let idx = 0;

  const tick = () => {
    document.querySelectorAll("#plannerAlignStrip .align-card").forEach((el) => el.classList.remove("playing"));
    if (idx >= steps.length) {
      clearInterval(plannerAnimTimer);
      plannerAnimTimer = null;
      document.getElementById("plannerStepTitle").textContent = "Sessão finalizada!";
      document.getElementById("plannerStepFeedback").textContent =
        `Precisão final de ${currentPlan.commands.diagnostics.accuracy_pct}% para ${currentPlan.pet.name}.`;
      return;
    }
    const step = steps[idx];
    const card = document.getElementById(`pl-step-${idx}`);
    if (card) {
      card.classList.add("playing");
      card.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
    }
    const avatar = document.getElementById("plannerDogAvatar");
    avatar.classList.remove("bounce");
    void avatar.offsetWidth;
    avatar.classList.add("bounce");
    document.getElementById("plannerStepTitle").textContent =
      `Etapa ${idx + 1}/${steps.length} — ${commandIcon(step.executed || step.expected)} ${formatCommand(step.executed || step.expected)}`;
    document.getElementById("plannerStepFeedback").textContent = step.feedback;
    idx += 1;
  };

  tick();
  plannerAnimTimer = setInterval(tick, 950);
}

async function runPlanner() {
  const petId = document.getElementById("plannerPet").value;
  const parkId = document.getElementById("plannerPark").value;
  const parkMetric = document.getElementById("plannerParkMetric").value;
  const bagCap = Number(document.getElementById("plannerBag").value) || 1200;
  const treatGoal = Number(document.getElementById("plannerTreat").value) || 60;
  const activityPreset = document.getElementById("plannerActivityPreset")?.value;
  const exercisePreset = document.getElementById("plannerExercisePreset")?.value;
  const equipmentPreset = document.getElementById("plannerEquipmentPreset")?.value;
  const portionPreset = document.getElementById("plannerPortionPreset")?.value;

  try {
    const plan = await apiRequest("/api/planner/run", {
      method: "POST",
      body: JSON.stringify({
        pet_id: petId,
        park_id: parkId,
        park_metric: parkMetric,
        bag_capacity_g: bagCap,
        treat_goal_g: treatGoal,
        activity_preset_id: activityPreset,
        exercise_preset_id: exercisePreset,
        equipment_preset_id: equipmentPreset,
        portion_preset_id: portionPreset,
      }),
    });
    renderPlan(plan);
    showToast(`Plano otimizado gerado para ${plan.pet.name}!`);
  } catch (err) {
    showToast(`Erro: ${err.message}`);
  }
}

function exportCurrentPlan() {
  if (!currentPlan) return;
  const blob = new Blob([JSON.stringify(currentPlan, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `petquest-plano-${currentPlan.pet.id}.json`;
  a.click();
  URL.revokeObjectURL(url);
  showToast("Relatório do plano exportado em JSON!");
}

document.addEventListener("DOMContentLoaded", () => {
  const petSel = document.getElementById("plannerPet");
  if (petSel) {
    petSel.addEventListener("change", () => {
      const opt = petSel.selectedOptions[0];
      if (!opt) return;
      document.getElementById("plannerBag").value = opt.dataset.bag || 1200;
      document.getElementById("plannerTreat").value = opt.dataset.treat || 60;
      if (opt.dataset.park) {
        document.getElementById("plannerPark").value = opt.dataset.park;
      }
    });
  }

  document.getElementById("btnRunPlanner")?.addEventListener("click", runPlanner);
  document.getElementById("btnExportPlan")?.addEventListener("click", exportCurrentPlan);
  document.getElementById("btnPlannerReplay")?.addEventListener("click", playPlannerAnimation);
  document.getElementById("btnRecordSession")?.addEventListener("click", async () => {
    if (!currentPlan) return;
    try {
      const diag = currentPlan.commands.diagnostics;
      const resp = await apiRequest(`/api/pets/${currentPlan.pet.id}/session`, {
        method: "POST",
        body: JSON.stringify({
          accuracy_pct: diag.accuracy_pct,
          alignment_cost: currentPlan.commands.total_cost,
          omitted_count: diag.omitted_count,
          out_of_order_count: diag.out_of_order_count,
        }),
      });
      showToast(
        `Sessão salva no histórico! ${resp.pet.name} agora tem ${resp.pet.progress.sessions_completed} sessões e ${resp.pet.progress.obedience_score}% de obediência.`
      );
    } catch (err) {
      showToast(`Erro ao salvar sessão: ${err.message}`);
    }
  });

  // Executa automaticamente ao abrir para demonstracao imediata
  runPlanner();
});
