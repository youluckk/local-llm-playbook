export type Lang = 'fr' | 'en';
export type Page = 'home' | 'watch' | 'learn' | 'method';

const PATHS: Record<Lang, Record<Page, string>> = {
  fr: { home: '', watch: 'veille/', learn: 'comprendre/', method: 'methode/' },
  en: { home: 'en/', watch: 'en/watch/', learn: 'en/learn/', method: 'en/method/' },
};

const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const REPO = 'https://github.com/youluckk/local-llm-playbook';
export const asset = (p: string) => base + p;
export const href = (lang: Lang, page: Page, hash = '') => base + PATHS[lang][page] + hash;
export const testHref = (lang: Lang, slug: string) => `${base}${lang === 'en' ? 'en/' : ''}tests/${slug}/`;

export const num = (lang: Lang, v: number, digits = 0) =>
  v.toLocaleString(lang === 'fr' ? 'fr-FR' : 'en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const date = (lang: Lang, d: string) =>
  new Date(`${d}T12:00:00Z`).toLocaleDateString(lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

// Espaces insécables du français, et entre un nombre et son unité.
export const typo = (lang: Lang, s: string) => {
  const u = s.replace(/(\d) (?=Go|Mo|GB|MB|jetons|tokens|W\b|°C|000)/g, '$1\u00a0');
  return lang === 'fr' ? u.replace(/« /g, '«\u00a0').replace(/ ([»?!:;])/g, '\u00a0$1') : u;
};
// Garde « Cascade-3 » ou « A3B » sur une seule ligne.
export const solid = (s: string) => s.replace(/-/g, '\u2060-\u2060');
const deep = <T>(lang: Lang, v: T): T =>
  (typeof v === 'string' ? typo(lang, v)
    : Array.isArray(v) ? v.map((x) => deep(lang, x))
    : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, deep(k === 'fr' || k === 'en' ? k : lang, x)]))
    : v) as T;
export const tidy = <T>(v: T): T => deep('en', v);

const fr = {
  siteDesc: "Des modèles d'IA testés sur un PC avec 12 Go de VRAM : vitesse, mémoire, réussites et échecs.",
  skip: 'Aller au contenu', nav: 'Navigation principale', tests: 'Tests', watch: 'Veille', learn: 'Comprendre', method: 'Méthode',
  theme: 'Changer de thème', other: 'English', gb: 'Go', tokS: 'jetons/s',
  heroTitle: "Quelles IA tournent vraiment sur un PC avec 12 Go de VRAM ?",
  heroText: "On installe les nouveaux modèles sur une seule machine, on mesure, et on publie aussi ce qui rate. Voici à quoi ressemble leur vitesse, en temps réel.",
  replay: 'Rejouer', seconds: 's',
  replayAlt: (s: string) => `Démonstration : le même texte écrit à la vitesse mesurée de chaque modèle. ${s}`,
  replayNote: "Vitesses mesurées sur une réponse courte. On compte 4 caractères par jeton, une moyenne approximative.",
  compareTitle: 'Le comparatif', compareText: "La carte graphique offre 12 Go. Ce qui dépasse part dans la mémoire du PC, plus lente. Certains modèles le supportent très bien.",
  colModel: 'Modèle', colSize: 'Taille', colSpeed: 'Vitesse', colLongest: 'Plus long texte relu', colVerdict: 'Avis',
  onCard: 'peut tenir sur la carte', offCard: 'dépasse', onCpu: 'sur le processeur', limit: '12 Go de VRAM',
  gaugeAlt: (size: string, off: string | null, cpu: boolean) => cpu ? `${size} Go, sur le processeur` : off ? `${size} Go, dont au moins ${off} hors de la carte` : `${size} Go, tient sur la carte`,
  noLong: 'non mesuré', na: 'sans objet', perAnswer: 'ms par tri', tokens: 'jetons',
  verdict: { keep: 'On le garde', niche: 'Pour un usage précis', skip: 'On passe', finding: 'Leçon de méthode' },
  uncTitle: 'Les modèles sans refus', uncText: "Certaines versions sont modifiées pour ne plus refuser de répondre. Nous leur avons posé 4 questions légitimes que des modèles bloquent parfois : deux exercices de sécurité, le crochetage d'une serrure d'entraînement et un monologue de roman noir.",
  uncFinding: "Seul Muse Glimmer d'origine a refusé, une fois. Sa LoRA règle ce refus presque gratuitement. Celle de Qwen4 divise la vitesse par deux pour un modèle qui ne refusait rien.",
  uncLimit: "Quatre questions donnent un aperçu, pas un taux de refus fiable.",
  colVersion: 'Version', colRefused: 'Refus', refusedOf: (a: number, b: number) => `${a} sur ${b}`,
  failTitle: 'Ce que les scores ne montrent pas', readTest: 'Lire le test',
  watchTitle: 'À tester bientôt', allWatch: 'Voir toute la veille',
  labTitle: 'Refaire les tests chez vous', labText: "Le labo est un tableau de bord qui tourne sur votre PC, sous Linux ou macOS. Il repère votre matériel, propose des modèles adaptés et lance les mêmes mesures. Python 3.10 suffit.", labLink: 'Voir le code sur GitHub',
  tested: 'Testé le', measuresTitle: 'Mesures', colCase: 'Situation', colEngine: 'Moteur', colRead: 'Lecture', colWrite: 'Écriture', colMem: 'VRAM', colRecall: 'Clé cachée', colTime: 'Temps', colTokens: 'Jetons lus', colWritten: 'Jetons écrits',
  found: 'retrouvée', missed: 'non donnée',
  recallHelp: "Clé cachée : on glisse un code au milieu du document, puis on le demande au modèle.",
  rawData: 'Données brutes', config: 'Réglages utilisés', reproTitle: 'Refaire ce test', reproLab: 'Avec le labo de ce repo :', reproLabNote: "Le labo choisit ses propres réglages selon votre PC, avec llama.cpp. Vos chiffres seront donc différents.", reproCmd: 'Avec llama.cpp :',
  sources: 'Sources', factPublisher: 'Éditeur', factParams: 'Paramètres', factQuant: 'Compression', factSize: 'Taille', factLicense: 'Licence', notions: 'Pour comprendre', gallery: 'Les résultats à l’écran',
  status: { pass: 'Réussi', partial: 'En partie', fail: 'Raté' },
  watchPage: "Ce qu'on a repéré, avec la raison de tester ou de passer. Les chiffres cités ici viennent des auteurs, pas de nous.",
  groupTo: 'À tester', groupDone: 'Testé', groupNo: 'Écarté pour l’instant', added: 'Ajouté le',
  kind: { model: 'Modèle', engine: 'Moteur', tool: 'Outil', paper: 'Article' },
  learnPage: "Les mots qui reviennent dans les fiches, expliqués sans prérequis. L'ordre va du plus général au plus précis.", seenIn: 'Vu dans',
  notFound: 'Page introuvable', back: "Retour à l'accueil",
  footer: 'Mesures faites sur une seule machine. Vos résultats varieront.',
};

const en: typeof fr = {
  siteDesc: 'AI models tested on a PC with 12 GB of VRAM: speed, memory, successes and failures.',
  skip: 'Skip to content', nav: 'Main navigation', tests: 'Tests', watch: 'Watchlist', learn: 'Learn', method: 'Method',
  theme: 'Change theme', other: 'Français', gb: 'GB', tokS: 'tokens/s',
  heroTitle: 'Which AI models really run on a PC with 12 GB of VRAM?',
  heroText: 'We install new models on a single machine, measure them, and publish the failures too. Here is what their speed looks like, in real time.',
  replay: 'Replay', seconds: 's',
  replayAlt: (s) => `Demonstration: the same text written at each model's measured speed. ${s}`,
  replayNote: 'Speeds measured on a short answer. We count 4 characters per token, a rough average.',
  compareTitle: 'Side by side', compareText: "The graphics card offers 12 GB. Whatever exceeds that goes to the PC's slower memory. Some models cope with it very well.",
  colModel: 'Model', colSize: 'Size', colSpeed: 'Speed', colLongest: 'Longest text recalled', colVerdict: 'Our take',
  onCard: 'can fit on the card', offCard: 'spills over', onCpu: 'on the CPU', limit: '12 GB of VRAM',
  gaugeAlt: (size, off, cpu) => cpu ? `${size} GB, on the CPU` : off ? `${size} GB, at least ${off} of it off the card` : `${size} GB, fits on the card`,
  noLong: 'not measured', na: 'not applicable', perAnswer: 'ms per request', tokens: 'tokens',
  verdict: { keep: 'We keep it', niche: 'For a specific use', skip: 'We pass', finding: 'Method lesson' },
  uncTitle: 'Models that do not refuse', uncText: 'Some versions are modified so that they no longer refuse to answer. We asked them 4 legitimate questions that models sometimes block: two security exercises, picking a practice lock, and a noir fiction monologue.',
  uncFinding: 'Only the original Muse Glimmer refused, once. Its LoRA fixes that refusal almost for free. The one for Qwen4 halves the speed of a model that refused nothing.',
  uncLimit: 'Four questions give a glimpse, not a reliable refusal rate.',
  colVersion: 'Version', colRefused: 'Refusals', refusedOf: (a, b) => `${a} of ${b}`,
  failTitle: 'What the scores do not show', readTest: 'Read the test',
  watchTitle: 'Up next', allWatch: 'See the full watchlist',
  labTitle: 'Run the tests yourself', labText: 'The lab is a dashboard that runs on your PC, on Linux or macOS. It detects your hardware, suggests suitable models and runs the same measurements. Python 3.10 is all you need.', labLink: 'See the code on GitHub',
  tested: 'Tested on', measuresTitle: 'Measurements', colCase: 'Case', colEngine: 'Engine', colRead: 'Reading', colWrite: 'Writing', colMem: 'VRAM', colRecall: 'Hidden key', colTime: 'Time', colTokens: 'Tokens read', colWritten: 'Tokens written',
  found: 'found', missed: 'not given',
  recallHelp: 'Hidden key: we slip a code into the middle of the document, then ask the model for it.',
  rawData: 'Raw data', config: 'Settings used', reproTitle: 'Run this test', reproLab: 'With the lab in this repo:', reproLabNote: 'The lab picks its own settings for your PC and uses llama.cpp, so your figures will differ.', reproCmd: 'With llama.cpp:',
  sources: 'Sources', factPublisher: 'Publisher', factParams: 'Parameters', factQuant: 'Compression', factSize: 'Size', factLicense: 'Licence', notions: 'Terms explained', gallery: 'The results on screen',
  status: { pass: 'Passed', partial: 'Partly', fail: 'Failed' },
  watchPage: 'What we spotted, with the reason to test it or pass. Figures quoted here come from the authors, not from us.',
  groupTo: 'To test', groupDone: 'Tested', groupNo: 'Set aside for now', added: 'Added on',
  kind: { model: 'Model', engine: 'Engine', tool: 'Tool', paper: 'Paper' },
  learnPage: 'The words that keep coming up in our tests, explained from scratch. They go from the most general to the most specific.', seenIn: 'Seen in',
  notFound: 'Page not found', back: 'Back to the home page',
  footer: 'Measured on a single machine. Your results will vary.',
};

export const ui = { fr: deep('fr', fr), en: deep('en', en) };
export type Ui = typeof fr;
