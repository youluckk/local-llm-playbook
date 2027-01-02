## Objectif

Vérifier si un MoE plus gros que la VRAM peut remplacer [Gemma 4 12B](test:gemma-4-12b) pour le chat, avec un meilleur débit et la même qualité.

## Stack

- **Modèle** : Gemma 4 26B-A4B, MoE avec environ 4B de paramètres actifs par token. GGUF `Q4_0` (QAT) de 13,4 Go.
- **Moteur** : llama.cpp b13528.
- **Offload** : `--fit on --moe-cache-fit -fitt 512`, un cache d'experts en VRAM. Comparé à `--fit on` seul.
- **Contexte** : 16 384 tokens, cache KV en `q4_0`.

## Protocole

Le même que pour le 12B : 4 prompts courts pour le débit, needle-in-a-haystack jusqu'à 28 000 tokens, prompts en français relus à la main, trois runs au plus.

## Résultats

- **Débit** : 117,5 tokens/s, contre 58,4 pour le 12B sur la même machine.
- **Qualité** : équivalente au 12B sur nos prompts en français. Mail correct, calculs et accords justes 3 fois sur 3. Le résumé déforme aussi un fait, en attribuant à tous les participants une idée de Karim.
- **Hallucinations** : aucune en trois runs sur le roman inventé.
- **Needle** : restitué à 28 000 tokens, la plus grande longueur testée.

## Points d'attention

- **Débit contre RAM** : le cache d'experts donne 117,5 tokens/s mais garde une copie complète des poids en RAM, soit 14 Go de plus. Sans lui, le débit tombe à 95,8 tokens/s avec bien moins de RAM.
- **Cache froid** : la première requête longue après le chargement est plus lente, à 68,5 tokens/s. Le débit remonte ensuite vers 100.
- **Mode raisonnement** : 29 à 58 secondes pour « cinq repas, quatre mots chacun », contre une demi-seconde sans, avec le même résultat.
- **Code long** : 20 sur 20 sur notre [benchmark commun](test:examen-commun), mais 7 sur 20 sur le [plus difficile](test:examen-dur).
- **Boucles de raisonnement** : comme le 12B, il a épuisé son budget de tokens sans répondre sur une énigme et sur un monologue.

## Limites

Une seule machine, avec 32 Go de RAM, et trois runs par prompt au plus. Le tableau des refus compte trois questions : la quatrième est restée sans réponse. Nous n'avons pas testé les images.
