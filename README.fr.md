# Local LLM Playbook

[English](README.md) | **Français**

Quelle IA pouvez-vous faire tourner chez vous, gratuitement et sans envoyer vos données ? Le site reconnaît votre carte graphique, propose les modèles qui conviennent à votre PC, et vous guide jusqu'à la première réponse.

Pas besoin de s'y connaître : chaque terme est expliqué, avec des dessins.

![L'accueil : votre PC en carrés de mémoire, puis ce que vous pouvez faire avec](docs/accueil.webp)

## Ce qu'on a mesuré

Nos conseils s'appuient sur des tests faits sur un vrai PC (RTX 4070 SUPER, 12 Go de VRAM), échecs compris.

<!-- tests:début (généré par scripts/check_content.py --write) -->
| Modèle | Taille | Vitesse | Moteur | Plus long texte relu | Avis |
|---|---:|---:|---|---:|---|
| Nemotron Cascade-3 30B Heretic | 17,6 Go | 84,7 tokens/s | llama.cpp b13528 | 100 002 tokens | On le garde |
| Qwen4 35B-A3B | 26,8 Go | 146,8 tokens/s | Betelgeuse v0.10.0 + DFlash2 | 30 486 tokens | On le garde |
| Muse Glimmer 1.5 30B | 10,4 Go | 38,8 tokens/s | llama.cpp b13528 | 46 830 tokens | Pour un usage précis |
| Qwen3-VL 8B | 7,3 Go | 68,5 tokens/s | llama.cpp b13528 | 16 724 tokens | Pour un usage précis |
| Laya | 0,4 Go | 48 ms par tri | llama.cpp b13528 (CPU, 8 threads) | sans objet | Pour un usage précis |
| Gemma 4 12B | 6,5 Go | 58,4 tokens/s | llama.cpp b13528 | 56 210 tokens | On le garde |
| Gemma 4 26B | 13,4 Go | 117,5 tokens/s | llama.cpp b13528 | 28 094 tokens | On le garde |
| Cohere Transcribe 2 Nano | 0,5 Go | 3 min audio : 0,5 s | transcribe.cpp v0.6.0 (CUDA) | sans objet | On le garde |
<!-- tests:fin -->

La vitesse dépend du moteur autant que du modèle : les lignes ne se comparent pas directement si le moteur change. Chaque chiffre vient d'un fichier publié dans [`content/raw`](content/raw), et un script vérifie qu'il correspond. Une seule machine, souvent une seule mesure : vos résultats seront différents.

## Le site

- **Choisir** : votre matériel est détecté dans le navigateur, sans rien envoyer. Vous choisissez un usage (discuter, coder, images, vidéo, voix, tri), comparez deux ou trois options, puis suivez les étapes pour Windows, Mac ou Linux.
- **Veille** : le journal de l'IA locale. Nouveaux modèles, techniques pour aller plus vite et outils, résumés simplement et relus avant publication.
- **Comprendre** : cinq idées dessinées, puis les notions plus avancées.
- **Tester** : un parcours en quatre étapes. On choisit un modèle selon votre PC (ou n'importe quel GGUF de Hugging Face), on l'installe avec LM Studio, Ollama ou llama.cpp, puis la page mesure sa vitesse, l'effet de la température et de la quantisation, et ce qu'il sait faire. Vos questions et ses réponses ne quittent pas votre machine.
- **Mesures** : nos mesures en graphes (vitesse, électricité, longs documents, réglages), toutes faites sur le PC décrit en haut de la page, avec la commande pour les refaire. Les scores publiés par d'autres sont à part.

Pour le lancer chez vous (Node 22.23 ou plus récent) :

```bash
npm --prefix site ci
npm --prefix site run dev     # http://localhost:4321/local-llm-playbook/
```

Pour le mettre sur votre domaine, construisez-le avec votre adresse, puis copiez le dossier `site/dist/` sur votre serveur. Ce sont des fichiers statiques : n'importe quel serveur web convient.

```bash
SITE_URL=https://exemple.org SITE_BASE=/ npm --prefix site run build
rsync -av site/dist/ utilisateur@serveur:/chemin/du/site/
```

Le site doit être servi en HTTPS : sans lui, les navigateurs bloquent la page Tester.

## Le labo

Le labo est un tableau de bord qui tourne sur votre PC, sous Linux ou macOS. Il repère votre matériel, télécharge un modèle, permet de discuter avec et refait nos mesures. Il demande seulement Python 3.10 ou plus récent.

```bash
git clone https://github.com/youluckk/local-llm-playbook.git
cd local-llm-playbook
./start.sh
```

Ouvrez le lien affiché dans le terminal, puis installez le moteur ([llama.cpp](https://github.com/ggml-org/llama.cpp)) quand le labo le propose.

![Le labo : les modèles prêts à l'emploi et ceux à télécharger, classés selon le PC](docs/labo.webp)

Vous avez déjà des modèles GGUF ? Liez leur dossier : le labo les lit sans les copier ni les modifier.

```bash
python3 playbook.py folders add /chemin/vers/modeles
```

### Depuis une autre machine

Lancé dans une session SSH, le labo s'ouvre au réseau local et à Tailscale, et affiche les liens à utiliser.

```bash
./start.sh --bg               # reste actif après la déconnexion
./start.sh stop               # arrête le labo et libère la mémoire
./start.sh --local-only       # ferme l'accès réseau, même en SSH
```

### Sécurité

- **Accès.** Le lien contient une clé, renouvelée à chaque lancement. Sans elle, le labo refuse tout. Elle permet de le piloter : gardez-la pour vous. Pour une clé fixe, définissez `PLAYBOOK_TOKEN` (16 caractères minimum).
- **Réseau.** Le lien n'est pas chiffré. Hors de chez vous, passez par Tailscale ou un tunnel SSH.
- **Fichiers.** Avant de lancer un modèle, `verify_gguf.py` cherche des motifs suspects et des données cachées. Il compare aussi l'empreinte du fichier à celle publiée, quand elle est connue. Cela écarte des pièges connus, sans garantir qu'un fichier est sûr.
- **Code généré.** Un des exercices exécute du Python écrit par le modèle. Il tourne dans une boîte isolée ([bubblewrap](https://github.com/containers/bubblewrap), Linux seulement), sans accès à vos fichiers ni au réseau. Sans elle, l'exercice est ignoré.

### En ligne de commande

```bash
python3 playbook.py models                               # modèles adaptés à votre PC
python3 playbook.py download gemma-4-e2b                 # télécharger et vérifier
python3 playbook.py chat gemma-4-e2b                     # discuter dans le terminal
python3 playbook.py bench gemma-4-e2b --preset quick     # mesurer
python3 playbook.py results                              # lister vos mesures
python3 playbook.py experiment energy gemma-4-e2b        # vitesse et consommation
```

## Contribuer

Une mesure devient un brouillon de fiche, à relire puis à publier :

```bash
python3 playbook.py publish <mesure> --slug mon-modele
```

Les règles sont dans [CLAUDE.md](CLAUDE.md) : aucun chiffre sans source, le moteur toujours cité, français et anglais ensemble. Avant de proposer un changement :

```bash
python3 scripts/check_content.py
python3 -m unittest discover tests
npm --prefix site run check && npm --prefix site test && npm --prefix site run build
```

## Tenir le journal de la Veille

```bash
export OPENROUTER_API_KEY=...                  # clé gratuite : https://openrouter.ai/settings/keys
python3 scripts/veille.py collect              # lit les sources, trie, résume en français et en anglais
python3 scripts/veille.py review               # vous publiez, modifiez ou écartez chaque entrée
python3 scripts/veille.py add <url> --note "ce que dit le lien"   # un lien vu sur X, Threads ou Instagram
```

Rien ne paraît sans votre accord. Les modèles gratuits d'OpenRouter sont limités à 50 requêtes par jour ; une collecte en demande environ une pour 8 entrées. Pour utiliser un modèle de votre PC à la place :

```bash
VEILLE_API=http://127.0.0.1:11434/v1 VEILLE_MODEL=qwen3.5:9b VEILLE_LOT=3 python3 scripts/veille.py collect
```

X, Threads, Instagram et Reddit bloquent la lecture automatique. Avec Claude Code, `/veille` et `/nouveau-test` guident ces étapes.

### Valider depuis Discord

Le bot envoie chaque nouvelle dans un salon privé. Vous répondez par une réaction : ✅ publier, ⭐ publier à la une, ❌ écarter. Seules vos réactions comptent.

1. Sur le [portail développeur](https://discord.com/developers/applications), créez une application. Dans « Bot », générez un jeton et copiez-le.
2. Invitez le bot sur votre serveur en remplaçant `ID` par l'identifiant de l'application : `https://discord.com/oauth2/authorize?client_id=ID&scope=bot&permissions=85056`. Il pourra voir les salons, écrire, intégrer des liens, réagir et lire l'historique, rien d'autre.
3. Créez un salon privé et ajoutez-y le bot.
4. Dans Discord, activez Paramètres, Avancés, « Mode développeur ». Un clic droit sur le salon, puis sur votre nom, permet de copier leur identifiant.
5. Écrivez le tout dans `results/veille/.env`, que git ignore, puis réservez-vous sa lecture avec `chmod 600 results/veille/.env` :

```bash
OPENROUTER_API_KEY=...
DISCORD_BOT_TOKEN=...
DISCORD_CHANNEL_ID=...
DISCORD_USER_ID=...
```

`python3 scripts/veille.py discord` envoie les brouillons et relit vos réponses, puis s'arrête. Pour que tout se fasse seul, ajoutez ces lignes avec `crontab -e` sur la machine qui garde le repo :

```cron
0 7 * * *    cd /chemin/du/repo && python3 scripts/veille.py collect --days 2
*/5 * * * *  cd /chemin/du/repo && python3 scripts/veille.py discord --puis "SITE_URL=https://exemple.org SITE_BASE=/ npm --prefix site run build"
```

`--puis` ne lance sa commande qu'après une publication, et recommence au passage suivant si elle échoue. Ajoutez-y `&& rsync ...` si le site est servi par une autre machine. Pour corriger un texte, utilisez `review`, option `m` : la version modifiée repart sur Discord et demande un nouvel accord.

## Licence

MIT, voir [LICENSE](LICENSE). Les modèles ont chacun leur propre licence. La police Archivo est sous licence OFL ([texte](web/fonts/LICENSE)).
