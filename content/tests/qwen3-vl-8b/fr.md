## Objectif

Disposer d'un modèle de vision (VLM) local pour analyser des captures d'interface, des schémas et des documents scannés, sans appel à une API.

## Stack

- **Modèle** : Qwen3-VL 8B Instruct, GGUF `Q6_K`, avec son projecteur d'images (`mmproj`).
- **Moteur** : llama.cpp b13528, toutes les couches sur le GPU (`-ngl 99`).
- **Contexte** : 24 576 tokens, cache KV quantifié en `q8_0`.

## Protocole

Un prompt court pour le débit, puis un test needle-in-a-haystack à 17 000 tokens.

## Résultats

- **Débit** : 68,5 tokens/s sur une réponse courte, 52,6 avec 17 000 tokens de contexte.
- **Needle** : restitué à 17 000 tokens.
- **Encodage d'image** : 0,94 seconde pour une image de 1452 × 470 pixels, d'après nos notes de labo.

## Points d'attention

- **Empreinte mémoire** : 10 Go de VRAM sont déjà occupés avec 24 000 tokens de contexte.
- **Comparer deux images** : assemblez-les dans un seul fichier. Envoyées séparément, elles peuvent être interprétées comme les frames d'une vidéo.

## Limites

Nous avons mesuré le débit et le rappel, pas l'exactitude des descriptions d'images. Ce benchmark reste à faire.
