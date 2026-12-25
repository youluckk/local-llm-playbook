# Local LLM Playbook

**[English](README.md)** | **Français** · Guide complet étape par étape : **[PLAYBOOK.fr.md](PLAYBOOK.fr.md)** ([EN](PLAYBOOK.md))

**Testez, comparez et benchmarkez des modèles LLM locaux sur votre propre ordinateur en quelques minutes — zéro cloud, zéro dépendance Python/Node, modèles officiels 100 % vérifiés.**

Local LLM Playbook transforme n'importe quel PC Linux ou Mac (NVIDIA CUDA, Apple Silicon Metal, Vulkan ou CPU seul) en banc d'essai clé-en-main avec un **Dashboard Web interactif** et un **CLI headless** pour le terminal/SSH.

---

## Démarrage rapide (2 commandes)

```bash
git clone https://github.com/<your-org>/local-llm-playbook.git
cd local-llm-playbook
./start.sh
```

Ouvrez **`http://127.0.0.1:8090`** (ou, en **SSH**, l'**URL LAN / Tailscale** affichée au démarrage — `./start.sh` détecte automatiquement SSH, évite d'ouvrir un navigateur terminal, écoute sur `0.0.0.0` et affiche aussi la commande de tunnel `ssh -L 8090:127.0.0.1:8090 ...`).

> **Options SSH & accès distant :**
> ```bash
> ./start.sh                    # Détecte SSH -> écoute sur 0.0.0.0 (quitter avec Ctrl+C, Ctrl+D ou 'q' + Entrée)
> ./start.sh --bg               # Démarre en arrière-plan (survit à la coupure SSH)
> ./start.sh stop               # Arrête proprement le dashboard et libère la VRAM GPU
> ./start.sh --local-only       # Force 127.0.0.1 même en SSH (avec ssh -L 8090:127.0.0.1:8090)
> ```

Suivez les 4 étapes dans le Dashboard :

1. **Matériel & Moteur** — Détecte automatiquement votre GPU/Metal/CPU, calcule votre palier matériel et installe en un clic la release officielle `ggml-org/llama.cpp` adaptée à votre machine.
2. **Modèles Vérifiés** — Affiche un catalogue **100 % vérifié d'éditeurs officiels** filtré pour votre mémoire. Téléchargement 1-clic avec audit de sécurité `verify_gguf.py` automatique.
3. **Tester & Benchmarker** — Lancez des benchmarks guidés (*Rapide ~2 min*, *Standard ~5 min*, *Complet ~15 min*), ajoutez vos propres prompts ou comparez **Modèle A vs Modèle B** côte-à-côte avec télémétrie `tok/s` en direct.
4. **Résultats & Verdict** — Consultez les graphiques de débit et long-contexte, lisez le verdict personnalisé pour votre PC, comparez-vous aux machines de référence et exportez un rapport **Markdown / HTML / JSON**.

> **Vous préférez le terminal ou SSH ?** Tout est aussi pilotable en ligne de commande :
> ```bash
> python3 playbook.py doctor                    # Diagnostic matériel & palier
> python3 playbook.py setup                     # Installe llama.cpp officiel
> python3 playbook.py download qwen3-4b         # Télécharge + vérifie SHA-256
> python3 playbook.py bench qwen3-4b --preset quick
> python3 playbook.py chat qwen3-4b             # Chat terminal streaming live
> python3 playbook.py report --format md --lang fr
> ```

---

## Points clés

- **Zéro dépendance externe** : Backend Python 3 stdlib pur + Dashboard HTML/CSS/JS autonome. Aucun `pip install`, aucun `npm`, aucun Docker, aucun CDN.
- **Multi-OS & protection anti-OOM** : Supporte **Linux** (NVIDIA CUDA 12.8/13.5, Vulkan, CPU) et **macOS** (Apple Silicon Metal + fallback Homebrew). Calcule automatiquement des fenêtres de contexte sûres, la quantification du cache KV (`q8_0`/`q4_0`) et le cache MoE GPU+RAM (`--fit on --moe-cache-fit`).
- **Catalogue officiel 100 % vérifié** : Uniquement des éditeurs officiels (**Qwen**, **Mistral AI**, **Google via `ggml-org`**, **NVIDIA**), épinglés à un commit Hugging Face et un hash SHA-256 exacts.
- **Audit de sécurité GGUF intégré (`verify_gguf.py`)** : Vérifie le SHA-256 exact, scanne `tokenizer.chat_template` contre les injections Jinja2 SSTI / commandes shell et contrôle l'absence d'octets cachés après le dernier tenseur. Tout fichier modifié est bloqué automatiquement.
- **3 suites de benchmarks pratiques + prompts personnalisés** :
  1. **Vitesse, Mémoire & Thermique** : temps de chargement, prefill `tok/s`, génération `tok/s`, latence TTFT, pic VRAM/RAM, température (°C), puissance (W).
  2. **Long-Contexte & Needle-in-a-Haystack** : balayage progressif de 4K jusqu'à la limite sûre du PC, courbe de débit et rappel exact sans crash OOM.
  3. **Qualité Pratique** : exercices de code Python exécutés automatiquement en sandbox isolée, logique/maths et synthèse sourcée anti-hallucination — plus vos propres prompts.
- **Chat Sandbox & Comparateur A/B mono-GPU** : Testez en streaming ou comparez deux modèles (ou deux réglages) côte-à-côte avec bascule GPU transparente et libération automatique de la VRAM.
- **Bilingue EN / FR** : Bouton de langue instantané dans le Dashboard et documentation complète dans les deux langues.

---

## Documentation complète

Consultez **[PLAYBOOK.fr.md](PLAYBOOK.fr.md)** pour le guide détaillé : comment choisir un modèle selon votre carte graphique ou Mac, comment interpréter les métriques (`tok/s`, TTFT, cache KV, MoE), et comment partager vos résultats.

---

## Licence

MIT — voir [LICENSE](LICENSE).
