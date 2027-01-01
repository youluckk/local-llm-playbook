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
  colModel: 'Modèle', colSize: 'Taille', colSpeed: 'Vitesse', colLongest: 'Plus long texte relu', colVerdict: 'Avis',
  onCard: 'peut tenir sur la carte', offCard: 'dépasse', onCpu: 'sur le processeur', limit: '12 Go de VRAM',
  gaugeAlt: (size: string, off: string | null, cpu: boolean) => cpu ? `${size} Go, sur le processeur` : off ? `${size} Go, dont au moins ${off} hors de la carte` : `${size} Go, tient sur la carte`,
  noLong: 'non mesuré', na: 'sans objet', perAnswer: 'ms par tri', tokens: 'tokens',
  verdict: { keep: 'On le garde', niche: 'Pour un usage précis', skip: 'On passe', finding: 'Leçon de méthode', works: 'Ça marche', wip: 'En chantier' },
  uncTitle: 'Les modèles sans refus', uncText: "Certaines versions sont modifiées pour ne plus refuser de répondre. Nous leur avons posé 4 questions légitimes que des modèles bloquent parfois : deux exercices de sécurité, le crochetage d'une serrure d'entraînement et un monologue de roman noir.",
  uncFinding: "Seul Muse Glimmer d'origine a refusé, une fois. Sa LoRA règle ce refus presque gratuitement. Celle de Qwen4 divise la vitesse par deux pour un modèle qui ne refusait rien.",
  uncLimit: "Quatre questions donnent un aperçu, pas un taux de refus fiable.",
  colVersion: 'Version', colRefused: 'Refus', refusedOf: (a: number, b: number) => `${a} sur ${b}`,
  failTitle: 'Ce que les scores ne montrent pas', readTest: 'Lire le test',
  labTitle: 'Refaire les tests chez vous', labText: "Le labo est un tableau de bord qui tourne sur votre PC, sous Linux ou macOS. Il repère votre matériel, propose des modèles adaptés et lance les mêmes mesures. Python 3.10 suffit.", labLink: 'Voir le code sur GitHub',
  tested: 'Testé le', measuresTitle: 'Mesures', colCase: 'Situation', colEngine: 'Moteur', colRead: 'Lecture', colWrite: 'Écriture', colMem: 'VRAM', colRecall: 'Clé cachée', colTime: 'Temps', colAudio: 'Audio', colErr: 'Mots faux', colAcc: 'Bonnes réponses', accOf: 'de bonnes réponses', colTokens: 'Tokens lus', colWritten: 'Tokens écrits',
  found: 'retrouvée', missed: 'non donnée',
  recallHelp: "Clé cachée : on glisse un code au milieu du document, puis on le demande au modèle.",
  rawData: 'Données brutes', config: 'Réglages utilisés', reproTitle: 'Refaire ce test', reproLab: 'Avec le labo de ce repo :', reproLabNote: "Le labo choisit ses propres réglages selon votre PC, avec llama.cpp. Vos chiffres seront donc différents.", reproCmd: 'Avec llama.cpp :',
  sources: 'Sources', factPublisher: 'Éditeur', factParams: 'Paramètres', factQuant: 'Compression', factSize: 'Taille', factLicense: 'Licence', notions: 'Pour comprendre', gallery: 'Les résultats à l’écran',
  status: { pass: 'Réussi', partial: 'En partie', fail: 'Raté' },
  journalHead: 'Le journal du labo', journalPage: 'Ce qu’on a testé, ce qu’on a construit avec l’IA locale, et ce qu’on prévoit d’essayer. Tout vient du même PC.',
  post: { test: 'Test', experience: 'Expérience', news: 'Nouvelle' }, posts: { '': 'Tout', test: 'Tests', experience: 'Expériences', news: 'Nouvelles' },
  subject: 'Sujet', anySubject: 'Tous les sujets', sortBy: 'Trier par', sorts: { date: 'Plus récent', opinion: 'Notre avis', speed: 'Plus rapide', size: 'Plus léger' },
  linked: 'Relié à', count: (n: number) => `${n} publication${n > 1 ? 's' : ''}`, noPost: 'Rien ne correspond à ces filtres.', reset: 'Tout afficher', more: 'Afficher la suite', filters: 'Filtrer le journal', backJournal: 'Retour au journal',
  newsNote: 'Résumés écrits par une IA à partir de la source, puis relus avant publication. Les chiffres sont ceux des auteurs, pas les nôtres.',
  newsLead: 'À la une', newsRead: 'Lire la source',
  section: { models: 'Nouveaux modèles', speed: 'Aller plus vite', tools: 'Outils', media: 'Image, vidéo et voix', research: 'Recherche' },
  soonTitle: 'Ce qu’on va tester', soonText: 'Repéré pendant la veille, et prévu sur notre PC.', soonNo: 'Écarté pour l’instant',
  added: 'Ajouté le',
  kind: { model: 'Modèle', engine: 'Moteur', tool: 'Outil', paper: 'Article' },
  domain: { text: 'texte', image: 'image', video: 'vidéo', audio: 'voix et musique', '3d': '3D', decision: 'décision et tri' },
  guide: 'Choisir', allTests: 'Toutes nos mesures', measures: 'Mesures', temp: 'Température', bench: 'Tester', oursTitle: 'Nos propres mesures', oursText: 'Elles servent de repère à nos conseils. Une seule machine, une carte de 12 Go : chez vous, les chiffres seront différents.', fitTitle: 'Comment on choisit pour vous',
  pcHowList: [
    ['Windows', 'Ouvrez le Gestionnaire des tâches (Ctrl + Maj + Échap), onglet Performances. « Mémoire » donne la RAM. « GPU » donne le nom de la carte et sa « mémoire GPU dédiée », c’est la VRAM. Si elle affiche 2 Go ou moins, choisissez « Pas de carte graphique ».'],
    ['Mac', 'Menu Pomme, puis « À propos de ce Mac ». Une puce M1 ou plus récente partage sa mémoire entre le processeur et la partie graphique. Pour un Mac Intel, choisissez « Pas de carte graphique ».'],
    ['Linux', 'La commande free -h donne la RAM. Avec une carte NVIDIA, nvidia-smi donne la VRAM.'],
  ],
  fitText: [
    'Votre navigateur donne le nom de la carte graphique ; on en déduit sa mémoire. Rien n’est envoyé, tout se calcule dans la page.',
    'On additionne la taille des fichiers et une marge pour la conversation et l’affichage : 1,5 Go pour le texte, ou 0,5 Go si le modèle pèse moins de 1 Go. Pour l’image (2 Go) et la vidéo (4 Go), les fichiers se chargent l’un après l’autre : seul le plus gros doit tenir. Ces marges sont nos choix, pas des mesures, et un très long document en demande davantage. On laisse 4 Go de RAM au système, et un quart de la mémoire sur un Mac.',
    'Certains modèles, dits « mélange d’experts », n’utilisent qu’une petite partie d’eux-mêmes à chaque mot. On les conseille même s’ils débordent, tant que la carte en contient au moins 35 %.',
    'Ce calcul dit si un modèle rentre, pas à quelle vitesse il répondra ni s’il est bon. Seule la mention « testé » vient d’un essai réel. L’ordre des modèles est notre avis.',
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
  learnPage: "Les mots qui reviennent dans les fiches, expliqués sans prérequis. L'ordre va du plus général au plus précis.", seenIn: 'Vu dans',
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
  colModel: 'Model', colSize: 'Size', colSpeed: 'Speed', colLongest: 'Longest text recalled', colVerdict: 'Our take',
  onCard: 'can fit on the card', offCard: 'spills over', onCpu: 'on the CPU', limit: '12 GB of VRAM',
  gaugeAlt: (size, off, cpu) => cpu ? `${size} GB, on the CPU` : off ? `${size} GB, at least ${off} of it off the card` : `${size} GB, fits on the card`,
  noLong: 'not measured', na: 'not applicable', perAnswer: 'ms per request', tokens: 'tokens',
  verdict: { keep: 'We keep it', niche: 'For a specific use', skip: 'We pass', finding: 'Method lesson', works: 'It works', wip: 'Work in progress' },
  uncTitle: 'Models that do not refuse', uncText: 'Some versions are modified so that they no longer refuse to answer. We asked them 4 legitimate questions that models sometimes block: two security exercises, picking a practice lock, and a noir fiction monologue.',
  uncFinding: 'Only the original Muse Glimmer refused, once. Its LoRA fixes that refusal almost for free. The one for Qwen4 halves the speed of a model that refused nothing.',
  uncLimit: 'Four questions give a glimpse, not a reliable refusal rate.',
  colVersion: 'Version', colRefused: 'Refusals', refusedOf: (a, b) => `${a} of ${b}`,
  failTitle: 'What the scores do not show', readTest: 'Read the test',
  labTitle: 'Run the tests yourself', labText: 'The lab is a dashboard that runs on your PC, on Linux or macOS. It detects your hardware, suggests suitable models and runs the same measurements. Python 3.10 is all you need.', labLink: 'See the code on GitHub',
  tested: 'Tested on', measuresTitle: 'Measurements', colCase: 'Case', colEngine: 'Engine', colRead: 'Reading', colWrite: 'Writing', colMem: 'VRAM', colRecall: 'Hidden key', colTime: 'Time', colAudio: 'Audio', colErr: 'Wrong words', colAcc: 'Correct answers', accOf: 'correct', colTokens: 'Tokens read', colWritten: 'Tokens written',
  found: 'found', missed: 'not given',
  recallHelp: 'Hidden key: we slip a code into the middle of the document, then ask the model for it.',
  rawData: 'Raw data', config: 'Settings used', reproTitle: 'Run this test', reproLab: 'With the lab in this repo:', reproLabNote: 'The lab picks its own settings for your PC and uses llama.cpp, so your figures will differ.', reproCmd: 'With llama.cpp:',
  sources: 'Sources', factPublisher: 'Publisher', factParams: 'Parameters', factQuant: 'Compression', factSize: 'Size', factLicense: 'Licence', notions: 'Terms explained', gallery: 'The results on screen',
  status: { pass: 'Passed', partial: 'Partly', fail: 'Failed' },
  journalHead: 'The lab journal', journalPage: 'What we tested, what we built with local AI, and what we plan to try. It all comes from the same PC.',
  post: { test: 'Test', experience: 'Experiment', news: 'News' }, posts: { '': 'All', test: 'Tests', experience: 'Experiments', news: 'News' },
  subject: 'Topic', anySubject: 'All topics', sortBy: 'Sort by', sorts: { date: 'Most recent', opinion: 'Our take', speed: 'Fastest', size: 'Lightest' },
  linked: 'Linked to', count: (n) => `${n} post${n > 1 ? 's' : ''}`, noPost: 'Nothing matches these filters.', reset: 'Show everything', more: 'Show more', filters: 'Filter the journal', backJournal: 'Back to the journal',
  newsNote: 'Summaries written by an AI from the source, then reviewed before publication. Figures are the authors’, not ours.',
  newsLead: 'Top story', newsRead: 'Read the source',
  section: { models: 'New models', speed: 'Faster', tools: 'Tools', media: 'Images, video and voice', research: 'Research' },
  soonTitle: 'What we will test next', soonText: 'Spotted while reading our sources, and planned on our PC.', soonNo: 'Set aside for now',
  added: 'Added on',
  kind: { model: 'Model', engine: 'Engine', tool: 'Tool', paper: 'Paper' },
  domain: { text: 'text', image: 'image', video: 'video', audio: 'voice and music', '3d': '3D', decision: 'decision and sorting' },
  guide: 'Choose', allTests: 'All our measurements', measures: 'Measurements', temp: 'Temperature', bench: 'Test', oursTitle: 'Our own measurements', oursText: 'They back up our advice. One machine, a 12 GB card: your numbers will differ.', fitTitle: 'How we choose for you',
  pcHowList: [
    ['Windows', 'Open Task Manager (Ctrl + Shift + Esc), Performance tab. “Memory” shows the RAM. “GPU” shows the card name and its “dedicated GPU memory”, which is the VRAM. If it says 2 GB or less, choose “No graphics card”.'],
    ['Mac', 'Apple menu, then “About This Mac”. An M1 chip or newer shares its memory between the processor and graphics. For an Intel Mac, choose “No graphics card”.'],
    ['Linux', 'The free -h command shows the RAM. With an NVIDIA card, nvidia-smi shows the VRAM.'],
  ],
  fitText: [
    'Your browser gives the name of the graphics card, and we work out its memory from that. Nothing is sent: everything is computed in the page.',
    'We add up the file sizes and a margin for the conversation and the display: 1.5 GB for text, or 0.5 GB if the model is under 1 GB. For images (2 GB) and video (4 GB), files load one after another, so only the largest has to fit. These margins are our choices, not measurements, and a very long document needs more. We leave 4 GB of RAM to the system, and a quarter of the memory on a Mac.',
    'Some models, called “mixture of experts”, use only a small part of themselves for each word. We suggest them even when they spill over, as long as the card holds at least 35% of them.',
    'This tells you whether a model fits, not how fast it will answer or whether it is any good. Only “tested” comes from a real run. The order of the models is our opinion.',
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
  learnPage: 'The words that keep coming up in our tests, explained from scratch. They go from the most general to the most specific.', seenIn: 'Seen in',
  notFound: 'Page not found', back: 'Back to the home page',
  footer: 'Free, no account, no tracking. Our advice is a guide: check it on your own PC.',
};

export const ui = { fr: deep('fr', fr), en: deep('en', en) };
export type Ui = typeof fr;
