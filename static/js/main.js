/* Utilitarios compartilhados do frontend PetQuest */

const COMMAND_LABELS = {
  sentar: "Sentar",
  ficar: "Ficar",
  deitar: "Deitar",
  vir: "Vir",
  dar_pata: "Dar a Pata",
  girar: "Girar",
  junto: "Junto",
  buscar: "Buscar",
  pular: "Pular",
  rolar: "Rolar",
  esperar: "Esperar",
  devolver: "Devolver",
};

const COMMAND_ICONS = {
  sentar: "🐕",
  ficar: "✋",
  deitar: "🛌",
  vir: "📣",
  dar_pata: "🐾",
  girar: "🔄",
  junto: "🦮",
  buscar: "🎾",
  pular: "⬆️",
  rolar: "🌀",
  esperar: "⏳",
  devolver: "🤝",
};

function formatCommand(code) {
  if (!code) return "—";
  return COMMAND_LABELS[code] || code.replace(/_/g, " ");
}

function commandIcon(code) {
  return COMMAND_ICONS[code] || "🐾";
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message, duration = 3000) {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s ease";
    setTimeout(() => el.remove(), 260);
  }, duration);
}

function updateRunCounter(val) {
  const el = document.getElementById("globalRunCounter");
  if (el && typeof val === "number") {
    el.textContent = String(val);
  }
}

async function apiRequest(url, options = {}) {
  const cfg = {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  };
  const resp = await fetch(url, cfg);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.error || `Erro HTTP ${resp.status}`);
  }
  if (typeof data.runs_count === "number") {
    updateRunCounter(data.runs_count);
  }
  return data;
}

document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => {
      const isOpen = sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(isOpen));
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && sidebar.classList.contains("open")) {
        sidebar.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }
  fetch("/api/health")
    .then((r) => r.json())
    .then((d) => updateRunCounter(d.runs_count))
    .catch(() => {});

  const shutdownBtn = document.getElementById("btnShutdownServer");
  if (shutdownBtn) {
    shutdownBtn.addEventListener("click", async () => {
      if (!confirm("Deseja encerrar o servidor local do PetQuest?")) return;
      shutdownBtn.disabled = true;
      shutdownBtn.textContent = "⏳ Encerrando...";
      try {
        await apiRequest("/api/shutdown", { method: "POST" });
      } catch (_err) {
        // Servidor pode encerrar a conexao imediatamente
      }
      document.body.innerHTML = `
        <main style="min-height:100vh; display:grid; place-items:center; padding:24px; background:#f6f8f7;">
          <div class="card" style="max-width:480px; text-align:center; padding:32px;">
            <div style="font-size:3rem; margin-bottom:10px;">🐾</div>
            <h1 style="margin:0 0 8px; font-size:1.35rem; color:#0f766e;">Servidor PetQuest encerrado</h1>
            <p style="margin:0; color:#526661;">
              A aplicação foi finalizada com segurança. Você já pode fechar esta aba do navegador.
            </p>
          </div>
        </main>`;
    });
  }
});
