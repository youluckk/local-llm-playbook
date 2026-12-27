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
<!-- tests:fin -->

La vitesse dépend du moteur autant que du modèle : les lignes ne se comparent pas directement si le moteur change. Chaque chiffre vient d'un fichier publié dans [`content/raw`](content/raw), et un script vérifie qu'il correspond. Une seule machine, souvent une seule mesure : vos résultats seront différents.

## Le site

- **Choisir** : votre matériel est détecté dans le navigateur, sans rien envoyer. Vous choisissez un usage (discuter, coder, images, vidéo, voix, tri), comparez deux ou trois options, puis suivez les étapes pour Windows, Mac ou Linux.
- **Veille** : ce qu'on a repéré, testé ou écarté, et les sources qu'on suit.
- **Comprendre** : cinq idées dessinées, puis les notions plus avancées.
- **Tester** : la page se connecte au modèle qui tourne chez vous (LM Studio, Ollama ou llama.cpp), mesure sa vitesse et vérifie ce qu'il sait faire. Rien ne quitte votre machine.
- **Mesures** : nos expériences en graphes simples (vitesse, électricité, compression, écart avec les modèles en ligne), chacune avec la commande pour la refaire.

Pour le lancer chez vous (Node 22.23 ou plus récent) :

```bash
npm --prefix site ci
npm --prefix site run dev     # http://localhost:4321/local-llm-playbook/
```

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

`python3 scripts/veille.py --days 7` liste ce qui est sorti cette semaine. Avec Claude Code, `/veille` et `/nouveau-test` guident ces deux étapes.

## Licence

MIT, voir [LICENSE](LICENSE). Les modèles ont chacun leur propre licence. La police Archivo est sous licence OFL ([texte](web/fonts/LICENSE)).
