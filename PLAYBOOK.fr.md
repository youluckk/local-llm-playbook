# Le Playbook LLM Local Bleeding-Edge

**[English](PLAYBOOK.md)** | **Français**

Ce guide explique simplement les technologies modernes des modèles locaux récents et comment les tester, les comparer et les benchmarker en sécurité sur votre propre PC.

---

## Guide simple des fonctionnalités spéciales

Pourquoi les modèles récents tournent-ils beaucoup plus vite et tiennent-ils dans beaucoup moins de VRAM qu'avant ? Voici les 7 innovations clés que vous pouvez expérimenter directement dans le Playbook :

1. **Mixture-of-Experts (`MoE`, ex. `30B-A3B`, `26B-A4B`)** : au lieu d'activer 30 milliards de paramètres à chaque mot, le modèle ne réveille que ~3–4 milliards d'experts spécialisés. On obtient l'intelligence d'un gros modèle à la vitesse d'un petit — et `--moe-cache-fit` dans `llama.cpp` garde les experts chauds en VRAM GPU tout en utilisant la RAM système pour le reste.
2. **Hybride Mamba-2 / SSM (`Nemotron Cascade-3`, `Nemotron 3 Nano`)** : sur un Transformer classique, la mémoire explose quand le texte s'allonge. Un hybride Mamba-2 remplace la majorité des couches d'attention par des couches linéaires (ex. seulement 6 couches d'attention sur 52 !), permettant d'atteindre **64K–128K de contexte** avec un cache KV minuscule.
3. **Abliteration / Heretic (`Nemotron Cascade-3 Heretic`)** : supprime chirurgicalement les faux refus directement dans les poids du modèle. Les prompts techniques (lab CTF, cybersécurité, locksport, fiction sombre) reçoivent des réponses directes sans moralisation et avec **0 % de pénalité de vitesse**.
4. **Micro-LoRA activable (`Muse Glimmer 1.5 + LoRA 8,6 Mo`)** : un tout petit patch appliqué au chargement sur le modèle de base. Activez-le ou coupez-le dans le **Comparateur A/B** ou le **Test Liberté/Refus** pour voir l'avant/après sans télécharger un deuxième fichier de 10 Go.
5. **Décodage spéculatif 0-VRAM (`ngram-mod`)** : prédit les motifs répétés du contexte et vérifie plusieurs tokens en une passe GPU — généralement **+6 % à +12 % de vitesse gratuite en code**, **0 Mo de VRAM en plus** et sortie strictement identique.
6. **Drafters spéculatifs MTP (`Gemma 4 E2B / 26B`, `Qwen 3.5 4B`)** : associe au modèle un mini-compagnon (56–416 Mo) qui devine plusieurs tokens d'avance vérifiés en parallèle — un vrai accélérateur mesurable sur votre carte.
7. **Quantification Dynamique / Pareto (`UD-IQ3_XXS`, `IQ4_NL_L`) & Offload Engram** : protège les couches critiques en haute précision (`Q8_0`) tout en compressant les experts en 3–4 bits, et déporte les énormes tables d'embeddings en RAM pour faire tenir des 30B–35B sur un GPU 12 Go.

---

## Parcours recommandé en 4 étapes

1. **Étape 1 — Matériel & Moteur** : lancez `./start.sh` (détecte SSH et écoute automatiquement sur `0.0.0.0` pour l'accès LAN/Tailscale). Installez `llama.cpp` en 1 clic si nécessaire.
2. **Étape 2 — Modèles & Dossiers liés** :
   - Vous avez déjà des `.gguf` sur votre disque ? Indiquez le chemin dans **Dossiers de modèles** (ou `python3 playbook.py folders add /chemin/models`) pour les lier en lecture seule sans duplication.
   - Sinon téléchargez 1 ou 2 modèles phares adaptés à votre palier (audit `verify_gguf.py` automatique).
3. **Radar Live — Suivre les nouveautés** : explorez les derniers drops `AtomicChat`, `ggml-org`, `unsloth`, `synthetic0x`, `bartowski` et `nvidia`, vérifiez si un fichier tient sur votre PC avant de le télécharger, et accédez aux comptes **X / Twitter** de veille sélectionnés.
4. **Étapes 3 & 4 — Benchmarker, comparer en A/B & exporter** :
   - Testez **Stock vs +LoRA** avec les suites *Liberté/Refus* + *Qualité Pratique* pour vérifier que l'intelligence reste intacte.
   - Testez **Spéculatif Off vs `ngram-mod` / `Drafter MTP`** pour mesurer le vrai gain `tok/s`.
   - Exportez votre rapport comparatif en **Markdown**, **HTML autonome** ou **JSON**.
