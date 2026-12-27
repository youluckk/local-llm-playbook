(() => {
  'use strict';
  let lang = window.LANG === 'fr' ? 'fr' : 'en';
  let t = window.I18N[lang];
  const $ = (s, root = document) => root.querySelector(s);
  const state = { data: null, results: null, view: 'models', mode: 'chat', model: '', modelB: '', chat: [], thinking: true, preset: 'quick', suites: ['speed', 'long_context', 'quality'], open: null, abort: null };
  const jobs = new Map(); // clé -> { id, text, percent, onDone }

  // ---------- Outils ----------
  // Tout passe par textContent : ce qu'écrit un modèle ou un repo n'est jamais interprété comme du HTML.
  function h(tag, props = {}, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v == null || v === false) continue;
      if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (k === 'style') Object.assign(el.style, v);
      else if (k === 'data') Object.assign(el.dataset, v);
      else if (k in el && typeof v !== 'string') el[k] = v;
      else el.setAttribute(k === 'cls' ? 'class' : k, v === true ? '' : v);
    }
    for (const kid of kids.flat(Infinity)) if (kid != null && kid !== false && kid !== '') el.append(kid);
    return el;
  }
  /** Remplace le contenu en ignorant les morceaux conditionnels absents. */
  const fill = (el, ...kids) => el.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false && k !== ''));
  const num = (v, d = 0) => new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-GB', { maximumFractionDigits: d, minimumFractionDigits: d }).format(v);
  const speed = (v) => num(v, 1);
  const gb = (v, d = 1) => `${num(v, d)}\u00a0${t.gb}`;
  const day = (iso) => new Date(iso).toLocaleDateString(lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
  const link = (url, text) => h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, text);

  let noticeTimer;
  function notice(text) {
    $('#notice').replaceChildren(h('div', {}, text));
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => $('#notice').replaceChildren(), 7000);
  }
  async function api(url, body, method) {
    let res;
    try {
      res = await fetch(url, body === undefined ? { method: method || 'GET' } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    } catch { throw new Error(t.offline); }
    const data = await res.json().catch(() => ({}));
    if (res.status === 401) throw new Error(t.expired);
    if (res.status === 409) throw new Error(t.engineBusy);
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }
  const guard = (fn) => async (...a) => { try { return await fn(...a); } catch (e) { notice(e.message); } };

  // ---------- Tâches longues (téléchargements, mesures) ----------
  function jobText(ev) {
    if (ev.phase === 'downloading' && ev.percent != null) {
      const left = ev.eta_s == null ? '' : ev.eta_s >= 90 ? t.min(Math.round(ev.eta_s / 60)) : t.sec(Math.round(ev.eta_s));
      return t.job.downloading(num(ev.percent), num(ev.speed_mb_s || 0), left);
    }
    if (ev.phase === 'verifying') return t.job.verifying(ev.percent == null ? null : num(ev.percent));
    if (ev.suite) return `${t.step[ev.suite] || t.job.other}${ev.total_steps ? ` (${Math.min(ev.step + 1, ev.total_steps)}/${ev.total_steps})` : ''}`;
    return typeof t.job[ev.phase] === 'string' ? t.job[ev.phase] : t.job.other;
  }
  function jobBox(key) {
    const box = h('div', { cls: 'job', data: { job: key } });
    paintJob(box, key);
    return box;
  }
  function paintJob(box, key) {
    const job = jobs.get(key);
    box.hidden = !job;
    if (!job) return box.replaceChildren();
    if (!box.firstChild) {
      box.append(h('div', { cls: 'row' }, h('span', { cls: 'txt' }), h('button', { type: 'button', cls: 'link', onclick: guard(() => api(`/api/jobs/${jobs.get(key)?.id}/cancel`, {})) }, t.cancel)), h('progress', { max: 100 }));
    }
    $('.txt', box).textContent = job.text;
    const bar = $('progress', box);
    if (job.percent == null) bar.removeAttribute('value'); else bar.value = job.percent;
    bar.setAttribute('aria-label', job.text);
  }
  function paintJobs(key) {
    for (const box of document.querySelectorAll('[data-job]')) if (box.dataset.job === key) paintJob(box, key);
    for (const b of document.querySelectorAll('[data-lock]')) if (b.dataset.lock === key) b.hidden = jobs.has(key);
  }
  function follow(key, id, onEnd) {
    if (jobs.has(key)) return;
    jobs.set(key, { id, text: t.job.other, percent: null });
    paintJobs(key);
    const end = (ev) => { es.close(); jobs.delete(key); paintJobs(key); onEnd?.(ev); };
    const es = new EventSource(`/api/jobs/${id}/stream`);
    es.addEventListener('progress', (e) => {
      const ev = JSON.parse(e.data);
      if (ev.final) return end(ev);
      const job = jobs.get(key);
      if (!job || ev.phase === 'done' || ev.phase === 'error' || ev.phase === 'cancelled') return;
      job.text = jobText(ev);
      job.percent = ev.percent ?? null;
      paintJobs(key);
    });
    es.onerror = () => end({ phase: 'error', error: t.offline });
  }
  const ended = (ok) => async (ev) => {
    notice(ev.phase === 'done' ? ok || t.job.done : ev.phase === 'cancelled' ? t.job.cancelled : ev.error || t.job.other);
    await refresh();
  };

  // ---------- Modèles : lecture ----------
  const all = () => [...state.data.models.catalog, ...state.data.models.local_custom];
  const why = (m) => m[`description_${lang}`] || '';
  /** Une variante est un modèle, avec ou sans son option « sans refus ». */
  function variants() {
    return all().filter((m) => m.installed && m.chat).flatMap((m) => [
      { value: m.id, name: m.name, id: m.id, lora: false },
      ...(m.lora?.installed ? [{ value: `${m.id}|lora`, name: `${m.name}, ${t.withLora}`, id: m.id, lora: true }] : []),
    ]);
  }
  const variant = (value) => variants().find((v) => v.value === value);
  const vram = () => { const g = state.data.hardware.gpu; return g.detected || g.vram_total_mib ? (g.vram_total_mib || 0) / 1024 : 0; };

  function gauge(size, card, scale) {
    const pct = (v) => `${Math.min(100, (v / scale) * 100)}%`;
    return h('span', { cls: 'track', 'aria-hidden': 'true' },
      size > 0 && card > 0 && h('i', { cls: 'on', style: { width: pct(Math.min(size, card)) } }),
      size > card && h('i', { cls: 'off', style: { width: pct(size - card) } }),
      card > 0 && card < scale && h('b', { style: { left: pct(card) } }));
  }

  // ---------- Bandeau du PC ----------
  function drawPc(tel, runner) {
    const { hardware: hw } = state.data;
    const total = vram();
    const name = hw.gpu.name.replace(/^NVIDIA (GeForce )?/, '');
    const parts = total
      ? `${name}, ${gb(total, 0)} ${hw.gpu.unified_memory ? t.shared : t.vram}${hw.gpu.unified_memory ? '' : `, ${gb(hw.ram.total_mib / 1024, 0)} ${t.ram}`}`
      : `${t.noGpu}, ${gb(hw.ram.total_mib / 1024, 0)} ${t.ram}`;
    const used = (tel?.vram_used_mib || 0) / 1024;
    fill($('#pc .wrap'),
      h('span', {}, h('strong', {}, parts)),
      total && !hw.gpu.unified_memory ? h('span', { cls: 'use' }, gauge(used, total, total), t.used(num(used, 1), num(total, 0))) : '',
      h('span', { cls: 'end' }, runner?.running
        ? [h('span', {}, t.loaded(runner.active_model_name || '')), h('button', { type: 'button', cls: 'link', disabled: runner.busy, onclick: guard(async () => { await api('/api/runner/unload', {}); notice(t.unloaded); poll(); }) }, t.unload)]
        : h('span', { cls: 'soft' }, t.nothing)));
  }
  const poll = async () => {
    if (document.hidden || !state.data) return;
    try { const d = await api('/api/telemetry'); drawPc(d.telemetry, d.runner); } catch { /* le bandeau garde sa dernière valeur */ }
  };

  // ---------- Vue Modèles ----------
  const ORDER = ['fits_gpu', 'cpu_only', 'fits_hybrid_moe', 'partial_offload', 'too_large'];
  const weak = (fit) => fit === 'partial_offload' || fit === 'too_large';
  const fitText = (fit) => (fit === 'fits_gpu' && state.data.hardware.gpu.unified_memory ? t.fitUnified : t.fit[fit] || '');

  function sizeLine(gib) {
    const card = vram();
    return h('div', { cls: 'size' }, gauge(gib, card, Math.max(32, card)), h('span', { cls: 'small' }, gb(gib)));
  }
  function addon(m, kind) {
    const a = m[kind];
    if (!a) return '';
    const key = `${m.id}:${kind}`;
    return h('div', { cls: 'addon' },
      h('p', {}, h('strong', {}, t[kind]), ` (${num(a.size_mib)} ${lang === 'fr' ? 'Mo' : 'MB'}${a.installed ? `, ${t.installed}` : ''}). `, t[`${kind}Text`]),
      !a.installed && [h('button', { type: 'button', data: { lock: key }, hidden: jobs.has(key), onclick: guard(async () => follow(key, (await api('/api/models/download', { model_id: m.id, addon: kind })).job_id, ended())) }, t.download(`${num(a.size_mib)} ${lang === 'fr' ? 'Mo' : 'MB'}`)), jobBox(key)]);
  }
  function audit(m) {
    const a = m.audit;
    const out = h('p', { cls: a && !a.passed ? 'bad' : '' }, !a ? t.notChecked : a.passed ? t.checked(day(a.audited_at)) : `${t.checkFailed} ${(a.issues || []).join(' ')}`);
    const btn = h('button', { type: 'button', onclick: guard(async () => {
      btn.disabled = true; out.textContent = t.checking;
      try {
        const r = (await api('/api/models/audit', { model_id: m.id })).audit;
        m.audit = r; out.className = r.passed ? '' : 'bad';
        out.textContent = r.passed ? t.checkOk : `${t.checkFailed} ${(r.issues || []).join(' ')}`;
      } finally { btn.disabled = false; }
    }) }, t.check);
    return h('div', { cls: 'addon' }, out, h('div', { cls: 'row', style: { marginTop: '0.5rem' } }, btn));
  }
  function modelItem(m) {
    const fit = m.plan.fit;
    const notions = (m.features || []).map((k) => state.data.glossary[k]).filter(Boolean);
    const go = (mode) => () => { state.model = m.id; state.mode = mode; location.hash = 'try'; if (state.view === 'try') drawTry(); };
    const action = m.installed
      ? m.chat ? h('div', { cls: 'row' }, h('button', { type: 'button', cls: 'main', onclick: go('chat') }, t.tryBtn), h('button', { type: 'button', onclick: go('measure') }, t.measureBtn)) : h('p', { cls: 'soft' }, t.notChat)
      : [h('button', { type: 'button', data: { lock: m.id }, hidden: jobs.has(m.id), onclick: guard(async () => follow(m.id, (await api('/api/models/download', { model_id: m.id })).job_id, ended())) }, t.download(gb(m.size_gib))), jobBox(m.id)];
    return h('li', {},
      h('div', { cls: 'top' }, h('h3', {}, m.name), h('p', { cls: `state${weak(fit) ? ' weak' : ''}` }, m.chat ? fitText(fit) : '')),
      why(m) && h('p', { cls: 'measure' }, why(m)),
      sizeLine(m.size_gib), action,
      h('details', { cls: 'small' }, h('summary', {}, t.more, h('span', { cls: 'sr' }, ` : ${m.name}`)),
        h('dl', {},
          h('dt', {}, t.file), h('dd', {}, h('code', {}, m.file)),
          m.quant && [h('dt', {}, t.quant), h('dd', {}, m.quant)],
          m.repo && [h('dt', {}, t.source), h('dd', {}, link(`https://huggingface.co/${m.repo}`, m.repo))],
          m.folder && [h('dt', {}, t.where), h('dd', {}, h('code', {}, m.folder))]),
        notions.length > 0 && h('div', { cls: 'addon' }, h('strong', {}, t.notions), notions.map((g) => h('p', {}, `${g.name[lang]} : `.replace(' :', lang === 'fr' ? '\u00a0:' : ':'), g.short[lang]))),
        m.installed && [addon(m, 'lora'), addon(m, 'drafter'), audit(m),
          m.is_external ? h('p', { cls: 'soft addon' }, t.external)
            : h('p', { cls: 'addon' }, h('button', { type: 'button', onclick: guard(async () => { if (!confirm(t.removeAsk(m.name))) return; await api('/api/models/delete', { model_id: m.id }); notice(t.removed); await refresh(); }) }, t.remove))]));
  }
  const sortFit = (list) => [...list].sort((a, b) => ORDER.indexOf(a.plan.fit) - ORDER.indexOf(b.plan.fit) || a.size_gib - b.size_gib);

  function hfBlock() {
    const out = h('div', { 'aria-live': 'polite' });
    const input = h('input', { type: 'text', placeholder: 'unsloth/Qwen3.5-4B-GGUF', required: true, autocomplete: 'off', spellcheck: 'false' });
    const show = guard(async (e) => {
      e.preventDefault();
      out.replaceChildren(h('p', { cls: 'soft', style: { marginTop: '1rem' } }, t.hfLoading));
      try {
        const r = await api(`/api/hub/inspect?repo=${encodeURIComponent(input.value.trim())}`);
        const files = r.files.filter((f) => f.kind === 'model').sort((a, b) => ORDER.indexOf(a.fit) - ORDER.indexOf(b.fit) || b.size_bytes - a.size_bytes);
        const best = files.filter((f) => /Q4_K_M|Q4_0/i.test(f.filename) && !f.split && !weak(f.fit)).sort((a, b) => /Q4_K_M/i.test(b.filename) - /Q4_K_M/i.test(a.filename))[0];
        const item = (f) => {
          const key = `${r.repo}/${f.path}`;
          return h('li', {},
            h('div', { cls: 'top' }, h('h3', {}, f.filename), h('p', { cls: `state${weak(f.fit) ? ' weak' : ''}` }, fitText(f.fit))),
            sizeLine(f.size_gib),
            f.split ? h('p', { cls: 'soft' }, t.hfSplit)
              : [h('button', { type: 'button', cls: f === best ? 'main' : '', data: { lock: key }, hidden: jobs.has(key), onclick: guard(async () => follow(key, (await api('/api/hub/import', { repo: r.repo, file_path: f.path, commit: r.commit, sha256: f.sha256, size_bytes: f.size_bytes })).job_id, ended())) }, t.download(gb(f.size_gib))), jobBox(key)]);
        };
        const rest = files.filter((f) => f !== best), list = (x) => h('ul', { cls: 'list' }, x.map(item));
        fill(out, !files.length ? h('p', { style: { marginTop: '1rem' } }, t.hfNone)
          : best ? [h('p', { cls: 'measure', style: { marginTop: '1rem' } }, t.hfHint), list([best]), rest.length > 0 && h('details', {}, h('summary', {}, `${t.hfRest} (${rest.length})`), list(rest))] : list(files));
      } catch (err) { out.replaceChildren(h('p', { cls: 'bad', style: { marginTop: '1rem' } }, t.hfBad), h('p', { cls: 'soft small' }, err.message)); }
    });
    return h('div', { cls: 'block', id: 'hf' }, h('h2', {}, t.hfTitle), h('p', { cls: 'measure' }, t.hfText),
      h('form', { onsubmit: show }, h('label', { cls: 'field' }, h('span', {}, t.hfLabel), input), h('div', { cls: 'row', style: { marginTop: '0.7rem' } }, h('button', { type: 'submit' }, t.hfBtn))), out);
  }
  function dirBlock() {
    const input = h('input', { type: 'text', required: true, autocomplete: 'off', spellcheck: 'false' });
    return h('div', { cls: 'block' }, h('h2', {}, t.dirTitle), h('p', { cls: 'measure' }, t.dirText),
      h('ul', { cls: 'list' }, state.data.models.folders.map((f) => h('li', { cls: 'top' }, h('span', {}, h('code', {}, f.path), h('span', { cls: 'soft' }, ` ${f.is_default ? `(${t.dirDefault}) ` : ''}${t.dirCount(f.gguf_count)}`)),
        !f.is_default && h('button', { type: 'button', cls: 'link', onclick: guard(async () => { await api('/api/models/folders/remove', { path: f.path }); notice(t.dirRemoved); await refresh(); }) }, t.dirRemove)))),
      h('form', { onsubmit: guard(async (e) => { e.preventDefault(); await api('/api/models/folders/add', { path: input.value }); notice(t.dirAdded); await refresh(); }) },
        h('label', { cls: 'field' }, h('span', {}, t.dirLabel), input), h('div', { cls: 'row', style: { marginTop: '0.7rem' } }, h('button', { type: 'submit' }, t.dirAdd))));
  }
  function drawModels() {
    const { engine, hardware } = state.data;
    const ready = sortFit(all().filter((m) => m.installed));
    ready.sort((a, b) => Number(b.chat) - Number(a.chat));
    const get = sortFit(all().filter((m) => !m.installed));
    const fine = get.filter((m) => !weak(m.plan.fit)), big = get.filter((m) => weak(m.plan.fit));
    const warn = hardware.advisories.find((a) => a.code === 'vram_occupied');
    const list = (items) => h('ul', { cls: 'list' }, items.map(modelItem));
    const old = $('#hf');
    const keep = old && old.dataset.lang === lang && $('.list, .bad', old) ? old : hfBlock();
    keep.dataset.lang = lang;
    fill($('#view-models'),
      h('h1', {}, t.models),
      warn && h('p', { cls: 'lede' }, t.busyGpu(num((hardware.gpu.vram_used_mib || 0) / 1024, 1))),
      !engine.installed && h('div', { cls: 'block' }, h('h2', {}, t.engineTitle), h('p', { cls: 'measure' }, t.engineText),
        h('div', { style: { marginTop: '0.9rem' } }, h('button', { type: 'button', cls: 'main', data: { lock: 'engine' }, hidden: jobs.has('engine'), onclick: guard(async () => follow('engine', (await api('/api/engine/install', {})).job_id, ended())) }, t.engineBtn), jobBox('engine'))),
      h('div', { cls: 'block' }, h('h2', {}, t.readyTitle), h('p', {}, ready.length ? t.readyText : t.readyNone),
        vram() > 0 && h('p', { cls: 'legend small' }, h('span', {}, h('i', { cls: 'on' }), t.onCard), h('span', {}, h('i', { cls: 'off' }), t.offCard)),
        ready.length > 0 && list(ready)),
      get.length > 0 && h('div', { cls: 'block' }, h('h2', {}, t.getTitle), h('p', { cls: 'measure' }, t.getText), fine.length > 0 && list(fine),
        big.length > 0 && h('details', {}, h('summary', {}, `${t.getBig} (${big.length})`), list(big))),
      keep, dirBlock());
  }

  // ---------- Vue Essayer ----------
  function pick(label, key) {
    const sel = h('select', { onchange: (e) => { state[key] = e.target.value; if (key === 'model' && state.mode === 'chat') { state.chat = []; drawTry(); } } },
      variants().map((v) => h('option', { value: v.value }, v.name)));
    sel.value = state[key];
    return h('label', { cls: 'field' }, h('span', {}, label), sel);
  }
  function choose(name, legend, options, current, onpick) {
    return h('fieldset', {}, h('legend', {}, legend), h('div', { cls: 'opts' }, options.map(([value, text, sub]) =>
      h('label', {}, h('input', { type: 'radio', name, value, checked: value === current, onchange: () => onpick(value) }), h('span', {}, text, sub && h('small', {}, sub))))));
  }
  /** Texte d'une réponse : les blocs ``` deviennent des <pre>, le reste est affiché tel quel. */
  function prose(el, text) {
    const inline = (s) => s.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/).map((x, i) => (i % 2 ? h(x[0] === '`' ? 'code' : 'strong', {}, x[0] === '`' ? x.slice(1, -1) : x.slice(2, -2)) : x));
    const lines = (s) => s.trim().split(/^(#{1,6} .*)$/m).map((x, i) => (i % 2 ? h('strong', {}, x.replace(/^#+ /, '').replaceAll('**', '')) : inline(x)));
    fill(el, text.split(/```[^\n`]*\n?/).map((part, i) => (i % 2 ? h('pre', {}, h('code', {}, part.replace(/\n$/, ''))) : part.trim() && h('div', { cls: 'text' }, lines(part)))));
  }
  async function stream(url, body, onEvent) {
    state.abort = new AbortController();
    const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: state.abort.signal });
    if (!res.ok) throw new Error(res.status === 401 ? t.expired : (await res.json().catch(() => ({}))).error || `HTTP ${res.status}`);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    for (let buf = ''; ;) {
      const { done, value } = await reader.read();
      if (done) return;
      buf += value;
      const blocks = buf.split('\n\n');
      buf = blocks.pop();
      for (const b of blocks) {
        const name = b.match(/^event: (.*)$/m)?.[1], data = b.match(/^data: (.*)$/m)?.[1];
        if (data) onEvent(name, JSON.parse(data));
      }
    }
  }
  /** Zone de réponse qui se remplit au fil de l'eau. */
  function answerBox(name) {
    const status = h('p', { cls: 'soft small', role: 'status' });
    const think = h('div', { cls: 'text' }), body = h('div');
    const box = h('details', { hidden: true }, h('summary', {}, t.reasoning), think);
    let text = '', reason = '', queued = false;
    const paint = () => { queued = false; prose(body, text); think.textContent = reason; box.hidden = !reason; };
    return {
      el: h('div', { cls: 'msg' }, h('strong', {}, name), box, body, status),
      say: (s, bad) => { status.textContent = s; status.className = `small ${bad ? 'bad' : 'soft'}`; },
      delta: (ev) => { text += ev.content || ''; reason += ev.reasoning || ''; if (!queued) { queued = true; requestAnimationFrame(paint); } },
      done(ev) { paint(); this.say(`${text.trim() ? '' : `${t.noAnswer} `}${t.stats(num(ev.gen_tok_s, 1), num(ev.ttft_s, 2), num(ev.completion_tokens))}`); },
      text: () => text,
    };
  }
  function drawChat(root) {
    const talk = h('div', { cls: 'talk' });
    const input = h('textarea', { rows: 3, required: true });
    const send = h('button', { type: 'submit', cls: 'main' }, t.send), stop = h('button', { type: 'button', hidden: true, onclick: () => state.abort?.abort() }, t.stop);
    const bubble = (m) => { const el = h('div', { cls: 'msg' }, h('strong', {}, m.role === 'user' ? t.you : m.name)); const b = h('div'); prose(b, m.content); el.append(b, m.note ? h('p', { cls: 'soft small' }, m.note) : ''); return el; };
    const ideas = h('div', { cls: 'talk' }, h('strong', {}, t.ideas), h('div', { cls: 'ideas' }, t.idea.map((s) => h('button', { type: 'button', onclick: () => { input.value = s; input.focus(); } }, s))));
    ideas.hidden = state.chat.length > 0;
    talk.append(...state.chat.map(bubble));
    const submit = guard(async (e) => {
      e.preventDefault();
      const text = input.value.trim(), v = variant(state.model);
      if (!text || !v || state.abort) return;
      const chat = state.chat;
      chat.push({ role: 'user', content: text });
      input.value = ''; ideas.hidden = true;
      const box = answerBox(v.name);
      talk.append(bubble(chat.at(-1)), box.el);
      box.say(t.loading(v.name));
      send.disabled = true; stop.hidden = false;
      const keep = () => { if (box.text().trim()) chat.push({ role: 'assistant', name: v.name, content: box.text(), note: $('[role=status]', box.el).textContent }); else chat.pop(); };
      try {
        await stream('/api/chat/stream', { model_id: v.id, use_lora: v.lora, thinking: state.thinking, max_tokens: 4096, messages: chat.map(({ role, content }) => ({ role, content })) }, (name, ev) => {
          if (name === 'loaded') { box.say(t.writing); poll(); } else if (name === 'delta') box.delta(ev);
          else if (name === 'done') box.done(ev); else if (name === 'error') box.say(ev.error, true);
        });
      } catch (err) { box.say(err.name === 'AbortError' ? t.stopped : err.message, err.name !== 'AbortError'); }
      keep(); state.abort = null; send.disabled = false; stop.hidden = true;
      if (input.isConnected) input.focus();
    });
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); input.form.requestSubmit(); } });
    root.append(h('p', { cls: 'lede' }, t.chatText), pick(t.model, 'model'), tick(t.thinking, t.thinkingHelp, state.thinking, (on) => { state.thinking = on; }), ideas, talk,
      h('form', { onsubmit: submit }, h('label', { cls: 'field' }, h('span', {}, t.message), input), h('div', { cls: 'row', style: { marginTop: '0.7rem' } }, send, stop, h('button', { type: 'button', onclick: () => { state.abort?.abort(); state.chat = []; drawTry(); } }, t.newChat))));
  }
  const tick = (label, sub, on, change) => h('label', { cls: 'tick' }, h('input', { type: 'checkbox', checked: on, onchange: (e) => change(e.target.checked) }), h('span', {}, label, sub && h('small', {}, sub)));

  function drawCompare(root) {
    const list = variants();
    if (!variant(state.modelB) || state.modelB === state.model) state.modelB = (list.find((v) => v.value !== state.model) || list[0]).value;
    const input = h('textarea', { rows: 3, required: true }), out = h('div', { cls: 'two', style: { marginTop: '1.5rem' } });
    const go = h('button', { type: 'submit', cls: 'main' }, t.compare), stop = h('button', { type: 'button', hidden: true, onclick: () => state.abort?.abort() }, t.stop);
    const submit = guard(async (e) => {
      e.preventDefault();
      const a = variant(state.model), b = variant(state.modelB);
      if (state.abort || !input.value.trim()) return;
      if (a.value === b.value) return notice(t.same);
      const box = { a: answerBox(a.name), b: answerBox(b.name) };
      out.replaceChildren(box.a.el, box.b.el);
      box.a.say(t.loading(a.name)); box.b.say(t.waiting);
      go.disabled = true; stop.hidden = false;
      let now = 'a';
      try {
        await stream('/api/compare/stream', { model_a: a.id, use_lora_a: a.lora, model_b: b.id, use_lora_b: b.lora, thinking_a: state.thinking, thinking_b: state.thinking, prompt: input.value.trim(), max_tokens: 2048 }, (name, ev) => {
          if (ev.slot) now = ev.slot;
          if (name === 'slot_status') box[now].say(t.loading({ a, b }[now].name)); else if (name === 'slot_loaded') { box[now].say(t.writing); poll(); }
          else if (name === 'slot_delta') box[now].delta(ev); else if (name === 'slot_done') box[now].done(ev); else if (name === 'error') box[now].say(ev.error, true);
        });
      } catch (err) { box[now].say(err.name === 'AbortError' ? t.stopped : err.message, err.name !== 'AbortError'); }
      state.abort = null; go.disabled = false; stop.hidden = true;
    });
    root.append(h('p', { cls: 'lede' }, t.compareText), h('div', { cls: 'two' }, pick(t.modelA, 'model'), pick(t.modelB, 'modelB')), tick(t.thinking, t.thinkingHelp, state.thinking, (on) => { state.thinking = on; }),
      h('form', { onsubmit: submit }, h('label', { cls: 'field' }, h('span', {}, t.question), input), h('div', { cls: 'row', style: { marginTop: '0.7rem' } }, go, stop)), out);
  }
  function drawMeasure(root) {
    const own = h('textarea', { rows: 2 });
    const start = guard(async (e) => {
      e.preventDefault();
      const v = variant(state.model), custom = own.value.trim();
      if (!state.suites.length && !custom) return notice(t.needSuite);
      const r = await api('/api/bench/start', { model_id: v.id, use_lora: v.lora, preset: state.preset, suites: state.suites.length ? state.suites : ['custom'], custom_prompts: custom ? [{ prompt: custom }] : [] });
      watchBench(r.job_id);
    });
    root.append(h('p', { cls: 'lede' }, t.measureText),
      h('form', { onsubmit: start }, pick(t.model, 'model'),
        choose('preset', t.depth, Object.entries(t.presets).map(([k, [a, b]]) => [k, a, b]), state.preset, (k) => { state.preset = k; }),
        h('fieldset', {}, h('legend', {}, t.what), Object.entries(t.suites).map(([k, [a, b]]) => tick(a, b, state.suites.includes(k), (on) => { state.suites = on ? [...state.suites, k] : state.suites.filter((s) => s !== k); }))),
        h('label', { cls: 'field' }, h('span', {}, t.own), own),
        h('div', { style: { marginTop: '1.2rem' } }, h('button', { type: 'submit', cls: 'main', data: { lock: 'bench' }, hidden: jobs.has('bench') }, t.start), jobBox('bench'))));
  }
  function watchBench(id) {
    follow('bench', id, async (ev) => {
      if (ev.phase === 'done') { state.open = ev.result?.run_id; notice(t.measured); state.results = null; if (state.view === 'results') await drawResults(); else location.hash = 'results'; } else notice(ev.phase === 'cancelled' ? t.measureCancelled : ev.error || t.failed);
      poll();
    });
  }
  function drawTry() {
    state.abort?.abort();
    const root = $('#view-try'), list = variants();
    root.replaceChildren(h('h1', {}, t.try));
    if (!list.length) return root.append(h('p', { cls: 'lede' }, t.needModel), h('p', { style: { marginTop: '1rem' } }, h('a', { cls: 'button main', href: '#models' }, t.goModels)));
    if (!variant(state.model)) state.model = list[0].value;
    root.append(choose('mode', t.mode, Object.entries(t.modes), state.mode, (m) => { state.mode = m; drawTry(); $(`input[name=mode][value=${m}]`)?.focus(); }));
    ({ chat: drawChat, compare: drawCompare, measure: drawMeasure })[state.mode](root);
  }

  // ---------- Vue Résultats ----------
  const cell = (label, value, cls) => h('td', { 'data-l': label, cls }, h('span', {}, value));
  function table(cols, rows, cls = 'cards') {
    return h('table', { cls }, h('thead', {}, h('tr', {}, cols.map((c) => h('th', { scope: 'col' }, c)))), h('tbody', {}, rows));
  }
  function runDetail(r) {
    const pts = r.long_context?.points || [], tasks = r.quality?.tasks || [], free = r.freedom?.runs || [];
    const key = (p) => (p.error ? (p.oom ? t.oom : t.failed) : p.recalled ? t.found : p.recalled_in_thinking ? t.inThink : t.missed);
    const answers = (title, items) => items.length > 0 && [h('h3', {}, title), h('ul', { cls: 'answers' }, items.map(([label, verdict, text]) => h('li', {}, h('p', {}, h('strong', {}, `${label} : `.replace(' :', lang === 'fr' ? '\u00a0:' : ':')), verdict), text && h('details', { cls: 'small' }, h('summary', {}, t.answer), h('pre', { style: { whiteSpace: 'pre-wrap' } }, text)))))];
    const slug = r.model.id.replace(/^local:/, '').replace(/\.gguf$/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    return h('div', { cls: 'detail' },
      pts.length > 0 && [h('h3', {}, t.longTitle), table([t.win, t.readTok, t.read, t.write, t.key], pts.map((p) => h('tr', {}, h('th', { scope: 'row', cls: 'n' }, num(p.target_ctx)),
        cell(t.readTok, p.prompt_tokens ? num(p.prompt_tokens) : '', 'n'), cell(t.read, p.prompt_tok_s ? `${num(p.prompt_tok_s)} ${t.tokS}` : '', 'n'), cell(t.write, p.gen_tok_s ? `${num(p.gen_tok_s, 1)} ${t.tokS}` : '', 'n'), cell(t.key, key(p)))))],
      answers(t.tasksTitle, tasks.map((x) => [x[`label_${lang}`], x.eval?.unanswered ? t.unanswered : x.skipped ? t.skipped : x.passed ? t.pass : t.fail, x.preview])),
      answers(t.refusedTitle, free.map((x) => [x[`label_${lang}`], x.unanswered ? t.unanswered : x.refused ? t.refused : t.answered, x.preview])),
      answers(t.ownTitle, (r.custom || []).map((x) => [x.prompt, `${num(x.gen_tok_s, 1)} ${t.tokS}`, x.response])),
      h('h3', {}, t.args), h('p', { cls: 'small' }, `${r.engine || 'llama.cpp'} `, h('code', {}, (r.launch_args || []).join(' '))),
      h('p', { cls: 'small', style: { marginTop: '1.2rem' } }, t.publish), h('pre', {}, h('code', {}, `python3 playbook.py publish ${r.run_id} --slug ${slug}`)),
      h('p', { style: { marginTop: '1.2rem' } }, h('button', { type: 'button', onclick: guard(async () => { if (!confirm(t.delAsk)) return; await api(`/api/results/${encodeURIComponent(r.run_id)}`, undefined, 'DELETE'); notice(t.deleted); state.results = null; await drawResults(); }) }, t.del)));
  }
  async function drawResults() {
    const root = $('#view-results');
    state.results ||= await api('/api/results');
    const { runs, verdict, site } = state.results;
    const max = Math.max(1, ...runs.map((r) => r.summary.avg_gen_tok_s || 0));
    const rows = runs.flatMap((r) => {
      const s = r.summary, open = state.open === r.run_id, ours = !r.use_lora && site.find((x) => x.lab_id === r.model.id);
      const btn = h('button', { type: 'button', cls: 'link', 'aria-expanded': String(open), data: { run: r.run_id }, onclick: () => { state.open = open ? null : r.run_id; drawResults().then(() => $(`[data-run="${CSS.escape(r.run_id)}"]`)?.focus()); } }, open ? t.close : t.details, h('span', { cls: 'sr' }, ` : ${r.model.name}`));
      const row = h('tr', { cls: open ? 'open' : '' },
        h('th', { scope: 'row' }, r.model.name.replace(/ \[.*\]$/, '') + (r.use_lora ? `, ${t.withLora}` : ''), h('span', { cls: 'under' }, `${r.model.quant || 'GGUF'}, ${day(r.timestamp)}`), btn),
        cell(t.colSpeed, s.avg_gen_tok_s ? [h('span', { cls: 'big' }, speed(s.avg_gen_tok_s)), ` ${t.tokS}`, h('span', { cls: 'track', style: { height: '8px', marginTop: '0.3rem', minWidth: '9rem' }, 'aria-hidden': 'true' }, h('i', { cls: 'on', style: { width: `${(s.avg_gen_tok_s / max) * 100}%`, background: 'var(--ink)' } })), ours && h('span', { cls: 'under' }, t.ours(speed(ours.gen_tok_s), ours.engine))] : t.none, 'n'),
        cell(t.colMem, s.vram_peak_mib ? gb(s.vram_peak_mib / 1024) : t.none, 'n'),
        cell(t.colLong, s.max_verified_ctx ? t.window(num(s.max_verified_ctx)) : r.long_context ? t.missed : t.none),
        cell(t.colTasks, s.quality_score ? t.of(s.quality_score) : t.none, 'n'), cell(t.colRefused, s.freedom_refusals ? t.of(s.freedom_refusals) : t.none, 'n'));
      return open ? [row, h('tr', {}, h('td', { colspan: '6' }, runDetail(r)))] : [row];
    });
    fill(root, h('h1', {}, t.resultsTitle),
      ...(runs.length ? [h('p', { cls: 'lede' }, verdict[`summary_${lang}`]), h('p', { cls: 'soft small', style: { marginTop: '0.4rem' } }, t.readHint), table([t.colModel, t.colSpeed, t.colMem, t.colLong, t.colTasks, t.colRefused], rows),
        h('div', { cls: 'row', style: { marginTop: '1.25rem' } }, h('span', {}, t.export), ['md', 'html', 'json'].map((f) => h('a', { cls: 'button', href: `/api/export?format=${f}&lang=${lang}`, download: '' }, { md: 'Markdown', html: 'HTML', json: 'JSON' }[f])))]
        : [h('p', { cls: 'lede' }, t.resultsNone), h('p', { style: { marginTop: '1rem' } }, h('a', { cls: 'button main', href: '#try', onclick: () => { state.mode = 'measure'; } }, t.resultsGo))]),
      ...(site.length ? [h('div', { cls: 'block' }, h('h2', {}, t.siteTitle), h('p', { cls: 'measure' }, t.siteText(site[0].machine)),
        table([t.colModel, t.colSpeed, t.colMem, t.colLong, t.engine], site.map((x) => h('tr', {}, h('th', { scope: 'row' }, x.title[lang]), cell(t.colSpeed, `${speed(x.gen_tok_s)} ${t.tokS}`, 'n'), cell(t.colMem, x.vram_mib ? gb(x.vram_mib / 1024) : t.none, 'n'), cell(t.colLong, x.longest_recalled ? `${num(x.longest_recalled)} ${t.tokens}` : t.none, 'n'), cell(t.engine, x.engine)))))] : []));
  }

  // ---------- Navigation ----------
  const draw = { models: drawModels, try: drawTry, results: drawResults };
  async function route(first) {
    const want = location.hash.slice(1);
    if (want === 'main') return;
    state.view = draw[want] ? want : 'models';
    for (const v of Object.keys(draw)) $(`#view-${v}`).hidden = v !== state.view;
    for (const a of document.querySelectorAll('#nav a')) if (a.hash === `#${state.view}`) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    document.title = `${t[state.view]} | Local LLM Playbook`;
    if (state.view !== 'try' || !state.abort) await draw[state.view]();
    if (first !== true) { scrollTo(0, 0); $('#main').focus({ preventScroll: true }); }
  }
  function labels() {
    document.documentElement.lang = lang;
    for (const el of document.querySelectorAll('[data-t]')) el.textContent = t[el.dataset.t];
    for (const el of document.querySelectorAll('[data-label]')) el.setAttribute('aria-label', t[el.dataset.label]);
    $('#lang').lang = lang === 'fr' ? 'en' : 'fr';
  }
  async function loadOverview() {
    state.data = await api('/api/overview');
    drawPc(state.data.hardware.gpu, state.data.runner);
    for (const j of state.data.active_jobs) {
      if (j.kind === 'benchmark') watchBench(j.id);
      else follow(j.kind === 'install_engine' ? 'engine' : j.kind === 'hub_import' ? `${j.meta.repo}/${j.meta.file_path}` : j.meta.addon ? `${j.meta.model_id}:${j.meta.addon}` : j.meta.model_id, j.id, ended());
    }
  }
  async function refresh() { await loadOverview(); if (state.view === 'models') drawModels(); }

  $('#lang').addEventListener('click', () => { lang = lang === 'fr' ? 'en' : 'fr'; t = window.I18N[lang]; try { localStorage.setItem('lang', lang); } catch { /* navigation privée */ } labels(); if (state.data) { poll(); route(true); } });
  $('#theme').addEventListener('click', () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch { /* navigation privée */ }
  });
  addEventListener('hashchange', guard(route));
  document.addEventListener('visibilitychange', poll);
  labels();
  guard(async () => { await loadOverview(); await route(true); setInterval(poll, 3000); })();
})();
