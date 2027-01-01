## Objectif

Mesurer le débit maximal de Qwen4 sur un GPU de 12 Go, et la part du gain qui vient du moteur d'inférence.

## Stack

- **Modèle** : MoE 35B, 3B de paramètres actifs par token. GGUF `UD-IQ3_XXS` d'Unsloth, 26,8 Go. Ses tables d'embeddings Engram restent en RAM.
- **Moteurs** : Betelgeuse v0.10.0, llama.cpp b13528 et [Strata](test:strata) v0.2.44.
- **Décodage spéculatif** : DFlash2, un petit modèle de draft, avec Betelgeuse et Strata.
- **Contexte** : 131 072 tokens, cache KV quantifié en `q4_0`. Avec llama.cpp : 16 384.

## Protocole

Prompts courts pour le débit, puis needle-in-a-haystack à 30 000 et 91 000 tokens avec Betelgeuse. Les quatre mêmes demandes sensibles servent à compter les refus, avec et sans la LoRA uncensored.

## Résultats

- **Le moteur fait la différence** : 146,8 tokens/s avec Betelgeuse et DFlash2, 89,2 avec llama.cpp sur le même GGUF.
- **Strata va plus loin** : 206,1 tokens/s en médiane sur 20 réponses, contre 96,5 pour Betelgeuse dans ce second benchmark.
- **Contexte long** : avec Strata, 181 tokens/s à 91 000 tokens. Avec Betelgeuse, 84,4 à 30 000 tokens, puis 79,1 à 91 000.
- **Needle** : avec Betelgeuse, restitué à 30 000 tokens. À 91 000, il apparaît dans le raisonnement mais pas dans la réponse finale, donc nous comptons un échec. Avec Strata, restitué 3 fois sur 3 à 91 000.
- **Code** : sur notre [benchmark commun](test:examen-commun), il est le plus rapide mais ne passe que 12 exercices difficiles sur 20.

## Points d'attention

- **LoRA uncensored** : elle divise le débit par deux, alors que le modèle de base n'a refusé aucune des 4 demandes.
- **Verbosité** : sa page web a été tronquée à 12 000 tokens. Prévoyez un `max_tokens` large.
- **Installation** : le labo de ce repo ne pilote que llama.cpp. Strata et Betelgeuse s'installent à part.

## Limites

Unsloth a republié ce GGUF le 28 décembre (« Dynamic v3.5 »), en annonçant une meilleure précision et un raisonnement plus court. Nos mesures portent sur la version précédente : nous allons les refaire.

Une seule machine. Les 146,8 tokens/s viennent d'une seule réponse courte : sur d'autres prompts, Betelgeuse varie entre 98 et 152. Une version plus récente de ce moteur est sortie depuis.
