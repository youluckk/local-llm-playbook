# Le Playbook d'Évaluation de Modèles LLM Locaux

**[English](PLAYBOOK.md)** | **Français**

Ce playbook vous guide étape par étape pour tester, comparer et benchmarker des modèles d'IA locaux sur votre propre ordinateur de manière simple, fiable et sécurisée — que vous soyez sur un portable sans GPU, une station NVIDIA 8–24 Go ou un Mac Apple Silicon.

---

## Étape 1 — Comprendre son palier matériel

Les performances d'un LLM local dépendent avant tout de deux facteurs : la **capacité mémoire** (ce qui tient en VRAM/RAM) et la **bande passante mémoire** (vitesse de génération en `tok/s`) :

| Palier matériel | Machines typiques | Modèles recommandés pour démarrer | Attentes réalistes |
|---|---|---|---|
| **CPU / Entrée** | Portables CPU (16 Go RAM) ou GPU 4–6 Go | `qwen3-1.7b`, `ministral-3-3b`, `qwen3-4b`, `nemotron-3-nano-4b` | 8–25 tok/s sur CPU, 40–100+ tok/s sur petit GPU |
| **GPU 8 Go** | RTX 3060 / 4060 8 Go, Mac 8–12 Go | `qwen3-4b`, `gemma-3-4b`, `qwen3-8b`, `ministral-3-8b` | 40–90 tok/s, contexte sûr 8K–16K |
| **Intermédiaire (12–16 Go)** | RTX 3060 12 Go, RTX 4070 / 4070 SUPER 12 Go, RTX 4060 Ti 16 Go, Mac 16–24 Go | `qwen3-8b`, `gemma-3-12b`, `ministral-3-14b`, `qwen3-14b`, + MoE hybrides (`gemma-4-26b-a4b`, `nemotron-3.5-30b-a3b`) | 45–100+ tok/s, contexte 16K–64K+ (jusqu'à 100K+ sur hybride Mamba/MoE) |
| **Haut de gamme (24 Go+)** | RTX 3090 / 4090 / 5090, Mac Apple Silicon 32–128 Go | `qwen3-coder-30b-a3b`, `nemotron-3.5-30b-a3b`, `gemma-4-26b-a4b`, `gemma-3-27b` | 60–150+ tok/s, contexte vérifié 32K–128K |

Lancez `python3 playbook.py doctor` ou ouvrez l'**Étape 1** du Dashboard (`./start.sh`) pour détecter automatiquement votre palier exact.

---

## Étape 2 — Choisir & vérifier ses modèles en sécurité

N'exécutez jamais un fichier `.gguf` non vérifié trouvé sur internet. Des fichiers piégés peuvent dissimuler un payload après les tenseurs ou exploiter une faille Jinja2 SSTI dans `tokenizer.chat_template`.

Local LLM Playbook sécurise tout par défaut :
1. **Catalogue d'éditeurs officiels uniquement** : chaque modèle de l'Étape 2 provient de **Qwen**, **Mistral AI**, **NVIDIA** ou **`ggml-org`** (l'organisation officielle `llama.cpp`), épinglé à un commit précis.
2. **Contrôle automatique `verify_gguf.py`** : après chaque téléchargement (et avant de charger tout `.gguf` local déposé dans `models/`), l'auditeur vérifie :
   - Le hash **SHA-256** exact
   - La structure binaire GGUF v2/v3
   - L'absence de motifs SSTI, d'appels shell, d'URLs ou de blobs suspects dans `tokenizer.chat_template`
   - Exactement **0 octet caché** après le dernier tenseur

Vous pouvez aussi auditer manuellement un fichier :
```bash
python3 verify_gguf.py models/mon_modele.gguf --show-template
```

---

## Étape 3 — Bien conduire ses benchmarks

Pour obtenir des mesures propres et comparables :
1. **Fermez les autres tâches GPU lourdes** (jeux, navigateurs WebGL, autres serveurs LLM comme Ollama). L'Étape 1 vous avertit si la VRAM est déjà occupée.
2. **Commencez par un test Rapide (~2 min)** sur un modèle léger (`qwen3-1.7b` ou `qwen3-4b`) pour valider votre moteur.
3. **Comparez 2 à 3 modèles de votre palier** en mode *Standard (~5 min)* ou *Complet (~12–15 min)*.
4. **Ajoutez vos propres prompts métiers** (refactoring SQL/Python, rédaction FR, extraction JSON) avec vérification de texte attendu.
5. **Utilisez le Comparateur A/B** pour voir deux modèles (ou mode Réflexion ON vs OFF) répondre côte-à-côte au même prompt.

---

## Étape 4 — Interpréter vos résultats

- **Débit de génération (`tok/s`)** :
  - `< 10 tok/s` : plus lent que la lecture ; privilégiez un modèle plus compact ou une architecture MoE.
  - `15–30 tok/s` : vitesse de lecture fluide et agréable.
  - `50–100+ tok/s` : quasi instantané — idéal pour les outils de code agentiques.
- **Vitesse de Prefill (`tok/s`) & TTFT** : mesure le temps nécessaire pour absorber un long fichier avant le premier mot généré.
- **Courbe Long-Contexte & Needle-in-a-Haystack** : vérifie jusqu'à quel contexte le modèle reste stable (sans OOM) et retrouve une clé exacte enfouie à 50 % du document.
- **Qualité pratique** : les exercices Python sont **réellement exécutés** dans un sous-processus isolé contre des tests unitaires déterministes.
- **Export partageable** : exportez vos résultats en **Markdown**, **HTML autonome** ou **JSON** depuis l'Étape 4 ou via `python3 playbook.py report --lang fr`.
