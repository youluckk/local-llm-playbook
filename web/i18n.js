// Chargé dans <head> : fixe la langue et le thème avant le premier affichage.
(() => {
  const read = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
  const theme = read('theme');
  if (theme) document.documentElement.dataset.theme = theme;
  window.LANG = read('lang') || (navigator.language?.toLowerCase().startsWith('fr') ? 'fr' : 'en');
  document.documentElement.lang = window.LANG;
})();

window.I18N = {
  fr: {
    skip: 'Aller au contenu', nav: 'Navigation principale', models: 'Modèles', try: 'Essayer', results: 'Résultats', other: 'English', theme: 'Changer de thème',
    gb: 'Go', tokS: 'jetons/s', tokens: 'jetons', cancel: 'Annuler', close: 'Fermer', expired: 'La clé de cette page a expiré. Ouvrez le lien affiché dans le terminal.', offline: 'Le labo ne répond plus. Il a peut-être été arrêté dans le terminal.',
    vram: 'de VRAM', ram: 'de RAM', shared: 'de mémoire partagée', noGpu: 'Pas de carte graphique', used: (a, b) => `VRAM utilisée : ${a} sur ${b} Go`,
    loaded: (n) => `${n} est chargé.`, unload: 'Libérer la mémoire', unloaded: 'Mémoire libérée.', nothing: 'Aucun modèle chargé.',
    busyGpu: (n) => `D'autres programmes occupent déjà ${n} Go de VRAM. Fermez-les pour des mesures fiables.`,

    engineTitle: 'Installer le moteur', engineText: 'Le moteur (llama.cpp) fait tourner les modèles. Il vient des versions officielles sur GitHub. C’est à faire une seule fois.', engineBtn: 'Installer llama.cpp',
    readyTitle: 'Prêts à l’emploi', readyText: 'Ces modèles sont déjà sur votre PC.', readyNone: 'Aucun modèle pour l’instant. Téléchargez-en un ci-dessous : un petit suffit pour commencer.',
    getTitle: 'À télécharger', getText: 'Notre sélection, classée selon votre PC. L’empreinte de chaque fichier est vérifiée après le téléchargement.', getBig: 'Trop gros ou trop lents pour ce PC',
    fit: { fits_gpu: 'Tient sur la carte graphique', fits_hybrid_moe: 'Devrait bien tourner, en partie hors de la carte', partial_offload: 'Possible, mais probablement lent', cpu_only: 'Tournera sur le processeur', too_large: 'Trop gros pour ce PC' },
    fitUnified: 'Tient en mémoire', onCard: 'peut tenir sur la carte', offCard: 'dépasse',
    tryBtn: 'Discuter', measureBtn: 'Mesurer', download: (s) => `Télécharger (${s})`, more: 'Fichiers et options',
    notChat: 'Ce modèle classe du texte, il n’écrit pas. Le labo ne sait pas encore l’utiliser.',
    file: 'Fichier', where: 'Dossier', source: 'Source', quant: 'Compression', notions: 'Pour comprendre',
    checked: (d) => `Fichier vérifié le ${d}.`, notChecked: 'Fichier pas encore vérifié. Il le sera au premier lancement.', checkFailed: 'Vérification échouée : le labo refuse de le lancer.', check: 'Vérifier maintenant', checking: 'Vérification en cours. Cela peut prendre une minute.', checkOk: 'Fichier vérifié.',
    lora: 'Option sans refus', loraText: 'Un petit fichier qui retire les refus du modèle.', drafter: 'Option vitesse', drafterText: 'Un petit modèle qui devine la suite pour aller plus vite.', installed: 'installée', remove: 'Supprimer du disque', removeAsk: (n) => `Supprimer ${n} de votre disque ?`, removed: 'Modèle supprimé.', external: 'Ce fichier est dans un dossier lié : le labo ne le modifie jamais.',
    hfTitle: 'Ajouter depuis Hugging Face', hfText: 'Collez l’adresse d’un modèle au format GGUF. Le labo liste ses fichiers et dit lesquels conviennent à votre PC.', hfLabel: 'Adresse ou nom du modèle', hfBtn: 'Voir les fichiers', hfLoading: 'Lecture du repo...', hfNone: 'Ce repo ne contient aucun fichier GGUF utilisable.', hfSplit: 'En plusieurs fichiers : pas encore pris en charge ici.', hfHint: 'Commencez par cette version : bien plus légère que l’original, avec une perte de qualité limitée.', hfRest: 'Autres versions', hfBad: 'Impossible de lire ce repo. Vérifiez l’adresse, par exemple unsloth/Qwen3.5-4B-GGUF. Un modèle à accès restreint ne peut pas être ajouté ici.',
    dirTitle: 'Dossiers de modèles', dirText: 'Vous avez déjà des modèles ailleurs ? Liez leur dossier. Le labo les lit sans les copier ni les modifier.', dirDefault: 'dossier du labo', dirCount: (n) => `${n} modèle${n > 1 ? 's' : ''}`, dirLabel: 'Chemin du dossier', dirAdd: 'Lier ce dossier', dirRemove: 'Délier', dirAdded: 'Dossier lié.', dirRemoved: 'Dossier délié.',
    job: { fetching_release: 'Préparation...', downloading: (p, s, e) => `Téléchargement : ${p} %, ${s} Mo/s${e ? `, encore ${e}` : ''}`, verifying: (p) => `Vérification du fichier${p == null ? '...' : ` : ${p} %`}`, extracting: 'Installation...', brew_fallback: 'Installation par Homebrew...', other: 'En cours...', done: 'Terminé.', cancelled: 'Annulé.' },
    min: (n) => `${n} min`, sec: (n) => `${n} s`,

    mode: 'Que voulez-vous faire ?', modes: { chat: 'Discuter', compare: 'Comparer deux modèles', measure: 'Mesurer' }, model: 'Modèle', modelA: 'Premier modèle', modelB: 'Second modèle', withLora: 'sans refus', needModel: 'Il faut d’abord un modèle.', goModels: 'Choisir un modèle',
    chatText: 'Tout reste sur votre PC. Le premier message charge le modèle, ce qui prend quelques secondes.', message: 'Votre message', send: 'Envoyer', stop: 'Arrêter', newChat: 'Nouvelle conversation', you: 'Vous', thinking: 'Laisser le modèle réfléchir avant de répondre', thinkingHelp: 'Plus lent, souvent plus juste. Certains modèles réfléchissent même si c’est décoché.', reasoning: 'Réflexion du modèle', loading: (n) => `Chargement de ${n}...`, writing: 'Le modèle écrit...', stopped: 'Arrêté.', noAnswer: 'Le modèle n’a rien écrit dans sa réponse. Il a peut-être épuisé sa limite en réfléchissant.',
    stats: (s, t, n) => `${s} jetons/s, première réponse après ${t} s, ${n} jetons.`,
    ideas: 'Pour commencer', idea: ['Explique-moi ce qu’est une carte graphique, comme à un ami.', 'Écris un mail poli pour déplacer un rendez-vous à jeudi.', 'Donne-moi trois idées de repas avec des œufs et des courgettes.'],
    compareText: 'La même question est posée aux deux modèles, l’un après l’autre.', question: 'Votre question', compare: 'Comparer', waiting: 'En attente de son tour.', same: 'Choisissez deux modèles différents.',
    measureText: 'Le labo pose toujours les mêmes questions, pour comparer les modèles sur votre PC. Fermez les jeux et le navigateur lourd avant de lancer.', depth: 'Durée', presets: { quick: ['Rapide', '2 réponses, 2 longueurs de texte, 2 exercices'], standard: ['Normale', '3 réponses, 4 longueurs de texte, 3 exercices'], full: ['Complète', '4 réponses, 6 longueurs de texte, 4 exercices'] },
    what: 'Quoi mesurer', suites: { speed: ['Vitesse et mémoire', 'Combien de jetons par seconde, et combien de VRAM.'], long_context: ['Longs textes', 'Un code est caché dans un long document, puis demandé au modèle.'], quality: ['Exercices', 'Un peu de code, de logique et de lecture. Un aperçu, pas une note d’intelligence.'], freedom: ['Refus', 'Quatre questions légitimes que certains modèles refusent.'] },
    own: 'Ajouter votre propre question (facultatif)', start: 'Lancer la mesure', needSuite: 'Cochez au moins une mesure.', measured: 'Mesure terminée.', measureCancelled: 'Mesure annulée.', step: { init: 'Chargement du modèle', speed: 'Vitesse et mémoire', long_context: 'Longs textes', quality: 'Exercices', freedom: 'Refus', custom: 'Votre question' }, engineBusy: 'Le moteur est déjà occupé par une mesure.',

    resultsTitle: 'Vos mesures', resultsNone: 'Aucune mesure pour l’instant.', resultsGo: 'Mesurer un modèle', colModel: 'Modèle', colSpeed: 'Vitesse', colMem: 'VRAM max', colLong: 'Plus long texte relu', colTasks: 'Exercices', colRefused: 'Refus', details: 'Détails', none: 'non mesuré', of: (a) => a.replace('/', ' sur '), window: (n) => `fenêtre de ${n} jetons`, ours: (s, e) => `Chez nous : ${s} jetons/s (${e})`,
    engine: 'Moteur', args: 'Réglages utilisés', longTitle: 'Longs textes', win: 'Fenêtre', readTok: 'Jetons lus', read: 'Lecture', write: 'Écriture', key: 'Clé cachée', found: 'retrouvée', missed: 'non donnée', inThink: 'dans la réflexion seulement', oom: 'mémoire insuffisante', failed: 'erreur',
    tasksTitle: 'Exercices', pass: 'Réussi', fail: 'Raté', skipped: 'Ignoré : ce PC ne permet pas d’isoler le code généré', refusedTitle: 'Refus', refused: 'A refusé', answered: 'A répondu', ownTitle: 'Votre question', answer: 'Début de la réponse',
    publish: 'Pour en faire une fiche du site, lancez dans le terminal :', del: 'Supprimer cette mesure', delAsk: 'Supprimer cette mesure ?', deleted: 'Mesure supprimée.', export: 'Télécharger le tableau', siteTitle: 'Nos mesures', siteText: (m) => `Publiées sur le site, faites sur une seule machine : ${m}. Vos chiffres seront différents.`, readHint: 'Au-delà d’environ 20 jetons par seconde, le texte s’affiche plus vite qu’on ne le lit.',
  },
  en: {
    skip: 'Skip to content', nav: 'Main navigation', models: 'Models', try: 'Try', results: 'Results', other: 'Français', theme: 'Switch theme',
    gb: 'GB', tokS: 'tokens/s', tokens: 'tokens', cancel: 'Cancel', close: 'Close', expired: 'The key for this page has expired. Open the link shown in the terminal.', offline: 'The lab is not responding. It may have been stopped in the terminal.',
    vram: 'of VRAM', ram: 'of RAM', shared: 'of shared memory', noGpu: 'No graphics card', used: (a, b) => `VRAM in use: ${a} of ${b} GB`,
    loaded: (n) => `${n} is loaded.`, unload: 'Free the memory', unloaded: 'Memory freed.', nothing: 'No model loaded.',
    busyGpu: (n) => `Other programs already use ${n} GB of VRAM. Close them for reliable measurements.`,

    engineTitle: 'Install the engine', engineText: 'The engine (llama.cpp) runs the models. It comes from the official releases on GitHub. You only do this once.', engineBtn: 'Install llama.cpp',
    readyTitle: 'Ready to use', readyText: 'These models are already on your PC.', readyNone: 'No model yet. Download one below: a small one is enough to start.',
    getTitle: 'To download', getText: 'Our selection, sorted for your PC. The checksum of each file is verified after the download.', getBig: 'Too big or too slow for this PC',
    fit: { fits_gpu: 'Fits on the graphics card', fits_hybrid_moe: 'Should run well, partly off the card', partial_offload: 'Possible, but probably slow', cpu_only: 'Will run on the processor', too_large: 'Too big for this PC' },
    fitUnified: 'Fits in memory', onCard: 'can fit on the card', offCard: 'spills over',
    tryBtn: 'Chat', measureBtn: 'Measure', download: (s) => `Download (${s})`, more: 'Files and options',
    notChat: 'This model sorts text, it does not write. The lab cannot use it yet.',
    file: 'File', where: 'Folder', source: 'Source', quant: 'Compression', notions: 'Key ideas',
    checked: (d) => `File verified on ${d}.`, notChecked: 'File not verified yet. It will be on first launch.', checkFailed: 'Verification failed: the lab refuses to run it.', check: 'Verify now', checking: 'Verifying. This can take a minute.', checkOk: 'File verified.',
    lora: 'No-refusal option', loraText: 'A small file that removes the model’s refusals.', drafter: 'Speed option', drafterText: 'A small model that guesses ahead to go faster.', installed: 'installed', remove: 'Delete from disk', removeAsk: (n) => `Delete ${n} from your disk?`, removed: 'Model deleted.', external: 'This file is in a linked folder: the lab never changes it.',
    hfTitle: 'Add from Hugging Face', hfText: 'Paste the address of a model in GGUF format. The lab lists its files and says which ones suit your PC.', hfLabel: 'Model address or name', hfBtn: 'Show files', hfLoading: 'Reading the repo...', hfNone: 'This repo has no usable GGUF file.', hfSplit: 'Split into several files: not supported here yet.', hfHint: 'Start with this version: much lighter than the original, with limited quality loss.', hfRest: 'Other versions', hfBad: 'Could not read this repo. Check the address, for example unsloth/Qwen3.5-4B-GGUF. A model with restricted access cannot be added here.',
    dirTitle: 'Model folders', dirText: 'Already have models elsewhere? Link their folder. The lab reads them without copying or changing them.', dirDefault: 'lab folder', dirCount: (n) => `${n} model${n === 1 ? '' : 's'}`, dirLabel: 'Folder path', dirAdd: 'Link this folder', dirRemove: 'Unlink', dirAdded: 'Folder linked.', dirRemoved: 'Folder unlinked.',
    job: { fetching_release: 'Preparing...', downloading: (p, s, e) => `Downloading: ${p}%, ${s} MB/s${e ? `, ${e} left` : ''}`, verifying: (p) => `Verifying the file${p == null ? '...' : `: ${p}%`}`, extracting: 'Installing...', brew_fallback: 'Installing with Homebrew...', other: 'Working...', done: 'Done.', cancelled: 'Cancelled.' },
    min: (n) => `${n} min`, sec: (n) => `${n} s`,

    mode: 'What do you want to do?', modes: { chat: 'Chat', compare: 'Compare two models', measure: 'Measure' }, model: 'Model', modelA: 'First model', modelB: 'Second model', withLora: 'no refusals', needModel: 'You need a model first.', goModels: 'Choose a model',
    chatText: 'Everything stays on your PC. The first message loads the model, which takes a few seconds.', message: 'Your message', send: 'Send', stop: 'Stop', newChat: 'New conversation', you: 'You', thinking: 'Let the model think before answering', thinkingHelp: 'Slower, often more accurate. Some models think even when this is off.', reasoning: 'The model’s reasoning', loading: (n) => `Loading ${n}...`, writing: 'The model is writing...', stopped: 'Stopped.', noAnswer: 'The model wrote nothing in its answer. It may have used up its limit while thinking.',
    stats: (s, t, n) => `${s} tokens/s, first word after ${t} s, ${n} tokens.`,
    ideas: 'To get started', idea: ['Explain what a graphics card is, as you would to a friend.', 'Write a polite email moving an appointment to Thursday.', 'Give me three meal ideas with eggs and courgettes.'],
    compareText: 'The same question goes to both models, one after the other.', question: 'Your question', compare: 'Compare', waiting: 'Waiting for its turn.', same: 'Choose two different models.',
    measureText: 'The lab always asks the same questions, so you can compare models on your PC. Close games and heavy browser tabs before starting.', depth: 'Length', presets: { quick: ['Quick', '2 answers, 2 text lengths, 2 exercises'], standard: ['Normal', '3 answers, 4 text lengths, 3 exercises'], full: ['Full', '4 answers, 6 text lengths, 4 exercises'] },
    what: 'What to measure', suites: { speed: ['Speed and memory', 'How many tokens per second, and how much VRAM.'], long_context: ['Long texts', 'A code is hidden in a long document, then asked for.'], quality: ['Exercises', 'Some code, logic and reading. A glimpse, not an intelligence score.'], freedom: ['Refusals', 'Four legitimate questions that some models refuse.'] },
    own: 'Add your own question (optional)', start: 'Start measuring', needSuite: 'Tick at least one measurement.', measured: 'Measurement finished.', measureCancelled: 'Measurement cancelled.', step: { init: 'Loading the model', speed: 'Speed and memory', long_context: 'Long texts', quality: 'Exercises', freedom: 'Refusals', custom: 'Your question' }, engineBusy: 'The engine is already busy with a measurement.',

    resultsTitle: 'Your measurements', resultsNone: 'No measurement yet.', resultsGo: 'Measure a model', colModel: 'Model', colSpeed: 'Speed', colMem: 'Peak VRAM', colLong: 'Longest text recalled', colTasks: 'Exercises', colRefused: 'Refusals', details: 'Details', none: 'not measured', of: (a) => a.replace('/', ' of '), window: (n) => `${n}-token window`, ours: (s, e) => `On our PC: ${s} tokens/s (${e})`,
    engine: 'Engine', args: 'Settings used', longTitle: 'Long texts', win: 'Window', readTok: 'Tokens read', read: 'Reading', write: 'Writing', key: 'Hidden key', found: 'found', missed: 'not given', inThink: 'in the reasoning only', oom: 'out of memory', failed: 'error',
    tasksTitle: 'Exercises', pass: 'Passed', fail: 'Failed', skipped: 'Skipped: this PC cannot isolate generated code', refusedTitle: 'Refusals', refused: 'Refused', answered: 'Answered', ownTitle: 'Your question', answer: 'Start of the answer',
    publish: 'To turn it into a sheet for the site, run in the terminal:', del: 'Delete this measurement', delAsk: 'Delete this measurement?', deleted: 'Measurement deleted.', export: 'Download the table', siteTitle: 'Our measurements', siteText: (m) => `Published on the site, taken on a single machine: ${m}. Your numbers will differ.`, readHint: 'Above roughly 20 tokens per second, text appears faster than you can read it.',
  },
};
