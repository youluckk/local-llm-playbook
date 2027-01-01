export type Lang = 'fr' | 'en';
export type Page = 'home' | 'tests' | 'measures' | 'journal' | 'sources' | 'learn' | 'method';

const PATHS: Record<Lang, Record<Page, string>> = {
  fr: { home: '', tests: 'tests/', measures: 'mesures/', journal: 'journal/', sources: 'sources/', learn: 'comprendre/', method: 'methode/' },
  en: { home: 'en/', tests: 'en/tests/', measures: 'en/measurements/', journal: 'en/journal/', sources: 'en/sources/', learn: 'en/learn/', method: 'en/method/' },
};

const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const REPO = 'https://github.com/youluckk/local-llm-playbook';
export const asset = (p: string) => base + p;
export const href = (lang: Lang, page: Page, hash = '') => base + PATHS[lang][page] + hash;
export const testHref = (lang: Lang, slug: string) => `${base}${lang === 'en' ? 'en/' : ''}tests/${slug}/`;

export const num = (lang: Lang, v: number, digits = 0) =>
  v.toLocaleString(lang === 'fr' ? 'fr-FR' : 'en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits });
/** Transcription : temps de calcul rapporté à la durée de l'enregistrement. */
export const audioTime = (lang: Lang, ms: number, audio: number) => lang === 'fr' ? `${num(lang, audio / 60)} minutes d’audio en ${num(lang, ms / 1000, 1)} s` : `${num(lang, audio / 60)} minutes of audio in ${num(lang, ms / 1000, 1)} s`;
/** Une durée : « 2,7 s » sous dix secondes, « 54 s », puis « 15 min 55 s » à partir de deux minutes. */
export const span = (lang: Lang, s: number) => {
  const t = Math.round(s);
  if (s < 10) return `${num(lang, s, 1)} s`;
  return t < 120 ? `${num(lang, t)} s` : `${Math.floor(t / 60)} min${t % 60 ? ` ${t % 60} s` : ''}`;
};
export const date = (lang: Lang, d: string) =>
  new Date(`${d}T12:00:00Z`).toLocaleDateString(lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

// Espaces insécables du français, entre un nombre et son unité, et apostrophes courbes.
export const typo = (lang: Lang, s: string) => {
  const u = s.replace(/(\d) (?=Go|Mo|GB|MB|tokens|W\b|°C|000)/g, '$1\u00a0').replace(/(\p{L})'(?=\p{L})/gu, '$1’');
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
  skip: 'Aller au contenu', nav: 'Navigation principale', tests: 'Tests', journal: 'Journal', learn: 'Comprendre', method: 'Méthode',
  theme: 'Changer de thème', other: 'English', gb: 'Go', tokS: 'tokens/s',
  heroTitle: "Quelles IA tournent vraiment sur un PC avec 12 Go de VRAM ?",
  heroText: "On installe les nouveaux modèles sur une seule machine, on mesure, et on publie aussi ce qui rate. Voici à quoi ressemble leur vitesse, en temps réel.",
  replay: 'Rejouer', seconds: 's',
  replayAlt: (s: string) => `Démonstration : le même texte écrit à la vitesse mesurée de chaque modèle. ${s}`,
  replayNote: "Vitesses mesurées sur une réponse courte. On compte 4 caractères par token, une moyenne approximative.",
  compareTitle: 'Le comparatif', compareText: "La carte graphique offre 12 Go. Ce qui dépasse part dans la mémoire du PC, plus lente. Certains modèles le supportent très bien.",
  colModel: 'Modèle', colSize: 'Taille', colSpeed: 'Débit', colLongest: 'Contexte validé', colVerdict: 'Verdict',
  onCard: 'peut tenir sur la carte', offCard: 'dépasse', onCpu: 'sur le processeur', limit: '12 Go de VRAM',
  gaugeAlt: (size: string, off: string | null, cpu: boolean) => cpu ? `${size} Go, sur le processeur` : off ? `${size} Go, dont au moins ${off} hors de la carte` : `${size} Go, tient sur la carte`,
  noLong: 'non mesuré', na: 'sans objet', perAnswer: 'ms par décision', tokens: 'tokens',
  verdict: { keep: 'Adopté', niche: 'Usage ciblé', skip: 'Écarté', finding: 'Retour d’expérience', works: 'Fonctionnel', wip: 'En cours' },
  uncTitle: 'Les modèles sans refus', uncText: "Certaines versions sont modifiées pour ne plus refuser de répondre. Nous leur avons posé 4 questions légitimes que des modèles bloquent parfois : deux exercices de sécurité, le crochetage d'une serrure d'entraînement et un monologue de roman noir.",
  uncFinding: "Seul Muse Glimmer d'origine a refusé, une fois. Sa LoRA supprime ce refus pour un coût en débit presque nul. Celle de Qwen4 divise le débit par deux, pour un modèle qui ne refusait rien.",
  uncLimit: "Quatre questions donnent un aperçu, pas un taux de refus fiable.",
  colVersion: 'Version', colRefused: 'Refus', refusedOf: (a: number, b: number) => `${a} sur ${b}`,
  failTitle: 'Ce que les scores ne montrent pas', readTest: 'Lire le test',
  labTitle: 'Refaire les tests chez vous', labText: "Le labo est un tableau de bord qui tourne sur votre PC, sous Linux ou macOS. Il repère votre matériel, propose des modèles adaptés et lance les mêmes mesures. Python 3.10 suffit.", labLink: 'Voir le code sur GitHub',
  tested: 'Testé le', measuresTitle: 'Mesures', colCase: 'Cas de test', colEngine: 'Moteur', colRead: 'Prefill', colWrite: 'Génération', colMem: 'VRAM', colRecall: 'Needle', colTime: 'Durée', colAudio: 'Audio', colErr: 'WER', colAcc: 'Exactitude', accOf: 'd’exactitude', colTokens: 'Tokens en entrée', colWritten: 'Tokens générés',
  found: 'restitué', missed: 'non restitué',
  recallHelp: "Needle-in-a-haystack : une clé est insérée dans le contexte, puis demandée au modèle. Prefill : débit de traitement du prompt.",
  rawData: 'Données brutes', config: 'Configuration', reproTitle: 'Reproduire ce test', reproLab: 'Avec le labo de ce repo :', reproLabNote: "Le labo choisit ses propres réglages selon votre PC, avec llama.cpp. Vos chiffres seront donc différents.", reproCmd: 'Avec llama.cpp :',
  sources: 'Sources', factPublisher: 'Éditeur', factParams: 'Paramètres', factQuant: 'Quantification', factSize: 'Taille', factLicense: 'Licence', notions: 'Glossaire', gallery: 'Rendus',
  status: { pass: 'Réussi', partial: 'Partiel', fail: 'Échec' },
  journalHead: 'Le journal du labo', journalPage: 'Benchmarks de modèles et de moteurs d’inférence, pipelines construits en local, et prochains tests. Une seule machine de référence : RTX 4070 SUPER 12 Go, Ryzen 9 7900X, 32 Go de RAM.',
  post: { test: 'Test', experience: 'Expérience', news: 'Nouvelle' }, posts: { '': 'Tout', test: 'Tests', experience: 'Expériences', news: 'Nouvelles' },
  subject: 'Sujet', anySubject: 'Tous les sujets', sortBy: 'Trier par', sorts: { date: 'Plus récent', opinion: 'Verdict', speed: 'Débit', size: 'Taille' },
  linked: 'Voir aussi', count: (n: number) => `${n} publication${n > 1 ? 's' : ''}`, noPost: 'Rien ne correspond à ces filtres.', reset: 'Tout afficher', more: 'Afficher la suite', filters: 'Filtrer le journal', backJournal: 'Retour au journal',
  newsNote: 'Résumés écrits par une IA à partir de la source, puis relus avant publication. Les chiffres sont ceux des auteurs, pas les nôtres.',
  newsLead: 'À la une', newsRead: 'Lire la source',
  section: { models: 'Nouveaux modèles', speed: 'Performances', tools: 'Outils', media: 'Image, vidéo et audio', research: 'Recherche' },
  soonTitle: 'Prochains tests', soonText: 'Repérés pendant la veille, à passer sur la même machine.', soonNo: 'Écartés pour l’instant',
  added: 'Ajouté le',
  kind: { model: 'Modèle', engine: 'Moteur', tool: 'Outil', paper: 'Article' },
  domain: { text: 'texte', image: 'image', video: 'vidéo', audio: 'audio', '3d': '3D', decision: 'classification' },
  guide: 'Choisir', allTests: 'Toutes nos mesures', measures: 'Mesures', temp: 'Température', bench: 'Tester', oursTitle: 'Nos propres mesures', oursText: 'Elles servent de preuve, pas de critère : les modèles proposés suivent des classements publics. Une seule machine, une carte de 12 Go : chez vous, les chiffres seront différents.', fitTitle: 'Comment on choisit pour vous',
  pcHowList: [
    ['Windows', 'Ouvrez le Gestionnaire des tâches (Ctrl + Maj + Échap), onglet Performances. « Mémoire » donne la RAM. « GPU » donne le nom de la carte et sa « mémoire GPU dédiée », c’est la VRAM. Si elle affiche 2 Go ou moins, choisissez « Pas de carte graphique ».'],
    ['Mac', 'Menu Pomme, puis « À propos de ce Mac ». Une puce M1 ou plus récente partage sa mémoire entre le processeur et la partie graphique. Pour un Mac Intel, choisissez « Pas de carte graphique ».'],
    ['Linux', 'La commande free -h donne la RAM. Avec une carte NVIDIA, nvidia-smi donne la VRAM.'],
  ],
  fitText: [
    'Votre navigateur donne le nom de la carte graphique ; on en déduit sa mémoire. Rien n’est envoyé, tout se calcule dans la page.',
    'On additionne la taille des fichiers et une marge pour la conversation et l’affichage : 1,5 Go pour le texte, ou 0,5 Go si le modèle pèse moins de 1 Go. Pour l’image (2 Go) et la vidéo (4 Go), les fichiers se chargent l’un après l’autre : seul le plus gros doit tenir. Ces marges sont nos choix, pas des mesures, et un très long document en demande davantage. On laisse 4 Go de RAM au système, et un quart de la mémoire sur un Mac.',
    'Les modèles MoE (mélange d’experts) n’activent qu’une petite partie de leurs paramètres par token. On les conseille même s’ils débordent de la VRAM, tant que la carte en contient au moins 35 %.',
    'Ce calcul dit si un modèle rentre, pas à quelle vitesse il répondra ni s’il est bon. Seule la mention « testé » vient d’un essai réel.',
    'L’ordre des modèles suit des classements publics, surtout LMArena, relevés le 1er janvier 2027. Nos tests servent de preuve, pas de critère : un modèle mieux classé passe devant, même si nous ne l’avons pas essayé. Une version à moins de 4 bits n’est conseillée en premier que si une mesure publiée montre que sa qualité tient. Quand aucun classement n’existe, l’ordre est notre avis.',
  ],
  srcTitle: 'Sources', sourcesLink: 'Voir les sources qu’on suit',
  sourcesPage: 'Les blogs, repos, comptes et classements qu’on lit pour repérer les nouveautés. Une source nous dit quoi regarder, pas quoi croire : on teste avant de recommander.',
  sourcesHelp: 'Pour débuter, la première section suffit. La plupart de ces sources sont en anglais. Un flux RSS permet de suivre un site dans un lecteur gratuit, sans compte ni algorithme.',
  sourcesNote: (d: string) => `Vérifié le ${d}. Les flux RSS répondaient et avaient publié depuis moins de deux mois. Chaque compte X est rattaché à son auteur par son profil GitHub, son profil Hugging Face ou son site ; nous n’avons pas pu contrôler son activité. Reddit bloque la lecture automatique : ces liens sont à juger vous-même.`,
  srcTheme: { start: 'Pour débuter', models: 'Nouveaux modèles', engines: 'Moteurs et applications', media: 'Image, vidéo et voix', decision: 'Modèles de décision', analysis: 'Analyses de fond', community: 'Communautés' },
  channel: { blog: 'Blog', hub: 'Site', leaderboard: 'Classement', github: 'GitHub', x: 'Compte X', reddit: 'Reddit', community: 'Communauté', paper: 'Recherche' },
  origin: { official: 'source officielle', independent: 'indépendant', community: 'avis du public' },
  level: { beginner: 'accessible aux débutants', all: '', advanced: 'technique' },
  rss: 'Flux RSS', srcLang: 'en français',
  learnPage: "Les notions utilisées dans les fiches : inférence, mémoire, quantification, décodage spéculatif. Du plus général au plus précis.", seenIn: 'Vu dans',
  notFound: 'Page introuvable', back: "Retour à l'accueil",
  footer: 'Site gratuit, sans compte ni suivi. Nos conseils sont des repères : vérifiez-les sur votre PC.',
};

const en: typeof fr = {
  siteDesc: 'AI models tested on a PC with 12 GB of VRAM: speed, memory, successes and failures.',
  skip: 'Skip to content', nav: 'Main navigation', tests: 'Tests', journal: 'Journal', learn: 'Learn', method: 'Method',
  theme: 'Change theme', other: 'Français', gb: 'GB', tokS: 'tokens/s',
  heroTitle: 'Which AI models really run on a PC with 12 GB of VRAM?',
  heroText: 'We install new models on a single machine, measure them, and publish the failures too. Here is what their speed looks like, in real time.',
  replay: 'Replay', seconds: 's',
  replayAlt: (s) => `Demonstration: the same text written at each model's measured speed. ${s}`,
  replayNote: 'Speeds measured on a short answer. We count 4 characters per token, a rough average.',
  compareTitle: 'Side by side', compareText: "The graphics card offers 12 GB. Whatever exceeds that goes to the PC's slower memory. Some models cope with it very well.",
  colModel: 'Model', colSize: 'Size', colSpeed: 'Throughput', colLongest: 'Validated context', colVerdict: 'Verdict',
  onCard: 'can fit on the card', offCard: 'spills over', onCpu: 'on the CPU', limit: '12 GB of VRAM',
  gaugeAlt: (size, off, cpu) => cpu ? `${size} GB, on the CPU` : off ? `${size} GB, at least ${off} of it off the card` : `${size} GB, fits on the card`,
  noLong: 'not measured', na: 'not applicable', perAnswer: 'ms per decision', tokens: 'tokens',
  verdict: { keep: 'Adopted', niche: 'Specific use', skip: 'Rejected', finding: 'Lessons learned', works: 'Working', wip: 'In progress' },
  uncTitle: 'Models that do not refuse', uncText: 'Some versions are modified so that they no longer refuse to answer. We asked them 4 legitimate questions that models sometimes block: two security exercises, picking a practice lock, and a noir fiction monologue.',
  uncFinding: 'Only the original Muse Glimmer refused, once. Its LoRA removes that refusal at almost no throughput cost. The one for Qwen4 halves the throughput of a model that refused nothing.',
  uncLimit: 'Four questions give a glimpse, not a reliable refusal rate.',
  colVersion: 'Version', colRefused: 'Refusals', refusedOf: (a, b) => `${a} of ${b}`,
  failTitle: 'What the scores do not show', readTest: 'Read the test',
  labTitle: 'Run the tests yourself', labText: 'The lab is a dashboard that runs on your PC, on Linux or macOS. It detects your hardware, suggests suitable models and runs the same measurements. Python 3.10 is all you need.', labLink: 'See the code on GitHub',
  tested: 'Tested on', measuresTitle: 'Measurements', colCase: 'Test case', colEngine: 'Engine', colRead: 'Prefill', colWrite: 'Generation', colMem: 'VRAM', colRecall: 'Needle', colTime: 'Duration', colAudio: 'Audio', colErr: 'WER', colAcc: 'Accuracy', accOf: 'accuracy', colTokens: 'Input tokens', colWritten: 'Generated tokens',
  found: 'returned', missed: 'not returned',
  recallHelp: 'Needle-in-a-haystack: a key is inserted in the context, then the model is asked for it. Prefill: prompt processing throughput.',
  rawData: 'Raw data', config: 'Configuration', reproTitle: 'Reproduce this test', reproLab: 'With the lab in this repo:', reproLabNote: 'The lab picks its own settings for your PC and uses llama.cpp, so your figures will differ.', reproCmd: 'With llama.cpp:',
  sources: 'Sources', factPublisher: 'Publisher', factParams: 'Parameters', factQuant: 'Quantization', factSize: 'Size', factLicense: 'Licence', notions: 'Glossary', gallery: 'Output',
  status: { pass: 'Passed', partial: 'Partial', fail: 'Failed' },
  journalHead: 'The lab journal', journalPage: 'Benchmarks of models and inference engines, pipelines built locally, and upcoming tests. A single reference machine: RTX 4070 SUPER 12 GB, Ryzen 9 7900X, 32 GB of RAM.',
  post: { test: 'Test', experience: 'Experiment', news: 'News' }, posts: { '': 'All', test: 'Tests', experience: 'Experiments', news: 'News' },
  subject: 'Topic', anySubject: 'All topics', sortBy: 'Sort by', sorts: { date: 'Most recent', opinion: 'Verdict', speed: 'Throughput', size: 'Size' },
  linked: 'See also', count: (n) => `${n} post${n > 1 ? 's' : ''}`, noPost: 'Nothing matches these filters.', reset: 'Show everything', more: 'Show more', filters: 'Filter the journal', backJournal: 'Back to the journal',
  newsNote: 'Summaries written by an AI from the source, then reviewed before publication. Figures are the authors’, not ours.',
  newsLead: 'Top story', newsRead: 'Read the source',
  section: { models: 'New models', speed: 'Performance', tools: 'Tools', media: 'Image, video and audio', research: 'Research' },
  soonTitle: 'Upcoming tests', soonText: 'Spotted while reading our sources, to be run on the same machine.', soonNo: 'Set aside for now',
  added: 'Added on',
  kind: { model: 'Model', engine: 'Engine', tool: 'Tool', paper: 'Paper' },
  domain: { text: 'text', image: 'image', video: 'video', audio: 'audio', '3d': '3D', decision: 'classification' },
  guide: 'Choose', allTests: 'All our measurements', measures: 'Measurements', temp: 'Temperature', bench: 'Test', oursTitle: 'Our own measurements', oursText: 'They are evidence, not a criterion: the models we suggest follow public rankings. One machine, a 12 GB card: your numbers will differ.', fitTitle: 'How we choose for you',
  pcHowList: [
    ['Windows', 'Open Task Manager (Ctrl + Shift + Esc), Performance tab. “Memory” shows the RAM. “GPU” shows the card name and its “dedicated GPU memory”, which is the VRAM. If it says 2 GB or less, choose “No graphics card”.'],
    ['Mac', 'Apple menu, then “About This Mac”. An M1 chip or newer shares its memory between the processor and graphics. For an Intel Mac, choose “No graphics card”.'],
    ['Linux', 'The free -h command shows the RAM. With an NVIDIA card, nvidia-smi shows the VRAM.'],
  ],
  fitText: [
    'Your browser gives the name of the graphics card, and we work out its memory from that. Nothing is sent: everything is computed in the page.',
    'We add up the file sizes and a margin for the conversation and the display: 1.5 GB for text, or 0.5 GB if the model is under 1 GB. For images (2 GB) and video (4 GB), files load one after another, so only the largest has to fit. These margins are our choices, not measurements, and a very long document needs more. We leave 4 GB of RAM to the system, and a quarter of the memory on a Mac.',
    'MoE (mixture of experts) models only activate a small share of their parameters per token. We suggest them even when they spill out of VRAM, as long as the card holds at least 35% of them.',
    'This tells you whether a model fits, not how fast it will answer or whether it is any good. Only “tested” comes from a real run.',
    'The order of the models follows public rankings, mostly LMArena, read on 1 January 2027. Our tests are evidence, not a criterion: a better-ranked model comes first, even if we have not tried it. A version below 4 bits is only recommended first when a published measurement shows that its quality holds. When no ranking exists, the order is our opinion.',
  ],
  srcTitle: 'Sources', sourcesLink: 'See the sources we follow',
  sourcesPage: 'The blogs, repos, accounts and leaderboards we read to spot what is new. A source tells us what to look at, not what to believe: we test before recommending.',
  sourcesHelp: 'If you are starting out, the first section is enough. An RSS feed lets you follow a site in a free reader, with no account and no algorithm.',
  sourcesNote: (d: string) => `Checked on ${d}. RSS feeds were responding and had posted within the last two months. Each X account is tied to its author through their GitHub profile, Hugging Face profile or website; we could not check its activity. Reddit blocks automated reading, so judge those links yourself.`,
  srcTheme: { start: 'Getting started', models: 'New models', engines: 'Engines and apps', media: 'Images, video and voice', decision: 'Decision models', analysis: 'In-depth analysis', community: 'Communities' },
  channel: { blog: 'Blog', hub: 'Site', leaderboard: 'Leaderboard', github: 'GitHub', x: 'X account', reddit: 'Reddit', community: 'Community', paper: 'Research' },
  origin: { official: 'official source', independent: 'independent', community: 'public opinion' },
  level: { beginner: 'beginner friendly', all: '', advanced: 'technical' },
  rss: 'RSS feed', srcLang: 'in French',
  learnPage: 'The concepts used in our test sheets: inference, memory, quantization, speculative decoding. From the most general to the most specific.', seenIn: 'Seen in',
  notFound: 'Page not found', back: 'Back to the home page',
  footer: 'Free, no account, no tracking. Our advice is a guide: check it on your own PC.',
};

export const ui = { fr: deep('fr', fr), en: deep('en', en) };
export type Ui = typeof fr;
