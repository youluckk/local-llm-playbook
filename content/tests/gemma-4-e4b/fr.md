## Objectif

Trouver un modèle pour une carte de 6 à 8 Go, et mesurer ce qu'il perd face à des modèles plus gros sur du code, des appels d'outils et un contexte long.

## Stack

- **Modèle** : Gemma 4 E4B, dense, 4,5B de paramètres effectifs (8B avec les embeddings). GGUF `Q4_K_M` d'Unsloth, 4,6 Go.
- **Moteur** : llama.cpp b13528, toutes les couches sur le GPU (`-ngl 99`).
- **Contexte** : 102 400 tokens, cache KV en `q4_0`.

## Protocole

- **Débit** : 20 réponses courtes, médiane. Température 1, raisonnement actif.
- **Contexte** : needle-in-a-haystack à 30 000 et 90 000 tokens, 3 runs chacun.
- **Qualité** : le [benchmark commun](test:examen-commun), soit 50 exercices puis 20 difficiles, 10 appels d'outils et 3 corrections de fichier par un agent.

## Résultats

- **Débit** : 114,6 tokens/s sur des prompts courts, 75 à 30 000 tokens et 45,2 à 90 000.
- **VRAM** : 4,2 Go, avec les 102 400 tokens de contexte réservés.
- **Exercices** : 39 sur 50, puis 15 sur 20 sur les difficiles, en 16 secondes de latence médiane.
- **Needle** : restitué 6 fois sur 6, jusqu'à 90 000 tokens.
- **Tool calling et agent** : 10 sur 10 et 3 sur 3.

## Face à Qwen3.5 9B

[Qwen3.5 9B](test:qwen3-5-9b) réussit 16 exercices difficiles sur 20 : un écart non significatif. Gemma 4 E4B génère plus vite, 114,6 tokens/s contre 82,6, et occupe 4,2 Go de VRAM au lieu de 6,6. C'est lui que nous conseillons quand la mémoire manque.

## Points d'attention

- **Une faiblesse nette** : il échoue 4 fois sur 5 sur le parsing de durées comme `1h30m`, même avec 16 000 tokens disponibles.
- **Débit en contexte long** : il est divisé par 2,5 à 90 000 tokens.
- **`max_tokens`** : à 4 000, 4 réponses sur 50 sont tronquées. Prévoyez plus large avec le raisonnement.

## Limites

- Mesuré sur une carte de 12 Go. L'occupation de 4,2 Go laisse penser qu'une carte de 6 Go suffit, mais nous ne l'avons pas vérifié.
- Vingt réponses sur les exercices difficiles : un écart de deux ou trois n'est pas significatif.
- Ni les images, ni l'audio, ni la rédaction en français n'ont été évalués.
