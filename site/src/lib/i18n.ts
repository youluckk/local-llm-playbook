export type Lang = 'fr' | 'en';
export type Page = 'home' | 'pc' | 'watch' | 'sources' | 'learn' | 'method';

const PATHS: Record<Lang, Record<Page, string>> = {
  fr: { home: '', pc: 'mon-pc/', watch: 'veille/', sources: 'sources/', learn: 'comprendre/', method: 'methode/' },
  en: { home: 'en/', pc: 'en/my-pc/', watch: 'en/watch/', sources: 'en/sources/', learn: 'en/learn/', method: 'en/method/' },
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
  domain: { text: 'texte', image: 'image', video: 'vidéo', audio: 'voix et musique', '3d': '3D', decision: 'décision et tri' },
  pc: 'Mon PC', pcTitle: 'Que peut faire mon PC ?',
  pcLede: 'Indiquez votre matériel. La page montre les modèles qui devraient tourner chez vous, selon ce que vous voulez faire.',
  pcKind: 'Votre machine', pcKinds: { nvidia: 'Carte NVIDIA', other: 'Carte AMD ou Intel', mac: 'Mac (puce Apple)', none: 'Pas de carte graphique' },
  pcVram: 'Mémoire de la carte graphique (VRAM)', pcRam: 'Mémoire du PC (RAM)', pcRamMac: 'Mémoire du Mac',
  pcHow: 'Où trouver ces informations ?',
  pcHowList: [
    ['Windows', 'Ouvrez le Gestionnaire des tâches (Ctrl + Maj + Échap), onglet Performances. « Mémoire » donne la RAM. « GPU » donne le nom de la carte et sa « mémoire GPU dédiée », c’est la VRAM. Si elle affiche 2 Go ou moins, choisissez « Pas de carte graphique ».'],
    ['Mac', 'Menu Pomme, puis « À propos de ce Mac ». Une puce M1 ou plus récente partage sa mémoire entre le processeur et la partie graphique. Pour un Mac Intel, choisissez « Pas de carte graphique ».'],
    ['Linux', 'La commande free -h donne la RAM. Avec une carte NVIDIA, nvidia-smi donne la VRAM.'],
  ],
  pcSummary: (ok: number, all: number, tested: number) => `${ok} modèles sur ${all} devraient bien tourner${tested ? `, dont ${tested} testé${tested > 1 ? 's' : ''} par nous` : ''}.`,
  pcUse: { chat: 'Discuter et écrire', work: 'Coder et lire de longs documents', see: 'Comprendre des images', draw: 'Créer des images', film: 'Créer des vidéos', listen: 'Transcrire la voix', speak: 'Lire un texte à voix haute', sort: 'Trier et décider' },
  pcFit: {
    tested: 'Ça tourne : testé sur notre PC', fits: 'Devrait tenir sur la carte graphique', shared: 'Devrait bien tourner, en partie hors de la carte',
    cpu: 'Devrait tourner sur le processeur', slow: 'Possible, mais probablement lent', no: 'Trop gros',
  },
  pcFitMac: 'Devrait tenir en mémoire',
  pcNo: 'Trop gros pour ce PC :', pcNoGpu: 'Il faut une carte graphique pour :', pcNone: 'Aucun modèle de notre liste ne convient à ce PC pour cet usage.',
  pcLearn: 'Les notions, expliquées simplement', pcOurSpeed: (s: string, e: string) => `${s} chez nous, avec ${e}`, pcSeeTest: 'Lire le test',
  pcOnce: (max: string, all: string) => `${max} Go à la fois, ${all} Go à télécharger`, pcSize: (all: string) => `${all} Go`,
  pcFiles: 'Fichiers et licence', pcLicense: 'Licence', pcCheckLicense: 'Lisez-la avant un usage professionnel.',
  pcNote: 'Nos tests sont faits sur une carte NVIDIA. Avec une carte AMD, Intel ou un Mac, vérifiez que l’application choisie prend en charge votre matériel et le format du fichier, surtout pour l’image et la vidéo.',
  pcStart: 'Par où commencer',
  pcSteps: [
    ['Choisissez une application.', 'Pour discuter, LM Studio s’installe comme un logiciel classique. Pour l’image et la vidéo, ComfyUI est la référence, mais demande plus de patience.'],
    ['Prenez d’abord un petit modèle.', 'Un modèle qui tient en entier sur la carte répond vite. Vous verrez si le résultat vous suffit avant de télécharger 20 Go.'],
    ['Téléchargez le fichier indiqué.', 'Un même modèle existe en plusieurs compressions. Le nom exact est donné sous chaque modèle, dans « Fichiers et licence ».'],
    ['Si ça plante ou ralentit, soupçonnez d’abord la mémoire.', 'Fermez les jeux et le navigateur, raccourcissez la conversation, ou prenez le modèle du dessous.'],
  ],
  pcWhy: 'Comment on calcule',
  pcWhyText: [
    'Un modèle doit être chargé en mémoire pour répondre. La VRAM est la plus rapide, donc tout est plus fluide quand il y tient en entier.',
    'On additionne la taille des fichiers et une marge pour la conversation et l’affichage : 1,5 Go pour le texte, ou 0,5 Go si le modèle pèse moins de 1 Go. Pour l’image (2 Go) et la vidéo (4 Go), les fichiers se chargent l’un après l’autre : seul le plus gros doit tenir. Ces marges sont nos choix, pas des mesures, et un très long document en demande davantage. On laisse 4 Go de RAM au système, et un quart de la mémoire sur un Mac.',
    'Certains modèles, dits « mélange d’experts », n’utilisent qu’une petite partie d’eux-mêmes à chaque mot. Ils restent rapides même quand ils débordent.',
    'Ce calcul dit si un modèle rentre, pas à quelle vitesse il répondra ni s’il est bon. Seule la mention « testé » vient d’un essai réel.',
  ],
  pcChecked: (d: string) => `Tailles relevées sur Hugging Face le ${d}.`,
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
  domain: { text: 'text', image: 'image', video: 'video', audio: 'voice and music', '3d': '3D', decision: 'decision and sorting' },
  pc: 'My PC', pcTitle: 'What can my PC run?',
  pcLede: 'Enter your hardware. The page shows the models that should run on it, depending on what you want to do.',
  pcKind: 'Your machine', pcKinds: { nvidia: 'NVIDIA card', other: 'AMD or Intel card', mac: 'Mac (Apple chip)', none: 'No graphics card' },
  pcVram: 'Graphics card memory (VRAM)', pcRam: 'PC memory (RAM)', pcRamMac: 'Mac memory',
  pcHow: 'Where do I find this?',
  pcHowList: [
    ['Windows', 'Open Task Manager (Ctrl + Shift + Esc), Performance tab. “Memory” shows the RAM. “GPU” shows the card name and its “dedicated GPU memory”, which is the VRAM. If it says 2 GB or less, choose “No graphics card”.'],
    ['Mac', 'Apple menu, then “About This Mac”. An M1 chip or newer shares its memory between the processor and graphics. For an Intel Mac, choose “No graphics card”.'],
    ['Linux', 'The free -h command shows the RAM. With an NVIDIA card, nvidia-smi shows the VRAM.'],
  ],
  pcSummary: (ok: number, all: number, tested: number) => `${ok} of ${all} models should run well${tested ? `, including ${tested} we tested` : ''}.`,
  pcUse: { chat: 'Chat and write', work: 'Code and read long documents', see: 'Understand images', draw: 'Create images', film: 'Create videos', listen: 'Transcribe speech', speak: 'Read text aloud', sort: 'Sort and decide' },
  pcFit: {
    tested: 'It runs: tested on our PC', fits: 'Should fit on the graphics card', shared: 'Should run well, partly off the card',
    cpu: 'Should run on the processor', slow: 'Possible, but probably slow', no: 'Too big',
  },
  pcFitMac: 'Should fit in memory',
  pcNo: 'Too big for this PC:', pcNoGpu: 'A graphics card is needed for:', pcNone: 'No model on our list suits this PC for this use.',
  pcLearn: 'The key ideas, explained simply', pcOurSpeed: (s: string, e: string) => `${s} on our PC, with ${e}`, pcSeeTest: 'Read the test',
  pcOnce: (max: string, all: string) => `${max} GB at a time, ${all} GB to download`, pcSize: (all: string) => `${all} GB`,
  pcFiles: 'Files and licence', pcLicense: 'Licence', pcCheckLicense: 'Read it before any professional use.',
  pcNote: 'Our tests run on an NVIDIA card. With an AMD or Intel card, or a Mac, check that your app supports your hardware and the file format, especially for images and video.',
  pcStart: 'Where to start',
  pcSteps: [
    ['Pick an app.', 'For chatting, LM Studio installs like any other program. For images and video, ComfyUI is the reference, but takes more patience.'],
    ['Try a small model first.', 'A model that fits entirely on the card answers quickly. You will see whether the result is good enough before downloading 20 GB.'],
    ['Download the file we name.', 'The same model comes in several compressions. The exact name is under each model, in “Files and licence”.'],
    ['If it crashes or slows down, suspect memory first.', 'Close games and the browser, shorten the conversation, or take the next model down.'],
  ],
  pcWhy: 'How we work it out',
  pcWhyText: [
    'A model has to be loaded into memory to answer. VRAM is the fastest, so everything is smoother when the whole model fits there.',
    'We add up the file sizes and a margin for the conversation and the display: 1.5 GB for text, or 0.5 GB if the model is under 1 GB. For images (2 GB) and video (4 GB), files load one after another, so only the largest has to fit. These margins are our choices, not measurements, and a very long document needs more. We leave 4 GB of RAM to the system, and a quarter of the memory on a Mac.',
    'Some models, called “mixture of experts”, use only a small part of themselves for each word. They stay fast even when they spill over.',
    'This tells you whether a model fits, not how fast it will answer or whether it is any good. Only “tested” comes from a real run.',
  ],
  pcChecked: (d: string) => `Sizes read from Hugging Face on ${d}.`,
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
  footer: 'Measured on a single machine. Your results will vary.',
};

export const ui = { fr: deep('fr', fr), en: deep('en', en) };
export type Ui = typeof fr;
