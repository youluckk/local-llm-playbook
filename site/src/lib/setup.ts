// Étapes d'installation de la page Tester : de rien à un modèle qui répond à la page. Vérifiées dans la documentation officielle le 2026-12-27 :
// docs.ollama.com (faq, linux), lmstudio.ai/docs (server, download-model), huggingface.co/docs/hub (ollama, gguf-llamacpp).
import { copyBox, ext, esc, install } from './guide';
import { nb } from './guide-text';
import type { Os } from './fit';
import type { Lang } from './i18n';

export type App = 'lmstudio' | 'ollama' | 'llamacpp';
export interface Target { name: string; repo: string; tag?: string; file: string; size: string; parts: number; vision: boolean }
export interface SetupStep { title: string; body: string; done: string; stuck?: string; model?: boolean }
/** Commande qui autorise une page web à parler à Ollama. */
export function originCommand(os: Os, origin: string): string {
  return os === 'windows' ? `[Environment]::SetEnvironmentVariable('OLLAMA_ORIGINS','${origin}','User')` : os === 'mac' ? `launchctl setenv OLLAMA_ORIGINS "${origin}"` : `[Service]\nEnvironment="OLLAMA_ORIGINS=${origin}"`;
}
/** Sans modèle choisi, on ne montre que la préparation de l'application.
 * `local` : la page est ouverte depuis l'ordinateur lui-même, Ollama l'accepte déjà. */
export function setup(lang: Lang, app: App, os: Os, t: Target | null, page: { origin: string; local: boolean }): SetupStep[] {
  return steps(lang, app, os, t ?? { name: lang === 'fr' ? 'votre modèle' : 'your model', repo: lang === 'fr' ? 'auteur/modele-GGUF' : 'author/model-GGUF', tag: 'Q4_K_M', file: '', size: '', parts: 1, vision: false }, page).filter((x) => t || !x.model)
    .map((x) => (t || app !== 'llamacpp' || !x.body.includes('-hf') ? x : { ...x, body: x.body.replace(/<p>.*?<\/p>/, `<p>${lang === 'fr' ? 'Remplacez le nom par celui de votre modèle, ou utilisez « -m » suivi du chemin de votre fichier .gguf. Laissez la fenêtre ouverte pendant les tests.' : 'Replace the name with your model’s, or use “-m” followed by the path of your .gguf file. Keep the window open during the tests.'}</p>`) }));
}
function steps(lang: Lang, app: App, os: Os, t: Target, page: { origin: string; local: boolean }): SetupStep[] {
  const fr = lang === 'fr', L = (a: string, b: string) => (fr ? nb(a) : b), box = (x: string) => copyBox({ lang }, x);
  const m = { ...t, size: esc(t.size) }, id = `${m.repo}${m.tag ? `:${m.tag}` : ''}`, url = `https://huggingface.co/${m.repo}`, name = esc(m.name);
  const term = os === 'windows' ? 'PowerShell' : L('le Terminal', 'the Terminal');
  const image = m.vision ? L(' Gardez aussi le petit fichier « mmproj » : sans lui, le modèle ne lit pas les images.', ' Keep the small “mmproj” file too: without it, the model cannot read images.') : '';

  if (app === 'lmstudio') return [
    { title: L('Installez LM Studio', 'Install LM Studio'),
      body: `<p>${L('Téléchargez l’application, installez-la comme n’importe quel logiciel, puis ouvrez-la.', 'Download the app, install it like any other software, then open it.')}${os === 'mac' ? L(' Il faut macOS 14 ou plus récent.', ' It needs macOS 14 or newer.') : ''}</p><p>${ext('https://lmstudio.ai/download', L('Télécharger LM Studio', 'Download LM Studio'), 'button')}</p>`,
      done: L('LM Studio s’ouvre et affiche sa fenêtre principale.', 'LM Studio opens and shows its main window.') },
    { model: true, title: L(`Téléchargez ${name}`, `Download ${name}`),
      body: `<p>${L(`Ouvrez l’onglet « Discover » (${os === 'mac' ? '⌘ + 2' : 'Ctrl + 2'}) et collez cette adresse dans la recherche :`, `Open the “Discover” tab (${os === 'mac' ? '⌘ + 2' : 'Ctrl + 2'}) and paste this address into the search:`)}</p>${box(url)}<p>${L(`Plusieurs versions sont proposées. Prenez celle-ci, ${m.size} :`, `Several versions are offered. Take this one, ${m.size}:`)}</p>${box(m.tag ?? m.file.replace(/\.gguf$/i, ''))}${m.parts > 1 || image ? `<p>${m.parts > 1 ? L(`Elle est découpée en ${m.parts} fichiers : il les faut tous.`, `It is split into ${m.parts} files: you need them all.`) : ''}${image}</p>` : ''}`,
      done: L('Le modèle apparaît dans l’onglet « My Models ».', 'The model appears in the “My Models” tab.'),
      stuck: L('Le téléchargement échoue souvent par manque de place : libérez du disque, puis relancez-le.', 'Downloads often fail for lack of space: free up some disk, then restart it.') },
    { title: L('Démarrez le serveur', 'Start the server'),
      body: `<p>${L('Le serveur est la porte par laquelle cette page parle au modèle. Il reste dans votre ordinateur. Ouvrez l’onglet « Developer », puis activez « Start server ».', 'The server is the door this page uses to talk to the model. It stays inside your computer. Open the “Developer” tab, then turn on “Start server”.')}</p>`,
      done: L('L’interrupteur est activé et l’adresse affichée se termine par 1234.', 'The switch is on and the address shown ends with 1234.') },
    { title: L('Autorisez cette page', 'Allow this page'),
      body: `<p>${L('Par défaut, l’application refuse les pages web. Dans « Server Settings », juste à côté, activez « Enable CORS ». Activez aussi « Just in Time Model Loading » : le modèle se chargera tout seul au premier test.', 'By default, the app refuses web pages. In “Server Settings”, right next to it, turn on “Enable CORS”. Also turn on “Just in Time Model Loading”: the model will load by itself on the first test.')}</p>`,
      done: L('Les deux options sont activées. Vous pourrez couper « Enable CORS » après les tests.', 'Both options are on. You can turn “Enable CORS” off after the tests.') },
  ];
  if (app === 'ollama') return [
    { title: L('Installez Ollama', 'Install Ollama'),
      body: os === 'linux' ? `<p>${L('Ouvrez le Terminal et collez cette ligne. C’est l’installation officielle.', 'Open the Terminal and paste this line. It is the official install.')}</p>${box('curl -fsSL https://ollama.com/install.sh | sh')}` : `<p>${L('Téléchargez l’application, installez-la, puis ouvrez-la une fois. Elle continue ensuite en arrière-plan.', 'Download the app, install it, then open it once. It then keeps running in the background.')}</p><p>${ext('https://ollama.com/download', L('Télécharger Ollama', 'Download Ollama'), 'button')}</p>`,
      done: `${L(`Dans ${term}, cette commande affiche un numéro de version :`, `In ${term}, this command shows a version number:`)} <code>ollama -v</code>` },
    ...(page.local ? [] : [{ title: L('Autorisez cette page', 'Allow this page'),
      body: `<p>${L('Par défaut, Ollama refuse les sites web. Cette commande autorise seulement celui-ci.', 'By default, Ollama refuses websites. This command allows only this one.')} ${os === 'linux' ? L('Lancez « sudo systemctl edit ollama » et ajoutez ces deux lignes :', 'Run “sudo systemctl edit ollama” and add these two lines:') : L(`Collez-la dans ${term} :`, `Paste it into ${term}:`)}</p>${box(originCommand(os, page.origin))}<p>${os === 'linux' ? L('Puis redémarrez Ollama :', 'Then restart Ollama:') : L('Puis quittez Ollama (icône près de l’horloge) et rouvrez-le.', 'Then quit Ollama (icon near the clock) and open it again.')}</p>${os === 'linux' ? box('sudo systemctl restart ollama') : ''}`,
      done: L('Ollama a redémarré. C’est à faire une seule fois.', 'Ollama has restarted. You only do this once.') }]),
    { model: true, title: L(`Téléchargez ${name}`, `Download ${name}`),
      body: `<p>${L(`Collez cette commande dans ${term}. Le téléchargement pèse ${m.size} et peut durer un moment.`, `Paste this command into ${term}. The download is ${m.size} and can take a while.`)}</p>${box(`ollama pull hf.co/${id}`)}`,
      done: `${L('Cette commande affiche le modèle dans la liste :', 'This command shows the model in the list:')} <code>ollama list</code>`,
      stuck: L('Si Ollama refuse ce modèle, essayez une autre version, ou LM Studio.', 'If Ollama refuses this model, try another version, or LM Studio.') },
  ];
  return [
    { title: L('Installez llama.cpp', 'Install llama.cpp'),
      body: `<p>${L(`Ouvrez ${term} et collez cette ligne. C’est l’installation officielle du moteur.`, `Open ${term} and paste this line. It is the engine’s official install.`)}</p>${box(install(os))}`,
      done: `${L('Dans une nouvelle fenêtre, cette commande répond :', 'In a new window, this command responds:')} <code>llama --help</code>` },
    { title: L(`Lancez ${name}`, `Start ${name}`),
      body: `<p>${L(`La première fois, la commande télécharge le modèle (${m.size}). Laissez la fenêtre ouverte pendant les tests.`, `The first time, the command downloads the model (${m.size}). Keep the window open during the tests.`)}</p>${box(`llama serve -hf ${id}`)}`,
      done: L('Le terminal indique que le serveur écoute sur le port 8080. Cette page n’a pas besoin d’autorisation.', 'The terminal says the server is listening on port 8080. This page needs no permission.'),
      stuck: L('Si le programme s’arrête avec « out of memory », choisissez une version plus légère à l’étape 1.', 'If the program stops with “out of memory”, choose a lighter version in step 1.') },
  ];
}
