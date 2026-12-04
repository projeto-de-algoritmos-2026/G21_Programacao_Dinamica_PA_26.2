/* Pagina de Comparacoes — Iterativo vs Recursivo & PD vs Guloso */

let cmpTimeChart = null;
let cmpQualityChart = null;

function renderCompareCharts(data) {
  if (typeof Chart === "undefined") return;

  const tCtx = document.getElementById("cmpTimeChart");
  if (cmpTimeChart) cmpTimeChart.destroy();
  cmpTimeChart = new Chart(tCtx, {
    type: "bar",
    data: {
      labels: ["Intervalos c/ Peso (n=40)", "Mochila 0/1 (n=22)", "LIS (n=200)"],
      datasets: [
        {
          label: "PD Iterativa (ms)",
          data: [
            data.weighted_interval.iterative_metrics.elapsed_ms,
            data.knapsack.iterative_metrics.elapsed_ms,
            data.lis.dp_metrics.elapsed_ms,
          ],
          backgroundColor: "#0f766e",
          borderRadius: 6,
        },
        {
          label: "Recursiva Memo / O(n log n) (ms)",
          data: [
            data.weighted_interval.recursive_metrics.elapsed_ms,
            data.knapsack.recursive_metrics.elapsed_ms,
            data.lis.patience_metrics.elapsed_ms,
          ],
          backgroundColor: "#d97706",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
      scales: { y: { beginAtZero: true } },
    },
  });

  const qCtx = document.getElementById("cmpQualityChart");
  if (cmpQualityChart) cmpQualityChart.destroy();
  cmpQualityChart = new Chart(qCtx, {
    type: "bar",
    data: {
      labels: ["Intervalos (pts)", "Mochila 0/1 (pts)", "Selos 60g (porções, menor=melhor)"],
      datasets: [
        {
          label: "Programação Dinâmica (Ótimo)",
          data: [
            data.weighted_interval.iterative_weight,
            data.knapsack.iterative_value,
            data.stamps.dp_portions,
          ],
          backgroundColor: "#14b8a6",
          borderRadius: 6,
        },
        {
          label: "Heurística Gulosa",
          data: [
            data.weighted_interval.greedy_weight,
            data.knapsack.greedy_value,
            data.stamps.greedy_portions,
          ],
          backgroundColor: "#94a3b8",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
      scales: { y: { beginAtZero: true } },
    },
  });
}

function renderCompareCards(data) {
  const wi = data.weighted_interval;
  const kn = data.knapsack;
  const lis = data.lis;
  const st = data.stamps;

  document.getElementById("cmpDetails").innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Interval Scheduling com Peso (n=${wi.n})</h3>
          <p class="card-subtitle">Equivalência exata entre Iterativo e Recursivo Memoizado.</p>
        </div>
        <span class="pill pill-green">${wi.iterative_weight} pts</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Abordagem</th><th>Valor</th><th>Tempo (ms)</th><th>Comp.</th><th>Estados / Cache</th></tr></thead>
          <tbody>
            <tr><td><strong>PD Iterativa</strong></td><td>${wi.iterative_weight}</td><td>${wi.iterative_metrics.elapsed_ms}</td><td>${wi.iterative_metrics.comparisons}</td><td>${wi.iterative_metrics.memory_states} estados</td></tr>
            <tr><td><strong>PD Recursiva Memo</strong></td><td>${wi.recursive_weight}</td><td>${wi.recursive_metrics.elapsed_ms}</td><td>${wi.recursive_metrics.comparisons}</td><td>${wi.recursive_metrics.cache_hits} hits · prof. ${wi.recursive_metrics.max_recursion_depth}</td></tr>
            <tr><td>Guloso (Término)</td><td>${wi.greedy_weight}</td><td>${wi.greedy_metrics.elapsed_ms}</td><td>${wi.greedy_metrics.comparisons}</td><td>−${wi.iterative_weight - wi.greedy_weight} pts</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Mochila 0/1 sem Quebra (n=${kn.n}, W=${kn.capacity_g}g)</h3>
          <p class="card-subtitle">Top-Down memoizado economiza estados inalcançáveis da tabela 2D.</p>
        </div>
        <span class="pill pill-green">${kn.iterative_value} pts</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Abordagem</th><th>Valor</th><th>Tempo (ms)</th><th>Estados</th><th>Observação</th></tr></thead>
          <tbody>
            <tr><td><strong>PD Iterativa 2D</strong></td><td>${kn.iterative_value}</td><td>${kn.iterative_metrics.elapsed_ms}</td><td>${kn.iterative_metrics.memory_states}</td><td>Tabela completa</td></tr>
            <tr><td><strong>PD Recursiva Memo</strong></td><td>${kn.recursive_value}</td><td>${kn.recursive_metrics.elapsed_ms}</td><td>${kn.recursive_metrics.memory_states}</td><td>${kn.recursive_metrics.states_saved_pct}% estados poupados</td></tr>
            <tr><td>Guloso (Valor/Peso)</td><td>${kn.greedy_value}</td><td>${kn.greedy_metrics.elapsed_ms}</td><td>—</td><td>−${kn.iterative_value - kn.greedy_value} pts</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">LIS — Progressão de Exercícios (n=${lis.n})</h3>
          <p class="card-subtitle">Contraste entre PD quadrática clássica e busca binária iterativa.</p>
        </div>
        <span class="pill pill-blue">Tam. ${lis.dp_length}</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Variante Iterativa</th><th>Tamanho</th><th>Tempo (ms)</th><th>Comparações</th></tr></thead>
          <tbody>
            <tr><td><strong>PD Iterativa O(n²)</strong></td><td>${lis.dp_length}</td><td>${lis.dp_metrics.elapsed_ms}</td><td>${lis.dp_metrics.comparisons}</td></tr>
            <tr><td><strong>Patience O(n log n)</strong></td><td>${lis.patience_length}</td><td>${lis.patience_metrics.elapsed_ms}</td><td>${lis.patience_metrics.comparisons}</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Problema dos Selos — Contraexemplo (Meta ${st.target}g)</h3>
          <p class="card-subtitle">Porções [10g, 30g, 40g]: a escolha gulosa não é ótima.</p>
        </div>
        <span class="pill pill-amber">PD: ${st.dp_portions} vs Guloso: ${st.greedy_portions}</span>
      </div>
      <div class="stack" style="gap:10px;">
        <div class="callout callout-success">
          <strong>PD Iterativa:</strong> ${st.dp_breakdown.map((b) => `${b.count}× ${b.size}g`).join(" + ")} = <strong>${st.dp_portions} porções</strong> (${st.dp_metrics.elapsed_ms} ms)
        </div>
        <div class="callout callout-warn">
          <strong>Guloso:</strong> ${st.greedy_breakdown.map((b) => `${b.count}× ${b.size}g`).join(" + ")} = <strong>${st.greedy_portions} porções</strong> (${st.greedy_metrics.elapsed_ms} ms)
        </div>
      </div>
    </div>
  `;
}

async function runComparison() {
  const seed = Number(document.getElementById("cmpSeed").value) || 42;
  try {
    const data = await apiRequest(`/api/compare?seed=${seed}`);
    renderCompareCharts(data);
    renderCompareCards(data);
  } catch (err) {
    showToast(`Erro na comparação: ${err.message}`);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btnRunCompare").addEventListener("click", runComparison);
  runComparison();
});
