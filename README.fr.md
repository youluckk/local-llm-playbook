# Local LLM Playbook

[English](README.md) | **Français**

**Le site : [playbook.galaadlab.com](https://playbook.galaadlab.com)**

Quelle IA pouvez-vous faire tourner chez vous, gratuitement et sans envoyer vos données ? Le site reconnaît votre carte graphique, propose les modèles qui conviennent à votre PC, et vous guide jusqu'à la première réponse.

L'accueil est un guide pas à pas. Les fiches de test s'adressent aux développeurs : objectif, stack, protocole, résultats et limites, avec un glossaire illustré.

![L'accueil : votre PC en carrés de mémoire, puis ce que vous pouvez faire avec](docs/accueil.webp)

## Ce qu'on a mesuré

Les modèles proposés suivent des classements publics et s'adaptent à votre PC, du portable sans carte graphique à la station de travail. Nos tests, faits sur un vrai PC (RTX 4070 SUPER, 12 Go de VRAM), servent de preuve, échecs compris.

<!-- tests:début (généré par scripts/check_content.py --write) -->
| Modèle | Taille | Débit | Moteur | Contexte validé | Verdict |
|---|---:|---:|---|---:|---|
| Nemotron Cascade-3 30B Heretic | 17,6 Go | 84,7 tokens/s | llama.cpp b13528 | 100 002 tokens | Usage ciblé |
| Qwen4 35B-A3B | 26,8 Go | 206,1 tokens/s | Strata v0.2.44 + DFlash2 | 91 892 tokens | Adopté |
| Muse Glimmer 1.5 30B | 10,4 Go | 38,8 tokens/s | llama.cpp b13528 | 46 830 tokens | Usage ciblé |
| Qwen3-VL 8B | 7,3 Go | 68,5 tokens/s | llama.cpp b13528 | 16 724 tokens | Usage ciblé |
| Laya | 0,4 Go | 48 ms par décision | llama.cpp b13528 (CPU, 8 threads) | sans objet | Usage ciblé |
| Gemma 4 12B | 6,5 Go | 58,4 tokens/s | llama.cpp b13528 | 56 210 tokens | Adopté |
| Gemma 4 26B | 13,4 Go | 117,5 tokens/s | llama.cpp b13528 | 28 094 tokens | Adopté |
| Cohere Transcribe 2 Nano | 0,5 Go | 3 min audio : 0,5 s | transcribe.cpp v0.6.0 (CUDA) | sans objet | Adopté |
| Nemotron 3.5 Decision 8B | 5,4 Go | 121 ms par décision | llama.cpp b13528 | sans objet | Adopté |
| Mistral 5 Nano | 31,7 Go | 79,0 tokens/s | Strata v0.2.48 | 70 462 tokens | Adopté |
| Qwen3.5 9B | 5,3 Go | 82,6 tokens/s | llama.cpp b13528 | non mesuré | Usage ciblé |
| Gemma 4 E4B | 4,6 Go | 114,6 tokens/s | llama.cpp b13528 | 91 884 tokens | Adopté |
<!-- tests:fin -->

Le débit dépend du moteur autant que du modèle : les lignes ne se comparent pas directement si le moteur change. Chaque chiffre vient d'un fichier publié dans [`content/raw`](content/raw), et un script vérifie qu'il correspond. Une seule machine : vos résultats seront différents.

## Le site

- **Choisir** : votre matériel est détecté dans le navigateur, sans rien envoyer. Vous choisissez un usage (discuter, coder, images, vidéo, voix, tri), comparez deux ou trois options, puis suivez les étapes pour Windows, Mac ou Linux.
- **Comprendre** : cinq notions de base illustrées, puis les plus avancées : offload, cache KV, décodage spéculatif.
- **Tester** : un parcours en quatre étapes. On choisit un modèle selon votre PC (ou n'importe quel GGUF de Hugging Face), on l'installe avec LM Studio, Ollama ou llama.cpp, puis la page mesure sa vitesse, l'effet de la température et de la quantification, et ce qu'il sait faire. Vos questions et ses réponses ne quittent pas votre machine.
- **Mesures** : nos mesures en graphes (benchmark de code, débit, énergie, contexte long, offload, sampling), toutes faites sur le PC décrit en haut de la page, avec la commande pour les refaire. Les scores publiés par d'autres sont à part.
- **Journal** : tous nos benchmarks et nos projets, comme un pipeline local de génération de sites. On les filtre par sujet, on les trie par débit, taille ou verdict, et chaque publication renvoie à celles qu'elle utilise.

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

### Sécurité

- **Accès.** Le lien contient une clé, renouvelée à chaque lancement. Sans elle, le labo refuse tout. Elle permet de le piloter : gardez-la pour vous. Pour une clé fixe, définissez `PLAYBOOK_TOKEN` (16 caractères minimum).
- **Réseau.** Lancé dans une session SSH, le labo s'ouvre au réseau local ; `./start.sh --local-only` l'en empêche. Le lien n'est pas chiffré.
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

## Licence

MIT, voir [LICENSE](LICENSE). Les modèles ont chacun leur propre licence. La police Archivo est sous licence OFL ([texte](web/fonts/LICENSE)).
