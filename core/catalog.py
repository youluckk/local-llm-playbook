"""Bleeding-edge special-feature verified GGUF catalog, plain-language feature glossary, and multi-folder model discovery."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import verify_gguf
from core.hardware import compute_safe_launch_plan

# Plain-language glossary explaining modern LLM architectural & quantization features (EN & FR)
FEATURE_GLOSSARY: dict[str, dict[str, str]] = {
    "moe": {
        "icon": "🧠",
        "color": "sky",
        "name_en": "Mixture-of-Experts (MoE)",
        "name_fr": "Mixture-of-Experts (MoE)",
        "short_en": "Big brain, small active compute",
        "short_fr": "Gros cerveau, petit calcul actif",
        "analogy_en": "Like a hospital with 128 specialist doctors where only the 3–4 right doctors walk into the room for each question.",
        "analogy_fr": "Comme un hôpital de 128 spécialistes où seuls les 3 ou 4 bons médecins entrent dans la salle pour chaque question.",
        "explain_en": "Instead of running all 30B parameters for every word, MoE wakes up only ~3–4B specialist parameters per token. You get large-model intelligence at small-model speed, and it still runs fast even when extra experts sit in system RAM.",
        "explain_fr": "Au lieu d'activer 30 milliards de paramètres à chaque mot, un MoE n'active que ~3–4B d'experts spécialisés par token. Résultat : l'intelligence d'un gros modèle à la vitesse d'un petit, même quand une partie reste en RAM.",
        "try_en": "Run a Speed Benchmark on an MoE model (like Nemotron Cascade-3 or Gemma 4 26B) and compare its tok/s to a dense 30B model!",
        "try_fr": "Lancez un benchmark Vitesse sur un MoE (Nemotron Cascade-3 ou Gemma 4 26B) et comparez ses tok/s à un 30B dense !",
    },
    "hybrid_mamba": {
        "icon": "🌊",
        "color": "sky",
        "name_en": "Hybrid Mamba-2 (SSM)",
        "name_fr": "Hybride Mamba-2 (SSM)",
        "short_en": "Tiny memory at huge context",
        "short_fr": "Mémoire minuscule sur longs textes",
        "analogy_en": "Instead of re-reading every single page from page 1 before writing each new word, it keeps a compact running summary in its head.",
        "analogy_fr": "Au lieu de relire toutes les pages depuis la page 1 avant d'écrire chaque mot, le modèle tient un résumé compact en temps réel.",
        "explain_en": "Replaces most traditional Attention layers with linear Mamba-2 state-space layers. VRAM barely grows even on huge prompts (64K–128K tokens), preventing out-of-memory crashes and keeping speed high on long files.",
        "explain_fr": "Remplace la majorité des couches d'Attention par des couches Mamba-2 linéaires. La VRAM n'explose pas sur les très longs textes (64K–128K tokens), évitant les crashs OOM tout en restant rapide.",
        "try_en": "Try the Long-Context Memory mission to watch VRAM stay almost flat while context climbs!",
        "try_fr": "Lancez la mission Mémoire Long-Contexte pour voir la VRAM rester quasi plate quand le texte grandit !",
    },
    "abliterated": {
        "icon": "🔓",
        "color": "rose",
        "name_en": "Abliterated / Heretic",
        "name_fr": "Abliterated / Heretic",
        "short_en": "Zero false refusals, 0% slowdown",
        "short_fr": "Zéro faux refus, 0 % de ralentissement",
        "analogy_en": "Like removing an over-sensitive car alarm that goes off when a leaf lands on the hood — the engine drives at the exact same speed.",
        "analogy_fr": "Comme retirer une alarme trop sensible qui sonne au moindre coup de vent — le moteur garde exactement la même puissance et vitesse.",
        "explain_en": "Refusal directions are surgically removed directly inside the model weights ('baked-in'). It answers dual-use security/CTF, locksport, or gritty creative fiction directly without moralizing and with zero speed penalty.",
        "explain_fr": "Les directions de refus sont retirées chirurgicalement directement dans les poids. Le modèle répond directement sur les sujets CTF/cybersécurité, fiction sombre ou techniques sans fausse censure ni ralentissement.",
        "try_en": "Run the Freedom / Refusal experiment to see 0/4 false refusals while keeping full coding accuracy.",
        "try_fr": "Lancez l'expérience Liberté / Refus pour observer 0/4 faux refus tout en gardant intacte la qualité en code.",
    },
    "micro_lora": {
        "icon": "🧩",
        "color": "rose",
        "name_en": "Toggleable Micro-LoRA",
        "name_fr": "Micro-LoRA activable",
        "short_en": "8.6 MB live personality switch",
        "short_fr": "Patch 8,6 Mo activable à la volée",
        "analogy_en": "Like clip-on sunglasses for your regular glasses: instead of buying a whole second 10 GB model, you snap on an 8.6 MB lens whenever you want.",
        "analogy_fr": "Comme des verres clipsables sur vos lunettes : au lieu de télécharger un deuxième modèle de 10 Go, vous clipsez un patch de 8,6 Mo quand vous voulez.",
        "explain_en": "A tiny adapter patch layered on top of a base model at runtime. Toggle it ON or OFF to A/B test Stock vs Uncensored behavior side-by-side in seconds.",
        "explain_fr": "Un minuscule patch chargé par-dessus le modèle de base au lancement. Activez-le ou coupez-le pour comparer Stock vs Uncensored côte à côte en quelques secondes.",
        "try_en": "Launch the 1-click 'Stock vs Micro-LoRA' A/B experiment in Step 3!",
        "try_fr": "Lancez l'expérience A/B en 1 clic « Stock vs Micro-LoRA » à l'Étape 3 !",
    },
    "speculative_ngram": {
        "icon": "⚡",
        "color": "amber",
        "name_en": "Zero-VRAM Speculative (ngram)",
        "name_fr": "Spéculatif 0-VRAM (ngram)",
        "short_en": "+6–12% free coding boost",
        "short_fr": "+6–12 % de vitesse gratuite en code",
        "analogy_en": "Like smart autocomplete that spots variable names you already wrote and fills several words at once while the model double-checks them in one glance.",
        "analogy_fr": "Comme une auto-complétion intelligente qui repère les noms déjà écrits et propose plusieurs mots vérifiés en un seul coup d'œil GPU.",
        "explain_en": "Predicts repeated code and text patterns from context and verifies multiple tokens in a single GPU pass. Uses zero extra VRAM and produces 100% mathematically identical output.",
        "explain_fr": "Prédit les motifs répétés du contexte et vérifie plusieurs tokens en une passe GPU. Zéro VRAM supplémentaire et sortie 100 % identique.",
        "try_en": "Run the 1-click 'Speculative Speedup' A/B test on a coding prompt to see the free tok/s jump!",
        "try_fr": "Lancez le test A/B « Accélération Spéculative » sur un prompt de code pour mesurer le gain gratuit !",
    },
    "speculative_mtp": {
        "icon": "🚀",
        "color": "amber",
        "name_en": "MTP Speculative Drafter",
        "name_fr": "Drafter spéculatif MTP",
        "short_en": "Mini-assistant guesses tokens ahead",
        "short_fr": "Mini-modèle qui devine plusieurs mots d'avance",
        "analogy_en": "Like a junior assistant quickly sketching the next 4 words so the senior expert can approve all 4 at once instead of writing word by word.",
        "analogy_fr": "Comme un assistant junior qui griffonne 4 mots d'avance pour que l'expert les valide tous d'un seul coup au lieu d'écrire mot par mot.",
        "explain_en": "Pairs the main model with a tiny companion drafter (56–416 MB) that predicts tokens ahead for parallel verification — delivering noticeably higher tok/s with zero quality loss.",
        "explain_fr": "Associe au modèle principal un mini-compagnon (56–416 Mo) qui prédit plusieurs tokens d'avance vérifiés en parallèle — un vrai gain de débit sans aucune perte de qualité.",
        "try_en": "Download the tiny MTP addon on Gemma 4 E2B or Qwen 3.5 4B, then run the Speculative A/B experiment!",
        "try_fr": "Téléchargez le mini-addon MTP sur Gemma 4 E2B ou Qwen 3.5 4B, puis lancez l'expérience A/B Spéculative !",
    },
    "dynamic_quant": {
        "icon": "💎",
        "color": "emerald",
        "name_en": "Dynamic / Pareto Quant",
        "name_fr": "Quantification Dynamique",
        "short_en": "Smart compression (IQ4_NL_L / UD)",
        "short_fr": "Compression intelligente (IQ4_NL_L / UD)",
        "analogy_en": "Like packing a suitcase by vacuum-sealing t-shirts while keeping fragile camera lenses in padded cases — maximum space saved, zero broken parts.",
        "analogy_fr": "Comme faire une valise en compressant les t-shirts sous vide tout en protégeant l'appareil photo — taille minimale sans casser l'intelligence.",
        "explain_en": "Keeps sensitive attention/router layers in high precision (Q8_0) while compressing bulky weights to 3–4 bits. Lets 30B–35B models fit on 12 GB consumer GPUs cleanly.",
        "explain_fr": "Garde les couches critiques en haute précision (Q8_0) tout en compressant les gros blocs en 3–4 bits. Fait tenir des modèles 30B–35B sur un GPU grand public de 12 Go.",
        "try_en": "Compare a 30B Dynamic Quant against a smaller dense model in Quality + Speed benchmarks!",
        "try_fr": "Comparez un 30B en Quant Dynamique face à un plus petit modèle dense sur les tests Qualité + Vitesse !",
    },
    "engram_offload": {
        "icon": "📚",
        "color": "sky",
        "name_en": "Engram RAM Offload",
        "name_fr": "Offload Engram en RAM",
        "short_en": "Lookup dictionary stored in RAM",
        "short_fr": "Dictionnaire stocké en RAM système",
        "analogy_en": "Like keeping a giant encyclopedia on the bookshelf right next to your desk (RAM) while keeping your active notebook on the desk (GPU VRAM).",
        "analogy_fr": "Comme garder une grosse encyclopédie sur l'étagère à portée de main (RAM) pendant que votre cahier actif reste sur le bureau (VRAM GPU).",
        "explain_en": "Places huge per-layer token lookup tables in regular system RAM while running active layers on GPU — unlocking 35B models on standard 12–16 GB cards.",
        "explain_fr": "Place les énormes tables de vocabulaire par couche en RAM système tout en gardant le calcul actif sur GPU — débloque les modèles 35B sur une carte 12–16 Go.",
        "try_en": "Test Qwen4 35B-A3B on a 12 GB GPU + 32 GB RAM machine to see Engram offload in action.",
        "try_fr": "Testez Qwen4 35B-A3B sur un PC 12 Go GPU + 32 Go RAM pour voir l'offload Engram à l'œuvre.",
    },
    "sliding_window": {
        "icon": "🪟",
        "color": "emerald",
        "name_en": "Sliding Window Attention",
        "name_fr": "Fenêtre Glissante",
        "short_en": "Dense 30B fits 100% in 12 GB",
        "short_fr": "30B dense 100 % dans 12 Go VRAM",
        "analogy_en": "Like reading with a magnifying glass on the current paragraph while glancing at an outline of the whole chapter — fast and light on memory.",
        "analogy_fr": "Comme lire le paragraphe en cours à la loupe tout en gardant le plan du chapitre en tête — rapide et très économe en mémoire.",
        "explain_en": "Most layers focus on a fixed local window while select global layers attend to the whole document, letting dense 30B models handle 64K context inside 12 GB VRAM.",
        "explain_fr": "La majorité des couches regardent une fenêtre locale fixe tandis que quelques couches globales voient tout le texte, permettant à un 30B dense de monter à 64K sur 12 Go VRAM.",
        "try_en": "Run Muse Glimmer 1.5 30B on 12 GB VRAM and watch it stay 100% on GPU!",
        "try_fr": "Lancez Muse Glimmer 1.5 30B sur 12 Go VRAM et observez-le rester 100 % sur GPU !",
    },
}

# 8 high-interest bleeding-edge models (Dec 2026) — every entry is pinned to an exact HF commit,
# exact LFS SHA-256, and stream-verified clean via verify_gguf.py (including companion LoRAs & MTP drafters).
VERIFIED_CATALOG: list[dict[str, Any]] = [
    {
        "id": "gemma-4-e2b",
        "name": "Gemma 4 E2B IT",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-4-E2B-it-GGUF",
        "commit": "2a8538c2e2d4687953a86c422c7c623cfd022880",
        "file": "gemma-4-E2B-it-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-4-E2B-it-GGUF/resolve/2a8538c2e2d4687953a86c422c7c623cfd022880/gemma-4-E2B-it-Q4_0.gguf",
        "size_bytes": 2841481184,
        "sha256": "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52",
        "quant": "Q4_0",
        "params": "Gemma 4 Edge",
        "architecture": "gemma4",
        "is_moe": False,
        "native_ctx": 131072,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "features": ["speculative_mtp", "sliding_window"],
        "drafter": {
            "name": "MTP Drafter (56 MiB)",
            "file": "mtp-gemma-4-E2B-it-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/gemma-4-E2B-it-GGUF/resolve/2a8538c2e2d4687953a86c422c7c623cfd022880/mtp-gemma-4-E2B-it-Q4_0.gguf",
            "size_bytes": 59235872,
            "sha256": "718d3a44057924d5840c65a0aeedf7929366adeeda92a2006955ccabaf645ef4",
        },
        "verified_date": "2026-12-25",
        "description_en": "Next-gen Google Gemma 4 Edge model with an optional 56 MiB Multi-Token Prediction (MTP) speculative drafter. Ultra-fast on laptops, CPUs, and 6–8 GB GPUs.",
        "description_fr": "Nouvelle génération Google Gemma 4 Edge avec drafter spéculatif MTP optionnel de 56 Mo. Ultra-rapide sur portables, CPU et GPU 6–8 Go.",
    },
    {
        "id": "qwen3.5-4b",
        "name": "Qwen 3.5 4B",
        "publisher": "Qwen (ggml-org)",
        "repo": "ggml-org/Qwen3.5-4B-GGUF",
        "commit": "8d43d974efc48399cb58957ad49c8b26bf5a109c",
        "file": "Qwen3.5-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d974efc48399cb58957ad49c8b26bf5a109c/Qwen3.5-4B-Q4_K_M.gguf",
        "size_bytes": 3032091584,
        "sha256": "217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14",
        "quant": "Q4_K_M",
        "params": "4B",
        "architecture": "qwen35",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "features": ["speculative_mtp", "speculative_ngram"],
        "drafter": {
            "name": "MTP Drafter (416 MiB)",
            "file": "mtp-Qwen3.5-4B-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d974efc48399cb58957ad49c8b26bf5a109c/mtp-Qwen3.5-4B-Q4_0.gguf",
            "size_bytes": 436417984,
            "sha256": "ed8be990c89a87df4bfa09201707802fb0a59308ce10cda664a820ee352e71df",
        },
        "verified_date": "2026-12-25",
        "description_en": "Fresh Qwen 3.5 compact reasoning model with 256K native context and companion MTP speculative drafter to benchmark real speedup on small GPUs.",
        "description_fr": "Nouveau Qwen 3.5 4B avec 256K de contexte natif et drafter spéculatif MTP compagnon pour mesurer le vrai gain tok/s sur petits GPU.",
    },
    {
        "id": "nemotron-3-nano-4b",
        "name": "NVIDIA Nemotron 3 Nano 4B",
        "publisher": "NVIDIA",
        "repo": "nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF",
        "commit": "ba223d14e45525f7fae81db77ea8cabeb2fc6c25",
        "file": "NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF/resolve/ba223d14e45525f7fae81db77ea8cabeb2fc6c25/NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "size_bytes": 2837072864,
        "sha256": "be5d9a656a51922f24f1f09a759cebb694e1f5d9728bf0ef9f8c972c5a0b5ef2",
        "quant": "Q4_K_M",
        "params": "4B Hybrid",
        "architecture": "nemotron_h",
        "is_moe": False,
        "native_ctx": 1048576,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g", "mid_12g"],
        "features": ["hybrid_mamba", "speculative_ngram"],
        "verified_date": "2026-12-25",
        "description_en": "NVIDIA's hybrid Mamba-2 SSM edge model with 1M native context and a tiny KV cache — ideal for testing extreme long-context scaling on modest hardware.",
        "description_fr": "Modèle hybride Mamba-2 SSM de NVIDIA avec 1M de contexte natif et cache KV minuscule — parfait pour tester le long-contexte sur matériel modeste.",
    },
    {
        "id": "muse-glimmer-1.5-30b",
        "name": "Muse Glimmer 1.5 30B + Micro-LoRA",
        "publisher": "Meta / AtomicChat",
        "repo": "AtomicChat/Muse-Glimmer-1.5-30B-GGUF",
        "commit": "be525b363f07782fd30093f0cae6fe6dae9cee9d",
        "file": "Muse-Glimmer-1.5-30B-IQ3_XXS.gguf",
        "url": "https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF/resolve/be525b363f07782fd30093f0cae6fe6dae9cee9d/Muse-Glimmer-1.5-30B-IQ3_XXS.gguf",
        "size_bytes": 11142406176,
        "sha256": "53393fa7715f5e9b02cc9a0e6fddbb0d2ee751bfe32563ebb28d2c0796e1f7ff",
        "quant": "IQ3_XXS",
        "params": "30B Dense",
        "architecture": "muse-glimmer",
        "is_moe": False,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["micro_lora", "sliding_window", "dynamic_quant"],
        "lora": {
            "name": "Uncensored Micro-LoRA (rank-1, 8.6 MiB)",
            "file": "Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf",
            "repo": "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF",
            "commit": "e7a89419e5ef0e888720dd2eca9c7e76fdbfb9a2",
            "url": "https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/resolve/e7a89419e5ef0e888720dd2eca9c7e76fdbfb9a2/Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf",
            "size_bytes": 8624800,
            "sha256": "1afe795017403bdf4c4477d555c5334e3a68da3682043f3b2a2dce2d677ef6b1",
            "default_scale": 1.1,
        },
        "verified_date": "2026-12-25",
        "description_en": "Dense 30B creative & coding powerhouse fitting 100% in 12 GB VRAM thanks to IQ3_XXS + sliding-window attention. Flip its 8.6 MiB rank-1 Micro-LoRA ON/OFF to A/B test Stock vs Uncensored!",
        "description_fr": "30B dense créatif et code tenant 100 % dans 12 Go VRAM grâce à IQ3_XXS + fenêtre glissante. Activez/désactivez sa Micro-LoRA 8,6 Mo pour comparer Stock vs Uncensored en A/B !",
    },
    {
        "id": "gemma-4-26b-a4b",
        "name": "Gemma 4 26B-A4B MoE",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-4-26B-A4B-it-GGUF",
        "commit": "1ca99aae748b4b01f609fa51eb23682ee5f00b85",
        "file": "gemma-4-26B-A4B-it-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/resolve/1ca99aae748b4b01f609fa51eb23682ee5f00b85/gemma-4-26B-A4B-it-Q4_0.gguf",
        "size_bytes": 14618145824,
        "sha256": "d208665ab1cd3a69f7a9a4bc59430e8448c8093d9b06334f566ac59d6d504a03",
        "quant": "Q4_0",
        "params": "26B MoE (4B active)",
        "architecture": "gemma4",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["moe", "speculative_mtp"],
        "drafter": {
            "name": "MTP Drafter (240 MiB)",
            "file": "mtp-gemma-4-26B-A4B-it-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/resolve/1ca99aae748b4b01f609fa51eb23682ee5f00b85/mtp-gemma-4-26B-A4B-it-Q4_0.gguf",
            "size_bytes": 251939520,
            "sha256": "e00b0ce326d03d8f6f6972ad2320fe90b6ff25a3da5fc51bec15efe283052aa2",
        },
        "verified_date": "2026-12-25",
        "description_en": "Google's brand-new 128-expert Gemma 4 MoE (only 4B active per token) with 256K context & optional 240 MiB MTP drafter. Runs full VRAM on 16–24 GB or hybrid MoE cache on 12 GB.",
        "description_fr": "Tout nouveau Gemma 4 MoE 128 experts (4B actifs) avec 256K de contexte et drafter MTP 240 Mo. 100 % VRAM sur 16–24 Go ou cache MoE hybride sur 12 Go.",
    },
    {
        "id": "nemotron-cascade-3-heretic",
        "name": "Nemotron Cascade-3 30B-A3B Heretic",
        "publisher": "NVIDIA / synthetic0x",
        "repo": "synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF",
        "commit": "7f8e0574184b722c7dd04986222f0268d2d85e4b",
        "file": "Nemotron-Labs-Cascade-3-30B-A3B-Heretic-IQ4_NL_L.gguf",
        "url": "https://huggingface.co/synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF/resolve/7f8e0574184b722c7dd04986222f0268d2d85e4b/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-IQ4_NL_L.gguf",
        "size_bytes": 18898099392,
        "sha256": "18b5e2754d1c4cca325fff3f2c5fb997b26a4d7e8dca5b94c4160641b0c630cb",
        "quant": "IQ4_NL_L",
        "params": "30B MoE (3B active)",
        "architecture": "nemotron_h_moe",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["hybrid_mamba", "moe", "abliterated", "dynamic_quant", "speculative_ngram"],
        "default_spec_mode": "ngram",
        "verified_date": "2026-12-25",
        "description_en": "Viral hybrid Mamba-2 + 128-expert MoE (only 6 attention layers, 1M ctx, 85.3% Terminal Bench 2.1). Features baked-in Heretic abliteration (0% slowdown), Pareto IQ4_NL_L (Q8_0 backbone), and ngram-mod coding speedup!",
        "description_fr": "Hybride Mamba-2 + MoE 128 experts (seulement 6 couches d'attention, 1M ctx, 85,3 % Terminal Bench 2.1). Abliteration Heretic intégrée (0 % perte), quant Pareto IQ4_NL_L et accélération ngram-mod !",
    },
    {
        "id": "qwen3.8-27b",
        "name": "Qwen 3.8 27B",
        "publisher": "Qwen (ggml-org)",
        "repo": "ggml-org/Qwen3.8-27B-GGUF",
        "commit": "04022f64f79dd60cc01a1916a0021683f6bf5a06",
        "file": "Qwen3.8-27B-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/Qwen3.8-27B-GGUF/resolve/04022f64f79dd60cc01a1916a0021683f6bf5a06/Qwen3.8-27B-Q4_K_M.gguf",
        "size_bytes": 19403678976,
        "sha256": "53c76c79094c8f908c185c12a7b341454be014f18bf43f140c4589890657c8cb",
        "quant": "Q4_K_M",
        "params": "27B Dense",
        "architecture": "qwen35",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "high_24g",
        "recommended_tiers": ["high_24g"],
        "features": ["speculative_ngram", "dynamic_quant"],
        "verified_date": "2026-12-25",
        "description_en": "Latest dense 27B Qwen 3.8 flagship (256K native context) built for 24 GB GPUs and 32–64 GB Apple Silicon Macs.",
        "description_fr": "Tout dernier Qwen 3.8 27B dense (contexte natif 256K) taillé pour les GPU 24 Go et les Mac Apple Silicon 32–64 Go.",
    },
    {
        "id": "qwen4-35b-a3b",
        "name": "Qwen4 35B-A3B (Dynamic V3.1)",
        "publisher": "Qwen / Unsloth",
        "repo": "unsloth/Qwen4-35B-A3B-GGUF",
        "commit": "3260a77d6f04ad2a5b227b1915b6a1d148140fad",
        "file": "Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf",
        "url": "https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf",
        "size_bytes": 17214963808,
        "total_size_bytes": 28735222048,
        "sha256": "baf836c679dd4613b4a91948a70e9aa7ca7ce4f5195083f9e46b60b6c0cd9f30",
        "extra_files": [
            {
                "file": "Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf",
                "url": "https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf",
                "size_bytes": 11520258240,
                "sha256": "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4",
            }
        ],
        "extra_engine_args": ["-ot", r"per_layer_token_embd\.weight=CPU"],
        "quant": "UD-IQ3_XXS",
        "params": "35B MoE (3B active)",
        "architecture": "qwen4exp",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["moe", "dynamic_quant", "engram_offload", "micro_lora"],
        "lora": {
            "name": "Uncensored LoRA (rank-28, 102 MiB)",
            "file": "Qwen4-35B-A3B-Uncensored-LoRA.gguf",
            "repo": "AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF",
            "commit": "15a106ab34b68be0f4198355b9292c4d92fa9a3b",
            "url": "https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/resolve/15a106ab34b68be0f4198355b9292c4d92fa9a3b/Qwen4-35B-A3B-Uncensored-LoRA.gguf",
            "size_bytes": 107287392,
            "sha256": "d9f44af775ba702c6f4ca89febedff25b2823865fab25c85a33622df9ffc9042",
            "default_scale": 1.0,
        },
        "verified_date": "2026-12-25",
        "description_en": "Flagship Qwen4 35B-A3B compressed via Unsloth Dynamic V3.1 with CPU Engram offload and 1M context. Runs on 12 GB GPU + 32 GB RAM (or full speed on 24 GB+ / 64 GB Mac)!",
        "description_fr": "Modèle phare Qwen4 35B-A3B en quant Unsloth Dynamic V3.1 avec offload Engram CPU et contexte 1M. Tourne dès 12 Go GPU + 32 Go RAM (ou plein débit sur 24 Go+ / Mac 64 Go) !",
    },
]

CATALOG_BY_ID: dict[str, dict[str, Any]] = {m["id"]: m for m in VERIFIED_CATALOG}
CATALOG_BY_FILE: dict[str, dict[str, Any]] = {}
AUXILIARY_CATALOG_FILES: set[str] = set()
for _m in VERIFIED_CATALOG:
    CATALOG_BY_FILE[_m["file"]] = _m
    for _ef in _m.get("extra_files") or []:
        AUXILIARY_CATALOG_FILES.add(_ef["file"])
    if _m.get("lora"):
        AUXILIARY_CATALOG_FILES.add(_m["lora"]["file"])
    if _m.get("drafter"):
        AUXILIARY_CATALOG_FILES.add(_m["drafter"]["file"])


# ------------------------------------------------------------------
# Persistent Multi-Folder Configuration (playbook_config.json)
# ------------------------------------------------------------------
def _config_path(root_dir: Path) -> Path:
    return root_dir / "playbook_config.json"


def load_playbook_config(root_dir: Path) -> dict[str, Any]:
    p = _config_path(root_dir)
    cfg: dict[str, Any] = {"extra_model_dirs": []}
    if p.is_file():
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    # Support env var PLAYBOOK_MODELS_DIR (colon-separated) without clobbering saved config
    env_dirs = [d.strip() for d in os.environ.get("PLAYBOOK_MODELS_DIR", "").split(os.pathsep) if d.strip()]
    merged: list[str] = []
    for d in list(cfg.get("extra_model_dirs") or []) + env_dirs:
        norm = str(Path(os.path.expanduser(d)).resolve())
        if norm not in merged:
            merged.append(norm)
    cfg["extra_model_dirs"] = merged
    return cfg


def save_playbook_config(root_dir: Path, cfg: dict[str, Any]) -> None:
    _config_path(root_dir).write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def add_extra_model_dir(root_dir: Path, dir_path: str) -> dict[str, Any]:
    p = Path(os.path.expanduser(dir_path.strip())).resolve()
    if not p.is_dir():
        raise FileNotFoundError(f"Directory does not exist: {p}")
    default_dir = (root_dir / "models").resolve()
    cfg = load_playbook_config(root_dir)
    if p != default_dir and str(p) not in cfg["extra_model_dirs"]:
        cfg["extra_model_dirs"].append(str(p))
        save_playbook_config(root_dir, cfg)
    return get_model_folders_info(root_dir)


def remove_extra_model_dir(root_dir: Path, dir_path: str) -> dict[str, Any]:
    target = str(Path(os.path.expanduser(dir_path.strip())).resolve())
    cfg = load_playbook_config(root_dir)
    cfg["extra_model_dirs"] = [d for d in cfg["extra_model_dirs"] if str(Path(d).resolve()) != target]
    save_playbook_config(root_dir, cfg)
    return get_model_folders_info(root_dir)


def get_model_dirs(root_dir: Path, extra_override: list[Path] | None = None) -> list[Path]:
    """Return ordered list of model directories: default `root_dir/models` first, then linked external folders."""
    default_dir = (root_dir / "models").resolve()
    default_dir.mkdir(parents=True, exist_ok=True)
    dirs: list[Path] = [default_dir]
    cfg = load_playbook_config(root_dir)
    for d in cfg.get("extra_model_dirs") or []:
        p = Path(d)
        if p.is_dir() and p.resolve() not in dirs:
            dirs.append(p.resolve())
    for p in extra_override or []:
        if p.is_dir() and p.resolve() not in dirs:
            dirs.append(p.resolve())
    return dirs


def get_model_folders_info(root_dir: Path) -> dict[str, Any]:
    default_dir = (root_dir / "models").resolve()
    dirs = get_model_dirs(root_dir)
    folders = []
    for d in dirs:
        count = sum(1 for f in d.glob("*.gguf") if not any(k in f.name.lower() for k in ("mmproj", "lora", "imatrix", "mtp-", "dflash", "00002-of")))
        folders.append(
            {
                "path": str(d),
                "is_default": d == default_dir,
                "read_only": d != default_dir,
                "gguf_count": count,
            }
        )
    return {"default_dir": str(default_dir), "folders": folders}


def _find_file_across_dirs(filename: str, dirs: list[Path]) -> tuple[Path | None, bool]:
    """Return (path, is_external) for the first directory containing `filename`."""
    default_dir = dirs[0]
    for d in dirs:
        cand = d / filename
        if cand.is_file():
            return cand, (d != default_dir)
    return None, False


# ------------------------------------------------------------------
# Audit Cache (always stored in Playbook's own models/.audit_cache.json)
# ------------------------------------------------------------------
def _load_audit_cache(cache_dir: Path) -> dict[str, Any]:
    p = cache_dir / ".audit_cache.json"
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _cache_key(file_path: Path) -> str:
    return str(file_path.resolve())


def save_audit_cache_entry(cache_dir: Path, filename: str, file_path: Path, report: dict[str, Any]) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = _load_audit_cache(cache_dir)
    st = file_path.stat()
    rec = {
        "filename": filename,
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
        "audited_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": bool(report.get("passed")),
        "sha256": report.get("sha256"),
        "sha256_match": report.get("sha256_match"),
        "architecture": report.get("architecture"),
        "model_name": report.get("model_name"),
        "context_length": report.get("context_length"),
        "expert_count": report.get("expert_count"),
        "trailing_bytes": report.get("trailing_bytes"),
        "issues": report.get("issues", []),
        "warnings": report.get("warnings", []),
    }
    cache[_cache_key(file_path)] = rec
    (cache_dir / ".audit_cache.json").write_text(json.dumps(cache, indent=2), encoding="utf-8")


def get_cached_audit(cache_dir: Path, filename: str, file_path: Path) -> dict[str, Any] | None:
    if not file_path.is_file():
        return None
    cache = _load_audit_cache(cache_dir)
    entry = cache.get(_cache_key(file_path)) or cache.get(filename)
    if not entry:
        return None
    st = file_path.stat()
    if entry.get("size") == st.st_size and entry.get("mtime_ns") == st.st_mtime_ns:
        return entry
    return None


def verify_model_file(
    cache_dir: Path,
    file_path: Path,
    expected_sha256: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    filename = file_path.name
    if not force:
        cached = get_cached_audit(cache_dir, filename, file_path)
        if cached and (expected_sha256 is None or (cached.get("sha256") or "").lower() == expected_sha256.lower()):
            return cached
    report = verify_gguf.audit_gguf_dict(str(file_path), expected_sha256=expected_sha256, skip_sha256=False)
    save_audit_cache_entry(cache_dir, filename, file_path, report)
    return get_cached_audit(cache_dir, filename, file_path) or report


def _is_auxiliary_gguf(fname: str) -> bool:
    low = fname.lower()
    if fname in AUXILIARY_CATALOG_FILES:
        return True
    if any(k in low for k in ("mmproj", "lora", "imatrix", "dflash", "dspark", "eagle3")):
        return True
    if low.startswith("mtp-"):
        return True
    if "-0000" in low and "-00001-of-" not in low:
        return True
    return False


def list_models_for_hardware(
    models_dir: Path,
    hw: dict[str, Any],
    root_dir: Path | None = None,
    extra_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Return curated bleeding-edge catalog + local/external GGUF discovery with feature info & fit plans."""
    models_dir.mkdir(parents=True, exist_ok=True)
    if root_dir is not None:
        dirs = get_model_dirs(root_dir, extra_override=extra_dirs)
    else:
        dirs = [models_dir.resolve()] + [p.resolve() for p in (extra_dirs or []) if p.is_dir()]

    tier_id = hw["tier"]["id"]
    catalog_items = []

    for entry in VERIFIED_CATALOG:
        fpath, is_ext = _find_file_across_dirs(entry["file"], dirs)
        installed = fpath is not None
        # For split models (like Qwen4), verify all required shards exist in the same folder
        missing_shards: list[str] = []
        if installed and entry.get("extra_files"):
            assert fpath is not None
            for ef in entry["extra_files"]:
                if not (fpath.parent / ef["file"]).is_file():
                    missing_shards.append(ef["file"])
            if missing_shards:
                installed = False

        audit = get_cached_audit(models_dir, entry["file"], fpath) if (installed and fpath) else None

        # Check optional companion LoRA & MTP drafter across all linked folders!
        lora_info = None
        if entry.get("lora"):
            lp, l_ext = _find_file_across_dirs(entry["lora"]["file"], dirs)
            lora_info = {
                **entry["lora"],
                "installed": lp is not None,
                "local_path": str(lp) if lp else None,
                "is_external": l_ext,
                "size_mib": round(entry["lora"]["size_bytes"] / (1024 * 1024), 1),
            }

        drafter_info = None
        if entry.get("drafter"):
            dp, d_ext = _find_file_across_dirs(entry["drafter"]["file"], dirs)
            drafter_info = {
                **entry["drafter"],
                "installed": dp is not None,
                "local_path": str(dp) if dp else None,
                "is_external": d_ext,
                "size_mib": round(entry["drafter"]["size_bytes"] / (1024 * 1024), 1),
            }

        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
            spec_mode=entry.get("default_spec_mode", "none"),
            extra_engine_args=entry.get("extra_engine_args"),
        )
        display_bytes = entry.get("total_size_bytes") or entry["size_bytes"]
        catalog_items.append(
            {
                **entry,
                "source": "catalog",
                "size_gib": round(display_bytes / (1024**3), 2),
                "installed": installed,
                "is_external": is_ext if installed else False,
                "folder": str(fpath.parent) if (installed and fpath) else None,
                "local_path": str(fpath) if (installed and fpath) else None,
                "missing_shards": missing_shards,
                "audit": audit,
                "lora": lora_info,
                "drafter": drafter_info,
                "recommended_for_pc": tier_id in entry["recommended_tiers"],
                "plan": plan,
            }
        )

    # Scan default + linked external folders for any extra user .gguf files
    local_custom: list[dict[str, Any]] = []
    seen_files: set[str] = set()
    default_resolved = dirs[0]
    for d in dirs:
        is_ext = d != default_resolved
        for fpath in sorted(d.glob("*.gguf")):
            if fpath.name in CATALOG_BY_FILE or _is_auxiliary_gguf(fpath.name):
                continue
            if fpath.name in seen_files:
                continue
            seen_files.add(fpath.name)
            size = fpath.stat().st_size
            audit = get_cached_audit(models_dir, fpath.name, fpath)
            arch = (audit or {}).get("architecture") or ""
            native_ctx = (audit or {}).get("context_length") or 32768
            is_moe = bool((audit or {}).get("expert_count")) or ("moe" in arch.lower()) or ("a3b" in fpath.name.lower())
            plan = compute_safe_launch_plan(hw, size_bytes=size, native_ctx=native_ctx, is_moe=is_moe, architecture=arch)
            local_custom.append(
                {
                    "id": f"local:{fpath.name}",
                    "name": (audit or {}).get("model_name") or fpath.stem,
                    "publisher": "Linked Folder" if is_ext else "Local File",
                    "file": fpath.name,
                    "size_bytes": size,
                    "size_gib": round(size / (1024**3), 2),
                    "architecture": arch or "unverified",
                    "is_moe": is_moe,
                    "native_ctx": native_ctx,
                    "features": (["moe"] if is_moe else []) + (["hybrid_mamba"] if "nemotron" in arch.lower() else []),
                    "source": "local",
                    "installed": True,
                    "is_external": is_ext,
                    "folder": str(d),
                    "local_path": str(fpath),
                    "audit": audit,
                    "lora": None,
                    "drafter": None,
                    "plan": plan,
                }
            )

    return {
        "tier": hw["tier"],
        "features_glossary": FEATURE_GLOSSARY,
        "folders": get_model_folders_info(root_dir)["folders"] if root_dir else [{"path": str(default_resolved), "is_default": True, "read_only": False, "gguf_count": len(local_custom)}],
        "catalog": catalog_items,
        "local_custom": local_custom,
    }


def resolve_model_record(
    model_id: str,
    models_dir: Path,
    hw: dict[str, Any],
    root_dir: Path | None = None,
    extra_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Resolve a verified catalog model or `local:<filename>` across default + linked model dirs and enforce verify_gguf."""
    if root_dir is not None:
        dirs = get_model_dirs(root_dir, extra_override=extra_dirs)
    else:
        dirs = [models_dir.resolve()] + [p.resolve() for p in (extra_dirs or []) if p.is_dir()]

    if model_id in CATALOG_BY_ID:
        entry = CATALOG_BY_ID[model_id]
        fpath, is_ext = _find_file_across_dirs(entry["file"], dirs)
        if not fpath:
            raise FileNotFoundError(f"Model '{model_id}' is not installed in models/ or any linked folder.")
        audit = verify_model_file(models_dir, fpath, expected_sha256=entry["sha256"])
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(f"Blocked model '{model_id}': verify_gguf security audit failed ({issues}).")

        # Verify companion shards if split model
        for ef in entry.get("extra_files") or []:
            sp = fpath.parent / ef["file"]
            if not sp.is_file():
                raise FileNotFoundError(f"Missing required model shard: {sp}")
            saudit = verify_model_file(models_dir, sp, expected_sha256=ef["sha256"])
            if not saudit.get("passed"):
                raise PermissionError(f"Blocked shard '{ef['file']}': " + "; ".join(saudit.get("issues") or []))

        # Resolve optional companion LoRA & drafter paths if installed
        lora_rec = None
        if entry.get("lora"):
            lp, _ = _find_file_across_dirs(entry["lora"]["file"], dirs)
            if lp:
                laud = verify_model_file(models_dir, lp, expected_sha256=entry["lora"]["sha256"])
                if laud.get("passed"):
                    lora_rec = {**entry["lora"], "local_path": str(lp)}

        drafter_rec = None
        if entry.get("drafter"):
            dp, _ = _find_file_across_dirs(entry["drafter"]["file"], dirs)
            if dp:
                daud = verify_model_file(models_dir, dp, expected_sha256=entry["drafter"]["sha256"])
                if daud.get("passed"):
                    drafter_rec = {**entry["drafter"], "local_path": str(dp)}

        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
            spec_mode=entry.get("default_spec_mode", "none"),
            extra_engine_args=entry.get("extra_engine_args"),
        )
        return {
            **entry,
            "source": "catalog",
            "is_external": is_ext,
            "local_path": str(fpath),
            "lora_resolved": lora_rec,
            "drafter_resolved": drafter_rec,
            "audit": audit,
            "plan": plan,
        }

    if model_id.startswith("local:"):
        raw_name = model_id.split("local:", 1)[1]
        fname = os.path.basename(raw_name)
        if not fname or fname != raw_name or fname in (".", ".."):
            raise FileNotFoundError(f"Invalid local GGUF filename: {raw_name}")
        fpath, is_ext = _find_file_across_dirs(fname, dirs)
        if not fpath:
            raise FileNotFoundError(f"Local GGUF file not found in models/ or linked folders: {fname}")
        audit = verify_model_file(models_dir, fpath, expected_sha256=None)
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(f"Blocked local model '{fname}': verify_gguf security audit failed ({issues}).")
        arch = audit.get("architecture") or ""
        native_ctx = audit.get("context_length") or 32768
        is_moe = bool(audit.get("expert_count")) or ("moe" in arch.lower())
        plan = compute_safe_launch_plan(
            hw, size_bytes=fpath.stat().st_size, native_ctx=native_ctx, is_moe=is_moe, architecture=arch
        )
        return {
            "id": model_id,
            "name": audit.get("model_name") or fpath.stem,
            "publisher": "Linked Folder" if is_ext else "Local File",
            "file": fname,
            "size_bytes": fpath.stat().st_size,
            "architecture": arch,
            "is_moe": is_moe,
            "native_ctx": native_ctx,
            "source": "local",
            "is_external": is_ext,
            "local_path": str(fpath),
            "lora_resolved": None,
            "drafter_resolved": None,
            "audit": audit,
            "plan": plan,
        }

    raise KeyError(f"Unknown model ID: {model_id}")
