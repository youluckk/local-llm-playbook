## Objectif

Évaluer un modèle dense de 30B qui tient entièrement en VRAM, pour la génération de front-end et l'écriture créative, et comparer deux quantifications de taille proche.

## Stack

- **Modèle** : Muse Glimmer 1.5 30B, dense. GGUF `IQ3_XXS` d'AtomicChat (10,4 Go) et `GSQ-RCO IQ2_S` d'ISTA (11 Go).
- **Moteur** : llama.cpp b13528, toutes les couches sur le GPU (`-ngl 99`).
- **Contexte** : 65 536 tokens, cache KV en `q4_0`.

## Protocole

- **Débit et contexte** : un prompt court, puis needle-in-a-haystack à 25 000 et 47 000 tokens.
- **Quantifications** : 20 réponses courtes, 50 exercices et 3 documents de 24 000 tokens pour chacune.
- **Front-end** : une page web en one-shot, jugée sur capture.

## Résultats

- **Front-end** : une page complète et conforme au prompt dès le premier run. Voir [le benchmark one-shot et agent](test:one-shot-vs-agent).
- **Débit** : 38,8 tokens/s sur un prompt court, 32,5 avec 47 000 tokens de contexte.
- **LoRA uncensored** : 8,6 Mo, environ 1 token/s de perte. Elle supprime le seul refus observé, sur le crochetage d'une serrure d'entraînement.

## IQ3_XXS ou GSQ-RCO IQ2_S

- **Débit** : 45 tokens/s pour GSQ-RCO, contre 40,1.
- **VRAM** : 9,6 Go contre 10,7.
- **Qualité** : 41 exercices sur 50 contre 40, un écart non significatif.
- **Notre choix** : GSQ-RCO, pour le débit. Si vous utilisez déjà IQ3_XXS, le gain ne justifie pas de migrer en urgence.

## Points d'attention

- **Raisonnement long** : avec `max_tokens` à 4 000, 9 réponses sur 50 sont tronquées. À 16 000, encore 4 sur 20 sur les exercices difficiles. Voir [le benchmark commun](test:examen-commun).
- **Consommation** : environ 218 W et 75 °C, contre environ 160 W pour Nemotron.
- **Scène 3D** : nos anciennes notes la donnaient pour réussie. La capture montre qu'aucun phare ne s'affiche.

## Limites

Une seule machine. La qualité du front-end est un jugement humain sur une page, pas une mesure.
