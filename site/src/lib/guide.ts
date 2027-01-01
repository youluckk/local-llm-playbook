// Fabrique le HTML du parcours. Les mêmes fonctions servent à la construction du site et dans le navigateur.
import { atOnce, answer, fit, margin, memory, options, staged, total, type Choice, type Model, type Options, type Os, type Pc } from './fit';
import { guideText, ICONS, nb, USES, type Use } from './guide-text';
import type { Lang } from './i18n';

export interface SiteModel extends Model { license: string; why: { fr: string; en: string }; test?: string; measure?: string; template?: string; points?: { board: string; url: string; rating: number } }
export interface Proof { href: string; speed: string }
export interface Ctx { lang: Lang; models: SiteModel[]; proofs: Record<string, Proof>; bench: string; pc?: string }
export interface State { pc: Pc; os: Os; use: Use; model?: string; way: 'app' | 'cli' }

export const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const num = (lang: Lang, v: number, d = 1) => new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-GB', { maximumFractionDigits: d, minimumFractionDigits: v % 1 && d ? d : 0 }).format(v);
const pick = <T,>(lang: Lang, v: readonly [T, T]) => v[lang === 'fr' ? 0 : 1];
export const ext = (url: string, text: string, cls = '') => `<a href="${esc(url)}"${cls && ` class="${cls}"`}>${text}</a>`;

/** La mémoire du PC en carrés, remplie par le modèle choisi. */
export function trays(ctx: Ctx, pc: Pc, c?: Choice): string {
  const t = guideText(ctx.lang), gb = (v: number) => `${num(ctx.lang, v)} ${t.gb}`;
  const mac = pc.kind === 'mac', card = pc.kind === 'none' ? 0 : mac ? pc.ram : pc.vram;
  const all = card + (mac ? 0 : pc.ram), unit = all <= 48 ? 1 : all <= 96 ? 2 : 4;
  const size = c ? atOnce(c.model.use, c.build) : 0, room = c ? margin(c.model.use, c.build) : 0;
  const sys = mac ? pc.ram * 0.25 : 4;
  const inCard = Math.min(size, card), talk = Math.min(room, Math.max(0, card - (mac ? sys : 0) - inCard));
  const cells = (cap: number, parts: [string, number][]) => {
    const n = Math.round(cap / unit), out: string[] = [];
    // Chaque carré prend la nature de ce qui occupe son milieu.
    for (let i = 0; i < n; i++) {
      const at = (i + 0.5) * unit;
      let sum = 0, kind = 'free';
      for (const [k, v] of parts) { if (at >= sum && at < sum + v) kind = k; sum += v; }
      out.push(`<i class="${kind}" style="--i:${i}"></i>`);
    }
    return `<div class="cells">${out.join('')}</div>`;
  };
  const tray = (name: string, cap: number, speed: string, parts: [string, number][]) =>
    `<div class="tray"><p><strong>${name}</strong> ${gb(cap)}${speed && `, ${speed}`}</p>${cells(cap, parts)}</div>`;
  const over = size - inCard;
  const keys = [inCard > 0 && ['on', t.kOn], over > 0 && ['off', t.kOff], c && ['talk', t.kTalk], ['sys', t.kSys]].filter(Boolean) as [string, string][];
  const what = !c ? t.empty : mac || !card ? t.inRam(esc(c.model.name), gb(size), gb(pc.ram)) : over > 0.05 ? t.spills(esc(c.model.name), gb(size), gb(over)) : t.takes(esc(c.model.name), gb(size), gb(card));
  return `<div class="mem"><p class="what">${what}</p><div aria-hidden="true">
    ${mac ? tray(t.macMem, pc.ram, '', [['on', size], ['talk', talk], ['free', Math.max(0, pc.ram - sys - size - talk)], ['sys', sys]])
      : `${card ? tray(t.card, card, t.fast, [['on', inCard], ['talk', talk]]) : ''}${tray(t.ram, pc.ram, card ? t.slow : '', [['off', over], ['talk', card ? 0 : room], ['free', Math.max(0, pc.ram - over - (card ? 0 : room) - sys)], ['sys', sys]])}`}
    <p class="keys">${keys.map(([k, s]) => `<span><i class="${k}"></i>${s}</span>`).join('')}<span>${t.unit(unit)}</span></p>
  </div></div>`;
}

export const picture = (use: Use) => `<svg viewBox="0 0 32 32" width="40" height="40" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${ICONS[use]}</svg>`;

export function tiles(ctx: Ctx, s: State): string {
  const t = guideText(ctx.lang);
  return (Object.keys(USES) as Use[]).map((use) => {
    const a = answer(options(ctx.models, use, s.pc));
    return `<label class="tile ${a}"><input type="radio" name="use" value="${use}"${use === s.use ? ' checked' : ''}><span class="face">${picture(use)}<strong>${pick(ctx.lang, USES[use].name)}</strong><span class="say"><i></i>${{ yes: t.yes, slow: t.slowly, no: t.no }[a]}</span></span></label>`;
  }).join('');
}

/** Plus petite carte, ou plus petite mémoire, qui rendrait cet usage possible. */
function missing(ctx: Ctx, s: State): string {
  const t = guideText(ctx.lang), ok = (pc: Pc) => answer(options(ctx.models, s.use, pc)) === 'yes', gb = (v: number) => `${v} ${t.gb}`;
  if (s.pc.kind !== 'mac') {
    if (!staged(s.use)) { const r = [16, 32, 64].find((ram) => ram > s.pc.ram && ok({ ...s.pc, ram })); if (r) return t.needR(gb(r)); }
    const kind = s.pc.kind === 'none' ? 'other' : s.pc.kind;
    const v = [4, 6, 8, 12, 16, 24].find((vram) => ok({ kind, vram, ram: Math.max(s.pc.ram, 16) }));
    return v ? t.needV(gb(v)) : '';
  }
  const r = [16, 24, 32, 64, 128].find((ram) => ram > s.pc.ram && ok({ ...s.pc, ram }));
  return r ? t.needR(gb(r)) : '';
}

const proofOf = (ctx: Ctx, m: SiteModel) => (m.test ? ctx.proofs[m.measure ? `${m.test}#${m.measure}` : m.test] : undefined);
const evidence = (ctx: Ctx, c: Choice) => {
  const t = guideText(ctx.lang), m = c.model as SiteModel, p = proofOf(ctx, m);
  if (c.fit === 'tested' && p) return `${t.proof(p.speed)} (${ext(p.href, t.proofLink)}).`;
  if (c.fit === 'claimed') return t.claimed(ext(c.build.claimed!.url, c.build.claimed!.by), `${c.build.claimed!.vram} ${t.gb}`);
  return t.calc;
};

/** `words` : ce que disent les boutons, quand la page fait autre chose qu'afficher les étapes plus bas. */
export function optionCards(ctx: Ctx, s: State, o: Options, words?: { show: string; shown: string }): string {
  const g = guideText(ctx.lang), t = { ...g, ...(words ?? { show: g.show, shown: g.shown }) };
  if (!o.main) {
    const can = (Object.keys(USES) as Use[]).filter((u) => answer(options(ctx.models, u, s.pc)) === 'yes');
    return `<div class="nope"><p class="big">${t.none}</p><p>${missing(ctx, s)}</p>${can.length ? `<p>${t.meanwhile}</p><p class="row">${can.map((u) => `<button type="button" class="ghost" data-use="${u}">${pick(ctx.lang, USES[u].name)}</button>`).join('')}</p>` : ''}</div>`;
  }
  const chosen = s.model ?? o.main.model.id;
  const card = (c: Choice, label: string, cls: string) => {
    const m = c.model as SiteModel, on = m.id === chosen;
    return `<article class="opt ${cls}${on ? ' on' : ''}"><p class="label">${label}</p><h3>${esc(m.name)}</h3><p>${esc(m.why[ctx.lang])}</p>
      <p class="fit">${t.fit[c.fit]} <span>${evidence(ctx, c)}</span>${m.points ? ` <span>${t.points(ext(m.points.url, `LMArena ${m.points.board}`), num(ctx.lang, m.points.rating))}</span>` : ''}</p>
      ${cls === 'main' ? `<ul class="facts"><li>${t.get(`${num(ctx.lang, total(c.build))} ${t.gb}`)}</li><li>${['Apache 2.0', 'MIT'].includes(m.license) ? t.freeUse(m.license) : t.ownLicence(esc(m.license))}</li><li>${t.offline}</li></ul>` : ''}
      <p class="foot"><button type="button" data-model="${m.id}" aria-pressed="${on}">${on ? t.shown : t.show}</button>${cls === 'main' ? '' : `<span>${t.get(`${num(ctx.lang, total(c.build))} ${t.gb}`)}</span>`}</p></article>`;
  };
  const rest = o.rest.length ? `<details class="rest"><summary>${t.rest} (${o.rest.length})</summary><ul>${o.rest.map((c) => `<li><strong>${esc(c.model.name)}</strong>, ${num(ctx.lang, total(c.build))} ${t.gb}. ${t.fit[c.fit]}${c.fit === 'no' ? '' : ` <button type="button" class="link" data-model="${c.model.id}">${t.show}</button>`}</li>`).join('')}</ul></details>` : '';
  return `<div class="opts">${card(o.main, o.main.fit === 'slow' ? t.slowMain : t.main, 'main')}${o.light ? card(o.light, t.light, '') : ''}${o.other ? card(o.other, o.other.fit === 'slow' ? t.bold : t.other, '') : ''}</div>${rest}`;
}

// ---------- Étapes ----------
interface Step { title: string; body: string }
export const copyBox = (ctx: Pick<Ctx, 'lang'>, text: string) => { const t = guideText(ctx.lang); return `<div class="copy"><code>${esc(text)}</code><button type="button" data-copy="${esc(text)}">${t.copy}</button></div>`; };
export const install = (os: Os) => (os === 'windows' ? 'irm https://llama.app/install.ps1 | iex' : 'curl -LsSf https://llama.app/install.sh | sh');

function steps(ctx: Ctx, s: State, c: Choice): Step[] {
  const fr = ctx.lang === 'fr', L = (a: string, b: string) => (fr ? nb(a) : b), m = c.model as SiteModel, b = c.build;
  const main = b.files[0], file = main.path.split('/').at(-1)!, hf = `https://huggingface.co/${main.repo}`, id = `${main.repo}${b.tag ? `:${b.tag}` : ''}`;
  const size = `${num(ctx.lang, total(b))} ${fr ? 'Go' : 'GB'}`, ask = pick(ctx.lang, USES[s.use].ask), box = (x: string) => copyBox(ctx, x);
  const engine: Step = {
    title: L('Installez le moteur', 'Install the engine'),
    body: `<p>${L(`Ouvrez ${s.os === 'windows' ? 'PowerShell' : 'le Terminal'} et collez cette ligne. C’est l’installation officielle de ${ext('https://github.com/ggml-org/llama.cpp', 'llama.cpp')}, le moteur qui fait tourner les modèles.`, `Open ${s.os === 'windows' ? 'PowerShell' : 'the Terminal'} and paste this line. It is the official install of ${ext('https://github.com/ggml-org/llama.cpp', 'llama.cpp')}, the engine that runs the models.`)}</p>${box(install(s.os))}`,
  };

  if (s.use === 'draw' || s.use === 'film') {
    const gated = m.license !== 'Apache 2.0' && m.license !== 'MIT';
    const folder = (p: string) => (/text_enc/.test(p) ? 'text_encoders' : /vae/.test(p) ? 'vae' : 'diffusion_models');
    return [
      { title: L('Installez ComfyUI', 'Install ComfyUI'), body: `<p>${L('L’application de référence pour l’image et la vidéo chez soi. Choisissez « Comfy Desktop ».', 'The reference app for images and video at home. Choose “Comfy Desktop”.')}</p><p>${ext('https://www.comfy.org/download', L('Télécharger ComfyUI', 'Download ComfyUI'), 'button')}</p>` },
      { title: L('Ouvrez un modèle prêt à l’emploi', 'Open a ready-made template'), body: `<p>${L('Dans la barre de gauche, cliquez sur « Templates » et cherchez :', 'In the left sidebar, click “Templates” and search for:')}</p>${box(m.template ?? m.name)}` },
      b.default
        ? { title: L('Laissez ComfyUI télécharger', 'Let ComfyUI download'), body: `<p>${L(`Il liste les fichiers manquants. Cliquez sur « Download models & open » et patientez : environ ${size}.`, `It lists the missing files. Click “Download models & open” and wait: about ${size}.`)}</p>` }
        : { title: L('Prenez la version adaptée à votre carte', 'Take the version that suits your card'), body: `<p>${gated ? L(`Connectez-vous d’abord à Hugging Face et acceptez la licence sur ${ext(hf, 'la page du modèle')}. `, `First sign in to Hugging Face and accept the licence on ${ext(hf, 'the model page')}. `) : ''}${L('Cliquez sur « Open now » sans rien télécharger. Les fichiers proposés sont trop gros ou différents : prenez ceux-ci, et rangez chacun dans le dossier indiqué, sous ComfyUI/models.', 'Click “Open now” without downloading. The suggested files are too big or different: take these, and put each one in the folder shown, under ComfyUI/models.')}</p><ul class="put">${b.files.map((f) => `<li>${ext(`https://huggingface.co/${f.repo}/resolve/main/${f.path}`, esc(f.path.split('/').at(-1)!))} <span>${L('dans', 'into')} <code>${folder(f.path)}</code></span></li>`).join('')}</ul><p>${L('Rechargez la page, puis choisissez-les dans les blocs de chargement.', 'Reload the page, then select them in the loader blocks.')}</p>` },
      { title: L('Décrivez, puis lancez', 'Describe, then run'), body: `<p>${L('Remplacez le texte d’exemple par le vôtre et cliquez sur « Run ». Pour essayer :', 'Replace the sample text with yours and click “Run”. To try:')}</p>${box(ask)}` },
    ];
  }
  if (s.use === 'listen') {
    const cohere = m.id === 'cohere-nano';
    const cmd = s.os === 'windows' ? 'winget install cjpais.Handy' : s.os === 'mac' ? 'brew install --cask handy' : '';
    return [
      { title: L('Installez Handy', 'Install Handy'), body: `<p>${L('Une application libre qui écrit ce que vous dites, dans n’importe quel champ de texte, sans Internet.', 'An open-source app that types what you say, in any text field, without Internet.')}</p><p>${ext('https://handy.computer', L('Télécharger Handy', 'Download Handy'), 'button')}</p>${cmd ? `<p>${L('Ou dans le terminal :', 'Or in the terminal:')}</p>${box(cmd)}` : ''}` },
      { title: L('Choisissez le modèle', 'Choose the model'), body: `<p>${cohere ? L('Prenez « Cohere Transcribe 2 Nano ». Il faut Handy 0.10.3 ou plus récent. Choisissez aussi votre langue dans les réglages.', 'Take “Cohere Transcribe 2 Nano”. You need Handy 0.10.3 or later. Also pick your language in the settings.') : s.pc.kind === 'none' ? L('Prenez « Whisper Large v3 Turbo ». Sans carte graphique, il est nettement plus lent que Cohere Transcribe 2 Nano.', 'Take “Whisper Large v3 Turbo”. Without a graphics card, it is much slower than Cohere Transcribe 2 Nano.') : L('Prenez « Whisper Large v3 Turbo ». Handy utilise votre carte graphique si elle est disponible.', 'Take “Whisper Large v3 Turbo”. Handy uses your graphics card when available.')}</p>` },
      { title: L('Autorisez le micro et parlez', 'Allow the microphone and speak'), body: `<p>${L('Maintenez le raccourci clavier, parlez, relâchez. Le texte apparaît là où se trouve votre curseur.', 'Hold the keyboard shortcut, speak, release. The text appears where your cursor is.')}</p>` },
    ];
  }
  if (s.use === 'speak') {
    const voice = m.id === 'kokoro' ? `llama-tts -hf ${id} -p "Hello, this is my first synthetic voice." --tts-voice af_heart --output voice.wav` : `llama-tts -hf ${id} -p "${ask}" --tts-lang ${fr ? 'fr' : 'en'} --output ${L('voix', 'voice')}.wav`;
    return [engine, { title: L('Faites-le parler', 'Make it speak'), body: `<p>${L(`La première fois, la commande télécharge le modèle (${size}).`, `The first time, the command downloads the model (${size}).`)}</p>${box(voice)}` },
      { title: L('Écoutez le fichier', 'Listen to the file'), body: `<p>${L('Le résultat est un fichier .wav, dans le dossier où vous avez lancé la commande.', 'The result is a .wav file, in the folder where you ran the command.')}</p>` }];
  }
  if (s.use === 'sort' && !m.advanced) {
    // Une question plus longue que -ub est refusée par un modèle de décision : même réglage que dans notre test.
    const long = m.id === 'nemotron-decision' ? ' -c 16384 -b 16384 -ub 4096' : '';
    return [engine, { title: L(`Démarrez ${m.name}`, `Start ${m.name}`), body: `${box(`llama serve -hf ${id}${long}`)}` },
      { title: L('Branchez-le à votre programme', 'Connect it to your program'), body: `<p>${L(`${m.name} n’a pas d’écran de discussion : c’est une brique pour un programme, qu’on interroge à l’adresse <code>/v1/systemone</code>. Il faut savoir coder un peu. ${ext('https://github.com/ggml-org/llama.cpp/pull/29818', 'Le format des questions est décrit ici')}.`, `${m.name} has no chat screen: it is a building block for a program, queried at <code>/v1/systemone</code>. You need to code a little. ${ext('https://github.com/ggml-org/llama.cpp/pull/29818', 'The question format is described here')}.`)}</p>` }];
  }
  if (m.advanced) return [{ title: L('Suivez la page du modèle', 'Follow the model page'), body: `<p>${L('Ce modèle n’a pas encore d’application simple. Ses auteurs donnent les commandes sur sa page.', 'This model has no simple app yet. Its authors give the commands on its page.')}</p><p>${ext(hf, L('Ouvrir la page du modèle', 'Open the model page'), 'button')}</p>` }];

  const image = s.use === 'see', parts = b.files.filter((f) => /-of-\d+/.test(f.path)).length;
  const first: Step = {
    title: image ? L('Envoyez une image', 'Send an image') : L('Posez une première question', 'Ask a first question'),
    body: `<p>${image ? L('Glissez une photo ou une capture dans la conversation, puis demandez par exemple :', 'Drop a photo or screenshot into the conversation, then ask for example:') : L('Par exemple :', 'For example:')}</p>${box(ask)}<p>${L('Vous pouvez couper Internet : le modèle répond toujours. Tout se passe sur votre machine.', 'You can switch off the Internet: the model still answers. Everything happens on your machine.')}</p>`,
  };
  const bench: Step = {
    title: L('Testez-le sur votre PC', 'Test it on your PC'),
    body: `<p>${L('Notre page de tests mesure sa vitesse chez vous et vérifie ce qu’il sait faire.', 'Our test page measures its speed on your machine and checks what it can do.')}</p><p>${ext(`${ctx.bench}?${ctx.pc ? `${ctx.pc}&` : ''}app=${s.way === 'cli' ? 'llamacpp' : 'lmstudio'}&use=${s.use}&model=${m.id}`, L('Tester ce modèle', 'Test this model'), 'button')}</p>`,
  };
  if (s.way === 'cli') return [engine, {
    title: L('Lancez le modèle', 'Start the model'),
    body: `<p>${L(`La première fois, il se télécharge (${size}).`, `The first time, it downloads (${size}).`)}</p>${box(`llama serve -hf ${id}`)}`,
  }, { title: L('Ouvrez la page de discussion', 'Open the chat page'), body: `<p>${L('Dans votre navigateur, quand le terminal indique que le serveur écoute :', 'In your browser, once the terminal says the server is listening:')}</p>${box('http://localhost:8080')}` }, first, bench];
  return [
    { title: L('Installez LM Studio', 'Install LM Studio'), body: `<p>${L('Une application gratuite pour discuter avec des modèles, sans ligne de commande.', 'A free app for chatting with models, with no command line.')}${s.os === 'mac' ? L(' Il faut macOS 14 ou plus récent.', ' It needs macOS 14 or newer.') : ''}</p><p>${ext('https://lmstudio.ai/download', L('Télécharger LM Studio', 'Download LM Studio'), 'button')}</p>` },
    { title: L('Trouvez le modèle', 'Find the model'), body: `<p>${L(`Ouvrez l’onglet « Discover » (${s.os === 'mac' ? '⌘ + 2' : 'Ctrl + 2'}) et collez cette adresse dans la recherche :`, `Open the “Discover” tab (${s.os === 'mac' ? '⌘ + 2' : 'Ctrl + 2'}) and paste this address into the search:`)}</p>${box(hf)}` },
    { title: L('Téléchargez la bonne version', 'Download the right version'), body: `<p>${L(`Plusieurs sont proposées. Prenez celle-ci, ${size} :`, `Several are offered. Take this one, ${size}:`)}</p>${box(b.tag ?? file.replace(/\.gguf$/, ''))}${parts > 1 ? `<p>${L(`Elle est découpée en ${parts} fichiers : il les faut tous.`, `It is split into ${parts} files: you need them all.`)}</p>` : ''}${image ? `<p>${L('Gardez aussi le petit fichier « mmproj » : c’est lui qui permet de lire les images.', 'Keep the small “mmproj” file too: it is what lets the model read images.')}</p>` : ''}` },
    first,
    bench,
  ];
}

export function guide(ctx: Ctx, s: State, c: Choice): string {
  const t = guideText(ctx.lang), fr = ctx.lang === 'fr', L = (a: string, b: string) => (fr ? nb(a) : b), m = c.model as SiteModel, b = c.build;
  const text = ['chat', 'work', 'see'].includes(s.use);
  const list = steps(ctx, s, c);
  const p = proofOf(ctx, m);
  const expect = [
    { tested: '', fits: L('Tout tient dans la mémoire rapide : c’est le cas le plus confortable.', 'Everything fits in fast memory: the most comfortable case.'), claimed: '', shared: L('Une partie du modèle attend en RAM. Le premier message est plus long à démarrer.', 'Part of the model waits in RAM. The first message takes longer to start.'), cpu: L('Le processeur fait tout le travail. Fermez les gros logiciels avant de commencer.', 'The processor does all the work. Close heavy programs before starting.'), slow: L('Le modèle dépasse nettement la mémoire rapide. Essayez-le, mais gardez une option plus légère sous la main.', 'The model is well beyond fast memory. Try it, but keep a lighter option at hand.'), no: '' }[c.fit],
    p ? `${L('Sur notre PC de test (carte de 12 Go) :', 'On our test PC (12 GB card):')} ${p.speed}. ${ext(p.href, L('Lire ce qu’on a observé', 'Read what we observed'))}.` : L('Nous n’avons pas encore testé ce modèle.', 'We have not tested this model yet.'),
    text ? L('Un modèle local se trompe parfois avec aplomb. Vérifiez les faits importants.', 'A local model can be confidently wrong. Check important facts.') : '',
  ].filter(Boolean);
  const stuck = [
    [L('Le programme s’arrête ou affiche « out of memory »', 'The program stops or shows “out of memory”'), L('Il manque de mémoire. Fermez les jeux et le navigateur, ou prenez l’option plus légère.', 'It has run out of memory. Close games and the browser, or take the lighter option.')],
    [L('C’est très lent', 'It is very slow'), s.pc.kind === 'none' || s.pc.kind === 'mac' ? L('C’est souvent normal sans grosse carte graphique. Un modèle plus petit répondra plus vite.', 'This is often normal without a large graphics card. A smaller model will answer faster.') : L('Vérifiez que l’application utilise bien votre carte graphique, et que son pilote est à jour.', 'Check that the app is using your graphics card, and that its driver is up to date.')],
    ...(s.pc.kind === 'other' ? [[L('Ma carte AMD ou Intel n’est pas reconnue', 'My AMD or Intel card is not recognised'), L('Tous les outils ne la prennent pas aussi bien en charge que NVIDIA. Cherchez le mode « Vulkan » dans les réglages.', 'Not every tool supports it as well as NVIDIA. Look for the “Vulkan” mode in the settings.')]] : []),
    ...(text ? [[L('Le modèle oublie le début de la conversation', 'The model forgets the start of the conversation'), L('Sa fenêtre de texte est pleine. Commencez une nouvelle conversation, ou agrandissez le « contexte » s’il reste de la mémoire.', 'Its text window is full. Start a new conversation, or increase the “context” if memory allows.')]] : []),
  ];
  const free = ['Apache 2.0', 'MIT'].includes(m.license);
  return `<h2>${t.s4(esc(m.name))}</h2>
    ${text ? `<fieldset class="ways"><legend class="sr">${t.way}</legend>${(['app', 'cli'] as const).map((w) => `<label><input type="radio" name="way" value="${w}"${w === s.way ? ' checked' : ''}><span><strong>${t[w]}</strong> ${t[`${w}Sub`]}</span></label>`).join('')}</fieldset>` : ''}
    <div class="do"><ol class="steps">${list.map((x) => `<li><h3>${x.title}</h3>${x.body}</li>`).join('')}</ol>
    <aside><section><h3>${t.expect}</h3>${expect.map((x) => `<p>${x}</p>`).join('')}</section>
    <section><h3>${t.stuck}</h3>${stuck.map(([q, a]) => `<details><summary>${q}</summary><p>${a}</p></details>`).join('')}
    <details><summary>${t.files}</summary><ul>${b.files.map((f) => `<li>${ext(`https://huggingface.co/${f.repo}/blob/main/${f.path}`, esc(f.path.split('/').at(-1)!))} (${num(ctx.lang, f.bytes / 1024 ** 3)} ${t.gb})</li>`).join('')}</ul><p>${t.licence}${fr ? ' :' : ':'} ${esc(m.license)}.${free ? '' : ` ${t.readLicence}`}</p></details></section></aside></div>`;
}

export function current(ctx: Ctx, s: State): { o: Options; c?: Choice } {
  const o = options(ctx.models, s.use, s.pc);
  const c = [o.main, o.light, o.other, ...o.rest].find((x) => x && x.model.id === s.model && x.fit !== 'no') ?? o.main;
  return { o, c };
}
export { fit, memory };
