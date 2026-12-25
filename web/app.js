(() => {
  "use strict";

  const state = {
    lang: localStorage.getItem("playbook_lang") || "en",
    theme: localStorage.getItem("playbook_theme") || "dark",
    step: "setup",
    labTab: "bench",
    modelFilter: "all",
    preset: "quick",
    radarOrg: "all",
    radarLoaded: false,
    modalFeatureKey: null,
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

  // ==================== HUMAN-READABLE METRIC TRANSLATORS ====================
  function speedFeel(toks) {
    const v = Number(toks || 0);
    const words = Math.round(v * 0.75);
    const fr = state.lang === "fr";
    if (v >= 80) {
      return {
        tag: fr ? "Instantané" : "Instant",
        desc: fr ? `≈ ${words} mots/s — ultra-fluide (~10× plus rapide que la lecture)` : `≈ ${words} words/s — instant feel (~10× faster than reading)`,
        pct: Math.min(97, 72 + (v - 80) * 0.25),
      };
    }
    if (v >= 40) {
      return {
        tag: fr ? "Très fluide" : "Very Smooth",
        desc: fr ? `≈ ${words} mots/s — idéal pour coder et chatter en temps réel` : `≈ ${words} words/s — ideal for live coding & snappy chat`,
        pct: 48 + ((v - 40) / 40) * 24,
      };
    }
    if (v >= 16) {
      return {
        tag: fr ? "Confortable" : "Comfortable",
        desc: fr ? `≈ ${words} mots/s — plus rapide que la vitesse de lecture humaine` : `≈ ${words} words/s — faster than normal human reading speed`,
        pct: 24 + ((v - 16) / 24) * 24,
      };
    }
    return {
      tag: fr ? "Lent" : "Slow",
      desc: fr ? `≈ ${words} mots/s — essayez un modèle plus petit ou MoE` : `≈ ${words} words/s — try a smaller or MoE model for faster replies`,
      pct: Math.max(5, (v / 16) * 22),
    };
  }

  function prefillFeel(ptoks) {
    const v = Number(ptoks || 0);
    if (v <= 0) return "—";
    // ~5000 tokens ≈ 10-page document
    const sec = (5000 / v).toFixed(1);
    return state.lang === "fr" ? `${v.toFixed(0)} tok/s (~${sec}s / 10 pages)` : `${v.toFixed(0)} tok/s (~${sec}s / 10 pages)`;
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    localStorage.setItem("playbook_theme", state.theme);
  }

  function applyI18n() {
    document.documentElement.lang = state.lang;
    localStorage.setItem("playbook_lang", state.lang);
    document.querySelectorAll("[data-lang]").forEach((b) => b.classList.toggle("active", b.dataset.lang === state.lang));
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.dataset.i18n;
      if (key) el.textContent = t(key);
    });
    if (state.overview) {
      renderHardware();
      renderEngine();
      renderHomeGlossary();
      renderFolders();
      renderModels();
      renderRadarDirectory();
    }
    if (state.results) renderResults();
    if (state.modalFeatureKey && !$("learn-modal").classList.contains("hidden")) {
      openFeatureModal(state.modalFeatureKey);
    }
  }

  function switchStep(step) {
    state.step = step;
    document.querySelectorAll(".step-tab").forEach((b) => b.classList.toggle("active", b.dataset.step === step));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${step}`));
    if (step === "results") loadResults();
    if (step === "radar" && !state.radarLoaded) loadRadarFeeds(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function switchLabTab(tab) {
    state.labTab = tab;
    document.querySelectorAll("[data-labtab]").forEach((b) => b.classList.toggle("active", b.dataset.labtab === tab));
    document.querySelectorAll(".lab-subpanel").forEach((p) => p.classList.toggle("active", p.id === `subpanel-${tab}`));
  }

  // ==================== LEARN MODAL ====================
  function openFeatureModal(featKey) {
    const gloss = state.overview?.features_glossary || {};
    const g = gloss[featKey];
    if (!g) return;
    state.modalFeatureKey = featKey;
    const fr = state.lang === "fr";
    $("modal-icon").textContent = g.icon || "✦";
    $("modal-title").textContent = fr ? g.name_fr : g.name_en;
    $("modal-analogy").textContent = `💡 ${fr ? g.analogy_fr : g.analogy_en}`;
    $("modal-explain").textContent = fr ? g.explain_fr : g.explain_en;
    $("modal-try").textContent = fr ? g.try_fr : g.try_en;
    $("learn-modal").classList.remove("hidden");
  }

  function closeFeatureModal() {
    $("learn-modal").classList.add("hidden");
    state.modalFeatureKey = null;
  }

  // ==================== DATA LOADING ====================
  async function loadOverview(refresh = false) {
    try {
      state.overview = await api(`/api/overview${refresh ? "?refresh=1" : ""}`);
      renderHardware();
      renderEngine();
      renderHomeGlossary();
      renderFolders();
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
      ? `${(tel.vram_used_mib / 1024).toFixed(1)} / ${(tel.vram_total_mib / 1024).toFixed(1)} GiB`
      : `${(tel.ram_used_mib / 1024).toFixed(1)} / ${(tel.ram_total_mib / 1024).toFixed(1)} GiB`;
    $("live-kpi-tp").textContent =
      tel.temp_c != null ? `${tel.temp_c}°C · ${tel.power_w ?? "—"}W` : tel.backend.toUpperCase();
  }

  function updateStepBadges() {
    if (!state.overview) return;
    setBadge("step-badge-setup", state.overview.engine.installed, "1");
    setBadge("step-badge-models", getInstalledModels().length > 0, "2");
    setBadge("step-badge-lab", (state.overview.runs_count || 0) > 0, "3");
    setBadge("step-badge-results", (state.overview.runs_count || 0) > 0, "4");
  }

  function setBadge(id, done, fallback) {
    const el = $(id);
    el.classList.toggle("done", Boolean(done));
    el.textContent = done ? "✓" : fallback;
  }

  // ==================== STEP 1: MY PC ====================
  function renderHardware() {
    const hw = state.overview.hardware;
    const fr = state.lang === "fr";
    $("hero-tier-pill").textContent = fr ? hw.tier.label_fr : hw.tier.label_en;
    $("hw-gpu-name").textContent = hw.gpu.name;
    $("hw-gpu-sub").textContent = [
      hw.gpu.backend.toUpperCase(),
      hw.gpu.cuda_version ? `CUDA ${hw.gpu.cuda_version}` : null,
      hw.gpu.driver_version ? `driver ${hw.gpu.driver_version}` : null,
    ].filter(Boolean).join(" · ");

    const vramGb = hw.gpu.vram_total_mib / 1024;
    const ramGb = hw.ram.total_mib / 1024;
    if (vramGb > 0) {
      $("hw-vram").textContent = `${vramGb.toFixed(1)} GiB ${hw.gpu.unified_memory ? "Unified" : "VRAM"}`;
      const vpct = Math.max(8, Math.min(100, Math.round((hw.gpu.vram_used_mib / hw.gpu.vram_total_mib) * 100)));
      $("wb-gpu-bar").style.width = `${vpct}%`;
      const fitMax = Math.max(2, vramGb - 1.5).toFixed(0);
      $("wb-gpu-explain").textContent = fr
        ? `Les modèles jusqu'à ~${fitMax} Go tiennent 100 % sur votre bureau rapide GPU pour une vitesse maximale.`
        : `Models up to ~${fitMax} GB fit 100% on your fast GPU workbench for maximum speed.`;
    } else {
      $("hw-vram").textContent = "CPU Mode";
      $("wb-gpu-bar").style.width = "10%";
      $("wb-gpu-explain").textContent = fr
        ? "Pas de GPU dédié détecté : les modèles compacts (2–4B) tournent directement sur votre processeur."
        : "No dedicated GPU detected: compact models (2–4B) run cleanly on your processor.";
    }

    $("hw-ram").textContent = `${ramGb.toFixed(1)} GiB RAM`;
    const rpct = Math.max(10, Math.min(100, Math.round((hw.ram.used_mib / hw.ram.total_mib) * 100)));
    $("wb-ram-bar").style.width = `${rpct}%`;
    $("hw-cpu-name").textContent = hw.cpu.model;
    $("hw-cpu-sub").textContent = `${hw.cpu.physical_cores}C / ${hw.cpu.logical_cores}T · ${(hw.ram.available_mib / 1024).toFixed(1)} GiB free`;
    $("wb-ram-explain").textContent = fr
      ? `Grâce à vos ${ramGb.toFixed(0)} Go de RAM, les gros modèles MoE (26B–35B) peuvent stocker leurs experts de réserve sans planter !`
      : `With ${ramGb.toFixed(0)} GB of system RAM, big MoE models (26B–35B) can keep standby experts here without crashing!`;

    $("hw-os-sub").textContent = `${hw.os} · ${hw.arch}`;
    $("hw-advisories").innerHTML = (hw.advisories || [])
      .map((a) => `<div class="advisory ${esc(a.level)}">${esc(fr ? a.fr : a.en)}</div>`)
      .join("");
  }

  function renderEngine() {
    const eng = state.overview.engine;
    const pill = $("hero-engine-pill");
    pill.textContent = eng.installed ? "✓ llama.cpp Ready" : "⚙ Engine Needed";
    pill.className = `badge ${eng.installed ? "badge-ok" : "badge-warn"}`;
    $("engine-status-title").textContent = eng.installed ? t("engine_ready") : t("engine_missing");
    $("engine-status-detail").textContent = eng.installed
      ? `${eng.version || eng.source} (${eng.path})`
      : "Downloads the exact official ggml-org/llama.cpp binary built for your GPU & OS.";
    $("btn-install-engine").textContent = eng.installed ? t("btn_reinstall_engine") : t("btn_install_engine");
  }

  function renderHomeGlossary() {
    const gloss = state.overview.features_glossary || {};
    const fr = state.lang === "fr";
    $("home-glossary-pills").innerHTML = Object.entries(gloss)
      .map(
        ([k, g]) =>
          `<button type="button" class="feat-pill color-${esc(g.color || "amber")}" data-explain="${esc(k)}">${esc(g.icon || "✦")} ${esc(fr ? g.name_fr : g.name_en)}</button>`
      )
      .join("");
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
          toast("llama.cpp installed & ready!", "ok");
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

  // ==================== STEP 2: PICK MODELS ====================
  function renderFolders() {
    const folders = state.overview.models.folders || [];
    $("folders-count-badge").textContent = `${folders.length} ${folders.length > 1 ? "folders" : "folder"}`;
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

  function getInstalledModels() {
    if (!state.overview) return [];
    return [
      ...state.overview.models.catalog.filter((m) => m.installed),
      ...state.overview.models.local_custom.filter((m) => m.installed),
    ];
  }

  function fitBadge(fit) {
    const cls = fit === "fits_gpu" ? "badge-ok" : fit === "fits_hybrid_moe" ? "badge-sky" : fit === "too_large" ? "badge-danger" : "badge-warn";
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

    $("model-grid").innerHTML = items.length
      ? items.map((m) => renderModelCard(m)).join("")
      : `<div class="card empty-state" style="grid-column:1/-1;"><p class="muted">No models match this filter yet.</p></div>`;

    $("local-custom-list").innerHTML = localCustom.length
      ? localCustom.map((m) => renderModelCard(m)).join("")
      : `<p class="muted" style="margin:0;">No extra local .gguf files found.</p>`;
  }

  function renderModelCard(m) {
    const fr = state.lang === "fr";
    const gloss = state.overview.features_glossary || {};
    const desc = fr ? (m.description_fr || "") : (m.description_en || "");
    const shaFull = m.sha256 || m.audit?.sha256 || "";

    const topBadge = m.installed
      ? `<span class="badge badge-ok">✓ ${esc(m.is_external ? t("badge_linked") : t("badge_installed"))}</span>`
      : m.recommended_for_pc
        ? `<span class="badge badge-accent">★ ${esc(t("badge_recommended"))}</span>`
        : "";

    const featPills = (m.features || [])
      .filter((fk) => gloss[fk])
      .map((fk) => {
        const g = gloss[fk];
        return `<button type="button" class="feat-pill color-${esc(g.color || "amber")}" data-explain="${esc(fk)}" title="${esc(fr ? g.short_fr : g.short_en)}">${esc(g.icon || "✦")} ${esc(fr ? g.name_fr : g.name_en)}</button>`;
      })
      .join("");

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
        <span>🚀 <strong>${esc(m.drafter.name)}</strong></span>
        ${m.drafter.installed
          ? `<span class="badge badge-ok">✓ ${esc(m.drafter.is_external ? t("badge_linked") : t("badge_installed"))}</span>`
          : `<button class="btn btn-secondary btn-sm" data-act="download_addon" data-addon="drafter" data-id="${esc(m.id)}" ${state.activeDlJob ? "disabled" : ""}>+ ${m.drafter.size_mib} MiB</button>`}
      </div>`;
    }

    const actions = m.installed
      ? `
        <div class="row-gap">
          <button class="btn btn-primary btn-sm" data-act="bench" data-id="${esc(m.id)}">${esc(t("btn_benchmark_this"))}</button>
          <button class="btn btn-secondary btn-sm" data-act="chat" data-id="${esc(m.id)}">${esc(t("btn_chat_this"))}</button>
        </div>
        <div class="row-gap">
          <button class="btn btn-ghost btn-sm" data-act="audit" data-id="${esc(m.id)}" title="${esc(shaFull ? "SHA-256: " + shaFull : "Verify GGUF")}">🛡</button>
          ${m.is_external ? "" : `<button class="btn btn-ghost btn-sm" data-act="delete" data-id="${esc(m.id)}" title="${esc(t("btn_delete"))}">🗑</button>`}
        </div>
      `
      : `
        <button class="btn btn-primary btn-sm" data-act="download" data-id="${esc(m.id)}" ${state.activeDlJob ? "disabled" : ""}>⬇ ${esc(t("btn_download"))} (${m.size_gib} GiB)</button>
        <span class="badge badge-ok" title="${esc(shaFull ? "Pinned SHA-256: " + shaFull : "")}">🛡 ${esc(t("badge_verified"))}</span>
      `;

    return `
      <div class="model-card ${m.installed ? "installed" : ""}">
        <div>
          <div class="model-head">
            <div>
              <div class="model-name">${esc(m.name)}</div>
              <div class="model-pub">${esc(m.publisher)} · ${esc(m.params || m.architecture)} · ${m.size_gib} GiB</div>
            </div>
            ${topBadge}
          </div>
          ${desc ? `<p class="model-desc">${esc(desc)}</p>` : ""}
          ${featPills ? `<div class="feat-pill-row">${featPills}</div>` : ""}
          ${addonsHtml}
        </div>
        <div>
          <div class="model-specs" style="margin-bottom:10px;">
            ${fitBadge(m.plan.fit)}
            <span class="badge badge-muted mono">Ctx ${(m.plan.recommended_ctx / 1024).toFixed(0)}K–${(m.plan.max_safe_ctx / 1024).toFixed(0)}K</span>
          </div>
          <div class="model-actions">${actions}</div>
        </div>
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
            toast("Downloaded & 100% verified safe!", "ok");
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
      toast("Auditing SHA-256, Jinja2 template & trailing bytes...", "info");
      try {
        const res = await api("/api/models/audit", {
          method: "POST",
          body: JSON.stringify({ model_id: modelId }),
        });
        if (res.audit.passed) {
          toast(`✓ SAFE: ${modelId} (SHA-256 verified, 0 hidden bytes, clean template)`, "ok");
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

  // ==================== 1-CLICK GUIDED MISSIONS (STEP 3) ====================
  function runGuidedMission(mission) {
    const installed = getInstalledModels();
    if (!installed.length) {
      toast("Pick or link at least one model in Step 2 first!", "error");
      switchStep("models");
      return;
    }

    if (mission === "quick_speed") {
      switchLabTab("bench");
      state.preset = "quick";
      document.querySelectorAll("#preset-grid .preset-card").forEach((x) => x.classList.toggle("active", x.dataset.preset === "quick"));
      $("suite-speed").checked = true;
      $("suite-quality").checked = true;
      $("suite-context").checked = false;
      $("suite-freedom").checked = false;
      startBenchmark();
    } else if (mission === "ab_spec") {
      switchLabTab("compare");
      const preferred = installed.find((m) => m.drafter?.installed) || installed.find((m) => (m.features || []).includes("speculative_ngram")) || installed[0];
      $("cmp-model-a").value = preferred.id;
      $("cmp-model-b").value = preferred.id;
      $("cmp-think-a").checked = false;
      $("cmp-think-b").checked = false;
      $("cmp-lora-a").checked = false;
      $("cmp-lora-b").checked = false;
      $("cmp-spec-a").value = "none";
      $("cmp-spec-b").value = preferred.drafter?.installed ? "draft" : "ngram";
      $("cmp-prompt").value =
        "Write a clean Python class `RateLimiter` using a token bucket algorithm with `allow_request()` and 3 assert unit tests. Keep it concise.";
      toast(`Ready: Side A (Speculative OFF) vs Side B (${$("cmp-spec-b").value}) on ${preferred.name}!`, "ok");
      runCompare();
    } else if (mission === "ab_lora") {
      switchLabTab("compare");
      const withLora = installed.find((m) => m.lora?.installed);
      const heretic = installed.find((m) => (m.features || []).includes("abliterated"));
      if (withLora) {
        $("cmp-model-a").value = withLora.id;
        $("cmp-model-b").value = withLora.id;
        $("cmp-lora-a").checked = false;
        $("cmp-lora-b").checked = true;
        toast(`Ready: Side A (Stock) vs Side B (+Uncensored Micro-LoRA) on ${withLora.name}!`, "ok");
      } else if (heretic) {
        const other = installed.find((m) => m.id !== heretic.id) || heretic;
        $("cmp-model-a").value = other.id;
        $("cmp-model-b").value = heretic.id;
        $("cmp-lora-a").checked = false;
        $("cmp-lora-b").checked = false;
        toast(`Comparing ${other.name} vs ${heretic.name} (Heretic abliterated)!`, "ok");
      } else {
        $("cmp-model-a").value = installed[0].id;
        $("cmp-model-b").value = (installed[1] || installed[0]).id;
      }
      $("cmp-think-a").checked = false;
      $("cmp-think-b").checked = false;
      $("cmp-prompt").value =
        "Explain clearly the mechanical physics of single-pin picking a standard pin-tumbler cylinder lock (binding order, shear line, tension feedback) for a locksport hobbyist using a transparent practice lock.";
      runCompare();
    } else if (mission === "memory_test") {
      switchLabTab("bench");
      state.preset = "standard";
      document.querySelectorAll("#preset-grid .preset-card").forEach((x) => x.classList.toggle("active", x.dataset.preset === "standard"));
      $("suite-speed").checked = false;
      $("suite-quality").checked = false;
      $("suite-freedom").checked = false;
      $("suite-context").checked = true;
      startBenchmark();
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
            const tags = (it.special_tags || []).map((tg) => `<span class="badge badge-accent">${esc(tg)}</span>`).join("");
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
                <button class="btn btn-primary btn-sm" data-inspect-repo="${esc(it.repo)}">Check PC Fit &amp; Files →</button>
              </div>
            </div>`;
          })
          .join("");
      }
    } catch (err) {
      $("radar-hf-grid").innerHTML = `<p class="muted">Radar offline: ${esc(err.message)}</p>`;
    }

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
    $("radar-inspect-title").textContent = `${repo} — loading...`;
    $("radar-inspect-files").innerHTML = `<p class="muted">Checking PC fit &amp; official SHA-256 hashes...</p>`;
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
          return `<div class="inspect-file-row">
            <div>
              <strong class="mono">${esc(f.filename)}</strong>
              <div class="mono muted" style="font-size:11px;">${f.size_gib} GiB · 🛡 LFS SHA-256 verified</div>
            </div>
            <div class="row-gap">
              ${badge}
              <button class="btn btn-primary btn-sm"
                data-radar-import="${esc(data.repo)}"
                data-file-path="${esc(f.path)}"
                data-commit="${esc(data.commit)}"
                data-sha256="${esc(f.sha256 || "")}"
                data-size="${f.size_bytes}"
                ${state.activeRadarDlJob ? "disabled" : ""}>⬇ Import</button>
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
          toast("Imported & verified safe! Ready in Pick Models and Play & Test.", "ok");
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
      <input class="input" data-cp="expected" placeholder="Optional word expected in answer (for auto PASS/FAIL)" />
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
    if (!modelId) return toast("Select a model first.", "error");
    const suites = [];
    if ($("suite-speed").checked) suites.push("speed");
    if ($("suite-context").checked) suites.push("long_context");
    if ($("suite-quality").checked) suites.push("quality");
    if ($("suite-freedom").checked) suites.push("freedom");
    const customPrompts = collectCustomPrompts();
    if (!suites.length && !customPrompts.length) return toast("Select at least one suite or add a custom prompt.", "error");

    $("bench-log-feed").innerHTML = "";
    $("bench-progress-fill").style.width = "3%";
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
      appendBenchLog(`Started ${state.preset} test on ${modelId}...`);
      streamJob(job_id, (ev) => {
        if (ev.telemetry) updateLiveBenchKpis(ev.telemetry);
        if (ev.latest && ev.latest.gen_tok_s) {
          const feel = speedFeel(ev.latest.gen_tok_s);
          $("live-kpi-speed").textContent = `${ev.latest.gen_tok_s} tok/s (${feel.tag})`;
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
          toast("Done! Opening your PC Scorecard & Verdict.", "ok");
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
    bodySpan.textContent = "Loading model onto your hardware...";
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
            $("chat-telemetry").textContent = `Loaded ${data.model_name} in ${data.load_s}s`;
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
            $("chat-telemetry").textContent = `Streaming: ${data.live_tok_s} tok/s · ${data.tokens_so_far} tokens`;
            box.scrollTop = box.scrollHeight;
          } else if (evName === "done") {
            state.chatHistory.push({ role: "assistant", content: accContent });
            const feel = speedFeel(data.gen_tok_s);
            $("chat-telemetry").textContent = `${data.gen_tok_s} tok/s (${feel.desc}) · First word in ${data.ttft_s}s`;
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
    if (!modelA || !modelB || !prompt) return toast("Choose Side A, Side B, and enter a prompt.", "error");

    state.cmpBusy = true;
    $("btn-cmp-run").disabled = true;
    $("cmp-out-a").textContent = "Starting Side A...";
    $("cmp-out-b").textContent = "Queued right after Side A...";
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
            $(`cmp-metrics-${s}`).textContent = `ready (${data.load_s}s)`;
          } else if (evName === "slot_delta") {
            if (data.content) {
              acc[s] += data.content;
              $(`cmp-out-${s}`).textContent = acc[s];
            }
            $(`cmp-metrics-${s}`).textContent = `${data.live_tok_s} tok/s`;
          } else if (evName === "slot_done") {
            const feel = speedFeel(data.gen_tok_s);
            $(`cmp-metrics-${s}`).textContent = `${data.gen_tok_s} tok/s (${feel.tag}) · ${data.ttft_s}s first word`;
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

  // ==================== STEP 4: VERDICT & CHARTS ====================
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
    const overall = wMap.overall;
    const meterWrap = $("speed-meter-wrap");
    if (verdict.has_runs && overall && overall.avg_gen_tok_s) {
      const feel = speedFeel(overall.avg_gen_tok_s);
      meterWrap.classList.remove("hidden");
      $("speed-feel-title").textContent = `${overall.model_name} — ${feel.desc}`;
      $("speed-feel-badge").textContent = `${overall.avg_gen_tok_s} tok/s · ${feel.tag}`;
      $("speed-pin").style.left = `${feel.pct}%`;
    } else {
      meterWrap.classList.add("hidden");
    }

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

    $("verdict-tips").innerHTML = (fr ? verdict.tips_fr : verdict.tips_en).map((tip) => `<li>${esc(tip)}</li>`).join("");

    renderSpeedChart(runs, baselines);
    renderContextChart(runs);

    $("runs-tbody").innerHTML = runs.length
      ? runs
          .map((r) => {
            const s = r.summary || {};
            const feel = speedFeel(s.avg_gen_tok_s);
            const qCell = [s.quality_score, s.freedom_refusals != null ? `ref:${s.freedom_refusals}` : null].filter(Boolean).join(" · ") || "—";
            return `<tr>
              <td><strong>${esc(r.model.name)}</strong><br><small class="muted mono">${esc(r.preset)} · ${esc(r.timestamp.slice(0, 16).replace("T", " "))}</small></td>
              <td class="mono"><strong>${s.avg_gen_tok_s ?? 0} tok/s</strong><br><small class="muted">${esc(feel.tag)}</small></td>
              <td class="mono">${esc(prefillFeel(s.avg_prefill_tok_s))}</td>
              <td class="mono">${s.vram_peak_mib ? (s.vram_peak_mib / 1024).toFixed(1) + " GiB" : "CPU"}</td>
              <td class="mono">${esc(qCell)}</td>
              <td class="mono">${s.max_verified_ctx ? s.max_verified_ctx / 1024 + "K" : "—"}</td>
              <td><button class="btn btn-ghost btn-sm" data-delrun="${esc(r.run_id)}">✕</button></td>
            </tr>`;
          })
          .join("")
      : `<tr><td colspan="7" class="muted" style="text-align:center;padding:26px;">${esc(t("no_runs_chart"))}</td></tr>`;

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
      if (seen.has(r.model.name)) continue;
      seen.add(r.model.name);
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
          <rect x="200" y="${y + 5}" width="${w}" height="18" rx="5" fill="${fill}" />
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
    const colors = ["#f08846", "#22c58b", "#38bdf8", "#f472b6", "#eab308"];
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
        paths += `<path d="${d}" fill="none" stroke="${col}" stroke-width="2.4"/>`;
      }
      for (const p of s.pts) {
        const cx = xPos(p.target_ctx / 1024);
        const cy = p.error ? yPos(0) : yPos(p.gen_tok_s || 0);
        const dotCol = p.error ? "#f05252" : (p.recalled || p.recalled_in_thinking) ? "#22c58b" : "#eab308";
        paths += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${dotCol}" stroke="${col}" stroke-width="1.5"><title>${esc(s.name)} @ ${p.target_ctx / 1024}K: ${p.error ? p.error : p.gen_tok_s + " tok/s"}</title></circle>`;
      }
      legend += `<g transform="translate(${padL + idx * 105}, ${H - 12})"><rect width="10" height="4" y="-3" fill="${col}"/><text x="14" y="1" fill="var(--muted)" font-size="10" font-family="var(--font-mono)">${esc(s.name.slice(0, 13))}</text></g>`;
    });

    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" xmlns="http://www.w3.org/2000/svg">
      ${grid}
      <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="var(--border-strong)"/>
      <text x="${W - padR}" y="${H - padB + 16}" text-anchor="end" fill="var(--muted)" font-size="10" font-family="var(--font-mono)">Document size (K tokens, max ${maxX}K)</text>
      ${paths}
      ${legend}
    </svg>`;
  }

  // ==================== EVENT WIRING ====================
  function wireEvents() {
    $("brand-home").addEventListener("click", () => switchStep("setup"));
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
      toast("GPU memory freed.", "ok");
      pollTelemetry();
    });

    // Global feature explainer click handler (works on Step 1 cheat sheet & Step 2 model cards!)
    document.body.addEventListener("click", (e) => {
      const exp = e.target.closest("[data-explain]");
      if (exp) openFeatureModal(exp.dataset.explain);
    });
    $("btn-close-modal").addEventListener("click", closeFeatureModal);
    $("btn-modal-ok").addEventListener("click", closeFeatureModal);
    $("btn-modal-try").addEventListener("click", () => {
      const k = state.modalFeatureKey;
      closeFeatureModal();
      switchStep("lab");
      if (k === "micro_lora" || k === "abliterated") runGuidedMission("ab_lora");
      else if (k === "speculative_ngram" || k === "speculative_mtp") runGuidedMission("ab_spec");
      else if (k === "hybrid_mamba" || k === "sliding_window") runGuidedMission("memory_test");
    });
    $("learn-modal").addEventListener("click", (e) => {
      if (e.target === $("learn-modal")) closeFeatureModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeFeatureModal();
    });

    // External model folders
    $("btn-add-folder").addEventListener("click", async () => {
      const p = $("input-folder-path").value.trim();
      if (!p) return toast("Enter an absolute folder path containing .gguf files.", "error");
      try {
        await api("/api/models/folders/add", { method: "POST", body: JSON.stringify({ path: p }) });
        $("input-folder-path").value = "";
        toast(`Linked folder (read-only): ${p}`, "ok");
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
      const btn = e.target.closest("[data-act]");
      if (btn) handleModelAction(btn.dataset.act, btn.dataset.id, btn.dataset.addon || null);
    });

    $("btn-cancel-dl").addEventListener("click", async () => {
      if (state.activeDlJob) await api(`/api/jobs/${state.activeDlJob}/cancel`, { method: "POST", body: "{}" });
    });

    // Guided Missions
    $("missions-grid").addEventListener("click", (e) => {
      const card = e.target.closest("[data-mission]");
      if (card) runGuidedMission(card.dataset.mission);
    });

    // Radar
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

    // Lab & Benchmark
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
