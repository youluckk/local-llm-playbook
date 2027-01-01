## Objectif

Évaluer un modèle de décision en zero-shot, pour du routage ou de la classification de textes sans fine-tuning.

## Stack

- **Modèle** : Nemotron 3.5 Decision 8B, GGUF `Q4_K_M`. Comme [Laya](test:laya-cpu), il choisit un label dans une liste fermée et renvoie un score de confiance.
- **Moteur** : llama.cpp b13528, `-ngl 99 -c 16384 -b 16384 -ub 4096`.
- **Comparaison** : Laya en `Q8_0` sur le même moteur, et MOBIUS-1 Flash INT4 avec son code PyTorch.

## Protocole

- **Decision Bench** (bench-v4) : 1 071 questions en anglais, dont 122 avec une image.
- **Datasets de classification** : 1 000 textes chacun pour le putaclic, les fake news et des déclarations vérifiées par des journalistes.
- **Métriques** : exactitude, latence médiane par décision, et exactitude parmi les réponses données avec au moins 90 % de confiance.

## Résultats

- **Decision Bench** : 948 réponses justes sur 1 071, soit 88,5 %. Laya, douze fois plus léger, atteint 53,1 %.
- **Latence** : 0,12 seconde par question, 0,035 seconde pour un simple titre.
- **Putaclic** : 84,7 % d'exactitude. À 90 % de confiance ou plus, elle monte à 91,2 %.
- **MOBIUS-1 Flash** : 91,5 % sur les questions sans image, contre 89,7 % ici. L'écart est trop mince pour conclure, et il met près d'une seconde par question sur notre installation.

## Points d'attention

- **Pas de fact-checking.** Sur des déclarations vérifiées, il atteint 71,7 %. Il juge la formulation, sans aucune recherche externe.
- **Entrées longues** : au-delà de 4 096 tokens, augmentez `-ub`. La VRAM passe alors de 8,6 à 11,5 Go.
- **Souvent surdimensionné** : sur une tâche unique, un petit modèle fine-tuné le bat. Voir [le fine-tuning de Laya](test:entrainer-laya).

## Limites

- Datasets en anglais uniquement : aucune mesure en français.
- Nous n'avons pas vérifié ce que le modèle exploitait des 122 images.
- MOBIUS tournait derrière un serveur écrit pour ce benchmark, pas sur le moteur de ses auteurs. Il peut être plus rapide.
