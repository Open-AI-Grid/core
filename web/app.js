const state = {
  tasks: [],
  modelCatalog: null,
  lastModelsRefreshMs: 0,
};

const byId = (id) => document.getElementById(id);

function fmtSeconds(s) {
  const total = Math.floor(Number(s || 0));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const sec = total % 60;
  return `${h}h ${m}m ${sec}s`;
}

function setStatus(text, ok = true) {
  const el = byId("connectionStatus");
  el.textContent = text;
  el.style.color = ok ? "#3dd6a0" : "#ff5a66";
}

async function fetchJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(msg || `Request failed: ${res.status}`);
  }
  return res.json();
}

async function refreshInfo() {
  try {
    const info = await fetchJson("/info");
    const stats = info.stats || {};
    const gpu = stats.gpu || {};
    byId("uptime").textContent = fmtSeconds(stats.uptime_seconds || info.uptime_seconds || 0);
    byId("cpu").textContent = `${(stats.cpu_percent || 0).toFixed(1)}%`;
    byId("memory").textContent = `${(stats.memory_percent || 0).toFixed(1)}%`;
    byId("completed").textContent = String(stats.tasks_completed || 0);
    byId("gpu").textContent = gpu.available ? (gpu.name || "CUDA") : "Not available";
    byId("gpuLoad").textContent = gpu.available ? `${(gpu.load_percent || 0).toFixed(1)}%` : "N/A";
    byId("gpuMem").textContent = gpu.available
      ? `${(gpu.memory_percent || 0).toFixed(1)}% (${(gpu.memory_reserved_mb || 0).toFixed(0)} / ${(gpu.memory_total_mb || 0).toFixed(0)} MB)`
      : "N/A";

    const runtime = stats.llm_runtime || {};
    const modelInUse = runtime.last_used_model || runtime.default_model || "Unknown";
    byId("activeModel").textContent = modelInUse;
    byId("nodeMeta").textContent = `${info.name} • ${info.node_id} • ${info.host}:${info.port}`;
    setStatus("Connected", true);
  } catch (error) {
    setStatus("Disconnected", false);
    byId("nodeMeta").textContent = `Error: ${error.message}`;
  }
}

function updateModelSelect(options, defaultModel) {
  const select = byId("modelSelect");
  const current = select.value;
  const values = options && options.length > 0 ? options : [defaultModel || "mistral:latest"];

  select.innerHTML = values
    .map((name) => `<option value="${name}">${name}</option>`)
    .join("");

  if (values.includes(current)) {
    select.value = current;
  } else if (defaultModel && values.includes(defaultModel)) {
    select.value = defaultModel;
  }
}

async function refreshModels(force = false) {
  const now = Date.now();
  if (!force && now - state.lastModelsRefreshMs < 30000) {
    return;
  }

  try {
    const catalog = await fetchJson("/models");
    state.modelCatalog = catalog;
    state.lastModelsRefreshMs = now;

    const available = catalog.available_models || [];
    const defaultModel = catalog.default_model || "mistral:latest";
    const inUse = catalog.last_used_model || defaultModel;

    updateModelSelect(available, defaultModel);
    byId("activeModel").textContent = inUse;
    byId("modelMeta").textContent = `${catalog.backend || "unknown"} backend • default ${defaultModel} • ${available.length} model(s) visible`;
  } catch (error) {
    byId("modelMeta").textContent = `Model catalog unavailable: ${error.message}`;
  }
}

async function refreshPeers() {
  try {
    const data = await fetchJson("/peers");
    const peersObj = data.peers || {};
    const peers = Object.values(peersObj);
    byId("peerSummary").textContent = `${data.stats?.online || 0} online / ${data.stats?.total || 0} total`;

    const list = byId("peerList");
    if (peers.length === 0) {
      list.innerHTML = '<div class="task-item muted">No peers discovered yet.</div>';
      return;
    }

    list.innerHTML = peers.slice(0, 8).map((p) => `
      <div class="task-item">
        <strong>${p.name || "Unnamed"}</strong>
        <div class="mono muted">${p.host}:${p.port} • ${p.node_id}</div>
      </div>
    `).join("");
  } catch (error) {
    byId("peerSummary").textContent = `Error: ${error.message}`;
  }
}

async function refreshTasks() {
  const container = byId("tasks");

  if (state.tasks.length === 0) {
    container.innerHTML = '<div class="task-item muted">No task submitted from this dashboard yet.</div>';
    return;
  }

  try {
    const taskStates = await Promise.all(
      state.tasks.slice(0, 8).map(async (id) => {
        const data = await fetchJson(`/tasks/${id}`);
        return { id, ...data };
      })
    );

    container.innerHTML = taskStates.map((t) => {
      const output = t.output ? JSON.stringify(t.output).slice(0, 120) : "-";
      return `
        <div class="task-item">
          <strong>${t.status || "unknown"}</strong>
          <div class="mono muted">${t.task_id}</div>
          <div class="mono">${output}</div>
        </div>
      `;
    }).join("");
  } catch (error) {
    container.innerHTML = `<div class="task-item muted">Error: ${error.message}</div>`;
  }
}

async function submitTask(payload) {
  const res = await fetchJson("/tasks", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  state.tasks.unshift(res.task_id);
  byId("submitResult").textContent = `Submitted: ${res.task_id}`;
  await refreshTasks();
}

function setupTabs() {
  const tabs = [...document.querySelectorAll(".tab")];
  const dataForm = byId("dataTaskForm");
  const llmForm = byId("llmTaskForm");

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");

      const isData = tab.dataset.tab === "data";
      dataForm.classList.toggle("hidden", !isData);
      llmForm.classList.toggle("hidden", isData);
    });
  });
}

function setupForms() {
  byId("dataTaskForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const inputData = JSON.parse(byId("dataInput").value);
      const params = JSON.parse(byId("dataParams").value);
      await submitTask({
        task_type: "data_processing",
        operation: byId("operation").value,
        input_data: inputData,
        parameters: params,
      });
    } catch (error) {
      byId("submitResult").textContent = `Submit failed: ${error.message}`;
    }
  });

  byId("llmTaskForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const customModel = (byId("modelCustom").value || "").trim();
      const selectedModel = byId("modelSelect").value;
      await submitTask({
        task_type: "llm_inference",
        prompt: byId("prompt").value,
        model: customModel || selectedModel || "mistral:latest",
        max_tokens: Number(byId("maxTokens").value || 256),
        require_gpu: byId("requireGpu").checked,
      });
    } catch (error) {
      byId("submitResult").textContent = `Submit failed: ${error.message}`;
    }
  });
}

async function tick() {
  await Promise.all([refreshInfo(), refreshPeers(), refreshTasks(), refreshModels(false)]);
}

async function init() {
  setupTabs();
  setupForms();
  await refreshModels(true);
  await tick();
  setInterval(tick, 3000);
}

init();
