## Objectif

Trouver un modèle de code à garder chargé en permanence, capable d'ingérer 100 000 tokens de contexte avec 12 Go de VRAM.

## Stack

- **Modèle** : MoE hybride Mamba-2, 30B de paramètres dont environ 3B actifs par token. GGUF `IQ4_NL_L` de 17,6 Go.
- **Moteur** : llama.cpp b13528, backend CUDA.
- **Offload** : `--fit on --moe-cache-fit -fitt 512`. Les experts les plus sollicités restent en VRAM, les autres en RAM.
- **Décodage spéculatif** : `ngram-mod`, sans modèle de draft.

## Protocole

Un prompt court, puis un test needle-in-a-haystack à 32 000 et 100 000 tokens : une clé est insérée au milieu du contexte et le modèle doit la restituer. Un run par longueur.

## Résultats

- **Débit** : 84,7 tokens/s sur un prompt court, 66,5 avec 100 000 tokens de contexte.
- **Mémoire** : 11,3 Go de VRAM au chargement, 11,5 Go à 100 000 tokens. L'état Mamba grandit très peu avec le contexte, contrairement à un cache KV classique.
- **Needle** : restitué exactement aux deux longueurs.

## Points d'attention

- **Marge de VRAM** : `-fitt 384` a provoqué un crash vers 49 000 tokens. `-fitt 512` a tenu jusqu'à 100 000.
- **RAM** : une bonne partie des poids y reste. Avec 32 Go, évitez de lancer d'autres applications lourdes.
- **Spéculatif** : d'après nos notes de labo, `ngram-cache` fait perdre environ un quart du débit. `ngram-mod` apporte un léger gain sur du code.
- **Tool calling** : `--reasoning-budget` tronque le raisonnement et casse les appels d'outils.
- **Code long** : 19 sur 20 sur notre [benchmark commun](test:examen-commun), mais 2 sur 23 sur le [plus difficile](test:examen-dur). Gardez-le pour des fonctions courtes, et prenez [Mistral 5 Nano](test:mistral-5-nano) pour le reste si votre RAM le permet.
- **Front-end en one-shot** : il ignore une partie des contraintes du prompt. Voir [le benchmark one-shot et agent](test:one-shot-vs-agent).

## Limites

Une seule machine, un seul run par longueur. La version testée est « Heretic », modifiée pour supprimer les refus. Nous n'avons pas comparé ses sorties à celles du modèle NVIDIA d'origine.
