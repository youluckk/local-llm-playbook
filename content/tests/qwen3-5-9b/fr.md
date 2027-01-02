## Objectif

Évaluer un modèle dense de 9B, souvent conseillé pour les cartes de 8 Go, sur du code, des appels d'outils et un contexte long.

## Stack

- **Modèle** : Qwen3.5 9B, dense. GGUF `Q4_K_M` d'Unsloth, 5,3 Go.
- **Moteur** : llama.cpp b13528, toutes les couches sur le GPU (`-ngl 99`).
- **Contexte** : 102 400 tokens, cache KV en `q4_0`.

## Protocole

- **Débit** : 20 réponses courtes, médiane. Température 1, raisonnement actif.
- **Contexte** : needle-in-a-haystack à 30 000 et 90 000 tokens, 3 runs chacun, 2 000 tokens au plus par réponse.
- **Qualité** : le [benchmark commun](test:examen-commun), soit 50 exercices puis 20 difficiles, 10 appels d'outils et 3 corrections de fichier par un agent.

## Résultats

- **Débit** : 82,6 tokens/s sur des prompts courts, 72,9 à 30 000 tokens et 59,2 à 90 000.
- **VRAM** : 6,6 Go, avec les 102 400 tokens de contexte réservés.
- **Exercices** : 29 sur 50 avec 4 000 tokens par réponse, dont 17 échecs par troncature. Avec 16 000 tokens, 16 sur 20 sur les difficiles et aucune réponse coupée.
- **Needle** : trouvé 6 fois sur 6 dans le raisonnement, mais une seule réponse finale contient l'information avant la limite de 2 000 tokens.
- **Tool calling et agent** : 10 sur 10 et 3 sur 3.

## Points d'attention

- **`max_tokens`** : c'est le réglage qui change tout ici. Les échecs à 4 000 tokens et en contexte long viennent surtout d'un raisonnement coupé trop tôt.
- **Parsing CSV** : 2 réussites sur 5, son exercice le plus faible.
- **Alternative** : [Gemma 4 E4B](test:gemma-4-e4b) fait jeu égal sur les exercices difficiles, avec moins de VRAM et un meilleur débit.

## Limites

- Mesuré sur une carte de 12 Go. Avec 6,6 Go occupés, la marge est faible sur une carte de 8 Go, et nous ne l'avons pas essayé.
- Qwen conseille une température de 0,6 pour le code précis. Nous avons gardé 1, comme pour les autres modèles : son score pourrait être meilleur avec ce réglage.
- Vingt réponses sur les exercices difficiles : un écart de deux ou trois n'est pas significatif.
