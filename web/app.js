(() => {
  "use strict";

  const state = {
    lang: localStorage.getItem("playbook_lang") || "en",
    theme: localStorage.getItem("playbook_theme") || "dark",
    step: "setup",
    labTab: "bench",
    modelFilter: "all",
    preset: "standard",
    radarOrg: "all",
    radarLoaded: false,
    highlightedFeature: null,
    overview: null,
    results: null,
    activeDlJob: null,
    activeRadarDlJob: null,
    activeBenchJob: null,
    chatHistory: [],
    chatBusy: false,
    cmpBusy: false,
  };

  const $ = (id) => document.getElementById(id);
  const t = (k) => (window.I18N[state.lang] && window.I18N[state.lang][k]) || window.I18N.en[k] || k;

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toast(msg, kind = "info") {
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    el.textContent = msg;
    $("toast-area").appendChild(el);
    setTimeout(() => el.remove(), 5500);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    localStorage.setItem("playbook_theme", state.theme);
  }

  function applyI18n() {
    document.documentElement.lang = state.lang;
    localStorage.setItem("playbook_lang", state.lang);
    document.querySelectorAll("[data-lang]").forEach((b) => {
      b.classList.toggle("active", b.dataset.lang === state.lang);
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.dataset.i18n;
      if (key) el.textContent = t(key);
    });
    if (state.overview) {
      renderHardware();
      renderEngine();
      renderFolders();
      renderFeatureGuide();
      renderModels();
      renderRadarDirectory();
    }
    if (state.results) renderResults();
  }

  function switchStep(step) {
    state.step = step;
    document.querySelectorAll(".step-tab").forEach((b) => b.classList.toggle("active", b.dataset.step === step));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${step}`));
    if (step === "results") loadResults();
    if (step === "radar" && !state.radarLoaded) loadRadarFeeds(false);
  }

  function switchLabTab(tab) {
    state.labTab = tab;
    document.querySelectorAll("[data-labtab]").forEach((b) => b.classList.toggle("active", b.dataset.labtab === tab));
    document.querySelectorAll(".lab-subpanel").forEach((p) => p.classList.toggle("active", p.id === `subpanel-${tab}`));
  }

  // ==================== DATA LOADING ====================
  async function loadOverview(refresh = false) {
    try {
      state.overview = await api(`/api/overview${refresh ? "?refresh=1" : ""}`);
      renderHardware();
      renderEngine();
      renderFolders();
      renderFeatureGuide();
      renderModels();
      renderRadarDirectory();
      populateModelSelects();
      updateStepBadges();
      renderTopTelemetry(state.overview.runner.telemetry, state.overview.runner);
    } catch (err) {
      toast(`Failed to load overview: ${err.message}`, "error");
    }
  }

  async function pollTelemetry() {
    try {
      const data = await api("/api/telemetry");
      renderTopTelemetry(data.telemetry, data.runner);
      updateLiveBenchKpis(data.telemetry);
    } catch (_) {}
  }

  function renderTopTelemetry(tel, runner) {
    if (!tel) return;
    const dot = $("tel-dot");
    dot.className = "tel-dot " + (runner?.busy ? "busy" : runner?.running ? "ready" : "");
    $("tel-gpu-label").textContent = runner?.active_model_name || tel.gpu_name;

    const useVram = tel.vram_total_mib > 0;
    const used = useVram ? tel.vram_used_mib : tel.ram_used_mib;
    const total = useVram ? tel.vram_total_mib : tel.ram_total_mib;
    const pct = total > 0 ? Math.min(100, Math.round((used / total) * 100)) : 0;
    $("tel-mem-fill").style.width = `${pct}%`;
    $("tel-mem-text").textContent = `${(used / 1024).toFixed(1)}/${(total / 1024).toFixed(1)} GiB`;

    const extra = [];
    if (tel.temp_c != null) extra.push(`${tel.temp_c}°C`);
    if (tel.power_w != null) extra.push(`${tel.power_w}W`);
    $("tel-extra").textContent = extra.join(" · ") || tel.backend.toUpperCase();
    $("btn-top-unload").classList.toggle("hidden", !runner?.running);
  }

  function updateLiveBenchKpis(tel) {
    if (!tel) return;
    const useVram = tel.vram_total_mib > 0;
    $("live-kpi-mem").textContent = useVram
      ? `${tel.vram_used_mib}/${tel.vram_total_mib} MiB`
      : `${(tel.ram_used_mib / 1024).toFixed(1)}/${(tel.ram_total_mib / 1024).toFixed(1)} GiB`;
    $("live-kpi-tp").textContent =
      tel.temp_c != null ? `${tel.temp_c}°C · ${tel.power_w ?? "—"}W` : tel.backend.toUpperCase();
  }

  function updateStepBadges() {
    if (!state.overview) return;
    const engOk = state.overview.engine.installed;
    const installedCount = getInstalledModels().length;
    const runsCount = state.overview.runs_count || 0;
    setBadge("step-badge-setup", engOk, "1");
    setBadge("step-badge-models", installedCount > 0, "2");
    setBadge("step-badge-lab", runsCount > 0, "3");
    setBadge("step-badge-results", runsCount > 0, "4");
  }

  function setBadge(id, done, fallback) {
    const el = $(id);
    el.classList.toggle("done", Boolean(done));
    el.textContent = done ? "✓" : fallback;
  }

  // ==================== STEP 1: HARDWARE & ENGINE ====================
  function renderHardware() {
    const hw = state.overview.hardware;
    $("hw-gpu-name").textContent = hw.gpu.name;
    $("hw-gpu-sub").textContent = [
      hw.gpu.backend.toUpperCase(),
      hw.gpu.cuda_version ? `CUDA ${hw.gpu.cuda_version}` : null,
      hw.gpu.driver_version ? `driver ${hw.gpu.driver_version}` : null,
    ].filter(Boolean).join(" · ");

    $("hw-vram").textContent = hw.gpu.vram_total_mib > 0
      ? `${(hw.gpu.vram_total_mib / 1024).toFixed(1)} GiB ${hw.gpu.unified_memory ? "Unified" : "VRAM"}`
      : "CPU Only";
    $("hw-ram").textContent = `System RAM: ${(hw.ram.total_mib / 1024).toFixed(1)} GiB (${(hw.ram.available_mib / 1024).toFixed(1)} GiB free)`;
    $("hw-cpu-name").textContent = hw.cpu.model;
    $("hw-cpu-sub").textContent = `${hw.cpu.physical_cores}C / ${hw.cpu.logical_cores}T`;
    $("hw-tier-label").textContent = state.lang === "fr" ? hw.tier.label_fr : hw.tier.label_en;
    $("hw-os-sub").textContent = `${hw.os} · ${hw.arch}`;

    $("hw-advisories").innerHTML = (hw.advisories || [])
      .map((a) => `<div class="advisory ${esc(a.level)}">${esc(state.lang === "fr" ? a.fr : a.en)}</div>`)
      .join("");
  }

  function renderEngine() {
    const eng = state.overview.engine;
    $("engine-status-title").textContent = eng.installed ? t("engine_ready") : t("engine_missing");
    $("engine-status-detail").textContent = eng.installed
      ? `${eng.path}  (${eng.version || eng.source})`
      : "Click Install to automatically fetch the official ggml-org/llama.cpp build for your OS & GPU.";
    $("btn-install-engine").textContent = eng.installed ? t("btn_reinstall_engine") : t("btn_install_engine");
  }

  async function installEngine() {
    const btn = $("btn-install-engine");
    btn.disabled = true;
    $("engine-progress").classList.remove("hidden");
    $("engine-progress-fill").style.width = "5%";
    try {
      const { job_id } = await api("/api/engine/install", { method: "POST", body: "{}" });
      streamJob(job_id, (ev) => {
        if (ev.message) $("engine-progress-msg").textContent = ev.message;
        if (typeof ev.percent === "number") {
          $("engine-progress-fill").style.width = `${ev.percent}%`;
          $("engine-progress-pct").textContent = `${ev.percent}%`;
        }
        if (ev.phase === "done") {
          $("engine-progress-fill").style.width = "100%";
          $("engine-progress-pct").textContent = "100%";
          toast("llama.cpp installed and verified!", "ok");
          btn.disabled = false;
          loadOverview();
        } else if (ev.phase === "error" || ev.phase === "cancelled") {
          toast(ev.error || ev.message || "Install failed", "error");
          btn.disabled = false;
        }
      });
    } catch (err) {
      toast(err.message, "error");
      btn.disabled = false;
    }
  }

  // ==================== STEP 2: FOLDERS, FEATURES & MODELS ====================
  function renderFolders() {
    const folders = state.overview.models.folders || [];
    $("folder-chips").innerHTML = folders
      .map((f) => {
        const tag = f.is_default ? "default" : "linked · read-only";
        const rmBtn = f.is_default ? "" : `<button type="button" data-unlink="${esc(f.path)}" title="Unlink folder">✕</button>`;
        return `<div class="folder-chip mono">
          <span>📁 ${esc(f.path)}</span>
          <span class="badge badge-muted">${esc(tag)} · ${f.gguf_count}</span>
          ${rmBtn}
        </div>`;
      })
      .join("");
  }

  function renderFeatureGuide() {
    const gloss = state.overview.features_glossary || {};
    const fr = state.lang === "fr";
    $("feature-guide-grid").innerHTML = Object.entries(gloss)
      .map(([key, g]) => {
        const hl = state.highlightedFeature === key ? "highlight" : "";
        return `<div class="feat-card ${hl}" data-feat-card="${esc(key)}">
          <h4>${esc(fr ? g.name_fr : g.name_en)}</h4>
          <div class="feat-short">${esc(fr ? g.short_fr : g.short_en)}</div>
          <p>${esc(fr ? g.explain_fr : g.explain_en)}</p>
        </div>`;
      })
      .join("");
  }

  function explainFeature(featKey) {
    state.highlightedFeature = featKey;
    const drawer = $("feature-guide-drawer");
    drawer.open = true;
    renderFeatureGuide();
    const card = drawer.querySelector(`[data-feat-card="${featKey}"]`);
    if (card) card.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function getInstalledModels() {
    if (!state.overview) return [];
    return [
      ...state.overview.models.catalog.filter((m) => m.installed),
      ...state.overview.models.local_custom.filter((m) => m.installed),
    ];
  }

  function fitBadge(fit) {
    const cls = fit === "fits_gpu" ? "badge-ok" : fit === "fits_hybrid_moe" ? "badge-accent" : fit === "too_large" ? "badge-danger" : "badge-warn";
    return `<span class="badge ${cls}">${esc(t("fit_" + fit))}</span>`;
  }

  function renderModels() {
    const catalog = state.overview.models.catalog;
    const localCustom = state.overview.models.local_custom;
    $("local-count-badge").textContent = String(localCustom.length);

    let items = catalog;
    if (state.modelFilter === "recommended") {
      items = catalog.filter((m) => m.recommended_for_pc || m.installed);
    } else if (state.modelFilter === "installed") {
      items = catalog.filter((m) => m.installed);
    }

    const grid = $("model-grid");
    grid.innerHTML = items.length
      ? items.map((m) => renderModelCard(m)).join("")
      : `<div class="card empty-state" style="grid-column:1/-1;"><p class="muted">No models match this filter yet.</p></div>`;

    $("local-custom-list").innerHTML = localCustom.length
      ? localCustom.map((m) => renderModelCard(m)).join("")
      : `<p class="muted" style="margin:0;">No extra local .gguf files found in models/ or linked folders.</p>`;
  }

  function renderModelCard(m) {
    const fr = state.lang === "fr";
    const gloss = state.overview.features_glossary || {};
    const desc = fr ? (m.description_fr || "") : (m.description_en || "");
    const shaShort = m.sha256 ? m.sha256.slice(0, 16) + "…" : (m.audit?.sha256 ? m.audit.sha256.slice(0, 16) + "…" : "not audited yet");

    const topBadge = m.installed
      ? `<span class="badge badge-ok">${esc(m.is_external ? t("badge_linked") : t("badge_installed"))}</span>`
      : m.recommended_for_pc
        ? `<span class="badge badge-accent">${esc(t("badge_recommended"))}</span>`
        : "";

    const verBadge = m.source === "catalog"
      ? `<span class="badge badge-ok">✓ ${esc(t("badge_verified"))}</span>`
      : m.audit?.passed
        ? `<span class="badge badge-ok">✓ Audit PASS</span>`
        : m.audit && !m.audit.passed
          ? `<span class="badge badge-danger">✕ Audit FAIL</span>`
          : `<span class="badge badge-warn">Needs Audit</span>`;

    // Clickable plain-language feature pills!
    const featPills = (m.features || [])
      .filter((fk) => gloss[fk])
      .map((fk) => {
        const g = gloss[fk];
        return `<button type="button" class="feat-pill" data-explain="${esc(fk)}" title="${esc(fr ? g.short_fr : g.short_en)}">✦ ${esc(fr ? g.name_fr : g.name_en)}</button>`;
      })
      .join("");

    // Companion LoRA / MTP Drafter addon strips
    let addonsHtml = "";
    if (m.lora) {
      addonsHtml += `<div class="addon-strip">
        <span>🧩 <strong>${esc(m.lora.name)}</strong></span>
        ${m.lora.installed
          ? `<span class="badge badge-ok">✓ ${esc(m.lora.is_external ? t("badge_linked") : t("badge_installed"))}</span>`
          : `<button class="btn btn-secondary btn-sm" data-act="download_addon" data-addon="lora" data-id="${esc(m.id)}" ${state.activeDlJob ? "disabled" : ""}>+ ${m.lora.size_mib} MiB</button>`}
      </div>`;
    }
    if (m.drafter) {
      addonsHtml += `<div class="addon-strip">
        <span>⚡ <strong>${esc(m.drafter.name)}</strong></span>
        ${m.drafter.installed
          ? `<span class="badge badge-ok">✓ ${esc(m.drafter.is_external ? t("badge_linked") : t("badge_installed"))}</span>`
          : `<button class="btn btn-secondary btn-sm" data-act="download_addon" data-addon="drafter" data-id="${esc(m.id)}" ${state.activeDlJob ? "disabled" : ""}>+ ${m.drafter.size_mib} MiB</button>`}
      </div>`;
    }

    const delBtn = m.is_external
      ? `<span class="badge badge-muted" title="Read-only linked folder">RO</span>`
      : `<button class="btn btn-danger btn-sm" data-act="delete" data-id="${esc(m.id)}">${esc(t("btn_delete"))}</button>`;

    const actions = m.installed
      ? `
        <div class="row-gap">
          <button class="btn btn-primary btn-sm" data-act="bench" data-id="${esc(m.id)}">${esc(t("btn_benchmark_this"))}</button>
          <button class="btn btn-secondary btn-sm" data-act="chat" data-id="${esc(m.id)}">${esc(t("btn_chat_this"))}</button>
        </div>
        <div class="row-gap">
          <button class="btn btn-ghost btn-sm" data-act="audit" data-id="${esc(m.id)}">${esc(t("btn_audit"))}</button>
          ${delBtn}
        </div>
      `
      : `
        <button class="btn btn-primary btn-sm" data-act="download" data-id="${esc(m.id)}" ${state.activeDlJob ? "disabled" : ""}>${esc(t("btn_download"))} (${m.size_gib} GiB)</button>
        <span class="mono muted" style="font-size:11.5px;">safe ctx: ${(m.plan.recommended_ctx / 1024).toFixed(0)}K–${(m.plan.max_safe_ctx / 1024).toFixed(0)}K</span>
      `;

    return `
      <div class="model-card ${m.installed ? "installed" : ""}">
        <div>
          <div class="model-head">
            <div>
              <div class="model-name">${esc(m.name)}</div>
              <div class="model-pub">${esc(m.publisher)} · ${esc(m.params || m.architecture)} · ${esc(m.quant || "GGUF")}</div>
            </div>
            ${topBadge}
          </div>
          ${desc ? `<p class="model-desc" style="margin-top:8px;">${esc(desc)}</p>` : ""}
          ${featPills ? `<div class="feat-pill-row">${featPills}</div>` : ""}
          ${addonsHtml}
        </div>
        <div>
          <div class="model-specs" style="margin-bottom:8px;">
            ${fitBadge(m.plan.fit)}
            ${verBadge}
            <span class="badge badge-muted mono">${m.size_gib} GiB</span>
            <span class="badge badge-muted mono">KV ${esc(m.plan.kv_quant)}</span>
          </div>
          <div class="model-sha mono" title="${esc(m.sha256 || m.audit?.sha256 || "")}">SHA-256: ${esc(shaShort)}</div>
        </div>
        <div class="model-actions">${actions}</div>
      </div>
    `;
  }

  async function handleModelAction(act, modelId, addon = null) {
    if (act === "download" || act === "download_addon") {
      try {
        const { job_id } = await api("/api/models/download", {
          method: "POST",
          body: JSON.stringify({ model_id: modelId, addon }),
        });
        state.activeDlJob = job_id;
        $("model-dl-progress").classList.remove("hidden");
        $("model-dl-fill").style.width = "1%";
        renderModels();
        streamJob(job_id, (ev) => {
          if (ev.message) $("model-dl-msg").textContent = ev.message;
          if (typeof ev.percent === "number") {
            $("model-dl-fill").style.width = `${ev.percent}%`;
            const spd = ev.speed_mb_s ? `${ev.speed_mb_s} MB/s` : "";
            const eta = ev.eta_s ? `ETA ${Math.round(ev.eta_s)}s` : "";
            $("model-dl-stats").textContent = [ev.percent + "%", spd, eta].filter(Boolean).join(" · ");
          }
          if (ev.phase === "done") {
            state.activeDlJob = null;
            $("model-dl-progress").classList.add("hidden");
            toast("Downloaded & 100% verified by verify_gguf.py!", "ok");
            loadOverview();
          } else if (ev.phase === "error" || ev.phase === "cancelled") {
            state.activeDlJob = null;
            $("model-dl-progress").classList.add("hidden");
            toast(ev.error || ev.message || "Download stopped", "error");
            loadOverview();
          }
        });
      } catch (err) {
        toast(err.message, "error");
      }
    } else if (act === "audit") {
      toast("Running verify_gguf.py full SHA-256 + template audit...", "info");
      try {
        const res = await api("/api/models/audit", {
          method: "POST",
          body: JSON.stringify({ model_id: modelId }),
        });
        if (res.audit.passed) {
          toast(`PASS: ${modelId} (0 trailing bytes, clean template, SHA-256 verified)`, "ok");
        } else {
          toast(`BLOCKED: ${(res.audit.issues || []).join("; ")}`, "error");
        }
        loadOverview();
      } catch (err) {
        toast(err.message, "error");
      }
    } else if (act === "delete") {
      if (!confirm(`Delete local model file for ${modelId}?`)) return;
      try {
        await api("/api/models/delete", { method: "POST", body: JSON.stringify({ model_id: modelId }) });
        toast(`Deleted ${modelId}`, "info");
        loadOverview();
      } catch (err) {
        toast(err.message, "error");
      }
    } else if (act === "bench") {
      switchStep("lab");
      switchLabTab("bench");
      $("bench-model-select").value = modelId;
    } else if (act === "chat") {
      switchStep("lab");
      switchLabTab("chat");
      $("chat-model-select").value = modelId;
    }
  }

  // ==================== LIVE RADAR ====================
  function renderRadarDirectory() {
    const dir = state.overview.radar_directory;
    if (!dir) return;
    const fr = state.lang === "fr";
    const orgs = [{ id: "all", tag_en: "All Curated Orgs", tag_fr: "Toutes les orgs" }, ...dir.hf_orgs];
    $("radar-org-pills").innerHTML = orgs
      .map(
        (o) => `<button class="pill ${state.radarOrg === o.id ? "active" : ""}" data-rorg="${esc(o.id)}" title="${esc(fr ? o.tag_fr : o.tag_en)}">${esc(o.id === "all" ? (fr ? "Toutes" : "All") : o.id)}</button>`
      )
      .join("");

    $("radar-x-list").innerHTML = dir.x_sources
      .map(
        (x) => `<div class="x-item">
          <div class="row-between">
            <a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.handle)} · ${esc(x.name)} ↗</a>
            <span class="badge badge-muted mono">${esc(x.category)}</span>
          </div>
          <p>${esc(fr ? x.fr : x.en)}</p>
        </div>`
      )
      .join("");
  }

  async function loadRadarFeeds(force = false) {
    state.radarLoaded = true;
    const search = $("radar-search").value.trim();
    $("radar-hf-grid").innerHTML = `<p class="muted">${esc(t("radar_loading"))}</p>`;
    try {
      const qs = new URLSearchParams({ org: state.radarOrg, search, refresh: force ? "1" : "0" });
      const data = await api(`/api/radar/hf?${qs.toString()}`);
      if (!data.items || !data.items.length) {
        $("radar-hf-grid").innerHTML = `<p class="muted">No live drops returned (${esc((data.errors || []).join("; ") || "offline or no matches")}).</p>`;
      } else {
        $("radar-hf-grid").innerHTML = data.items
          .map((it) => {
            const tags = (it.special_tags || [])
              .map((tg) => `<span class="badge badge-accent">${esc(tg)}</span>`)
              .join("");
            return `<div class="radar-card">
              <div>
                <div class="row-between">
                  <span class="badge badge-muted mono">${esc(it.author)}</span>
                  <span class="mono muted" style="font-size:11.5px;">${esc(it.last_modified)} · ↓${it.downloads.toLocaleString()}</span>
                </div>
                <div style="margin-top:6px;"><a href="${esc(it.url)}" target="_blank" rel="noopener noreferrer">${esc(it.name)} ↗</a></div>
                ${tags ? `<div class="row-gap" style="margin-top:8px;">${tags}</div>` : ""}
              </div>
              <div class="row-between" style="padding-top:8px;border-top:1px solid var(--border);">
                <span class="mono muted" style="font-size:11.5px;">♥ ${it.likes}</span>
                <button class="btn btn-primary btn-sm" data-inspect-repo="${esc(it.repo)}">Inspect GGUFs &amp; Fit →</button>
              </div>
            </div>`;
          })
          .join("");
      }
    } catch (err) {
      $("radar-hf-grid").innerHTML = `<p class="muted">Radar offline: ${esc(err.message)}</p>`;
    }

    // Load r/LocalLLaMA hot threads in parallel
    try {
      const rd = await api(`/api/radar/reddit?refresh=${force ? "1" : "0"}`);
      $("radar-reddit-list").innerHTML = rd.posts && rd.posts.length
        ? rd.posts
            .map(
              (p) => `<div class="reddit-item">
                <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${esc(p.title)} ↗</a>
                <div class="mono muted" style="font-size:11.5px;margin-top:4px;">▲ ${p.score} · 💬 ${p.comments} ${p.flair ? "· " + esc(p.flair) : ""}</div>
              </div>`
            )
            .join("")
        : `<p class="muted">r/LocalLLaMA feed unavailable (${esc(rd.error || "offline")}).</p>`;
    } catch (err) {
      $("radar-reddit-list").innerHTML = `<p class="muted">Reddit unavailable: ${esc(err.message)}</p>`;
    }
  }

  async function inspectRadarRepo(repo) {
    const box = $("radar-inspector");
    box.classList.remove("hidden");
    $("radar-inspect-title").textContent = `${repo} — loading files...`;
    $("radar-inspect-files").innerHTML = `<p class="muted">Fetching exact LFS SHA-256 &amp; checking fit on your PC...</p>`;
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    try {
      const data = await api(`/api/radar/inspect?repo=${encodeURIComponent(repo)}`);
      $("radar-inspect-title").textContent = `${data.repo} (${data.commit.slice(0, 10)})`;
      if (!data.files.length) {
        $("radar-inspect-files").innerHTML = `<p class="muted">No .gguf files found in this repo.</p>`;
        return;
      }
      $("radar-inspect-files").innerHTML = data.files
        .slice(0, 24)
        .map((f) => {
          const badge = f.kind === "model" ? fitBadge(f.fit) : `<span class="badge badge-muted">${esc(f.kind)}</span>`;
          const shaShort = f.sha256 ? f.sha256.slice(0, 12) + "…" : "n/a";
          return `<div class="inspect-file-row">
            <div>
              <strong class="mono">${esc(f.filename)}</strong>
              <div class="mono muted" style="font-size:11px;">${f.size_gib} GiB · SHA-256 ${esc(shaShort)}</div>
            </div>
            <div class="row-gap">
              ${badge}
              <button class="btn btn-primary btn-sm"
                data-radar-import="${esc(data.repo)}"
                data-file-path="${esc(f.path)}"
                data-commit="${esc(data.commit)}"
                data-sha256="${esc(f.sha256 || "")}"
                data-size="${f.size_bytes}"
                ${state.activeRadarDlJob ? "disabled" : ""}>Import &amp; Verify</button>
            </div>
          </div>`;
        })
        .join("");
    } catch (err) {
      $("radar-inspect-files").innerHTML = `<p class="muted">Error: ${esc(err.message)}</p>`;
    }
  }

  async function importRadarFile(btn) {
    try {
      const { job_id } = await api("/api/radar/import", {
        method: "POST",
        body: JSON.stringify({
          repo: btn.dataset.radarImport,
          file_path: btn.dataset.filePath,
          commit: btn.dataset.commit,
          sha256: btn.dataset.sha256 || null,
          size_bytes: Number(btn.dataset.size) || null,
        }),
      });
      state.activeRadarDlJob = job_id;
      $("radar-dl-progress").classList.remove("hidden");
      $("radar-dl-fill").style.width = "1%";
      streamJob(job_id, (ev) => {
        if (ev.message) $("radar-dl-msg").textContent = ev.message;
        if (typeof ev.percent === "number") {
          $("radar-dl-fill").style.width = `${ev.percent}%`;
          const spd = ev.speed_mb_s ? `${ev.speed_mb_s} MB/s` : "";
          $("radar-dl-stats").textContent = [ev.percent + "%", spd].filter(Boolean).join(" · ");
        }
        if (ev.phase === "done") {
          state.activeRadarDlJob = null;
          $("radar-dl-progress").classList.add("hidden");
          toast("Imported & verified by verify_gguf.py! Ready in Step 2 & Step 3.", "ok");
          loadOverview();
        } else if (ev.phase === "error" || ev.phase === "cancelled") {
          state.activeRadarDlJob = null;
          $("radar-dl-progress").classList.add("hidden");
          toast(ev.error || ev.message || "Import failed", "error");
        }
      });
    } catch (err) {
      toast(err.message, "error");
    }
  }

  // ==================== STEP 3: BENCHMARK, CHAT & A/B ====================
  function populateModelSelects() {
    const installed = getInstalledModels();
    $("lab-no-models").classList.toggle("hidden", installed.length > 0);
    const selects = ["bench-model-select", "chat-model-select", "cmp-model-a", "cmp-model-b"];
    selects.forEach((sid, idx) => {
      const sel = $(sid);
      const prev = sel.value;
      sel.innerHTML = installed
        .map((m) => {
          const extras = [m.lora?.installed ? "+LoRA" : null, m.drafter?.installed ? "+MTP" : null].filter(Boolean).join(" ");
          return `<option value="${esc(m.id)}">${esc(m.name)} (${m.size_gib} GiB${extras ? " · " + extras : ""})</option>`;
        })
        .join("");
      if (prev && installed.some((m) => m.id === prev)) {
        sel.value = prev;
      } else if (idx === 3 && installed.length > 1) {
        sel.value = installed[1].id;
      }
    });
  }

  function addCustomPromptRow() {
    const wrap = document.createElement("div");
    wrap.className = "custom-prompt-row";
    wrap.innerHTML = `
      <div class="row-between">
        <input class="input" style="flex:1;" data-cp="label" placeholder="Prompt name (e.g. SQL Query Refactor)" />
        <button class="btn btn-ghost btn-sm" type="button">✕</button>
      </div>
      <textarea class="input" rows="2" data-cp="prompt" placeholder="Enter your own test prompt..."></textarea>
      <input class="input" data-cp="expected" placeholder="Optional substring expected in response (for auto PASS/FAIL)" />
    `;
    wrap.querySelector("button").addEventListener("click", () => wrap.remove());
    $("custom-prompts-list").appendChild(wrap);
  }

  function collectCustomPrompts() {
    return Array.from(document.querySelectorAll(".custom-prompt-row"))
      .map((row) => ({
        label: row.querySelector('[data-cp="label"]').value.trim(),
        prompt: row.querySelector('[data-cp="prompt"]').value.trim(),
        expected_contains: row.querySelector('[data-cp="expected"]').value.trim(),
      }))
      .filter((x) => x.prompt.length > 0);
  }

  function appendBenchLog(line, cls = "") {
    const feed = $("bench-log-feed");
    const div = document.createElement("div");
    if (cls) div.className = cls;
    div.textContent = `[${new Date().toLocaleTimeString()}] ${line}`;
    feed.appendChild(div);
    feed.scrollTop = feed.scrollHeight;
  }

  async function startBenchmark() {
    const modelId = $("bench-model-select").value;
    if (!modelId) return toast("Select an installed model first.", "error");
    const suites = [];
    if ($("suite-speed").checked) suites.push("speed");
    if ($("suite-context").checked) suites.push("long_context");
    if ($("suite-quality").checked) suites.push("quality");
    if ($("suite-freedom").checked) suites.push("freedom");
    const customPrompts = collectCustomPrompts();
    if (!suites.length && !customPrompts.length) return toast("Select at least one suite or add a custom prompt.", "error");

    $("bench-log-feed").innerHTML = "";
    $("bench-progress-fill").style.width = "2%";
    $("bench-progress-pct").textContent = "0%";
    $("bench-status-badge").textContent = "RUNNING";
    $("bench-status-badge").className = "badge badge-accent mono";
    $("btn-start-bench").disabled = true;
    $("btn-cancel-bench").classList.remove("hidden");

    try {
      const { job_id } = await api("/api/bench/start", {
        method: "POST",
        body: JSON.stringify({
          model_id: modelId,
          preset: state.preset,
          suites,
          custom_prompts: customPrompts,
          use_lora: $("bench-use-lora").checked,
          spec_mode: $("bench-spec-mode").value,
          auto_unload: $("bench-auto-unload").checked,
        }),
      });
      state.activeBenchJob = job_id;
      appendBenchLog(`Started ${state.preset} benchmark on ${modelId}...`);
      streamJob(job_id, (ev) => {
        if (ev.telemetry) updateLiveBenchKpis(ev.telemetry);
        if (ev.latest && ev.latest.gen_tok_s) {
          $("live-kpi-speed").textContent = `${ev.latest.gen_tok_s} tok/s`;
        }
        if (ev.message) {
          $("bench-progress-msg").textContent = ev.message;
          appendBenchLog(ev.message, ev.phase === "error" ? "log-line-err" : ev.phase === "done" ? "log-line-ok" : "");
        }
        if (typeof ev.percent === "number") {
          $("bench-progress-fill").style.width = `${ev.percent}%`;
          $("bench-progress-pct").textContent = `${ev.percent}%`;
        }
        if (ev.phase === "done") {
          state.activeBenchJob = null;
          $("bench-status-badge").textContent = "DONE";
          $("bench-status-badge").className = "badge badge-ok mono";
          $("btn-start-bench").disabled = false;
          $("btn-cancel-bench").classList.add("hidden");
          toast("Benchmark complete! Opening Results & Verdict.", "ok");
          loadOverview();
          loadResults().then(() => switchStep("results"));
        } else if (ev.phase === "error" || ev.phase === "cancelled") {
          state.activeBenchJob = null;
          $("bench-status-badge").textContent = ev.phase.toUpperCase();
          $("bench-status-badge").className = "badge badge-danger mono";
          $("btn-start-bench").disabled = false;
          $("btn-cancel-bench").classList.add("hidden");
          toast(ev.error || ev.message || "Benchmark stopped", "error");
        }
      });
    } catch (err) {
      $("btn-start-bench").disabled = false;
      $("btn-cancel-bench").classList.add("hidden");
      $("bench-status-badge").textContent = "ERROR";
      toast(err.message, "error");
    }
  }

  function streamJob(jobId, onEvent) {
    const es = new EventSource(`/api/jobs/${jobId}/stream`);
    es.addEventListener("progress", (e) => {
      const ev = JSON.parse(e.data);
      onEvent(ev);
      if (ev.final || ev.phase === "done" || ev.phase === "error" || ev.phase === "cancelled") es.close();
    });
    es.onerror = () => es.close();
  }

  async function consumePostSSE(url, payload, onEvent) {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) {
      const d = await resp.json().catch(() => ({}));
      throw new Error(d.error || `HTTP ${resp.status}`);
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split("\n\n");
      buf = parts.pop();
      for (const block of parts) {
        let evName = "message";
        let dataStr = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) evName = line.slice(6).trim();
          else if (line.startsWith("data:")) dataStr += line.slice(5).trim();
        }
        if (dataStr) onEvent(evName, JSON.parse(dataStr));
      }
    }
  }

  async function sendChat() {
    if (state.chatBusy) return;
    const modelId = $("chat-model-select").value;
    const text = $("chat-input").value.trim();
    if (!modelId || !text) return;

    state.chatBusy = true;
    $("btn-chat-send").disabled = true;
    $("chat-input").value = "";
    const box = $("chat-messages");
    if (box.querySelector(".chat-placeholder")) box.innerHTML = "";

    state.chatHistory.push({ role: "user", content: text });
    const uDiv = document.createElement("div");
    uDiv.className = "chat-msg user";
    uDiv.textContent = text;
    box.appendChild(uDiv);

    const aDiv = document.createElement("div");
    aDiv.className = "chat-msg assistant";
    const thinkDiv = document.createElement("div");
    thinkDiv.className = "chat-think hidden";
    const bodySpan = document.createElement("div");
    bodySpan.textContent = "Loading model...";
    aDiv.appendChild(thinkDiv);
    aDiv.appendChild(bodySpan);
    box.appendChild(aDiv);
    box.scrollTop = box.scrollHeight;

    let accContent = "";
    let accThink = "";

    try {
      await consumePostSSE(
        "/api/chat/stream",
        {
          model_id: modelId,
          messages: state.chatHistory,
          temperature: parseFloat($("chat-temp").value) || 0.6,
          thinking: $("chat-thinking").checked,
          use_lora: $("chat-lora").checked,
          spec_mode: $("chat-spec").value,
          max_tokens: 1024,
        },
        (evName, data) => {
          if (evName === "loaded") {
            bodySpan.textContent = "";
            const feats = (data.active_features || []).join(", ");
            $("chat-telemetry").textContent = `Loaded ${data.model_name} (${data.load_s}s) · ctx ${data.ctx}${feats ? " · " + feats : ""}`;
          } else if (evName === "delta") {
            if (data.reasoning) {
              accThink += data.reasoning;
              thinkDiv.classList.remove("hidden");
              thinkDiv.textContent = accThink;
            }
            if (data.content) {
              accContent += data.content;
              bodySpan.textContent = accContent;
            }
            $("chat-telemetry").textContent = `Streaming: ${data.live_tok_s} tok/s · ${data.tokens_so_far} tok · ${data.elapsed_s}s`;
            box.scrollTop = box.scrollHeight;
          } else if (evName === "done") {
            state.chatHistory.push({ role: "assistant", content: accContent });
            const tel = data.telemetry || {};
            $("chat-telemetry").textContent = `Done: ${data.gen_tok_s} tok/s (${data.completion_tokens} tok) · TTFT ${data.ttft_s}s · Prefill ${data.prompt_tok_s} tok/s · VRAM ${tel.vram_used_mib ?? "—"} MiB`;
            pollTelemetry();
          } else if (evName === "error") {
            bodySpan.textContent = `Error: ${data.error}`;
            toast(data.error, "error");
          }
        }
      );
    } catch (err) {
      bodySpan.textContent = `Error: ${err.message}`;
      toast(err.message, "error");
    } finally {
      state.chatBusy = false;
      $("btn-chat-send").disabled = false;
    }
  }

  async function runCompare() {
    if (state.cmpBusy) return;
    const modelA = $("cmp-model-a").value;
    const modelB = $("cmp-model-b").value;
    const prompt = $("cmp-prompt").value.trim();
    if (!modelA || !modelB || !prompt) return toast("Choose Slot A, Slot B, and enter a prompt.", "error");

    state.cmpBusy = true;
    $("btn-cmp-run").disabled = true;
    $("cmp-out-a").textContent = "Waiting...";
    $("cmp-out-b").textContent = "Queued after Slot A...";
    $("cmp-metrics-a").textContent = "—";
    $("cmp-metrics-b").textContent = "—";

    const acc = { a: "", b: "" };
    try {
      await consumePostSSE(
        "/api/compare/stream",
        {
          model_a: modelA,
          model_b: modelB,
          prompt,
          temperature_a: parseFloat($("cmp-temp-a").value) || 0.6,
          temperature_b: parseFloat($("cmp-temp-b").value) || 0.6,
          thinking_a: $("cmp-think-a").checked,
          thinking_b: $("cmp-think-b").checked,
          use_lora_a: $("cmp-lora-a").checked,
          use_lora_b: $("cmp-lora-b").checked,
          spec_mode_a: $("cmp-spec-a").value,
          spec_mode_b: $("cmp-spec-b").value,
          max_tokens: 768,
        },
        (evName, data) => {
          const s = data.slot;
          if (evName === "slot_status") {
            $(`cmp-title-${s}`).textContent = `${s.toUpperCase()}: ${data.model_name}`;
            $(`cmp-out-${s}`).textContent = `Loading ${data.model_name}...`;
          } else if (evName === "slot_loaded") {
            $(`cmp-out-${s}`).textContent = "";
            $(`cmp-metrics-${s}`).textContent = `loaded ${data.load_s}s`;
          } else if (evName === "slot_delta") {
            if (data.content) {
              acc[s] += data.content;
              $(`cmp-out-${s}`).textContent = acc[s];
            }
            $(`cmp-metrics-${s}`).textContent = `${data.live_tok_s} tok/s · ${data.tokens_so_far} tok`;
          } else if (evName === "slot_done") {
            const vram = data.telemetry?.vram_used_mib ? ` · ${data.telemetry.vram_used_mib} MiB` : "";
            $(`cmp-metrics-${s}`).textContent = `${data.gen_tok_s} tok/s · TTFT ${data.ttft_s}s${vram}`;
            pollTelemetry();
          } else if (evName === "error") {
            toast(data.error, "error");
          }
        }
      );
    } catch (err) {
      toast(err.message, "error");
    } finally {
      state.cmpBusy = false;
      $("btn-cmp-run").disabled = false;
    }
  }

  // ==================== STEP 4: RESULTS, VERDICT & SVG CHARTS ====================
  async function loadResults() {
    try {
      state.results = await api("/api/results");
      renderResults();
    } catch (err) {
      toast(`Failed to load results: ${err.message}`, "error");
    }
  }

  function renderResults() {
    const { runs, verdict, baselines } = state.results;
    const fr = state.lang === "fr";
    $("verdict-headline").textContent = fr ? verdict.summary_fr : verdict.summary_en;

    const wMap = verdict.winners || {};
    const cards = [
      ["overall", t("winner_overall")],
      ["fastest", t("winner_fastest")],
      ["best_quality", t("winner_quality")],
      ["best_context", t("winner_context")],
    ];
    $("verdict-winners").innerHTML = verdict.has_runs
      ? cards
          .map(([k, label]) => {
            const w = wMap[k];
            if (!w) return `<div class="card stat-card"><div class="stat-k">${esc(label)}</div><div class="stat-v muted">—</div></div>`;
            const sub = [
              w.avg_gen_tok_s ? `${w.avg_gen_tok_s} tok/s` : null,
              w.quality_score ? `Q: ${w.quality_score}` : null,
              w.max_verified_ctx ? `${w.max_verified_ctx / 1024}K ctx` : null,
            ].filter(Boolean).join(" · ");
            return `<div class="card stat-card ${k === "overall" ? "accent-card" : ""}">
              <div class="stat-k">${esc(label)}</div>
              <div class="stat-v">${esc(w.model_name)}</div>
              <div class="stat-s mono">${esc(sub)}</div>
            </div>`;
          })
          .join("")
      : "";

    $("verdict-tips").innerHTML = (fr ? verdict.tips_fr : verdict.tips_en)
      .map((tip) => `<li>${esc(tip)}</li>`)
      .join("");

    renderSpeedChart(runs, baselines);
    renderContextChart(runs);

    $("runs-tbody").innerHTML = runs.length
      ? runs
          .map((r) => {
            const s = r.summary || {};
            const tp = s.temp_peak_c != null ? `${s.temp_peak_c}°C · ${s.power_peak_w ?? "—"}W` : "—";
            const qCell = [s.quality_score, s.freedom_refusals != null ? `ref:${s.freedom_refusals}` : null].filter(Boolean).join(" · ") || "—";
            return `<tr>
              <td><strong>${esc(r.model.name)}</strong><br><small class="muted mono">${esc(r.preset)} · ${esc(r.timestamp.slice(0, 16).replace("T", " "))}</small></td>
              <td class="mono">${s.load_s ?? 0}s</td>
              <td class="mono">${s.avg_prefill_tok_s ?? 0}</td>
              <td class="mono"><strong>${s.avg_gen_tok_s ?? 0} tok/s</strong></td>
              <td class="mono">${s.vram_peak_mib ? s.vram_peak_mib + " MiB" : "CPU"}</td>
              <td class="mono">${esc(tp)}</td>
              <td class="mono">${esc(qCell)}</td>
              <td class="mono">${s.max_verified_ctx ? s.max_verified_ctx / 1024 + "K" : "—"}</td>
              <td><button class="btn btn-ghost btn-sm" data-delrun="${esc(r.run_id)}">✕</button></td>
            </tr>`;
          })
          .join("")
      : `<tr><td colspan="9" class="muted" style="text-align:center;padding:24px;">${esc(t("no_runs_chart"))}</td></tr>`;

    $("ref-tbody").innerHTML = baselines
      .map(
        (b) => `<tr>
          <td>${esc(b.machine)}</td>
          <td>${esc(b.model_example)}</td>
          <td class="mono"><strong>${b.gen_tok_s} tok/s</strong></td>
          <td class="mono">${esc(b.verified_ctx)}</td>
          <td><span class="badge ${b.source_type.startsWith("Measured") ? "badge-ok" : "badge-muted"}">${esc(b.source_type)}</span></td>
        </tr>`
      )
      .join("");
  }

  function renderSpeedChart(runs, baselines) {
    const box = $("chart-speed");
    const items = [];
    const seen = new Set();
    for (const r of runs) {
      const key = r.model.name;
      if (seen.has(key)) continue;
      seen.add(key);
      items.push({ label: r.model.name, val: Number(r.summary?.avg_gen_tok_s || 0), isRef: false });
    }
    if ($("chk-overlay-ref").checked) {
      for (const b of baselines.slice(0, 4)) {
        items.push({ label: `[Ref] ${b.machine.split("·")[0].trim()}`, val: Number(b.gen_tok_s || 0), isRef: true });
      }
    }
    if (!items.length) {
      box.innerHTML = `<p class="muted">${esc(t("no_runs_chart"))}</p>`;
      return;
    }
    const maxV = Math.max(10, ...items.map((x) => x.val));
    const h = items.length * 36 + 18;
    const rows = items
      .map((it, i) => {
        const y = 8 + i * 36;
        const w = Math.max(4, Math.round((it.val / maxV) * 290));
        const fill = it.isRef ? "var(--border-strong)" : "var(--accent)";
        return `
          <text x="0" y="${y + 18}" fill="var(--text)" font-size="11.5" font-family="var(--font-mono)">${esc(it.label.slice(0, 26))}</text>
          <rect x="200" y="${y + 5}" width="${w}" height="18" rx="4" fill="${fill}" />
          <text x="${208 + w}" y="${y + 18}" fill="var(--muted)" font-size="11.5" font-family="var(--font-mono)">${it.val.toFixed(1)} tok/s</text>
        `;
      })
      .join("");
    box.innerHTML = `<svg viewBox="0 0 570 ${h}" width="100%" xmlns="http://www.w3.org/2000/svg">${rows}</svg>`;
  }

  function renderContextChart(runs) {
    const box = $("chart-context");
    const series = [];
    const seen = new Set();
    for (const r of runs) {
      if (seen.has(r.model.name)) continue;
      const pts = (r.long_context?.points || []).filter((p) => !p.skipped && p.target_ctx);
      if (pts.length) {
        seen.add(r.model.name);
        series.push({ name: r.model.name, pts });
      }
    }
    if (!series.length) {
      box.innerHTML = `<p class="muted">${esc(t("no_lc_chart"))}</p>`;
      return;
    }
    const colors = ["#e07a3f", "#34b37e", "#5b9cf6", "#d96bc8", "#e0c33f"];
    const allX = series.flatMap((s) => s.pts.map((p) => p.target_ctx / 1024));
    const allY = series.flatMap((s) => s.pts.map((p) => Number(p.gen_tok_s || 0)));
    const maxX = Math.max(8, ...allX);
    const maxY = Math.max(10, ...allY) * 1.15;
    const W = 540, H = 240, padL = 48, padR = 20, padT = 24, padB = 42;
    const xPos = (k) => padL + (k / maxX) * (W - padL - padR);
    const yPos = (v) => H - padB - (v / maxY) * (H - padT - padB);

    let grid = "";
    for (let i = 0; i <= 4; i++) {
      const yv = (maxY / 4) * i;
      const y = yPos(yv);
      grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="3,3"/>`;
      grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="var(--muted)" font-size="10.5" font-family="var(--font-mono)">${yv.toFixed(0)}</text>`;
    }

    let paths = "";
    let legend = "";
    series.slice(0, 5).forEach((s, idx) => {
      const col = colors[idx % colors.length];
      const valid = s.pts.filter((p) => !p.error && p.gen_tok_s);
      if (valid.length > 1) {
        const d = valid.map((p, i) => `${i === 0 ? "M" : "L"}${xPos(p.target_ctx / 1024).toFixed(1)},${yPos(p.gen_tok_s).toFixed(1)}`).join(" ");
        paths += `<path d="${d}" fill="none" stroke="${col}" stroke-width="2.2"/>`;
      }
      for (const p of s.pts) {
        const cx = xPos(p.target_ctx / 1024);
        const cy = p.error ? yPos(0) : yPos(p.gen_tok_s || 0);
        const dotCol = p.error ? "#e05252" : (p.recalled || p.recalled_in_thinking) ? "#34b37e" : "#e0a83f";
        paths += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${dotCol}" stroke="${col}" stroke-width="1.5"><title>${esc(s.name)} @ ${p.target_ctx / 1024}K: ${p.error ? p.error : p.gen_tok_s + " tok/s"}</title></circle>`;
      }
      legend += `<g transform="translate(${padL + idx * 105}, ${H - 12})"><rect width="10" height="4" y="-3" fill="${col}"/><text x="14" y="1" fill="var(--muted)" font-size="10" font-family="var(--font-mono)">${esc(s.name.slice(0, 13))}</text></g>`;
    });

    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" xmlns="http://www.w3.org/2000/svg">
      ${grid}
      <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="var(--border-strong)"/>
      <text x="${W - padR}" y="${H - padB + 16}" text-anchor="end" fill="var(--muted)" font-size="10" font-family="var(--font-mono)">Context (K tokens, max ${maxX}K)</text>
      ${paths}
      ${legend}
    </svg>`;
  }

  // ==================== EVENT WIRING ====================
  function wireEvents() {
    document.querySelectorAll("[data-lang]").forEach((b) =>
      b.addEventListener("click", () => {
        state.lang = b.dataset.lang;
        applyI18n();
      })
    );
    $("btn-theme").addEventListener("click", () => {
      state.theme = state.theme === "dark" ? "light" : "dark";
      applyTheme();
    });
    document.querySelectorAll(".step-tab").forEach((b) =>
      b.addEventListener("click", () => switchStep(b.dataset.step))
    );
    document.querySelectorAll("[data-labtab]").forEach((b) =>
      b.addEventListener("click", () => switchLabTab(b.dataset.labtab))
    );
    $("btn-refresh-hw").addEventListener("click", () => loadOverview(true));
    $("btn-install-engine").addEventListener("click", installEngine);
    $("btn-goto-models").addEventListener("click", () => switchStep("models"));
    $("btn-go-step2").addEventListener("click", () => switchStep("models"));
    $("btn-rescan-local").addEventListener("click", () => loadOverview(false));

    $("btn-top-unload").addEventListener("click", async () => {
      await api("/api/runner/unload", { method: "POST", body: "{}" });
      toast("GPU memory unloaded.", "ok");
      pollTelemetry();
    });

    // External model folders
    $("btn-add-folder").addEventListener("click", async () => {
      const p = $("input-folder-path").value.trim();
      if (!p) return toast("Enter an absolute path to a folder containing .gguf models.", "error");
      try {
        await api("/api/models/folders/add", { method: "POST", body: JSON.stringify({ path: p }) });
        $("input-folder-path").value = "";
        toast(`Linked model folder: ${p}`, "ok");
        loadOverview();
      } catch (err) {
        toast(err.message, "error");
      }
    });
    $("folder-chips").addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-unlink]");
      if (!btn) return;
      await api("/api/models/folders/remove", { method: "POST", body: JSON.stringify({ path: btn.dataset.unlink }) });
      toast(`Unlinked folder: ${btn.dataset.unlink}`, "info");
      loadOverview();
    });

    document.querySelectorAll("#model-filters .pill").forEach((p) =>
      p.addEventListener("click", () => {
        state.modelFilter = p.dataset.filter;
        document.querySelectorAll("#model-filters .pill").forEach((x) => x.classList.toggle("active", x === p));
        renderModels();
      })
    );

    $("panel-models").addEventListener("click", (e) => {
      const exp = e.target.closest("[data-explain]");
      if (exp) return explainFeature(exp.dataset.explain);
      const btn = e.target.closest("[data-act]");
      if (btn) return handleModelAction(btn.dataset.act, btn.dataset.id, btn.dataset.addon || null);
    });

    $("btn-cancel-dl").addEventListener("click", async () => {
      if (state.activeDlJob) await api(`/api/jobs/${state.activeDlJob}/cancel`, { method: "POST", body: "{}" });
    });

    // Radar events
    $("btn-radar-refresh").addEventListener("click", () => loadRadarFeeds(true));
    $("btn-radar-search").addEventListener("click", () => loadRadarFeeds(true));
    $("radar-search").addEventListener("keydown", (e) => {
      if (e.key === "Enter") loadRadarFeeds(true);
    });
    $("radar-org-pills").addEventListener("click", (e) => {
      const p = e.target.closest("[data-rorg]");
      if (!p) return;
      state.radarOrg = p.dataset.rorg;
      renderRadarDirectory();
      loadRadarFeeds(false);
    });
    $("radar-hf-grid").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-inspect-repo]");
      if (btn) inspectRadarRepo(btn.dataset.inspectRepo);
    });
    $("radar-inspect-files").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-radar-import]");
      if (btn) importRadarFile(btn);
    });
    $("btn-close-inspector").addEventListener("click", () => $("radar-inspector").classList.add("hidden"));
    $("btn-cancel-radar-dl").addEventListener("click", async () => {
      if (state.activeRadarDlJob) await api(`/api/jobs/${state.activeRadarDlJob}/cancel`, { method: "POST", body: "{}" });
    });

    // Lab & Benchmark events
    document.querySelectorAll("#preset-grid .preset-card").forEach((c) =>
      c.addEventListener("click", () => {
        state.preset = c.dataset.preset;
        document.querySelectorAll("#preset-grid .preset-card").forEach((x) => x.classList.toggle("active", x === c));
      })
    );
    $("btn-add-custom").addEventListener("click", addCustomPromptRow);
    $("btn-start-bench").addEventListener("click", startBenchmark);
    $("btn-cancel-bench").addEventListener("click", async () => {
      if (state.activeBenchJob) await api(`/api/jobs/${state.activeBenchJob}/cancel`, { method: "POST", body: "{}" });
    });

    $("btn-chat-send").addEventListener("click", sendChat);
    $("chat-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChat();
      }
    });
    $("btn-chat-clear").addEventListener("click", () => {
      state.chatHistory = [];
      $("chat-messages").innerHTML = `<div class="chat-placeholder muted">${esc(t("chat_placeholder"))}</div>`;
      $("chat-telemetry").textContent = "—";
    });
    $("btn-cmp-run").addEventListener("click", runCompare);

    $("chk-overlay-ref").addEventListener("change", () => state.results && renderResults());
    $("runs-tbody").addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-delrun]");
      if (!btn) return;
      await fetch(`/api/results/${encodeURIComponent(btn.dataset.delrun)}`, { method: "DELETE" });
      toast("Run deleted.", "info");
      loadResults();
      loadOverview();
    });

    $("btn-export-md").addEventListener("click", () => (window.location.href = `/api/export?format=md&lang=${state.lang}`));
    $("btn-export-html").addEventListener("click", () => (window.location.href = `/api/export?format=html&lang=${state.lang}`));
    $("btn-export-json").addEventListener("click", () => (window.location.href = `/api/export?format=json&lang=${state.lang}`));
  }

  // ==================== BOOT ====================
  applyTheme();
  wireEvents();
  applyI18n();
  loadOverview();
  setInterval(pollTelemetry, 3500);
})();
