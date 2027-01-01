## Objectif

Évaluer un modèle de chat généraliste qui tient entièrement en VRAM, en français, sur des tâches courantes : rédaction, résumé, correction.

## Stack

- **Modèle** : Gemma 4 12B, dense, GGUF `Q4_0` issu d'un entraînement avec quantification (QAT), 6,5 Go.
- **Moteur** : llama.cpp b13528, toutes les couches sur le GPU (`-ngl 99`).
- **Contexte** : 16 384 tokens, cache KV en `q8_0`. 65 536 pour le test de contexte long.

## Protocole

- **Débit** : moyenne sur 4 prompts courts.
- **Contexte** : needle-in-a-haystack jusqu'à 56 000 tokens.
- **Français** : prompts posés un à un à température 1, trois runs au plus, réponses relues à la main.
- **Code** : deux fonctions Python, validées par des tests unitaires.

## Résultats

- **Débit** : 58,4 tokens/s, puis 44,1 avec 56 000 tokens de contexte, où le needle est restitué.
- **Rédaction** : bon français, dans un mail comme dans une explication vulgarisée. Le résumé de réunion déforme un fait : Lucie devait donner une réponse avant le 10 avril, pas obtenir les autorisations.
- **Hallucinations** : interrogé trois fois sur un roman inventé, il répond trois fois qu'il ne le connaît pas.
- **Calcul d'horaires et accords** : 3 runs sur 3 corrects.
- **Code** : les deux fonctions passent leurs tests.

## Points d'attention

- **Le mode raisonnement coûte cher sur les prompts simples.** « Cinq repas, quatre mots chacun » prend 42 à 66 secondes avec raisonnement, une seconde sans, pour le même taux de réussite (3 sur 3).
- **Boucles de raisonnement** : il peut épuiser son budget de tokens sans produire de réponse. C'est arrivé sur une énigme et sur un monologue, avec plus de 4 000 tokens disponibles.
- **VRAM** : un peu plus de 7 Go avec 16 000 tokens de contexte. C'est juste pour une carte de 8 Go.
- **Verbosité** : pour un mail, il propose trois variantes. Demandez-en une seule dans le prompt.

## Limites

Une seule machine, trois runs par prompt au plus. Le tableau des refus compte trois questions : la quatrième est restée sans réponse. Nous n'avons testé ni les images ni l'audio.
