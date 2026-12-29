// Page « Tester » : choisir, installer, connecter, mesurer. Aucune requête avant un clic. Tout ce qui vient d'un modèle ou d'un site passe par textContent.
import { ask, baseName, cleanBase, distinct, drawImage, feel, haystack, HEATS, makeTests, plan, PORTS, probe, remaining, ROUNDS, siblings, stats, TRIES, type Answer, type AppId, type Block, type Check, type Job, type Link, type LocalModel } from '../lib/bench';
import { benchText } from '../lib/bench-text';
import { tint } from '../lib/families';
import { best, fit, GIB, shortlist, total, type Os, type Pc, type Priority } from '../lib/fit';
import { optionCards, type Ctx } from '../lib/guide';
import { guideText, type Use } from '../lib/guide-text';
import { loadRepo, repoOf, searchRepos, type Repo, type Version } from '../lib/hub';
import { pcForm } from '../lib/pc';
import { setup, type App, type Target } from '../lib/setup';

const root = document.getElementById('bench')!;
const ctx = JSON.parse(root.dataset.ctx!) as Ctx, lang = ctx.lang, fr = lang === 'fr', b = benchText(lang), g = guideText(lang);
const $ = <T extends HTMLElement = HTMLElement>(s: string, r: ParentNode = root) => r.querySelector<T>(s)!;
const $$ = <T extends HTMLElement = HTMLElement>(s: string, r: ParentNode = root) => [...r.querySelectorAll<T>(s)];
const num = (v: number, d = 0) => new Intl.NumberFormat(fr ? 'fr-FR' : 'en-GB', { maximumFractionDigits: d, minimumFractionDigits: d }).format(v);
const gb = (bytes: number) => `${num(bytes / GIB, 1)}\u00a0${g.gb}`;
type Kid = Node | string | false | null | undefined;
function h(tag: string, props: Record<string, unknown> = {}, ...kids: Kid[]) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) { if (k.startsWith('on')) e.addEventListener(k.slice(2), v as EventListener); else if (v !== false && v != null) e.setAttribute(k, v === true ? '' : String(v)); }
  e.append(...kids.filter((x): x is Node | string => !!x));
  return e;
}
const picked = (form: HTMLFormElement, name: string) => String(new FormData(form).get(name) ?? '');
const choose = (name: string, value: string) => { const e = root.querySelector<HTMLInputElement>(`[name=${name}][value="${CSS.escape(value)}"]`); if (e) e.checked = true; return !!e; };
async function copy(el: HTMLElement, text: string) {
  const was = el.textContent!;
  try { await navigator.clipboard.writeText(text); el.textContent = b.copied; setTimeout(() => { el.textContent = was; }, 1600); } catch { /* le texte reste sélectionnable */ }
}

// ---------- État ----------
const tests = makeTests(lang), skills = tests.filter((t) => t.group === 'skill').map((t) => t.id);
let pc: Pc, os: Os, target: (Target & { id?: string }) | null = null, link: Link | null = null, model: LocalModel | null = null, stop: AbortController | null = null, step = 1;
const page = { origin: location.origin, local: /^(localhost|127\.|\[::1\])/.test(location.hostname) };
const KEEP = 'tester'; // Le choix survit à un rechargement, le temps de l'onglet.
function save() { try { sessionStorage.setItem(KEEP, JSON.stringify({ target, app: picked(appForm, 'app'), step: Math.min(step, 3) })); } catch { /* navigation privée */ } }

// ---------- Étapes ----------
const open = (n: number) => n < 4 || !!(link && model);
function drawPath() { for (const x of $$<HTMLButtonElement>('.path button')) { const n = Number(x.dataset.go); x.disabled = !open(n) || !!stop; x.toggleAttribute('aria-current', false); if (n === step) x.setAttribute('aria-current', 'step'); x.classList.toggle('past', n < step); } }
function go(n: number, focus = true) {
  if (!open(n) || stop) return;
  step = n;
  for (const s of $$('[data-step]')) s.hidden = Number(s.dataset.step) !== n;
  if (n === 2) drawSetup();
  if (n === 4) drawPlan();
  drawPath(); save();
  if (!focus) return;
  $('.path').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
  $(`[data-step="${n}"] h2`).focus({ preventScroll: true });
}
root.addEventListener('click', (e) => {
  const el = (e.target as HTMLElement).closest<HTMLElement>('button');
  if (el?.dataset.go) go(Number(el.dataset.go));
  if (el?.dataset.model) take(el.dataset.model);
  if (el?.dataset.copy) copy(el, el.dataset.copy);
});

// ---------- 1. Choisir ----------
const pcEl = $<HTMLFormElement>('[data-pc]'), asks = $<HTMLFormElement>('[data-asks]'), form = pcForm(pcEl, g);
const offers = () => shortlist(ctx.models, picked(asks, 'use'), pc, picked(asks, 'want') as Priority);
function drawOffers() {
  ({ pc, os } = form.read());
  $('[data-options]').innerHTML = optionCards(ctx, { pc, os, use: picked(asks, 'use') as Use, way: 'app', model: target?.id ?? '' }, offers(), { show: b.pick, shown: b.picked });
  $<HTMLSelectElement>('[name=sys]').value = os;
}
pcEl.addEventListener('submit', (e) => e.preventDefault());
pcEl.addEventListener('change', (e) => { if ((e.target as HTMLElement).getAttribute('name') === 'gpu') form.versions(true); drawOffers(); if (repo) drawVersions(repo); });
asks.addEventListener('change', drawOffers);
function setTarget(t: Target & { id?: string }) { target = t; drawOffers(); go(2); }
function targetOf(id: string): (Target & { id?: string }) | null {
  const m = ctx.models.find((x) => x.id === id);
  if (!m) return null;
  const build = best(m, pc).build, f = build.files[0], main = build.files.filter((x) => !/mmproj/i.test(x.path));
  return { id: m.id, name: m.name, repo: f.repo, tag: build.tag, file: f.path.split('/').at(-1)!, size: gb(total(build) * GIB), parts: main.length, vision: m.use === 'see' || main.length < build.files.length };
}
function take(id: string) { const t = targetOf(id); if (t) setTarget(t); }

// Recherche sur Hugging Face, au clic.
let repo: Repo | null = null;
const hubOut = $('[data-hubout]');
$('[data-hub]').addEventListener('submit', async (e) => {
  e.preventDefault();
  const text = picked(e.target as HTMLFormElement, 'q'), id = repoOf(text);
  repo = null;
  hubOut.replaceChildren(h('p', {}, b.hubWait));
  try {
    if (id) return await showRepo(id);
    const hits = await searchRepos(text);
    hubOut.replaceChildren(hits.length ? h('div', {}, h('p', { class: 'small soft' }, b.hubHits), h('ul', { class: 'hits' }, ...hits.map((x) => h('li', {}, h('span', {}, h('strong', {}, x.id), h('small', {}, b.hubCount(num(x.downloads)))), h('button', { type: 'button', onclick: () => showRepo(x.id).catch(() => hubOut.replaceChildren(h('p', {}, b.hubFail))) }, b.hubSee))))) : h('p', {}, b.hubNone));
  } catch { hubOut.replaceChildren(h('p', {}, b.hubFail)); }
});
async function showRepo(id: string) { hubOut.replaceChildren(h('p', {}, b.hubWait)); repo = await loadRepo(id); drawVersions(repo); }
/** La version la plus complète qui passe à l'aise, entre 4 et 8 bits : même règle que pour nos propres modèles. */
function advised(r: Repo): Version | undefined {
  const fits = r.versions.filter((v) => ['fits', 'shared', 'cpu'].includes(fit({ use: 'chat', moe: r.moe }, v.build, pc)));
  return fits.find((v) => v.tag === 'Q4_K_M') ?? fits.find((v) => v.bits && v.bits >= 4 && v.bits <= 8) ?? fits[0];
}
function drawVersions(r: Repo, all = false) {
  if (!r.text) { hubOut.replaceChildren(h('p', {}, b.hubKind)); return; }
  if (!r.versions.length) { hubOut.replaceChildren(h('p', {}, b.hubNone)); return; }
  const top = advised(r), common = r.versions.filter((v) => v === top || /^(Q8_0|Q6_K|Q5_K_M|Q4_K_M|Q4_0|Q3_K_M|UD-IQ3_XXS|UD-Q2_K_XL)$/.test(v.tag)), list = all || common.length < 2 ? r.versions : common;
  hubOut.replaceChildren(h('h4', {}, b.hubVersions(r.name)), h('p', { class: 'small soft' }, b.hubBits), r.gated ? h('p', { class: 'warn' }, b.hubGated) : '',
    h('ul', { class: 'hits' }, ...list.map((v) => {
      const f = fit({ use: 'chat', moe: r.moe }, v.build, pc);
      return h('li', { class: f === 'no' ? 'off' : '' }, h('span', {}, h('strong', {}, v.tag), v === top && h('em', {}, b.advised), h('small', {}, `${gb(total(v.build) * GIB)}. ${g.fit[f]}`)),
        h('button', { type: 'button', disabled: f === 'no', onclick: () => setTarget({ name: r.name, repo: r.id, tag: v.tag, file: v.build.files[0].path.split('/').at(-1)!, size: gb(total(v.build) * GIB), parts: v.parts, vision: r.vision }) }, b.pick));
    })), list.length < r.versions.length ? h('button', { type: 'button', class: 'plain', onclick: () => drawVersions(r, true) }, `${b.hubMore} (${r.versions.length})`) : '');
}

// ---------- 2. Installer ----------
const appForm = $<HTMLFormElement>('[data-app]');
function drawSetup() {
  $('[data-s2]').textContent = target ? b.s2(target.name) : b.s2none;
  const list = setup(lang, picked(appForm, 'app') as App, picked(appForm, 'sys') as Os, target, page);
  // setup() échappe lui-même tout ce qui vient de l'extérieur.
  $('[data-setup]').innerHTML = list.map((x) => `<li><h3>${x.title}</h3>${x.body}<p class="done"><strong>${b.good}</strong> ${x.done}</p>${x.stuck ? `<p class="small soft"><strong>${b.ifStuck}</strong> ${x.stuck}</p>` : ''}</li>`).join('');
}
appForm.addEventListener('submit', (e) => e.preventDefault());
appForm.addEventListener('change', () => { drawSetup(); choose('from', picked(appForm, 'app')); drawFrom(); save(); });

// ---------- 3. Connecter ----------
const linkForm = $<HTMLFormElement>('[data-link]'), status = $('[data-status]');
const from = () => picked(linkForm, 'from') as AppId;
function drawFrom() { $('[data-address]').hidden = from() !== 'other'; status.replaceChildren(); }
linkForm.addEventListener('change', (e) => { if ((e.target as HTMLInputElement).name === 'from') { if (from() !== 'other') choose('app', from()); link = null; model = null; $('[data-found]').hidden = true; drawFrom(); drawPath(); save(); } });
linkForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const a = from(), base = a === 'other' ? cleanBase(picked(linkForm, 'base')) : PORTS[a];
  if (!base) { say('bad', b.badAddress); return; }
  const btn = $<HTMLButtonElement>('.solid', linkForm);
  btn.disabled = true; say('', b.finding);
  const r = await probe(a, base);
  btn.disabled = false; btn.textContent = b.recheck;
  link = r.state === 'ok' && r.link.models.length ? r.link : null;
  const how = a !== 'other' && h('p', {}, h('button', { type: 'button', onclick: () => go(2) }, b.howTo));
  if (link) say('good', b.ok(link.models.length));
  else if (r.state === 'ok') say('bad', b.empty, how);
  else if (r.state === 'blocked') say('bad', a === 'llamacpp' || a === 'other' ? b.blockedPort : b.blocked, how);
  else if (await denied()) say('bad', b.denied);
  else say('bad', b.absent, h('p', {}, b.toCheck), h('ul', {}, ...b.absentWhy[a].map((x) => h('li', {}, x))), how);
  const wanted = target && link?.models.find((m) => baseName(m.id) === baseName(target!.file) || baseName(m.id) === baseName(target!.repo) );
  const exact = wanted && target?.tag && link!.models.find((m) => baseName(m.id) === baseName(wanted.id) && m.quant === target!.tag!.toUpperCase());
  model = exact || wanted || link?.models[0] || null;
  drawModel(!!target && !!link && !wanted);
});
function say(cls: string, text: string, ...more: Kid[]) { status.className = cls; status.replaceChildren(h('p', {}, h('strong', {}, text)), ...more.filter((x): x is Node | string => !!x)); }
async function denied() {
  for (const name of ['loopback-network', 'local-network-access']) { try { if ((await navigator.permissions.query({ name: name as PermissionName })).state === 'denied') return true; } catch { /* nom inconnu de ce navigateur */ } }
  return false;
}
function drawModel(missing = false) {
  const box = $('[data-found]'), m = model;
  box.hidden = !m;
  drawPath();
  if (!m || !link) return;
  const sel = h('select', { onchange: (e: Event) => { model = link!.models[Number((e.target as HTMLSelectElement).value)]; drawModel(); } }, ...link.models.map((x, i) => h('option', { value: i, selected: x === m }, x.name)));
  const facts = [m.quant, m.params && b.paramsOf(num(m.params / 1e9, 1)), m.size && gb(m.size), m.vision && b.sees].filter((x): x is string => !!x);
  box.replaceChildren(...[missing && h('p', { class: 'warn' }, b.notFound(target!.name)), h('label', { class: 'addr' }, h('span', {}, b.model), sel), h('ul', { class: 'facts' }, ...facts.map((x) => h('li', {}, x))),
    h('p', { class: 'go' }, h('button', { type: 'button', class: 'solid big', 'data-go': 4 }, b.toMeasure))].filter((x): x is HTMLElement => !!x));
}

// ---------- 4. Mesurer : quoi ----------
const planForm = $<HTMLFormElement>('[data-plan]');
const box = (id: string) => $<HTMLInputElement>(`[name=block][value=${id}]`);
const profile = () => picked(planForm, 'profile'), short = () => profile() === 'quick';
const blocks = () => $$<HTMLInputElement>('[name=block]').filter((x) => x.checked && !x.disabled).map((x) => x.value as Block);
let second: LocalModel | null = null;
const jobsFor = (list: Block[]) => plan(list, short(), second ? 2 : 1, skills.filter((x) => x !== 'image' || model?.vision !== false));
function drawPlan() {
  if (!link || !model) return;
  $('[data-s4]').textContent = b.s4(model.name);
  const others = [...siblings(link.models, model), ...link.models.filter((x) => x.id !== model!.id && baseName(x.id) !== baseName(model!.id))];
  if (!second || !others.includes(second)) second = siblings(link.models, model)[0] ?? null;
  const slot = $('[data-versions]');
  if (others.length) {
    slot.replaceChildren(h('label', { class: 'addr' }, h('span', {}, b.against), h('select', { onchange: (e: Event) => { second = others[Number((e.target as HTMLSelectElement).value)]; drawCounts(); } },
      ...others.map((x, i) => h('option', { value: i, selected: x === second }, `${x.name}${x.quant ? ` (${x.quant})` : ''}${baseName(x.id) === baseName(model!.id) ? '' : `, ${b.notSame}`}`)))));
    second ??= others[0];
  } else {
    second = null;
    const out = h('div', { class: 'small' });
    slot.replaceChildren(h('p', { class: 'small' }, link.app === 'llamacpp' ? b.oneOnly : b.noOther), h('button', { type: 'button', onclick: () => otherVersion(out) }, b.findOther), out);
  }
  box('versions').disabled = !others.length;
  if (!others.length) box('versions').checked = false;
  applyProfile(); drawHistory();
}
/** Propose une version nettement plus ou moins compressée que celle qui est chargée. */
async function otherVersion(out: HTMLElement) {
  const m = model!, id = target && (baseName(target.repo) === baseName(m.id) || baseName(target.file) === baseName(m.id)) ? target.repo : repoOf(m.id.replace(/^hf\.co\//, ''));
  if (!id) { out.replaceChildren(h('p', {}, b.getAny)); return; }
  out.replaceChildren(h('p', {}, b.hubWait));
  try {
    const r = await loadRepo(id), bits = m.bits ?? 4, ok = r.versions.filter((v) => v.bits && Math.abs(v.bits - bits) >= 2 && v.bits <= 8 && !['no', 'slow'].includes(fit({ use: 'chat', moe: r.moe }, v.build, pc)));
    const v = ok.find((x) => x.bits! > bits) ?? ok[0];
    if (!v) { out.replaceChildren(h('p', {}, b.getAny)); return; }
    const cmd = link!.app === 'ollama' ? `ollama pull hf.co/${r.id}:${v.tag}` : link!.app === 'llamacpp' ? `llama serve -hf ${r.id}:${v.tag}` : `https://huggingface.co/${r.id}`;
    out.replaceChildren(h('p', {}, link!.app === 'llamacpp' ? `${v.tag} (${gb(total(v.build) * GIB)})` : b.getOther(v.tag, gb(total(v.build) * GIB))), h('div', { class: 'copy' }, h('code', {}, cmd), h('button', { type: 'button', 'data-copy': cmd }, g.copy)));
  } catch { out.replaceChildren(h('p', {}, b.getAny)); }
}
function applyProfile() {
  const p = profile();
  if (p !== 'custom') for (const [id, on] of [['speed', true], ['skills', true], ['heat', p === 'full'], ['versions', p === 'full' && !!second && siblings(link!.models, model!).includes(second)]] as const) box(id).checked = on && !box(id).disabled;
  drawCounts();
}
function drawCounts() {
  const count = (id: Block) => (id === 'versions' ? jobsFor(['speed', 'skills', 'versions']).filter((j) => j.model === 1).length : jobsFor([id]).length);
  for (const x of $$('[data-count]')) { const id = x.dataset.count as Block; x.textContent = box(id).disabled ? '' : b.count(count(id)); }
}
planForm.addEventListener('change', (e) => {
  const el = e.target as HTMLInputElement;
  if (el.name === 'profile') applyProfile();
  if (el.name === 'block') { choose('profile', 'custom'); drawCounts(); }
});
const slider = $<HTMLInputElement>('[name=temp]');
slider.addEventListener('input', () => { $('[data-temp]').textContent = num(Number(slider.value), 1); });

// ---------- 4. Mesurer : la série ----------
interface Skill { id: string; question: string; answer: string; check: Check }
interface Heat { t: number; names: string[]; ok: number; of: number }
interface Round { model: LocalModel; write: number[]; read: number[]; first: number[]; readTokens?: number; skills: Skill[]; heat: Heat[] }
let rounds: Round[] = [];
const askName = b.tempQ;
planForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (stop || !link || !model) return;
  const progress = $('[data-progress]'), list = blocks(), jobs = jobsFor(list);
  if (!jobs.length) { progress.textContent = b.nothing; return; }
  const models = list.includes('versions') && second ? [model, second] : [model], setting = { temperature: Number(slider.value), think: $<HTMLInputElement>('[name=think]').checked };
  rounds = models.map((m) => ({ model: m, write: [], read: [], first: [], skills: [], heat: [] }));
  stop = new AbortController();
  const signal = stop.signal, took: number[] = [];
  busy(true);
  $('[data-stop]').scrollIntoView({ block: 'center' });
  const ids = models.map((m) => ({ id: Date.now() + Math.random(), model: m }));
  try {
    let loaded = -1;
    for (const [i, job] of jobs.entries()) {
      const m = models[job.model];
      if (loaded !== job.model) {
        progress.textContent = b.warm; now(m.name, '');
        await ask(link, m.id, 'Ok ?', { temperature: 0, think: false }, 4, signal);
        loaded = job.model;
      }
      const left = remaining(took, jobs.length - i), t0 = performance.now();
      progress.textContent = b.doing(i + 1, jobs.length) + (left ? `, ${b.left(left < 60 ? `${Math.max(5, Math.round(left / 5) * 5)} ${b.sec}` : `${Math.ceil(left / 60)} ${b.min}`)}` : '');
      $<HTMLProgressElement>('[data-bar]').value = i / jobs.length;
      await runJob(job, m, rounds[job.model], setting, signal);
      took.push((performance.now() - t0) / 1000);
      drawResult(false);
    }
    progress.textContent = '';
  } catch (err) { progress.textContent = signal.aborted ? b.stopped : `${b.broke} ${(err as Error).message}`; }
  stop = null; busy(false);
  drawResult(true);
  rounds.forEach((r, i) => remember(ids[i].id, r, setting));
  if (!signal.aborted && rounds[0].write.length + rounds[0].skills.length + rounds[0].heat.length) { $('[data-result] h3')?.focus({ preventScroll: true }); $('[data-result]').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
});
$('[data-stop]').addEventListener('click', () => stop?.abort());
function busy(on: boolean) {
  $('[data-live]').hidden = !on; $('[data-stop]').hidden = !on; $('[data-start]').hidden = on;
  for (const x of $$<HTMLInputElement>('input, select', planForm)) if (x !== box('versions')) x.disabled = on;
  box('versions').disabled = on || !link || link.models.length < 2;
  drawPath();
}
function now(title: string, text: string) { $('[data-now]').textContent = title; $('[data-text]').textContent = text; }
async function runJob(job: Job, m: LocalModel, r: Round, setting: { temperature: number; think: boolean }, signal: AbortSignal) {
  const t = tests.find((x) => x.id === job.test), title = t ? b.tests[t.id as keyof typeof b.tests][0] : b.hVary;
  const free = job.block === 'skills', s = { temperature: job.temperature ?? (free ? setting.temperature : 0.7), think: free && setting.think };
  const where = job.block === 'heat' ? b.atTemp(num(job.temperature!, 1)) : job.block === 'speed' ? b.runNo(job.round, ROUNDS) : '';
  now([rounds.length > 1 && (m.quant ?? m.name), title, where].filter(Boolean).join(', '), '');
  const live = $('[data-text]'), show = (text: string) => { live.textContent = text.trim() || b.thinking; live.scrollTop = live.scrollHeight; };
  const prompt = job.test === 'name' ? askName : job.test === 'read' ? String(t!.prompt).replace(haystack(lang), haystack(lang, job.round)) : t!.prompt;
  const content = job.test === 'image' ? [{ type: 'text' as const, text: String(prompt) }, { type: 'image_url' as const, image_url: { url: drawImage() } }] : prompt;
  let a: Answer;
  try { a = await ask(link!, m.id, content, s, t?.max ?? 1200, signal, show); } catch (e) {
    if (job.test !== 'image' || signal.aborted) throw e;
    m.vision = false; return; // le modèle refuse les images : l'exercice ne le concerne pas
  }
  if (job.test === 'write' && a.writeSpeed) r.write.push(a.writeSpeed);
  if (job.test === 'read') { if (a.readSpeed) r.read.push(a.readSpeed); r.readTokens = a.promptTokens; r.first.push(a.first); }
  if (job.block === 'heat') {
    let heat = r.heat.find((x) => x.t === job.temperature);
    if (!heat) r.heat.push((heat = { t: job.temperature!, names: [], ok: 0, of: 0 }));
    if (job.test === 'name') { const name = a.text.trim().split('\n')[0].replace(/[*«»"“”]/g, '').trim().slice(0, 60); if (name) heat.names.push(name); }
    else { heat.of++; if ((await t!.check!(a.text)).verdict === 'pass') heat.ok++; }
    return;
  }
  if (!t?.check || (job.test === 'read' && job.round > 1)) return;
  const check: Check = !a.text.trim() && a.cut ? { verdict: 'fail', why: b.cut } : await t.check(a.text);
  r.skills.push({ id: t.id, question: String(prompt), answer: a.text.trim(), check });
}

// ---------- Résultats ----------
const bars = (rows: { label: string; sub?: string; value: number; text: string }[], max: number, color: string) => h('ul', { class: 'hbars' }, ...rows.map((x) => h('li', {}, h('span', {}, h('strong', {}, x.label), x.sub && h('small', {}, x.sub)), h('span', { class: 'lane', 'aria-hidden': 'true' }, h('i', { style: `width:${Math.max(0.5, (100 * x.value) / (max || 1))}%;background:${color}` })), h('b', {}, x.text))));
const score = (r: Round) => { const d = r.skills.filter((x) => x.check.verdict !== 'you'); return { pass: d.filter((x) => x.check.verdict === 'pass').length, of: d.length }; };
const range = (v: number[], d: number) => { const s = stats(v)!; return num(s.min, d) === num(s.max, d) ? '' : b.spread(num(s.min, d), num(s.max, d)); };
function place(v: number) { const s = [0, 5, 20, 60, 160]; for (let i = 0; i < 4; i++) if (v < s[i + 1]) return Math.max(2, (i + (v - s[i]) / (s[i + 1] - s[i])) * 25); return 98; }
function drawResult(final: boolean) {
  const out = $('[data-result]'), r = rounds[0], color = tint(r.model.name) === 'var(--f-away)' ? 'var(--card)' : tint(r.model.name), w = stats(r.write), rd = stats(r.read), kids: Kid[] = [h('h3', { class: 'res', tabindex: -1 }, b.resOn(r.model.name))];
  if (w) kids.push(h('section', { class: 'card pace' },
    h('div', {}, h('h4', {}, b.rWrite), h('p', { class: 'fig' }, h('strong', {}, num(w.mean, 1)), ` ${b.tokS}`), h('p', { class: 'small soft' }, range(r.write, 1)), h('p', {}, b.feel[feel(w.mean)]),
      h('div', { class: 'scale', 'aria-hidden': 'true' }, h('i', { style: `left:${place(w.mean)}%` }), ...b.scale.map((x) => h('span', {}, x)))),
    h('div', {}, h('h4', {}, b.rRead), h('p', { class: 'fig' }, rd ? h('strong', {}, num(rd.mean)) : b.noRead, rd ? ` ${b.tokS}` : ''), rd ? h('p', { class: 'small soft' }, range(r.read, 0)) : '', h('p', { class: 'small' }, b.readHelp(r.readTokens ? num(r.readTokens) : `${b.about} ${num(2700)}`)),
      r.first.length ? h('p', { class: 'small soft' }, `${b.rFirst}${fr ? '\u00a0:' : ':'} ${num(stats(r.first)!.mean, 1)} s.`) : '')));
  if (r.heat.length) {
    const full = r.heat.filter((x) => x.names.length), at = (t: number) => num(t, t ? 1 : 0), label = (x: Heat) => `${b.temp} ${at(x.t)}`;
    const varied = full.map((x) => distinct(x.names)), most = full[varied.indexOf(Math.max(...varied))], judged = r.heat.filter((x) => x.of), top = Math.max(...judged.map((x) => x.ok)), safe = judged.find((x) => x.ok === top);
    const flat = new Set(varied).size === 1;
    kids.push(h('section', { class: 'card' }, h('h4', {}, b.temp), h('p', { class: 'small soft' }, b.hAsk),
      h('div', { class: 'duo' },
        h('div', {}, h('h5', {}, b.hVary), bars(full.map((x) => ({ label: label(x), sub: [...new Set(x.names)].slice(0, 2).join(', '), value: distinct(x.names), text: b.of(distinct(x.names), x.names.length) })), TRIES, color)),
        h('div', {}, h('h5', {}, b.hRight), bars(judged.map((x) => ({ label: label(x), value: x.ok, text: b.of(x.ok, x.of) })), Math.max(...judged.map((x) => x.of), 1), color))),
      final && r.heat.length === HEATS.length && judged.length === HEATS.length ? h('p', {}, h('strong', {}, `${safe && top ? b.hPrecise(at(safe.t)) : ''} ${flat ? b.hSame : b.hIdeas(at(most.t))}`)) : ''));
  }
  if (rounds.length > 1 && rounds[1].write.length) {
    const name = (x: Round) => (baseName(rounds[0].model.id) === baseName(rounds[1].model.id) ? (x.model.quant ?? x.model.name) : x.model.name), sub = (x: Round) => (x.model.size ? gb(x.model.size) : undefined);
    const sp = rounds.map((x) => ({ x, v: stats(x.write)?.mean ?? 0 })), max = Math.max(...sp.map((x) => x.v));
    kids.push(h('section', { class: 'card' }, h('h4', {}, b.blocks.versions[0]), h('div', { class: 'duo' },
      h('div', {}, h('h5', {}, b.rWrite), bars(sp.map(({ x, v }) => ({ label: name(x), sub: sub(x), value: v, text: `${num(v, 1)} ${b.tokS}` })), max, color)),
      h('div', {}, h('h5', {}, b.vRight), bars(rounds.map((x) => ({ label: name(x), value: score(x).pass, text: b.of(score(x).pass, score(x).of) })), Math.max(...rounds.map((x) => score(x).of)), color))), h('p', { class: 'small soft' }, b.vNote)));
  }
  for (const x of rounds) if (x.skills.length) kids.push(h('section', { class: 'card' }, h('h4', {}, rounds.length > 1 ? `${b.xTitle}, ${x.model.quant ?? x.model.name}` : b.xTitle), h('ul', { class: 'marks' }, ...x.skills.map((s) => skillRow(s)))));
  if (final) {
    const tips = advice(r);
    kids.push(h('section', { class: 'next' }, h('h4', {}, b.next), ...tips.map((x) => h('p', {}, x)), h('p', { class: 'small' }, b.caution), h('p', { class: 'go' }, h('button', { type: 'button', 'data-go': 1 }, b.tryOther))));
  }
  out.replaceChildren(...kids.filter((x): x is Node | string => !!x));
}
function skillRow(s: Skill) {
  const v = s.check.verdict, mark = h('span', { class: `mark ${v}` }, v === 'pass' ? b.pass : v === 'fail' ? b.fail : b.you), name = b.tests[s.id as keyof typeof b.tests][0];
  const judge = (ok: boolean) => { s.check = { verdict: ok ? 'pass' : 'fail', why: ok ? b.admits : b.invents }; drawResult(true); rememberAgain(); };
  return h('li', {}, mark, h('div', {}, h('strong', {}, name), v === 'you'
    ? h('div', { class: 'judge' }, h('p', {}, b.trapAsk(s.check.why === 'admit')), h('div', { class: 'answer' }, s.answer), h('button', { type: 'button', disabled: !!stop, onclick: () => judge(true) }, b.admits), h('button', { type: 'button', disabled: !!stop, onclick: () => judge(false) }, b.invents))
    : h('p', {}, s.check.why),
  h('details', { class: 'small' }, h('summary', {}, b.details), h('p', { class: 'q' }, s.question.length > 700 ? `${s.question.slice(0, 420)}\n[...]\n${s.question.slice(-90)}` : s.question), h('h5', {}, b.hisAnswer), h('div', { class: 'answer' }, s.answer))));
}
function advice(r: Round): string[] {
  const out: string[] = [], w = stats(r.write), f = w && feel(w.mean), fails = r.skills.filter((x) => x.check.verdict === 'fail'), { pass, of } = score(r);
  if (f === 'slow') out.push(b.tips.slow);
  if (fails.some((x) => x.id === 'trap')) out.push(b.tips.trap);
  if (fails.length >= 3) out.push(b.tips.weak);
  else if (fails.some((x) => x.id !== 'trap')) out.push(b.missed(fails.filter((x) => x.id !== 'trap').map((x) => b.skills[x.id as keyof typeof b.skills]).join(', ')));
  if (of >= 3 && of - pass <= 1 && f === 'instant') out.push(b.tips.room);
  else if (of >= 3 && of - pass <= 1 && (f === 'read' || f === 'fast')) out.push(b.tips.good);
  return out;
}

// ---------- Essais gardés dans le navigateur ----------
interface Run { id: number; model: string; quant?: string; temp: number; think: boolean; write?: number; read?: number; pass: number; of: number }
const KEY = 'essais';
const load = (): Run[] => { try { const x = JSON.parse(localStorage.getItem(KEY) ?? '[]'); return Array.isArray(x) ? x : []; } catch { return []; } };
const store = (x: Run[]) => { try { localStorage.setItem(KEY, JSON.stringify(x.slice(0, 20))); } catch { /* navigation privée */ } };
let lastRuns: { run: Run; round: Round }[] = [];
function remember(id: number, r: Round, s: { temperature: number; think: boolean }) {
  if (!r.write.length && !r.skills.length) return;
  const { pass, of } = score(r), run: Run = { id, model: r.model.name, quant: r.model.quant, temp: s.temperature, think: s.think && link?.app !== 'lmstudio', write: stats(r.write)?.mean, read: stats(r.read)?.mean, pass, of };
  if (r === rounds[0]) lastRuns = [];
  lastRuns.push({ run, round: r });
  store([run, ...load().filter((x) => x.id !== id)]);
  drawHistory();
}
function rememberAgain() { for (const x of lastRuns) Object.assign(x.run, score(x.round)); const ids = lastRuns.map((x) => x.run.id); store([...lastRuns.map((x) => x.run), ...load().filter((x) => !ids.includes(x.id))]); drawHistory(); }
function drawHistory() {
  const runs = load(), out = $('[data-history]');
  if (!runs.length) { out.replaceChildren(); return; }
  const top = Math.max(1, ...runs.map((x) => Number(x.write) || 0));
  const row = (x: Run) => [String(x.model), String(x.quant ?? ''), `${num(Number(x.temp), 1)}${x.think ? `, ${b.thinkS}` : ''}`, x.write ? `${num(Number(x.write), 1)} ${b.tokS}` : '', x.read ? `${num(Number(x.read))} ${b.tokS}` : '', b.of(Number(x.pass), Number(x.of))];
  const text = [b.hCols.join('\t'), ...runs.map((x) => row(x).join('\t'))].join('\n');
  out.replaceChildren(h('h3', {}, b.history), h('p', { class: 'soft' }, b.hText),
    h('table', { class: 'cards' }, h('thead', {}, h('tr', {}, ...b.hCols.map((c) => h('th', { scope: 'col' }, c)))), h('tbody', {}, ...runs.map((x) => h('tr', {}, ...row(x).map((v, i) => (i === 0 ? h('th', { scope: 'row' }, v) : h('td', { 'data-l': b.hCols[i] }, h('span', {}, v, i === 3 && x.write ? h('i', { class: 'bar', style: `width:${Math.round((Number(x.write) / top) * 100)}%;background:${tint(String(x.model))}` }) : '')))))))),
    h('p', { class: 'go' }, h('button', { type: 'button', onclick: (e: Event) => copy(e.currentTarget as HTMLElement, text) }, b.copy), h('button', { type: 'button', onclick: () => { store([]); lastRuns = []; drawHistory(); } }, b.clear)));
}

// ---------- Démarrage ----------
const ua = navigator.userAgent, warn = $('[data-warn]');
const note = /Android|iPhone|iPad|Mobile/i.test(ua) ? b.phone : !window.isSecureContext ? b.insecure : /Safari/.test(ua) && !/Chrome|Chromium|Edg/.test(ua) ? b.safari : '';
warn.textContent = note; warn.hidden = !note;
const asked = new URLSearchParams(location.search);
$('[data-note]').textContent = form.load(asked) ? g.mine : form.detect();
if (['chat', 'work', 'see'].includes(asked.get('use') ?? '')) choose('use', asked.get('use')!);
drawOffers();
let was: { target?: Target & { id?: string }; app?: string; step?: number } = {};
try { was = JSON.parse(sessionStorage.getItem(KEEP) ?? '{}') ?? {}; } catch { /* rien à reprendre */ }
const app = asked.get('app') ?? was.app;
if (app && ['lmstudio', 'ollama', 'llamacpp'].includes(app)) { choose('app', app); choose('from', app); }
if (asked.get('model')) { target = targetOf(asked.get('model')!); drawOffers(); go(3, false); } // vient du guide de l'accueil : le modèle est déjà installé
else if (was.target?.repo && repoOf(was.target.repo)) { target = was.target; drawOffers(); if (was.step && was.step > 1) go(was.step, false); }
drawFrom(); drawPath();
