/* Pagina de Benchmarks de Escalabilidade — PetQuest */

let benchChart = null;
const SERIES_COLORS = ["#0f766e", "#d97706", "#2563eb", "#7c3aed"];

function renderBenchmark(data) {
  document.getElementById("benchChartTitle").textContent = data.title;

  if (typeof Chart !== "undefined") {
    const ctx = document.getElementById("benchChart");
    if (benchChart) benchChart.destroy();

    const labels = data.rows.map((r) => String(r.size));
    const datasets = data.series.map((s, idx) => ({
      label: s.label,
      data: data.rows.map((r) => r[s.key]),
      borderColor: SERIES_COLORS[idx % SERIES_COLORS.length],
      backgroundColor: SERIES_COLORS[idx % SERIES_COLORS.length] + "26",
      tension: 0.25,
      fill: idx === 0,
      pointRadius: 4,
      borderWidth: 2.5,
    }));

    benchChart = new Chart(ctx, {
      type: "line",
      data: { labels, datasets },
      options: {
        responsive: true,
        plugins: { legend: { position: "bottom" } },
        scales: {
          x: { title: { display: true, text: data.unit_label } },
          y: { beginAtZero: true, title: { display: true, text: "Tempo (ms)" } },
        },
      },
    });
  }

  if (!data.rows.length) {
    document.getElementById("benchTableWrap").innerHTML = "<p style='padding:12px;'>Sem dados.</p>";
    return;
  }

  const keys = Object.keys(data.rows[0]);
  const head = keys.map((k) => `<th>${escapeHtml(k)}</th>`).join("");
  const body = data.rows
    .map((r) => {
      const tds = keys
        .map((k) => {
          const val = r[k];
          if (typeof val === "boolean") return `<td>${val ? "✅" : "❌"}</td>`;
          return `<td>${val === null || val === undefined ? "—" : escapeHtml(val)}</td>`;
        })
        .join("");
      return `<tr>${tds}</tr>`;
    })
    .join("");

  document.getElementById("benchTableWrap").innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

async function executeBenchmark() {
  const algorithm = document.getElementById("benchAlgo").value;
  const seed = Number(document.getElementById("benchSeed").value) || 42;
  const btn = document.getElementById("btnRunBench");
  btn.disabled = true;
  btn.textContent = "⏳ Executando...";
  try {
    const data = await apiRequest("/api/benchmark", {
      method: "POST",
      body: JSON.stringify({ algorithm, seed }),
    });
    renderBenchmark(data);
    showToast("Benchmark concluído!");
  } catch (err) {
    showToast(`Erro no benchmark: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "📊 Executar Benchmark";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btnRunBench").addEventListener("click", executeBenchmark);
  document.getElementById("benchAlgo").addEventListener("change", executeBenchmark);
  executeBenchmark();
});
