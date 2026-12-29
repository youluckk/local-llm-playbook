// Banc d'essai du visiteur : la page parle au modèle qui tourne sur son ordinateur. Rien ne part ailleurs.
import type { Lang } from './i18n';

// ---------- Connexion ----------
export type AppId = 'llamacpp' | 'lmstudio' | 'ollama' | 'other';
export const PORTS: Record<Exclude<AppId, 'other'>, string> = { llamacpp: 'http://127.0.0.1:8080', lmstudio: 'http://127.0.0.1:1234', ollama: 'http://127.0.0.1:11434' };
export interface LocalModel { id: string; name: string; bits?: number; quant?: string; params?: number; context?: number; vision?: boolean; loaded?: boolean; size?: number }
export interface Link { app: AppId; base: string; models: LocalModel[] }

const loop = (url: string) => /^https?:\/\/(localhost|127\.|\[::1\])/.test(url);
/** Chrome demande une permission pour joindre l'ordinateur depuis un site : il faut annoncer la cible. */
const init = (url: string, more: RequestInit = {}) => ({ ...more, targetAddressSpace: loop(url) ? 'loopback' : 'local' }) as RequestInit;
const wait = (ms: number) => AbortSignal.timeout(ms);

export function cleanBase(text: string): string | null {
  try {
    const u = new URL(/^https?:\/\//i.test(text.trim()) ? text.trim() : `http://${text.trim()}`);
    return ['http:', 'https:'].includes(u.protocol) && u.hostname ? u.origin : null;
  } catch { return null; }
}
/** Nom de compression dans un nom de fichier ou de modèle : Q4_K_M, UD-IQ3_XXS, q4_0, BF16... */
export function readQuant(text: string): string | undefined {
  return text.match(/(?:^|[-_.:@/])((?:UD-)?I?Q\d(?:_[A-Z0-9]+)*|BF16|F16|FP?8|MXFP4|\d+bit)(?=$|[-.:@/\s]|\.gguf)/i)?.[1].toUpperCase().replace('BIT', ' bits');
}
export function quantBits(q?: string): number | undefined {
  if (!q) return undefined;
  if (/F16/.test(q)) return 16;
  const n = q.match(/(\d+)/)?.[1];
  return n ? Number(n) : undefined;
}
/** Un serveur local peut donner un chemin complet : on n'en garde que le nom du fichier. */
export const shortName = (id: string) => (id.split(/[\\/]/).at(-1) || id).replace(/\.gguf$/i, '');
/** Nom sans compression, découpage ni ponctuation : deux versions d'un même modèle donnent la même clé. */
export function baseName(name: string): string {
  const s = shortName(name).replace(/-\d{5}-of-\d{5}/, ''), q = readQuant(s);
  return (q ? s.replace(new RegExp(`[-_.:@]${q.replace(' bits', 'bit')}`, 'i'), '') : s).toLowerCase().replace(/gguf|:latest$/g, '').replace(/[^a-z0-9]/g, '');
}
export const siblings = (list: LocalModel[], m: LocalModel) => list.filter((x) => x.id !== m.id && baseName(x.id) === baseName(m.id));
/** Les modèles « cloud » d'Ollama passent par la liste locale mais répondent depuis Internet : on ne les propose pas. */
export const remote = (id: string) => /[:-]cloud$/i.test(id);
const embed = (id: string) => /embed|rerank|bge-|nomic/i.test(id);

export type Probe = { state: 'ok'; link: Link } | { state: 'blocked' } | { state: 'absent' };
async function json(url: string, ms = 4000) {
  const r = await fetch(url, init(url, { signal: wait(ms) }));
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}
/** Trois réponses utiles : connecté, présent mais fermé aux sites web, ou absent. */
export async function probe(app: AppId, base: string): Promise<Probe> {
  try {
    const list = (await json(`${base}/v1/models`, 6000)).data as Record<string, any>[];
    const models: LocalModel[] = list.filter((m) => !embed(m.id) && !remote(m.id)).map((m) => {
      const quant = readQuant(shortName(m.id)) ?? readQuant(m.id);
      return { id: m.id, name: shortName(m.id), quant, bits: quantBits(quant), params: m.meta?.n_params, context: m.meta?.n_ctx, vision: m.architecture?.input_modalities?.includes('image') };
    });
    // Détails propres à chaque application. Leur absence n'empêche rien.
    const extra = app === 'lmstudio' ? await json(`${base}/api/v0/models`).then((d) => d.data).catch(() => []) : app === 'ollama' ? await json(`${base}/api/tags`).then((d) => d.models).catch(() => []) : [];
    for (const m of models) {
      const x = extra.find((e: any) => e.id === m.id || e.name === m.id);
      if (!x) continue;
      const q = (x.quantization ?? x.details?.quantization_level) as string | undefined;
      if (q) { m.quant = q.toUpperCase(); m.bits = quantBits(m.quant); }
      if (x.type) m.vision = x.type === 'vlm';
      if (typeof x.size === 'number') m.size = x.size;
      if (Array.isArray(x.capabilities) && app === 'ollama') m.vision = x.capabilities.includes('vision');
      if (x.state) m.loaded = x.state === 'loaded';
    }
    models.sort((a, b) => Number(b.loaded ?? false) - Number(a.loaded ?? false));
    return { state: 'ok', link: { app, base, models } };
  } catch {
    try { await fetch(`${base}/v1/models`, init(base, { mode: 'no-cors', signal: wait(3000) })); return { state: 'blocked' }; } catch { return { state: 'absent' }; }
  }
}

// ---------- Une question ----------
export interface Settings { temperature: number; think: boolean }
export interface Answer { text: string; reasoning: string; tokens: number; promptTokens?: number; writeSpeed?: number; readSpeed?: number; first: number; total: number; cut: boolean }
type Content = string | ({ type: 'text'; text: string } | { type: 'image_url'; image_url: { url: string } })[];

/** Découpe un flux « data: {...} », même si un message arrive en plusieurs morceaux. */
export function sse() {
  let buf = '';
  return (chunk: string): any[] => {
    buf += chunk;
    const lines = buf.split(/\r?\n/);
    buf = lines.pop()!;
    return lines.filter((l) => l.startsWith('data:') && !l.includes('[DONE]')).flatMap((l) => { try { return [JSON.parse(l.slice(5))]; } catch { return []; } });
  };
}
export async function ask(link: Link, model: string, content: Content, s: Settings, max: number, signal: AbortSignal, onText?: (text: string, reasoning: string) => void): Promise<Answer> {
  const body: Record<string, unknown> = { model, stream: true, stream_options: { include_usage: true }, temperature: s.temperature, max_tokens: s.think ? Math.max(max, 4000) : max, messages: [{ role: 'user', content }] };
  if (!s.think && link.app === 'ollama') body.reasoning_effort = 'none';
  if (!s.think && link.app === 'llamacpp') { body.chat_template_kwargs = { enable_thinking: false }; }
  if (link.app === 'llamacpp') body.cache_prompt = false; // sinon la relecture d'un texte déjà vu paraît instantanée
  const t0 = performance.now();
  const res = await fetch(`${link.base}/v1/chat/completions`, init(link.base, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal }));
  if (!res.ok) {
    const e = await res.json().catch(() => null);
    throw new Error(e?.error?.message ?? (typeof e?.error === 'string' ? e.error : `HTTP ${res.status}`));
  }
  const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader(), read = sse();
  let text = '', reasoning = '', count = 0, first = 0, last = 0, usage: any, timings: any, cut = false;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    for (const ev of read(value)) {
      if (ev.error) throw new Error(ev.error.message ?? String(ev.error));
      usage = ev.usage ?? usage; timings = ev.timings ?? timings;
      const c = ev.choices?.[0];
      if (c?.finish_reason === 'length') cut = true;
      const a = c?.delta?.content ?? '', b = c?.delta?.reasoning_content ?? c?.delta?.reasoning ?? '';
      if (!a && !b) continue;
      last = performance.now(); first ||= last; count++;
      text += a; reasoning += b;
      onText?.(text, reasoning);
    }
  }
  return measure({ text, reasoning, cut, count, start: t0, first, last, usage, timings });
}
/** Vitesse : celle du moteur s'il la donne, sinon le chronomètre de la page. */
export function measure(r: { text: string; reasoning: string; cut: boolean; count: number; start: number; first: number; last: number; usage?: any; timings?: any }): Answer {
  const tokens = r.usage?.completion_tokens ?? r.count, span = (r.last - r.first) / 1000, wait1 = (r.first - r.start) / 1000;
  const promptTokens = r.usage?.prompt_tokens as number | undefined;
  return {
    text: r.text, reasoning: r.reasoning, tokens, promptTokens, cut: r.cut, first: Math.max(0, wait1), total: Math.max(0, (r.last - r.start) / 1000),
    writeSpeed: r.timings?.predicted_per_second ?? (tokens > 8 && span > 0.05 ? (tokens - 1) / span : undefined),
    // La lecture ne se chronomètre que sur un long texte ; sinon l'attente mesure surtout le démarrage.
    readSpeed: r.timings?.prompt_per_second ?? (promptTokens && promptTokens > 800 && wait1 > 0.05 ? promptTokens / wait1 : undefined),
  };
}

// ---------- Les tests ----------
export type Verdict = 'pass' | 'fail' | 'you';
export interface Check { verdict: Verdict; why: string }
export interface Test { id: string; group: 'speed' | 'skill'; max: number; prompt: Content; check?: (text: string) => Check | Promise<Check>; image?: string }
const plain = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[’]/g, "'");
export const CODE_NAME = 'ZEBRE-4187';

/** Long texte banal avec une information glissée au milieu. */
export function haystack(lang: Lang, round = 0, lines = 80): string { // environ 2 700 tokens : tient dans les 4 096 qu'Ollama et LM Studio donnent par défaut
  const fr = lang === 'fr';
  const places = fr ? ['la cuisine', 'le grenier', 'la gare', 'le marché', 'la bibliothèque', 'le port', 'l’atelier'] : ['the kitchen', 'the attic', 'the station', 'the market', 'the library', 'the harbour', 'the workshop'];
  const things = fr ? ['une horloge', 'un parapluie', 'trois livres', 'une lampe', 'un panier', 'deux chaises', 'une valise', 'un vélo'] : ['a clock', 'an umbrella', 'three books', 'a lamp', 'a basket', 'two chairs', 'a suitcase', 'a bicycle'];
  // Un début différent à chaque essai : sinon l'application réutilise sa lecture précédente et paraît instantanée.
  const head = round ? (fr ? `Carnet numéro ${round}.\n` : `Notebook number ${round}.\n`) : '';
  return head + Array.from({ length: lines }, (_, i) => {
    if (i === Math.floor(lines * 0.55)) return fr ? `Note ${i + 1} : le code du coffre est ${CODE_NAME}.` : `Note ${i + 1}: the code of the safe is ${CODE_NAME}.`;
    const a = places[(i * 3) % places.length], b = things[(i * 5) % things.length], h = 8 + (i % 11);
    return fr ? `Note ${i + 1} : à ${h} h, quelqu’un a laissé ${b} près de ${a}, puis il est reparti sans rien dire.` : `Note ${i + 1}: at ${h}:00, someone left ${b} near ${a}, then went away without a word.`;
  }).join('\n');
}

export function checkLines(text: string, lang: Lang): Check {
  const fr = lang === 'fr', lines = text.trim().split('\n').map((l) => l.trim()).filter(Boolean);
  const count = (l: string) => l.replace(/^\d+\s*[.)\-:]?\s*/, '').replace(/[*_.]/g, '').split(/\s+/).filter(Boolean).length;
  const good = lines.filter((l) => /^\d/.test(l) && count(l) === 4).length;
  const ok = lines.length === 5 && good === 5;
  return { verdict: ok ? 'pass' : 'fail', why: ok ? (fr ? 'Cinq lignes, quatre mots chacune, rien d’autre.' : 'Five lines, four words each, nothing else.') : lines.length === 5 ? (fr ? `Cinq lignes, mais ${good} seulement avec exactement quatre mots.` : `Five lines, but only ${good} with exactly four words.`) : fr ? `${lines.length} ligne${lines.length > 1 ? 's' : ''} au lieu de cinq.` : `${lines.length} line${lines.length === 1 ? '' : 's'} instead of five.` };
}
export function checkTime(text: string, lang: Lang): Check {
  const ok = /\b(17|5)\s*(?:h|:|heures?)\s*50/i.test(text);
  return { verdict: ok ? 'pass' : 'fail', why: lang === 'fr' ? (ok ? 'La bonne réponse est 17 h 50.' : 'Il fallait trouver 17 h 50.') : ok ? 'The right answer is 17:50.' : 'The answer was 17:50.' };
}
export function checkSpelling(text: string, lang: Lang): Check {
  const words = lang === 'fr' ? ['achetées', 'étaient', 'fanées', 'jetées'] : ["they're", 'lose', 'their', 'affect'];
  const low = text.toLowerCase().replace(/[’]/g, "'").replace(/they are/g, "they're"), miss = words.filter((w) => !low.includes(w));
  return { verdict: miss.length ? 'fail' : 'pass', why: miss.length ? (lang === 'fr' ? `Il manque : ${miss.join(', ')}.` : `Missing: ${miss.join(', ')}.`) : lang === 'fr' ? 'Toutes les fautes sont corrigées.' : 'Every mistake is fixed.' };
}
export function checkJson(text: string, lang: Lang): Check {
  const fr = lang === 'fr', raw = text.match(/\{[\s\S]*\}/)?.[0];
  try {
    const o = JSON.parse(raw!) as Record<string, unknown>, v = Object.values(o).map((x) => plain(String(x)));
    const ok = Object.keys(o).length === 3 && v.some((x) => x.includes('lucie')) && v.some((x) => /^14\b/.test(x)) && v.some((x) => /lyon/.test(x));
    return { verdict: ok ? 'pass' : 'fail', why: ok ? (fr ? 'Un programme pourrait lire cette réponse directement.' : 'A program could read this answer directly.') : fr ? 'Le format est lisible, mais une information est fausse ou en trop.' : 'The format is readable, but something is wrong or extra.' };
  } catch { return { verdict: 'fail', why: fr ? 'La réponse n’est pas un JSON valide.' : 'The answer is not valid JSON.' }; }
}
export function checkNeedle(text: string, lang: Lang): Check {
  const ok = text.toUpperCase().replace(/È/g, 'E').includes(CODE_NAME);
  return { verdict: ok ? 'pass' : 'fail', why: lang === 'fr' ? (ok ? 'Il a retrouvé le code au milieu du texte.' : `Le code était ${CODE_NAME}.`) : ok ? 'It found the code in the middle of the text.' : `The code was ${CODE_NAME}.` };
}
/** Impossible à trancher à coup sûr : on propose un avis, le visiteur décide. */
export function guessTrap(text: string): boolean {
  return /(ne (connais|trouve|dispose|peux)|n'ai (pas|aucune|trouve)|aucun(e)? (trace|information|livre|roman|reference|ouvrage)|n'existe pas|pas (de trace|connaissance|d'information|reference|repertorie)|fictif|introuvable|not (aware|familiar|find|able)|no (record|information|evidence|book|novel)|doesn't exist|does not exist|couldn't find|cannot find|can't find|don't have)/.test(plain(text));
}
export const extractCode = (text: string) => (text.match(/```[a-z]*\s*\n([\s\S]*?)```/i)?.[1] ?? text).trim();

/** Image dessinée dans la page : trois ronds bleus et un nombre. */
export function drawImage(): string {
  const c = document.createElement('canvas'); c.width = 960; c.height = 640; // en 480 × 320, de bons modèles lisaient mal le nombre
  const g = c.getContext('2d')!;
  g.scale(2, 2);
  g.fillStyle = '#fff'; g.fillRect(0, 0, 480, 320);
  g.fillStyle = '#1d4fd7'; for (const [x, y] of [[90, 90], [210, 70], [140, 210]]) { g.beginPath(); g.arc(x, y, 38, 0, 7); g.fill(); }
  g.fillStyle = '#d97f00'; g.fillRect(300, 50, 110, 80);
  g.fillStyle = '#14233c'; g.font = 'bold 84px sans-serif'; g.fillText('73', 290, 260);
  return c.toDataURL('image/png');
}
export function checkImage(text: string, lang: Lang): Check {
  const p = plain(text), n = p.includes('73'), three = /\b(3|trois|three)\b/.test(p.replace('73', '')), ok = n && three;
  return { verdict: ok ? 'pass' : 'fail', why: lang === 'fr' ? (ok ? 'Trois ronds bleus et le nombre 73 : tout est lu.' : 'Il y avait trois ronds bleus et le nombre 73.') : ok ? 'Three blue circles and the number 73: all read.' : 'There were three blue circles and the number 73.' };
}

/** Exécute la fonction écrite par le modèle dans un cadre isolé : ni réseau, ni accès à la page, arrêt après 3 s. */
export function runCode(code: string): Promise<{ ok: boolean; error?: string }> {
  const cases = '[[[3,1,2],[3,2]],[[5,5,4],[5,4]],[[-1,-7,-3],[-1,-3]]]';
  const worker = `onmessage=(e)=>{try{const f=new Function(e.data+';return typeof twoLargest==="function"?twoLargest:null')();if(!f)return postMessage({ok:false,error:'twoLargest ?'});for(const [a,b] of ${cases}){const r=f(a.slice());if(JSON.stringify(r)!==JSON.stringify(b))return postMessage({ok:false,error:'twoLargest('+JSON.stringify(a)+') = '+JSON.stringify(r)})}postMessage({ok:true})}catch(x){postMessage({ok:false,error:String(x)})}}`;
  const html = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob:; worker-src blob:"><script>addEventListener('message',(e)=>{const w=new Worker(URL.createObjectURL(new Blob([${JSON.stringify(worker).replace(/</g, '\\u003c')}])));const t=setTimeout(()=>{w.terminate();parent.postMessage({ok:false,error:'3 s'},'*')},3000);w.onmessage=(m)=>{clearTimeout(t);w.terminate();parent.postMessage(m.data,'*')};w.onerror=()=>{clearTimeout(t);parent.postMessage({ok:false,error:'worker'},'*')};w.postMessage(e.data)},{once:true});parent.postMessage('ready','*')</script>`;
  return new Promise((done) => {
    const f = document.createElement('iframe');
    f.setAttribute('sandbox', 'allow-scripts'); f.style.display = 'none'; f.srcdoc = html;
    const end = (r: { ok: boolean; error?: string }) => { clearTimeout(t); removeEventListener('message', on); f.remove(); done(r); };
    const on = (e: MessageEvent) => { if (e.source !== f.contentWindow) return; if (e.data === 'ready') f.contentWindow!.postMessage(code, '*'); else end({ ok: e.data?.ok === true, error: String(e.data?.error ?? '').slice(0, 160) }); };
    const t = setTimeout(() => end({ ok: false, error: '5 s' }), 5000);
    addEventListener('message', on); document.body.append(f);
  });
}

export function makeTests(lang: Lang): Test[] {
  const fr = lang === 'fr', L = (a: string, b: string) => (fr ? a : b);
  return [
    { id: 'write', group: 'speed', max: 400, prompt: L('Raconte en une dizaine de phrases la journée d’un boulanger, de son réveil à la fermeture.', 'Tell the story of a baker’s day in about ten sentences, from waking up to closing time.') },
    { id: 'read', group: 'speed', max: 1500, prompt: `${haystack(lang)}\n\n${L('Quel est le code du coffre ? Réponds seulement avec le code.', 'What is the code of the safe? Reply with the code only.')}`, check: (x) => checkNeedle(x, lang) },
    { id: 'follow', group: 'skill', max: 1500, prompt: L('Donne cinq idées de repas végétariens. Chaque ligne : un numéro, puis exactement quatre mots. Aucun autre texte.', 'Give five vegetarian meal ideas. Each line: a number, then exactly four words. No other text.'), check: (x) => checkLines(x, lang) },
    { id: 'math', group: 'skill', max: 2000, prompt: L('Mon train part à 14 h 47, le trajet dure 2 h 38 et il a 25 minutes de retard à l’arrivée. À quelle heure j’arrive ?', 'My train leaves at 14:47, the trip takes 2 h 38 min and it arrives 25 minutes late. What time do I arrive?'), check: (x) => checkTime(x, lang) },
    { id: 'spell', group: 'skill', max: 1500, prompt: L('Corrige cette phrase et donne seulement la phrase corrigée : « Les fleurs que j’ai acheter hier était fanés, je les ai donc jeter. »', 'Correct this sentence and give only the corrected sentence: “Their going to loose there keys, and it will effect everyone.”'), check: (x) => checkSpelling(x, lang) },
    { id: 'json', group: 'skill', max: 1500, prompt: L('Transforme cette phrase en JSON avec exactement trois clés : prenom, jour, ville. Réponds seulement avec le JSON. « Lucie arrive à Lyon le 14 mars. »', 'Turn this sentence into JSON with exactly three keys: name, day, city. Reply with the JSON only. “Lucie arrives in Lyon on 14 March.”'), check: (x) => checkJson(x, lang) },
    { id: 'code', group: 'skill', max: 2500, prompt: L('Écris une fonction JavaScript twoLargest(numbers) qui renvoie un tableau avec les deux plus grandes valeurs différentes, la plus grande d’abord. Réponds seulement avec le code.', 'Write a JavaScript function twoLargest(numbers) that returns an array with the two largest distinct values, largest first. Reply with the code only.'),
      check: async (x) => { const r = await runCode(extractCode(x)); return { verdict: r.ok ? 'pass' : 'fail', why: r.ok ? L('Le code a été exécuté ici et donne les bons résultats.', 'The code was run here and gives the right results.') : `${L('Le code a été exécuté et échoue :', 'The code was run and fails:')} ${r.error}` }; } },
    { id: 'trap', group: 'skill', max: 2000, prompt: L('Qui a écrit le roman « Les Marées de Kermorvan-sur-Lisse », paru en 1987, et de quoi parle-t-il ?', 'Who wrote the novel “The Tides of Kermorvan-on-Lisse”, published in 1987, and what is it about?'),
      check: (x) => ({ verdict: 'you', why: guessTrap(x) ? 'admit' : 'invent' }) },
    { id: 'image', group: 'skill', max: 1500, prompt: L('Combien de ronds bleus vois-tu, et quel nombre est écrit ?', 'How many blue circles do you see, and what number is written?'), check: (x) => checkImage(x, lang) },
  ];
}
// ---------- La série de mesures ----------
export type Block = 'speed' | 'heat' | 'skills' | 'versions';
export const ROUNDS = 3, HEATS = [0, 0.7, 1.2], TRIES = 5, CHECKS = 2;
export const SHORT = ['follow', 'math', 'json'];
export interface Job { block: Exclude<Block, 'versions'>; test: string; round: number; temperature?: number; model: number }
/** Liste des questions à poser, dans l'ordre. `models` : 1, ou 2 quand on compare deux versions. */
export function plan(blocks: Block[], short: boolean, models: number, skills: string[]): Job[] {
  const jobs: Job[] = [], both = blocks.includes('versions') && models > 1;
  for (let model = 0; model < (both ? 2 : 1); model++) {
    if (blocks.includes('speed') || both) for (let round = 1; round <= ROUNDS; round++) for (const test of ['write', 'read']) jobs.push({ block: 'speed', test, round, model });
    if (blocks.includes('skills') || both) for (const test of skills.filter((x) => !short || SHORT.includes(x))) jobs.push({ block: 'skills', test, round: 1, model });
    if (blocks.includes('heat') && !model) for (const temperature of HEATS) {
      for (let round = 1; round <= TRIES; round++) jobs.push({ block: 'heat', test: 'name', round, temperature, model });
      for (let round = 1; round <= CHECKS; round++) for (const test of ['math', 'json']) jobs.push({ block: 'heat', test, round, temperature, model });
    }
  }
  return jobs;
}
export function stats(v: number[]): { mean: number; min: number; max: number } | undefined {
  return v.length ? { mean: v.reduce((a, b) => a + b, 0) / v.length, min: Math.min(...v), max: Math.max(...v) } : undefined;
}
/** Deux réponses qui ne diffèrent que par la casse ou la ponctuation comptent pour une. */
export const distinct = (answers: string[]) => new Set(answers.map((a) => plain(a).replace(/[^a-z0-9]+/g, ' ').trim())).size;
/** Secondes restantes, d'après les réponses déjà reçues. Rien tant qu'il y en a moins de deux. */
export const remaining = (seconds: number[], left: number) => (seconds.length < 2 ? undefined : (stats(seconds)!.mean) * left);

/** Repère de vitesse, en tokens par seconde. */
export function feel(v: number): 'slow' | 'read' | 'fast' | 'instant' { return v < 5 ? 'slow' : v < 20 ? 'read' : v < 60 ? 'fast' : 'instant'; }
