// Textes du parcours d'accueil. Français et anglais côte à côte pour rester synchronisés.
import type { Lang } from './i18n';
/** Espaces insécables du français, dans les textes et les fonctions qui en renvoient. */
export const nb = (s: string) => s.replace(/« /g, '«\u00a0').replace(/ ([»?!:;])/g, '\u00a0$1').replace(/(\d) (?=Go|tokens|bits|s\b)/g, '$1\u00a0');
export const tidyText = (v: unknown): unknown => (typeof v === 'string' ? nb(v) : typeof v === 'function' ? (...a: unknown[]) => tidyText(v(...a)) : Array.isArray(v) ? v.map(tidyText) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, tidyText(x)])) : v);
const T = {
  title: ['Quelle IA pour votre PC ?', 'Which AI for your PC?'],
  lede: ['Gratuite, sans compte, et rien de ce que vous écrivez ne quitte votre machine. On regarde ce que vous avez, puis on vous guide.', 'Free, no account, and nothing you write leaves your machine. We look at what you have, then guide you.'],
  s1: ['Votre PC', 'Your PC'], s2: ['Que voulez-vous faire ?', 'What do you want to do?'],
  iHave: ['J’ai un', 'I have a'], win: ['PC sous Windows', 'Windows PC'], linux: ['PC sous Linux', 'Linux PC'], mac: ['Mac à puce Apple', 'Mac with an Apple chip'],
  withCard: ['avec une', 'with the'], withMem: ['avec', 'with'], noCard: ['pas de carte dédiée', 'no dedicated card'], otherNv: ['carte NVIDIA (autre modèle)', 'NVIDIA card (other model)'], otherAmd: ['carte AMD ou Intel (autre modèle)', 'AMD or Intel card (other model)'], others: ['Autres', 'Other'],
  of: ['de', 'of'], and: ['et', 'and'], ofRam: ['de RAM.', 'of RAM.'], ofMem: ['de mémoire.', 'of memory.'],
  lCard: ['Carte graphique', 'Graphics card'], lVram: ['Mémoire de la carte', 'Card memory'], lRam: ['Mémoire du PC', 'PC memory'], lMachine: ['Machine', 'Machine'],
  gb: ['Go', 'GB'],
  found: ['Détecté par votre navigateur. Rien n’est envoyé.', 'Detected by your browser. Nothing is sent.'],
  askRam: ['Vérifiez la RAM : le navigateur n’en donne qu’une idée.', 'Check the RAM: the browser only gives a rough figure.'],
  askVram: ['Cette carte existe en plusieurs versions : vérifiez sa mémoire.', 'This card comes in several versions: check its memory.'],
  example: ['Votre navigateur ne dit pas quelle carte vous avez. Voici un exemple : corrigez-le.', 'Your browser does not say which card you have. Here is an example: please correct it.'],
  phone: ['Vous êtes sur un téléphone. Décrivez votre ordinateur : le lien de cette page garde vos réponses.', 'You are on a phone. Describe your computer: this page’s link keeps your answers.'],
  mine: ['Vos réglages sont dans l’adresse de la page : vous pouvez la garder ou la partager.', 'Your settings are in the page address: you can keep or share it.'],
  where: ['Où trouver ces informations ?', 'Where do I find this?'],
  card: ['Carte graphique', 'Graphics card'], ram: ['RAM du PC', 'PC RAM'], macMem: ['Mémoire du Mac', 'Mac memory'], fast: ['rapide', 'fast'], slow: ['plus lente', 'slower'],
  takes: [(m: string, a: string, b: string) => `${m} prend ${a} sur les ${b} de votre carte.`, (m: string, a: string, b: string) => `${m} takes ${a} of your card’s ${b}.`],
  spills: [(m: string, a: string, b: string) => `${m} remplit la carte, et ${b} de ses ${a} attendent en RAM.`, (m: string, a: string, b: string) => `${m} fills the card, and ${b} of its ${a} wait in RAM.`],
  inRam: [(m: string, a: string, b: string) => `${m} prend ${a} sur les ${b} de votre mémoire.`, (m: string, a: string, b: string) => `${m} takes ${a} of your ${b} of memory.`],
  empty: ['Rien à charger pour cet usage.', 'Nothing to load for this use.'],
  offline: ['Fonctionne sans Internet une fois installé', 'Works without Internet once installed'], freeUse: [(l: string) => `Licence ${l}, usage libre`, (l: string) => `${l} licence, free to use`], ownLicence: [(l: string) => `Licence particulière (${l}), à lire`, (l: string) => `Specific licence (${l}), read it first`],
  unit: [(n: number) => `1 carré = ${n} Go`, (n: number) => `1 square = ${n} GB`],
  kOn: ['le modèle, sur la carte', 'the model, on the card'], kOff: ['le modèle, en RAM', 'the model, in RAM'], kTalk: ['de la place pour travailler', 'room to work'], kSys: ['votre système', 'your system'],
  yes: ['Oui', 'Yes'], slowly: ['Oui, mais lentement', 'Yes, but slowly'], no: ['Pas sur ce PC', 'Not on this PC'],
  s3: [(u: string) => `Vos options pour ${u}`, (u: string) => `Your options to ${u}`],
  main: ['Conseillé pour ce PC', 'Recommended for this PC'], light: ['Plus léger', 'Lighter'], other: ['Autre choix', 'Another choice'], bold: ['Plus ambitieux, mais lent', 'More ambitious, but slow'], slowMain: ['Possible, mais lent', 'Possible, but slow'],
  get: [(s: string) => `${s} à télécharger`, (s: string) => `${s} to download`],
  show: ['Voir les étapes', 'Show the steps'], shown: ['Étapes affichées plus bas', 'Steps shown below'],
  points: [(board: string, n: string) => `${board} : ${n} points.`, (board: string, n: string) => `${board}: ${n} points.`],
  proof: [(s: string) => `Testé : ${s}`, (s: string) => `Tested: ${s}`], proofLink: ['voir la fiche', 'see the sheet'],
  claimed: [(by: string, v: string) => `${by} l’annonce compatible dès ${v}. Nous ne l’avons pas testé.`, (by: string, v: string) => `${by} says it works from ${v}. We have not tested it.`],
  calc: ['Calculé d’après la taille des fichiers, pas testé par nous.', 'Worked out from the file sizes, not tested by us.'],
  rest: ['Les autres modèles pour cet usage', 'Other models for this use'],
  fit: [
    { tested: 'Ça tourne : on l’a vérifié.', fits: 'Devrait tenir en entier dans la mémoire rapide.', claimed: 'Devrait passer.', shared: 'Déborde de la carte, mais devrait rester fluide.', cpu: 'Devrait tourner sur le processeur, sans carte.', slow: 'Devrait tourner, mais il faudra patienter.', no: 'Trop gros pour ce PC.' },
    { tested: 'It runs: we checked.', fits: 'Should fit entirely in fast memory.', claimed: 'Should work.', shared: 'Spills off the card, but should stay smooth.', cpu: 'Should run on the processor, no card needed.', slow: 'Should run, but you will have to wait.', no: 'Too big for this PC.' },
  ],
  none: ['Aucun modèle de notre liste ne passe sur ce PC pour cet usage.', 'No model on our list works on this PC for this use.'],
  needV: [(v: string) => `Il faudrait une carte graphique d’au moins ${v}.`, (v: string) => `You would need a graphics card with at least ${v}.`],
  needR: [(v: string) => `Il faudrait au moins ${v} de mémoire.`, (v: string) => `You would need at least ${v} of memory.`],
  meanwhile: ['En attendant, ce PC peut déjà :', 'Meanwhile, this PC can already:'],
  s4: [(m: string) => `Installer ${m}`, (m: string) => `Install ${m}`],
  way: ['Votre méthode', 'Your method'], app: ['Avec une application', 'With an app'], appSub: ['le plus simple', 'the easiest'], cli: ['Dans le terminal', 'In the terminal'], cliSub: ['plus direct', 'more direct'],
  copy: ['Copier', 'Copy'], copied: ['Copié', 'Copied'],
  expect: ['À quoi s’attendre', 'What to expect'], stuck: ['Si ça coince', 'If it goes wrong'], learn: ['Pour comprendre ce que vous faites', 'To understand what you are doing'],
  files: ['Fichiers et licence', 'Files and licence'], licence: ['Licence', 'Licence'], readLicence: ['Lisez-la avant un usage professionnel.', 'Read it before any professional use.'],
} as const;
type Row = readonly [unknown, unknown];
export type GuideText = { [K in keyof typeof T]: (typeof T)[K] extends readonly [infer A, unknown] ? A extends string ? string : A : never };
export const guideText = (lang: Lang) => Object.fromEntries(Object.entries(T as Record<string, Row>).map(([k, v]) => [k, lang === 'fr' ? tidyText(v[0]) : v[1]])) as unknown as GuideText;

export const USES = {
  chat: { name: ['Discuter et écrire', 'Chat and write'], verb: ['discuter et écrire', 'chat and write'], ask: ['Explique-moi les trous noirs comme si j’avais 12 ans.', 'Explain black holes as if I were 12.'] },
  work: { name: ['Coder et analyser', 'Code and analyse'], verb: ['coder et analyser des documents', 'code and analyse documents'], ask: ['Écris une page HTML avec un minuteur de 25 minutes.', 'Write an HTML page with a 25-minute timer.'] },
  see: { name: ['Lire des images', 'Read images'], verb: ['lire des images', 'read images'], ask: ['Que dit cette facture ? Donne la date et le total.', 'What does this invoice say? Give the date and total.'] },
  draw: { name: ['Créer des images', 'Create images'], verb: ['créer des images', 'create images'], ask: ['Une cabane en bois au bord d’un lac, brume du matin, photo réaliste', 'A wooden cabin by a lake, morning mist, realistic photo'] },
  film: { name: ['Créer des vidéos', 'Create videos'], verb: ['créer des vidéos', 'create videos'], ask: ['Un chat roux marche lentement sur une plage au coucher du soleil', 'A ginger cat walks slowly on a beach at sunset'] },
  listen: { name: ['Dicter et transcrire', 'Dictate and transcribe'], verb: ['dicter et transcrire', 'dictate and transcribe'], ask: ['', ''] },
  speak: { name: ['Faire lire un texte', 'Have text read aloud'], verb: ['faire lire un texte à voix haute', 'have text read aloud'], ask: ['Bonjour, ceci est ma première voix de synthèse.', 'Hello, this is my first synthetic voice.'] },
  sort: { name: ['Trier et décider', 'Sort and decide'], verb: ['trier et décider automatiquement', 'sort and decide automatically'], ask: ['', ''] },
} as const;
export type Use = keyof typeof USES;

/** Pictogrammes : même trait partout, 32 × 32. */
export const ICONS: Record<Use, string> = {
  chat: '<path d="M5 7h22v14H14l-6 5v-5H5z"/><path d="M10 12h12M10 16h8"/>',
  work: '<path d="M4 6h24v20H4z"/><path d="M4 11h24M12 16l-3 3 3 3M20 16l3 3-3 3M17.5 15l-3 8"/>',
  see: '<path d="M3 16s5-8 13-8 13 8 13 8-5 8-13 8S3 16 3 16z"/><circle cx="16" cy="16" r="4"/>',
  draw: '<path d="M4 6h24v20H4z"/><path d="M4 22l7-7 5 5 4-4 8 7"/><circle cx="21" cy="12" r="2.2"/>',
  film: '<path d="M4 8h17v16H4z"/><path d="M21 14l7-4v12l-7-4M9 8v16M4 13h5M4 19h5"/>',
  listen: '<path d="M12 5h8v13h-8z"/><path d="M7 14v3a9 9 0 0 0 18 0v-3M16 26v3M11 29h10"/>',
  speak: '<path d="M5 12h5l7-6v20l-7-6H5z"/><path d="M21 12a6 6 0 0 1 0 8M24.5 8.5a11 11 0 0 1 0 15"/>',
  sort: '<path d="M16 4v6M16 10L7 17M16 10l9 7M16 10v7"/><path d="M3 17h8v8H3zM12.500 17h7v8h-7zM21 17h8v8h-8z"/>',
};
