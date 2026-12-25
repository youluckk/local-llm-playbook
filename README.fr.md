# Local LLM Playbook

**[English](README.md)** | **Français** · Guide complet étape par étape : **[PLAYBOOK.fr.md](PLAYBOOK.fr.md)** ([EN](PLAYBOOK.md))

**Testez, benchmarkez et explorez les modèles LLM locaux les plus récents et leurs fonctionnalités spéciales sur votre ordinateur — zéro cloud, zéro dépendance Python/Node, 100 % vérifiés SHA-256.**

Local LLM Playbook transforme n'importe quel PC Linux ou Mac (NVIDIA CUDA, Apple Silicon Metal, Vulkan ou CPU) en **Dashboard Web interactif + Radar Live + CLI SSH** conçu pour évaluer ce qui sort de plus intéressant : architectures hybrides Mamba-2/MoE, variantes abliterated *Heretic*, Micro-LoRAs activables à la volée, décodage spéculatif `MTP` / `ngram-mod` et quants dynamiques V3.1.

---

## Démarrage rapide (2 commandes)

```bash
git clone https://github.com/<your-org>/local-llm-playbook.git
cd local-llm-playbook
./start.sh
```

Ouvrez **`http://127.0.0.1:8090`** (ou, en **SSH**, l'**URL LAN / Tailscale** affichée automatiquement — `./start.sh` détecte SSH, écoute sur `0.0.0.0`, évite de lancer un navigateur terminal et quitte instantanément avec `Ctrl+C`, `Ctrl+D` ou `q` + Entrée).

> **Commandes SSH & dossiers de modèles existants :**
> ```bash
> ./start.sh                                      # Détecte SSH -> écoute 0.0.0.0 (LAN / Tailscale)
> ./start.sh --bg                                 # Démarre en arrière-plan (survit aux coupures SSH)
> ./start.sh stop                                 # Arrête proprement le dashboard & libère la VRAM
> python3 playbook.py folders add /chemin/models  # Lie un dossier .gguf existant (lecture seule, 0 copie)
> python3 playbook.py radar --org AtomicChat      # Affiche les derniers drops HF & comptes X en CLI
> ```

---

## Points forts

- **8 modèles phares récents (pas d'anciens modèles génériques)** : chaque modèle met en valeur une avancée concrète, accompagnée d'un **guide pédagogique en langage simple** directement cliquable dans le Dashboard (*MoE*, *Mamba-2*, *Heretic*, *Micro-LoRA*, *Drafter MTP*, *Quant Dynamique*, *Engram Offload*).
- **Onglet « Radar Live » intégré** : suit en direct les derniers drops GGUF/LoRA/drafters sur Hugging Face (`AtomicChat`, `ggml-org`, `unsloth`, `synthetic0x`, `bartowski`, `nvidia`), les discussions chaudes `r/LocalLLaMA` et une sélection des comptes **X / Twitter** les plus rapides (`@bebuu_ai`, `@itsawful911`, `@UnslothAI`, `@danielhanchen`, `@gggerganov`, `@ggmlorg`, `@MaximeLabonne`). Inspectez n'importe quel dépôt HF (badge de compatibilité pour votre PC) et importez en 1 clic avec audit **SHA-256 LFS + `verify_gguf.py`**.
- **Expérimentation directe des features en A/B** :
  - Comparez **Stock vs Micro-LoRA Uncensored** (8,6 Mo) côte à côte !
  - Mesurez le vrai gain du **Décodage Spéculatif** (`Off` vs `ngram-mod` 0 VRAM vs `Drafter MTP`).
  - **4 suites de benchmarks** : *Vitesse/VRAM/Thermique*, *Long-Contexte Needle-in-a-Haystack*, *Qualité Pratique (Python exécuté + logique + anti-hallucination)* et *Liberté / Refus* — plus vos prompts personnalisés.
- **Liaison propre de vos dossiers de modèles** : liez un ou plusieurs dossiers `.gguf` existants en lecture seule — les modèles, LoRAs et drafters correspondants sont reconnus automatiquement sans rien dupliquer ni risquer d'effacer vos fichiers originaux.
- **Zéro dépendance & sécurité `verify_gguf.py`** : Python 3 stdlib + HTML/CSS/JS natif. Chaque fichier `.gguf` passe par le contrôle SHA-256, l'audit Jinja2 anti-SSTI et la vérification de fin de tenseurs (0 octet caché).

---

## Documentation complète

Consultez **[PLAYBOOK.fr.md](PLAYBOOK.fr.md)** pour les explications simples de chaque technologie (*MoE*, *Mamba-2*, *Abliteration*, *Micro-LoRA*, *MTP*) et le guide complet d'évaluation.

## Licence

MIT — voir [LICENSE](LICENSE).
